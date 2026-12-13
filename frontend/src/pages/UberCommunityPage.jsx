import { useEffect, useMemo, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  AlertTriangle,
  ChevronDown,
  ChevronRight,
  ChevronUp,
  Cpu,
  Eye,
  LogOut,
  Volume2,
} from 'lucide-react'
import { BrandMark } from '../components/BrandLogo'
import AlertaEntranteModal from '../components/uber/AlertaEntranteModal'
import BottomSheetMovil from '../components/uber/BottomSheetMovil'
import MapaPantallaCompleta from '../components/uber/MapaPantallaCompleta'
import ModalAlertaUrgente from '../components/uber/ModalAlertaUrgente'
import ModalHistorialUsuario from '../components/uber/ModalHistorialUsuario'
import OnboardingModal from '../components/uber/OnboardingModal'
import PanelDesktop from '../components/uber/PanelDesktop'
import EnCursoTab from '../components/uber/tabs/EnCursoTab'
import ExplorarTab from '../components/uber/tabs/ExplorarTab'
import PerfilTab from '../components/uber/tabs/PerfilTab'
import PublicarTab from '../components/uber/tabs/PublicarTab'
import { leerEnVozAlta } from '../utils/voz'

const RADIOS = [300, 500, 1000]

function distanciaMetrosExacta(lat1, lng1, lat2, lng2) {
  if (lat1 == null || lng1 == null || lat2 == null || lng2 == null) return null
  const R = 6371000
  const toRad = (deg) => (deg * Math.PI) / 180
  const dLat = toRad(Number(lat2) - Number(lat1))
  const dLng = toRad(Number(lng2) - Number(lng1))
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(toRad(Number(lat1))) * Math.cos(toRad(Number(lat2))) * Math.sin(dLng / 2) ** 2
  const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a))
  return R * c
}

