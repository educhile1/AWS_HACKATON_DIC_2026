"""API REST en FastAPI para el MVP local de NexoVecinal AI."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# Asegura que `backend/` esté en sys.path sin importar desde dónde se invoque uvicorn
BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from services.bedrock_adapter import generar_plan_comunitario, interpretar_pedido_libre  # noqa: E402
from services.repository import ComunidadRepository  # noqa: E402
from services.sagemaker_adapter import predecir_necesidades_barrio  # noqa: E402

app = FastAPI(
    title="NexoVecinal AI API",
    description="API comunitaria de apoyo mutuo: ML predictivo (SageMaker) + IA prescriptiva (Bedrock).",
    version="1.0.0",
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
    """Variables de contexto del barrio enviadas al motor predictivo."""

    temperatura: float = Field(default=14.0, ge=-5.0, le=45.0)
    lluvia: int = Field(default=0, ge=0, le=1)
    hora_del_dia: int = Field(default=17, ge=0, le=23)
    dia_semana: int = Field(default=2, ge=0, le=6)
    dias_sin_contacto_mayor: int = Field(default=3, ge=0, le=30)
    cierre_comercio_proximo: int = Field(default=0, ge=0, le=1)
    solicitudes_abiertas: int = Field(default=3, ge=0, le=50)


class PedidoLibreRequest(BaseModel):
    """Texto libre ingresado por un vecino o dirigente comunitario."""

    texto: str = Field(..., min_length=4, max_length=600)
    solicitante: str = Field(default="Vecino/a del barrio", max_length=120)
    registrar_en_bd: bool = Field(default=True)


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
    """Ejecuta el flujo completo SageMaker (predictivo) -> Bedrock (prescriptivo)."""
    contexto = payload.model_dump()
    estado = repo.obtener_estado_completo()
    sagemaker_raw = predecir_necesidades_barrio(contexto)
    bedrock_plan = generar_plan_comunitario(sagemaker_raw, estado, contexto)

    return {
        "contexto": contexto,
        "sagemaker_raw": sagemaker_raw,
        "bedrock_plan": bedrock_plan,
    }


@app.post("/api/pedido-libre")
def procesar_pedido_libre(payload: PedidoLibreRequest) -> dict[str, Any]:
    """Interpreta un texto informal vecinal, lo clasifica en pilares y genera plan de acción."""
    texto_limpio = payload.texto.strip()
    if not texto_limpio:
        raise HTTPException(status_code=400, detail="El texto del pedido no puede estar vacío.")

    estado = repo.obtener_estado_completo()
    resultado = interpretar_pedido_libre(texto_limpio, estado)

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
            }
        )
        estado = repo.obtener_estado_completo()

    return {
        **resultado,
        "solicitud_registrada": solicitud_registrada,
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
