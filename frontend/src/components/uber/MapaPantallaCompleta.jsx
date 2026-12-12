import { Fragment, useEffect, useState } from 'react'
import L from 'leaflet'
import {
  Circle,
  MapContainer,
  Marker,
  Polyline,
  Popup,
  TileLayer,
  Tooltip,
  useMap,
  useMapEvents,
} from 'react-leaflet'
import MarkerClusterGroup from 'react-leaflet-cluster'

function crearBadgeIcon(texto, bg, border = '#ffffff', pulse = false) {
  const pulseClass = pulse ? 'emergency-pulse-pin' : ''
  return L.divIcon({
    className: 'uber-map-pill-icon',
    html: `
      <div style="display:flex;flex-direction:column;align-items:center;">
        <div class="${pulseClass}" style="padding:4px 9px;border-radius:9999px;background:${bg};border:2px solid ${border};color:#ffffff;font-weight:800;font-size:11px;white-space:nowrap;box-shadow:0 4px 12px rgba(15,23,42,0.35);font-family:'Plus Jakarta Sans',sans-serif;">
          ${texto}
        </div>
        <div style="width:0;height:0;border-left:5px solid transparent;border-right:5px solid transparent;border-top:6px solid ${bg};margin-top:-1px;"></div>
      </div>
    `,
    iconSize: [80, 32],
    iconAnchor: [40, 31],
    popupAnchor: [0, -28],
  })
}

function crearUsuarioIcon() {
  return L.divIcon({
    className: 'uber-user-dot',
    html: `
      <div style="width:20px;height:20px;border-radius:9999px;background:#0f172a;border:3px solid #ffffff;box-shadow:0 0 0 6px rgba(15,23,42,0.2);"></div>
    `,
    iconSize: [20, 20],
    iconAnchor: [10, 10],
  })
}

function ClickHandler({ onMapClick }) {
  useMapEvents({
    click(e) {
      if (onMapClick) {
        onMapClick(Number(e.latlng.lat.toFixed(6)), Number(e.latlng.lng.toFixed(6)))
      }
    },
  })
  return null
}

function Recenter({ center }) {
  const map = useMap()
  useEffect(() => {
    map.panTo([center.lat, center.lng], { animate: true })
  }, [center.lat, center.lng, map])
  return null
}

