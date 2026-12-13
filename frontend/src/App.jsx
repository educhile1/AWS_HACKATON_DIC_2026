import { Suspense, lazy, useCallback, useEffect, useRef, useState } from 'react'
import { Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { ESCENARIOS_DEMO } from './data/escenarios'
import LoginPage from './pages/LoginPage'
import UberCommunityPage from './pages/UberCommunityPage'
import {
  API_BASE,
  actualizarPreferenciasNotificaciones,
  confirmarControlEmergencia,
  crearCalificacion,
  crearEmergencia,
  crearRequerimiento,
  enviarMensajeMatch,
  enviarPedidoLibre,
  getAlimentos,
  getAuthMe,
  getEmergencias,
  getEstadoComunidad,
  getTrabajos,
  guardarUsuario,
  loginUsuario,
  marcarEstoyASalvo,
  marcarNotificacionesLeidas,
  postularTrabajo,
  proponerMatch,
  publicarAlimento,
  publicarTrabajo,
  reiniciarDemo,
  resolverEmergencia,
  responderMatch,
  simularCopiloto,
  solicitarAlimento,
} from './services/api'
import {
  detenerAlarmaEmergencia,
  emitirAlarmaEmergencia,
  instalarDesbloqueoAudioMovil,
} from './utils/voz'

const ArquitectoAwsPage = lazy(() => import('./pages/ArquitectoAwsPage'))

const CENTRO_INICIAL = {
  lat: -33.4465,
  lng: -70.6258,
  direccion: 'Centro Villa Esperanza Norte',
}

function getInitialRadio() {
  const saved = Number(localStorage.getItem('nexovecinal_radio'))
  return [300, 500, 1000].includes(saved) ? saved : 500
}

export default function App() {
  const location = useLocation()
  const isArquitecto = location.pathname === '/arquitecto'

  const [easyRead, setEasyRead] = useState(
    () => localStorage.getItem('nexovecinal_easy_read') === 'true'
  )
  const [activeScenarioId, setActiveScenarioId] = useState(ESCENARIOS_DEMO[0].id)
  const [contexto, setContexto] = useState(ESCENARIOS_DEMO[0].contexto)
  const [radioMetros, setRadioMetros] = useState(getInitialRadio)
  const [puntoBusqueda, setPuntoBusqueda] = useState(CENTRO_INICIAL)
  const [sagemakerRaw, setSagemakerRaw] = useState(null)
  const [bedrockPlan, setBedrockPlan] = useState(null)
  const [pedidoMetadata, setPedidoMetadata] = useState(null)
  const [comunidad, setComunidad] = useState(null)
  const [ofertasAlimentos, setOfertasAlimentos] = useState([])
  const [ofertasTrabajo, setOfertasTrabajo] = useState([])
  const [usuarioActual, setUsuarioActual] = useState(null)
  const [autenticado, setAutenticado] = useState(false)
  const [verificandoSesion, setVerificandoSesion] = useState(true)
  const [wsConnected, setWsConnected] = useState(false)
  const [cargandoInicial, setCargandoInicial] = useState(true)
  const [backendOnline, setBackendOnline] = useState(true)
  const [statusNotice, setStatusNotice] = useState(null)
  const [alertaEntrante, setAlertaEntrante] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const puntoRef = useRef(puntoBusqueda)
  const radioRef = useRef(radioMetros)
  const usuarioRef = useRef(usuarioActual)
  const simDebounceRef = useRef(null)
  const refetchDebounceRef = useRef(null)
  const knownEmergencyIdsRef = useRef(new Set())
  const emergenciesSeededRef = useRef(false)
  const ownCreatedEmergencyIdsRef = useRef(new Set())

  useEffect(() => {
    instalarDesbloqueoAudioMovil()
  }, [])

  useEffect(() => {
    puntoRef.current = puntoBusqueda
  }, [puntoBusqueda])

  useEffect(() => {
    radioRef.current = radioMetros
    localStorage.setItem('nexovecinal_radio', String(radioMetros))
  }, [radioMetros])

  useEffect(() => {
    usuarioRef.current = usuarioActual
    if (usuarioActual?.id) {
      localStorage.setItem('nexovecinal_user_id', usuarioActual.id)
    }
  }, [usuarioActual])

  useEffect(() => {
    localStorage.setItem('nexovecinal_easy_read', String(easyRead))
  }, [easyRead])

  const cargarAlimentos = useCallback(async (punto, radio) => {
    try {
      const res = await getAlimentos({
        lat: punto.lat,
        lng: punto.lng,
        radio_metros: radio,
      })
      setOfertasAlimentos(res.ofertas || [])
      setBackendOnline(true)
    } catch {
      // mantiene ofertas previas
    }
  }, [])

  const cargarTrabajos = useCallback(async (punto, radio) => {
    try {
      const res = await getTrabajos({
        lat: punto.lat,
        lng: punto.lng,
        radio_metros: radio,
      })
      setOfertasTrabajo(res.trabajos || [])
    } catch {
      // mantiene trabajos previos
    }
  }, [])

  const evaluarNuevasEmergencias = useCallback((listaEmergencias = [], { soloSembrar = false } = {}) => {
    const activas = (listaEmergencias || []).filter((e) => e && e.estado === 'activa')
    if (soloSembrar || !emergenciesSeededRef.current) {
      knownEmergencyIdsRef.current = new Set(activas.map((e) => e.id))
      emergenciesSeededRef.current = true
      return []
    }

    const nuevas = activas.filter(
      (e) =>
        e.id &&
        !knownEmergencyIdsRef.current.has(e.id) &&
        !ownCreatedEmergencyIdsRef.current.has(e.id)
    )

    for (const e of activas) {
      if (e.id) knownEmergencyIdsRef.current.add(e.id)
    }

    if (nuevas.length > 0) {
      const principal = nuevas[0]
      const resAudio = emitirAlarmaEmergencia({ pulsos: 4 })
      setAlertaEntrante({
        emergencia: principal,
        sonidoBloqueado: Boolean(resAudio?.bloqueadoPorNavegador),
        recibidaEn: Date.now(),
      })
      setStatusNotice(
        `🚨 ALERTA URGENTE (${principal.etiqueta}): ${principal.titulo} — ${principal.direccion_ref}`
      )
      if (typeof Notification !== 'undefined' && Notification.permission === 'granted') {
        try {
          new Notification(`🚨 BarrioVivo AI — ${principal.etiqueta}`, {
            body: `${principal.titulo} (${principal.direccion_ref})`,
            tag: `emergencia-${principal.id}`,
            requireInteraction: true,
          })
        } catch {
          // algunos navegadores móviles restringen new Notification sin Service Worker
        }
      }
    }

    return nuevas
  }, [])

  const refrescarEstado = useCallback(async () => {
    try {
      const estado = await getEstadoComunidad()
      setComunidad(estado)
      setBackendOnline(true)
      evaluarNuevasEmergencias(estado?.emergencias_activas || [])
      if (usuarioRef.current) {
        const actualizado = estado.usuarios?.find((u) => u.id === usuarioRef.current.id)
        if (actualizado) setUsuarioActual(actualizado)
      }
      await Promise.all([
        cargarAlimentos(puntoRef.current, radioRef.current),
        cargarTrabajos(puntoRef.current, radioRef.current),
      ])
      return estado
    } catch {
      setBackendOnline(false)
      return null
    }
  }, [cargarAlimentos, cargarTrabajos, evaluarNuevasEmergencias])

  const ejecutarSimulacion = useCallback(
    async (ctx, scenarioId = null, punto = puntoBusqueda, radio = radioMetros) => {
      setLoading(true)
      setError(null)
      setPedidoMetadata(null)
      setActiveScenarioId(scenarioId)
      try {
        const data = await simularCopiloto({
          ...ctx,
          lat: punto.lat,
          lng: punto.lng,
          radio_metros: radio,
        })
        setSagemakerRaw(data.sagemaker_raw)
        setBedrockPlan(data.bedrock_plan)
        setBackendOnline(true)
      } catch (err) {
        setBackendOnline(false)
        setError(`No se pudo conectar con la API (${err.message}).`)
      } finally {
        setLoading(false)
      }
    },
    [puntoBusqueda, radioMetros]
  )

  const programarSimulacionEnArquitecto = useCallback(
    (ctx, scenarioId, punto, radio) => {
      if (!isArquitecto) return
      if (simDebounceRef.current) clearTimeout(simDebounceRef.current)
      simDebounceRef.current = setTimeout(() => {
        ejecutarSimulacion(ctx, scenarioId, punto, radio)
      }, 350)
    },
    [isArquitecto, ejecutarSimulacion]
  )

  const cargarComunidadYAlimentos = useCallback(async () => {
    let puntoInit = puntoRef.current || CENTRO_INICIAL
    const radioInit = radioRef.current
    const estado = await getEstadoComunidad()
    setComunidad(estado)
    evaluarNuevasEmergencias(estado?.emergencias_activas || [], { soloSembrar: true })
    setBackendOnline(true)
    if (estado?.barrio?.centro) {
      puntoInit = {
        lat: estado.barrio.centro.lat,
        lng: estado.barrio.centro.lng,
        direccion: `Centro ${estado.barrio.nombre || 'Barrio'}`,
      }
      setPuntoBusqueda(puntoInit)
    }
    await Promise.all([
      cargarAlimentos(puntoInit, radioInit),
      cargarTrabajos(puntoInit, radioInit),
    ])
    return estado
  }, [cargarAlimentos, cargarTrabajos, evaluarNuevasEmergencias])

  const inicializarApp = useCallback(async () => {
    setCargandoInicial(true)
    setVerificandoSesion(true)
    try {
      const token = localStorage.getItem('nexovecinal_token')
      if (!token) {
        setAutenticado(false)
        setUsuarioActual(null)
        return
      }
      const me = await getAuthMe()
      if (!me?.autenticado || !me.usuario) {
        localStorage.removeItem('nexovecinal_token')
        localStorage.removeItem('nexovecinal_user_id')
        setAutenticado(false)
        setUsuarioActual(null)
        return
      }
      setUsuarioActual(me.usuario)
      setAutenticado(true)
      await cargarComunidadYAlimentos()
    } catch {
      setBackendOnline(false)
    } finally {
      setVerificandoSesion(false)
      setCargandoInicial(false)
    }
  }, [cargarComunidadYAlimentos])

  useEffect(() => {
    inicializarApp()
  }, [inicializarApp])

  // Al entrar a /arquitecto autenticado, ejecutar simulación inicial si aún no hay resultado
  useEffect(() => {
    if (autenticado && isArquitecto && !sagemakerRaw && !loading) {
      ejecutarSimulacion(contexto, activeScenarioId, puntoBusqueda, radioMetros)
    }
  }, [autenticado, isArquitecto, sagemakerRaw, loading, contexto, activeScenarioId, puntoBusqueda, radioMetros, ejecutarSimulacion])

  // WebSocket liviano `/ws/barrio`: solo recibe {event, resumen, entidad_id} y hace refetch con debounce.
  // Si el backend no soporta WS (ej. HTTP API en AWS Lambda), tras 2 intentos fallidos sin conexión
  // se detiene la reconexión para evitar ruido en consola y queda activo el polling cada 15s.
  useEffect(() => {
    if (!autenticado || import.meta.env.VITE_DISABLE_WS === 'true') return undefined
    let ws = null
    let reconnectTimer = null
    let disposed = false
    let openedOnce = false
    let failedAttempts = 0

    const wsUrl = API_BASE.replace(/^http/i, 'ws') + '/ws/barrio'

    const connect = () => {
      if (disposed) return
      try {
        ws = new WebSocket(wsUrl)
      } catch {
        setWsConnected(false)
        return
      }

      ws.onopen = () => {
        openedOnce = true
        failedAttempts = 0
        setWsConnected(true)
      }

      ws.onmessage = (event) => {
        try {
          const msg = JSON.parse(event.data)
          if (!msg.event || msg.event === 'connected') return

          if (refetchDebounceRef.current) clearTimeout(refetchDebounceRef.current)
          refetchDebounceRef.current = setTimeout(() => {
            refrescarEstado()
          }, 150)

          const prefs = usuarioRef.current?.preferencias_notificaciones || {
            alimentos: true,
            trabajos: true,
            cuidado_mayor: true,
            manos_barrio: true,
            emergencias: true,
          }
          const catNotif = msg.categoria_notif
          const esEmergencia = msg.event === 'emergencia_creada' || catNotif === 'emergencias'
          const esOportunidad = ['alimentos', 'trabajos', 'cuidado_mayor', 'manos_barrio'].includes(
            catNotif
          )

          if (esEmergencia) {
            // Emergencias jamás son opcionales: siempre avisan al instante con sonido, vibración y modal
            if (msg.entidad_id && !ownCreatedEmergencyIdsRef.current.has(msg.entidad_id)) {
              const resAudio = emitirAlarmaEmergencia({ pulsos: 4 })
              // Consultamos de inmediato las emergencias para abrir el modal sin esperar el debounce
              getEmergencias({
                lat: puntoRef.current?.lat,
                lng: puntoRef.current?.lng,
              })
                .then((dataEmg) => {
                  const activas = dataEmg?.emergencias_activas || []
                  const encontrada = activas.find((e) => e.id === msg.entidad_id) || activas[0]
                  if (encontrada) {
                    knownEmergencyIdsRef.current.add(encontrada.id)
                    setAlertaEntrante({
                      emergencia: encontrada,
                      sonidoBloqueado: Boolean(resAudio?.bloqueadoPorNavegador),
                      recibidaEn: Date.now(),
                    })
                  }
                })
                .catch(() => {})
            }
            if (typeof Notification !== 'undefined' && Notification.permission === 'granted') {
              try {
                new Notification('🚨 BarrioVivo AI — Alerta Urgente', { body: msg.resumen })
              } catch {
                // silencioso en navegadores móviles sin SW
              }
            }
            if (msg.resumen) {
              setStatusNotice(`🚨 ${msg.resumen}`)
            }
          } else if (esOportunidad) {
            // Solo avisar si el usuario activó ese tipo de oportunidad en sus preferencias
            if (prefs[catNotif] !== false) {
              if (typeof Notification !== 'undefined' && Notification.permission === 'granted') {
                new Notification('BarrioVivo AI — Nueva oportunidad', { body: msg.resumen })
              }
              if (msg.resumen) {
                setStatusNotice(`🔔 Oportunidad para ti: ${msg.resumen}`)
              }
            }
          } else {
            if (
              msg.event === 'match_actualizado' &&
              typeof Notification !== 'undefined' &&
              Notification.permission === 'granted'
            ) {
              new Notification('BarrioVivo AI — Actualización de Match', { body: msg.resumen })
            }
            if (msg.resumen) {
              setStatusNotice(`⚡ ${msg.resumen}`)
            }
          }
        } catch {
          // ignora mensajes malformados
        }
      }

      ws.onclose = () => {
        setWsConnected(false)
        if (disposed) return
        if (!openedOnce) {
          failedAttempts += 1
          if (failedAttempts >= 2) return
        }
        reconnectTimer = setTimeout(connect, 3000)
      }

      ws.onerror = () => setWsConnected(false)
    }

    connect()
    return () => {
      disposed = true
      if (reconnectTimer) clearTimeout(reconnectTimer)
      if (refetchDebounceRef.current) clearTimeout(refetchDebounceRef.current)
      if (ws) ws.close()
    }
  }, [autenticado, refrescarEstado])

  // Vigilancia rápida de emergencias (cada 2.5 s) + re-verificación al volver a enfocar el celular.
  // Garantiza entrega casi instantánea en teléfonos incluso sobre AWS API Gateway HTTP API (sin WebSocket)
  // o si el socket móvil se suspendió en segundo plano.
  useEffect(() => {
    if (!autenticado) return undefined
    let activo = true
    let enVuelo = false

    const chequearEmergencias = async () => {
      if (!activo || enVuelo) return
      if (typeof document !== 'undefined' && document.visibilityState === 'hidden') return
      enVuelo = true
      try {
        const res = await getEmergencias({
          lat: puntoRef.current?.lat,
          lng: puntoRef.current?.lng,
        })
        if (!activo) return
        const nuevas = evaluarNuevasEmergencias(res?.emergencias_activas || [])
        if (nuevas.length > 0) {
          refrescarEstado()
        }
      } catch {
        // silencioso: el siguiente ciclo reintenta
      } finally {
        enVuelo = false
      }
    }

    const timer = setInterval(chequearEmergencias, 2500)
    const onResume = () => {
      chequearEmergencias()
    }
    window.addEventListener('focus', onResume)
    window.addEventListener('online', onResume)
    document.addEventListener('visibilitychange', onResume)

    return () => {
      activo = false
      clearInterval(timer)
      window.removeEventListener('focus', onResume)
      window.removeEventListener('online', onResume)
      document.removeEventListener('visibilitychange', onResume)
    }
  }, [autenticado, evaluarNuevasEmergencias, refrescarEstado])

  // Polling de respaldo general cada 15s cuando el WebSocket no está conectado (ej. HTTP API en AWS Lambda)
  useEffect(() => {
    if (!autenticado || wsConnected) return undefined
    const timer = setInterval(() => {
      refrescarEstado()
    }, 15000)
    return () => clearInterval(timer)
  }, [autenticado, wsConnected, refrescarEstado])

  const handleLoginSuccess = async (usuario, token) => {
    if (token) localStorage.setItem('nexovecinal_token', token)
    if (usuario?.id) localStorage.setItem('nexovecinal_user_id', usuario.id)
    setUsuarioActual(usuario)
    setAutenticado(true)
    setError(null)
    setStatusNotice(`¡Bienvenido/a, ${usuario.nombre}!`)
    try {
      await cargarComunidadYAlimentos()
    } catch {
      setBackendOnline(false)
    }
  }

  const handleGuardarPreferenciasNotif = async (nuevasPrefs) => {
    if (!usuarioActual?.id) return
    setError(null)
    try {
      const res = await actualizarPreferenciasNotificaciones(usuarioActual.id, {
        ...nuevasPrefs,
        emergencias: true,
      })
      if (res.usuario) setUsuarioActual(res.usuario)
      if (res.estado_comunidad) setComunidad(res.estado_comunidad)
      setStatusNotice('🔔 Ajustes de notificaciones guardados (emergencias siempre activas).')
    } catch (err) {
      setError(err.message)
    }
  }

  const handleMarcarNotifsLeidas = async () => {
    if (!usuarioActual?.id) return
    try {
      const res = await marcarNotificacionesLeidas(usuarioActual.id)
      if (res.estado_comunidad) setComunidad(res.estado_comunidad)
    } catch {
      // silencioso
    }
  }

  const handleLogout = () => {
    detenerAlarmaEmergencia()
    localStorage.removeItem('nexovecinal_token')
    localStorage.removeItem('nexovecinal_user_id')
    knownEmergencyIdsRef.current = new Set()
    ownCreatedEmergencyIdsRef.current = new Set()
    emergenciesSeededRef.current = false
    setAlertaEntrante(null)
    setAutenticado(false)
    setUsuarioActual(null)
    setWsConnected(false)
    setStatusNotice(null)
    setError(null)
  }

  const handleChangeRadio = (nuevoRadio) => {
    setRadioMetros(nuevoRadio)
    cargarAlimentos(puntoBusqueda, nuevoRadio)
    cargarTrabajos(puntoBusqueda, nuevoRadio)
    programarSimulacionEnArquitecto(contexto, activeScenarioId, puntoBusqueda, nuevoRadio)
  }

  const handleSelectPunto = (nuevoPunto) => {
    setPuntoBusqueda(nuevoPunto)
    cargarAlimentos(nuevoPunto, radioMetros)
    cargarTrabajos(nuevoPunto, radioMetros)
    programarSimulacionEnArquitecto(contexto, activeScenarioId, nuevoPunto, radioMetros)
  }

  const handleSelectScenario = (escenario) => {
    setContexto(escenario.contexto)
    ejecutarSimulacion(escenario.contexto, escenario.id, puntoBusqueda, radioMetros)
  }

  const handleCambiarUsuario = async (usuario) => {
    setUsuarioActual(usuario)
    // Demo rápida: intenta login con PIN demo "1234" usando correos semilla conocidos si aplica
    const emailsDemo = {
      'usr-01': 'rosa.morales@barrio.cl',
      'usr-02': 'carlos.cocina@barrio.cl',
      'usr-03': 'huerto.carmen@barrio.cl',
      'usr-04': 'matias.oficios@barrio.cl',
      'usr-05': 'camila.salud@barrio.cl',
    }
    const email = emailsDemo[usuario.id]
    if (email) {
      try {
        const res = await loginUsuario(email, '1234')
        if (res.token) localStorage.setItem('nexovecinal_token', res.token)
        if (res.usuario) setUsuarioActual(res.usuario)
      } catch {
        // continúa en modo demo sin token si fallara
      }
    }
    setStatusNotice(`Sesión cambiada a ${usuario.nombre}`)
  }

  const handleGuardarPerfil = async (datos) => {
    setLoading(true)
    setError(null)
    try {
      const res = await guardarUsuario(datos)
      if (res.token) localStorage.setItem('nexovecinal_token', res.token)
      setUsuarioActual(res.usuario)
      if (res.estado_comunidad) setComunidad(res.estado_comunidad)
      setStatusNotice(`Perfil de ${res.usuario.nombre} guardado correctamente.`)
    } catch (err) {
      setError(`Error al guardar perfil: ${err.message}`)
    } finally {
      setLoading(false)
    }
  }

  const handlePublicarAlimento = async (formData) => {
    setLoading(true)
    setError(null)
    try {
      const res = await publicarAlimento(formData)
      if (res.estado_comunidad) setComunidad(res.estado_comunidad)
      await cargarAlimentos(puntoBusqueda, radioMetros)
      const nCount = res.notificaciones_generadas?.length || 0
      setStatusNotice(
        `¡Alimento publicado! Se enviaron ${nCount} notificaciones inteligentes a vecinos cercanos.`
      )
    } catch (err) {
      setError(`Error al publicar alimento: ${err.message}`)
    } finally {
      setLoading(false)
    }
  }

  const handleSolicitarAlimento = async (oferta) => {
    setError(null)
    try {
      const res = await solicitarAlimento(oferta.id, {
        solicitante_id: usuarioActual?.id || null,
        solicitante_nombre: usuarioActual?.nombre || 'Vecino/a del barrio',
        direccion_ref: puntoBusqueda.direccion,
        lat: puntoBusqueda.lat,
        lng: puntoBusqueda.lng,
      })
      if (res.estado_comunidad) setComunidad(res.estado_comunidad)
      await cargarAlimentos(puntoBusqueda, radioMetros)
      setStatusNotice(res.mensaje)
    } catch (err) {
      setError(`No se pudo solicitar el alimento: ${err.message}`)
    }
  }

  const handlePublicarTrabajo = async (payload) => {
    setLoading(true)
    setError(null)
    try {
      const res = await publicarTrabajo(payload)
      if (res.estado_comunidad) setComunidad(res.estado_comunidad)
      await cargarTrabajos(puntoBusqueda, radioMetros)
      setStatusNotice(res.mensaje)
    } catch (err) {
      setError(`Error al publicar trabajo: ${err.message}`)
    } finally {
      setLoading(false)
    }
  }

  const handlePostularTrabajo = async (trabajo) => {
    setError(null)
    try {
      const res = await postularTrabajo(trabajo.id, {
        postulante_id: usuarioActual?.id || null,
        postulante_nombre: usuarioActual?.nombre || 'Vecino/a del barrio',
        lat: puntoBusqueda.lat,
        lng: puntoBusqueda.lng,
      })
      if (res.estado_comunidad) setComunidad(res.estado_comunidad)
      await cargarTrabajos(puntoBusqueda, radioMetros)
      setStatusNotice(res.mensaje)
    } catch (err) {
      setError(`No se pudo postular al trabajo: ${err.message}`)
    }
  }

  const handleEnviarPedidoLibre = async (texto) => {
    setLoading(true)
    setError(null)
    setActiveScenarioId(null)
    try {
      const data = await enviarPedidoLibre(texto, {
        solicitante: usuarioActual?.nombre || 'Vecino/a en demo',
        lat: puntoBusqueda.lat,
        lng: puntoBusqueda.lng,
        direccion_ref: puntoBusqueda.direccion,
        radio_metros: radioMetros,
      })
      setSagemakerRaw(data.sagemaker_raw)
      setBedrockPlan(data.bedrock_plan)
      setPedidoMetadata({
        texto_original: data.texto_original,
        tipo_mensaje: data.tipo_mensaje,
        pilares_detectados: data.pilares_detectados,
      })
      if (data.estado_comunidad) setComunidad(data.estado_comunidad)
      if (data.es_emergencia) {
        setStatusNotice('Emergencia publicada en difusión general para todo el barrio.')
      }
    } catch (err) {
      setError(`Error al procesar pedido: ${err.message}`)
    } finally {
      setLoading(false)
    }
  }

  const handleCrearRequerimiento = async (payload) => {
    setLoading(true)
    setError(null)
    try {
      const data = await crearRequerimiento(payload)
      setSagemakerRaw(data.sagemaker_raw)
      setBedrockPlan(data.bedrock_plan)
      setPedidoMetadata({
        texto_original: payload.descripcion,
        tipo_mensaje: `Requerimiento (${payload.pilar})`,
        pilares_detectados: [payload.pilar],
      })
      if (data.estado_comunidad) setComunidad(data.estado_comunidad)
      setStatusNotice(`Solicitud de ${payload.pilar} publicada en el mapa.`)
    } catch (err) {
      setError(`Error al crear solicitud: ${err.message}`)
    } finally {
      setLoading(false)
    }
  }

  const handleProponerMatch = async (accion) => {
    if (!accion.voluntario_asignado) return
    setError(null)
    try {
      const vol = accion.voluntario_asignado
      const dest = accion.destinatario_o_comercio || {}
      const res = await proponerMatch({
        accion_id: accion.id,
        solicitud_id: accion.solicitud_id,
        pilar: accion.pilar,
        titulo: accion.titulo,
        voluntario_id: vol.id,
        voluntario_nombre: vol.nombre,
        solicitante_id: usuarioActual?.id || null,
        destinatario: dest.nombre || 'Vecino/a',
        direccion_ref: dest.ubicacion || 'Barrio',
        distancia_metros: vol.distancia_metros || 0,
        mensaje_propuesto: accion.mensaje_whatsapp || '',
        lat_origen: vol.lat,
        lng_origen: vol.lng,
        lat_destino: dest.lat,
        lng_destino: dest.lng,
      })
      if (res.estado_comunidad) setComunidad(res.estado_comunidad)
      setStatusNotice(res.mensaje)
    } catch (err) {
      setError(`No se pudo proponer el match: ${err.message}`)
    }
  }

  const handleResponderMatch = async (matchId, decision) => {
    setError(null)
    try {
      const res = await responderMatch(matchId, {
        decision,
        reasignar_automaticamente: true,
        radio_metros: Math.max(radioMetros, 500),
      })
      if (res.estado_comunidad) setComunidad(res.estado_comunidad)
      setStatusNotice(res.mensaje)
    } catch (err) {
      setError(`No se pudo responder el match: ${err.message}`)
    }
  }

  const handleFinalizarYCalificar = async (payload) => {
    setError(null)
    try {
      const res = await crearCalificacion(payload)
      if (res.estado_comunidad) {
        setComunidad(res.estado_comunidad)
        if (usuarioActual) {
          const actualizado = res.estado_comunidad.usuarios?.find((u) => u.id === usuarioActual.id)
          if (actualizado) setUsuarioActual(actualizado)
        }
      }
      await cargarAlimentos(puntoBusqueda, radioMetros)
      setStatusNotice(res.mensaje)
    } catch (err) {
      setError(`No se pudo registrar calificación: ${err.message}`)
    }
  }

  const handleCrearEmergencia = async (payload) => {
    setLoading(true)
    setError(null)
    try {
      const res = await crearEmergencia(payload)
      if (res.emergencia?.id) {
        ownCreatedEmergencyIdsRef.current.add(res.emergencia.id)
        knownEmergencyIdsRef.current.add(res.emergencia.id)
      }
      if (res.estado_comunidad) setComunidad(res.estado_comunidad)
      const amCount = res.adultos_mayores_en_zona?.length || 0
      setStatusNotice(
        `Alerta (${res.emergencia.etiqueta}) difundida a dispositivos cercanos. ${amCount} adultos mayores priorizados.`
      )
    } catch (err) {
      setError(`Error al enviar alerta: ${err.message}`)
    } finally {
      setLoading(false)
    }
  }

  const handleResolverEmergencia = async (emergenciaId) => {
    setLoading(true)
    setError(null)
    try {
      const res = await resolverEmergencia(emergenciaId)
      if (res.estado_comunidad) setComunidad(res.estado_comunidad)
      setStatusNotice(res.mensaje)
    } catch (err) {
      setError(`Error al controlar alerta: ${err.message}`)
    } finally {
      setLoading(false)
    }
  }

  const handleConfirmarControlEmergencia = async (emergenciaId, coords) => {
    setLoading(true)
    setError(null)
    try {
      const res = await confirmarControlEmergencia(emergenciaId, {
        lat: coords?.lat ?? puntoBusqueda.lat,
        lng: coords?.lng ?? puntoBusqueda.lng,
        usuario_nombre: usuarioActual?.nombre || 'Vecino/a en terreno',
      })
      if (res.estado_comunidad) setComunidad(res.estado_comunidad)
      setStatusNotice(res.mensaje)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const handleEstoyASalvo = async (emergenciaId) => {
    setError(null)
    try {
      const res = await marcarEstoyASalvo(emergenciaId, {
        usuario_nombre: usuarioActual?.nombre || 'Vecino/a del barrio',
      })
      if (res.estado_comunidad) setComunidad(res.estado_comunidad)
      setStatusNotice(res.mensaje)
    } catch (err) {
      setError(`No se pudo confirmar estado: ${err.message}`)
    }
  }

  const handleEnviarMensajeMatch = async (matchId, texto) => {
    setError(null)
    try {
      const res = await enviarMensajeMatch(matchId, {
        texto,
        remitente_nombre: usuarioActual?.nombre || 'Vecino/a',
      })
      if (res.estado_comunidad) setComunidad(res.estado_comunidad)
    } catch (err) {
      setError(`No se pudo enviar mensaje: ${err.message}`)
    }
  }

  const handleReiniciarDemo = async () => {
    if (!window.confirm('¿Restaurar los datos de demostración al estado inicial limpio?')) {
      return
    }
    setLoading(true)
    setError(null)
    try {
      const res = await reiniciarDemo()
      if (res.estado_comunidad) {
        setComunidad(res.estado_comunidad)
        if (res.estado_comunidad.usuarios?.length) {
          setUsuarioActual(res.estado_comunidad.usuarios[0])
        }
      }
      await Promise.all([
        cargarAlimentos(puntoBusqueda, radioMetros),
        cargarTrabajos(puntoBusqueda, radioMetros),
      ])
      setStatusNotice(res.mensaje)
    } catch (err) {
      setError(`No se pudo reiniciar la demo: ${err.message}`)
    } finally {
      setLoading(false)
    }
  }

  if (verificandoSesion) {
    return (
      <div className="flex h-screen items-center justify-center bg-slate-950 text-sm font-bold text-white">
        Verificando sesión de BarrioVivo AI...
      </div>
    )
  }

  return (
    <Suspense
      fallback={
        <div className="flex h-screen items-center justify-center bg-amber-50 text-sm font-bold text-slate-700">
          Cargando BarrioVivo AI...
        </div>
      }
    >
      <Routes>
        <Route
          path="/login"
          element={
            autenticado ? (
              <Navigate to="/" replace />
            ) : (
              <LoginPage
                easyRead={easyRead}
                onToggleEasyRead={() => setEasyRead((v) => !v)}
                onLoginSuccess={handleLoginSuccess}
                backendOnline={backendOnline}
              />
            )
          }
        />
        <Route
          path="/"
          element={
            !autenticado ? (
              <Navigate to="/login" replace />
            ) : (
              <UberCommunityPage
                comunidad={comunidad}
                ofertasAlimentos={ofertasAlimentos}
                ofertasTrabajo={ofertasTrabajo}
                usuarioActual={usuarioActual}
                onCambiarUsuario={handleCambiarUsuario}
                onGuardarPerfil={handleGuardarPerfil}
                onGuardarPreferenciasNotif={handleGuardarPreferenciasNotif}
                onMarcarNotifsLeidas={handleMarcarNotifsLeidas}
                onLogout={handleLogout}
                puntoBusqueda={puntoBusqueda}
                onSelectPunto={handleSelectPunto}
                radioMetros={radioMetros}
                onChangeRadio={handleChangeRadio}
                onPublicarAlimento={handlePublicarAlimento}
                onSolicitarAlimento={handleSolicitarAlimento}
                onPublicarTrabajo={handlePublicarTrabajo}
                onPostularTrabajo={handlePostularTrabajo}
                onCrearRequerimiento={handleCrearRequerimiento}
                onResponderMatch={handleResponderMatch}
                onEnviarMensajeMatch={handleEnviarMensajeMatch}
                onFinalizarYCalificar={handleFinalizarYCalificar}
                onCrearEmergencia={handleCrearEmergencia}
                onConfirmarControlEmergencia={handleConfirmarControlEmergencia}
                onEstoyASalvo={handleEstoyASalvo}
                onResolverEmergencia={handleResolverEmergencia}
                onReiniciarDemo={handleReiniciarDemo}
                alertaEntrante={alertaEntrante}
                onCerrarAlertaEntrante={() => setAlertaEntrante(null)}
                onSonidoAlertaActivado={() =>
                  setAlertaEntrante((prev) =>
                    prev ? { ...prev, sonidoBloqueado: false } : null
                  )
                }
                easyRead={easyRead}
                onToggleEasyRead={() => setEasyRead((v) => !v)}
                wsConnected={wsConnected}
                cargandoInicial={cargandoInicial}
                backendOnline={backendOnline}
                onReintentar={inicializarApp}
                loading={loading}
                notice={statusNotice}
                error={error}
              />
            )
          }
        />
        <Route
          path="/arquitecto"
          element={
            !autenticado ? (
              <Navigate to="/login" replace />
            ) : (
              <ArquitectoAwsPage
                easyRead={easyRead}
                onToggleEasyRead={() => setEasyRead((v) => !v)}
                activeScenarioId={activeScenarioId}
                onSelectScenario={handleSelectScenario}
                contexto={contexto}
                onChangeContexto={setContexto}
                onSimular={ejecutarSimulacion}
                onEnviarPedidoLibre={handleEnviarPedidoLibre}
                sagemakerRaw={sagemakerRaw}
                bedrockPlan={bedrockPlan}
                pedidoMetadata={pedidoMetadata}
                comunidad={comunidad}
                puntoBusqueda={puntoBusqueda}
                radioMetros={radioMetros}
                onChangeRadio={handleChangeRadio}
                onSelectPunto={handleSelectPunto}
                onCrearRequerimiento={handleCrearRequerimiento}
                onProponerMatch={handleProponerMatch}
                onResponderMatch={handleResponderMatch}
                onCrearEmergencia={handleCrearEmergencia}
                onConfirmarControlEmergencia={handleConfirmarControlEmergencia}
                onEstoyASalvo={handleEstoyASalvo}
                onResolverEmergencia={handleResolverEmergencia}
                onReiniciarDemo={handleReiniciarDemo}
                onLogout={handleLogout}
                wsConnected={wsConnected}
                loading={loading}
              />
            )
          }
        />
        <Route path="*" element={<Navigate to={autenticado ? '/' : '/login'} replace />} />
      </Routes>
    </Suspense>
  )
}
