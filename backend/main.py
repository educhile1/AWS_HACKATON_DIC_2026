"""API REST + WebSocket en FastAPI para NexoVecinal AI.

Soporta vista estilo Uber/Uber Eats, tiempo real liviano (`/ws/barrio`),
autenticación ligera por PIN/token (opcional con `NEXO_REQUIRE_AUTH=true`),
validación estricta de imágenes (sin SVG en subidas), almacenamiento en S3 o
disco, repositorio intercambiable JSON/DynamoDB y handler Mangum para AWS Lambda.
"""

from __future__ import annotations

import logging
import os
import sys
import uuid
from pathlib import Path
from typing import Any, Literal

logger = logging.getLogger(__name__)

from fastapi import (
    Depends,
    FastAPI,
    File,
    Form,
    Header,
    HTTPException,
    Request,
    Response,
    UploadFile,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

BACKEND_DIR = Path(__file__).resolve().parent
UPLOADS_DIR = BACKEND_DIR / "uploads"
ALIMENTOS_UPLOADS_DIR = UPLOADS_DIR / "alimentos"
try:
    ALIMENTOS_UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
except OSError:
    # En AWS Lambda `/var/task` es de solo lectura: degradar a `/tmp` si faltara el directorio.
    UPLOADS_DIR = Path("/tmp/nexovecinal_uploads")
    ALIMENTOS_UPLOADS_DIR = UPLOADS_DIR / "alimentos"
    ALIMENTOS_UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from services import get_repository  # noqa: E402
from services.auth import (  # noqa: E402
    crear_token,
    extraer_bearer,
    verificar_pin,
    verificar_token,
)
from services.bedrock_adapter import (  # noqa: E402
    CATALOGO_EMERGENCIAS,
    buscar_siguiente_voluntario,
    generar_notificaciones_alimento,
    generar_plan_comunitario,
    generar_protocolo_emergencia,
    interpretar_pedido_libre,
)
from services.repository import (  # noqa: E402
    _enmascarar_email,
    calcular_distancia_metros,
    normalizar_preferencias_notificaciones,
)
from services.sagemaker_adapter import predecir_necesidades_barrio  # noqa: E402
from services.ws_manager import ConnectionManager  # noqa: E402

DEFAULT_CORS_ORIGINS = (
    "http://localhost:5173,http://127.0.0.1:5173,"
    "http://localhost:5174,http://127.0.0.1:5174"
)
_CUSTOM_CORS = os.getenv("CORS_ORIGINS", "").strip()
CORS_ORIGINS = [
    origin.strip()
    for origin in (_CUSTOM_CORS or DEFAULT_CORS_ORIGINS).split(",")
    if origin.strip()
]
# En desarrollo local (sin CORS_ORIGINS explícito), permitir pruebas desde teléfonos en la misma red Wi-Fi LAN
LOCAL_LAN_CORS_REGEX = (
    None
    if _CUSTOM_CORS
    else r"^http://(localhost|127\.0\.0\.1|192\.168\.\d{1,3}\.\d{1,3}|10\.\d{1,3}\.\d{1,3}\.\d{1,3}|172\.(1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})(:\d+)?$"
)

app = FastAPI(
    title="BarrioVivo AI API",
    description="API comunitaria de apoyo mutuo: Uber/Uber Eats vecinal + WebSocket + SageMaker + Bedrock.",
    version="2.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_origin_regex=LOCAL_LAN_CORS_REGEX,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def security_headers_uploads(request: Request, call_next: Any) -> Any:
    """Agrega cabeceras seguras a `/uploads/*` para neutralizar ejecución de scripts."""
    response = await call_next(request)
    if request.url.path.startswith("/uploads"):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Content-Security-Policy"] = (
            "default-src 'none'; img-src 'self' data:; style-src 'unsafe-inline'"
        )
    return response


if UPLOADS_DIR.exists():
    app.mount("/uploads", StaticFiles(directory=str(UPLOADS_DIR)), name="uploads")

repo = get_repository()
ws_manager = ConnectionManager()


def _sanitizar_usuario(usuario: dict[str, Any]) -> dict[str, Any]:
    """Remueve `pin_hash`, enmascara el correo y asegura preferencias normalizadas."""
    copia = dict(usuario)
    copia["email_enmascarado"] = _enmascarar_email(copia.pop("email", ""))
    copia.pop("pin_hash", None)
    copia["preferencias_notificaciones"] = normalizar_preferencias_notificaciones(
        copia.get("preferencias_notificaciones")
    )
    return copia


def _clave_notif_pilar(pilar: str | None) -> str:
    """Mapea un pilar comunitario a su clave de preferencia de notificación."""
    norm = (pilar or "").strip().lower()
    if "mayor" in norm or "cuidado" in norm:
        return "cuidado_mayor"
    if "mesa" in norm or "aliment" in norm or "comida" in norm:
        return "alimentos"
    return "manos_barrio"


def _validar_imagen_subida(content: bytes, content_type: str | None) -> str:
    """Valida tamaño <= 5 MB, MIME `image/*` (sin SVG) y firma mágica real."""
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="El archivo de imagen está vacío.")
    if len(content) > MAX_IMAGE_BYTES:
        raise HTTPException(
            status_code=400,
            detail="La imagen supera el tamaño máximo permitido de 5 MB.",
        )

    ctype = (content_type or "").lower()
    if "svg" in ctype or (ctype and not ctype.startswith("image/")):
        raise HTTPException(
            status_code=400,
            detail="Solo se permiten imágenes raster válidas (PNG, JPG, WEBP o GIF).",
        )

    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if content.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if content.startswith((b"GIF87a", b"GIF89a")):
        return ".gif"
    if content.startswith(b"RIFF") and content[8:12] == b"WEBP":
        return ".webp"

    raise HTTPException(
        status_code=400,
        detail="Formato de imagen no permitido (no se aceptan SVG ni archivos de texto). Usa PNG, JPG, WEBP o GIF.",
    )


def _moderar_imagen_rekognition(raw_bytes: bytes) -> str:
    """Valida seguridad de la imagen con Amazon Rekognition en AWS o aprueba en local."""
    usar_rekognition = bool(
        os.getenv("UPLOADS_BUCKET", "").strip()
        or os.getenv("REKOGNITION_ENABLED", "false").strip().lower() == "true"
    )
    if not usar_rekognition:
        return "aprobada_local"
    try:
        import boto3  # noqa: WPS433

        region = os.getenv("AWS_REGION", "us-east-1")
        rek = boto3.client("rekognition", region_name=region)
        resp = rek.detect_moderation_labels(Image={"Bytes": raw_bytes}, MinConfidence=75.0)
        labels = resp.get("ModerationLabels") or []
        if labels:
            raise HTTPException(
                status_code=400,
                detail="La imagen fue rechazada por moderación de seguridad (Amazon Rekognition).",
            )
        return "aprobada_rekognition"
    except HTTPException:
        raise
    except Exception:
        logger.warning(
            "Amazon Rekognition no disponible en este entorno; usando verificación local.",
            exc_info=True,
        )
        return "aprobada_local"


def _guardar_imagen(nombre_archivo: str, raw_bytes: bytes, content_type: str | None) -> str:
    """Guarda en S3 privado (`s3://...`) si existe `UPLOADS_BUCKET`; en local escribe en disco."""
    bucket = os.getenv("UPLOADS_BUCKET", "").strip()
    if bucket:
        import boto3  # noqa: WPS433

        region = os.getenv("AWS_REGION", "us-east-1")
        key = f"alimentos/{nombre_archivo}"
        s3 = boto3.client("s3", region_name=region)
        s3.put_object(
            Bucket=bucket,
            Key=key,
            Body=raw_bytes,
            ContentType=content_type or "image/jpeg",
        )
        return f"s3://{bucket}/{key}"

    destino = ALIMENTOS_UPLOADS_DIR / nombre_archivo
    destino.parent.mkdir(parents=True, exist_ok=True)
    with destino.open("wb") as buffer:
        buffer.write(raw_bytes)
    return f"/uploads/alimentos/{nombre_archivo}"


