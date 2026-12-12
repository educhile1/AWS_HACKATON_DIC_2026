"""API REST + WebSocket en FastAPI para NexoVecinal AI.

Soporta vista estilo Uber/Uber Eats, tiempo real (`/ws/barrio`), roles duales,
publicación de alimentos con validación de imágenes (`/uploads/alimentos/`),
geolocalización Haversine, match bilateral con calificaciones y alertas urgentes.
"""

from __future__ import annotations

import sys
import uuid
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, File, Form, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

BACKEND_DIR = Path(__file__).resolve().parent
UPLOADS_DIR = BACKEND_DIR / "uploads"
ALIMENTOS_UPLOADS_DIR = UPLOADS_DIR / "alimentos"
ALIMENTOS_UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from services.bedrock_adapter import (  # noqa: E402
    CATALOGO_EMERGENCIAS,
    buscar_siguiente_voluntario,
    generar_notificaciones_alimento,
    generar_plan_comunitario,
    generar_protocolo_emergencia,
    interpretar_pedido_libre,
)
from services.repository import ComunidadRepository, calcular_distancia_metros  # noqa: E402
from services.sagemaker_adapter import predecir_necesidades_barrio  # noqa: E402
from services.ws_manager import ConnectionManager  # noqa: E402

app = FastAPI(
    title="NexoVecinal AI API",
    description="API comunitaria de apoyo mutuo: Uber/Uber Eats vecinal + WebSocket + SageMaker + Bedrock.",
    version="2.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/uploads", StaticFiles(directory=str(UPLOADS_DIR)), name="uploads")

repo = ComunidadRepository()
ws_manager = ConnectionManager()


def _validar_imagen_subida(content: bytes, content_type: str | None) -> str:
    """Valida tamaño <= 5 MB, MIME `image/*` y bytes mágicos; retorna extensión segura."""
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="El archivo de imagen está vacío.")
    if len(content) > MAX_IMAGE_BYTES:
        raise HTTPException(
            status_code=400,
            detail="La imagen supera el tamaño máximo permitido de 5 MB.",
        )

    ctype = (content_type or "").lower()
    if ctype and not ctype.startswith("image/"):
        raise HTTPException(
            status_code=400,
            detail="Solo se permiten archivos de imagen válidos (PNG, JPG, WEBP, GIF o SVG).",
        )

    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if content.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if content.startswith((b"GIF87a", b"GIF89a")):
        return ".gif"
    if content.startswith(b"RIFF") and content[8:12] == b"WEBP":
        return ".webp"

    head_text = content[:256].lstrip().lower()
    if head_text.startswith(b"<svg") or b"<svg" in head_text:
        return ".svg"

    raise HTTPException(
        status_code=400,
        detail="Formato de imagen no válido o corrupto. Usa PNG, JPG, WEBP, GIF o SVG.",
    )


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


class UsuarioPerfilRequest(BaseModel):
    """Perfil de usuario con roles duales (necesidades + capacidades)."""

    id: str | None = None
    nombre: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=4, max_length=160)
    descripcion: str = Field(default="", max_length=400)
    direccion_ref: str = Field(default="Villa Esperanza Norte", max_length=180)
    lat: float | None = Field(default=None, ge=-90.0, le=90.0)
    lng: float | None = Field(default=None, ge=-180.0, le=180.0)
    necesidades: list[str] = Field(default_factory=list)
    capacidades: list[str] = Field(default_factory=list)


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


def _resolver_coordenadas(lat: float | None, lng: float | None) -> tuple[float, float]:
    """Usa las coordenadas enviadas o el centro configurado del barrio."""
    centro = repo.obtener_centro_barrio()
    lat_res = float(lat) if lat is not None else centro["lat"]
    lng_res = float(lng) if lng is not None else centro["lng"]
    return lat_res, lng_res


