"""Sistema de gamificación comunitaria: Rangos de juego (Bronce a Leyenda) y Medallas desbloqueables.

Calcula XP comunitaria, rango actual, progreso hacia el siguiente nivel y estado de
6 medallas desbloqueables a partir del historial verificable de cada vecino.
"""

from __future__ import annotations

from typing import Any

RANGOS_VECINALES: tuple[dict[str, Any], ...] = (
    {
        "id": "bronce",
        "nivel": 1,
        "nombre": "Bronce",
        "titulo": "Vecino Semilla",
        "min_xp": 0,
    },
    {
        "id": "plata",
        "nivel": 2,
        "nombre": "Plata",
        "titulo": "Mano Amiga",
        "min_xp": 150,
    },
    {
        "id": "oro",
        "nivel": 3,
        "nombre": "Oro",
        "titulo": "Guardián del Pasaje",
        "min_xp": 320,
    },
    {
        "id": "platino",
        "nivel": 4,
        "nombre": "Platino",
        "titulo": "Héroe Comunitario",
        "min_xp": 550,
    },
    {
        "id": "leyenda",
        "nivel": 5,
        "nombre": "Leyenda",
        "titulo": "Leyenda del Barrio",
        "min_xp": 800,
    },
)


def calcular_gamificacion_usuario(
    usuario: dict[str, Any],
    data: dict[str, Any],
) -> dict[str, Any]:
    """Calcula rango, XP y 6 medallas desbloqueables/bloqueadas para un vecino."""
    uid = usuario.get("id")
    uname = (usuario.get("nombre") or "").strip().lower()
    rating = float(usuario.get("rating", 5.0))
    ayudas = int(usuario.get("ayudas_completadas", 0))
    total_califs = int(usuario.get("total_calificaciones", 0))
    capacidades = [c.lower() for c in (usuario.get("capacidades") or [])]

    comidas_pub = sum(
        1 for o in data.get("ofertas_alimentos", []) if o.get("ofertante_id") == uid
    )
    trabajos_pub = sum(
        1 for t in data.get("ofertas_trabajo", []) if t.get("publicado_por_id") == uid
    )
    matches_cuidado = sum(
        1
        for m in data.get("matches", [])
        if m.get("pilar") == "Cuidado Mayor"
        and (
            m.get("voluntario_id") == uid
            or m.get("solicitante_id") == uid
            or (uname and (m.get("voluntario_nombre") or "").strip().lower() == uname)
            or (uname and (m.get("destinatario") or "").strip().lower() == uname)
        )
    )
    confirmaciones_emg = sum(
        1
        for c in data.get("emergencia_confirmaciones", [])
        if c.get("usuario_id") == uid
        or (uname and (c.get("usuario_nombre") or "").strip().lower() == uname)
    )
    marcas_a_salvo = sum(
        1
        for e in data.get("emergencias_activas", [])
        for s in (e.get("vecinos_a_salvo") or [])
        if s.get("usuario_id") == uid
        or (uname and (s.get("usuario_nombre") or "").strip().lower() == uname)
    )

    bono_rating = 20 if (rating >= 4.8 and ayudas >= 3) else 0
    xp = (
        ayudas * 25
        + total_califs * 15
        + comidas_pub * 30
        + trabajos_pub * 25
        + confirmaciones_emg * 35
        + bono_rating
    )

    rango_actual = RANGOS_VECINALES[0]
    siguiente_rango: dict[str, Any] | None = None
    for idx, r in enumerate(RANGOS_VECINALES):
        if xp >= r["min_xp"]:
            rango_actual = r
            siguiente_rango = (
                RANGOS_VECINALES[idx + 1] if idx + 1 < len(RANGOS_VECINALES) else None
            )

    if siguiente_rango is not None:
        span = max(1, siguiente_rango["min_xp"] - rango_actual["min_xp"])
        progreso_pct = min(100, max(0, int(round(((xp - rango_actual["min_xp"]) / span) * 100))))
        xp_para_siguiente = max(0, siguiente_rango["min_xp"] - xp)
    else:
        progreso_pct = 100
        xp_para_siguiente = 0

    tiene_cap_alimento = any("aliment" in c for c in capacidades)
    tiene_cap_mayor = any("mayor" in c or "visita" in c for c in capacidades)
    tiene_cap_oficio = any("oficio" in c or "transporte" in c or "vehículo" in c for c in capacidades)
    tiene_cap_emergencia = any("emergen" in c for c in capacidades)

    prog_comida = comidas_pub if comidas_pub > 0 else (1 if tiene_cap_alimento else 0)
    prog_mayor = matches_cuidado if matches_cuidado > 0 else (1 if tiene_cap_mayor else 0)
    prog_oficio = trabajos_pub if trabajos_pub > 0 else (1 if tiene_cap_oficio else 0)
    prog_escudo = (
        confirmaciones_emg + marcas_a_salvo
        if (confirmaciones_emg + marcas_a_salvo) > 0
        else (1 if tiene_cap_emergencia else 0)
    )
    estrella_ok = rating >= 4.8 and ayudas >= 10

    medallas = [
        {
            "id": "primer_paso",
            "nombre": "Primer Paso",
            "descripcion": "Perfil comunitario verificado en BarrioVivo AI.",
            "requisito": "Crear cuenta vecinal",
            "desbloqueada": True,
            "progreso_actual": 1,
            "progreso_meta": 1,
        },
        {
            "id": "chef_solidario",
            "nombre": "Chef Solidario",
            "descripcion": "Comparte o rescata alimentos en Mesa Compartida.",
            "requisito": "Publicar 1 alimento o activar oferta",
            "desbloqueada": prog_comida >= 1,
            "progreso_actual": min(prog_comida, 1),
            "progreso_meta": 1,
        },
        {
            "id": "corazon_mayor",
            "nombre": "Corazón Mayor",
            "descripcion": "Acompaña o apoya a adultos mayores del barrio.",
            "requisito": "1 acción en Cuidado Mayor",
            "desbloqueada": prog_mayor >= 1,
            "progreso_actual": min(prog_mayor, 1),
            "progreso_meta": 1,
        },
        {
            "id": "maestro_oficios",
            "nombre": "Maestro de Oficios",
            "descripcion": "Impulsa oficios, vehículo o micro-trabajos vecinales.",
            "requisito": "Publicar 1 trabajo u ofrecer oficios",
            "desbloqueada": prog_oficio >= 1,
            "progreso_actual": min(prog_oficio, 1),
            "progreso_meta": 1,
        },
        {
            "id": "escudo_barrio",
            "nombre": "Escudo del Barrio",
            "descripcion": "Cuida la seguridad vecinal en alertas o terreno ≤ 2 m.",
            "requisito": "Apoyar en 1 alerta vecinal",
            "desbloqueada": prog_escudo >= 1,
            "progreso_actual": min(prog_escudo, 1),
            "progreso_meta": 1,
        },
        {
            "id": "estrella_barrio",
            "nombre": "Estrella 5★",
            "descripcion": "Excelencia sostenida con calificación ≥ 4.8 y 10+ ayudas.",
            "requisito": "10 ayudas y ★ ≥ 4.8",
            "desbloqueada": estrella_ok,
            "progreso_actual": min(ayudas, 10),
            "progreso_meta": 10,
        },
    ]

    return {
        "xp": xp,
        "rango": rango_actual,
        "siguiente_rango": siguiente_rango,
        "xp_para_siguiente": xp_para_siguiente,
        "progreso_pct": progreso_pct,
        "medallas_desbloqueadas": sum(1 for m in medallas if m["desbloqueada"]),
        "total_medallas": len(medallas),
        "medallas": medallas,
    }
