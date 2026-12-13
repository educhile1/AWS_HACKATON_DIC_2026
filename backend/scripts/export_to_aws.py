"""Exportador del modelo relacional local de NexoVecinal AI hacia servicios AWS.

Genera artefactos listos para importar en:
1. Amazon RDS / Aurora PostgreSQL (`rds_aurora_postgres_seed.sql`)
2. Amazon DynamoDB (`dynamodb_batch_write.json`)
3. Amazon Cognito User Pool (`cognito_users_import.csv`)
4. Amazon S3 (`s3_uploads_manifest.json`)
5. Manifiesto y guía de comandos (`aws_migration_manifest.json`)
"""

from __future__ import annotations

import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BACKEND_DIR.parent
DEFAULT_EXPORT_DIR = REPO_ROOT / "infra" / "exports"
SCHEMA_SQL_PATH = BACKEND_DIR / "data" / "schema_aws.sql"
UPLOADS_ALIMENTOS_DIR = BACKEND_DIR / "uploads" / "alimentos"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


def _sql_val(val: Any) -> str:
    """Escapa un valor Python como literal SQL seguro para PostgreSQL."""
    if val is None:
        return "NULL"
    if isinstance(val, bool):
        return "1" if val else "0"
    if isinstance(val, (int, float)):
        return str(val)
    text = str(val).replace("'", "''")
    return f"'{text}'"


def _ddb_attr(val: Any) -> dict[str, Any]:
    """Convierte un valor Python a formato AttributeValue oficial de DynamoDB."""
    if val is None:
        return {"NULL": True}
    if isinstance(val, bool):
        return {"BOOL": val}
    if isinstance(val, (int, float)):
        return {"N": str(val)}
    if isinstance(val, list):
        return {"L": [_ddb_attr(item) for item in val]}
    if isinstance(val, dict):
        return {"M": {str(k): _ddb_attr(v) for k, v in val.items()}}
    return {"S": str(val)}


def _ddb_put_request(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "PutRequest": {
            "Item": {str(k): _ddb_attr(v) for k, v in item.items() if v is not None}
        }
    }


