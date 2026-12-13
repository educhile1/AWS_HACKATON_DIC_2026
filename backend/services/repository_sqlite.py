"""Implementación relacional de ComunidadRepository sobre SQLite 3 (local).

Usa el mismo esquema SQL normalizado de `backend/data/schema_aws.sql` que luego se
exporta directamente a Amazon RDS / Aurora PostgreSQL o Amazon DynamoDB.
"""

from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path
from typing import Any

from services.repository import (
    BACKEND_DIR,
    DEFAULT_CENTRO,
    SEED_DB_PATH,
    ComunidadRepository,
    normalizar_preferencias_notificaciones,
)

DEFAULT_SQLITE_PATH = BACKEND_DIR / "data" / "nexovecinal.db"
SCHEMA_SQL_PATH = BACKEND_DIR / "data" / "schema_aws.sql"


def _loads_list(raw: str | None) -> list[Any]:
    if not raw:
        return []
    try:
        val = json.loads(raw)
        return val if isinstance(val, list) else []
    except Exception:
        return []


def _loads_dict(raw: str | None) -> dict[str, Any] | None:
    if not raw:
        return None
    try:
        val = json.loads(raw)
        return val if isinstance(val, dict) else None
    except Exception:
        return None


class ComunidadSQLiteRepository(ComunidadRepository):
    """Repositorio relacional local en SQLite 3 con claves foráneas activas."""

    def __init__(
        self,
        db_path: Path | str | None = None,
        seed_path: Path | str | None = None,
        schema_path: Path | str | None = None,
    ) -> None:
        self.sqlite_path = Path(db_path) if db_path else DEFAULT_SQLITE_PATH
        self.schema_path = Path(schema_path) if schema_path else SCHEMA_SQL_PATH
        super().__init__(db_path=self.sqlite_path, seed_path=seed_path or SEED_DB_PATH)

    def _connect(self) -> sqlite3.Connection:
        self.sqlite_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.sqlite_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _asegurar_db(self) -> None:
        """Crea el esquema relacional si no existe, aplica migraciones menores y carga seed."""
        with self._connect() as conn:
            schema_sql = self.schema_path.read_text(encoding="utf-8")
            conn.executescript(schema_sql)
            cols_matches = {
                row["name"] for row in conn.execute("PRAGMA table_info(matches);").fetchall()
            }
            if "trabajo_id" not in cols_matches:
                conn.execute(
                    "ALTER TABLE matches ADD COLUMN trabajo_id TEXT REFERENCES ofertas_trabajo(id) ON DELETE SET NULL;"
                )
            cols_emg = {
                row["name"] for row in conn.execute("PRAGMA table_info(emergencias);").fetchall()
            }
            if "vecinos_a_salvo_json" not in cols_emg:
                conn.execute(
                    "ALTER TABLE emergencias ADD COLUMN vecinos_a_salvo_json TEXT NOT NULL DEFAULT '[]';"
                )
            cols_alim = {
                row["name"] for row in conn.execute("PRAGMA table_info(ofertas_alimentos);").fetchall()
            }
            if "moderacion_estado" not in cols_alim:
                conn.execute(
                    "ALTER TABLE ofertas_alimentos ADD COLUMN moderacion_estado TEXT NOT NULL DEFAULT 'aprobada_local';"
                )
            cols_usr = {
                row["name"] for row in conn.execute("PRAGMA table_info(usuarios);").fetchall()
            }
            if "preferencias_notificaciones_json" not in cols_usr:
                conn.execute(
                    "ALTER TABLE usuarios ADD COLUMN preferencias_notificaciones_json TEXT NOT NULL "
                    "DEFAULT '{\"alimentos\":true,\"trabajos\":true,\"cuidado_mayor\":true,\"manos_barrio\":true,\"emergencias\":true,\"radio_aviso_metros\":1000}';"
                )
            count = conn.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0]
            trab_count = conn.execute("SELECT COUNT(*) FROM ofertas_trabajo").fetchone()[0]
            cal_count = conn.execute("SELECT COUNT(*) FROM calificaciones").fetchone()[0]

        if count == 0 and self.seed_path.exists():
            seed_data = json.loads(self.seed_path.read_text(encoding="utf-8"))
            self._write_db(seed_data)
        elif self.seed_path.exists() and (trab_count == 0 or cal_count == 0):
            seed_data = json.loads(self.seed_path.read_text(encoding="utf-8"))
            with self._lock:
                data = self._read_db()
                changed = False
                if not data.get("ofertas_trabajo") and seed_data.get("ofertas_trabajo"):
                    data["ofertas_trabajo"] = seed_data["ofertas_trabajo"]
                    changed = True
                if not data.get("calificaciones") and seed_data.get("calificaciones"):
                    data["calificaciones"] = seed_data["calificaciones"]
                    changed = True
                if changed:
                    self._write_db(data)

    def reiniciar_demo(self) -> None:
        """Restaura las 12 tablas relacionales desde `comunidad_db.seed.json`."""
        with self._lock:
            seed_data = json.loads(self.seed_path.read_text(encoding="utf-8"))
            self._write_db(seed_data)

    def _read_db(self) -> dict[str, Any]:
        with self._connect() as conn:
            barrio_row = conn.execute("SELECT * FROM barrios LIMIT 1").fetchone()
            barrio = (
                {
                    "id": barrio_row["id"],
                    "nombre": barrio_row["nombre"],
                    "comuna": barrio_row["comuna"],
                    "ciudad": barrio_row["ciudad"],
                    "centro": {
                        "lat": float(barrio_row["centro_lat"]),
                        "lng": float(barrio_row["centro_lng"]),
                    },
                }
                if barrio_row
                else {
                    "id": "barrio-01",
                    "nombre": "Villa Esperanza Norte",
                    "centro": dict(DEFAULT_CENTRO),
                }
            )

            usuarios = [
                {
                    "id": r["id"],
                    "barrio_id": r["barrio_id"],
                    "es_demo": bool(r["es_demo"]),
                    **({"rol_demo": r["rol_demo"]} if r["rol_demo"] else {}),
                    "nombre": r["nombre"],
                    "email": r["email"],
                    "descripcion": r["descripcion"],
                    "direccion_ref": r["direccion_ref"],
                    "lat": float(r["lat"]),
                    "lng": float(r["lng"]),
                    "necesidades": _loads_list(r["necesidades_json"]),
                    "capacidades": _loads_list(r["capacidades_json"]),
                    "preferencias_notificaciones": normalizar_preferencias_notificaciones(
                        _loads_dict(r["preferencias_notificaciones_json"])
                    ),
                    "rating": float(r["rating"]),
                    "total_calificaciones": int(r["total_calificaciones"]),
                    "ayudas_completadas": int(r["ayudas_completadas"]),
                    "avatar_color": r["avatar_color"],
                    "pin_hash": r["pin_hash"],
                }
                for r in conn.execute("SELECT * FROM usuarios ORDER BY rowid").fetchall()
            ]

            voluntarios = [
                {
                    "id": r["id"],
                    "usuario_id": r["usuario_id"],
                    "nombre": r["nombre"],
                    "edad": r["edad"],
                    "rol": r["rol"],
                    "habilidades": _loads_list(r["habilidades_json"]),
                    "disponibilidad": r["disponibilidad"],
                    "disponible": bool(r["disponible"]),
                    "distancia_metros": int(r["distancia_metros"]),
                    "lat": float(r["lat"]),
                    "lng": float(r["lng"]),
                    "recursos": _loads_list(r["recursos_json"]),
                    "telefono": r["telefono"],
                    "sector": r["sector"],
                    "calificacion": float(r["calificacion"]),
                    "acciones_completadas": int(r["acciones_completadas"]),
                }
                for r in conn.execute("SELECT * FROM voluntarios ORDER BY rowid").fetchall()
            ]

            adultos_mayores = [
                {
                    "id": r["id"],
                    "usuario_id": r["usuario_id"],
                    "nombre": r["nombre"],
                    "edad": r["edad"],
                    "condicion_movilidad": r["condicion_movilidad"],
                    "condicion_salud": r["condicion_salud"],
                    "ultimo_contacto": r["ultimo_contacto"],
                    "dias_sin_contacto": int(r["dias_sin_contacto"]),
                    "direccion_ref": r["direccion_ref"],
                    "lat": float(r["lat"]),
                    "lng": float(r["lng"]),
                    "preferencia_contacto": r["preferencia_contacto"],
                    "necesidad_habitual": r["necesidad_habitual"],
                }
                for r in conn.execute("SELECT * FROM adultos_mayores ORDER BY rowid").fetchall()
            ]

            comercios = [
                {
                    "id": r["id"],
                    "barrio_id": r["barrio_id"],
                    "propietario_usuario_id": r["propietario_usuario_id"],
                    "nombre": r["nombre"],
                    "rubro": r["rubro"],
                    "encargado": r["encargado"],
                    "horario_cierre": r["horario_cierre"],
                    "distancia_metros": int(r["distancia_metros"]),
                    "lat": float(r["lat"]),
                    "lng": float(r["lng"]),
                    "excedente_habitual": r["excedente_habitual"],
                    "direccion_ref": r["direccion_ref"],
                    "destino_sugerido": r["destino_sugerido"],
                    "telefono": r["telefono"],
                }
                for r in conn.execute("SELECT * FROM comercios ORDER BY rowid").fetchall()
            ]

            ofertas_alimentos = [
                {
                    "id": r["id"],
                    "titulo": r["titulo"],
                    "descripcion": r["descripcion"],
                    "cantidad_raciones": int(r["cantidad_raciones"]),
                    "raciones_disponibles": int(r["raciones_disponibles"]),
                    "modalidad": r["modalidad"],
                    "precio_simbolico": int(r["precio_simbolico"]),
                    "estado_alimento": r["estado_alimento"],
                    "imagen_url": r["imagen_url"],
                    "moderacion_estado": r["moderacion_estado"] or "aprobada_local",
                    "ofertante_id": r["ofertante_id"] or "usr-anon",
                    "comercio_id": r["comercio_id"],
                    "ofertante_nombre": r["ofertante_nombre"],
                    "ofertante_rating": float(r["ofertante_rating"]),
                    "direccion_ref": r["direccion_ref"],
                    "lat": float(r["lat"]),
                    "lng": float(r["lng"]),
                    "disponible_hasta": r["disponible_hasta"],
                    "estado": r["estado"],
                    "creada_en": r["creada_en"],
                }
                for r in conn.execute("SELECT * FROM ofertas_alimentos ORDER BY rowid").fetchall()
            ]

            solicitudes_activas = []
            for r in conn.execute("SELECT * FROM solicitudes ORDER BY rowid").fetchall():
                item = {
                    "id": r["id"],
                    "solicitante_usuario_id": r["solicitante_usuario_id"],
                    "pilar": r["pilar"],
                    "solicitante": r["solicitante"],
                    "descripcion": r["descripcion"],
                    "urgencia": r["urgencia"],
                    "estado": r["estado"],
                    "direccion_ref": r["direccion_ref"],
                    "lat": float(r["lat"]),
                    "lng": float(r["lng"]),
                    "creada_en": r["creada_en"],
                }
                if r["aceptada_en"]:
                    item["aceptada_en"] = r["aceptada_en"]
                if r["coordinada_en"]:
                    item["coordinada_en"] = r["coordinada_en"]
                solicitudes_activas.append(item)

            matches = []
            for r in conn.execute("SELECT * FROM matches ORDER BY rowid").fetchall():
                vol_id = r["voluntario_id_raw"] or r["voluntario_perfil_id"] or r["voluntario_usuario_id"]
                item = {
                    "id": r["id"],
                    "accion_id": r["accion_id"],
                    "alimento_id": r["alimento_id"],
                    "solicitud_id": r["solicitud_id"],
                    "trabajo_id": r["trabajo_id"],
                    "pilar": r["pilar"],
                    "titulo": r["titulo"],
                    "voluntario_id": vol_id,
                    "voluntario_nombre": r["voluntario_nombre"],
                    "voluntario_telefono": r["voluntario_telefono"],
                    "solicitante_id": r["solicitante_id"],
                    "destinatario": r["destinatario"],
                    "direccion_ref": r["direccion_ref"],
                    "distancia_metros": int(r["distancia_metros"]),
                    "mensaje_propuesto": r["mensaje_propuesto"],
                    "lat_origen": r["lat_origen"],
                    "lng_origen": r["lng_origen"],
                    "lat_destino": r["lat_destino"],
                    "lng_destino": r["lng_destino"],
                    "voluntarios_rechazados": _loads_list(r["voluntarios_rechazados_json"]),
                    "roles_calificados": _loads_list(r["roles_calificados_json"]),
                    "estado": r["estado"],
                    "motivo_rechazo": r["motivo_rechazo"],
                    "creado_en": r["creado_en"],
                    "respondido_en": r["respondido_en"],
                }
                if r["finalizado_en"]:
                    item["finalizado_en"] = r["finalizado_en"]
                matches.append(item)

            calificaciones = [
                {
                    "id": r["id"],
                    "match_id": r["match_id"],
                    "rol_evaluador": r["rol_evaluador"],
                    "evaluador_nombre": r["evaluador_nombre"],
                    "evaluado_id": r["evaluado_id_raw"] or r["evaluado_id"],
                    "evaluado_nombre": r["evaluado_nombre"],
                    "estrellas": int(r["estrellas"]),
                    "comentario": r["comentario"],
                    "creada_en": r["creada_en"],
                }
                for r in conn.execute("SELECT * FROM calificaciones ORDER BY rowid").fetchall()
            ]

            emergencias_activas = []
            for r in conn.execute(
                "SELECT * FROM emergencias ORDER BY creada_en DESC, rowid DESC"
            ).fetchall():
                item = {
                    "id": r["id"],
                    "reportado_por_usuario_id": r["reportado_por_usuario_id"],
                    "tipo": r["tipo"],
                    "etiqueta": r["etiqueta"],
                    "titulo": r["titulo"],
                    "descripcion": r["descripcion"],
                    "reportado_por": r["reportado_por"],
                    "direccion_ref": r["direccion_ref"],
                    "lat": float(r["lat"]),
                    "lng": float(r["lng"]),
                    "difusion": r["difusion"],
                    "requiere_aceptacion": bool(r["requiere_aceptacion"]),
                    "estado": r["estado"],
                    "creada_en": r["creada_en"],
                }
                prot = _loads_dict(r["protocolo_json"])
                if prot is not None:
                    item["protocolo"] = prot
                am_zona = _loads_list(r["adultos_mayores_en_zona_json"])
                if am_zona:
                    item["adultos_mayores_en_zona"] = am_zona
                salvos = _loads_list(r["vecinos_a_salvo_json"])
                item["vecinos_a_salvo"] = salvos
                item["total_vecinos_a_salvo"] = len(salvos)
                if r["resuelta_en"]:
                    item["resuelta_en"] = r["resuelta_en"]
                emergencias_activas.append(item)

            notificaciones = [
                {
                    "id": r["id"],
                    "usuario_id": r["usuario_id"],
                    "usuario_nombre": r["usuario_nombre"],
                    "alimento_id": r["alimento_id"],
                    "emergencia_id": r["emergencia_id"],
                    "tipo": r["tipo"],
                    "prioridad": r["prioridad"],
                    "titulo": r["titulo"],
                    "mensaje": r["mensaje"],
                    "distancia_metros": r["distancia_metros"],
                    "minutos_caminando": r["minutos_caminando"],
                    "leida": bool(r["leida"]),
                    "creada_en": r["creada_en"],
                }
                for r in conn.execute("SELECT * FROM notificaciones ORDER BY rowid").fetchall()
            ]

            acciones_coordinadas = [
                {
                    "id": r["id"],
                    "accion_id": r["accion_id"],
                    "match_id": r["match_id"],
                    "solicitud_id": r["solicitud_id"],
                    "pilar": r["pilar"],
                    "titulo": r["titulo"],
                    "voluntario_id": r["voluntario_id_raw"] or r["voluntario_perfil_id"],
                    "voluntario_nombre": r["voluntario_nombre"],
                    "destinatario": r["destinatario"],
                    "mensaje_enviado": r["mensaje_enviado"],
                    "canal": r["canal"],
                    "estado": r["estado"],
                    "coordinada_en": r["coordinada_en"],
                }
                for r in conn.execute("SELECT * FROM acciones_coordinadas ORDER BY rowid").fetchall()
            ]

            mensajes_match = [
                {
                    "id": r["id"],
                    "match_id": r["match_id"],
                    "remitente_id": r["remitente_id"],
                    "remitente_nombre": r["remitente_nombre"],
                    "rol_remitente": r["rol_remitente"],
                    "texto": r["texto"],
                    "creado_en": r["creado_en"],
                }
                for r in conn.execute("SELECT * FROM mensajes_match ORDER BY rowid").fetchall()
            ]

            emergencia_confirmaciones = [
                {
                    "id": r["id"],
                    "emergencia_id": r["emergencia_id"],
                    "usuario_id": r["usuario_id"],
                    "usuario_nombre": r["usuario_nombre"],
                    "lat": float(r["lat"]),
                    "lng": float(r["lng"]),
                    "distancia_metros": float(r["distancia_metros"]),
                    "creada_en": r["creada_en"],
                }
                for r in conn.execute("SELECT * FROM emergencia_confirmaciones ORDER BY rowid").fetchall()
            ]

            ofertas_trabajo = [
                {
                    "id": r["id"],
                    "publicado_por_id": r["publicado_por_id"],
                    "publicado_por_nombre": r["publicado_por_nombre"],
                    "publicado_por_rating": float(r["publicado_por_rating"]),
                    "titulo": r["titulo"],
                    "descripcion": r["descripcion"],
                    "categoria": r["categoria"],
                    "pago_estimado": int(r["pago_estimado"]),
                    "modalidad_pago": r["modalidad_pago"],
                    "requiere_historial_verificado": bool(r["requiere_historial_verificado"]),
                    "direccion_ref": r["direccion_ref"],
                    "lat": float(r["lat"]),
                    "lng": float(r["lng"]),
                    "estado": r["estado"],
                    "creada_en": r["creada_en"],
                }
                for r in conn.execute("SELECT * FROM ofertas_trabajo ORDER BY rowid").fetchall()
            ]

        return {
            "barrio": barrio,
            "voluntarios": voluntarios,
            "adultos_mayores": adultos_mayores,
            "comercios": comercios,
            "solicitudes_activas": solicitudes_activas,
            "acciones_coordinadas": acciones_coordinadas,
            "matches": matches,
            "emergencias_activas": emergencias_activas,
            "usuarios": usuarios,
            "ofertas_alimentos": ofertas_alimentos,
            "ofertas_trabajo": ofertas_trabajo,
            "calificaciones": calificaciones,
            "notificaciones": notificaciones,
            "mensajes_match": mensajes_match,
            "emergencia_confirmaciones": emergencia_confirmaciones,
        }

    def _write_db(self, data: dict[str, Any]) -> None:
        barrio = data.get("barrio") or {}
        barrio_id = barrio.get("id") or "barrio-01"
        centro = barrio.get("centro") or DEFAULT_CENTRO

        usuarios = data.get("usuarios", [])
        voluntarios = data.get("voluntarios", [])
        adultos_mayores = data.get("adultos_mayores", [])
        comercios = data.get("comercios", [])
        ofertas = data.get("ofertas_alimentos", [])
        trabajos = data.get("ofertas_trabajo", [])
        solicitudes = data.get("solicitudes_activas", [])
        matches = data.get("matches", [])
        calificaciones = data.get("calificaciones", [])
        emergencias = data.get("emergencias_activas", [])
        notificaciones = data.get("notificaciones", [])
        acciones = data.get("acciones_coordinadas", [])
        mensajes_match = data.get("mensajes_match", [])
        emergencia_confirmaciones = data.get("emergencia_confirmaciones", [])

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

        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE;")
            for tbl in (
                "emergencia_confirmaciones",
                "mensajes_match",
                "acciones_coordinadas",
                "notificaciones",
                "calificaciones",
                "matches",
                "ofertas_trabajo",
                "ofertas_alimentos",
                "emergencias",
                "solicitudes",
                "comercios",
                "adultos_mayores",
                "voluntarios",
                "usuarios",
                "barrios",
            ):
                conn.execute(f"DELETE FROM {tbl};")

            conn.execute(
                """
                INSERT INTO barrios (id, nombre, comuna, ciudad, centro_lat, centro_lng)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    barrio_id,
                    barrio.get("nombre", "Villa Esperanza Norte"),
                    barrio.get("comuna", ""),
                    barrio.get("ciudad", ""),
                    float(centro.get("lat", DEFAULT_CENTRO["lat"])),
                    float(centro.get("lng", DEFAULT_CENTRO["lng"])),
                ),
            )

            for u in usuarios:
                conn.execute(
                    """
                    INSERT INTO usuarios (
                        id, barrio_id, nombre, email, pin_hash, es_demo, rol_demo,
                        descripcion, direccion_ref, lat, lng, necesidades_json,
                        capacidades_json, preferencias_notificaciones_json, rating,
                        total_calificaciones, ayudas_completadas, avatar_color, creado_en
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        u["id"],
                        barrio_id,
                        u.get("nombre", ""),
                        u.get("email", f"{u['id']}@barrio.cl"),
                        u.get("pin_hash", ""),
                        1 if u.get("es_demo") else 0,
                        u.get("rol_demo"),
                        u.get("descripcion", ""),
                        u.get("direccion_ref", ""),
                        float(u.get("lat", centro.get("lat", DEFAULT_CENTRO["lat"]))),
                        float(u.get("lng", centro.get("lng", DEFAULT_CENTRO["lng"]))),
                        json.dumps(u.get("necesidades") or [], ensure_ascii=False),
                        json.dumps(u.get("capacidades") or [], ensure_ascii=False),
                        json.dumps(
                            normalizar_preferencias_notificaciones(
                                u.get("preferencias_notificaciones")
                            ),
                            ensure_ascii=False,
                        ),
                        float(u.get("rating", 5.0)),
                        int(u.get("total_calificaciones", 0)),
                        int(u.get("ayudas_completadas", 0)),
                        u.get("avatar_color", "#0f172a"),
                        u.get("creado_en"),
                    ),
                )

            for v in voluntarios:
                conn.execute(
                    """
                    INSERT INTO voluntarios (
                        id, usuario_id, nombre, edad, rol, habilidades_json,
                        disponibilidad, disponible, distancia_metros, lat, lng,
                        recursos_json, telefono, sector, calificacion, acciones_completadas
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        v["id"],
                        fk(v.get("usuario_id"), usr_ids),
                        v.get("nombre", ""),
                        v.get("edad"),
                        v.get("rol", ""),
                        json.dumps(v.get("habilidades") or [], ensure_ascii=False),
                        v.get("disponibilidad", ""),
                        1 if v.get("disponible", True) else 0,
                        int(v.get("distancia_metros", 0)),
                        float(v.get("lat", centro.get("lat", DEFAULT_CENTRO["lat"]))),
                        float(v.get("lng", centro.get("lng", DEFAULT_CENTRO["lng"]))),
                        json.dumps(v.get("recursos") or [], ensure_ascii=False),
                        v.get("telefono", ""),
                        v.get("sector", ""),
                        float(v.get("calificacion", 5.0)),
                        int(v.get("acciones_completadas", 0)),
                    ),
                )

            for am in adultos_mayores:
                conn.execute(
                    """
                    INSERT INTO adultos_mayores (
                        id, usuario_id, nombre, edad, condicion_movilidad, condicion_salud,
                        ultimo_contacto, dias_sin_contacto, direccion_ref, lat, lng,
                        preferencia_contacto, necesidad_habitual
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        am["id"],
                        fk(am.get("usuario_id"), usr_ids),
                        am.get("nombre", ""),
                        am.get("edad"),
                        am.get("condicion_movilidad", ""),
                        am.get("condicion_salud", ""),
                        am.get("ultimo_contacto", ""),
                        int(am.get("dias_sin_contacto", 0)),
                        am.get("direccion_ref", ""),
                        float(am.get("lat", centro.get("lat", DEFAULT_CENTRO["lat"]))),
                        float(am.get("lng", centro.get("lng", DEFAULT_CENTRO["lng"]))),
                        am.get("preferencia_contacto", ""),
                        am.get("necesidad_habitual", ""),
                    ),
                )

            for c in comercios:
                conn.execute(
                    """
                    INSERT INTO comercios (
                        id, barrio_id, propietario_usuario_id, nombre, rubro, encargado,
                        horario_cierre, distancia_metros, lat, lng, excedente_habitual,
                        direccion_ref, destino_sugerido, telefono
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        c["id"],
                        barrio_id,
                        fk(c.get("propietario_usuario_id"), usr_ids),
                        c.get("nombre", ""),
                        c.get("rubro", ""),
                        c.get("encargado", ""),
                        c.get("horario_cierre", ""),
                        int(c.get("distancia_metros", 0)),
                        float(c.get("lat", centro.get("lat", DEFAULT_CENTRO["lat"]))),
                        float(c.get("lng", centro.get("lng", DEFAULT_CENTRO["lng"]))),
                        c.get("excedente_habitual", ""),
                        c.get("direccion_ref", ""),
                        c.get("destino_sugerido", ""),
                        c.get("telefono", ""),
                    ),
                )

            for o in ofertas:
                conn.execute(
                    """
                    INSERT INTO ofertas_alimentos (
                        id, ofertante_id, comercio_id, titulo, descripcion,
                        cantidad_raciones, raciones_disponibles, modalidad,
                        precio_simbolico, estado_alimento, imagen_url, moderacion_estado,
                        ofertante_nombre, ofertante_rating, direccion_ref,
                        lat, lng, disponible_hasta, estado, creada_en
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        o["id"],
                        fk(o.get("ofertante_id"), usr_ids),
                        fk(o.get("comercio_id"), com_ids),
                        o.get("titulo", ""),
                        o.get("descripcion", ""),
                        int(o.get("cantidad_raciones", 1)),
                        int(o.get("raciones_disponibles", 1)),
                        o.get("modalidad", "gratis"),
                        int(o.get("precio_simbolico", 0)),
                        o.get("estado_alimento", "lista_para_servir"),
                        o.get("imagen_url", ""),
                        o.get("moderacion_estado", "aprobada_local"),
                        o.get("ofertante_nombre", ""),
                        float(o.get("ofertante_rating", 5.0)),
                        o.get("direccion_ref", ""),
                        float(o.get("lat", centro.get("lat", DEFAULT_CENTRO["lat"]))),
                        float(o.get("lng", centro.get("lng", DEFAULT_CENTRO["lng"]))),
                        o.get("disponible_hasta", ""),
                        o.get("estado", "disponible"),
                        o.get("creada_en"),
                    ),
                )

            for s in solicitudes:
                conn.execute(
                    """
                    INSERT INTO solicitudes (
                        id, solicitante_usuario_id, pilar, solicitante, descripcion,
                        urgencia, estado, direccion_ref, lat, lng,
                        creada_en, aceptada_en, coordinada_en
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        s["id"],
                        fk(s.get("solicitante_usuario_id"), usr_ids),
                        s.get("pilar", "Manos del Barrio"),
                        s.get("solicitante", "Vecino/a"),
                        s.get("descripcion", ""),
                        s.get("urgencia", "media"),
                        s.get("estado", "abierta"),
                        s.get("direccion_ref", ""),
                        float(s.get("lat", centro.get("lat", DEFAULT_CENTRO["lat"]))),
                        float(s.get("lng", centro.get("lng", DEFAULT_CENTRO["lng"]))),
                        s.get("creada_en"),
                        s.get("aceptada_en"),
                        s.get("coordinada_en"),
                    ),
                )

            for t in trabajos:
                conn.execute(
                    """
                    INSERT INTO ofertas_trabajo (
                        id, publicado_por_id, publicado_por_nombre, publicado_por_rating,
                        titulo, descripcion, categoria, pago_estimado, modalidad_pago,
                        requiere_historial_verificado, direccion_ref, lat, lng, estado, creada_en
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        t["id"],
                        fk(t.get("publicado_por_id"), usr_ids),
                        t.get("publicado_por_nombre", "Vecino/a"),
                        float(t.get("publicado_por_rating", 5.0)),
                        t.get("titulo", "Trabajo vecinal"),
                        t.get("descripcion", ""),
                        t.get("categoria", "otros"),
                        int(t.get("pago_estimado", 0)),
                        t.get("modalidad_pago", "monto_fijo"),
                        1 if t.get("requiere_historial_verificado") else 0,
                        t.get("direccion_ref", ""),
                        float(t.get("lat", centro.get("lat", DEFAULT_CENTRO["lat"]))),
                        float(t.get("lng", centro.get("lng", DEFAULT_CENTRO["lng"]))),
                        t.get("estado", "abierta"),
                        t.get("creada_en"),
                    ),
                )

            for m in matches:
                vol_raw = m.get("voluntario_id")
                conn.execute(
                    """
                    INSERT INTO matches (
                        id, accion_id, solicitud_id, alimento_id, trabajo_id, solicitante_id,
                        voluntario_usuario_id, voluntario_perfil_id, voluntario_id_raw,
                        pilar, titulo, voluntario_nombre, voluntario_telefono,
                        destinatario, direccion_ref, distancia_metros, mensaje_propuesto,
                        lat_origen, lng_origen, lat_destino, lng_destino,
                        voluntarios_rechazados_json, roles_calificados_json,
                        estado, motivo_rechazo, creado_en, respondido_en, finalizado_en
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        m["id"],
                        m.get("accion_id"),
                        fk(m.get("solicitud_id"), sol_ids),
                        fk(m.get("alimento_id"), alim_ids),
                        fk(m.get("trabajo_id"), trab_ids),
                        fk(m.get("solicitante_id"), usr_ids),
                        fk(vol_raw, usr_ids),
                        fk(vol_raw, vol_ids),
                        vol_raw,
                        m.get("pilar", "Cuidado Mayor"),
                        m.get("titulo", "Match vecinal"),
                        m.get("voluntario_nombre", ""),
                        m.get("voluntario_telefono", ""),
                        m.get("destinatario", ""),
                        m.get("direccion_ref", ""),
                        int(m.get("distancia_metros", 0)),
                        m.get("mensaje_propuesto", ""),
                        m.get("lat_origen"),
                        m.get("lng_origen"),
                        m.get("lat_destino"),
                        m.get("lng_destino"),
                        json.dumps(m.get("voluntarios_rechazados") or [], ensure_ascii=False),
                        json.dumps(m.get("roles_calificados") or [], ensure_ascii=False),
                        m.get("estado", "pendiente_aceptacion"),
                        m.get("motivo_rechazo"),
                        m.get("creado_en"),
                        m.get("respondido_en"),
                        m.get("finalizado_en"),
                    ),
                )

            for c in calificaciones:
                ev_raw = c.get("evaluado_id")
                conn.execute(
                    """
                    INSERT INTO calificaciones (
                        id, match_id, evaluador_id, evaluado_id, evaluado_id_raw,
                        rol_evaluador, evaluador_nombre, evaluado_nombre,
                        estrellas, comentario, creada_en
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        c["id"],
                        fk(c.get("match_id"), match_ids),
                        fk(c.get("evaluador_id"), usr_ids),
                        fk(ev_raw, usr_ids),
                        ev_raw,
                        c.get("rol_evaluador", "receptor"),
                        c.get("evaluador_nombre", ""),
                        c.get("evaluado_nombre", ""),
                        int(c.get("estrellas", 5)),
                        c.get("comentario", ""),
                        c.get("creada_en"),
                    ),
                )

            for e in emergencias:
                conn.execute(
                    """
                    INSERT INTO emergencias (
                        id, reportado_por_usuario_id, tipo, etiqueta, titulo,
                        descripcion, reportado_por, direccion_ref, lat, lng,
                        difusion, requiere_aceptacion, protocolo_json,
                        adultos_mayores_en_zona_json, vecinos_a_salvo_json, estado, creada_en, resuelta_en
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        e["id"],
                        fk(e.get("reportado_por_usuario_id"), usr_ids),
                        e.get("tipo", "robo"),
                        e.get("etiqueta", "Emergencia General"),
                        e.get("titulo", ""),
                        e.get("descripcion", ""),
                        e.get("reportado_por", ""),
                        e.get("direccion_ref", ""),
                        float(e.get("lat", centro.get("lat", DEFAULT_CENTRO["lat"]))),
                        float(e.get("lng", centro.get("lng", DEFAULT_CENTRO["lng"]))),
                        e.get("difusion", "general"),
                        1 if e.get("requiere_aceptacion") else 0,
                        json.dumps(e.get("protocolo"), ensure_ascii=False)
                        if e.get("protocolo") is not None
                        else None,
                        json.dumps(e.get("adultos_mayores_en_zona") or [], ensure_ascii=False),
                        json.dumps(e.get("vecinos_a_salvo") or [], ensure_ascii=False),
                        e.get("estado", "activa"),
                        e.get("creada_en"),
                        e.get("resuelta_en"),
                    ),
                )

            for n in notificaciones:
                conn.execute(
                    """
                    INSERT INTO notificaciones (
                        id, usuario_id, usuario_nombre, alimento_id, emergencia_id,
                        tipo, prioridad, titulo, mensaje, distancia_metros,
                        minutos_caminando, leida, creada_en
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        n["id"],
                        fk(n.get("usuario_id"), usr_ids),
                        n.get("usuario_nombre", ""),
                        fk(n.get("alimento_id"), alim_ids),
                        fk(n.get("emergencia_id"), emg_ids),
                        n.get("tipo", "alerta"),
                        n.get("prioridad", "media"),
                        n.get("titulo", ""),
                        n.get("mensaje", ""),
                        n.get("distancia_metros"),
                        n.get("minutos_caminando"),
                        1 if n.get("leida") else 0,
                        n.get("creada_en"),
                    ),
                )

            for a in acciones:
                vol_raw = a.get("voluntario_id")
                conn.execute(
                    """
                    INSERT INTO acciones_coordinadas (
                        id, accion_id, match_id, solicitud_id, voluntario_perfil_id,
                        voluntario_id_raw, pilar, titulo, voluntario_nombre,
                        destinatario, mensaje_enviado, canal, estado, coordinada_en
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        a["id"],
                        a.get("accion_id"),
                        fk(a.get("match_id"), match_ids),
                        fk(a.get("solicitud_id"), sol_ids),
                        fk(vol_raw, vol_ids),
                        vol_raw,
                        a.get("pilar", "Cuidado Mayor"),
                        a.get("titulo", "Acción comunitaria"),
                        a.get("voluntario_nombre", ""),
                        a.get("destinatario", ""),
                        a.get("mensaje_enviado", ""),
                        a.get("canal", "WhatsApp"),
                        a.get("estado", "coordinada"),
                        a.get("coordinada_en"),
                    ),
                )

            for mm in mensajes_match:
                if mm.get("match_id") not in match_ids:
                    continue
                conn.execute(
                    """
                    INSERT INTO mensajes_match (
                        id, match_id, remitente_id, remitente_nombre,
                        rol_remitente, texto, creado_en
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        mm["id"],
                        mm["match_id"],
                        fk(mm.get("remitente_id"), usr_ids),
                        mm.get("remitente_nombre", "Vecino/a"),
                        mm.get("rol_remitente", "vecino"),
                        mm.get("texto", ""),
                        mm.get("creado_en"),
                    ),
                )

            for ec in emergencia_confirmaciones:
                if ec.get("emergencia_id") not in emg_ids:
                    continue
                conn.execute(
                    """
                    INSERT INTO emergencia_confirmaciones (
                        id, emergencia_id, usuario_id, usuario_nombre,
                        lat, lng, distancia_metros, creada_en
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        ec["id"],
                        ec["emergencia_id"],
                        fk(ec.get("usuario_id"), usr_ids),
                        ec.get("usuario_nombre", "Vecino/a"),
                        float(ec["lat"]),
                        float(ec["lng"]),
                        float(ec.get("distancia_metros", 0.0)),
                        ec.get("creada_en"),
                    ),
                )

            conn.commit()

    def verificar_integridad_relacional(self) -> dict[str, Any]:
        """Ejecuta `PRAGMA foreign_key_check` y devuelve el conteo de filas por tabla."""
        tablas = (
            "barrios",
            "usuarios",
            "voluntarios",
            "adultos_mayores",
            "comercios",
            "ofertas_alimentos",
            "ofertas_trabajo",
            "solicitudes",
            "matches",
            "calificaciones",
            "emergencias",
            "notificaciones",
            "acciones_coordinadas",
            "mensajes_match",
            "emergencia_confirmaciones",
        )
        conteos: dict[str, int] = {}
        with self._connect() as conn:
            fk_errors = [dict(row) for row in conn.execute("PRAGMA foreign_key_check;").fetchall()]
            for tbl in tablas:
                conteos[tbl] = int(conn.execute(f"SELECT COUNT(*) FROM {tbl};").fetchone()[0])

        return {
            "motor": "sqlite",
            "archivo": str(self.sqlite_path),
            "integridad_fk_ok": len(fk_errors) == 0,
            "errores_fk": fk_errors,
            "tablas": conteos,
        }
