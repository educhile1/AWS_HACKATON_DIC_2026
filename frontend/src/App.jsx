import { useCallback, useEffect, useState } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { ESCENARIOS_DEMO } from './data/escenarios'
import ArquitectoAwsPage from './pages/ArquitectoAwsPage'
import UberCommunityPage from './pages/UberCommunityPage'
import {
  crearCalificacion,
  crearEmergencia,
  crearRequerimiento,
  enviarPedidoLibre,
  getAlimentos,
  getEstadoComunidad,
  guardarUsuario,
  proponerMatch,
  publicarAlimento,
  resolverEmergencia,
  responderMatch,
  simularCopiloto,
  solicitarAlimento,
} from './services/api'

const CENTRO_INICIAL = {
  lat: -33.4465,
  lng: -70.6258,
  direccion: 'Centro Villa Esperanza Norte',
}

export default function App() {
  const [easyRead, setEasyRead] = useState(false)
  const [activeScenarioId, setActiveScenarioId] = useState(ESCENARIOS_DEMO[0].id)
  const [contexto, setContexto] = useState(ESCENARIOS_DEMO[0].contexto)
  const [radioMetros, setRadioMetros] = useState(500)
  const [puntoBusqueda, setPuntoBusqueda] = useState(CENTRO_INICIAL)
  const [sagemakerRaw, setSagemakerRaw] = useState(null)
  const [bedrockPlan, setBedrockPlan] = useState(null)
  const [pedidoMetadata, setPedidoMetadata] = useState(null)
  const [comunidad, setComunidad] = useState(null)
  const [ofertasAlimentos, setOfertasAlimentos] = useState([])
  const [usuarioActual, setUsuarioActual] = useState(null)
  const [statusNotice, setStatusNotice] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const cargarAlimentos = useCallback(async (punto, radio) => {
    try {
      const res = await getAlimentos({
        lat: punto.lat,
        lng: punto.lng,
        radio_metros: radio,
      })
      setOfertasAlimentos(res.ofertas || [])
    } catch {
      // mantiene ofertas previas
    }
  }, [])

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
      } catch (err) {
        setError(`No se pudo conectar con la API (${err.message}).`)
      } finally {
        setLoading(false)
      }
    },
    [puntoBusqueda, radioMetros]
  )

  useEffect(() => {
    async function init() {
      let puntoInit = CENTRO_INICIAL
      try {
        const estado = await getEstadoComunidad()
        setComunidad(estado)
        if (estado?.usuarios?.length) {
          setUsuarioActual(estado.usuarios[0])
        }
        if (estado?.barrio?.centro) {
          puntoInit = {
            lat: estado.barrio.centro.lat,
            lng: estado.barrio.centro.lng,
            direccion: `Centro ${estado.barrio.nombre || 'Barrio'}`,
          }
          setPuntoBusqueda(puntoInit)
        }
      } catch {
        // backend offline
      }
      await Promise.all([
        cargarAlimentos(puntoInit, 500),
        ejecutarSimulacion(ESCENARIOS_DEMO[0].contexto, ESCENARIOS_DEMO[0].id, puntoInit, 500),
      ])
    }
    init()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const handleChangeRadio = (nuevoRadio) => {
    setRadioMetros(nuevoRadio)
    cargarAlimentos(puntoBusqueda, nuevoRadio)
    ejecutarSimulacion(contexto, activeScenarioId, puntoBusqueda, nuevoRadio)
  }

  const handleSelectPunto = (nuevoPunto) => {
    setPuntoBusqueda(nuevoPunto)
    cargarAlimentos(nuevoPunto, radioMetros)
    ejecutarSimulacion(contexto, activeScenarioId, nuevoPunto, radioMetros)
  }

  const handleSelectScenario = (escenario) => {
    setContexto(escenario.contexto)
    ejecutarSimulacion(escenario.contexto, escenario.id, puntoBusqueda, radioMetros)
  }

  const handleGuardarPerfil = async (datos) => {
    setLoading(true)
    setError(null)
    try {
      const res = await guardarUsuario(datos)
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
        voluntario_telefono: vol.telefono || '',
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
      if (res.estado_comunidad) setComunidad(res.estado_comunidad)
      const amCount = res.adultos_mayores_en_zona?.length || 0
      setStatusNotice(
        `Alerta (${res.emergencia.etiqueta}) difundida. ${amCount} adultos mayores priorizados en zona.`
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

  return (
    <BrowserRouter>
      <Routes>
        <Route
          path="/"
          element={
            <UberCommunityPage
              comunidad={comunidad}
              ofertasAlimentos={ofertasAlimentos}
              usuarioActual={usuarioActual}
              onCambiarUsuario={(u) => {
                setUsuarioActual(u)
                setStatusNotice(`Sesión cambiada a ${u.nombre}`)
              }}
              onGuardarPerfil={handleGuardarPerfil}
              puntoBusqueda={puntoBusqueda}
              onSelectPunto={handleSelectPunto}
              radioMetros={radioMetros}
              onChangeRadio={handleChangeRadio}
              onPublicarAlimento={handlePublicarAlimento}
              onSolicitarAlimento={handleSolicitarAlimento}
              onCrearRequerimiento={handleCrearRequerimiento}
              onResponderMatch={handleResponderMatch}
              onFinalizarYCalificar={handleFinalizarYCalificar}
              onCrearEmergencia={handleCrearEmergencia}
              onResolverEmergencia={handleResolverEmergencia}
              easyRead={easyRead}
              onToggleEasyRead={() => setEasyRead((v) => !v)}
              loading={loading}
              notice={statusNotice}
              error={error}
            />
          }
        />
        <Route
          path="/arquitecto"
          element={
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
              onResolverEmergencia={handleResolverEmergencia}
              loading={loading}
            />
          }
        />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  )
}
