"""API REST en FastAPI para NexoVecinal AI.

Soporta geolocalización real (Haversine), match bilateral (necesidad <-> aceptación)
y difusión general inmediata para emergencias vecinales (robo, incendio, niños/animales perdidos).
"""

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

from services.bedrock_adapter import (  # noqa: E402
    CATALOGO_EMERGENCIAS,
    buscar_siguiente_voluntario,
    generar_plan_comunitario,
    interpretar_pedido_libre,
)
from services.repository import ComunidadRepository, calcular_distancia_metros  # noqa: E402
from services.sagemaker_adapter import predecir_necesidades_barrio  # noqa: E402

app = FastAPI(
    title="NexoVecinal AI API",
    description="API comunitaria de apoyo mutuo: SageMaker + Bedrock + Geo Haversine + Match Bilateral + Emergencias.",
    version="1.2.0",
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


class ProponerMatchRequest(BaseModel):
    """Propuesta de match entre una necesidad/oferta y un voluntario cercano."""

    accion_id: str | None = None
    solicitud_id: str | None = None
    pilar: str
    titulo: str
    voluntario_id: str
    voluntario_nombre: str
    voluntario_telefono: str = ""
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
            "emergencias_activas": estado_filtrado["emergencias_activas"],
        },
        "sagemaker_raw": sagemaker_raw,
        "bedrock_plan": bedrock_plan,
    }


@app.post("/api/pedido-libre")
def procesar_pedido_libre(payload: PedidoLibreRequest) -> dict[str, Any]:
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
def crear_requerimiento_geolocalizado(payload: NuevoRequerimientoRequest) -> dict[str, Any]:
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
def proponer_match(payload: ProponerMatchRequest) -> dict[str, Any]:
    """Crea un match en estado `pendiente_aceptacion` esperando respuesta de la contraparte."""
    match_creado = repo.crear_match(payload.model_dump())
    estado = repo.obtener_estado_completo()
    return {
        "status": "ok",
        "mensaje": f"Propuesta enviada a {match_creado['voluntario_nombre']}. Esperando su aceptación.",
        "match": match_creado,
        "estado_comunidad": estado,
    }


@app.post("/api/matches/{match_id}/responder")
def responder_match(match_id: str, payload: ResponderMatchRequest) -> dict[str, Any]:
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

    return {
        "status": "ok",
        "mensaje": mensaje,
        "match": resultado["match"],
        "match_reasignado": resultado["match_reasignado"],
        "estado_comunidad": estado,
    }


@app.get("/api/emergencias")
def listar_emergencias() -> dict[str, Any]:
    """Retorna todas las emergencias generales activas (sin filtro de radio)."""
    emergencias = repo.listar_emergencias(solo_activas=True)
    return {"emergencias_activas": emergencias, "total": len(emergencias)}


@app.post("/api/emergencias")
def crear_emergencia_general(payload: NuevaEmergenciaRequest) -> dict[str, Any]:
    """Publica una emergencia en difusión general inmediata sin match ni aceptación."""
    meta = CATALOGO_EMERGENCIAS[payload.tipo]
    lat, lng = _resolver_coordenadas(payload.lat, payload.lng)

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
        }
    )
    estado = repo.obtener_estado_completo()
    return {
        "status": "ok",
        "difusion": "general",
        "requiere_aceptacion": False,
        "emergencia": emergencia,
        "mensaje_difusion": (
            f"[ALERTA GENERAL - {meta['etiqueta'].upper()}] {emergencia['titulo']}. "
            f"Ubicación: {emergencia['direccion_ref']}. {emergencia['descripcion']}"
        ),
        "estado_comunidad": estado,
    }


@app.post("/api/emergencias/{emergencia_id}/resolver")
def resolver_emergencia(emergencia_id: str) -> dict[str, Any]:
    """Marca una emergencia general como controlada/resuelta."""
    try:
        emergencia = repo.resolver_emergencia(emergencia_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    estado = repo.obtener_estado_completo()
    return {
        "status": "ok",
        "mensaje": f"Emergencia '{emergencia['titulo']}' marcada como controlada.",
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
