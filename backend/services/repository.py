"""Repositorio local de persistencia simulando Amazon DynamoDB.

Abstrae la lectura y escritura atómica sobre `backend/data/comunidad_db.json`,
incluyendo geolocalización Haversine, usuarios con roles duales, ofertas de
alimentos, matches bilaterales, emergencias generales y calificaciones.
"""

from __future__ import annotations

import copy
import json
import math
import os
import re
import shutil
import threading
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from services.auth import hash_pin
from services.gamificacion import calcular_gamificacion_usuario

BACKEND_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BACKEND_DIR / "data" / "comunidad_db.json"
SEED_DB_PATH = BACKEND_DIR / "data" / "comunidad_db.seed.json"

# Campos que nunca salen en la vista pública (privacidad de vecinos y adultos mayores)
CAMPOS_PRIVADOS_ADULTOS = ("condicion_salud", "preferencia_contacto")

DEFAULT_PREFERENCIAS_NOTIFICACIONES: dict[str, Any] = {
    "alimentos": True,
    "trabajos": True,
    "cuidado_mayor": True,
    "manos_barrio": True,
    "emergencias": True,
    "radio_aviso_metros": 1000,
}


def normalizar_preferencias_notificaciones(raw: dict[str, Any] | None) -> dict[str, Any]:
    """Normaliza preferencias de notificación; `emergencias` es obligatorio y siempre True."""
    datos = raw if isinstance(raw, dict) else {}
    try:
        radio = int(datos.get("radio_aviso_metros", 1000))
    except (TypeError, ValueError):
        radio = 1000
    radio = max(100, min(5000, radio))
    return {
        "alimentos": bool(datos.get("alimentos", True)),
        "trabajos": bool(datos.get("trabajos", True)),
        "cuidado_mayor": bool(datos.get("cuidado_mayor", True)),
        "manos_barrio": bool(datos.get("manos_barrio", True)),
        "emergencias": True,  # Obligatorio: nunca se puede desactivar
        "radio_aviso_metros": radio,
    }


def _enmascarar_email(email: str | None) -> str:
    """Oculta la parte local de un correo: `rosa@barrio.cl` -> `r***@barrio.cl`."""
    if not email or "@" not in email:
        return ""
    local, dominio = email.split("@", 1)
    return f"{local[:1]}***@{dominio}"


def _hora_actual_minutos() -> int:
    """Minutos desde medianoche en zona del barrio (`NEXO_TIMEZONE`) o reloj simulado (`NEXO_HORA_DEMO`)."""
    simulada = os.getenv("NEXO_HORA_DEMO", "").strip()
    if re.fullmatch(r"\d{1,2}:\d{2}", simulada):
        h, m = simulada.split(":")
        return int(h) * 60 + int(m)
    tz_name = os.getenv("NEXO_TIMEZONE", "America/Santiago").strip()
    try:
        from zoneinfo import ZoneInfo

        ahora = datetime.now(ZoneInfo(tz_name))
    except Exception:
        ahora = datetime.now(timezone(timedelta(hours=-3)))
    return ahora.hour * 60 + ahora.minute


def calcular_vigencia(disponible_hasta: str | None) -> tuple[bool, int | None]:
    """Retorna `(vigente, minutos_restantes)`; soporta `HH:MM` o `Hoy hasta las HH:MM`."""
    texto = (disponible_hasta or "").strip()
    match = re.search(r"\b(\d{1,2}:\d{2})\b", texto)
    if not match:
        return True, None
    h, m = match.group(1).split(":")
    restantes = int(h) * 60 + int(m) - _hora_actual_minutos()
    return restantes > 0, max(restantes, 0)
DEFAULT_CENTRO = {"lat": -33.4465, "lng": -70.6258}
EARTH_RADIUS_METERS = 6_371_000.0