@app.websocket("/ws/barrio")
async def websocket_barrio(websocket: WebSocket) -> None:
    """Canal WebSocket en tiempo real para sincronizar alimentos, matches y emergencias."""
    await ws_manager.connect(websocket)
    try:
        await websocket.send_json(
            {
                "event": "connected",
                "resumen": "Conectado a NexoVecinal en tiempo real",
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
        "servicio": "NexoVecinal AI",
        "estado": "activo",
        "docs": "/docs",
    }


@app.get("/health")
def health() -> dict[str, str]:
    """Verificación de salud del servicio."""
    return {"status": "ok"}


@app.get("/api/estado-comunidad")
def obtener_estado_comunidad() -> dict[str, Any]:
    """Retorna el estado actual completo de la red vecinal."""
    return repo.obtener_estado_completo()


@app.get("/api/usuarios")
def listar_usuarios() -> dict[str, Any]:
    """Lista los perfiles de vecinos registrados."""
    usuarios = repo.listar_usuarios()
    return {"usuarios": usuarios, "total": len(usuarios)}


@app.post("/api/usuarios")
def guardar_usuario(payload: UsuarioPerfilRequest) -> dict[str, Any]:
    """Crea o actualiza el perfil de un vecino con sus necesidades y capacidades."""
    usuario = repo.guardar_usuario(payload.model_dump())
    estado = repo.obtener_estado_completo()
    return {
        "status": "ok",
        "usuario": usuario,
        "estado_comunidad": estado,
    }


@app.get("/api/alimentos")
def listar_alimentos(
    lat: float | None = None,
    lng: float | None = None,
    radio_metros: int | None = None,
) -> dict[str, Any]:
    """Lista las ofertas de comida disponibles con distancia exacta y tiempo caminando."""
    ofertas = repo.listar_ofertas_alimentos(lat=lat, lng=lng, radio_metros=radio_metros)
    return {"ofertas": ofertas, "total": len(ofertas)}


@app.post("/api/alimentos")
async def publicar_alimento(
    titulo: str = Form(...),
    descripcion: str = Form(""),
    cantidad_raciones: int = Form(2),
    modalidad: Literal["gratis", "bajo_costo"] = Form("gratis"),
    precio_simbolico: int = Form(0),
    estado_alimento: Literal["cruda_insumos", "lista_para_servir"] = Form("lista_para_servir"),
    disponible_hasta: str = Form("20:30"),
    ofertante_id: str | None = Form(None),
    ofertante_nombre: str = Form("Vecino ofertante"),
    direccion_ref: str = Form("Sector del barrio"),
    lat: float | None = Form(None),
    lng: float | None = Form(None),
    radio_notificacion: int = Form(1000),
    imagen: UploadFile | None = File(None),
) -> dict[str, Any]:
    """Publica una oferta de comida validando imagen <= 5 MB y notifica a vecinos cercanos."""
    lat_res, lng_res = _resolver_coordenadas(lat, lng)

    imagen_url = (
        "/uploads/alimentos/almuerzo_casero.svg"
        if estado_alimento == "lista_para_servir"
        else "/uploads/alimentos/canasta_verduras.svg"
    )

    if imagen is not None and imagen.filename:
        raw_bytes = await imagen.read(MAX_IMAGE_BYTES + 1)
        ext = _validar_imagen_subida(raw_bytes, imagen.content_type)
        nombre_archivo = f"comida-{uuid.uuid4().hex[:8]}{ext}"
        destino = ALIMENTOS_UPLOADS_DIR / nombre_archivo
        with destino.open("wb") as buffer:
            buffer.write(raw_bytes)
        imagen_url = f"/uploads/alimentos/{nombre_archivo}"

    oferta = repo.registrar_oferta_alimento(
        {
            "titulo": titulo,
            "descripcion": descripcion,
            "cantidad_raciones": cantidad_raciones,
            "modalidad": modalidad,
            "precio_simbolico": precio_simbolico,
            "estado_alimento": estado_alimento,
            "disponible_hasta": disponible_hasta,
            "imagen_url": imagen_url,
            "ofertante_id": ofertante_id,
            "ofertante_nombre": ofertante_nombre,
            "direccion_ref": direccion_ref,
            "lat": lat_res,
            "lng": lng_res,
        }
    )

    usuarios = repo.listar_usuarios()
    vecinos_alimentacion: list[dict[str, Any]] = []
    for u in usuarios:
        if ofertante_id and u.get("id") == ofertante_id:
            continue
        necesidades_norm = [n.lower() for n in u.get("necesidades", [])]
        if any("aliment" in n for n in necesidades_norm):
            u_lat = float(u.get("lat", lat_res))
            u_lng = float(u.get("lng", lng_res))
            dist = calcular_distancia_metros(lat_res, lng_res, u_lat, u_lng)
            if dist <= radio_notificacion:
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
    estado = repo.obtener_estado_completo()

    await ws_manager.broadcast(
        "alimento_publicado",
        f"Nueva oferta de comida: {oferta['titulo']} ({oferta['ofertante_nombre']})",
        estado,
    )

    return {
        "status": "ok",
        "oferta": oferta,
        "notificaciones_generadas": notificaciones,
        "sagemaker_raw": sagemaker_raw,
        "estado_comunidad": estado,
    }


@app.post("/api/alimentos/{alimento_id}/solicitar")
async def solicitar_alimento(alimento_id: str, payload: SolicitarAlimentoRequest) -> dict[str, Any]:
    """Solicita una ración de comida y genera el match bilateral con el ofertante."""
    lat_res, lng_res = _resolver_coordenadas(payload.lat, payload.lng)
    try:
        resultado = repo.solicitar_alimento(
            alimento_id=alimento_id,
            solicitante_id=payload.solicitante_id,
            solicitante_nombre=payload.solicitante_nombre.strip(),
            lat=lat_res,
            lng=lng_res,
            direccion_ref=payload.direccion_ref,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    estado = repo.obtener_estado_completo()
    mensaje = (
        f"Solicitud enviada a {resultado['oferta']['ofertante_nombre']}. "
        f"Esperando aceptación para coordinar entrega."
    )
    await ws_manager.broadcast("match_actualizado", mensaje, estado)

    return {
        "status": "ok",
        "mensaje": mensaje,
        "oferta": resultado["oferta"],
        "match": resultado["match"],
        "estado_comunidad": estado,
    }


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

    return {
        "contexto": contexto,
        "filtro_geo": estado_filtrado["filtro_geo"],
        "entidades_en_radio": {
            "voluntarios": estado_filtrado["voluntarios"],
            "adultos_mayores": estado_filtrado["adultos_mayores"],
            "comercios": estado_filtrado["comercios"],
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

    estado_actualizado = repo.obtener_estado_completo()
    if emergencia_registrada:
        await ws_manager.broadcast(
            "emergencia_creada",
            f"ALERTA ({emergencia_registrada['etiqueta']}): {emergencia_registrada['titulo']}",
            estado_actualizado,
        )
    elif solicitud_registrada:
        await ws_manager.broadcast(
            "requerimiento_creado",
            f"Nuevo requerimiento ({solicitud_registrada['pilar']}) en {solicitud_registrada['direccion_ref']}",
            estado_actualizado,
        )

    return {
        **resultado,
        "filtro_geo": estado_filtrado["filtro_geo"],
        "entidades_en_radio": {
            "voluntarios": estado_filtrado["voluntarios"],
            "adultos_mayores": estado_filtrado["adultos_mayores"],
            "comercios": estado_filtrado["comercios"],
            "solicitudes_activas": estado_filtrado["solicitudes_activas"],
            "emergencias_activas": estado_filtrado["emergencias_activas"],
        },
        "emergencia_registrada": emergencia_registrada,
        "solicitud_registrada": solicitud_registrada,
        "estado_comunidad": estado_actualizado,
    }


@app.post("/api/requerimientos")
async def crear_requerimiento_geolocalizado(payload: NuevoRequerimientoRequest) -> dict[str, Any]:
    """Guarda un nuevo requerimiento con coordenadas y dispara propuesta de match por cercanía."""
    requerimiento = repo.registrar_solicitud(
        {
            "pilar": payload.pilar,
            "solicitante": payload.solicitante.strip(),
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

    estado_actualizado = repo.obtener_estado_completo()
    await ws_manager.broadcast(
        "requerimiento_creado",
        f"Nueva solicitud de {requerimiento['pilar']} en {requerimiento['direccion_ref']}",
        estado_actualizado,
    )

    return {
        "status": "ok",
        "requerimiento": requerimiento,
        "filtro_geo": estado_filtrado["filtro_geo"],
        "entidades_en_radio": {
            "voluntarios": estado_filtrado["voluntarios"],
            "adultos_mayores": estado_filtrado["adultos_mayores"],
            "comercios": estado_filtrado["comercios"],
            "solicitudes_activas": estado_filtrado["solicitudes_activas"],
            "emergencias_activas": estado_filtrado["emergencias_activas"],
        },
        "sagemaker_raw": resultado["sagemaker_raw"],
        "bedrock_plan": resultado["bedrock_plan"],
        "estado_comunidad": estado_actualizado,
    }


@app.get("/api/matches")
def listar_matches() -> dict[str, Any]:
    """Lista todos los matches bilaterales del barrio."""
    matches = repo.listar_matches()
    return {"matches": matches, "total": len(matches)}


@app.post("/api/matches/proponer")
async def proponer_match(payload: ProponerMatchRequest) -> dict[str, Any]:
    """Crea un match en estado `pendiente_aceptacion` esperando respuesta de la contraparte."""
    match_creado = repo.crear_match(payload.model_dump())
    estado = repo.obtener_estado_completo()
    mensaje = f"Propuesta enviada a {match_creado['voluntario_nombre']}. Esperando su aceptación."
    await ws_manager.broadcast("match_actualizado", mensaje, estado)
    return {
        "status": "ok",
        "mensaje": mensaje,
        "match": match_creado,
        "estado_comunidad": estado,
    }


@app.post("/api/matches/{match_id}/responder")
async def responder_match(match_id: str, payload: ResponderMatchRequest) -> dict[str, Any]:
    """Procesa la aceptación o rechazo de la contraparte; en rechazo reasigna automáticamente."""
    match_actual = repo.obtener_match(match_id)
    if match_actual is None:
        raise HTTPException(status_code=404, detail=f"Match '{match_id}' no encontrado.")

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
    estado = repo.obtener_estado_completo()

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

    await ws_manager.broadcast("match_actualizado", mensaje, estado)
    return {
        "status": "ok",
        "mensaje": mensaje,
        "match": resultado["match"],
        "match_reasignado": resultado["match_reasignado"],
        "estado_comunidad": estado,
    }


@app.post("/api/matches/{match_id}/finalizar")
async def finalizar_match(match_id: str) -> dict[str, Any]:
    """Finaliza un match completado para dar paso a la calificación bidireccional."""
    try:
        match_obj = repo.finalizar_match(match_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    estado = repo.obtener_estado_completo()
    mensaje = "Ayuda finalizada. ¡Ya pueden calificarse mutuamente!"
    await ws_manager.broadcast("match_actualizado", mensaje, estado)
    return {
        "status": "ok",
        "mensaje": mensaje,
        "match": match_obj,
        "estado_comunidad": estado,
    }


@app.post("/api/calificaciones")
async def registrar_calificacion(payload: NuevaCalificacionRequest) -> dict[str, Any]:
    """Registra una calificación bidireccional (1-5 estrellas) y recalcula promedio."""
    try:
        res = repo.registrar_calificacion(payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    estado = repo.obtener_estado_completo()
    mensaje = f"Calificación de {payload.estrellas} estrellas registrada para {payload.evaluado_nombre}."
    await ws_manager.broadcast("calificacion_creada", mensaje, estado)
    return {
        "status": "ok",
        "mensaje": mensaje,
        **res,
        "estado_comunidad": estado,
    }


@app.get("/api/emergencias")
def listar_emergencias() -> dict[str, Any]:
    """Retorna todas las emergencias generales activas (sin filtro de radio)."""
    emergencias = repo.listar_emergencias(solo_activas=True)
    return {"emergencias_activas": emergencias, "total": len(emergencias)}


@app.post("/api/emergencias")
async def crear_emergencia_general(payload: NuevaEmergenciaRequest) -> dict[str, Any]:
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

    emergencia = repo.registrar_emergencia(
        {
            "tipo": payload.tipo,
            "etiqueta": meta["etiqueta"],
            "titulo": (payload.titulo or meta["titulo_base"]).strip(),
            "descripcion": payload.descripcion.strip(),
            "reportado_por": payload.reportado_por.strip() or "Vecino/a del barrio",
            "direccion_ref": payload.direccion_ref.strip() or "Sector del barrio",
            "lat": lat,
            "lng": lng,
            "protocolo": protocolo,
            "adultos_mayores_en_zona": protocolo["adultos_mayores_priorizados"],
        }
    )
    estado = repo.obtener_estado_completo()
    await ws_manager.broadcast(
        "emergencia_creada",
        f"ALERTA ({meta['etiqueta']}): {emergencia['titulo']}",
        estado,
    )

    return {
        "status": "ok",
        "difusion": "general",
        "requiere_aceptacion": False,
        "emergencia": emergencia,
        "protocolo": protocolo,
        "adultos_mayores_en_zona": protocolo["adultos_mayores_priorizados"],
        "mensaje_difusion": (
            f"[ALERTA GENERAL - {meta['etiqueta'].upper()}] {emergencia['titulo']}. "
            f"Ubicación: {emergencia['direccion_ref']}. {emergencia['descripcion']}"
        ),
        "estado_comunidad": estado,
    }


@app.post("/api/emergencias/{emergencia_id}/resolver")
async def resolver_emergencia(emergencia_id: str) -> dict[str, Any]:
    """Marca una emergencia general como controlada/resuelta."""
    try:
        emergencia = repo.resolver_emergencia(emergencia_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    estado = repo.obtener_estado_completo()
    mensaje = f"Emergencia '{emergencia['titulo']}' marcada como controlada."
    await ws_manager.broadcast("emergencia_resuelta", mensaje, estado)
    return {
        "status": "ok",
        "mensaje": mensaje,
        "emergencia": emergencia,
        "estado_comunidad": estado,
    }


@app.post("/api/coordinar-accion")
def coordinar_accion(payload: CoordinarAccionRequest) -> dict[str, Any]:
    """Marca una acción recomendada como coordinada y actualiza el repositorio."""
    accion = repo.marcar_accion_coordinada(payload.model_dump())
    estado = repo.obtener_estado_completo()
    return {
        "status": "ok",
        "mensaje": f"Coordinación activada con {accion['voluntario_nombre']}.",
        "accion": accion,
        "estado_comunidad": estado,
    }
