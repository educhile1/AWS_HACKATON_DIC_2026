import { useState } from 'react'
import { Crosshair, HeartHandshake, History, MapPin, RefreshCw, Search, Star } from 'lucide-react'
import TarjetaAlimento from '../TarjetaAlimento'
import TarjetaTrabajo from '../TarjetaTrabajo'
import { calcularKpisComunidad } from '../../../utils/impacto'

const CALLES_LOCALES = [
  { label: 'Avenida Italia #1310, Providencia', lat: -33.4474, lng: -70.6253 },
  { label: 'Pasaje Los Aromos #42, Providencia', lat: -33.4458, lng: -70.6244 },
  { label: 'Calle Las Acacias #118, Providencia', lat: -33.4483, lng: -70.6242 },
  { label: 'Pasaje El Roble #15, Providencia', lat: -33.4446, lng: -70.6268 },
  { label: 'Avenida Central #205, Providencia', lat: -33.443, lng: -70.6231 },
]

export default function ExplorarTab({
  categoria,
  onChangeCategoria,
  onOpenAlerta,
  ofertasAlimentos = [],
  ofertasTrabajo = [],
  adultosMayores = [],
  voluntarios = [],
  comunidad = null,
  usuarioActual,
  radioMetros,
  onChangeRadio,
  onSelectPunto,
  onSolicitarAlimento,
  requestingAlimId,
  onPostularTrabajo,
  postulatingTrabId,
  onVerHistorial,
  onOfrecerApoyoMayor,
  cargandoInicial,
  backendOnline,
  onReintentar,
}) {
  const [busquedaCalle, setBusquedaCalle] = useState('')
  const [buscandoCalle, setBuscandoCalle] = useState(false)
  const [gpsStatus, setGpsStatus] = useState(null)

  const handleUsarGPS = () => {
    if (!navigator.geolocation) {
      setGpsStatus('Tu navegador no soporta GPS; usando centro del barrio.')
      return
    }
    setGpsStatus('Obteniendo GPS...')
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const lat = Number(pos.coords.latitude.toFixed(6))
        const lng = Number(pos.coords.longitude.toFixed(6))
        onSelectPunto({ lat, lng, direccion: 'Mi ubicación GPS actual' })
        setGpsStatus('Ubicación GPS actualizada')
        setTimeout(() => setGpsStatus(null), 2500)
      },
      () => {
        setGpsStatus('Permiso GPS denegado; puedes hacer clic directo en el mapa.')
        setTimeout(() => setGpsStatus(null), 3000)
      },
      { enableHighAccuracy: true, timeout: 6000 }
    )
  }

  const handleBuscarCalle = async (e) => {
    e.preventDefault()
    const query = busquedaCalle.trim()
    if (!query) return

    const localHit = CALLES_LOCALES.find((c) =>
      c.label.toLowerCase().includes(query.toLowerCase())
    )
    if (localHit) {
      onSelectPunto({ lat: localHit.lat, lng: localHit.lng, direccion: localHit.label })
      setBusquedaCalle('')
      return
    }

    setBuscandoCalle(true)
    try {
      const url = `https://nominatim.openstreetmap.org/search?format=json&limit=1&q=${encodeURIComponent(
        `${query}, Santiago, Chile`
      )}`
      const resp = await fetch(url)
      const data = await resp.json()
      if (Array.isArray(data) && data.length > 0) {
        const hit = data[0]
        onSelectPunto({
          lat: Number(Number(hit.lat).toFixed(6)),
          lng: Number(Number(hit.lon).toFixed(6)),
          direccion: hit.display_name.split(',').slice(0, 2).join(','),
        })
        setBusquedaCalle('')
      } else {
        setGpsStatus('No se encontró la calle; intenta con Av. Italia o haz clic en el mapa.')
        setTimeout(() => setGpsStatus(null), 3000)
      }
    } catch {
      setGpsStatus('Sin conexión con buscador de calles; haz clic en el mapa.')
      setTimeout(() => setGpsStatus(null), 3000)
    } finally {
      setBuscandoCalle(false)
    }
  }

  const kpis = calcularKpisComunidad(comunidad)

  return (
    <div className="space-y-3.5">
      {/* Franja compacta de Impacto Comunitario en Vivo */}
      <div className="grid grid-cols-4 gap-1.5 rounded-2xl border border-slate-200 bg-slate-50 p-2 text-center">
        <div>
          <p className="text-xs font-extrabold text-emerald-700">{kpis.racionesCompartidas}</p>
          <p className="text-[10px] font-semibold text-slate-600">Raciones</p>
        </div>
        <div>
          <p className="text-xs font-extrabold text-rose-700">{kpis.adultosAcompanados}</p>
          <p className="text-[10px] font-semibold text-slate-600">Mayores</p>
        </div>
        <div>
          <p className="text-xs font-extrabold text-indigo-700">{kpis.oficiosTrabajos}</p>
          <p className="text-[10px] font-semibold text-slate-600">Oficios</p>
        </div>
        <div>
          <p className="text-xs font-extrabold text-amber-700">★ {kpis.promedioConfianza}</p>
          <p className="text-[10px] font-semibold text-slate-600">Confianza</p>
        </div>
      </div>

      {/* Buscador de calle + Mi GPS */}
      <form onSubmit={handleBuscarCalle} className="flex items-center gap-1.5">
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-500" />
          <input
            type="text"
            aria-label="Buscar calle o dirección"
            value={busquedaCalle}
            onChange={(e) => setBusquedaCalle(e.target.value)}
            placeholder="Buscar calle o dirección..."
            className="min-h-[42px] w-full rounded-xl border border-slate-200 bg-slate-50 pl-8 pr-3 text-xs font-medium text-slate-800 focus:border-slate-900 focus:bg-white focus:outline-none"
          />
        </div>
        <button
          type="submit"
          disabled={buscandoCalle || !busquedaCalle.trim()}
          className="min-h-[42px] rounded-xl bg-slate-900 px-3 text-xs font-extrabold text-white hover:bg-slate-800 focus-visible:ring-2 focus-visible:ring-slate-900 disabled:opacity-50"
        >
          {buscandoCalle ? '...' : 'Ir'}
        </button>
        <button
          type="button"
          onClick={handleUsarGPS}
          aria-label="Usar mi ubicación GPS"
          className="inline-flex min-h-[42px] items-center gap-1 rounded-xl border border-sky-200 bg-sky-50 px-2.5 text-xs font-extrabold text-sky-900 hover:bg-sky-100 focus-visible:ring-2 focus-visible:ring-sky-700"
        >
          <Crosshair className="h-3.5 w-3.5 text-sky-700" />
          <span className="hidden sm:inline">GPS</span>
        </button>
      </form>

      {gpsStatus && (
        <p className="rounded-lg bg-sky-50 px-2.5 py-1.5 text-xs font-semibold text-sky-900">
          {gpsStatus}
        </p>
      )}

      {!backendOnline && !cargandoInicial && (
        <div
          role="alert"
          className="flex items-center justify-between gap-2 rounded-xl border border-rose-300 bg-rose-50 px-3 py-2.5 text-xs text-rose-900"
        >
          <span className="font-bold">No se pudo conectar con el servidor local.</span>
          <button
            type="button"
            onClick={onReintentar}
            className="inline-flex shrink-0 items-center gap-1 rounded-lg bg-rose-600 px-2.5 py-1.5 text-xs font-extrabold text-white hover:bg-rose-700"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Reintentar
          </button>
        </div>
      )}

      {/* Selector compacto de radio solo en móvil (libera el header superior a 1 sola fila) */}
      {onChangeRadio && (
        <div className="flex items-center justify-between gap-2 rounded-xl border border-slate-200 bg-slate-50 px-2.5 py-1.5 md:hidden">
          <span className="text-[11px] font-extrabold text-slate-600">Radio de búsqueda:</span>
          <div className="flex items-center gap-1">
            {[300, 500, 1000].map((r) => (
              <button
                key={r}
                type="button"
                onClick={() => onChangeRadio(r)}
                className={`rounded-lg px-2.5 py-1 text-[11px] font-extrabold transition ${
                  radioMetros === r
                    ? 'bg-slate-900 text-white'
                    : 'bg-white text-slate-700 hover:bg-slate-100'
                }`}
              >
                {r >= 1000 ? '1 km' : `${r} m`}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Píldoras de 1 toque */}
      <div className="no-scrollbar flex gap-2 overflow-x-auto pb-0.5">
        <button
          type="button"
          onClick={() => onChangeCategoria('comida')}
          className={`min-h-[44px] shrink-0 rounded-full px-3.5 py-2 text-xs font-extrabold transition focus-visible:ring-2 focus-visible:ring-slate-900 ${
            categoria === 'comida'
              ? 'bg-slate-900 text-white shadow-sm'
              : 'border border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
          }`}
        >
          🍲 Comida
        </button>
        <button
          type="button"
          onClick={() => onChangeCategoria('trabajos')}
          className={`min-h-[44px] shrink-0 rounded-full px-3.5 py-2 text-xs font-extrabold transition focus-visible:ring-2 focus-visible:ring-indigo-700 ${
            categoria === 'trabajos'
              ? 'bg-indigo-600 text-white shadow-sm'
              : 'border border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
          }`}
        >
          💼 Trabajos ({ofertasTrabajo.length})
        </button>
        <button
          type="button"
          onClick={() => onChangeCategoria('mayor')}
          className={`min-h-[44px] shrink-0 rounded-full px-3.5 py-2 text-xs font-extrabold transition focus-visible:ring-2 focus-visible:ring-rose-700 ${
            categoria === 'mayor'
              ? 'bg-rose-600 text-white shadow-sm'
              : 'border border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
          }`}
        >
          👵 Cuidado Mayor
        </button>
        <button
          type="button"
          onClick={() => onChangeCategoria('manos')}
          className={`min-h-[44px] shrink-0 rounded-full px-3.5 py-2 text-xs font-extrabold transition focus-visible:ring-2 focus-visible:ring-blue-700 ${
            categoria === 'manos'
              ? 'bg-blue-600 text-white shadow-sm'
              : 'border border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
          }`}
        >
          🛠️ Manos del Barrio
        </button>
        <button
          type="button"
          onClick={onOpenAlerta}
          className="min-h-[44px] shrink-0 rounded-full bg-rose-600 px-3.5 py-2 text-xs font-extrabold text-white shadow-sm hover:bg-rose-700 focus-visible:ring-2 focus-visible:ring-rose-800"
        >
          🚨 Alerta Urgente
        </button>
      </div>

      {/* Skeleton loader */}
      {cargandoInicial && (
        <div className="space-y-3">
          {[1, 2].map((i) => (
            <div key={i} className="animate-pulse overflow-hidden rounded-2xl border border-slate-200 bg-white">
              <div className="aspect-video w-full bg-slate-200" />
              <div className="space-y-2 p-4">
                <div className="h-4 w-2/3 rounded bg-slate-200" />
                <div className="h-3 w-full rounded bg-slate-100" />
                <div className="h-10 w-full rounded-xl bg-slate-200" />
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Feed según píldora seleccionada */}
      {!cargandoInicial && categoria === 'comida' && (
        <div className="space-y-3.5">
          {ofertasAlimentos.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-slate-300 bg-slate-50 p-5 text-center text-xs text-slate-600">
              No hay ofertas de comida dentro de {radioMetros} m. Amplía el radio a 1 km o publica
              una oferta desde la pestaña <strong>Publicar</strong>.
            </div>
          ) : (
            ofertasAlimentos.map((oferta) => (
              <TarjetaAlimento
                key={oferta.id}
                oferta={oferta}
                onSolicitar={onSolicitarAlimento}
                requestingId={requestingAlimId}
              />
            ))
          )}
        </div>
      )}

      {!cargandoInicial && categoria === 'trabajos' && (
        <div className="space-y-3.5">
          {ofertasTrabajo.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-slate-300 bg-slate-50 p-5 text-center text-xs text-slate-600">
              No hay trabajos publicados dentro de {radioMetros} m. Amplía el radio a 1 km o
              publica una oportunidad en la pestaña <strong>Publicar</strong>.
            </div>
          ) : (
            ofertasTrabajo.map((trab) => (
              <TarjetaTrabajo
                key={trab.id}
                trabajo={trab}
                usuarioActual={usuarioActual}
                onPostular={onPostularTrabajo}
                onVerHistorial={onVerHistorial}
                busy={postulatingTrabId === trab.id}
              />
            ))
          )}
        </div>
      )}

      {!cargandoInicial && categoria === 'mayor' && (
        <div className="space-y-2.5">
          {adultosMayores.map((am) => (
            <div
              key={am.id}
              className="rounded-2xl border border-rose-200 bg-white p-4 shadow-sm"
            >
              <div className="flex items-start justify-between gap-2">
                <div>
                  <p className="text-sm font-extrabold text-slate-900">
                    {am.nombre} ({am.edad} años)
                  </p>
                  <p className="text-xs text-slate-600">{am.condicion_movilidad}</p>
                </div>
                <span className="shrink-0 rounded-full bg-rose-100 px-2.5 py-0.5 text-xs font-extrabold text-rose-800">
                  {am.dias_sin_contacto}d sin contacto
                </span>
              </div>
              <p className="mt-2 flex items-center gap-1 text-xs font-medium text-slate-600">
                <MapPin className="h-3.5 w-3.5 text-rose-600" />
                {am.direccion_ref} · {am.necesidad_habitual}
              </p>
              <button
                type="button"
                onClick={() => onOfrecerApoyoMayor(am)}
                className="mt-3 flex min-h-[44px] w-full items-center justify-center gap-1.5 rounded-xl bg-rose-600 px-3 py-2 text-xs font-extrabold text-white hover:bg-rose-700"
              >
                <HeartHandshake className="h-4 w-4" />
                Ofrecer Acompañamiento o Compras
              </button>
            </div>
          ))}
        </div>
      )}

      {!cargandoInicial && categoria === 'manos' && (
        <div className="space-y-2.5">
          {voluntarios.map((vol) => (
            <div
              key={vol.id}
              className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm"
            >
              <div className="flex items-start justify-between gap-2">
                <div>
                  <p className="text-sm font-extrabold text-slate-900">{vol.nombre}</p>
                  <p className="text-xs text-slate-600">{vol.rol}</p>
                </div>
                <span className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2 py-0.5 text-xs font-extrabold text-slate-800">
                  <Star className="h-3.5 w-3.5 fill-amber-400 text-amber-400" />
                  {Number(vol.calificacion || 4.9).toFixed(1)}
                </span>
              </div>
              <p className="mt-1.5 text-xs text-slate-600">
                Recursos: {(vol.recursos || []).slice(0, 3).join(', ')}
              </p>
              <div className="mt-3 flex items-center justify-between gap-2 text-xs font-semibold text-blue-700">
                <span>
                  {vol.sector} · {vol.disponibilidad}
                </span>
                {vol.usuario_id && onVerHistorial && (
                  <button
                    type="button"
                    onClick={() => onVerHistorial(vol.usuario_id)}
                    className="inline-flex shrink-0 items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-[11px] font-extrabold text-slate-800 hover:bg-slate-100"
                  >
                    <History className="h-3.5 w-3.5 text-indigo-600" />
                    Historial
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
