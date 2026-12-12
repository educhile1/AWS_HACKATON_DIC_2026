"""Fachada del adaptador generativo prescriptivo (simula Amazon Bedrock).

La implementación vive en el paquete `services/bedrock/`, dividido por responsabilidad.
Este módulo mantiene la API pública histórica para `main.py` y las pruebas.
"""

from __future__ import annotations

from services.bedrock.comun import (  # noqa: F401
    BEDROCK_MODE,
    BEDROCK_MODEL_ID,
    CATALOGO_EMERGENCIAS,
    HABILIDADES_POR_PILAR,
)
from services.bedrock.emergencias import detectar_emergencia, generar_protocolo_emergencia  # noqa: F401
from services.bedrock.emparejamiento import buscar_siguiente_voluntario  # noqa: F401
from services.bedrock.nlu import generar_plan_comunitario, interpretar_pedido_libre  # noqa: F401
from services.bedrock.notificaciones import generar_notificaciones_alimento  # noqa: F401