def calcular_distancia_metros_exacta(
    lat1: float,
    lng1: float,
    lat2: float,
    lng2: float,
) -> float:
    """Calcula la distancia geodésica exacta en metros usando Haversine (2 decimales)."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lng2 - lng1)

    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return round(EARTH_RADIUS_METERS * c, 2)


def calcular_distancia_metros(
    lat1: float,
    lng1: float,
    lat2: float,
    lng2: float,
) -> int:
    """Calcula la distancia geodésica en metros redondeada al entero más cercano."""
    return int(round(calcular_distancia_metros_exacta(lat1, lng1, lat2, lng2)))


class ComunidadRepository:
    """Capa de acceso a datos comunitarios sobre JSON local (equivalente a DynamoDB)."""

    def __init__(self, db_path: Path | str | None = None, seed_path: Path | str | None = None) -> None:
        self.db_path = Path(db_path) if db_path else DEFAULT_DB_PATH
        self.seed_path = Path(seed_path) if seed_path else SEED_DB_PATH
        self._lock = threading.Lock()
        self._asegurar_db()

    def _asegurar_db(self) -> None:
        """Si no existe la base de ejecución, la crea copiando el seed versionado."""
        if not self.db_path.exists() and self.seed_path.exists():
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(self.seed_path, self.db_path)

    def reiniciar_demo(self) -> None:
        """Restaura la base de ejecución desde el seed (reinicio de demo)."""
        with self._lock:
            shutil.copyfile(self.seed_path, self.db_path)

    def obtener_estado_publico(self) -> dict[str, Any]:
        """Estado completo sin datos sensibles: teléfonos, salud, PIN y correos completos."""
        estado = copy.deepcopy(self.obtener_estado_completo())

        for vol in estado.get("voluntarios", []):
            vol.pop("telefono", None)
        for com in estado.get("comercios", []):
            com.pop("telefono", None)
        for am in estado.get("adultos_mayores", []):
            for campo in CAMPOS_PRIVADOS_ADULTOS:
                am.pop(campo, None)
        for usr in estado.get("usuarios", []):
            usr["email_enmascarado"] = _enmascarar_email(usr.pop("email", ""))
            usr.pop("pin_hash", None)
            usr["preferencias_notificaciones"] = normalizar_preferencias_notificaciones(
                usr.get("preferencias_notificaciones")
            )
        for match in estado.get("matches", []):
            match.pop("voluntario_telefono", None)
        return estado

    def obtener_usuario_por_email(self, email: str) -> dict[str, Any] | None:
        """Busca un usuario por correo (comparación sin distinguir mayúsculas)."""
        email_norm = (email or "").strip().lower()
        with self._lock:
            usuarios = self._read_db().get("usuarios", [])
        return next((u for u in usuarios if (u.get("email") or "").lower() == email_norm), None)

    def _telefono_voluntario(self, data: dict[str, Any], voluntario_id: str | None, nombre: str | None) -> str:
        """Obtiene en el servidor el teléfono de un voluntario por id o nombre."""
        for vol in data.get("voluntarios", []):
            if (voluntario_id and vol.get("id") == voluntario_id) or (
                nombre and vol.get("nombre", "").lower() == nombre.lower()
            ):
                return vol.get("telefono", "")
        return ""

    def _read_db(self) -> dict[str, Any]:
        with self.db_path.open("r", encoding="utf-8") as fh:
            return json.load(fh)

    def _write_db(self, data: dict[str, Any]) -> None:
        tmp_path = self.db_path.with_suffix(".json.tmp")
        with tmp_path.open("w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
        tmp_path.replace(self.db_path)

    def obtener_centro_barrio(self) -> dict[str, float]:
        """Retorna las coordenadas centrales configuradas para el barrio."""
        with self._lock:
            barrio = self._read_db().get("barrio", {})
        centro = barrio.get("centro") or DEFAULT_CENTRO
        return {
            "lat": float(centro.get("lat", DEFAULT_CENTRO["lat"])),
            "lng": float(centro.get("lng", DEFAULT_CENTRO["lng"])),
        }

    def obtener_estado_completo(self) -> dict[str, Any]:
        """Retorna el estado completo de la comunidad más métricas de resumen."""
        with self._lock:
            data = self._read_db()

        voluntarios = data.get("voluntarios", [])
        adultos_mayores = data.get("adultos_mayores", [])
        comercios = data.get("comercios", [])
        solicitudes = data.get("solicitudes_activas", [])
        acciones = data.get("acciones_coordinadas", [])
        matches = data.get("matches", [])
        emergencias = data.get("emergencias_activas", [])
        usuarios = data.get("usuarios", [])
        ofertas_alimentos = data.get("ofertas_alimentos", [])
        ofertas_trabajo = data.get("ofertas_trabajo", [])
        calificaciones = data.get("calificaciones", [])
        notificaciones = data.get("notificaciones", [])
        mensajes_match = data.get("mensajes_match", [])
        emergencia_confirmaciones = data.get("emergencia_confirmaciones", [])

        conf_por_emg: dict[str, list[dict[str, Any]]] = {}
        for conf in emergencia_confirmaciones:
            eid = conf.get("emergencia_id")
            if eid:
                conf_por_emg.setdefault(eid, []).append(conf)

        emergencias_enriquecidas = []
        for emg in emergencias:
            copia_e = dict(emg)
            confs = conf_por_emg.get(emg.get("id", ""), [])
            salvos = list(copia_e.get("vecinos_a_salvo") or [])
            copia_e["confirmaciones_cierre"] = confs
            copia_e["total_confirmaciones_cierre"] = len(confs)
            copia_e["vecinos_a_salvo"] = salvos
            copia_e["total_vecinos_a_salvo"] = len(salvos)
            emergencias_enriquecidas.append(copia_e)
        emergencias_enriquecidas.sort(
            key=lambda e: (e.get("estado") == "activa", str(e.get("creada_en") or "")),
            reverse=True,
        )

        ofertas_enriquecidas = []
        for alim in ofertas_alimentos:
            copia_a = dict(alim)
            porciones = int(copia_a.get("porciones_disponibles", copia_a.get("raciones_disponibles", 0)))
            copia_a["raciones_disponibles"] = porciones
            copia_a["porciones_disponibles"] = porciones
            copia_a["hora_limite_retiro"] = copia_a.get("hora_limite_retiro") or copia_a.get("disponible_hasta") or "20:30"
            ofertas_enriquecidas.append(copia_a)

        solicitudes_abiertas = [s for s in solicitudes if s.get("estado") == "abierta"]
        voluntarios_disponibles = [v for v in voluntarios if v.get("disponible", True)]
        matches_pendientes = [m for m in matches if m.get("estado") == "pendiente_aceptacion"]
        matches_aceptados = [m for m in matches if m.get("estado") == "aceptado"]
        emergencias_activas = [e for e in emergencias_enriquecidas if e.get("estado") == "activa"]
        alimentos_disponibles = [
            a for a in ofertas_alimentos if int(a.get("raciones_disponibles", 0)) > 0
        ]
        trabajos_abiertos = [t for t in ofertas_trabajo if t.get("estado") == "abierta"]

        return {
            "barrio": data.get("barrio", {}),
            "voluntarios": voluntarios,
            "adultos_mayores": adultos_mayores,
            "comercios": comercios,
            "solicitudes_activas": solicitudes,
            "acciones_coordinadas": acciones,
            "matches": matches,
            "emergencias_activas": emergencias_enriquecidas,
            "usuarios": usuarios,
            "ofertas_alimentos": ofertas_enriquecidas,
            "ofertas_trabajo": ofertas_trabajo,
            "calificaciones": calificaciones,
            "notificaciones": notificaciones,
            "mensajes_match": mensajes_match,
            "emergencia_confirmaciones": emergencia_confirmaciones,
            "resumen": {
                "total_voluntarios": len(voluntarios),
                "voluntarios_disponibles": len(voluntarios_disponibles),
                "total_adultos_mayores": len(adultos_mayores),
                "total_comercios": len(comercios),
                "solicitudes_abiertas": len(solicitudes_abiertas),
                "acciones_coordinadas": len(acciones),
                "matches_pendientes": len(matches_pendientes),
                "matches_aceptados": len(matches_aceptados),
                "emergencias_activas": len(emergencias_activas),
                "total_usuarios": len(usuarios),
                "alimentos_disponibles": len(alimentos_disponibles),
                "trabajos_abiertos": len(trabajos_abiertos),
            },
        }

    def _filtrar_lista_geo(
        self,
        items: list[dict[str, Any]],
        lat: float,
        lng: float,
        radio_metros: int,
    ) -> list[dict[str, Any]]:
        """Filtra y ordena copias superficiales de entidades dentro del radio."""
        resultado: list[dict[str, Any]] = []
        for item in items:
            item_lat = item.get("lat")
            item_lng = item.get("lng")
            if item_lat is None or item_lng is None:
                continue
            dist = calcular_distancia_metros(lat, lng, float(item_lat), float(item_lng))
            if dist <= radio_metros:
                copia = dict(item)
                copia["distancia_metros"] = dist
                resultado.append(copia)
        resultado.sort(key=lambda elem: elem["distancia_metros"])
        return resultado

    def filtrar_entidades_por_radio(
        self,
        lat: float,
        lng: float,
        radio_metros: int = 500,
    ) -> dict[str, Any]:
        """Filtra recursos vecinales por radio; las emergencias activas siempre se muestran en general."""
        estado = self.obtener_estado_completo()

        voluntarios = self._filtrar_lista_geo(estado["voluntarios"], lat, lng, radio_metros)
        adultos_mayores = self._filtrar_lista_geo(
            estado["adultos_mayores"], lat, lng, radio_metros
        )
        comercios = self._filtrar_lista_geo(estado["comercios"], lat, lng, radio_metros)
        solicitudes = self._filtrar_lista_geo(
            estado["solicitudes_activas"], lat, lng, radio_metros
        )

        emergencias_generales: list[dict[str, Any]] = []
        for emg in estado["emergencias_activas"]:
            if emg.get("estado") != "activa":
                continue
            copia = dict(emg)
            if copia.get("lat") is not None and copia.get("lng") is not None:
                copia["distancia_metros"] = calcular_distancia_metros(
                    lat, lng, float(copia["lat"]), float(copia["lng"])
                )
            emergencias_generales.append(copia)

        return {
            "barrio": estado["barrio"],
            "voluntarios": voluntarios,
            "adultos_mayores": adultos_mayores,
            "comercios": comercios,
            "solicitudes_activas": solicitudes,
            "acciones_coordinadas": estado["acciones_coordinadas"],
            "matches": estado["matches"],
            "emergencias_activas": emergencias_generales,
            "filtro_geo": {
                "lat": round(lat, 6),
                "lng": round(lng, 6),
                "radio_metros": int(radio_metros),
                "totales_en_radio": {
                    "voluntarios": len(voluntarios),
                    "adultos_mayores": len(adultos_mayores),
                    "comercios": len(comercios),
                    "solicitudes_activas": len(solicitudes),
                    "emergencias_generales": len(emergencias_generales),
                },
            },
        }

    # --- Usuarios y Roles Duales ---

    def listar_usuarios(self) -> list[dict[str, Any]]:
        """Retorna todos los usuarios registrados con perfil dual y preferencias normalizadas."""
        with self._lock:
            usuarios = self._read_db().get("usuarios", [])
        for u in usuarios:
            u["preferencias_notificaciones"] = normalizar_preferencias_notificaciones(
                u.get("preferencias_notificaciones")
            )
        return usuarios

    def obtener_usuario(self, usuario_id: str) -> dict[str, Any] | None:
        """Obtiene un usuario por ID."""
        with self._lock:
            usuarios = self._read_db().get("usuarios", [])
        usr = next((u for u in usuarios if u.get("id") == usuario_id), None)
        if usr is not None:
            usr["preferencias_notificaciones"] = normalizar_preferencias_notificaciones(
                usr.get("preferencias_notificaciones")
            )
        return usr

    def guardar_usuario(self, datos: dict[str, Any]) -> dict[str, Any]:
        """Crea o actualiza un perfil de usuario vecinal con necesidades y capacidades."""
        with self._lock:
            data = self._read_db()
            usuarios = data.setdefault("usuarios", [])
            centro = (data.get("barrio") or {}).get("centro") or DEFAULT_CENTRO

            user_id = datos.get("id")
            email = (datos.get("email") or "").strip().lower()
            existente = None
            if user_id:
                existente = next((u for u in usuarios if u.get("id") == user_id), None)
            elif email:
                existente = next(
                    (u for u in usuarios if (u.get("email") or "").strip().lower() == email),
                    None,
                )

            lat = float(datos["lat"]) if datos.get("lat") is not None else float(centro["lat"])
            lng = float(datos["lng"]) if datos.get("lng") is not None else float(centro["lng"])

            if existente is not None:
                existente["nombre"] = datos.get("nombre", existente["nombre"]).strip()
                existente["email"] = email or existente.get("email", "")
                existente["descripcion"] = datos.get("descripcion", existente.get("descripcion", "")).strip()
                existente["direccion_ref"] = datos.get("direccion_ref", existente.get("direccion_ref", ""))
                existente["lat"] = lat
                existente["lng"] = lng
                existente["necesidades"] = list(datos.get("necesidades") or [])
                existente["capacidades"] = list(datos.get("capacidades") or [])
                existente["preferencias_notificaciones"] = normalizar_preferencias_notificaciones(
                    datos.get("preferencias_notificaciones")
                    if "preferencias_notificaciones" in datos
                    else existente.get("preferencias_notificaciones")
                )
                if datos.get("pin"):
                    existente["pin_hash"] = hash_pin(str(datos["pin"]))
                usuario_res = existente
            else:
                usuario_res = {
                    "id": f"usr-{uuid.uuid4().hex[:6]}",
                    "nombre": datos.get("nombre", "Vecino/a").strip(),
                    "email": email,
                    "descripcion": (datos.get("descripcion") or "").strip(),
                    "direccion_ref": datos.get("direccion_ref") or "Villa Esperanza Norte",
                    "lat": lat,
                    "lng": lng,
                    "necesidades": list(datos.get("necesidades") or []),
                    "capacidades": list(datos.get("capacidades") or []),
                    "preferencias_notificaciones": normalizar_preferencias_notificaciones(
                        datos.get("preferencias_notificaciones")
                    ),
                    "rating": 5.0,
                    "total_calificaciones": 0,
                    "ayudas_completadas": 0,
                    "avatar_color": "#0284c7",
                    "pin_hash": hash_pin(str(datos.get("pin") or "1234")),
                }
                usuarios.insert(0, usuario_res)

            self._write_db(data)
            return usuario_res

    def actualizar_preferencias_notificaciones(
        self, usuario_id: str, preferencias: dict[str, Any]
    ) -> dict[str, Any]:
        """Actualiza preferencias de aviso de un vecino; `emergencias` siempre permanece True."""
        with self._lock:
            data = self._read_db()
            usuarios = data.get("usuarios", [])
            usr = next((u for u in usuarios if u.get("id") == usuario_id), None)
            if usr is None:
                raise KeyError(f"Usuario '{usuario_id}' no encontrado.")
            actual = normalizar_preferencias_notificaciones(usr.get("preferencias_notificaciones"))
            combinado = {**actual, **(preferencias or {})}
            usr["preferencias_notificaciones"] = normalizar_preferencias_notificaciones(combinado)
            self._write_db(data)
            return usr

    # --- Ofertas de Alimentos (estilo Uber Eats) ---

    def listar_ofertas_alimentos(
        self,
        lat: float | None = None,
        lng: float | None = None,
        radio_metros: int | None = None,
    ) -> list[dict[str, Any]]:
        """Lista ofertas de alimentos enriquecidas con distancia Haversine, minutos caminando y rating."""
        with self._lock:
            data = self._read_db()

        centro = (data.get("barrio") or {}).get("centro") or DEFAULT_CENTRO
        ref_lat = float(lat if lat is not None else centro["lat"])
        ref_lng = float(lng if lng is not None else centro["lng"])
        usuarios_idx = {u["id"]: u for u in data.get("usuarios", []) if "id" in u}

        resultado: list[dict[str, Any]] = []
        for oferta in data.get("ofertas_alimentos", []):
            copia = dict(oferta)
            o_lat = float(copia.get("lat", ref_lat))
            o_lng = float(copia.get("lng", ref_lng))
            dist = calcular_distancia_metros(ref_lat, ref_lng, o_lat, o_lng)
            if radio_metros is not None and dist > radio_metros:
                continue

            ofertante = usuarios_idx.get(copia.get("ofertante_id"))
            if ofertante is not None:
                copia["ofertante_rating"] = ofertante.get("rating", copia.get("ofertante_rating", 5.0))
            copia["distancia_metros"] = dist
            copia["minutos_caminando"] = max(1, int(round(dist / 80.0)))
            porciones = int(copia.get("porciones_disponibles", copia.get("raciones_disponibles", 0)))
            copia["raciones_disponibles"] = porciones
            copia["porciones_disponibles"] = porciones
            hora_limite = copia.get("hora_limite_retiro") or copia.get("disponible_hasta") or "20:30"
            copia["disponible_hasta"] = hora_limite
            copia["hora_limite_retiro"] = hora_limite
            copia["moderacion_estado"] = copia.get("moderacion_estado") or "aprobada_local"
            vigente, restantes = calcular_vigencia(hora_limite)
            copia["vigente"] = vigente
            copia["minutos_restantes"] = restantes
            resultado.append(copia)

        resultado.sort(key=lambda item: (item["raciones_disponibles"] <= 0, item["distancia_metros"]))
        return resultado

    def registrar_oferta_alimento(self, datos: dict[str, Any]) -> dict[str, Any]:
        """Guarda una nueva oferta de alimentos georreferenciada con su imagen."""
        with self._lock:
            data = self._read_db()
            centro = (data.get("barrio") or {}).get("centro") or DEFAULT_CENTRO
            usuarios = data.get("usuarios", [])

            ofertante_id = datos.get("ofertante_id")
            ofertante = next((u for u in usuarios if u.get("id") == ofertante_id), None)
            rating = float(ofertante.get("rating", 5.0)) if ofertante else 5.0

            lat = float(datos["lat"]) if datos.get("lat") is not None else float(centro["lat"])
            lng = float(datos["lng"]) if datos.get("lng") is not None else float(centro["lng"])
            raciones = max(
                1,
                int(datos.get("porciones_disponibles") or datos.get("cantidad_raciones") or 5),
            )
            hora_limite = (
                datos.get("hora_limite_retiro") or datos.get("disponible_hasta") or "Hoy hasta las 20:30"
            ).strip()
            modalidad = datos.get("modalidad", "gratis")
            precio = 0 if modalidad == "gratis" else max(0, int(datos.get("precio_simbolico", 500)))

            nueva = {
                "id": f"alim-{uuid.uuid4().hex[:6]}",
                "titulo": datos.get("titulo", "Alimento casero").strip(),
                "descripcion": datos.get("descripcion", "").strip(),
                "cantidad_raciones": raciones,
                "raciones_disponibles": raciones,
                "porciones_disponibles": raciones,
                "modalidad": modalidad,
                "precio_simbolico": precio,
                "estado_alimento": datos.get("estado_alimento", "lista_para_servir"),
                "imagen_url": datos.get("imagen_url") or "/uploads/alimentos/almuerzo_casero.svg",
                "moderacion_estado": datos.get("moderacion_estado") or "aprobada_local",
                "ofertante_id": ofertante_id or "usr-anon",
                "ofertante_nombre": datos.get("ofertante_nombre")
                or (ofertante["nombre"] if ofertante else "Vecino ofertante"),
                "ofertante_rating": rating,
                "direccion_ref": datos.get("direccion_ref") or "Sector del barrio",
                "lat": lat,
                "lng": lng,
                "disponible_hasta": hora_limite,
                "hora_limite_retiro": hora_limite,
                "estado": "disponible",
                "creada_en": datetime.now().isoformat(timespec="seconds"),
            }
            data.setdefault("ofertas_alimentos", []).insert(0, nueva)
            self._write_db(data)
            return nueva

    def solicitar_alimento(
        self,
        alimento_id: str,
        solicitante_id: str | None = None,
        solicitante_nombre: str = "Vecino/a del barrio",
        lat: float | None = None,
        lng: float | None = None,
        direccion_ref: str = "Punto del solicitante",
    ) -> dict[str, Any]:
        """Reserva una ración de alimento y crea un match bilateral pendiente con el ofertante."""
        with self._lock:
            data = self._read_db()
            ofertas = data.get("ofertas_alimentos", [])
            oferta = next((o for o in ofertas if o.get("id") == alimento_id), None)
            if oferta is None:
                raise KeyError(f"Oferta de alimento '{alimento_id}' no encontrada.")
            if int(oferta.get("raciones_disponibles", 0)) <= 0:
                raise ValueError("Esta oferta ya no tiene raciones disponibles.")
            if not calcular_vigencia(oferta.get("disponible_hasta"))[0]:
                raise ValueError("El horario de retiro de esta oferta ya finalizó.")

            oferta["raciones_disponibles"] = int(oferta["raciones_disponibles"]) - 1
            oferta["porciones_disponibles"] = oferta["raciones_disponibles"]
            if oferta["raciones_disponibles"] <= 0:
                oferta["estado"] = "agotada"

            centro = (data.get("barrio") or {}).get("centro") or DEFAULT_CENTRO
            dest_lat = float(lat if lat is not None else centro["lat"])
            dest_lng = float(lng if lng is not None else centro["lng"])
            orig_lat = float(oferta.get("lat", centro["lat"]))
            orig_lng = float(oferta.get("lng", centro["lng"]))
            dist = calcular_distancia_metros(orig_lat, orig_lng, dest_lat, dest_lng)

            ahora = datetime.now().isoformat(timespec="seconds")
            nuevo_match = {
                "id": f"match-{uuid.uuid4().hex[:6]}",
                "accion_id": f"alim-req-{alimento_id}",
                "alimento_id": alimento_id,
                "solicitud_id": None,
                "pilar": "Mesa Compartida",
                "titulo": f"Entrega de alimento: {oferta['titulo']}",
                "voluntario_id": oferta.get("ofertante_id"),
                "voluntario_nombre": oferta.get("ofertante_nombre", "Vecino ofertante"),
                "voluntario_telefono": self._telefono_voluntario(
                    data, oferta.get("ofertante_id"), oferta.get("ofertante_nombre")
                ),
                "solicitante_id": solicitante_id,
                "destinatario": solicitante_nombre,
                "direccion_ref": oferta.get("direccion_ref", direccion_ref),
                "distancia_metros": dist,
                "mensaje_propuesto": (
                    f"Hola {oferta.get('ofertante_nombre')}, {solicitante_nombre} solicitó 1 porción de "
                    f"«{oferta['titulo']}» (a {dist} m). ¿Confirmas entrega o retiro?"
                ),
                "lat_origen": orig_lat,
                "lng_origen": orig_lng,
                "lat_destino": dest_lat,
                "lng_destino": dest_lng,
                "voluntarios_rechazados": [],
                "estado": "pendiente_aceptacion",
                "motivo_rechazo": None,
                "creado_en": ahora,
                "respondido_en": None,
            }
            data.setdefault("matches", []).insert(0, nuevo_match)
            self._write_db(data)
            return {"oferta": oferta, "match": nuevo_match}

    # --- Micro-Trabajos Vecinales e Historial de Usuario ---

    def listar_ofertas_trabajo(
        self,
        lat: float | None = None,
        lng: float | None = None,
        radio_metros: int | None = None,
    ) -> list[dict[str, Any]]:
        """Lista trabajos vecinales enriquecidos con distancia Haversine y rating real."""
        with self._lock:
            data = self._read_db()

        centro = (data.get("barrio") or {}).get("centro") or DEFAULT_CENTRO
        ref_lat = float(lat if lat is not None else centro["lat"])
        ref_lng = float(lng if lng is not None else centro["lng"])
        usuarios_idx = {u["id"]: u for u in data.get("usuarios", []) if "id" in u}

        resultado: list[dict[str, Any]] = []
        for trabajo in data.get("ofertas_trabajo", []):
            copia = dict(trabajo)
            t_lat = float(copia.get("lat", ref_lat))
            t_lng = float(copia.get("lng", ref_lng))
            dist = calcular_distancia_metros(ref_lat, ref_lng, t_lat, t_lng)
            if radio_metros is not None and dist > radio_metros:
                continue
            autor = usuarios_idx.get(copia.get("publicado_por_id"))
            if autor is not None:
                copia["publicado_por_rating"] = float(
                    autor.get("rating", copia.get("publicado_por_rating", 5.0))
                )
            copia["distancia_metros"] = dist
            copia["minutos_caminando"] = max(1, int(round(dist / 80.0)))
            resultado.append(copia)

        resultado.sort(key=lambda item: (item.get("estado") != "abierta", item["distancia_metros"]))
        return resultado

    def registrar_oferta_trabajo(self, datos: dict[str, Any]) -> dict[str, Any]:
        """Publica una nueva oportunidad de trabajo con pago estimado en el barrio."""
        with self._lock:
            data = self._read_db()
            centro = (data.get("barrio") or {}).get("centro") or DEFAULT_CENTRO
            usuarios = data.get("usuarios", [])

            pub_id = datos.get("publicado_por_id")
            autor = next((u for u in usuarios if u.get("id") == pub_id), None)
            rating = float(autor.get("rating", 5.0)) if autor else 5.0
            categoria = datos.get("categoria", "otros")

            lat = float(datos["lat"]) if datos.get("lat") is not None else float(centro["lat"])
            lng = float(datos["lng"]) if datos.get("lng") is not None else float(centro["lng"])

            nuevo = {
                "id": f"trab-{uuid.uuid4().hex[:6]}",
                "publicado_por_id": pub_id,
                "publicado_por_nombre": (
                    datos.get("publicado_por_nombre")
                    or (autor["nombre"] if autor else "Vecino/a del barrio")
                ).strip(),
                "publicado_por_rating": rating,
                "titulo": datos.get("titulo", "Trabajo vecinal").strip(),
                "descripcion": (datos.get("descripcion") or "").strip(),
                "categoria": categoria,
                "pago_estimado": max(0, int(datos.get("pago_estimado", 0))),
                "modalidad_pago": datos.get("modalidad_pago", "monto_fijo"),
                "requiere_historial_verificado": bool(
                    datos.get("requiere_historial_verificado") or categoria == "cuidado_ninos"
                ),
                "direccion_ref": (datos.get("direccion_ref") or "Sector del barrio").strip(),
                "lat": lat,
                "lng": lng,
                "estado": "abierta",
                "creada_en": datetime.now().isoformat(timespec="seconds"),
            }
            data.setdefault("ofertas_trabajo", []).insert(0, nuevo)
            self._write_db(data)
            return nuevo

    def postular_trabajo(self, trabajo_id: str, datos: dict[str, Any]) -> dict[str, Any]:
        """Registra una postulación creando un match bilateral que aprueba quien dio el trabajo."""
        with self._lock:
            data = self._read_db()
            trabajos = data.get("ofertas_trabajo", [])
            trabajo = next((t for t in trabajos if t.get("id") == trabajo_id), None)
            if trabajo is None:
                raise KeyError(f"Trabajo '{trabajo_id}' no encontrado.")
            if trabajo.get("estado") != "abierta":
                raise ValueError("Esta oportunidad de trabajo ya no está disponible para postular.")

            postulante_id = datos.get("postulante_id")
            postulante_nombre = (datos.get("postulante_nombre") or "Vecino/a postulante").strip()
            if (
                postulante_id
                and trabajo.get("publicado_por_id")
                and postulante_id == trabajo.get("publicado_por_id")
            ):
                raise ValueError("No puedes postular a tu propia publicación de trabajo.")

            centro = (data.get("barrio") or {}).get("centro") or DEFAULT_CENTRO
            dest_lat = float(datos["lat"]) if datos.get("lat") is not None else float(centro["lat"])
            dest_lng = float(datos["lng"]) if datos.get("lng") is not None else float(centro["lng"])
            orig_lat = float(trabajo.get("lat", centro["lat"]))
            orig_lng = float(trabajo.get("lng", centro["lng"]))
            dist = calcular_distancia_metros(orig_lat, orig_lng, dest_lat, dest_lng)

            pago = int(trabajo.get("pago_estimado", 0))
            pago_txt = f"${pago:,}".replace(",", ".") if pago > 0 else "Conversable"
            ahora = datetime.now().isoformat(timespec="seconds")

            trabajo["estado"] = "en_evaluacion"

            nuevo_match = {
                "id": f"match-{uuid.uuid4().hex[:6]}",
                "accion_id": f"trab-post-{trabajo_id}",
                "alimento_id": None,
                "solicitud_id": None,
                "trabajo_id": trabajo_id,
                "pilar": "Trabajos del Barrio",
                "titulo": f"Trabajo ({pago_txt}): {trabajo['titulo']}",
                "voluntario_id": trabajo.get("publicado_por_id"),
                "voluntario_nombre": trabajo.get("publicado_por_nombre", "Vecino/a ofertante"),
                "voluntario_telefono": "",
                "solicitante_id": postulante_id,
                "destinatario": postulante_nombre,
                "direccion_ref": trabajo.get("direccion_ref", "Barrio"),
                "distancia_metros": dist,
                "mensaje_propuesto": (
                    datos.get("mensaje_postulacion")
                    or f"Hola {trabajo.get('publicado_por_nombre')}, {postulante_nombre} postuló a «{trabajo['titulo']}» ({pago_txt})."
                ),
                "lat_origen": orig_lat,
                "lng_origen": orig_lng,
                "lat_destino": dest_lat,
                "lng_destino": dest_lng,
                "voluntarios_rechazados": [],
                "estado": "pendiente_aceptacion",
                "motivo_rechazo": None,
                "creado_en": ahora,
                "respondido_en": None,
            }
            data.setdefault("matches", []).insert(0, nuevo_match)
            self._write_db(data)
            return {"trabajo": trabajo, "match": nuevo_match}

    def obtener_historial_usuario(self, usuario_id: str) -> dict[str, Any]:
        """Retorna perfil público, calificaciones recibidas y actividad histórica del vecino."""
        with self._lock:
            data = self._read_db()

        usuario = next((u for u in data.get("usuarios", []) if u.get("id") == usuario_id), None)
        if usuario is None:
            raise KeyError(f"Usuario '{usuario_id}' no encontrado.")

        u_copia = dict(usuario)
        u_copia["email_enmascarado"] = _enmascarar_email(u_copia.pop("email", ""))
        u_copia.pop("pin_hash", None)

        uname = (usuario.get("nombre") or "").strip().lower()
        calificaciones = [
            c
            for c in data.get("calificaciones", [])
            if c.get("evaluado_id") == usuario_id
            or (uname and (c.get("evaluado_nombre") or "").strip().lower() == uname)
        ]

        trabajos_pub = [
            t for t in data.get("ofertas_trabajo", []) if t.get("publicado_por_id") == usuario_id
        ]
        comidas_pub = [
            o for o in data.get("ofertas_alimentos", []) if o.get("ofertante_id") == usuario_id
        ]
        matches_usuario = [
            m
            for m in data.get("matches", [])
            if m.get("voluntario_id") == usuario_id
            or m.get("solicitante_id") == usuario_id
            or (uname and (m.get("voluntario_nombre") or "").strip().lower() == uname)
            or (uname and (m.get("destinatario") or "").strip().lower() == uname)
        ]

        actividad: list[dict[str, Any]] = []
        for m in matches_usuario:
            actividad.append(
                {
                    "id": m["id"],
                    "tipo": "match",
                    "pilar": m.get("pilar", "Comunidad"),
                    "titulo": m.get("titulo", "Acción vecinal"),
                    "estado": m.get("estado", "pendiente_aceptacion"),
                    "rol": (
                        "Ofertante / Aprueba"
                        if m.get("voluntario_id") == usuario_id
                        or (uname and (m.get("voluntario_nombre") or "").strip().lower() == uname)
                        else "Solicitante / Postulante"
                    ),
                    "contraparte": (
                        m.get("destinatario")
                        if m.get("voluntario_id") == usuario_id
                        else m.get("voluntario_nombre")
                    ),
                    "fecha": m.get("finalizado_en") or m.get("respondido_en") or m.get("creado_en"),
                }
            )
        for t in trabajos_pub:
            actividad.append(
                {
                    "id": t["id"],
                    "tipo": "trabajo_publicado",
                    "pilar": "Trabajos del Barrio",
                    "titulo": t.get("titulo", "Trabajo publicado"),
                    "estado": t.get("estado", "abierta"),
                    "rol": "Publicó oportunidad",
                    "contraparte": f"${int(t.get('pago_estimado', 0)):,}".replace(",", "."),
                    "fecha": t.get("creada_en"),
                }
            )
        for o in comidas_pub:
            actividad.append(
                {
                    "id": o["id"],
                    "tipo": "comida_publicada",
                    "pilar": "Mesa Compartida",
                    "titulo": o.get("titulo", "Alimento compartido"),
                    "estado": o.get("estado", "disponible"),
                    "rol": "Compartió alimento",
                    "contraparte": f"{o.get('cantidad_raciones', 1)} raciones",
                    "fecha": o.get("creada_en"),
                }
            )

        actividad.sort(key=lambda item: item.get("fecha") or "", reverse=True)

        gamificacion = calcular_gamificacion_usuario(usuario, data)

        return {
            "usuario": u_copia,
            "resumen_historial": {
                "rating": float(usuario.get("rating", 5.0)),
                "total_calificaciones": int(usuario.get("total_calificaciones", 0)),
                "ayudas_completadas": int(usuario.get("ayudas_completadas", 0)),
                "trabajos_publicados": len(trabajos_pub),
                "comidas_publicadas": len(comidas_pub),
                "matches_participados": len(matches_usuario),
                "matches_completados": sum(
                    1 for m in matches_usuario if m.get("estado") in ("aceptado", "finalizado")
                ),
            },
            "gamificacion": gamificacion,
            "calificaciones_recibidas": calificaciones,
            "actividad_reciente": actividad[:20],
        }

    # --- Notificaciones ---

    def registrar_notificaciones(self, notificaciones: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Persiste notificaciones inteligentes generadas para usuarios cercanos."""
        if not notificaciones:
            return []
        with self._lock:
            data = self._read_db()
            lista = data.setdefault("notificaciones", [])
            for notif in reversed(notificaciones):
                lista.insert(0, notif)
            data["notificaciones"] = lista[:50]
            self._write_db(data)
        return notificaciones

    def listar_notificaciones(self, usuario_id: str | None = None) -> list[dict[str, Any]]:
        """Retorna las notificaciones, opcionalmente filtradas por usuario."""
        with self._lock:
            notifs = self._read_db().get("notificaciones", [])
        if usuario_id:
            return [n for n in notifs if n.get("usuario_id") == usuario_id]
        return notifs

    def marcar_notificaciones_leidas(self, usuario_id: str) -> int:
        """Marca como leídas todas las notificaciones de un vecino."""
        with self._lock:
            data = self._read_db()
            actualizadas = 0
            for n in data.get("notificaciones", []):
                if n.get("usuario_id") == usuario_id and not n.get("leida"):
                    n["leida"] = True
                    actualizadas += 1
            if actualizadas:
                self._write_db(data)
        return actualizadas

    def notificar_vecinos_por_preferencia(
        self,
        *,
        tipo_oportunidad: str,
        titulo: str,
        mensaje: str,
        lat: float,
        lng: float,
        autor_id: str | None = None,
        alimento_id: str | None = None,
        emergencia_id: str | None = None,
        prioridad: str = "media",
        excluir_ids: set[str] | None = None,
    ) -> list[dict[str, Any]]:
        """Genera notificaciones según preferencias del vecino; emergencias son obligatorias para todos."""
        excluidos = set(excluir_ids or set())
        if autor_id:
            excluidos.add(autor_id)

        es_emergencia = tipo_oportunidad == "emergencias"
        ahora = datetime.now().isoformat(timespec="seconds")
        generadas: list[dict[str, Any]] = []

        for u in self.listar_usuarios():
            uid = u.get("id")
            if not uid or uid in excluidos:
                continue

            u_lat = float(u.get("lat", lat))
            u_lng = float(u.get("lng", lng))
            dist = calcular_distancia_metros(lat, lng, u_lat, u_lng)

            if not es_emergencia:
                prefs = normalizar_preferencias_notificaciones(u.get("preferencias_notificaciones"))
                if not prefs.get(tipo_oportunidad, True):
                    continue
                if dist > int(prefs.get("radio_aviso_metros", 1000)):
                    continue

            generadas.append(
                {
                    "id": f"notif-{uuid.uuid4().hex[:6]}",
                    "usuario_id": uid,
                    "usuario_nombre": u.get("nombre", "Vecino/a"),
                    "alimento_id": alimento_id,
                    "emergencia_id": emergencia_id,
                    "tipo": "emergencia" if es_emergencia else tipo_oportunidad,
                    "prioridad": "alta" if es_emergencia else prioridad,
                    "titulo": titulo,
                    "mensaje": mensaje,
                    "distancia_metros": dist,
                    "minutos_caminando": max(1, int(round(dist / 80.0))),
                    "leida": False,
                    "creada_en": ahora,
                }
            )

        if generadas:
            self.registrar_notificaciones(generadas)
        return generadas

    # --- Voluntarios, Adultos Mayores y Comercios ---

    def listar_voluntarios(self, solo_disponibles: bool = False) -> list[dict[str, Any]]:
        """Lista los voluntarios de la red vecinal."""
        with self._lock:
            voluntarios = self._read_db().get("voluntarios", [])
        if solo_disponibles:
            return [v for v in voluntarios if v.get("disponible", True)]
        return voluntarios

    def listar_adultos_mayores(self) -> list[dict[str, Any]]:
        """Lista los adultos mayores acompañados por la red."""
        with self._lock:
            return self._read_db().get("adultos_mayores", [])

    def listar_comercios(self) -> list[dict[str, Any]]:
        """Lista los comercios locales adheridos a Mesa Compartida."""
        with self._lock:
            return self._read_db().get("comercios", [])

    # --- Matches Bilaterales y Calificaciones Bidireccionales ---

    def listar_matches(self) -> list[dict[str, Any]]:
        """Lista los matches propuestos, pendientes, aceptados, finalizados y rechazados."""
        with self._lock:
            return self._read_db().get("matches", [])

    def obtener_match(self, match_id: str) -> dict[str, Any] | None:
        """Obtiene un match específico por su ID."""
        with self._lock:
            matches = self._read_db().get("matches", [])
        return next((m for m in matches if m.get("id") == match_id), None)

    def crear_match(self, datos_match: dict[str, Any]) -> dict[str, Any]:
        """Crea una propuesta de match bilateral en estado `pendiente_aceptacion`."""
        with self._lock:
            data = self._read_db()
            ahora = datetime.now().isoformat(timespec="seconds")

            rechazados = list(datos_match.get("voluntarios_rechazados") or [])
            nuevo_match = {
                "id": f"match-{uuid.uuid4().hex[:6]}",
                "accion_id": datos_match.get("accion_id"),
                "solicitud_id": datos_match.get("solicitud_id"),
                "pilar": datos_match.get("pilar", "Cuidado Mayor"),
                "titulo": datos_match.get("titulo", "Match vecinal"),
                "voluntario_id": datos_match.get("voluntario_id"),
                "voluntario_nombre": datos_match.get("voluntario_nombre", "Voluntario asignado"),
                "voluntario_telefono": self._telefono_voluntario(
                    data, datos_match.get("voluntario_id"), datos_match.get("voluntario_nombre")
                )
                or datos_match.get("voluntario_telefono", ""),
                "solicitante_id": datos_match.get("solicitante_id"),
                "destinatario": datos_match.get("destinatario", "Vecino/a del barrio"),
                "direccion_ref": datos_match.get("direccion_ref", "Barrio"),
                "distancia_metros": int(datos_match.get("distancia_metros", 0)),
                "mensaje_propuesto": datos_match.get("mensaje_propuesto", ""),
                "lat_origen": datos_match.get("lat_origen"),
                "lng_origen": datos_match.get("lng_origen"),
                "lat_destino": datos_match.get("lat_destino"),
                "lng_destino": datos_match.get("lng_destino"),
                "voluntarios_rechazados": rechazados,
                "estado": "pendiente_aceptacion",
                "motivo_rechazo": None,
                "creado_en": ahora,
                "respondido_en": None,
            }

            data.setdefault("matches", []).insert(0, nuevo_match)

            solicitud_id = nuevo_match.get("solicitud_id")
            if solicitud_id:
                for sol in data.get("solicitudes_activas", []):
                    if sol.get("id") == solicitud_id and sol.get("estado") in (
                        "abierta",
                        "pendiente_aceptacion",
                    ):
                        sol["estado"] = "pendiente_aceptacion"
                        break

            self._write_db(data)
            return nuevo_match

    def responder_match(
        self,
        match_id: str,
        decision: str,
        motivo: str | None = None,
        nuevo_candidato: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Procesa la aceptación o rechazo de la contraparte para un match."""
        with self._lock:
            data = self._read_db()
            matches = data.get("matches", [])
            match_obj = next((m for m in matches if m.get("id") == match_id), None)
            if match_obj is None:
                raise KeyError(f"Match '{match_id}' no encontrado.")

            ahora = datetime.now().isoformat(timespec="seconds")
            solicitud_id = match_obj.get("solicitud_id")

            if decision == "aceptar":
                match_obj["estado"] = "aceptado"
                match_obj["respondido_en"] = ahora
                match_obj["motivo_rechazo"] = None

                if solicitud_id:
                    for sol in data.get("solicitudes_activas", []):
                        if sol.get("id") == solicitud_id:
                            sol["estado"] = "aceptada"
                            sol["aceptada_en"] = ahora
                            break

                trabajo_id = match_obj.get("trabajo_id")
                if trabajo_id:
                    for trab in data.get("ofertas_trabajo", []):
                        if trab.get("id") == trabajo_id:
                            trab["estado"] = "en_curso"
                            break

                vol_id = match_obj.get("voluntario_id")
                if vol_id:
                    for vol in data.get("voluntarios", []):
                        if vol.get("id") == vol_id:
                            vol["acciones_completadas"] = int(vol.get("acciones_completadas", 0)) + 1
                            break

                accion_confirmada = {
                    "id": f"coord-{uuid.uuid4().hex[:6]}",
                    "accion_id": match_obj.get("accion_id"),
                    "match_id": match_obj["id"],
                    "pilar": match_obj.get("pilar"),
                    "titulo": match_obj.get("titulo"),
                    "voluntario_id": match_obj.get("voluntario_id"),
                    "voluntario_nombre": match_obj.get("voluntario_nombre"),
                    "destinatario": match_obj.get("destinatario"),
                    "mensaje_enviado": match_obj.get("mensaje_propuesto", ""),
                    "canal": "Match bilateral confirmado",
                    "estado": "coordinada",
                    "coordinada_en": ahora,
                }
                data.setdefault("acciones_coordinadas", []).insert(0, accion_confirmada)
                self._write_db(data)
                return {"match": match_obj, "match_reasignado": None}

            match_obj["estado"] = "rechazado"
            match_obj["respondido_en"] = ahora
            match_obj["motivo_rechazo"] = motivo or "Voluntario no disponible en este horario"

            rechazados = list(match_obj.get("voluntarios_rechazados") or [])
            vol_id = match_obj.get("voluntario_id")
            if vol_id and vol_id not in rechazados:
                rechazados.append(vol_id)
            match_obj["voluntarios_rechazados"] = rechazados

            match_reasignado = None
            if nuevo_candidato is not None:
                cand_vol = nuevo_candidato["voluntario"]
                cand_dist = int(nuevo_candidato.get("distancia_metros", 0))
                match_reasignado = {
                    "id": f"match-{uuid.uuid4().hex[:6]}",
                    "accion_id": match_obj.get("accion_id"),
                    "solicitud_id": solicitud_id,
                    "pilar": match_obj.get("pilar"),
                    "titulo": match_obj.get("titulo"),
                    "voluntario_id": cand_vol["id"],
                    "voluntario_nombre": cand_vol["nombre"],
                    "voluntario_telefono": cand_vol.get("telefono", ""),
                    "solicitante_id": match_obj.get("solicitante_id"),
                    "destinatario": match_obj.get("destinatario"),
                    "direccion_ref": match_obj.get("direccion_ref"),
                    "distancia_metros": cand_dist,
                    "mensaje_propuesto": (
                        f"Hola {cand_vol['nombre']}, reasignación rápida de {match_obj.get('pilar')}: "
                        f"¿puedes apoyar a {match_obj.get('destinatario')} en {match_obj.get('direccion_ref')} "
                        f"(a {cand_dist} m de ti)?"
                    ),
                    "lat_origen": cand_vol.get("lat"),
                    "lng_origen": cand_vol.get("lng"),
                    "lat_destino": match_obj.get("lat_destino"),
                    "lng_destino": match_obj.get("lng_destino"),
                    "voluntarios_rechazados": rechazados,
                    "estado": "pendiente_aceptacion",
                    "motivo_rechazo": None,
                    "creado_en": ahora,
                    "respondido_en": None,
                }
                data.setdefault("matches", []).insert(0, match_reasignado)
            elif solicitud_id:
                for sol in data.get("solicitudes_activas", []):
                    if sol.get("id") == solicitud_id and sol.get("estado") == "pendiente_aceptacion":
                        sol["estado"] = "abierta"
                        break

            trabajo_id = match_obj.get("trabajo_id")
            if trabajo_id and match_reasignado is None:
                for trab in data.get("ofertas_trabajo", []):
                    if trab.get("id") == trabajo_id and trab.get("estado") == "en_evaluacion":
                        trab["estado"] = "abierta"
                        break

            self._write_db(data)
            return {"match": match_obj, "match_reasignado": match_reasignado}

    def finalizar_match(self, match_id: str) -> dict[str, Any]:
        """Marca un match confirmado como finalizado, habilitando calificación bidireccional."""
        with self._lock:
            data = self._read_db()
            match_obj = next((m for m in data.get("matches", []) if m.get("id") == match_id), None)
            if match_obj is None:
                raise KeyError(f"Match '{match_id}' no encontrado.")
            match_obj["estado"] = "finalizado"
            match_obj["finalizado_en"] = datetime.now().isoformat(timespec="seconds")
            trabajo_id = match_obj.get("trabajo_id")
            if trabajo_id:
                for trab in data.get("ofertas_trabajo", []):
                    if trab.get("id") == trabajo_id:
                        trab["estado"] = "completada"
                        break
            self._write_db(data)
            return match_obj

    def registrar_calificacion(self, datos: dict[str, Any]) -> dict[str, Any]:
        """Registra calificación bidireccional (1-5 estrellas) y recalcula promedio del vecino."""
        estrellas = int(datos["estrellas"])
        if estrellas < 1 or estrellas > 5:
            raise ValueError("Las estrellas deben estar entre 1 y 5.")

        with self._lock:
            data = self._read_db()
            calificaciones = data.setdefault("calificaciones", [])
            match_id = datos.get("match_id")
            rol_evaluador = datos.get("rol_evaluador", "receptor")

            if match_id:
                duplicado = next(
                    (
                        c
                        for c in calificaciones
                        if c.get("match_id") == match_id and c.get("rol_evaluador") == rol_evaluador
                    ),
                    None,
                )
                if duplicado is not None:
                    raise ValueError(
                        f"Ya existe una calificación del rol '{rol_evaluador}' para este match."
                    )

            evaluado_id = datos.get("evaluado_id")
            evaluado_nombre = (datos.get("evaluado_nombre") or "").strip()

            nueva_cal = {
                "id": f"cal-{uuid.uuid4().hex[:6]}",
                "match_id": match_id,
                "rol_evaluador": rol_evaluador,
                "evaluador_nombre": datos.get("evaluador_nombre", "Vecino/a"),
                "evaluado_id": evaluado_id,
                "evaluado_nombre": evaluado_nombre,
                "estrellas": estrellas,
                "comentario": (datos.get("comentario") or "").strip(),
                "creada_en": datetime.now().isoformat(timespec="seconds"),
            }
            calificaciones.insert(0, nueva_cal)

            # Actualizar promedio del usuario evaluado (por ID o por nombre)
            usuarios = data.get("usuarios", [])
            usuario_obj = next(
                (
                    u
                    for u in usuarios
                    if (evaluado_id and u.get("id") == evaluado_id)
                    or (evaluado_nombre and u.get("nombre", "").lower() == evaluado_nombre.lower())
                ),
                None,
            )

            nuevo_promedio = float(estrellas)
            if usuario_obj is not None:
                prev_total = int(usuario_obj.get("total_calificaciones", 0))
                prev_avg = float(usuario_obj.get("rating", 5.0))
                nuevo_total = prev_total + 1
                nuevo_promedio = round((prev_avg * prev_total + estrellas) / nuevo_total, 2)
                usuario_obj["rating"] = nuevo_promedio
                usuario_obj["total_calificaciones"] = nuevo_total
                usuario_obj["ayudas_completadas"] = int(usuario_obj.get("ayudas_completadas", 0)) + 1

            # Sincronizar calificación si existe en la lista de voluntarios
            for vol in data.get("voluntarios", []):
                if (evaluado_id and vol.get("id") == evaluado_id) or (
                    evaluado_nombre and vol.get("nombre", "").lower() == evaluado_nombre.lower()
                ):
                    vol["calificacion"] = nuevo_promedio
                    break

            # Marcar en el match qué rol ya calificó
            if match_id:
                match_obj = next((m for m in data.get("matches", []) if m.get("id") == match_id), None)
                if match_obj is not None:
                    calificados = list(match_obj.get("roles_calificados") or [])
                    if rol_evaluador not in calificados:
                        calificados.append(rol_evaluador)
                    match_obj["roles_calificados"] = calificados
                    if match_obj.get("estado") in ("aceptado", "pendiente_aceptacion"):
                        match_obj["estado"] = "finalizado"
                        match_obj["finalizado_en"] = nueva_cal["creada_en"]
                        trabajo_id = match_obj.get("trabajo_id")
                        if trabajo_id:
                            for trab in data.get("ofertas_trabajo", []):
                                if trab.get("id") == trabajo_id:
                                    trab["estado"] = "completada"
                                    break

            self._write_db(data)
            return {
                "calificacion": nueva_cal,
                "usuario_actualizado": usuario_obj,
                "nuevo_promedio": nuevo_promedio,
            }

    # --- Chat interno del Match y Confirmación de Emergencias ---

    def listar_mensajes_match(self, match_id: str) -> list[dict[str, Any]]:
        """Lista los mensajes internos de un match en orden cronológico."""
        with self._lock:
            mensajes = self._read_db().get("mensajes_match", [])
        return [m for m in mensajes if m.get("match_id") == match_id]

    def registrar_mensaje_match(self, match_id: str, datos: dict[str, Any]) -> dict[str, Any]:
        """Guarda un mensaje interno entre participantes de un match sin exponer teléfonos."""
        texto = (datos.get("texto") or "").strip()
        if not texto:
            raise ValueError("El mensaje no puede estar vacío.")

        with self._lock:
            data = self._read_db()
            match_obj = next((m for m in data.get("matches", []) if m.get("id") == match_id), None)
            if match_obj is None:
                raise KeyError(f"Match '{match_id}' no encontrado.")

            nuevo_msg = {
                "id": f"msg-{uuid.uuid4().hex[:6]}",
                "match_id": match_id,
                "remitente_id": datos.get("remitente_id"),
                "remitente_nombre": (datos.get("remitente_nombre") or "Vecino/a").strip(),
                "rol_remitente": datos.get("rol_remitente") or "vecino",
                "texto": texto,
                "creado_en": datetime.now().isoformat(timespec="seconds"),
            }
            data.setdefault("mensajes_match", []).append(nuevo_msg)
            self._write_db(data)
            return nuevo_msg

    def registrar_confirmacion_emergencia(
        self,
        emergencia_id: str,
        datos: dict[str, Any],
        radio_max_metros: float = 2.0,
        umbral_cierre: int = 2,
    ) -> dict[str, Any]:
        """Valida proximidad <= 2 m al punto de emergencia y registra confirmación comunitaria."""
        with self._lock:
            data = self._read_db()
            emergencias = data.get("emergencias_activas", [])
            emg = next((e for e in emergencias if e.get("id") == emergencia_id), None)
            if emg is None:
                raise KeyError(f"Emergencia '{emergencia_id}' no encontrada.")
            if emg.get("estado") != "activa":
                raise ValueError("Esta emergencia ya fue marcada como controlada.")

            lat = float(datos["lat"])
            lng = float(datos["lng"])
            dist = calcular_distancia_metros_exacta(
                float(emg["lat"]), float(emg["lng"]), lat, lng
            )
            if dist > radio_max_metros:
                raise PermissionError(
                    f"Debes estar a {radio_max_metros:.0f} metros o menos de la emergencia "
                    f"para confirmar/moderar (estás a {dist:.2f} m)."
                )

            confirmaciones = data.setdefault("emergencia_confirmaciones", [])
            usuario_id = datos.get("usuario_id")
            usuario_nombre = (datos.get("usuario_nombre") or "Vecino/a del barrio").strip()
            nombre_norm = usuario_nombre.lower()

            duplicada = any(
                c.get("emergencia_id") == emergencia_id
                and (
                    (usuario_id and c.get("usuario_id") == usuario_id)
                    or (c.get("usuario_nombre") or "").strip().lower() == nombre_norm
                )
                for c in confirmaciones
            )
            if duplicada:
                raise ValueError("Ya registraste tu confirmación presencial para esta emergencia.")

            ahora = datetime.now().isoformat(timespec="seconds")
            nueva_conf = {
                "id": f"econf-{uuid.uuid4().hex[:6]}",
                "emergencia_id": emergencia_id,
                "usuario_id": usuario_id,
                "usuario_nombre": usuario_nombre,
                "lat": lat,
                "lng": lng,
                "distancia_metros": dist,
                "creada_en": ahora,
            }
            confirmaciones.append(nueva_conf)

            confs_emg = [c for c in confirmaciones if c.get("emergencia_id") == emergencia_id]
            es_autor = bool(
                (usuario_id and emg.get("reportado_por_usuario_id") == usuario_id)
                or (emg.get("reportado_por") or "").strip().lower() == nombre_norm
            )

            resuelta = len(confs_emg) >= umbral_cierre or es_autor
            if resuelta:
                emg["estado"] = "resuelta"
                emg["resuelta_en"] = ahora

            self._write_db(data)
            return {
                "confirmacion": nueva_conf,
                "emergencia": emg,
                "resuelta": resuelta,
                "total_confirmaciones": len(confs_emg),
                "umbral_cierre": umbral_cierre,
                "distancia_metros": dist,
            }

    # --- Emergencias y Solicitudes ---

    def listar_emergencias(self, solo_activas: bool = True) -> list[dict[str, Any]]:
        """Lista las emergencias de difusión general ordenadas con la más reciente primero."""
        with self._lock:
            data = self._read_db()
        emergencias = data.get("emergencias_activas", [])
        confirmaciones = data.get("emergencia_confirmaciones", [])
        conf_por_emg: dict[str, list[dict[str, Any]]] = {}
        for conf in confirmaciones:
            eid = conf.get("emergencia_id")
            if eid:
                conf_por_emg.setdefault(eid, []).append(conf)

        enriquecidas: list[dict[str, Any]] = []
        for emg in emergencias:
            if solo_activas and emg.get("estado") != "activa":
                continue
            copia = dict(emg)
            confs = conf_por_emg.get(emg.get("id", ""), [])
            salvos = list(copia.get("vecinos_a_salvo") or [])
            copia["confirmaciones_cierre"] = confs
            copia["total_confirmaciones_cierre"] = len(confs)
            copia["vecinos_a_salvo"] = salvos
            copia["total_vecinos_a_salvo"] = len(salvos)
            enriquecidas.append(copia)

        enriquecidas.sort(
            key=lambda e: (e.get("estado") == "activa", str(e.get("creada_en") or "")),
            reverse=True,
        )
        return enriquecidas

    def registrar_emergencia(self, datos_emergencia: dict[str, Any]) -> dict[str, Any]:
        """Registra una emergencia general inmediata (sin requerir match ni aceptación)."""
        with self._lock:
            data = self._read_db()
            centro = (data.get("barrio") or {}).get("centro") or DEFAULT_CENTRO
            lat = datos_emergencia.get("lat")
            lng = datos_emergencia.get("lng")

            nueva = {
                "id": f"emg-{uuid.uuid4().hex[:6]}",
                "reportado_por_usuario_id": datos_emergencia.get("reportado_por_usuario_id"),
                "tipo": datos_emergencia.get("tipo", "robo"),
                "etiqueta": datos_emergencia.get("etiqueta", "Emergencia General"),
                "titulo": datos_emergencia.get("titulo", "Alerta vecinal inmediata").strip(),
                "descripcion": datos_emergencia.get("descripcion", "").strip(),
                "reportado_por": datos_emergencia.get("reportado_por", "Vecino/a del barrio"),
                "direccion_ref": datos_emergencia.get("direccion_ref") or "Sector del barrio",
                "lat": float(lat if lat is not None else centro["lat"]),
                "lng": float(lng if lng is not None else centro["lng"]),
                "difusion": "general",
                "requiere_aceptacion": False,
                "protocolo": datos_emergencia.get("protocolo"),
                "adultos_mayores_en_zona": datos_emergencia.get("adultos_mayores_en_zona", []),
                "vecinos_a_salvo": [],
                "total_vecinos_a_salvo": 0,
                "estado": "activa",
                "creada_en": datetime.now().isoformat(timespec="seconds"),
            }
            data.setdefault("emergencias_activas", []).insert(0, nueva)
            self._write_db(data)
            return nueva

    def registrar_vecino_a_salvo(
        self,
        emergencia_id: str,
        usuario_id: str | None,
        usuario_nombre: str,
    ) -> dict[str, Any]:
        """Marca a un vecino como a salvo en una emergencia activa evitando duplicados."""
        with self._lock:
            data = self._read_db()
            emergencias = data.get("emergencias_activas", [])
            emg = next((e for e in emergencias if e.get("id") == emergencia_id), None)
            if emg is None:
                raise KeyError(f"Emergencia '{emergencia_id}' no encontrada.")
            salvos = list(emg.get("vecinos_a_salvo") or [])
            clave = usuario_id or usuario_nombre.strip().lower()
            ya_registrado = any(
                (s.get("usuario_id") and usuario_id and s.get("usuario_id") == usuario_id)
                or (s.get("usuario_nombre", "").strip().lower() == usuario_nombre.strip().lower())
                or s.get("clave") == clave
                for s in salvos
            )
            if not ya_registrado:
                salvos.append(
                    {
                        "clave": clave,
                        "usuario_id": usuario_id,
                        "usuario_nombre": usuario_nombre.strip() or "Vecino/a del barrio",
                        "confirmado_en": datetime.now().isoformat(timespec="seconds"),
                    }
                )
            emg["vecinos_a_salvo"] = salvos
            emg["total_vecinos_a_salvo"] = len(salvos)
            self._write_db(data)
            return {
                "emergencia": emg,
                "total_vecinos_a_salvo": len(salvos),
                "ya_registrado": ya_registrado,
            }

    def resolver_emergencia(self, emergencia_id: str) -> dict[str, Any]:
        """Marca una emergencia general como controlada/resuelta."""
        with self._lock:
            data = self._read_db()
            emergencias = data.get("emergencias_activas", [])
            emg = next((e for e in emergencias if e.get("id") == emergencia_id), None)
            if emg is None:
                raise KeyError(f"Emergencia '{emergencia_id}' no encontrada.")
            emg["estado"] = "resuelta"
            emg["resuelta_en"] = datetime.now().isoformat(timespec="seconds")
            self._write_db(data)
            return emg

    def registrar_solicitud(self, datos_solicitud: dict[str, Any]) -> dict[str, Any]:
        """Registra una nueva solicitud o aporte vecinal geolocalizado."""
        with self._lock:
            data = self._read_db()
            centro = (data.get("barrio") or {}).get("centro") or DEFAULT_CENTRO
            lat = datos_solicitud.get("lat")
            lng = datos_solicitud.get("lng")

            nueva = {
                "id": f"sol-{uuid.uuid4().hex[:6]}",
                "pilar": datos_solicitud.get("pilar", "Manos del Barrio"),
                "solicitante": datos_solicitud.get("solicitante", "Vecino/a del barrio"),
                "descripcion": datos_solicitud.get("descripcion", "").strip(),
                "urgencia": datos_solicitud.get("urgencia", "media"),
                "estado": "abierta",
                "direccion_ref": datos_solicitud.get("direccion_ref") or "Punto marcado en el mapa",
                "lat": float(lat if lat is not None else centro["lat"]),
                "lng": float(lng if lng is not None else centro["lng"]),
                "creada_en": datetime.now().isoformat(timespec="seconds"),
            }
            data.setdefault("solicitudes_activas", []).insert(0, nueva)
            self._write_db(data)
            return nueva

    def marcar_accion_coordinada(self, datos_accion: dict[str, Any]) -> dict[str, Any]:
        """Registra una coordinación ejecutada y actualiza la solicitud/voluntario relacionado."""
        with self._lock:
            data = self._read_db()
            ahora = datetime.now().isoformat(timespec="seconds")

            accion = {
                "id": f"coord-{uuid.uuid4().hex[:6]}",
                "accion_id": datos_accion.get("accion_id"),
                "pilar": datos_accion.get("pilar", "Cuidado Mayor"),
                "titulo": datos_accion.get("titulo", "Acción comunitaria"),
                "voluntario_id": datos_accion.get("voluntario_id"),
                "voluntario_nombre": datos_accion.get("voluntario_nombre", "Voluntario asignado"),
                "destinatario": datos_accion.get("destinatario", "Vecino/a del barrio"),
                "mensaje_enviado": datos_accion.get("mensaje_enviado", ""),
                "canal": datos_accion.get("canal", "WhatsApp"),
                "estado": "coordinada",
                "coordinada_en": ahora,
            }

            data.setdefault("acciones_coordinadas", []).insert(0, accion)

            solicitud_id = datos_accion.get("solicitud_id")
            pilar_accion = datos_accion.get("pilar")
            solicitud_actualizada = False
            for sol in data.get("solicitudes_activas", []):
                if sol.get("estado") != "abierta":
                    continue
                if solicitud_id and sol.get("id") == solicitud_id:
                    sol["estado"] = "coordinada"
                    sol["coordinada_en"] = ahora
                    solicitud_actualizada = True
                    break
            if not solicitud_actualizada and pilar_accion:
                for sol in data.get("solicitudes_activas", []):
                    if sol.get("estado") == "abierta" and sol.get("pilar") == pilar_accion:
                        sol["estado"] = "coordinada"
                        sol["coordinada_en"] = ahora
                        break

            voluntario_id = datos_accion.get("voluntario_id")
            if voluntario_id:
                for vol in data.get("voluntarios", []):
                    if vol.get("id") == voluntario_id:
                        vol["acciones_completadas"] = int(vol.get("acciones_completadas", 0)) + 1
                        break

            self._write_db(data)
            return accion