def _resolver_imagen_url(imagen_url: str | None) -> str:
    """Convierte URIs `s3://bucket/key` en Presigned GET URLs; respeta rutas locales y HTTPS."""
    url = (imagen_url or "").strip()
    if not url or not url.startswith("s3://"):
        return url
    try:
        import boto3  # noqa: WPS433

        sin_prefijo = url[5:]
        bucket, key = sin_prefijo.split("/", 1)
        region = os.getenv("AWS_REGION", "us-east-1")
        s3 = boto3.client("s3", region_name=region)
        return s3.generate_presigned_url(
            "get_object",
            Params={"Bucket": bucket, "Key": key},
            ExpiresIn=3600,
        )
    except Exception:
        logger.exception("No se pudo generar Presigned GET URL para '%s'", url)
        return "/uploads/alimentos/almuerzo_casero.svg"


def _serializar_oferta_alimento(oferta: dict[str, Any]) -> dict[str, Any]:
    """Devuelve copia de una oferta con `imagen_url` resuelta (Presigned URL o ruta local)."""
    copia = dict(oferta)
    copia["imagen_url"] = _resolver_imagen_url(copia.get("imagen_url"))
    return copia


def _estado_publico_resuelto() -> dict[str, Any]:
    """Obtiene estado público y resuelve Presigned URLs en `ofertas_alimentos` si aplica."""
    estado = repo.obtener_estado_publico()
    if "ofertas_alimentos" in estado:
        estado["ofertas_alimentos"] = [
            _serializar_oferta_alimento(o) for o in estado["ofertas_alimentos"]
        ]
    return estado


def usuario_autenticado_opcional(
    authorization: str | None = Header(default=None),
) -> dict[str, Any] | None:
    """Valida token Bearer; solo exige login si `NEXO_REQUIRE_AUTH=true`."""
    token = extraer_bearer(authorization)
    payload = verificar_token(token)
    usuario = repo.obtener_usuario(payload["sub"]) if payload and payload.get("sub") else None

    if os.getenv("NEXO_REQUIRE_AUTH", "false").strip().lower() == "true" and usuario is None:
        raise HTTPException(
            status_code=401,
            detail="Autenticación requerida. Inicia sesión con tu correo y PIN.",
        )
    return usuario


class LoginRequest(BaseModel):
    """Credenciales ligeras de acceso para vecinos."""

    email: str = Field(..., min_length=4, max_length=160)
    pin: str = Field(..., min_length=4, max_length=8)


class ContextoBarrioRequest(BaseModel):
    """Variables de contexto y filtro geográfico del barrio."""

    temperatura: float = Field(default=14.0, ge=-5.0, le=45.0)
    lluvia: int = Field(default=0, ge=0, le=1)
    hora_del_dia: int = Field(default=17, ge=0, le=23)
    dia_semana: int = Field(default=2, ge=0, le=6)
    dias_sin_contacto_mayor: int = Field(default=3, ge=0, le=30)
    cierre_comercio_proximo: int = Field(default=0, ge=0, le=1)
    solicitudes_abiertas: int = Field(default=3, ge=0, le=50)
    lat: float | None = Field(default=None, ge=-90.0, le=90.0)
    lng: float | None = Field(default=None, ge=-180.0, le=180.0)
    radio_metros: int = Field(default=500, ge=100, le=5000)


class PedidoLibreRequest(BaseModel):
    """Texto libre geolocalizado ingresado por un vecino o coordinador."""

    texto: str = Field(..., min_length=4, max_length=600)
    solicitante: str = Field(default="Vecino/a del barrio", max_length=120)
    registrar_en_bd: bool = Field(default=True)
    lat: float | None = Field(default=None, ge=-90.0, le=90.0)
    lng: float | None = Field(default=None, ge=-180.0, le=180.0)
    direccion_ref: str | None = Field(default=None, max_length=180)
    pilar_sugerido: Literal["Cuidado Mayor", "Mesa Compartida", "Manos del Barrio"] | None = None
    radio_metros: int = Field(default=500, ge=100, le=5000)


class NuevoRequerimientoRequest(BaseModel):
    """Nuevo requerimiento geolocalizado creado desde el mapa o dirección."""

    pilar: Literal["Cuidado Mayor", "Mesa Compartida", "Manos del Barrio"]
    solicitante: str = Field(default="Vecino/a del barrio", min_length=2, max_length=120)
    descripcion: str = Field(..., min_length=4, max_length=500)
    direccion_ref: str = Field(default="Punto marcado en el mapa", max_length=180)
    lat: float = Field(..., ge=-90.0, le=90.0)
    lng: float = Field(..., ge=-180.0, le=180.0)
    urgencia: Literal["alta", "media", "baja"] = "media"
    radio_metros: int = Field(default=500, ge=100, le=5000)


class PreferenciasNotificacionesRequest(BaseModel):
    """Preferencias de notificación por tipo de oportunidad (`emergencias` es siempre obligatorio)."""

    alimentos: bool = True
    trabajos: bool = True
    cuidado_mayor: bool = True
    manos_barrio: bool = True
    emergencias: bool = True
    radio_aviso_metros: int = Field(default=1000, ge=100, le=5000)


class UsuarioPerfilRequest(BaseModel):
    """Perfil de usuario con roles duales (necesidades + capacidades) y PIN opcional."""

    id: str | None = None
    nombre: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=4, max_length=160)
    descripcion: str = Field(default="", max_length=400)
    direccion_ref: str = Field(default="Villa Esperanza Norte", max_length=180)
    lat: float | None = Field(default=None, ge=-90.0, le=90.0)
    lng: float | None = Field(default=None, ge=-180.0, le=180.0)
    necesidades: list[str] = Field(default_factory=list)
    capacidades: list[str] = Field(default_factory=list)
    pin: str | None = Field(default=None, min_length=4, max_length=8)


class SolicitarAlimentoRequest(BaseModel):
    """Solicitud de una ración de alimento publicada en el feed."""

    solicitante_id: str | None = None
    solicitante_nombre: str = Field(default="Vecino/a del barrio", min_length=2, max_length=120)
    direccion_ref: str = Field(default="Punto del solicitante", max_length=180)
    lat: float | None = Field(default=None, ge=-90.0, le=90.0)
    lng: float | None = Field(default=None, ge=-180.0, le=180.0)


class ProponerMatchRequest(BaseModel):
    """Propuesta de match entre una necesidad/oferta y un voluntario cercano."""

    accion_id: str | None = None
    solicitud_id: str | None = None
    pilar: str
    titulo: str
    voluntario_id: str
    voluntario_nombre: str
    voluntario_telefono: str = ""
    solicitante_id: str | None = None
    destinatario: str
    direccion_ref: str = "Barrio"
    distancia_metros: int = 0
    mensaje_propuesto: str = ""
    lat_origen: float | None = None
    lng_origen: float | None = None
    lat_destino: float | None = None
    lng_destino: float | None = None


class ResponderMatchRequest(BaseModel):
    """Respuesta de la contraparte ante un match propuesto."""

    decision: Literal["aceptar", "rechazar"]
    motivo: str | None = Field(default=None, max_length=240)
    reasignar_automaticamente: bool = Field(default=True)
    radio_metros: int = Field(default=1000, ge=100, le=5000)


class NuevaCalificacionRequest(BaseModel):
    """Calificación bidireccional entre quien entregó y quien recibió la ayuda."""

    match_id: str | None = None
    rol_evaluador: Literal["entregador", "receptor"]
    evaluador_nombre: str = Field(default="Vecino/a", max_length=120)
    evaluado_id: str | None = None
    evaluado_nombre: str = Field(..., min_length=2, max_length=120)
    estrellas: int = Field(..., ge=1, le=5)
    comentario: str = Field(default="", max_length=300)


class NuevaEmergenciaRequest(BaseModel):
    """Reporte de emergencia vecinal para difusión general sin espera de match."""

    tipo: Literal["robo", "incendio", "nino_perdido", "animal_perdido"]
    titulo: str | None = Field(default=None, max_length=160)
    descripcion: str = Field(..., min_length=4, max_length=600)
    reportado_por: str = Field(default="Vecino/a del barrio", max_length=120)
    direccion_ref: str = Field(default="Sector del barrio", max_length=180)
    lat: float | None = Field(default=None, ge=-90.0, le=90.0)
    lng: float | None = Field(default=None, ge=-180.0, le=180.0)


class CoordinarAccionRequest(BaseModel):
    """Datos de una recomendación confirmada por el coordinador en la interfaz."""

    accion_id: str | None = None
    solicitud_id: str | None = None
    pilar: str
    titulo: str
    voluntario_id: str | None = None
    voluntario_nombre: str
    destinatario: str
    mensaje_enviado: str = ""
    canal: str = "WhatsApp"