export default function UberCommunityPage({
  comunidad,
  ofertasAlimentos = [],
  ofertasTrabajo = [],
  usuarioActual,
  onCambiarUsuario,
  onGuardarPerfil,
  onGuardarPreferenciasNotif,
  onMarcarNotifsLeidas,
  onLogout,
  puntoBusqueda,
  onSelectPunto,
  radioMetros,
  onChangeRadio,
  onPublicarAlimento,
  onSolicitarAlimento,
  onPublicarTrabajo,
  onPostularTrabajo,
  onCrearRequerimiento,
  onResponderMatch,
  onEnviarMensajeMatch,
  onFinalizarYCalificar,
  onCrearEmergencia,
  onConfirmarControlEmergencia,
  onEstoyASalvo,
  onResolverEmergencia,
  onReiniciarDemo,
  alertaEntrante,
  onCerrarAlertaEntrante,
  onSonidoAlertaActivado,
  easyRead,
  onToggleEasyRead,
  wsConnected,
  cargandoInicial,
  backendOnline,
  onReintentar,
  loading,
  notice,
  error,
}) {
  const [activeTab, setActiveTab] = useState('explorar')
  const [categoria, setCategoria] = useState('comida')
  const [publishMode, setPublishMode] = useState('alimento')
  const [reqPilar, setReqPilar] = useState('Cuidado Mayor')
  const [sheetSize, setSheetSize] = useState('mid')
  const [showOnboarding, setShowOnboarding] = useState(false)
  const [showAlertaModal, setShowAlertaModal] = useState(false)
  const [alertaMinimizada, setAlertaMinimizada] = useState(
    () => typeof window !== 'undefined' && window.innerWidth < 768
  )
  const [emergenciaIdx, setEmergenciaIdx] = useState(0)
  const [historialUsuarioId, setHistorialUsuarioId] = useState(null)
  const [headerHeight, setHeaderHeight] = useState(96)
  const headerRef = useRef(null)

  useEffect(() => {
    const el = headerRef.current
    if (!el) return undefined
    const actualizar = () => {
      const h = Math.ceil(el.getBoundingClientRect().height)
      if (h > 0) setHeaderHeight(h)
    }
    actualizar()
    if (typeof ResizeObserver === 'undefined') return undefined
    const observer = new ResizeObserver(actualizar)
    observer.observe(el)
    return () => observer.disconnect()
  }, [])
  const [requestingAlimId, setRequestingAlimId] = useState(null)
  const [postulatingTrabId, setPostulatingTrabId] = useState(null)
  const [busyMatchId, setBusyMatchId] = useState(null)
  const [muteSound, setMuteSound] = useState(
    () => localStorage.getItem('nexovecinal_mute_sound') === 'true'
  )
  const [seenNotifsCount, setSeenNotifsCount] = useState(
    () => Number(localStorage.getItem('nexovecinal_seen_notifs') || 0)
  )

  const usuarios = comunidad?.usuarios || []
  const adultosMayores = comunidad?.adultos_mayores || []
  const voluntarios = comunidad?.voluntarios || []
  const solicitudes = comunidad?.solicitudes_activas || []
  const matches = comunidad?.matches || []
  const emergencias = comunidad?.emergencias_activas || []
  const notificaciones = comunidad?.notificaciones || []
  const mensajesMatch = comunidad?.mensajes_match || []

  const emergenciasActivas = useMemo(
    () => emergencias.filter((e) => e.estado === 'activa'),
    [emergencias]
  )

  // Cuando llega una nueva emergencia en otro dispositivo, mostrarla primero y expandir el banner
  useEffect(() => {
    if (alertaEntrante?.emergencia?.id) {
      setEmergenciaIdx(0)
      setAlertaMinimizada(false)
    }
  }, [alertaEntrante?.emergencia?.id, alertaEntrante?.recibidaEn])

  // Si se resuelve alguna emergencia y el índice quedó fuera de rango, volver a 0
  useEffect(() => {
    if (emergenciaIdx >= emergenciasActivas.length && emergenciasActivas.length > 0) {
      setEmergenciaIdx(0)
    }
  }, [emergenciaIdx, emergenciasActivas.length])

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
    if (!usuarioActual) return notificaciones.slice(0, 12)
    const prefs = usuarioActual.preferencias_notificaciones || {
      alimentos: true,
      trabajos: true,
      cuidado_mayor: true,
      manos_barrio: true,
      emergencias: true,
    }
    const propias = notificaciones.filter((n) => {
      if (n.usuario_id && n.usuario_id !== usuarioActual.id) return false
      const tipo = (n.tipo || '').toLowerCase()
      // Emergencias jamás se ocultan ni son opcionales
      if (tipo === 'emergencia' || tipo === 'emergencias') return true
      if (tipo === 'alimento' || tipo === 'alimentos') return prefs.alimentos !== false
      if (tipo === 'trabajo' || tipo === 'trabajos') return prefs.trabajos !== false
      if (tipo === 'cuidado_mayor') return prefs.cuidado_mayor !== false
      if (tipo === 'manos_barrio') return prefs.manos_barrio !== false
      return true
    })
    return propias.slice(0, 12)
  }, [notificaciones, usuarioActual])

  const unreadNotifs = useMemo(() => {
    const noLeidas = notifsUsuario.filter((n) => !n.leida).length
    if (noLeidas > 0) return noLeidas
    return Math.max(0, notifsUsuario.length - seenNotifsCount)
  }, [notifsUsuario, seenNotifsCount])

  useEffect(() => {
    if (activeTab === 'perfil' && notifsUsuario.length !== seenNotifsCount) {
      setSeenNotifsCount(notifsUsuario.length)
      localStorage.setItem('nexovecinal_seen_notifs', String(notifsUsuario.length))
    }
  }, [activeTab, notifsUsuario.length, seenNotifsCount])

  const handleToggleMuteSound = () => {
    setMuteSound((prev) => {
      const next = !prev
      localStorage.setItem('nexovecinal_mute_sound', String(next))
      return next
    })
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

  const handlePostularClick = async (trabajo) => {
    setPostulatingTrabId(trabajo.id)
    try {
      await onPostularTrabajo(trabajo)
      setActiveTab('en_curso')
      setSheetSize('mid')
    } finally {
      setPostulatingTrabId(null)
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

  const cycleSheet = () => {
    setSheetSize((prev) => (prev === 'collapsed' ? 'mid' : prev === 'mid' ? 'full' : 'collapsed'))
  }

  const panelBody = (
    <>
      {activeTab === 'explorar' && (
        <ExplorarTab
          categoria={categoria}
          onChangeCategoria={setCategoria}
          onOpenAlerta={() => setShowAlertaModal(true)}
          ofertasAlimentos={ofertasAlimentos}
          ofertasTrabajo={ofertasTrabajo}
          adultosMayores={adultosMayores}
          voluntarios={voluntarios}
          comunidad={comunidad}
          usuarioActual={usuarioActual}
          radioMetros={radioMetros}
          onChangeRadio={onChangeRadio}
          onSelectPunto={onSelectPunto}
          onSolicitarAlimento={handleSolicitarClick}
          requestingAlimId={requestingAlimId}
          onPostularTrabajo={handlePostularClick}
          postulatingTrabId={postulatingTrabId}
          onVerHistorial={setHistorialUsuarioId}
          onOfrecerApoyoMayor={(am) => {
            onSelectPunto({ lat: am.lat, lng: am.lng, direccion: am.direccion_ref })
            setActiveTab('publicar')
            setPublishMode('apoyo')
            setReqPilar('Cuidado Mayor')
          }}
          cargandoInicial={cargandoInicial}
          backendOnline={backendOnline}
          onReintentar={onReintentar}
        />
      )}

      {activeTab === 'publicar' && (
        <PublicarTab
          publishMode={publishMode}
          onChangePublishMode={setPublishMode}
          reqPilar={reqPilar}
          onChangeReqPilar={setReqPilar}
          usuarioActual={usuarioActual}
          puntoBusqueda={puntoBusqueda}
          radioMetros={radioMetros}
          onPublicarAlimento={onPublicarAlimento}
          onPublicarTrabajo={onPublicarTrabajo}
          onCrearRequerimiento={onCrearRequerimiento}
          onAfterPublishAlimento={() => {
            setActiveTab('explorar')
            setCategoria('comida')
          }}
          onAfterPublishTrabajo={() => {
            setActiveTab('explorar')
            setCategoria('trabajos')
          }}
          onAfterPublishReq={(pilar) => {
            setActiveTab('explorar')
            setCategoria(pilar === 'Cuidado Mayor' ? 'mayor' : 'manos')
          }}
          loading={loading}
        />
      )}

      {activeTab === 'en_curso' && (
        <EnCursoTab
          matchesEnCurso={matchesEnCurso}
          mensajesMatch={mensajesMatch}
          usuarioActual={usuarioActual}
          usuarios={usuarios}
          voluntarios={voluntarios}
          onResponderMatch={handleResponder}
          onEnviarMensajeMatch={onEnviarMensajeMatch}
          onFinalizarYCalificar={handleCalificar}
          onVerHistorial={setHistorialUsuarioId}
          busyMatchId={busyMatchId}
          onIrExplorar={() => setActiveTab('explorar')}
        />
      )}

      {activeTab === 'perfil' && (
        <PerfilTab
          usuarioActual={usuarioActual}
          usuarios={usuarios}
          comunidad={comunidad}
          notifsUsuario={notifsUsuario}
          onOpenOnboarding={() => setShowOnboarding(true)}
          onVerHistorial={setHistorialUsuarioId}
          onCambiarUsuario={onCambiarUsuario}
          onGuardarPreferenciasNotif={onGuardarPreferenciasNotif}
          onMarcarNotifsLeidas={onMarcarNotifsLeidas}
          onLogout={onLogout}
          onReiniciarDemo={onReiniciarDemo}
          muteSound={muteSound}
          onToggleMuteSound={handleToggleMuteSound}
          loading={loading}
        />
      )}
    </>
  )

  return (
    <div
      className={`relative h-screen w-screen overflow-hidden bg-slate-200 supports-[height:100dvh]:h-[100dvh] ${
        easyRead ? 'easy-read' : ''
      }`}
    >
      {/* MAPA A PANTALLA COMPLETA */}
      <div className="isolate absolute inset-0 z-0">
        <MapaPantallaCompleta
          centro={puntoBusqueda}
          radioMetros={radioMetros}
          categoria={categoria}
          ofertasAlimentos={ofertasAlimentos}
          ofertasTrabajo={ofertasTrabajo}
          adultosMayores={adultosMayores}
          voluntarios={voluntarios}
          solicitudes={solicitudes}
          emergencias={emergencias}
          matchesActivos={matches}
          onSelectPunto={onSelectPunto}
        />
      </div>

      {/* BARRA SUPERIOR FLOTANTE (1 sola fila compacta en móvil; completa en escritorio) */}
      <header ref={headerRef} className="pointer-events-none absolute inset-x-0 top-0 z-[600] p-2 sm:p-4">
        <div className="pointer-events-auto mx-auto flex max-w-7xl items-center justify-between gap-2 rounded-2xl border border-white/70 bg-white/95 px-2.5 py-2 shadow-lg backdrop-blur-md sm:px-3.5 sm:py-2.5">
          <div className="flex min-w-0 items-center gap-2">
            <BrandMark size="sm" />
            <div className="min-w-0">
              <div className="flex items-center gap-1.5">
                <h1 className="inline-flex items-baseline gap-0.5 text-sm font-extrabold tracking-tight text-slate-900 sm:text-base">
                  <span>Barrio</span>
                  <span className="bg-gradient-to-r from-emerald-600 to-teal-600 bg-clip-text text-transparent">
                    Vivo
                  </span>
                  <span className="ml-0.5 rounded bg-slate-900 px-1 py-0.5 text-[9px] font-black uppercase tracking-wider text-emerald-300">
                    AI
                  </span>
                </h1>
                {wsConnected && (
                  <span
                    title="Conectado en tiempo real"
                    className="hidden items-center gap-1 rounded-full bg-emerald-100 px-2 py-0.5 text-xs font-extrabold text-emerald-800 sm:inline-flex"
                  >
                    <span className="h-1.5 w-1.5 rounded-full bg-emerald-600" />
                    En vivo
                  </span>
                )}
              </div>
              <p className="hidden truncate text-xs text-slate-600 sm:block">
                {usuarioActual ? `Hola, ${usuarioActual.nombre}` : 'Villa Esperanza Norte'} ·{' '}
                {puntoBusqueda.direccion}
              </p>
            </div>
          </div>

          {/* Selector de radio (escritorio/tablet en header; en móvil vive dentro de Explorar para mantener 1 fila limpia) */}
          <div className="hidden items-center gap-1 rounded-xl bg-slate-100 p-1 md:flex">
            {RADIOS.map((r) => (
              <button
                key={r}
                type="button"
                onClick={() => onChangeRadio(r)}
                className={`rounded-lg px-2.5 py-1 text-xs font-extrabold transition ${
                  radioMetros === r ? 'bg-slate-900 text-white' : 'text-slate-700 hover:bg-white'
                }`}
              >
                {r >= 1000 ? '1 km' : `${r} m`}
              </button>
            ))}
          </div>

          {/* Acciones rápidas derecha (compactas en móvil para no saltar de línea) */}
          <div className="flex shrink-0 items-center gap-1 sm:gap-1.5">
            <button
              type="button"
              onClick={onToggleEasyRead}
              aria-pressed={easyRead}
              aria-label="Activar o desactivar modo letra grande"
              className={`inline-flex min-h-[36px] items-center gap-1 rounded-xl border px-2 py-1.5 text-xs font-extrabold transition sm:min-h-[38px] sm:px-2.5 ${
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
              className="inline-flex min-h-[36px] items-center gap-1 rounded-xl bg-rose-600 px-2.5 py-1.5 text-xs font-extrabold text-white shadow-sm hover:bg-rose-700 sm:min-h-[38px] sm:px-3"
            >
              <AlertTriangle className="h-3.5 w-3.5" />
              <span>Alertar</span>
            </button>

            <Link
              to="/arquitecto"
              aria-label="Vista Arquitecto AWS"
              className="inline-flex min-h-[36px] items-center gap-1 rounded-xl border border-sky-200 bg-sky-50 px-2 py-1.5 text-xs font-extrabold text-sky-900 hover:bg-sky-100 sm:min-h-[38px] sm:gap-1.5 sm:px-3"
            >
              <Cpu className="h-3.5 w-3.5 text-sky-700" />
              <span className="hidden md:inline">Vista Arquitecto AWS</span>
              <span className="hidden text-[11px] sm:inline md:hidden">AWS</span>
            </Link>

            {onLogout && (
              <button
                type="button"
                onClick={onLogout}
                title="Cerrar sesión"
                aria-label="Cerrar sesión"
                className="inline-flex min-h-[36px] items-center gap-1 rounded-xl border border-slate-200 bg-white px-2 py-1.5 text-xs font-extrabold text-slate-700 hover:bg-rose-50 hover:text-rose-700 sm:min-h-[38px] sm:px-2.5"
              >
                <LogOut className="h-3.5 w-3.5" />
                <span className="hidden lg:inline">Salir</span>
              </button>
            )}
          </div>
        </div>

        {/* Banner crítico si hay emergencias activas */}
        {emergenciasActivas.length > 0 && (() => {
          const idxSeguro = Math.min(emergenciaIdx, emergenciasActivas.length - 1)
          const emgActiva = emergenciasActivas[idxSeguro] || emergenciasActivas[0]
          const distEmg = distanciaMetrosExacta(
            puntoBusqueda?.lat,
            puntoBusqueda?.lng,
            emgActiva.lat,
            emgActiva.lng
          )
          const enRango2m = distEmg !== null && distEmg <= 2.0
          const totalConfs = emgActiva.total_confirmaciones_cierre || 0
          const uidActual = usuarioActual?.id
          const nombreActualNorm = (usuarioActual?.nombre || '').trim().toLowerCase()

          const yaASalvo = Boolean(
            (emgActiva.vecinos_a_salvo || []).some(
              (v) =>
                (uidActual && v.usuario_id === uidActual) ||
                (nombreActualNorm &&
                  (v.usuario_nombre || '').trim().toLowerCase() === nombreActualNorm)
            )
          )
          const yaConfirmoControl = Boolean(
            (emgActiva.confirmaciones_cierre || []).some(
              (c) =>
                (uidActual && c.usuario_id === uidActual) ||
                (nombreActualNorm &&
                  (c.usuario_nombre || '').trim().toLowerCase() === nombreActualNorm)
            )
          )

          return (
            <div
              role="alert"
              className="pointer-events-auto mx-auto mt-1.5 max-w-7xl rounded-2xl border-2 border-rose-500 bg-rose-600/95 px-3 py-2 text-white shadow-xl backdrop-blur-md sm:mt-2 sm:px-3.5 sm:py-2.5"
            >
              {/* Fila 1: Título + estado + botón minimizar (ultra-compacto cuando está minimizado en móvil) */}
              <div className="flex items-center justify-between gap-2">
                <div className="min-w-0 flex-1">
                  <p className="truncate text-xs font-extrabold uppercase tracking-wide leading-snug sm:whitespace-normal">
                    🚨 Alerta ({emgActiva.etiqueta}) — {emgActiva.direccion_ref}
                  </p>
                  {!alertaMinimizada ? (
                    <div className="mt-1 flex flex-wrap items-center gap-1.5">
                      <span className="whitespace-nowrap rounded-full bg-white/20 px-2 py-0.5 text-[10px] font-extrabold">
                        Confirmaciones ≤ 2 m: {totalConfs}/2
                      </span>
                      <span className="whitespace-nowrap rounded-full bg-emerald-400/95 px-2 py-0.5 text-[10px] font-extrabold text-slate-950">
                        🛡️ {emgActiva.total_vecinos_a_salvo || 0} a salvo
                      </span>
                      {distEmg !== null && (
                        <span
                          className={`whitespace-nowrap rounded-full px-2 py-0.5 text-[10px] font-extrabold ${
                            enRango2m ? 'bg-emerald-300 text-slate-950' : 'bg-amber-300 text-slate-950'
                          }`}
                        >
                          Tu punto: {distEmg.toFixed(1)} m
                        </span>
                      )}
                    </div>
                  ) : (
                    <p className="mt-0.5 truncate text-[11px] font-semibold text-rose-100">
                      Conf. {totalConfs}/2 · 🛡️ {emgActiva.total_vecinos_a_salvo || 0} a salvo
                      {distEmg !== null ? ` · a ${distEmg.toFixed(0)} m` : ''}
                    </p>
                  )}
                </div>

                <div className="flex shrink-0 items-center gap-1.5">
                  {emergenciasActivas.length > 1 && (
                    <button
                      type="button"
                      onClick={() =>
                        setEmergenciaIdx((prev) => (prev + 1) % emergenciasActivas.length)
                      }
                      aria-label="Ver siguiente alerta activa"
                      className="inline-flex items-center gap-0.5 whitespace-nowrap rounded-xl bg-amber-300 px-2 py-1 text-[11px] font-black text-slate-950 hover:bg-amber-200"
                    >
                      <span>
                        {idxSeguro + 1}/{emergenciasActivas.length}
                      </span>
                      <ChevronRight className="h-3 w-3" />
                    </button>
                  )}

                  <button
                    type="button"
                    onClick={() => setAlertaMinimizada((v) => !v)}
                    aria-expanded={!alertaMinimizada}
                    aria-label={alertaMinimizada ? 'Expandir detalles de alerta' : 'Minimizar alerta'}
                    className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-xl bg-white/20 px-2.5 py-1 text-[11px] font-extrabold text-white hover:bg-white/30"
                  >
                    <span>{alertaMinimizada ? 'Ver' : 'Minimizar'}</span>
                    {alertaMinimizada ? (
                      <ChevronDown className="h-3.5 w-3.5" />
                    ) : (
                      <ChevronUp className="h-3.5 w-3.5" />
                    )}
                  </button>
                </div>
              </div>

              {/* Fila 2 y 3: Descripción completa + acciones claras (ocultables al minimizar) */}
              {!alertaMinimizada && (
                <>
                  <p className="mt-1.5 line-clamp-2 text-xs leading-relaxed text-rose-50">
                    {emgActiva.protocolo?.resumen || emgActiva.descripcion}
                  </p>

                  <div className="mt-2 flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      aria-label="Escuchar resumen de alerta"
                      onClick={() =>
                        leerEnVozAlta(
                          `Alerta vecinal de ${emgActiva.etiqueta} en ${emgActiva.direccion_ref}. ${
                            emgActiva.protocolo?.resumen || emgActiva.descripcion
                          }`
                        )
                      }
                      className="inline-flex items-center gap-1.5 whitespace-nowrap rounded-xl bg-white/20 px-3 py-1.5 text-xs font-extrabold text-white hover:bg-white/30"
                    >
                      <Volume2 className="h-3.5 w-3.5 shrink-0" />
                      <span>Escuchar</span>
                    </button>

                    {onEstoyASalvo && (
                      <button
                        type="button"
                        disabled={loading || yaASalvo}
                        onClick={() => onEstoyASalvo(emgActiva.id)}
                        className={`whitespace-nowrap rounded-xl px-3 py-1.5 text-xs font-extrabold transition ${
                          yaASalvo
                            ? 'cursor-default bg-emerald-500/35 text-emerald-50'
                            : 'bg-emerald-400 text-slate-950 hover:bg-emerald-300 disabled:opacity-50'
                        }`}
                      >
                        {yaASalvo ? '✓ A salvo confirmado' : '🛡️ Estoy a salvo'}
                      </button>
                    )}

                    {yaConfirmoControl ? (
                      <span className="whitespace-nowrap rounded-xl bg-white/20 px-3 py-1.5 text-xs font-extrabold text-white">
                        ✓ Tu confirmación (≤ 2 m) registrada
                      </span>
                    ) : !enRango2m ? (
                      <button
                        type="button"
                        onClick={() =>
                          onSelectPunto({
                            lat: emgActiva.lat,
                            lng: emgActiva.lng,
                            direccion: emgActiva.direccion_ref,
                          })
                        }
                        className="whitespace-nowrap rounded-xl bg-white px-3 py-1.5 text-xs font-extrabold text-rose-700 hover:bg-rose-50"
                      >
                        📍 Acercarme al punto para confirmar
                      </button>
                    ) : (
                      <button
                        type="button"
                        disabled={loading}
                        onClick={() =>
                          onConfirmarControlEmergencia
                            ? onConfirmarControlEmergencia(emgActiva.id, puntoBusqueda)
                            : onResolverEmergencia(emgActiva.id)
                        }
                        className="whitespace-nowrap rounded-xl bg-white px-3 py-1.5 text-xs font-extrabold text-emerald-800 shadow-sm hover:bg-emerald-50 disabled:opacity-50"
                      >
                        ✓ Confirmar control (≤ 2 m)
                      </button>
                    )}
                  </div>
                </>
              )}
            </div>
          )
        })()}

        {(notice || error) && (
          <div
            role="alert"
            className={`pointer-events-auto mx-auto mt-2 max-w-md rounded-xl px-3.5 py-2 text-center text-xs font-bold shadow-lg ${
              error ? 'bg-rose-600 text-white' : 'bg-slate-900 text-white'
            }`}
          >
            {error || notice}
          </div>
        )}
      </header>

      {/* MINI-TARJETA FLOTANTE DE SEGUIMIENTO EN VIVO SOBRE EL MAPA */}
      {matchDestacado && activeTab !== 'en_curso' && (() => {
        const esOfertanteDest = Boolean(
          usuarioActual &&
            (matchDestacado.voluntario_id === usuarioActual.id ||
              (usuarioActual.nombre || '').trim().toLowerCase() ===
                (matchDestacado.voluntario_nombre || '').trim().toLowerCase())
        )
        return (
          <div
            className={`pointer-events-auto fixed bottom-[126px] right-3 z-[550] max-w-[calc(100vw-1.5rem)] rounded-2xl border border-emerald-400 bg-white/95 p-3 shadow-2xl backdrop-blur-md md:absolute md:bottom-6 md:right-6 md:max-w-xs ${
              sheetSize !== 'collapsed' ? 'hidden md:block' : 'block'
            }`}
          >
            <div className="flex items-center justify-between gap-3">
              <div className="min-w-0">
                <p className="text-xs font-extrabold uppercase tracking-wider text-emerald-700">
                  {matchDestacado.estado === 'aceptado'
                    ? '● En curso / En camino'
                    : esOfertanteDest
                      ? '🔔 Solicitud pendiente por aprobar'
                      : '⏳ Esperando confirmación'}
                </p>
                <p className="truncate text-xs font-extrabold text-slate-900">
                  {matchDestacado.voluntario_nombre} · a {matchDestacado.distancia_metros} m
                </p>
                <p className="truncate text-xs text-slate-600">{matchDestacado.titulo}</p>
              </div>
              <button
                type="button"
                onClick={() => {
                  setActiveTab('en_curso')
                  if (sheetSize === 'collapsed') setSheetSize('mid')
                }}
                className="shrink-0 rounded-xl bg-slate-900 px-3 py-2 text-xs font-extrabold text-white hover:bg-emerald-600"
              >
                Ver ruta
              </button>
            </div>
          </div>
        )
      })()}

      <PanelDesktop
        activeTab={activeTab}
        onChangeTab={setActiveTab}
        unreadNotifs={unreadNotifs}
        topOffset={headerHeight + 6}
      >
        {panelBody}
      </PanelDesktop>

      <BottomSheetMovil
        activeTab={activeTab}
        onChangeTab={setActiveTab}
        sheetSize={sheetSize}
        onSetSheetSize={setSheetSize}
        onCycleSheet={cycleSheet}
        onExpandFromCollapsed={() => {
          if (sheetSize === 'collapsed') setSheetSize('mid')
        }}
        headerHeight={headerHeight}
        unreadNotifs={unreadNotifs}
      >
        {panelBody}
      </BottomSheetMovil>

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

      <ModalHistorialUsuario
        open={Boolean(historialUsuarioId)}
        usuarioId={historialUsuarioId}
        onClose={() => setHistorialUsuarioId(null)}
      />

      {alertaEntrante?.emergencia && (() => {
        const emgLive =
          emergenciasActivas.find((e) => e.id === alertaEntrante.emergencia.id) ||
          alertaEntrante.emergencia
        const distEntrante = distanciaMetrosExacta(
          puntoBusqueda?.lat,
          puntoBusqueda?.lng,
          emgLive.lat,
          emgLive.lng
        )
        const uidAct = usuarioActual?.id
        const nomAct = (usuarioActual?.nombre || '').trim().toLowerCase()
        const yaASalvoEntrante = Boolean(
          (emgLive.vecinos_a_salvo || []).some(
            (v) =>
              (uidAct && v.usuario_id === uidAct) ||
              (nomAct && (v.usuario_nombre || '').trim().toLowerCase() === nomAct)
          )
        )
        return (
          <AlertaEntranteModal
            alertaEntrante={{ ...alertaEntrante, emergencia: emgLive }}
            distanciaMetros={distEntrante}
            yaASalvo={yaASalvoEntrante}
            loading={loading}
            onEstoyASalvo={onEstoyASalvo}
            onSonidoActivado={onSonidoAlertaActivado}
            onVerEnMapa={(emg) => {
              if (emg?.lat != null && emg?.lng != null) {
                onSelectPunto({
                  lat: emg.lat,
                  lng: emg.lng,
                  direccion: emg.direccion_ref || 'Foco de emergencia',
                })
              }
              setSheetSize('collapsed')
              setAlertaMinimizada(false)
              if (onCerrarAlertaEntrante) onCerrarAlertaEntrante()
            }}
            onCerrar={() => {
              if (onCerrarAlertaEntrante) onCerrarAlertaEntrante()
            }}
          />
        )
      })()}
    </div>
  )
}
