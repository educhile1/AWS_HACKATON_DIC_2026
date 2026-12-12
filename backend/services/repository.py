"""Repositorio local de persistencia simulando Amazon DynamoDB.

Abstrae la lectura y escritura atómica sobre `backend/data/comunidad_db.json`,
incluye cálculo geoespacial Haversine, gestión de matches bilaterales
(necesidad <-> aceptación) y difusión general de emergencias vecinales.
"""

from __future__ import annotations

import json
import math
import threading
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

BACKEND_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BACKEND_DIR / "data" / "comunidad_db.json"
DEFAULT_CENTRO = {"lat": -33.4465, "lng": -70.6258}
EARTH_RADIUS_METERS = 6_371_000.0


def calcular_distancia_metros(
    lat1: float,
    lng1: float,
    lat2: float,
    lng2: float,
) -> int:
    """Calcula la distancia geodésica en metros usando la fórmula de Haversine."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lng2 - lng1)

    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return int(round(EARTH_RADIUS_METERS * c))


class ComunidadRepository:
    """Capa de acceso a datos comunitarios sobre JSON local (equivalente a DynamoDB)."""

    def __init__(self, db_path: Path | str | None = None) -> None:
        self.db_path = Path(db_path) if db_path else DEFAULT_DB_PATH
        self._lock = threading.Lock()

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

        solicitudes_abiertas = [s for s in solicitudes if s.get("estado") == "abierta"]
        voluntarios_disponibles = [v for v in voluntarios if v.get("disponible", True)]
        matches_pendientes = [m for m in matches if m.get("estado") == "pendiente_aceptacion"]
        matches_aceptados = [m for m in matches if m.get("estado") == "aceptado"]
        emergencias_activas = [e for e in emergencias if e.get("estado") == "activa"]

        return {
            "barrio": data.get("barrio", {}),
            "voluntarios": voluntarios,
            "adultos_mayores": adultos_mayores,
            "comercios": comercios,
            "solicitudes_activas": solicitudes,
            "acciones_coordinadas": acciones,
            "matches": matches,
            "emergencias_activas": emergencias,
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

        # Excepción: las emergencias activas se difunden a todo el barrio sin filtrar por radio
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

    def listar_matches(self) -> list[dict[str, Any]]:
        """Lista los matches propuestos, pendientes, aceptados y rechazados."""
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
                "voluntario_telefono": datos_match.get("voluntario_telefono", ""),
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

            # Rechazo de la contraparte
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

            self._write_db(data)
            return {"match": match_obj, "match_reasignado": match_reasignado}

    def listar_emergencias(self, solo_activas: bool = True) -> list[dict[str, Any]]:
        """Lista las emergencias de difusión general."""
        with self._lock:
            emergencias = self._read_db().get("emergencias_activas", [])
        if solo_activas:
            return [e for e in emergencias if e.get("estado") == "activa"]
        return emergencias

    def registrar_emergencia(self, datos_emergencia: dict[str, Any]) -> dict[str, Any]:
        """Registra una emergencia general inmediata (sin requerir match ni aceptación)."""
        with self._lock:
            data = self._read_db()
            centro = (data.get("barrio") or {}).get("centro") or DEFAULT_CENTRO
            lat = datos_emergencia.get("lat")
            lng = datos_emergencia.get("lng")

            nueva = {
                "id": f"emg-{uuid.uuid4().hex[:6]}",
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
                "estado": "activa",
                "creada_en": datetime.now().isoformat(timespec="seconds"),
            }
            data.setdefault("emergencias_activas", []).insert(0, nueva)
            self._write_db(data)
            return nueva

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