class NuevoMensajeMatchRequest(BaseModel):
    """Mensaje interno en tiempo real entre participantes de un match."""

    texto: str = Field(..., min_length=1, max_length=500)
    remitente_nombre: str | None = Field(default=None, max_length=120)


class ConfirmarEmergenciaRequest(BaseModel):
    """Confirmación presencial en terreno (<= 2 m) de que una emergencia está controlada."""

    lat: float = Field(..., ge=-90.0, le=90.0)
    lng: float = Field(..., ge=-180.0, le=180.0)
    usuario_nombre: str | None = Field(default=None, max_length=120)


class VecinoASalvoRequest(BaseModel):
    """Registro de vecino seguro dentro de una emergencia activa."""

    usuario_nombre: str | None = Field(default=None, max_length=120)


class NuevaOfertaTrabajoRequest(BaseModel):
    """Pequeña oferta de trabajo vecinal con pago estimado."""

    titulo: str = Field(..., min_length=4, max_length=160)
    descripcion: str = Field(default="", max_length=600)
    categoria: Literal[
        "limpieza_canaletas",
        "cuidado_ninos",
        "clases_tutorias",
        "mandados_hogar",
        "jardineria",
        "otros",
    ] = "otros"
    pago_estimado: int = Field(default=0, ge=0, le=5_000_000)
    modalidad_pago: Literal["monto_fijo", "por_hora", "conversable"] = "monto_fijo"
    direccion_ref: str = Field(default="Sector del barrio", max_length=180)
    lat: float | None = Field(default=None, ge=-90.0, le=90.0)
    lng: float | None = Field(default=None, ge=-180.0, le=180.0)
    publicado_por_id: str | None = None
    publicado_por_nombre: str = Field(default="Vecino/a del barrio", max_length=120)


class PostularTrabajoRequest(BaseModel):
    """Postulación a una oferta de trabajo vecinal."""

    postulante_id: str | None = None
    postulante_nombre: str = Field(default="Vecino/a del barrio", min_length=2, max_length=120)
    mensaje_postulacion: str | None = Field(default=None, max_length=300)
    lat: float | None = Field(default=None, ge=-90.0, le=90.0)
    lng: float | None = Field(default=None, ge=-180.0, le=180.0)


def _es_ofertante_o_voluntario_match(
    match_obj: dict[str, Any],
    usuario: dict[str, Any] | None,
    voluntarios: list[dict[str, Any]],
) -> bool:
    """Determina si el usuario autenticado es la contraparte ofertante/voluntaria del match."""
    if not usuario:
        return False
    uid = usuario.get("id")
    m_vol_id = match_obj.get("voluntario_id")
    if uid and m_vol_id == uid:
        return True
    if uid and m_vol_id:
        vol = next((v for v in voluntarios if v.get("id") == m_vol_id), None)
        if vol and vol.get("usuario_id") == uid:
            return True
    u_nombre = (usuario.get("nombre") or "").strip().lower()
    m_nombre = (match_obj.get("voluntario_nombre") or "").strip().lower()
    return bool(u_nombre and m_nombre and u_nombre == m_nombre)


def _resolver_coordenadas(lat: float | None, lng: float | None) -> tuple[float, float]:
    """Usa las coordenadas enviadas o el centro configurado del barrio."""
    centro = repo.obtener_centro_barrio()
    lat_res = float(lat) if lat is not None else centro["lat"]
    lng_res = float(lng) if lng is not None else centro["lng"]
    return lat_res, lng_res


@app.websocket("/ws/barrio")
async def websocket_barrio(websocket: WebSocket) -> None:
    """Canal WebSocket liviano para sincronizar avisos de cambio en tiempo real."""
    await ws_manager.connect(websocket)
    try:
        await websocket.send_json(
            {
                "event": "connected",
                "resumen": "Conectado a BarrioVivo AI en tiempo real",
                "entidad_id": None,
            }
        )
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
    except Exception:
        ws_manager.disconnect(websocket)


@app.get("/")
def root() -> dict[str, str]:
    """Endpoint raíz informativo."""
    return {
        "servicio": "BarrioVivo AI",
        "estado": "activo",
        "docs": "/docs",
    }


@app.get("/health")
def health() -> dict[str, str]:
    """Verificación de salud del servicio."""
    return {"status": "ok"}


@app.get("/api/estado-comunidad")
def obtener_estado_comunidad() -> dict[str, Any]:
    """Retorna el estado público de la red vecinal (sin teléfonos, salud ni PINs)."""
    return _estado_publico_resuelto()


# --- Autenticación Ligera (PIN + Bearer Token HMAC) ---


@app.post("/api/auth/login")
def login(payload: LoginRequest) -> dict[str, Any]:
    """Valida correo + PIN y emite un token Bearer firmado."""
    usuario = repo.obtener_usuario_por_email(payload.email)
    if usuario is None or not verificar_pin(payload.pin, usuario.get("pin_hash")):
        raise HTTPException(status_code=401, detail="Correo o PIN incorrecto.")

    token = crear_token(usuario["id"])
    return {
        "status": "ok",
        "token": token,
        "usuario": _sanitizar_usuario(usuario),
    }


