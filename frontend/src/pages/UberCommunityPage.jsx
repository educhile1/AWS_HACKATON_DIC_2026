import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  AlertTriangle,
  Bell,
  ChevronDown,
  ChevronUp,
  Compass,
  Cpu,
  Crosshair,
  Eye,
  HeartHandshake,
  MapPin,
  Navigation,
  PlusCircle,
  Search,
  Send,
  Star,
  User,
  UserCheck,
  Wrench,
} from 'lucide-react'
import FormularioAlimento from '../components/uber/FormularioAlimento'
import MapaPantallaCompleta from '../components/uber/MapaPantallaCompleta'
import ModalAlertaUrgente from '../components/uber/ModalAlertaUrgente'
import OnboardingModal from '../components/uber/OnboardingModal'
import TarjetaAlimento from '../components/uber/TarjetaAlimento'
import TarjetaSeguimientoVivo from '../components/uber/TarjetaSeguimientoVivo'

const RADIOS = [300, 500, 1000]

const CALLES_LOCALES = [
  { label: 'Avenida Italia #1310, Providencia', lat: -33.4474, lng: -70.6253 },
  { label: 'Pasaje Los Aromos #42, Providencia', lat: -33.4458, lng: -70.6244 },
  { label: 'Calle Las Acacias #118, Providencia', lat: -33.4483, lng: -70.6242 },
  { label: 'Pasaje El Roble #15, Providencia', lat: -33.4446, lng: -70.6268 },
  { label: 'Avenida Central #205, Providencia', lat: -33.443, lng: -70.6231 },
]