def _generar_sql_seed(estado: dict[str, Any]) -> str:
    schema_sql = SCHEMA_SQL_PATH.read_text(encoding="utf-8")
    barrio = estado.get("barrio") or {}
    barrio_id = barrio.get("id") or "barrio-01"
    centro = barrio.get("centro") or {"lat": -33.4465, "lng": -70.6258}

    usuarios = estado.get("usuarios", [])
    voluntarios = estado.get("voluntarios", [])
    comercios = estado.get("comercios", [])
    ofertas = estado.get("ofertas_alimentos", [])
    trabajos = estado.get("ofertas_trabajo", [])
    solicitudes = estado.get("solicitudes_activas", [])
    matches = estado.get("matches", [])
    emergencias = estado.get("emergencias_activas", [])
    calificaciones = estado.get("calificaciones", [])
    notificaciones = estado.get("notificaciones", [])
    acciones = estado.get("acciones_coordinadas", [])

    usr_ids = {u["id"] for u in usuarios if u.get("id")}
    vol_ids = {v["id"] for v in voluntarios if v.get("id")}
    com_ids = {c["id"] for c in comercios if c.get("id")}
    alim_ids = {o["id"] for o in ofertas if o.get("id")}
    trab_ids = {t["id"] for t in trabajos if t.get("id")}
    sol_ids = {s["id"] for s in solicitudes if s.get("id")}
    match_ids = {m["id"] for m in matches if m.get("id")}
    emg_ids = {e["id"] for e in emergencias if e.get("id")}

    def fk(val: Any, valid: set[str]) -> str | None:
        return val if isinstance(val, str) and val in valid else None

    lines = [
        "-- NexoVecinal AI — Exportación SQL para Amazon RDS / Aurora PostgreSQL",
        f"-- Generado: {datetime.now(timezone.utc).isoformat()}",
        "",
        "BEGIN;",
        "",
        schema_sql.strip(),
        "",
        "-- Datos semilla en orden topológico de claves foráneas",
        (
            "INSERT INTO barrios (id, nombre, comuna, ciudad, centro_lat, centro_lng) VALUES ("
            f"{_sql_val(barrio_id)}, {_sql_val(barrio.get('nombre', 'Villa Esperanza Norte'))}, "
            f"{_sql_val(barrio.get('comuna', ''))}, {_sql_val(barrio.get('ciudad', ''))}, "
            f"{_sql_val(float(centro['lat']))}, {_sql_val(float(centro['lng']))}"
            ") ON CONFLICT (id) DO NOTHING;"
        ),
    ]

    for u in usuarios:
        default_email = f"{u['id']}@barrio.cl"
        prefs = u.get("preferencias_notificaciones") or {
            "alimentos": True,
            "trabajos": True,
            "cuidado_mayor": True,
            "manos_barrio": True,
            "emergencias": True,
            "radio_aviso_metros": 1000,
        }
        prefs = {**prefs, "emergencias": True}
        lines.append(
            "INSERT INTO usuarios (id, barrio_id, nombre, email, pin_hash, es_demo, rol_demo, "
            "descripcion, direccion_ref, lat, lng, necesidades_json, capacidades_json, "
            "preferencias_notificaciones_json, rating, "
            "total_calificaciones, ayudas_completadas, avatar_color, creado_en) VALUES ("
            f"{_sql_val(u['id'])}, {_sql_val(barrio_id)}, {_sql_val(u.get('nombre', ''))}, "
            f"{_sql_val(u.get('email', default_email))}, {_sql_val(u.get('pin_hash', ''))}, "
            f"{1 if u.get('es_demo') else 0}, {_sql_val(u.get('rol_demo'))}, "
            f"{_sql_val(u.get('descripcion', ''))}, {_sql_val(u.get('direccion_ref', ''))}, "
            f"{_sql_val(float(u.get('lat', centro['lat'])))}, {_sql_val(float(u.get('lng', centro['lng'])))}, "
            f"{_sql_val(json.dumps(u.get('necesidades') or [], ensure_ascii=False))}, "
            f"{_sql_val(json.dumps(u.get('capacidades') or [], ensure_ascii=False))}, "
            f"{_sql_val(json.dumps(prefs, ensure_ascii=False))}, "
            f"{_sql_val(float(u.get('rating', 5.0)))}, {_sql_val(int(u.get('total_calificaciones', 0)))}, "
            f"{_sql_val(int(u.get('ayudas_completadas', 0)))}, {_sql_val(u.get('avatar_color', '#0f172a'))}, "
            f"{_sql_val(u.get('creado_en'))}) ON CONFLICT (id) DO NOTHING;"
        )

    for v in voluntarios:
        lines.append(
            "INSERT INTO voluntarios (id, usuario_id, nombre, edad, rol, habilidades_json, "
            "disponibilidad, disponible, distancia_metros, lat, lng, recursos_json, telefono, "
            "sector, calificacion, acciones_completadas) VALUES ("
            f"{_sql_val(v['id'])}, {_sql_val(fk(v.get('usuario_id'), usr_ids))}, "
            f"{_sql_val(v.get('nombre', ''))}, {_sql_val(v.get('edad'))}, {_sql_val(v.get('rol', ''))}, "
            f"{_sql_val(json.dumps(v.get('habilidades') or [], ensure_ascii=False))}, "
            f"{_sql_val(v.get('disponibilidad', ''))}, {1 if v.get('disponible', True) else 0}, "
            f"{_sql_val(int(v.get('distancia_metros', 0)))}, "
            f"{_sql_val(float(v.get('lat', centro['lat'])))}, {_sql_val(float(v.get('lng', centro['lng'])))}, "
            f"{_sql_val(json.dumps(v.get('recursos') or [], ensure_ascii=False))}, "
            f"{_sql_val(v.get('telefono', ''))}, {_sql_val(v.get('sector', ''))}, "
            f"{_sql_val(float(v.get('calificacion', 5.0)))}, {_sql_val(int(v.get('acciones_completadas', 0)))}"
            ") ON CONFLICT (id) DO NOTHING;"
        )

    for am in estado.get("adultos_mayores", []):
        lines.append(
            "INSERT INTO adultos_mayores (id, usuario_id, nombre, edad, condicion_movilidad, "
            "condicion_salud, ultimo_contacto, dias_sin_contacto, direccion_ref, lat, lng, "
            "preferencia_contacto, necesidad_habitual) VALUES ("
            f"{_sql_val(am['id'])}, {_sql_val(fk(am.get('usuario_id'), usr_ids))}, "
            f"{_sql_val(am.get('nombre', ''))}, {_sql_val(am.get('edad'))}, "
            f"{_sql_val(am.get('condicion_movilidad', ''))}, {_sql_val(am.get('condicion_salud', ''))}, "
            f"{_sql_val(am.get('ultimo_contacto', ''))}, {_sql_val(int(am.get('dias_sin_contacto', 0)))}, "
            f"{_sql_val(am.get('direccion_ref', ''))}, "
            f"{_sql_val(float(am.get('lat', centro['lat'])))}, {_sql_val(float(am.get('lng', centro['lng'])))}, "
            f"{_sql_val(am.get('preferencia_contacto', ''))}, {_sql_val(am.get('necesidad_habitual', ''))}"
            ") ON CONFLICT (id) DO NOTHING;"
        )

    for c in comercios:
        lines.append(
            "INSERT INTO comercios (id, barrio_id, propietario_usuario_id, nombre, rubro, "
            "encargado, horario_cierre, distancia_metros, lat, lng, excedente_habitual, "
            "direccion_ref, destino_sugerido, telefono) VALUES ("
            f"{_sql_val(c['id'])}, {_sql_val(barrio_id)}, {_sql_val(fk(c.get('propietario_usuario_id'), usr_ids))}, "
            f"{_sql_val(c.get('nombre', ''))}, {_sql_val(c.get('rubro', ''))}, "
            f"{_sql_val(c.get('encargado', ''))}, {_sql_val(c.get('horario_cierre', ''))}, "
            f"{_sql_val(int(c.get('distancia_metros', 0)))}, "
            f"{_sql_val(float(c.get('lat', centro['lat'])))}, {_sql_val(float(c.get('lng', centro['lng'])))}, "
            f"{_sql_val(c.get('excedente_habitual', ''))}, {_sql_val(c.get('direccion_ref', ''))}, "
            f"{_sql_val(c.get('destino_sugerido', ''))}, {_sql_val(c.get('telefono', ''))}"
            ") ON CONFLICT (id) DO NOTHING;"
        )

    for o in ofertas:
        lines.append(
            "INSERT INTO ofertas_alimentos (id, ofertante_id, comercio_id, titulo, descripcion, "
            "cantidad_raciones, raciones_disponibles, modalidad, precio_simbolico, estado_alimento, "
            "imagen_url, moderacion_estado, ofertante_nombre, ofertante_rating, direccion_ref, lat, lng, "
            "disponible_hasta, estado, creada_en) VALUES ("
            f"{_sql_val(o['id'])}, {_sql_val(fk(o.get('ofertante_id'), usr_ids))}, "
            f"{_sql_val(fk(o.get('comercio_id'), com_ids))}, {_sql_val(o.get('titulo', ''))}, "
            f"{_sql_val(o.get('descripcion', ''))}, {_sql_val(int(o.get('cantidad_raciones', 1)))}, "
            f"{_sql_val(int(o.get('raciones_disponibles', 1)))}, {_sql_val(o.get('modalidad', 'gratis'))}, "
            f"{_sql_val(int(o.get('precio_simbolico', 0)))}, {_sql_val(o.get('estado_alimento', 'lista_para_servir'))}, "
            f"{_sql_val(o.get('imagen_url', ''))}, {_sql_val(o.get('moderacion_estado', 'aprobada_local'))}, "
            f"{_sql_val(o.get('ofertante_nombre', ''))}, "
            f"{_sql_val(float(o.get('ofertante_rating', 5.0)))}, {_sql_val(o.get('direccion_ref', ''))}, "
            f"{_sql_val(float(o.get('lat', centro['lat'])))}, {_sql_val(float(o.get('lng', centro['lng'])))}, "
            f"{_sql_val(o.get('disponible_hasta', ''))}, {_sql_val(o.get('estado', 'disponible'))}, "
            f"{_sql_val(o.get('creada_en'))}) ON CONFLICT (id) DO NOTHING;"
        )

    for s in solicitudes:
        lines.append(
            "INSERT INTO solicitudes (id, solicitante_usuario_id, pilar, solicitante, descripcion, "
            "urgencia, estado, direccion_ref, lat, lng, creada_en) VALUES ("
            f"{_sql_val(s['id'])}, {_sql_val(fk(s.get('solicitante_usuario_id'), usr_ids))}, "
            f"{_sql_val(s.get('pilar', 'Manos del Barrio'))}, {_sql_val(s.get('solicitante', ''))}, "
            f"{_sql_val(s.get('descripcion', ''))}, {_sql_val(s.get('urgencia', 'media'))}, "
            f"{_sql_val(s.get('estado', 'abierta'))}, {_sql_val(s.get('direccion_ref', ''))}, "
            f"{_sql_val(float(s.get('lat', centro['lat'])))}, {_sql_val(float(s.get('lng', centro['lng'])))}, "
            f"{_sql_val(s.get('creada_en'))}) ON CONFLICT (id) DO NOTHING;"
        )

    for e in emergencias:
        lines.append(
            "INSERT INTO emergencias (id, reportado_por_usuario_id, tipo, etiqueta, titulo, "
            "descripcion, reportado_por, direccion_ref, lat, lng, difusion, requiere_aceptacion, "
            "protocolo_json, adultos_mayores_en_zona_json, vecinos_a_salvo_json, estado, creada_en, resuelta_en) VALUES ("
            f"{_sql_val(e['id'])}, {_sql_val(fk(e.get('reportado_por_usuario_id'), usr_ids))}, "
            f"{_sql_val(e.get('tipo', 'robo'))}, {_sql_val(e.get('etiqueta', 'Emergencia General'))}, "
            f"{_sql_val(e.get('titulo', ''))}, {_sql_val(e.get('descripcion', ''))}, "
            f"{_sql_val(e.get('reportado_por', ''))}, {_sql_val(e.get('direccion_ref', ''))}, "
            f"{_sql_val(float(e.get('lat', centro['lat'])))}, {_sql_val(float(e.get('lng', centro['lng'])))}, "
            f"{_sql_val(e.get('difusion', 'general'))}, {1 if e.get('requiere_aceptacion') else 0}, "
            f"{_sql_val(json.dumps(e.get('protocolo'), ensure_ascii=False) if e.get('protocolo') is not None else None)}, "
            f"{_sql_val(json.dumps(e.get('adultos_mayores_en_zona') or [], ensure_ascii=False))}, "
            f"{_sql_val(json.dumps(e.get('vecinos_a_salvo') or [], ensure_ascii=False))}, "
            f"{_sql_val(e.get('estado', 'activa'))}, {_sql_val(e.get('creada_en'))}, {_sql_val(e.get('resuelta_en'))}"
            ") ON CONFLICT (id) DO NOTHING;"
        )

    for t in trabajos:
        lines.append(
            "INSERT INTO ofertas_trabajo (id, publicado_por_id, publicado_por_nombre, "
            "publicado_por_rating, titulo, descripcion, categoria, pago_estimado, modalidad_pago, "
            "requiere_historial_verificado, direccion_ref, lat, lng, estado, creada_en) VALUES ("
            f"{_sql_val(t['id'])}, {_sql_val(fk(t.get('publicado_por_id'), usr_ids))}, "
            f"{_sql_val(t.get('publicado_por_nombre', 'Vecino/a'))}, "
            f"{_sql_val(float(t.get('publicado_por_rating', 5.0)))}, {_sql_val(t.get('titulo', ''))}, "
            f"{_sql_val(t.get('descripcion', ''))}, {_sql_val(t.get('categoria', 'otros'))}, "
            f"{_sql_val(int(t.get('pago_estimado', 0)))}, {_sql_val(t.get('modalidad_pago', 'monto_fijo'))}, "
            f"{1 if t.get('requiere_historial_verificado') else 0}, {_sql_val(t.get('direccion_ref', ''))}, "
            f"{_sql_val(float(t.get('lat', centro['lat'])))}, {_sql_val(float(t.get('lng', centro['lng'])))}, "
            f"{_sql_val(t.get('estado', 'abierta'))}, {_sql_val(t.get('creada_en'))}"
            ") ON CONFLICT (id) DO NOTHING;"
        )

    for m in matches:
        vol_raw = m.get("voluntario_id")
        lines.append(
            "INSERT INTO matches (id, accion_id, solicitud_id, alimento_id, trabajo_id, solicitante_id, "
            "voluntario_usuario_id, voluntario_perfil_id, voluntario_id_raw, pilar, titulo, "
            "voluntario_nombre, voluntario_telefono, destinatario, direccion_ref, distancia_metros, "
            "mensaje_propuesto, lat_origen, lng_origen, lat_destino, lng_destino, "
            "voluntarios_rechazados_json, roles_calificados_json, estado, motivo_rechazo, "
            "creado_en, respondido_en, finalizado_en) VALUES ("
            f"{_sql_val(m['id'])}, {_sql_val(m.get('accion_id'))}, "
            f"{_sql_val(fk(m.get('solicitud_id'), sol_ids))}, {_sql_val(fk(m.get('alimento_id'), alim_ids))}, "
            f"{_sql_val(fk(m.get('trabajo_id'), trab_ids))}, "
            f"{_sql_val(fk(m.get('solicitante_id'), usr_ids))}, {_sql_val(fk(vol_raw, usr_ids))}, "
            f"{_sql_val(fk(vol_raw, vol_ids))}, {_sql_val(vol_raw)}, {_sql_val(m.get('pilar', ''))}, "
            f"{_sql_val(m.get('titulo', ''))}, {_sql_val(m.get('voluntario_nombre', ''))}, "
            f"{_sql_val(m.get('voluntario_telefono', ''))}, {_sql_val(m.get('destinatario', ''))}, "
            f"{_sql_val(m.get('direccion_ref', ''))}, {_sql_val(int(m.get('distancia_metros', 0)))}, "
            f"{_sql_val(m.get('mensaje_propuesto', ''))}, {_sql_val(m.get('lat_origen'))}, "
            f"{_sql_val(m.get('lng_origen'))}, {_sql_val(m.get('lat_destino'))}, "
            f"{_sql_val(m.get('lng_destino'))}, "
            f"{_sql_val(json.dumps(m.get('voluntarios_rechazados') or [], ensure_ascii=False))}, "
            f"{_sql_val(json.dumps(m.get('roles_calificados') or [], ensure_ascii=False))}, "
            f"{_sql_val(m.get('estado', 'pendiente_aceptacion'))}, {_sql_val(m.get('motivo_rechazo'))}, "
            f"{_sql_val(m.get('creado_en'))}, {_sql_val(m.get('respondido_en'))}, {_sql_val(m.get('finalizado_en'))}"
            ") ON CONFLICT (id) DO NOTHING;"
        )

    for c in calificaciones:
        ev_raw = c.get("evaluado_id")
        lines.append(
            "INSERT INTO calificaciones (id, match_id, evaluador_id, evaluado_id, evaluado_id_raw, "
            "rol_evaluador, evaluador_nombre, evaluado_nombre, estrellas, comentario, creada_en) VALUES ("
            f"{_sql_val(c['id'])}, {_sql_val(fk(c.get('match_id'), match_ids))}, "
            f"{_sql_val(fk(c.get('evaluador_id'), usr_ids))}, {_sql_val(fk(ev_raw, usr_ids))}, "
            f"{_sql_val(ev_raw)}, {_sql_val(c.get('rol_evaluador', 'receptor'))}, "
            f"{_sql_val(c.get('evaluador_nombre', ''))}, {_sql_val(c.get('evaluado_nombre', ''))}, "
            f"{_sql_val(int(c.get('estrellas', 5)))}, {_sql_val(c.get('comentario', ''))}, "
            f"{_sql_val(c.get('creada_en'))}) ON CONFLICT (id) DO NOTHING;"
        )

    for n in notificaciones:
        lines.append(
            "INSERT INTO notificaciones (id, usuario_id, usuario_nombre, alimento_id, emergencia_id, "
            "tipo, prioridad, titulo, mensaje, distancia_metros, minutos_caminando, leida, creada_en) VALUES ("
            f"{_sql_val(n['id'])}, {_sql_val(fk(n.get('usuario_id'), usr_ids))}, "
            f"{_sql_val(n.get('usuario_nombre', ''))}, {_sql_val(fk(n.get('alimento_id'), alim_ids))}, "
            f"{_sql_val(fk(n.get('emergencia_id'), emg_ids))}, {_sql_val(n.get('tipo', 'alerta'))}, "
            f"{_sql_val(n.get('prioridad', 'media'))}, {_sql_val(n.get('titulo', ''))}, "
            f"{_sql_val(n.get('mensaje', ''))}, {_sql_val(n.get('distancia_metros'))}, "
            f"{_sql_val(n.get('minutos_caminando'))}, {1 if n.get('leida') else 0}, "
            f"{_sql_val(n.get('creada_en'))}) ON CONFLICT (id) DO NOTHING;"
        )

    for a in acciones:
        vol_raw = a.get("voluntario_id")
        lines.append(
            "INSERT INTO acciones_coordinadas (id, accion_id, match_id, solicitud_id, "
            "voluntario_perfil_id, voluntario_id_raw, pilar, titulo, voluntario_nombre, "
            "destinatario, mensaje_enviado, canal, estado, coordinada_en) VALUES ("
            f"{_sql_val(a['id'])}, {_sql_val(a.get('accion_id'))}, "
            f"{_sql_val(fk(a.get('match_id'), match_ids))}, {_sql_val(fk(a.get('solicitud_id'), sol_ids))}, "
            f"{_sql_val(fk(vol_raw, vol_ids))}, {_sql_val(vol_raw)}, {_sql_val(a.get('pilar', ''))}, "
            f"{_sql_val(a.get('titulo', ''))}, {_sql_val(a.get('voluntario_nombre', ''))}, "
            f"{_sql_val(a.get('destinatario', ''))}, {_sql_val(a.get('mensaje_enviado', ''))}, "
            f"{_sql_val(a.get('canal', 'WhatsApp'))}, {_sql_val(a.get('estado', 'coordinada'))}, "
            f"{_sql_val(a.get('coordinada_en'))}) ON CONFLICT (id) DO NOTHING;"
        )

    for mm in estado.get("mensajes_match", []):
        if mm.get("match_id") not in match_ids:
            continue
        lines.append(
            "INSERT INTO mensajes_match (id, match_id, remitente_id, remitente_nombre, "
            "rol_remitente, texto, creado_en) VALUES ("
            f"{_sql_val(mm['id'])}, {_sql_val(mm['match_id'])}, "
            f"{_sql_val(fk(mm.get('remitente_id'), usr_ids))}, {_sql_val(mm.get('remitente_nombre', 'Vecino/a'))}, "
            f"{_sql_val(mm.get('rol_remitente', 'vecino'))}, {_sql_val(mm.get('texto', ''))}, "
            f"{_sql_val(mm.get('creado_en'))}) ON CONFLICT (id) DO NOTHING;"
        )

    for ec in estado.get("emergencia_confirmaciones", []):
        if ec.get("emergencia_id") not in emg_ids:
            continue
        lines.append(
            "INSERT INTO emergencia_confirmaciones (id, emergencia_id, usuario_id, "
            "usuario_nombre, lat, lng, distancia_metros, creada_en) VALUES ("
            f"{_sql_val(ec['id'])}, {_sql_val(ec['emergencia_id'])}, "
            f"{_sql_val(fk(ec.get('usuario_id'), usr_ids))}, {_sql_val(ec.get('usuario_nombre', 'Vecino/a'))}, "
            f"{_sql_val(float(ec['lat']))}, {_sql_val(float(ec['lng']))}, "
            f"{_sql_val(float(ec.get('distancia_metros', 0.0)))}, {_sql_val(ec.get('creada_en'))}"
            ") ON CONFLICT (id) DO NOTHING;"
        )

    lines.extend(["", "COMMIT;", ""])
    return "\n".join(lines)