@app.get("/api/auth/me")
def me(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    """Verifica el token Bearer sin bloquear con 401 si no hay sesión activa."""
    token = extraer_bearer(authorization)
    payload = verificar_token(token)
    usuario = repo.obtener_usuario(payload["sub"]) if payload and payload.get("sub") else None
    if usuario is None:
        return {"autenticado": False, "usuario": None}
    return {"autenticado": True, "usuario": _sanitizar_usuario(usuario)}


@app.get("/api/auth/demo-users")
def listar_usuarios_demo() -> dict[str, Any]:
    """Expone las 2 cuentas demo habilitadas para pruebas locales (desactivable en prod)."""
    if os.getenv("NEXO_DISABLE_DEMO_USERS", "false").strip().lower() == "true":
        return {"demo_habilitado": False, "usuarios_demo": []}

    estado = repo.obtener_estado_completo()
    demos = []
    for u in estado.get("usuarios", []):
        if u.get("es_demo"):
            demos.append(
                {
                    "id": u["id"],
                    "nombre": u["nombre"],
                    "email": u.get("email", ""),
                    "pin_demo": "1234",
                    "rol_demo": u.get("rol_demo")
                    or (
                        "Voluntario / Ofertante"
                        if u.get("capacidades")
                        else "Receptor / Adulto Mayor"
                    ),
                    "descripcion": u.get("descripcion", ""),
                    "direccion_ref": u.get("direccion_ref", ""),
                    "avatar_color": u.get("avatar_color", "#0f172a"),
                    "necesidades": u.get("necesidades", []),
                    "capacidades": u.get("capacidades", []),
                    "rating": float(u.get("rating", 5.0)),
                }
            )
    return {"demo_habilitado": True, "usuarios_demo": demos}


# --- Modelo Relacional y Exportación AWS ---


@app.get("/api/export/aws-resumen")
def resumen_export_aws() -> dict[str, Any]:
    """Retorna métricas del modelo relacional actual y objetivos soportados en AWS."""
    estado = repo.obtener_estado_completo()
    integridad = (
        repo.verificar_integridad_relacional()
        if hasattr(repo, "verificar_integridad_relacional")
        else None
    )
    tablas = {
        "barrios": 1,
        "usuarios": len(estado.get("usuarios", [])),
        "voluntarios": len(estado.get("voluntarios", [])),
        "adultos_mayores": len(estado.get("adultos_mayores", [])),
        "comercios": len(estado.get("comercios", [])),
        "ofertas_alimentos": len(estado.get("ofertas_alimentos", [])),
        "ofertas_trabajo": len(estado.get("ofertas_trabajo", [])),
        "solicitudes": len(estado.get("solicitudes_activas", [])),
        "matches": len(estado.get("matches", [])),
        "calificaciones": len(estado.get("calificaciones", [])),
        "emergencias": len(estado.get("emergencias_activas", [])),
        "notificaciones": len(estado.get("notificaciones", [])),
        "acciones_coordinadas": len(estado.get("acciones_coordinadas", [])),
        "mensajes_match": len(estado.get("mensajes_match", [])),
        "emergencia_confirmaciones": len(estado.get("emergencia_confirmaciones", [])),
    }
    return {
        "motor_activo": os.getenv("REPO_BACKEND", "sqlite").strip().lower(),
        "integridad_fk_ok": integridad["integridad_fk_ok"] if integridad else True,
        "archivo_bd": integridad["archivo"] if integridad else str(getattr(repo, "db_path", "")),
        "tablas": tablas,
        "servicios_aws_destino": [
            "Amazon RDS / Aurora PostgreSQL (schema_aws.sql)",
            "Amazon DynamoDB (dynamodb_batch_write.json)",
            "Amazon Cognito User Pool (cognito_users_import.csv)",
            "Amazon S3 (s3_uploads_manifest.json)",
            "Amazon SageMaker + Amazon Bedrock + AWS Lambda (infra/template.yaml)",
        ],
    }


@app.post("/api/export/aws-generar")
def generar_export_aws(
    _usuario_auth: dict[str, Any] | None = Depends(usuario_autenticado_opcional),
) -> dict[str, Any]:
    """Genera el paquete completo de migración a AWS en `infra/exports/` (o `/tmp` en Lambda)."""
    from scripts.export_to_aws import exportar_bundle_aws

    estado = repo.obtener_estado_completo()
    out_dir = Path("/tmp/nexovecinal_exports") if os.getenv("AWS_LAMBDA_FUNCTION_NAME") else None
    try:
        manifest = exportar_bundle_aws(
            estado, output_dir=out_dir, uploads_dir=ALIMENTOS_UPLOADS_DIR
        )
    except OSError:
        manifest = exportar_bundle_aws(
            estado,
            output_dir=Path("/tmp/nexovecinal_exports"),
            uploads_dir=ALIMENTOS_UPLOADS_DIR,
        )
    return {
        "status": "ok",
        "mensaje": "Paquete AWS generado (RDS PostgreSQL, DynamoDB, Cognito y S3).",
        "manifest": manifest,
    }


# --- Reinicio de Demo ---


@app.post("/api/demo/reiniciar")
async def reiniciar_demo(
    _usuario_auth: dict[str, Any] | None = Depends(usuario_autenticado_opcional),
) -> dict[str, Any]:
    """Restaura `comunidad_db.json` desde el seed y elimina imágenes temporales subidas."""
    repo.reiniciar_demo()
    try:
        for archivo in ALIMENTOS_UPLOADS_DIR.glob("comida-*"):
            archivo.unlink(missing_ok=True)
    except OSError:
        logger.warning("Sistema de archivos de solo lectura al limpiar imágenes temporales.")
    await ws_manager.broadcast("demo_reiniciada", "Datos de demostración restaurados")
    return {
        "status": "ok",
        "mensaje": "Demo restaurada al estado inicial.",
        "estado_comunidad": _estado_publico_resuelto(),
    }


# --- Usuarios y Perfiles Duales ---


@app.get("/api/usuarios")
def listar_usuarios() -> dict[str, Any]:
    """Lista los perfiles públicos de vecinos registrados."""
    usuarios = [_sanitizar_usuario(u) for u in repo.listar_usuarios()]
    return {"usuarios": usuarios, "total": len(usuarios)}


@app.post("/api/usuarios")
def guardar_usuario(payload: UsuarioPerfilRequest) -> dict[str, Any]:
    """Crea o actualiza el perfil de un vecino y devuelve un token para su sesión."""
    usuario = repo.guardar_usuario(payload.model_dump())
    token = crear_token(usuario["id"])
    return {
        "status": "ok",
        "token": token,
        "usuario": _sanitizar_usuario(usuario),
        "estado_comunidad": _estado_publico_resuelto(),
    }


@app.get("/api/usuarios/{usuario_id}/historial")
def obtener_historial_usuario(usuario_id: str) -> dict[str, Any]:
    """Retorna reseñas recibidas, métricas de confianza y actividad histórica del vecino."""
    try:
        return repo.obtener_historial_usuario(usuario_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.put("/api/usuarios/{usuario_id}/notificaciones-config")
def actualizar_config_notificaciones(
    usuario_id: str,
    payload: PreferenciasNotificacionesRequest,
    usuario_auth: dict[str, Any] | None = Depends(usuario_autenticado_opcional),
) -> dict[str, Any]:
    """Actualiza preferencias de aviso de un vecino; `emergencias` siempre permanece activo."""
    if usuario_auth is not None and usuario_auth.get("id") != usuario_id:
        raise HTTPException(
            status_code=403,
            detail="Solo puedes modificar tus propias preferencias de notificación.",
        )
    datos = payload.model_dump()
    datos["emergencias"] = True
    try:
        actualizado = repo.actualizar_preferencias_notificaciones(usuario_id, datos)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return {
        "status": "ok",
        "mensaje": "Preferencias de notificación actualizadas (emergencias siempre activas).",
        "usuario": _sanitizar_usuario(actualizado),
        "preferencias_notificaciones": actualizado["preferencias_notificaciones"],
        "estado_comunidad": _estado_publico_resuelto(),
    }


@app.post("/api/usuarios/{usuario_id}/notificaciones/marcar-leidas")
def marcar_notificaciones_leidas(
    usuario_id: str,
    usuario_auth: dict[str, Any] | None = Depends(usuario_autenticado_opcional),
) -> dict[str, Any]:
    """Marca como leídas todas las notificaciones del vecino."""
    if usuario_auth is not None and usuario_auth.get("id") != usuario_id:
        raise HTTPException(
            status_code=403,
            detail="Solo puedes marcar tus propias notificaciones.",
        )
    total = repo.marcar_notificaciones_leidas(usuario_id)
    return {
        "status": "ok",
        "marcadas": total,
        "estado_comunidad": _estado_publico_resuelto(),
    }


# --- Micro-Trabajos Vecinales con Pago Estimado ---


@app.get("/api/trabajos")
def listar_trabajos(
    lat: float | None = None,
    lng: float | None = None,
    radio_metros: int | None = None,
) -> dict[str, Any]:
    """Lista oportunidades de trabajo vecinales ordenadas por disponibilidad y cercanía."""
    ofertas = repo.listar_ofertas_trabajo(lat=lat, lng=lng, radio_metros=radio_metros)
    return {"trabajos": ofertas, "total": len(ofertas)}


@app.post("/api/trabajos")
async def publicar_trabajo(
    payload: NuevaOfertaTrabajoRequest,
    usuario_auth: dict[str, Any] | None = Depends(usuario_autenticado_opcional),
) -> dict[str, Any]:
    """Publica una oportunidad de trabajo georreferenciada con pago estimado."""
    lat_res, lng_res = _resolver_coordenadas(payload.lat, payload.lng)
    pub_id = usuario_auth["id"] if usuario_auth else payload.publicado_por_id
    pub_nombre = usuario_auth["nombre"] if usuario_auth else payload.publicado_por_nombre

    oferta = repo.registrar_oferta_trabajo(
        {
            "titulo": payload.titulo,
            "descripcion": payload.descripcion,
            "categoria": payload.categoria,
            "pago_estimado": payload.pago_estimado,
            "modalidad_pago": payload.modalidad_pago,
            "direccion_ref": payload.direccion_ref,
            "lat": lat_res,
            "lng": lng_res,
            "publicado_por_id": pub_id,
            "publicado_por_nombre": pub_nombre,
        }
    )
    pago_fmt = f"${int(oferta['pago_estimado']):,}".replace(",", ".")
    notifs_trab = repo.notificar_vecinos_por_preferencia(
        tipo_oportunidad="trabajos",
        titulo=f"💼 Nueva oportunidad laboral: {oferta['titulo']} ({pago_fmt})",
        mensaje=(
            f"{oferta['publicado_por_nombre']} publicó un trabajo en {oferta['direccion_ref']}. "
            f"Revisa el historial y postula desde Trabajos."
        ),
        lat=lat_res,
        lng=lng_res,
        autor_id=pub_id,
        prioridad="media",
    )
    await ws_manager.broadcast(
        "trabajo_publicado",
        f"Nueva oportunidad de trabajo: {oferta['titulo']} ({pago_fmt})",
        oferta["id"],
        categoria_notif="trabajos",
    )
    return {
        "status": "ok",
        "mensaje": "Oportunidad de trabajo publicada en el barrio.",
        "trabajo": oferta,
        "notificaciones_generadas": notifs_trab,
        "estado_comunidad": _estado_publico_resuelto(),
    }


@app.post("/api/trabajos/{trabajo_id}/postular")
async def postular_a_trabajo(
    trabajo_id: str,
    payload: PostularTrabajoRequest,
    usuario_auth: dict[str, Any] | None = Depends(usuario_autenticado_opcional),
) -> dict[str, Any]:
    """Postula a un trabajo creando un match bilateral para que quien dio el trabajo decida."""
    lat_res, lng_res = _resolver_coordenadas(payload.lat, payload.lng)
    post_id = usuario_auth["id"] if usuario_auth else payload.postulante_id
    post_nombre = usuario_auth["nombre"] if usuario_auth else payload.postulante_nombre
    try:
        resultado = repo.postular_trabajo(
            trabajo_id,
            {
                "postulante_id": post_id,
                "postulante_nombre": post_nombre,
                "mensaje_postulacion": payload.mensaje_postulacion,
                "lat": lat_res,
                "lng": lng_res,
            },
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    mensaje = (
        f"{post_nombre} postuló al trabajo «{resultado['trabajo']['titulo']}». "
        f"Revisa su historial para aceptar o rechazar."
    )
    await ws_manager.broadcast("match_actualizado", mensaje, resultado["match"]["id"])
    return {
        "status": "ok",
        "mensaje": mensaje,
        **resultado,
        "estado_comunidad": _estado_publico_resuelto(),
    }


# --- Alimentos estilo Uber Eats ---


@app.get("/api/alimentos")
def listar_alimentos(
    lat: float | None = None,
    lng: float | None = None,
    radio_metros: int | None = None,
) -> dict[str, Any]:
    """Lista las ofertas de comida disponibles con distancia, vigencia y tiempo caminando."""
    ofertas = [
        _serializar_oferta_alimento(o)
        for o in repo.listar_ofertas_alimentos(lat=lat, lng=lng, radio_metros=radio_metros)
    ]
    return {"ofertas": ofertas, "total": len(ofertas)}


@app.post("/api/alimentos")
async def publicar_alimento(
    titulo: str = Form(...),
    descripcion: str = Form(""),
    cantidad_raciones: int = Form(5),
    porciones_disponibles: int | None = Form(None),
    modalidad: Literal["gratis", "bajo_costo"] = Form("gratis"),
    precio_simbolico: int = Form(0),
    estado_alimento: Literal["cruda_insumos", "lista_para_servir"] = Form("lista_para_servir"),
    disponible_hasta: str = Form("Hoy hasta las 20:30"),
    hora_limite_retiro: str | None = Form(None),
    ofertante_id: str | None = Form(None),
    ofertante_nombre: str = Form("Vecino ofertante"),
    direccion_ref: str = Form("Sector del barrio"),
    lat: float | None = Form(None),
    lng: float | None = Form(None),
    radio_notificacion: int = Form(1000),
    imagen: UploadFile | None = File(None),
    usuario_auth: dict[str, Any] | None = Depends(usuario_autenticado_opcional),
) -> dict[str, Any]:
    """Publica una oferta de comida validando imagen raster <= 5 MB y notifica a vecinos cercanos."""
    lat_res, lng_res = _resolver_coordenadas(lat, lng)
    ofertante_id_res = usuario_auth["id"] if usuario_auth else ofertante_id
    ofertante_nombre_res = usuario_auth["nombre"] if usuario_auth else ofertante_nombre
    porciones_res = porciones_disponibles if porciones_disponibles is not None else cantidad_raciones
    hora_limite_res = (hora_limite_retiro or disponible_hasta).strip()

    imagen_url = (
        "/uploads/alimentos/almuerzo_casero.svg"
        if estado_alimento == "lista_para_servir"
        else "/uploads/alimentos/canasta_verduras.svg"
    )

    moderacion_estado = "aprobada_local"
    if imagen is not None and imagen.filename:
        raw_bytes = await imagen.read(MAX_IMAGE_BYTES + 1)
        ext = _validar_imagen_subida(raw_bytes, imagen.content_type)
        moderacion_estado = _moderar_imagen_rekognition(raw_bytes)
        nombre_archivo = f"comida-{uuid.uuid4().hex[:8]}{ext}"
        imagen_url = _guardar_imagen(nombre_archivo, raw_bytes, imagen.content_type)

    oferta = repo.registrar_oferta_alimento(
        {
            "titulo": titulo,
            "descripcion": descripcion,
            "cantidad_raciones": porciones_res,
            "porciones_disponibles": porciones_res,
            "modalidad": modalidad,
            "precio_simbolico": precio_simbolico,
            "estado_alimento": estado_alimento,
            "disponible_hasta": hora_limite_res,
            "hora_limite_retiro": hora_limite_res,
            "imagen_url": imagen_url,
            "moderacion_estado": moderacion_estado,
            "ofertante_id": ofertante_id_res,
            "ofertante_nombre": ofertante_nombre_res,
            "direccion_ref": direccion_ref,
            "lat": lat_res,
            "lng": lng_res,
        }
    )

    usuarios = repo.listar_usuarios()
    vecinos_alimentacion: list[dict[str, Any]] = []
    for u in usuarios:
        if ofertante_id_res and u.get("id") == ofertante_id_res:
            continue
        prefs = normalizar_preferencias_notificaciones(u.get("preferencias_notificaciones"))
        if not prefs.get("alimentos", True):
            continue
        u_lat = float(u.get("lat", lat_res))
        u_lng = float(u.get("lng", lng_res))
        dist = calcular_distancia_metros(lat_res, lng_res, u_lat, u_lng)
        limite_radio = min(radio_notificacion, int(prefs.get("radio_aviso_metros", 1000)))
        necesidades_norm = [n.lower() for n in u.get("necesidades", [])]
        interesa = any("aliment" in n for n in necesidades_norm) or prefs.get("alimentos", True)
        if interesa and dist <= limite_radio:
            copia = dict(u)
            copia["distancia_metros"] = dist
            vecinos_alimentacion.append(copia)
    vecinos_alimentacion.sort(key=lambda item: item["distancia_metros"])

    sagemaker_raw = predecir_necesidades_barrio(
        {
            "temperatura": 18.0,
            "lluvia": 0,
            "hora_del_dia": 19,
            "dia_semana": 3,
            "dias_sin_contacto_mayor": 2,
            "cierre_comercio_proximo": 1,
            "solicitudes_abiertas": len(vecinos_alimentacion) + 2,
        }
    )
    notificaciones = generar_notificaciones_alimento(oferta, vecinos_alimentacion, sagemaker_raw)
    repo.registrar_notificaciones(notificaciones)

    await ws_manager.broadcast(
        "alimento_publicado",
        f"Nueva oferta de comida: {oferta['titulo']} ({oferta['ofertante_nombre']})",
        oferta["id"],
        categoria_notif="alimentos",
    )

    return {
        "status": "ok",
        "oferta": _serializar_oferta_alimento(oferta),
        "notificaciones_generadas": notificaciones,
        "sagemaker_raw": sagemaker_raw,
        "estado_comunidad": _estado_publico_resuelto(),
    }


@app.post("/api/alimentos/{alimento_id}/solicitar")
async def solicitar_alimento(
    alimento_id: str,
    payload: SolicitarAlimentoRequest,
    usuario_auth: dict[str, Any] | None = Depends(usuario_autenticado_opcional),
) -> dict[str, Any]:
    """Solicita una ración de comida vigente y genera el match bilateral con el ofertante."""
    lat_res, lng_res = _resolver_coordenadas(payload.lat, payload.lng)
    solicitante_id = usuario_auth["id"] if usuario_auth else payload.solicitante_id
    solicitante_nombre = usuario_auth["nombre"] if usuario_auth else payload.solicitante_nombre.strip()

    try:
        resultado = repo.solicitar_alimento(
            alimento_id=alimento_id,
            solicitante_id=solicitante_id,
            solicitante_nombre=solicitante_nombre,
            lat=lat_res,
            lng=lng_res,
            direccion_ref=payload.direccion_ref,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    mensaje = (
        f"Solicitud enviada a {resultado['oferta']['ofertante_nombre']}. "
        f"Esperando aceptación para coordinar entrega."
    )
    await ws_manager.broadcast("match_actualizado", mensaje, resultado["match"]["id"])

    return {
        "status": "ok",
        "mensaje": mensaje,
        "oferta": _serializar_oferta_alimento(resultado["oferta"]),
        "match": resultado["match"],
        "estado_comunidad": _estado_publico_resuelto(),
    }


# --- Simulador ML / Copiloto / Requerimientos ---


@app.post("/api/simular-copiloto")
def simular_copiloto(payload: ContextoBarrioRequest) -> dict[str, Any]:
    """Ejecuta SageMaker -> filtrado Haversine por `radio_metros` -> Bedrock."""
    contexto = payload.model_dump()
    lat, lng = _resolver_coordenadas(payload.lat, payload.lng)
    estado_filtrado = repo.filtrar_entidades_por_radio(lat, lng, payload.radio_metros)

    sagemaker_raw = predecir_necesidades_barrio(contexto)
    bedrock_plan = generar_plan_comunitario(
        sagemaker_raw,
        estado_filtrado,
        contexto,
        radio_metros=payload.radio_metros,
    )

    publico = repo.obtener_estado_publico()
    ids_vol = {v["id"] for v in estado_filtrado["voluntarios"]}
    ids_am = {a["id"] for a in estado_filtrado["adultos_mayores"]}
    ids_com = {c["id"] for c in estado_filtrado["comercios"]}

    return {
        "contexto": contexto,
        "filtro_geo": estado_filtrado["filtro_geo"],
        "entidades_en_radio": {
            "voluntarios": [v for v in publico["voluntarios"] if v["id"] in ids_vol],
            "adultos_mayores": [a for a in publico["adultos_mayores"] if a["id"] in ids_am],
            "comercios": [c for c in publico["comercios"] if c["id"] in ids_com],
            "solicitudes_activas": estado_filtrado["solicitudes_activas"],
            "emergencias_activas": estado_filtrado["emergencias_activas"],
        },
        "sagemaker_raw": sagemaker_raw,
        "bedrock_plan": bedrock_plan,
    }


@app.post("/api/pedido-libre")
async def procesar_pedido_libre(payload: PedidoLibreRequest) -> dict[str, Any]:
    """Interpreta texto informal: emergencia en difusión general o match bilateral en radio."""
    texto_limpio = payload.texto.strip()
    if not texto_limpio:
        raise HTTPException(status_code=400, detail="El texto del pedido no puede estar vacío.")

    lat, lng = _resolver_coordenadas(payload.lat, payload.lng)
    punto_ref = (
        {
            "lat": lat,
            "lng": lng,
            "solicitante": payload.solicitante,
            "direccion_ref": payload.direccion_ref or "Punto de búsqueda actual",
        }
        if payload.lat is not None and payload.lng is not None
        else None
    )

    estado_filtrado = repo.filtrar_entidades_por_radio(lat, lng, payload.radio_metros)
    resultado = interpretar_pedido_libre(
        texto_limpio,
        estado_filtrado,
        punto_referencia=punto_ref,
        radio_metros=payload.radio_metros,
        pilar_forzado=payload.pilar_sugerido,
    )

    emergencia_registrada = None
    solicitud_registrada = None

    if payload.registrar_en_bd:
        if resultado.get("es_emergencia"):
            emg_info = resultado["emergencia_detectada"]
            mayores_zona = repo.filtrar_entidades_por_radio(lat, lng, 1000)["adultos_mayores"]
            protocolo = generar_protocolo_emergencia(
                {"tipo": emg_info["tipo"], "direccion_ref": payload.direccion_ref or "Sector del barrio"},
                mayores_zona,
            )
            emergencia_registrada = repo.registrar_emergencia(
                {
                    "tipo": emg_info["tipo"],
                    "etiqueta": emg_info["etiqueta"],
                    "titulo": emg_info["titulo"],
                    "descripcion": texto_limpio,
                    "reportado_por": payload.solicitante,
                    "direccion_ref": payload.direccion_ref or "Sector del barrio",
                    "lat": lat,
                    "lng": lng,
                    "protocolo": protocolo,
                    "adultos_mayores_en_zona": protocolo["adultos_mayores_priorizados"],
                }
            )
        else:
            pilar_principal = resultado["pilares_detectados"][0]
            urgencia = "alta" if len(resultado["pilares_detectados"]) > 1 else "media"
            solicitud_registrada = repo.registrar_solicitud(
                {
                    "pilar": pilar_principal,
                    "solicitante": payload.solicitante,
                    "descripcion": texto_limpio,
                    "urgencia": urgencia,
                    "lat": lat,
                    "lng": lng,
                    "direccion_ref": payload.direccion_ref or "Punto marcado en el mapa",
                }
            )

    if emergencia_registrada:
        repo.notificar_vecinos_por_preferencia(
            tipo_oportunidad="emergencias",
            titulo=f"🚨 Alerta obligatoria ({emergencia_registrada['etiqueta']}): {emergencia_registrada['titulo']}",
            mensaje=f"{emergencia_registrada['direccion_ref']}. {emergencia_registrada['descripcion']}",
            lat=lat,
            lng=lng,
            emergencia_id=emergencia_registrada["id"],
            prioridad="alta",
        )
        await ws_manager.broadcast(
            "emergencia_creada",
            f"ALERTA ({emergencia_registrada['etiqueta']}): {emergencia_registrada['titulo']}",
            emergencia_registrada["id"],
            categoria_notif="emergencias",
        )
    elif solicitud_registrada:
        clave_pilar = _clave_notif_pilar(solicitud_registrada.get("pilar"))
        repo.notificar_vecinos_por_preferencia(
            tipo_oportunidad=clave_pilar,
            titulo=f"🤝 Oportunidad de apoyo ({solicitud_registrada['pilar']})",
            mensaje=f"{solicitud_registrada['solicitante']} en {solicitud_registrada['direccion_ref']}: {solicitud_registrada['descripcion']}",
            lat=lat,
            lng=lng,
            prioridad="alta" if solicitud_registrada.get("urgencia") == "alta" else "media",
        )
        await ws_manager.broadcast(
            "requerimiento_creado",
            f"Nuevo requerimiento ({solicitud_registrada['pilar']}) en {solicitud_registrada['direccion_ref']}",
            solicitud_registrada["id"],
            categoria_notif=clave_pilar,
        )

    return {
        **resultado,
        "filtro_geo": estado_filtrado["filtro_geo"],
        "emergencia_registrada": emergencia_registrada,
        "solicitud_registrada": solicitud_registrada,
        "estado_comunidad": _estado_publico_resuelto(),
    }


@app.post("/api/requerimientos")
async def crear_requerimiento_geolocalizado(
    payload: NuevoRequerimientoRequest,
    usuario_auth: dict[str, Any] | None = Depends(usuario_autenticado_opcional),
) -> dict[str, Any]:
    """Guarda un nuevo requerimiento con coordenadas y dispara propuesta de match por cercanía."""
    solicitante = usuario_auth["nombre"] if usuario_auth else payload.solicitante.strip()
    requerimiento = repo.registrar_solicitud(
        {
            "pilar": payload.pilar,
            "solicitante": solicitante,
            "descripcion": payload.descripcion.strip(),
            "urgencia": payload.urgencia,
            "direccion_ref": payload.direccion_ref.strip() or "Punto marcado en el mapa",
            "lat": payload.lat,
            "lng": payload.lng,
        }
    )

    estado_filtrado = repo.filtrar_entidades_por_radio(
        payload.lat, payload.lng, payload.radio_metros
    )
    punto_ref = {
        "lat": payload.lat,
        "lng": payload.lng,
        "solicitante": requerimiento["solicitante"],
        "direccion_ref": requerimiento["direccion_ref"],
    }

    resultado = interpretar_pedido_libre(
        requerimiento["descripcion"],
        estado_filtrado,
        punto_referencia=punto_ref,
        radio_metros=payload.radio_metros,
        pilar_forzado=payload.pilar,
    )

    for accion in resultado["bedrock_plan"].get("acciones_recomendadas", []):
        if accion.get("pilar") == payload.pilar:
            accion["solicitud_id"] = requerimiento["id"]

    clave_req = _clave_notif_pilar(requerimiento.get("pilar"))
    notifs_req = repo.notificar_vecinos_por_preferencia(
        tipo_oportunidad=clave_req,
        titulo=f"🤝 Nueva oportunidad ({requerimiento['pilar']})",
        mensaje=f"{requerimiento['solicitante']} en {requerimiento['direccion_ref']}: {requerimiento['descripcion']}",
        lat=payload.lat,
        lng=payload.lng,
        autor_id=usuario_auth["id"] if usuario_auth else None,
        prioridad="alta" if payload.urgencia == "alta" else "media",
    )

    await ws_manager.broadcast(
        "requerimiento_creado",
        f"Nueva solicitud de {requerimiento['pilar']} en {requerimiento['direccion_ref']}",
        requerimiento["id"],
        categoria_notif=clave_req,
    )

    return {
        "status": "ok",
        "requerimiento": requerimiento,
        "notificaciones_generadas": notifs_req,
        "filtro_geo": estado_filtrado["filtro_geo"],
        "sagemaker_raw": resultado["sagemaker_raw"],
        "bedrock_plan": resultado["bedrock_plan"],
        "estado_comunidad": _estado_publico_resuelto(),
    }


# --- Matches Bilaterales y Calificaciones Bidireccionales ---


@app.get("/api/matches")
def listar_matches() -> dict[str, Any]:
    """Lista los matches bilaterales del barrio (vista pública)."""
    matches = repo.obtener_estado_publico().get("matches", [])
    return {"matches": matches, "total": len(matches)}


@app.post("/api/matches/proponer")
async def proponer_match(
    payload: ProponerMatchRequest,
    usuario_auth: dict[str, Any] | None = Depends(usuario_autenticado_opcional),
) -> dict[str, Any]:
    """Crea un match en estado `pendiente_aceptacion` esperando respuesta de la contraparte."""
    datos = payload.model_dump()
    if usuario_auth:
        datos["solicitante_id"] = usuario_auth["id"]
    match_creado = repo.crear_match(datos)
    mensaje = f"Propuesta enviada a {match_creado['voluntario_nombre']}. Esperando su aceptación."
    await ws_manager.broadcast("match_actualizado", mensaje, match_creado["id"])
    return {
        "status": "ok",
        "mensaje": mensaje,
        "match": match_creado,
        "estado_comunidad": _estado_publico_resuelto(),
    }


@app.post("/api/matches/{match_id}/responder")
async def responder_match(
    match_id: str,
    payload: ResponderMatchRequest,
    usuario_auth: dict[str, Any] | None = Depends(usuario_autenticado_opcional),
) -> dict[str, Any]:
    """Procesa la aceptación o rechazo de la contraparte; en rechazo reasigna automáticamente."""
    match_actual = repo.obtener_match(match_id)
    if match_actual is None:
        raise HTTPException(status_code=404, detail=f"Match '{match_id}' no encontrado.")

    if usuario_auth is not None and not _es_ofertante_o_voluntario_match(
        match_actual, usuario_auth, repo.listar_voluntarios()
    ):
        raise HTTPException(
            status_code=403,
            detail=(
                f"Solo {match_actual.get('voluntario_nombre', 'el voluntario asignado')} "
                "puede aceptar o rechazar este match."
            ),
        )

    nuevo_candidato = None
    if payload.decision == "rechazar" and payload.reasignar_automaticamente:
        centro = repo.obtener_centro_barrio()
        dest_lat = match_actual.get("lat_destino") or centro["lat"]
        dest_lng = match_actual.get("lng_destino") or centro["lng"]
        en_radio = repo.filtrar_entidades_por_radio(
            float(dest_lat), float(dest_lng), payload.radio_metros
        )

        excluidos = set(match_actual.get("voluntarios_rechazados") or [])
        if match_actual.get("voluntario_id"):
            excluidos.add(match_actual["voluntario_id"])

        sig_vol, sig_dist = buscar_siguiente_voluntario(
            match_actual.get("pilar", "Cuidado Mayor"),
            en_radio["voluntarios"],
            excluidos,
            target_lat=float(dest_lat),
            target_lng=float(dest_lng),
        )
        if sig_vol is not None:
            nuevo_candidato = {"voluntario": sig_vol, "distancia_metros": sig_dist or 0}

    resultado = repo.responder_match(
        match_id=match_id,
        decision=payload.decision,
        motivo=payload.motivo,
        nuevo_candidato=nuevo_candidato,
    )

    if payload.decision == "aceptar":
        mensaje = f"Match confirmado: {resultado['match']['voluntario_nombre']} aceptó el apoyo."
    elif resultado["match_reasignado"]:
        mensaje = (
            f"{resultado['match']['voluntario_nombre']} no pudo asistir. "
            f"Reasignado automáticamente a {resultado['match_reasignado']['voluntario_nombre']} "
            f"({resultado['match_reasignado']['distancia_metros']} m)."
        )
    else:
        mensaje = (
            f"{resultado['match']['voluntario_nombre']} rechazó la propuesta y no hay más "
            f"voluntarios disponibles dentro de {payload.radio_metros} m."
        )

    await ws_manager.broadcast("match_actualizado", mensaje, match_id)
    return {
        "status": "ok",
        "mensaje": mensaje,
        "match": resultado["match"],
        "match_reasignado": resultado["match_reasignado"],
        "estado_comunidad": _estado_publico_resuelto(),
    }


@app.post("/api/matches/{match_id}/finalizar")
async def finalizar_match(
    match_id: str,
    _usuario_auth: dict[str, Any] | None = Depends(usuario_autenticado_opcional),
) -> dict[str, Any]:
    """Finaliza un match completado para dar paso a la calificación bidireccional."""
    try:
        match_obj = repo.finalizar_match(match_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    mensaje = "Ayuda finalizada. ¡Ya pueden calificarse mutuamente!"
    await ws_manager.broadcast("match_actualizado", mensaje, match_id)
    return {
        "status": "ok",
        "mensaje": mensaje,
        "match": match_obj,
        "estado_comunidad": _estado_publico_resuelto(),
    }


@app.get("/api/matches/{match_id}/mensajes")
def listar_mensajes_match(match_id: str) -> dict[str, Any]:
    """Lista los mensajes del chat interno de un match (sin exponer teléfonos)."""
    if repo.obtener_match(match_id) is None:
        raise HTTPException(status_code=404, detail=f"Match '{match_id}' no encontrado.")
    return {
        "match_id": match_id,
        "mensajes": repo.listar_mensajes_match(match_id),
    }


@app.post("/api/matches/{match_id}/mensajes")
async def enviar_mensaje_match(
    match_id: str,
    payload: NuevoMensajeMatchRequest,
    usuario_auth: dict[str, Any] | None = Depends(usuario_autenticado_opcional),
) -> dict[str, Any]:
    """Publica un mensaje en el chat interno del match y notifica por WebSocket."""
    match_actual = repo.obtener_match(match_id)
    if match_actual is None:
        raise HTTPException(status_code=404, detail=f"Match '{match_id}' no encontrado.")

    rol_remitente = "vecino"
    if usuario_auth is not None:
        if _es_ofertante_o_voluntario_match(match_actual, usuario_auth, repo.listar_voluntarios()):
            rol_remitente = "entregador"
        elif usuario_auth.get("id") == match_actual.get("solicitante_id") or (
            (usuario_auth.get("nombre") or "").strip().lower()
            == (match_actual.get("destinatario") or "").strip().lower()
        ):
            rol_remitente = "receptor"

    remitente_nombre = (
        usuario_auth["nombre"]
        if usuario_auth
        else (payload.remitente_nombre or match_actual.get("destinatario") or "Vecino/a")
    )
    msg = repo.registrar_mensaje_match(
        match_id,
        {
            "remitente_id": usuario_auth["id"] if usuario_auth else None,
            "remitente_nombre": remitente_nombre,
            "rol_remitente": rol_remitente,
            "texto": payload.texto,
        },
    )
    await ws_manager.broadcast(
        "mensaje_match",
        f"Mensaje de {msg['remitente_nombre']} en «{match_actual['titulo']}»",
        match_id,
    )
    return {
        "status": "ok",
        "mensaje_enviado": msg,
        "mensajes": repo.listar_mensajes_match(match_id),
        "estado_comunidad": _estado_publico_resuelto(),
    }


@app.post("/api/calificaciones")
async def registrar_calificacion(
    payload: NuevaCalificacionRequest,
    usuario_auth: dict[str, Any] | None = Depends(usuario_autenticado_opcional),
) -> dict[str, Any]:
    """Registra una calificación bidireccional (1-5 estrellas) y recalcula promedio."""
    datos = payload.model_dump()
    if usuario_auth:
        datos["evaluador_nombre"] = usuario_auth["nombre"]
    try:
        res = repo.registrar_calificacion(datos)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if res.get("usuario_actualizado"):
        res["usuario_actualizado"] = _sanitizar_usuario(res["usuario_actualizado"])

    mensaje = f"Calificación de {payload.estrellas} estrellas registrada para {payload.evaluado_nombre}."
    await ws_manager.broadcast("calificacion_creada", mensaje, res["calificacion"]["id"])
    return {
        "status": "ok",
        "mensaje": mensaje,
        **res,
        "estado_comunidad": _estado_publico_resuelto(),
    }


# --- Emergencias Generales con Protocolo Bedrock ---


@app.get("/api/emergencias")
def listar_emergencias(
    response: Response,
    lat: float | None = None,
    lng: float | None = None,
) -> dict[str, Any]:
    """Retorna todas las emergencias generales activas más recientes primero (sin caché)."""
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate"
    emergencias = repo.listar_emergencias(solo_activas=True)
    if lat is not None and lng is not None:
        for emg in emergencias:
            if emg.get("lat") is not None and emg.get("lng") is not None:
                emg["distancia_metros"] = calcular_distancia_metros(
                    lat, lng, float(emg["lat"]), float(emg["lng"])
                )
    return {"emergencias_activas": emergencias, "total": len(emergencias)}


@app.post("/api/emergencias")
async def crear_emergencia_general(
    payload: NuevaEmergenciaRequest,
    usuario_auth: dict[str, Any] | None = Depends(usuario_autenticado_opcional),
) -> dict[str, Any]:
    """Publica emergencia en difusión general con protocolo y adultos mayores en zona."""
    meta = CATALOGO_EMERGENCIAS[payload.tipo]
    lat, lng = _resolver_coordenadas(payload.lat, payload.lng)

    mayores_en_zona = repo.filtrar_entidades_por_radio(lat, lng, 1000)["adultos_mayores"]
    protocolo = generar_protocolo_emergencia(
        {
            "tipo": payload.tipo,
            "direccion_ref": payload.direccion_ref.strip() or "Sector del barrio",
        },
        mayores_en_zona,
    )

    reportado_por = usuario_auth["nombre"] if usuario_auth else (payload.reportado_por.strip() or "Vecino/a del barrio")
    emergencia = repo.registrar_emergencia(
        {
            "reportado_por_usuario_id": usuario_auth["id"] if usuario_auth else None,
            "tipo": payload.tipo,
            "etiqueta": meta["etiqueta"],
            "titulo": (payload.titulo or meta["titulo_base"]).strip(),
            "descripcion": payload.descripcion.strip(),
            "reportado_por": reportado_por,
            "direccion_ref": payload.direccion_ref.strip() or "Sector del barrio",
            "lat": lat,
            "lng": lng,
            "protocolo": protocolo,
            "adultos_mayores_en_zona": protocolo["adultos_mayores_priorizados"],
        }
    )
    notifs_emg = repo.notificar_vecinos_por_preferencia(
        tipo_oportunidad="emergencias",
        titulo=f"🚨 Alerta obligatoria ({meta['etiqueta']}): {emergencia['titulo']}",
        mensaje=f"{emergencia['direccion_ref']}. {emergencia['descripcion']}",
        lat=lat,
        lng=lng,
        autor_id=usuario_auth["id"] if usuario_auth else None,
        emergencia_id=emergencia["id"],
        prioridad="alta",
    )
    await ws_manager.broadcast(
        "emergencia_creada",
        f"ALERTA ({meta['etiqueta']}): {emergencia['titulo']}",
        emergencia["id"],
        categoria_notif="emergencias",
    )

    return {
        "status": "ok",
        "difusion": "general",
        "requiere_aceptacion": False,
        "emergencia": emergencia,
        "protocolo": protocolo,
        "adultos_mayores_en_zona": protocolo["adultos_mayores_priorizados"],
        "notificaciones_generadas": notifs_emg,
        "mensaje_difusion": (
            f"[ALERTA GENERAL - {meta['etiqueta'].upper()}] {emergencia['titulo']}. "
            f"Ubicación: {emergencia['direccion_ref']}. {emergencia['descripcion']}"
        ),
        "estado_comunidad": _estado_publico_resuelto(),
    }


@app.post("/api/emergencias/{emergencia_id}/confirmar-control")
async def confirmar_control_emergencia(
    emergencia_id: str,
    payload: ConfirmarEmergenciaRequest,
    usuario_auth: dict[str, Any] | None = Depends(usuario_autenticado_opcional),
) -> dict[str, Any]:
    """Confirma que la emergencia está controlada validando distancia <= 2 m en terreno."""
    datos = {
        "usuario_id": usuario_auth["id"] if usuario_auth else None,
        "usuario_nombre": (
            usuario_auth["nombre"]
            if usuario_auth
            else (payload.usuario_nombre or "Vecino/a en terreno")
        ),
        "lat": payload.lat,
        "lng": payload.lng,
    }
    try:
        res = repo.registrar_confirmacion_emergencia(
            emergencia_id, datos, radio_max_metros=2.0, umbral_cierre=2
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if res["resuelta"]:
        mensaje = (
            f"Emergencia «{res['emergencia']['titulo']}» confirmada como controlada "
            f"en terreno (a {res['distancia_metros']:.2f} m)."
        )
        await ws_manager.broadcast("emergencia_resuelta", mensaje, emergencia_id)
    else:
        mensaje = (
            f"Confirmación en terreno registrada a {res['distancia_metros']:.2f} m "
            f"({res['total_confirmaciones']}/{res['umbral_cierre']} vecinos requeridos para cerrar)."
        )
        await ws_manager.broadcast("emergencia_confirmada", mensaje, emergencia_id)

    return {
        "status": "ok",
        "mensaje": mensaje,
        **res,
        "estado_comunidad": _estado_publico_resuelto(),
    }


@app.post("/api/emergencias/{emergencia_id}/estoy-a-salvo")
async def marcar_vecino_a_salvo(
    emergencia_id: str,
    payload: VecinoASalvoRequest,
    usuario_auth: dict[str, Any] | None = Depends(usuario_autenticado_opcional),
) -> dict[str, Any]:
    """Incrementa el contador comunitario de vecinos seguros dentro del área de emergencia."""
    uid = usuario_auth["id"] if usuario_auth else None
    nombre = (
        usuario_auth["nombre"]
        if usuario_auth
        else (payload.usuario_nombre or "Vecino/a del barrio")
    )
    try:
        res = repo.registrar_vecino_a_salvo(emergencia_id, uid, nombre)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    mensaje = f"🛡️ {nombre} confirmó estar a salvo ({res['total_vecinos_a_salvo']} vecinos seguros)."
    await ws_manager.broadcast("vecino_a_salvo", mensaje, emergencia_id)
    return {
        "status": "ok",
        "mensaje": mensaje,
        **res,
        "estado_comunidad": _estado_publico_resuelto(),
    }


@app.post("/api/emergencias/{emergencia_id}/resolver")
async def resolver_emergencia(
    emergencia_id: str,
    _usuario_auth: dict[str, Any] | None = Depends(usuario_autenticado_opcional),
) -> dict[str, Any]:
    """Marca una emergencia general como controlada/resuelta."""
    try:
        emergencia = repo.resolver_emergencia(emergencia_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    mensaje = f"Emergencia '{emergencia['titulo']}' marcada como controlada."
    await ws_manager.broadcast("emergencia_resuelta", mensaje, emergencia_id)
    return {
        "status": "ok",
        "mensaje": mensaje,
        "emergencia": emergencia,
        "estado_comunidad": _estado_publico_resuelto(),
    }


@app.post("/api/coordinar-accion")
def coordinar_accion(
    payload: CoordinarAccionRequest,
    _usuario_auth: dict[str, Any] | None = Depends(usuario_autenticado_opcional),
) -> dict[str, Any]:
    """Marca una acción recomendada como coordinada y actualiza el repositorio."""
    accion = repo.marcar_accion_coordinada(payload.model_dump())
    return {
        "status": "ok",
        "mensaje": f"Coordinación activada con {accion['voluntario_nombre']}.",
        "accion": accion,
        "estado_comunidad": _estado_publico_resuelto(),
    }


try:
    from mangum import Mangum

    handler = Mangum(app, lifespan="off")
except ImportError:
    handler = None