export default function UberCommunityPage({
  comunidad,
  ofertasAlimentos = [],
  usuarioActual,
  onCambiarUsuario,
  onGuardarPerfil,
  puntoBusqueda,
  onSelectPunto,
  radioMetros,
  onChangeRadio,
  onPublicarAlimento,
  onSolicitarAlimento,
  onCrearRequerimiento,
  onResponderMatch,
  onFinalizarYCalificar,
  onCrearEmergencia,
  onResolverEmergencia,
  easyRead,
  onToggleEasyRead,
  wsConnected,
  loading,
  notice,
  error,
}) {
  const [activeTab, setActiveTab] = useState('explorar')
  const [categoria, setCategoria] = useState('comida')
  const [publishMode, setPublishMode] = useState('alimento')
  const [sheetSize, setSheetSize] = useState('mid')
  const [showOnboarding, setShowOnboarding] = useState(false)
  const [showAlertaModal, setShowAlertaModal] = useState(false)
  const [requestingAlimId, setRequestingAlimId] = useState(null)
  const [busyMatchId, setBusyMatchId] = useState(null)

  // GPS + Buscador de calles
  const [busquedaCalle, setBusquedaCalle] = useState('')
  const [buscandoCalle, setBuscandoCalle] = useState(false)
  const [gpsStatus, setGpsStatus] = useState(null)

  // Formulario solicitud cuidado/oficio
  const [reqPilar, setReqPilar] = useState('Cuidado Mayor')
  const [reqDesc, setReqDesc] = useState('')

  const usuarios = comunidad?.usuarios || []
  const adultosMayores = comunidad?.adultos_mayores || []
  const voluntarios = comunidad?.voluntarios || []
  const solicitudes = comunidad?.solicitudes_activas || []
  const matches = comunidad?.matches || []
  const emergencias = comunidad?.emergencias_activas || []
  const notificaciones = comunidad?.notificaciones || []

  const emergenciasActivas = useMemo(
    () => emergencias.filter((e) => e.estado === 'activa'),
    [emergencias]
  )

  const matchesEnCurso = useMemo(
    () => matches.filter((m) => ['pendiente_aceptacion', 'aceptado', 'finalizado'].includes(m.estado)),
    [matches]
  )

  const matchDestacado = useMemo(
    () =>
      matches.find((m) => m.estado === 'aceptado') ||
      matches.find((m) => m.estado === 'pendiente_aceptacion') ||
      null,
    [matches]
  )

  const notifsUsuario = useMemo(() => {
    if (!usuarioActual) return notificaciones.slice(0, 5)
    const propias = notificaciones.filter((n) => n.usuario_id === usuarioActual.id)
    return (propias.length > 0 ? propias : notificaciones).slice(0, 5)
  }, [notificaciones, usuarioActual])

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

    // Primero buscar coincidencia local instantánea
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

  const handleSolicitarClick = async (oferta) => {
    setRequestingAlimId(oferta.id)
    try {
      await onSolicitarAlimento(oferta)
      setActiveTab('en_curso')
      setSheetSize('mid')
    } finally {
      setRequestingAlimId(null)
    }
  }

  const handleResponder = async (matchId, decision) => {
    setBusyMatchId(matchId)
    try {
      await onResponderMatch(matchId, decision)
    } finally {
      setBusyMatchId(null)
    }
  }

  const handleCalificar = async (payload) => {
    setBusyMatchId(payload.match_id)
    try {
      await onFinalizarYCalificar(payload)
    } finally {
      setBusyMatchId(null)
    }
  }

  const handleCrearReqSimple = async (e) => {
    e.preventDefault()
    if (!reqDesc.trim()) return
    await onCrearRequerimiento({
      pilar: reqPilar,
      solicitante: usuarioActual?.nombre || 'Vecino/a del barrio',
      descripcion: reqDesc.trim(),
      direccion_ref: puntoBusqueda?.direccion || usuarioActual?.direccion_ref || 'Barrio',
      lat: puntoBusqueda.lat,
      lng: puntoBusqueda.lng,
      urgencia: 'media',
      radio_metros: radioMetros,
    })
    setReqDesc('')
    setActiveTab('explorar')
    setCategoria(reqPilar === 'Cuidado Mayor' ? 'mayor' : 'manos')
  }

  const cycleSheet = () => {
    setSheetSize((prev) => (prev === 'collapsed' ? 'mid' : prev === 'mid' ? 'full' : 'collapsed'))
  }

  const renderPanelContent = () => {
    if (activeTab === 'publicar') {
      return (
        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-2 rounded-2xl bg-slate-100 p-1">
            <button
              type="button"
              onClick={() => setPublishMode('alimento')}
              className={`min-h-[42px] rounded-xl text-xs font-extrabold transition ${
                publishMode === 'alimento' ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-600'
              }`}
            >
              🍲 Ofrecer Comida
            </button>
            <button
              type="button"
              onClick={() => setPublishMode('apoyo')}
              className={`min-h-[42px] rounded-xl text-xs font-extrabold transition ${
                publishMode === 'apoyo' ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-600'
              }`}
            >
              🛠️ Pedir Ayuda / Oficio
            </button>
          </div>

          {publishMode === 'alimento' ? (
            <FormularioAlimento
              usuarioActual={usuarioActual}
              puntoBusqueda={puntoBusqueda}
              onPublicarAlimento={async (fd) => {
                await onPublicarAlimento(fd)
                setActiveTab('explorar')
                setCategoria('comida')
              }}
              loading={loading}
            />
          ) : (
            <form
              onSubmit={handleCrearReqSimple}
              className="space-y-3 rounded-2xl border border-slate-200 bg-white p-4"
            >
              <h3 className="text-sm font-extrabold text-slate-900">
                Solicitar Acompañamiento u Oficio
              </h3>
              <div>
                <label className="mb-1 block text-xs font-bold text-slate-700">Categoría</label>
                <select
                  value={reqPilar}
                  onChange={(e) => setReqPilar(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2.5 text-xs font-bold"
                >
                  <option value="Cuidado Mayor">👵 Cuidado Mayor (compras / farmacia / visita)</option>
                  <option value="Manos del Barrio">🛠️ Manos del Barrio (oficios / herramientas)</option>
                </select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-bold text-slate-700">
                  ¿Qué necesitas en {puntoBusqueda?.direccion}?
                </label>
                <textarea
                  rows={3}
                  required
                  value={reqDesc}
                  onChange={(e) => setReqDesc(e.target.value)}
                  placeholder="Ej: Necesito ayuda con una llave que gotea o retiro en farmacia..."
                  className="w-full rounded-xl border border-slate-300 p-3 text-sm"
                />
              </div>
              <button
                type="submit"
                disabled={loading || !reqDesc.trim()}
                className="flex min-h-[48px] w-full items-center justify-center gap-2 rounded-2xl bg-slate-900 px-4 py-3 text-sm font-extrabold text-white hover:bg-slate-800 disabled:opacity-50"
              >
                <Send className="h-4 w-4" />
                Publicar Solicitud en el Mapa
              </button>
            </form>
          )}
        </div>
      )
    }

    if (activeTab === 'en_curso') {
      return (
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-extrabold text-slate-900">
              Seguimiento en Vivo y Calificaciones
            </h3>
            <span className="rounded-full bg-slate-900 px-2.5 py-0.5 text-[11px] font-bold text-white">
              {matchesEnCurso.length}
            </span>
          </div>

          {matchesEnCurso.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-slate-300 bg-slate-50 p-6 text-center text-xs text-slate-500">
              Aún no tienes solicitudes en curso. Solicita comida o un apoyo vecinal desde{' '}
              <strong>Explorar</strong> para ver el seguimiento en vivo estilo Uber.
            </div>
          ) : (
            matchesEnCurso.map((m) => (
              <TarjetaSeguimientoVivo
                key={m.id}
                match={m}
                usuarioActual={usuarioActual}
                usuarios={usuarios}
                voluntarios={voluntarios}
                onResponderMatch={handleResponder}
                onFinalizarYCalificar={handleCalificar}
                busyMatchId={busyMatchId}
              />
            ))
          )}
        </div>
      )
    }

    if (activeTab === 'perfil') {
      return (
        <div className="space-y-4">
          {usuarioActual && (
            <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-3">
                  <div
                    className="flex h-12 w-12 items-center justify-center rounded-full text-base font-extrabold text-white"
                    style={{ backgroundColor: usuarioActual.avatar_color || '#0f172a' }}
                  >
                    {usuarioActual.nombre.charAt(0)}
                  </div>
                  <div>
                    <h3 className="text-base font-extrabold text-slate-900">
                      {usuarioActual.nombre}
                    </h3>
                    <p className="text-xs text-slate-500">{usuarioActual.email}</p>
                  </div>
                </div>
                <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2.5 py-1 text-xs font-extrabold text-amber-900">
                  <Star className="h-3.5 w-3.5 fill-amber-500 text-amber-500" />
                  {Number(usuarioActual.rating || 5).toFixed(1)}
                </span>
              </div>

              <p className="mt-2.5 text-xs text-slate-600">{usuarioActual.descripcion}</p>

              <div className="mt-3 space-y-2 text-xs">
                <div>
                  <span className="font-bold text-rose-700">Necesita apoyo en: </span>
                  <span className="text-slate-700">
                    {usuarioActual.necesidades?.length
                      ? usuarioActual.necesidades.join(', ')
                      : 'Sin necesidades marcadas'}
                  </span>
                </div>
                <div>
                  <span className="font-bold text-emerald-700">Puede ayudar en: </span>
                  <span className="text-slate-700">
                    {usuarioActual.capacidades?.length
                      ? usuarioActual.capacidades.join(', ')
                      : 'Solo receptor por ahora'}
                  </span>
                </div>
              </div>

              <button
                type="button"
                onClick={() => setShowOnboarding(true)}
                className="mt-3.5 flex min-h-[44px] w-full items-center justify-center gap-2 rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-xs font-extrabold text-slate-800 hover:bg-slate-100"
              >
                <UserCheck className="h-4 w-4" />
                Editar Perfil Dual o Crear Nuevo Vecino
              </button>
            </div>
          )}

          {/* Selector rápido de cambio de rol para la demo */}
          <div className="rounded-2xl border border-slate-200 bg-white p-4">
            <p className="mb-2 text-xs font-extrabold uppercase tracking-wide text-slate-500">
              Cambiar Usuario Activo (Demo Rápida)
            </p>
            <div className="space-y-1.5">
              {usuarios.map((u) => {
                const selected = usuarioActual?.id === u.id
                return (
                  <button
                    key={u.id}
                    type="button"
                    onClick={() => onCambiarUsuario(u)}
                    className={`flex min-h-[44px] w-full items-center justify-between rounded-xl border px-3 py-2 text-left text-xs transition ${
                      selected
                        ? 'border-slate-900 bg-slate-900 text-white'
                        : 'border-slate-200 bg-slate-50 text-slate-800 hover:bg-slate-100'
                    }`}
                  >
                    <div className="min-w-0 pr-2">
                      <p className="truncate font-extrabold">{u.nombre}</p>
                      <p
                        className={`truncate text-[11px] ${
                          selected ? 'text-slate-300' : 'text-slate-500'
                        }`}
                      >
                        {u.capacidades?.length ? u.capacidades[0] : u.necesidades?.[0] || 'Vecino'}
                      </p>
                    </div>
                    <span className="shrink-0 font-bold">★ {Number(u.rating || 5).toFixed(1)}</span>
                  </button>
                )
              })}
            </div>
          </div>

          {/* Notificaciones inteligentes por proximidad */}
          <div className="rounded-2xl border border-emerald-200 bg-emerald-50/50 p-4">
            <div className="mb-2 flex items-center gap-1.5 text-xs font-extrabold text-emerald-900">
              <Bell className="h-4 w-4" />
              Notificaciones Inteligentes Cercanas ({notifsUsuario.length})
            </div>
            {notifsUsuario.length === 0 ? (
              <p className="text-xs text-slate-600">
                Publica una oferta de comida para generar notificaciones automáticas por proximidad
                (Haversine + SageMaker + Bedrock).
              </p>
            ) : (
              <div className="space-y-2">
                {notifsUsuario.map((n) => (
                  <div key={n.id} className="rounded-xl bg-white p-2.5 text-xs shadow-sm">
                    <p className="font-extrabold text-emerald-800">{n.titulo}</p>
                    <p className="mt-0.5 text-slate-600">{n.mensaje}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )
    }

    // Tab EXPLORAR
    return (
      <div className="space-y-3.5">
        {/* Buscador de calle + Mi GPS */}
        <form onSubmit={handleBuscarCalle} className="flex items-center gap-1.5">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              value={busquedaCalle}
              onChange={(e) => setBusquedaCalle(e.target.value)}
              placeholder="Buscar calle o dirección..."
              className="min-h-[40px] w-full rounded-xl border border-slate-200 bg-slate-50 pl-8 pr-3 text-xs font-medium text-slate-800 focus:border-slate-900 focus:bg-white focus:outline-none"
            />
          </div>
          <button
            type="submit"
            disabled={buscandoCalle || !busquedaCalle.trim()}
            className="min-h-[40px] rounded-xl bg-slate-900 px-3 text-xs font-extrabold text-white hover:bg-slate-800 disabled:opacity-50"
          >
            {buscandoCalle ? '...' : 'Ir'}
          </button>
          <button
            type="button"
            onClick={handleUsarGPS}
            title="Usar mi ubicación GPS"
            className="inline-flex min-h-[40px] items-center gap-1 rounded-xl border border-sky-200 bg-sky-50 px-2.5 text-xs font-extrabold text-sky-900 hover:bg-sky-100"
          >
            <Crosshair className="h-3.5 w-3.5 text-sky-600" />
            <span className="hidden sm:inline">GPS</span>
          </button>
        </form>

        {gpsStatus && (
          <p className="rounded-lg bg-sky-50 px-2.5 py-1 text-[11px] font-semibold text-sky-800">
            {gpsStatus}
          </p>
        )}

        {/* Píldoras de 1 toque */}
        <div className="flex gap-2 overflow-x-auto pb-1">
          <button
            type="button"
            onClick={() => setCategoria('comida')}
            className={`min-h-[42px] shrink-0 rounded-full px-3.5 py-2 text-xs font-extrabold transition ${
              categoria === 'comida'
                ? 'bg-slate-900 text-white shadow-sm'
                : 'border border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
            }`}
          >
            🍲 Comida
          </button>
          <button
            type="button"
            onClick={() => setCategoria('mayor')}
            className={`min-h-[42px] shrink-0 rounded-full px-3.5 py-2 text-xs font-extrabold transition ${
              categoria === 'mayor'
                ? 'bg-rose-600 text-white shadow-sm'
                : 'border border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
            }`}
          >
            👵 Cuidado Mayor
          </button>
          <button
            type="button"
            onClick={() => setCategoria('manos')}
            className={`min-h-[42px] shrink-0 rounded-full px-3.5 py-2 text-xs font-extrabold transition ${
              categoria === 'manos'
                ? 'bg-blue-600 text-white shadow-sm'
                : 'border border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
            }`}
          >
            🛠️ Manos del Barrio
          </button>
          <button
            type="button"
            onClick={() => setShowAlertaModal(true)}
            className="min-h-[42px] shrink-0 rounded-full bg-rose-600 px-3.5 py-2 text-xs font-extrabold text-white shadow-sm hover:bg-rose-700"
          >
            🚨 Alerta Urgente
          </button>
        </div>

        {/* Feed según píldora seleccionada */}
        {categoria === 'comida' && (
          <div className="space-y-3.5">
            {ofertasAlimentos.length === 0 ? (
              <div className="rounded-2xl border border-dashed border-slate-300 bg-slate-50 p-5 text-center text-xs text-slate-500">
                No hay ofertas de comida dentro de {radioMetros} m. Amplía el radio a 1000 m o
                publica un alimento.
              </div>
            ) : (
              ofertasAlimentos.map((oferta) => (
                <TarjetaAlimento
                  key={oferta.id}
                  oferta={oferta}
                  onSolicitar={handleSolicitarClick}
                  requestingId={requestingAlimId}
                />
              ))
            )}
          </div>
        )}

        {categoria === 'mayor' && (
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
                  <span className="shrink-0 rounded-full bg-rose-100 px-2.5 py-0.5 text-[11px] font-extrabold text-rose-800">
                    {am.dias_sin_contacto}d sin contacto
                  </span>
                </div>
                <p className="mt-2 flex items-center gap-1 text-xs font-medium text-slate-500">
                  <MapPin className="h-3.5 w-3.5 text-rose-500" />
                  {am.direccion_ref} · {am.necesidad_habitual}
                </p>
                <button
                  type="button"
                  onClick={() => {
                    onSelectPunto({ lat: am.lat, lng: am.lng, direccion: am.direccion_ref })
                    setActiveTab('publicar')
                    setPublishMode('apoyo')
                    setReqPilar('Cuidado Mayor')
                  }}
                  className="mt-3 flex min-h-[44px] w-full items-center justify-center gap-1.5 rounded-xl bg-rose-600 px-3 py-2 text-xs font-extrabold text-white hover:bg-rose-700"
                >
                  <HeartHandshake className="h-4 w-4" />
                  Ofrecer Acompañamiento o Compras
                </button>
              </div>
            ))}
          </div>
        )}

        {categoria === 'manos' && (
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
                <p className="mt-1.5 text-xs text-slate-500">
                  Recursos: {(vol.recursos || []).slice(0, 3).join(', ')}
                </p>
                <div className="mt-3 flex items-center justify-between text-xs font-semibold text-blue-700">
                  <span>{vol.sector}</span>
                  <span>{vol.disponibilidad}</span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    )
  }

  return (
    <div className={`relative h-screen w-screen overflow-hidden bg-slate-200 ${easyRead ? 'easy-read' : ''}`}>
      {/* MAPA A PANTALLA COMPLETA */}
      <div className="absolute inset-0 z-0">
        <MapaPantallaCompleta
          centro={puntoBusqueda}
          radioMetros={radioMetros}
          categoria={categoria}
          ofertasAlimentos={ofertasAlimentos}
          adultosMayores={adultosMayores}
          voluntarios={voluntarios}
          solicitudes={solicitudes}
          emergencias={emergencias}
          matchesActivos={matches}
          onSelectPunto={onSelectPunto}
        />
      </div>

      {/* BARRA SUPERIOR FLOTANTE */}
      <header className="pointer-events-none absolute inset-x-0 top-0 z-20 p-3 sm:p-4">
        <div className="pointer-events-auto mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-2 rounded-2xl border border-white/70 bg-white/95 px-3.5 py-2.5 shadow-lg backdrop-blur-md">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-slate-900 text-white">
              <HeartHandshake className="h-5 w-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-sm font-extrabold tracking-tight text-slate-900 sm:text-base">
                  NexoVecinal AI
                </h1>
                {wsConnected && (
                  <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-extrabold text-emerald-800">
                    <span className="h-1.5 w-1.5 rounded-full bg-emerald-600" />
                    En vivo
                  </span>
                )}
              </div>
              <p className="hidden text-[11px] text-slate-500 sm:block">
                {usuarioActual ? `Hola, ${usuarioActual.nombre}` : 'Villa Esperanza Norte'} ·{' '}
                {puntoBusqueda.direccion}
              </p>
            </div>
          </div>

          {/* Selector de radio */}
          <div className="flex items-center gap-1 rounded-xl bg-slate-100 p-1">
            {RADIOS.map((r) => (
              <button
                key={r}
                type="button"
                onClick={() => onChangeRadio(r)}
                className={`rounded-lg px-2.5 py-1 text-[11px] font-extrabold transition ${
                  radioMetros === r ? 'bg-slate-900 text-white' : 'text-slate-600 hover:bg-white'
                }`}
              >
                {r >= 1000 ? '1 km' : `${r} m`}
              </button>
            ))}
          </div>

          {/* Acciones rápidas derecha */}
          <div className="flex flex-wrap items-center gap-1.5">
            <button
              type="button"
              onClick={onToggleEasyRead}
              className={`inline-flex min-h-[36px] items-center gap-1 rounded-xl border px-2.5 py-1.5 text-xs font-extrabold transition ${
                easyRead
                  ? 'border-amber-600 bg-amber-500 text-slate-950'
                  : 'border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
              }`}
            >
              <Eye className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">Letra Grande</span>
            </button>

            <button
              type="button"
              onClick={() => setShowAlertaModal(true)}
              className="inline-flex min-h-[36px] items-center gap-1 rounded-xl bg-rose-600 px-3 py-1.5 text-xs font-extrabold text-white shadow-sm hover:bg-rose-700"
            >
              <AlertTriangle className="h-3.5 w-3.5" />
              <span>Alertar</span>
            </button>

            <Link
              to="/arquitecto"
              className="inline-flex min-h-[36px] items-center gap-1.5 rounded-xl border border-sky-200 bg-sky-50 px-3 py-1.5 text-xs font-extrabold text-sky-900 hover:bg-sky-100"
            >
              <Cpu className="h-3.5 w-3.5 text-sky-600" />
              <span className="hidden md:inline">Vista Arquitecto AWS</span>
              <span className="md:hidden">AWS</span>
            </Link>
          </div>
        </div>

        {/* Banner crítico si hay emergencias activas */}
        {emergenciasActivas.length > 0 && (
          <div className="pointer-events-auto mx-auto mt-2 max-w-7xl rounded-2xl border-2 border-rose-500 bg-rose-600/95 px-4 py-2.5 text-white shadow-xl backdrop-blur-md">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="min-w-0 flex-1">
                <p className="text-xs font-extrabold uppercase tracking-wide">
                  🚨 Alerta Vecinal Activa ({emergenciasActivas[0].etiqueta}) —{' '}
                  {emergenciasActivas[0].direccion_ref}
                </p>
                <p className="truncate text-xs text-rose-50">
                  {emergenciasActivas[0].protocolo?.resumen || emergenciasActivas[0].descripcion}
                </p>
              </div>
              <button
                type="button"
                onClick={() => onResolverEmergencia(emergenciasActivas[0].id)}
                className="shrink-0 rounded-xl bg-white px-3 py-1 text-[11px] font-extrabold text-rose-700 hover:bg-rose-50"
              >
                Controlada
              </button>
            </div>
          </div>
        )}

        {(notice || error) && (
          <div
            className={`pointer-events-auto mx-auto mt-2 max-w-md rounded-xl px-3.5 py-2 text-center text-xs font-bold shadow-lg ${
              error ? 'bg-rose-600 text-white' : 'bg-slate-900 text-white'
            }`}
          >
            {error || notice}
          </div>
        )}
      </header>

      {/* MINI-TARJETA FLOTANTE DE SEGUIMIENTO EN VIVO SOBRE EL MAPA */}
      {matchDestacado && activeTab !== 'en_curso' && (
        <div className="pointer-events-auto absolute bottom-36 right-3 z-20 max-w-xs rounded-2xl border border-emerald-400 bg-white/95 p-3 shadow-2xl backdrop-blur-md md:bottom-6 md:right-6">
          <div className="flex items-center justify-between gap-3">
            <div className="min-w-0">
              <p className="text-[10px] font-extrabold uppercase tracking-wider text-emerald-700">
                {matchDestacado.estado === 'aceptado'
                  ? '● Tu vecino está en camino'
                  : '⏳ Esperando aceptación'}
              </p>
              <p className="truncate text-xs font-extrabold text-slate-900">
                {matchDestacado.voluntario_nombre} · a {matchDestacado.distancia_metros} m
              </p>
              <p className="truncate text-[11px] text-slate-600">{matchDestacado.titulo}</p>
            </div>
            <button
              type="button"
              onClick={() => {
                setActiveTab('en_curso')
                if (sheetSize === 'collapsed') setSheetSize('mid')
              }}
              className="shrink-0 rounded-xl bg-slate-900 px-3 py-2 text-[11px] font-extrabold text-white hover:bg-emerald-600"
            >
              Ver ruta
            </button>
          </div>
        </div>
      )}

      {/* PANEL LATERAL FLOTANTE EN DESKTOP (>= 768px) */}
      <aside className="pointer-events-auto absolute bottom-5 left-5 top-24 z-10 hidden w-[420px] flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white/95 shadow-2xl backdrop-blur-md md:flex">
        <div className="grid grid-cols-4 border-b border-slate-200 bg-slate-50 p-1.5">
          {[
            { id: 'explorar', label: 'Explorar', Icon: Compass },
            { id: 'publicar', label: 'Publicar', Icon: PlusCircle },
            { id: 'en_curso', label: 'En Curso', Icon: Navigation },
            { id: 'perfil', label: 'Perfil', Icon: User },
          ].map(({ id, label, Icon }) => (
            <button
              key={id}
              type="button"
              onClick={() => setActiveTab(id)}
              className={`flex items-center justify-center gap-1.5 rounded-xl py-2.5 text-xs font-extrabold transition ${
                activeTab === id
                  ? 'bg-slate-900 text-white shadow-sm'
                  : 'text-slate-600 hover:bg-white'
              }`}
            >
              <Icon className="h-3.5 w-3.5" />
              {label}
            </button>
          ))}
        </div>

        <div className="flex-1 overflow-y-auto p-4">{renderPanelContent()}</div>
      </aside>

      {/* BOTTOM SHEET DESLIZABLE EN MÓVIL (< 768px) */}
      <div
        className={`pointer-events-auto absolute inset-x-0 bottom-16 z-10 flex flex-col rounded-t-3xl border-t border-slate-200 bg-white shadow-2xl transition-all duration-300 md:hidden ${
          sheetSize === 'collapsed' ? 'h-16' : sheetSize === 'mid' ? 'h-[48vh]' : 'h-[76vh]'
        }`}
      >
        <button
          type="button"
          onClick={cycleSheet}
          className="flex w-full flex-col items-center justify-center py-2"
          aria-label="Cambiar altura del panel"
        >
          <span className="h-1.5 w-12 rounded-full bg-slate-300" />
          <span className="mt-1 flex items-center gap-1 text-[11px] font-bold text-slate-500">
            {sheetSize === 'collapsed' ? (
              <>
                <ChevronUp className="h-3.5 w-3.5" /> Deslizar para ver barrio
              </>
            ) : (
              <>
                <ChevronDown className="h-3.5 w-3.5" /> Ajustar vista mapa
              </>
            )}
          </span>
        </button>

        {sheetSize !== 'collapsed' && (
          <div className="flex-1 overflow-y-auto px-4 pb-4">{renderPanelContent()}</div>
        )}
      </div>

      {/* BARRA NAVEGACIÓN INFERIOR FIJA EN MÓVIL */}
      <nav className="pointer-events-auto absolute inset-x-0 bottom-0 z-20 grid h-16 grid-cols-4 border-t border-slate-200 bg-white md:hidden">
        {[
          { id: 'explorar', label: 'Explorar', Icon: Compass },
          { id: 'publicar', label: 'Publicar', Icon: PlusCircle },
          { id: 'en_curso', label: 'En Curso', Icon: Wrench },
          { id: 'perfil', label: 'Mi Perfil', Icon: User },
        ].map(({ id, label, Icon }) => (
          <button
            key={id}
            type="button"
            onClick={() => {
              setActiveTab(id)
              if (sheetSize === 'collapsed') setSheetSize('mid')
            }}
            className={`flex min-h-[48px] flex-col items-center justify-center gap-0.5 text-[11px] font-extrabold ${
              activeTab === id ? 'text-slate-900' : 'text-slate-400'
            }`}
          >
            <Icon className="h-5 w-5" />
            <span>{label}</span>
          </button>
        ))}
      </nav>

      {/* Modales */}
      <OnboardingModal
        open={showOnboarding}
        usuarioInicial={usuarioActual}
        puntoMapa={puntoBusqueda}
        onClose={() => setShowOnboarding(false)}
        onGuardarPerfil={async (datos) => {
          await onGuardarPerfil(datos)
          setShowOnboarding(false)
        }}
        onEntrarDemo={() => setShowOnboarding(false)}
        loading={loading}
      />

      <ModalAlertaUrgente
        open={showAlertaModal}
        puntoBusqueda={puntoBusqueda}
        usuarioActual={usuarioActual}
        onClose={() => setShowAlertaModal(false)}
        onEnviarAlerta={onCrearEmergencia}
        loading={loading}
      />
    </div>
  )
}