def _generar_dynamodb_batch(estado: dict[str, Any]) -> dict[str, Any]:
    usuarios_clean = []
    for u in estado.get("usuarios", []):
        copia = dict(u)
        copia.pop("pin_hash", None)
        usuarios_clean.append(copia)

    return {
        "nexovecinal-usuarios-prod": [_ddb_put_request(u) for u in usuarios_clean],
        "nexovecinal-alimentos-prod": [
            _ddb_put_request(o) for o in estado.get("ofertas_alimentos", [])
        ],
        "nexovecinal-trabajos-prod": [
            _ddb_put_request(t) for t in estado.get("ofertas_trabajo", [])
        ],
        "nexovecinal-matches-prod": [_ddb_put_request(m) for m in estado.get("matches", [])],
        "nexovecinal-mensajes-prod": [
            _ddb_put_request(mm) for mm in estado.get("mensajes_match", [])
        ],
        "nexovecinal-emergencias-prod": [
            _ddb_put_request(e) for e in estado.get("emergencias_activas", [])
        ],
        "nexovecinal-comunidad-prod": [
            _ddb_put_request(
                {
                    "id": "comunidad",
                    "payload_json": json.dumps(estado, ensure_ascii=False),
                }
            )
        ],
    }


def _escribir_cognito_csv(estado: dict[str, Any], destino: Path) -> None:
    """Genera el CSV oficial compatible con Amazon Cognito User Pool CSV Import."""
    headers = [
        "name",
        "given_name",
        "family_name",
        "middle_name",
        "nickname",
        "preferred_username",
        "profile",
        "picture",
        "website",
        "email",
        "email_verified",
        "gender",
        "birthdate",
        "zoneinfo",
        "locale",
        "phone_number",
        "phone_number_verified",
        "address",
        "updated_at",
        "cognito:mfa_enabled",
        "cognito:username",
    ]
    with destino.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=headers)
        writer.writeheader()
        for u in estado.get("usuarios", []):
            nombre = u.get("nombre", "Vecino")
            partes = nombre.split(" ", 1)
            writer.writerow(
                {
                    "name": nombre,
                    "given_name": partes[0],
                    "family_name": partes[1] if len(partes) > 1 else "Barrio",
                    "email": u.get("email", ""),
                    "email_verified": "true",
                    "locale": "es-CL",
                    "address": u.get("direccion_ref", "Villa Esperanza Norte"),
                    "cognito:mfa_enabled": "false",
                    "cognito:username": u.get("email") or u["id"],
                }
            )


