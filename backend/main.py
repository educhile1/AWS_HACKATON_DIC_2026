"""API REST en FastAPI para el MVP local de NexoVecinal AI con geolocalización."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from services.bedrock_adapter import generar_plan_comunitario, interpretar_pedido_libre  # noqa: E402
from services.repository import ComunidadRepository, calcular_distancia_metros  # noqa: E402
from services.sagemaker_adapter import predecir_necesidades_barrio  # noqa: E402

app = FastAPI(
    title="NexoVecinal AI API",
    description="API comunitaria de apoyo mutuo: ML predictivo (SageMaker) + IA prescriptiva (Bedrock) + Geo Haversine.",
    version="1.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

repo = ComunidadRepository()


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
    """Retorna el estado actual de la red vecinal desde el repositorio local."""
    return repo.obtener_estado_completo()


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
        },
        "sagemaker_raw": sagemaker_raw,
        "bedrock_plan": bedrock_plan,
    }


@app.post("/api/pedido-libre")
def procesar_pedido_libre(payload: PedidoLibreRequest) -> dict[str, Any]:
    """Interpreta texto informal, filtra por `radio_metros` y genera el plan geolocalizado."""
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

    solicitud_registrada = None
    if payload.registrar_en_bd:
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
    return {
        **resultado,
        "filtro_geo": estado_filtrado["filtro_geo"],
        "entidades_en_radio": {
            "voluntarios": estado_filtrado["voluntarios"],
            "adultos_mayores": estado_filtrado["adultos_mayores"],
            "comercios": estado_filtrado["comercios"],
            "solicitudes_activas": estado_filtrado["solicitudes_activas"],
        },
        "solicitud_registrada": solicitud_registrada,
        "estado_comunidad": estado_actualizado,
    }


@app.post("/api/requerimientos")
def crear_requerimiento_geolocalizado(payload: NuevoRequerimientoRequest) -> dict[str, Any]:
    """Guarda un nuevo requerimiento con coordenadas y dispara emparejamiento por cercanía."""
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

    return {
        "status": "ok",
        "requerimiento": requerimiento,
        "filtro_geo": estado_filtrado["filtro_geo"],
        "entidades_en_radio": {
            "voluntarios": estado_filtrado["voluntarios"],
            "adultos_mayores": estado_filtrado["adultos_mayores"],
            "comercios": estado_filtrado["comercios"],
            "solicitudes_activas": estado_filtrado["solicitudes_activas"],
        },
        "sagemaker_raw": resultado["sagemaker_raw"],
        "bedrock_plan": resultado["bedrock_plan"],
        "estado_comunidad": estado_actualizado,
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