export default function MapaPantallaCompleta({
  centro,
  radioMetros,
  categoria,
  ofertasAlimentos = [],
  ofertasTrabajo = [],
  adultosMayores = [],
  voluntarios = [],
  solicitudes = [],
  emergencias = [],
  matchesActivos = [],
  onSelectPunto,
}) {
  const mostrarComida = categoria === 'comida' || categoria === 'todas'
  const mostrarTrabajos = categoria === 'trabajos' || categoria === 'todas'
  const mostrarMayores = categoria === 'mayor' || categoria === 'todas'
  const mostrarManos = categoria === 'manos' || categoria === 'todas'

  const emergenciasActivas = emergencias.filter((e) => e.estado === 'activa')
  const rutasActivas = matchesActivos.filter(
    (m) =>
      ['pendiente_aceptacion', 'aceptado'].includes(m.estado) &&
      m.lat_origen != null &&
      m.lng_origen != null &&
      m.lat_destino != null &&
      m.lng_destino != null
  )
  const hayEnCamino = rutasActivas.some((m) => m.estado === 'aceptado')
  const [progresoRuta, setProgresoRuta] = useState(0.12)

  useEffect(() => {
    if (!hayEnCamino) {
      setProgresoRuta(0.12)
      return undefined
    }
    const timer = setInterval(() => {
      setProgresoRuta((prev) => (prev >= 0.92 ? 0.08 : Number((prev + 0.03).toFixed(2))))
    }, 180)
    return () => clearInterval(timer)
  }, [hayEnCamino])

  return (
    <MapContainer
      center={[centro.lat, centro.lng]}
      zoom={16}
      zoomControl={false}
      scrollWheelZoom={true}
      className="h-full w-full"
    >
      <TileLayer
        attribution="&copy; OpenStreetMap"
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      <ClickHandler
        onMapClick={(lat, lng) =>
          onSelectPunto({
            lat,
            lng,
            direccion: `Ubicación marcada (${lat.toFixed(4)}, ${lng.toFixed(4)})`,
          })
        }
      />
      <Recenter center={centro} />

      {/* Radio del usuario */}
      <Circle
        center={[centro.lat, centro.lng]}
        radius={radioMetros}
        pathOptions={{
          color: '#0f172a',
          fillColor: '#38bdf8',
          fillOpacity: 0.08,
          weight: 1.5,
          dashArray: '6 6',
        }}
      />

      {/* Ubicación actual del usuario */}
      <Marker position={[centro.lat, centro.lng]} icon={crearUsuarioIcon()}>
        <Popup>
          <div className="text-xs">
            <p className="font-bold text-slate-900">Tu ubicación activa</p>
            <p className="text-slate-600">{centro.direccion}</p>
            <p className="text-slate-500">Radio de búsqueda: {radioMetros} m</p>
          </div>
        </Popup>
      </Marker>

      {/* Pines agrupados (cluster) para evitar superposición en zonas densas */}
      <MarkerClusterGroup chunkedLoading maxClusterRadius={35}>
        {mostrarComida &&
          ofertasAlimentos.map((oferta) => {
            if (oferta.lat == null || oferta.lng == null) return null
            const esGratis = oferta.modalidad === 'gratis'
            const vencida = oferta.vigente === false
            const label = vencida
              ? '🍲 Cerrada'
              : esGratis
                ? '🍲 GRATIS'
                : `🍲 $${oferta.precio_simbolico}`
            const color = vencida ? '#64748b' : esGratis ? '#059669' : '#d97706'
            return (
              <Marker
                key={oferta.id}
                position={[oferta.lat, oferta.lng]}
                icon={crearBadgeIcon(label, color)}
              >
                <Popup>
                  <div className="text-xs">
                    <p className="font-extrabold text-slate-900">{oferta.titulo}</p>
                    <p className="text-slate-600">
                      {oferta.ofertante_nombre} · ★ {oferta.ofertante_rating}
                    </p>
                    <p className="mt-0.5 font-semibold text-emerald-700">
                      {vencida
                        ? 'Retiro finalizado'
                        : `${oferta.raciones_disponibles} porciones · a ${oferta.distancia_metros ?? 0} m`}
                    </p>
                  </div>
                </Popup>
              </Marker>
            )
          })}

        {mostrarTrabajos &&
          ofertasTrabajo.map((trab) => {
            const pago = Number(trab.pago_estimado || 0)
            const label = pago > 0 ? `💼 $${Math.round(pago / 1000)}k` : '💼 Trabajo'
            return (
              <Marker
                key={trab.id}
                position={[trab.lat, trab.lng]}
                icon={crearBadgeIcon(label, '#4f46e5')}
              >
                <Popup>
                  <div className="text-xs">
                    <p className="font-bold text-slate-900">{trab.titulo}</p>
                    <p className="text-slate-600">{trab.publicado_por_nombre} · ★ {trab.publicado_por_rating}</p>
                    <p className="font-semibold text-indigo-700">
                      {pago > 0 ? `$${pago.toLocaleString('es-CL')} estimado` : 'Conversable'} · a {trab.distancia_metros ?? 0} m
                    </p>
                  </div>
                </Popup>
              </Marker>
            )
          })}

        {mostrarMayores &&
          adultosMayores.map((am) => (
            <Marker
              key={am.id}
              position={[am.lat, am.lng]}
              icon={crearBadgeIcon(`👵 ${am.nombre.split(' ')[1] || am.nombre}`, '#e11d48')}
            >
              <Popup>
                <div className="text-xs">
                  <p className="font-bold text-slate-900">{am.nombre}</p>
                  <p className="text-slate-600">{am.condicion_movilidad}</p>
                  <p className="text-slate-500">{am.direccion_ref}</p>
                </div>
              </Popup>
            </Marker>
          ))}

        {mostrarManos &&
          voluntarios.map((vol) => (
            <Marker
              key={vol.id}
              position={[vol.lat, vol.lng]}
              icon={crearBadgeIcon(`🛠️ ${vol.nombre.split(' ')[0]}`, '#2563eb')}
            >
              <Popup>
                <div className="text-xs">
                  <p className="font-bold text-slate-900">
                    {vol.nombre} · ★ {vol.calificacion}
                  </p>
                  <p className="text-slate-600">{vol.rol}</p>
                  <p className="text-slate-500">{vol.sector}</p>
                </div>
              </Popup>
            </Marker>
          ))}

        {solicitudes
          .filter((s) => s.estado === 'abierta')
          .map((sol) => (
            <Marker
              key={sol.id}
              position={[sol.lat, sol.lng]}
              icon={crearBadgeIcon(`📍 ${sol.pilar.split(' ')[0]}`, '#ea580c')}
            >
              <Popup>
                <div className="text-xs">
                  <p className="font-bold text-slate-900">{sol.solicitante}</p>
                  <p className="text-slate-600">{sol.descripcion}</p>
                  <p className="text-slate-500">{sol.direccion_ref}</p>
                </div>
              </Popup>
            </Marker>
          ))}
      </MarkerClusterGroup>

      {/* Emergencias siempre visibles (fuera del cluster) con círculo rojo pulsante */}
      {emergenciasActivas.map((emg) => (
        <Fragment key={emg.id}>
          <Circle
            center={[emg.lat, emg.lng]}
            radius={500}
            pathOptions={{
              color: '#dc2626',
              fillColor: '#ef4444',
              fillOpacity: 0.16,
              weight: 2.5,
            }}
          />
          <Marker
            position={[emg.lat, emg.lng]}
            icon={crearBadgeIcon(`🚨 ${emg.etiqueta}`, '#b91c1c', '#fef2f2', true)}
          >
            <Popup>
              <div className="text-xs">
                <p className="font-extrabold text-rose-700">{emg.titulo}</p>
                <p className="text-slate-700">{emg.descripcion}</p>
                <p className="mt-1 text-slate-500">{emg.direccion_ref}</p>
              </div>
            </Popup>
          </Marker>
        </Fragment>
      ))}

      {/* Rutas en vivo estilo Uber + marcador animado para matches aceptados */}
      {rutasActivas.map((m) => {
        const aceptado = m.estado === 'aceptado'
        const animLat = m.lat_origen + (m.lat_destino - m.lat_origen) * progresoRuta
        const animLng = m.lng_origen + (m.lng_destino - m.lng_origen) * progresoRuta
        const metrosRestantes = Math.max(
          10,
          Math.round((m.distancia_metros || 100) * (1 - progresoRuta))
        )

        return (
          <Fragment key={m.id}>
            <Polyline
              positions={[
                [m.lat_origen, m.lng_origen],
                [m.lat_destino, m.lng_destino],
              ]}
              pathOptions={{
                color: aceptado ? '#059669' : '#0f172a',
                weight: aceptado ? 5 : 3.5,
                dashArray: aceptado ? undefined : '8 8',
              }}
            >
              <Tooltip permanent direction="center" className="font-sans text-xs font-bold">
                {aceptado ? `En camino · ${metrosRestantes} m` : `Propuesto · ${m.distancia_metros} m`}
              </Tooltip>
            </Polyline>
            {aceptado && (
              <Marker
                position={[animLat, animLng]}
                icon={crearBadgeIcon(`🚶 ${m.voluntario_nombre?.split(' ')[0] || 'Vecino'}`, '#059669')}
              />
            )}
          </Fragment>
        )
      })}
    </MapContainer>
  )
}