def exportar_bundle_aws(
    estado: dict[str, Any],
    output_dir: Path | str | None = None,
    uploads_dir: Path | str | None = None,
) -> dict[str, Any]:
    """Exporta todo el modelo relacional a RDS PostgreSQL, DynamoDB, Cognito y S3."""
    out = Path(output_dir) if output_dir else DEFAULT_EXPORT_DIR
    out.mkdir(parents=True, exist_ok=True)
    up_dir = Path(uploads_dir) if uploads_dir else UPLOADS_ALIMENTOS_DIR

    rds_path = out / "rds_aurora_postgres_seed.sql"
    ddb_path = out / "dynamodb_batch_write.json"
    cognito_path = out / "cognito_users_import.csv"
    s3_path = out / "s3_uploads_manifest.json"
    manifest_path = out / "aws_migration_manifest.json"

    rds_path.write_text(_generar_sql_seed(estado), encoding="utf-8")

    ddb_payload = _generar_dynamodb_batch(estado)
    ddb_path.write_text(
        json.dumps(ddb_payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    _escribir_cognito_csv(estado, cognito_path)

    archivos_locales = sorted(p.name for p in up_dir.glob("*")) if up_dir.exists() else []
    s3_manifest = {
        "bucket_placeholder": "nexovecinal-alimentos-prod-<AWS_ACCOUNT_ID>",
        "prefix": "alimentos/",
        "comando_sync": "aws s3 sync backend/uploads/alimentos/ s3://<UPLOADS_BUCKET>/alimentos/",
        "archivos": [
            {
                "local_path": f"backend/uploads/alimentos/{nombre}",
                "s3_key": f"alimentos/{nombre}",
            }
            for nombre in archivos_locales
        ],
    }
    s3_path.write_text(
        json.dumps(s3_manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    tablas_conteo = {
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

    manifest = {
        "proyecto": "NexoVecinal AI",
        "generado_en": datetime.now(timezone.utc).isoformat(),
        "directorio_salida": str(out),
        "tablas": tablas_conteo,
        "artefactos": {
            "rds_aurora_postgres_seed": str(rds_path),
            "dynamodb_batch_write": str(ddb_path),
            "cognito_users_import": str(cognito_path),
            "s3_uploads_manifest": str(s3_path),
            "aws_migration_manifest": str(manifest_path),
        },
        "comandos_despliegue_aws": {
            "sam_deploy": "sam build -t infra/template.yaml && sam deploy --guided",
            "rds_postgres": "psql $DATABASE_URL -f infra/exports/rds_aurora_postgres_seed.sql",
            "dynamodb": "aws dynamodb batch-write-item --request-items file://infra/exports/dynamodb_batch_write.json",
            "s3_uploads": "aws s3 sync backend/uploads/alimentos/ s3://<UPLOADS_BUCKET>/alimentos/",
            "cognito": "aws cognito-idp create-user-import-job --pool-name nexovecinal-users-prod --user-pool-id <USER_POOL_ID> --cloud-watch-logs-role-arn <ROLE_ARN>",
        },
    }
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifest


def main() -> None:
    from services import get_repository

    repo = get_repository()
    estado = repo.obtener_estado_completo()
    manifest = exportar_bundle_aws(estado)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
