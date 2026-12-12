import { useCallback, useEffect, useState } from 'react'
import { AlertCircle } from 'lucide-react'
import BedrockCopilot from './components/BedrockCopilot'
import CommunityDirectory from './components/CommunityDirectory'
import ContextControls from './components/ContextControls'
import Header from './components/Header'
import MapaComunitario from './components/MapaComunitario'
import SageMakerCard from './components/SageMakerCard'
import ScenarioBar from './components/ScenarioBar'
import { ESCENARIOS_DEMO } from './data/escenarios'
import {
  coordinarAccion,
  crearRequerimiento,
  enviarPedidoLibre,
  getEstadoComunidad,
  simularCopiloto,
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
  const [coordinatedIds, setCoordinatedIds] = useState({})
  const [coordinatingId, setCoordinatingId] = useState(null)
  const [loading, setLoading] = useState(false)
  const [backendOnline, setBackendOnline] = useState(false)
  const [error, setError] = useState(null)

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
        setError(
          `No se pudo conectar con la API de FastAPI (${err.message}). Verifica que el backend esté corriendo en http://localhost:8000.`
        )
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
        setBackendOnline(true)
        if (estado?.barrio?.centro) {
          puntoInit = {
            lat: estado.barrio.centro.lat,
            lng: estado.barrio.centro.lng,
            direccion: `Centro ${estado.barrio.nombre || 'Barrio'}`,
          }
          setPuntoBusqueda(puntoInit)
        }
      } catch {
        setBackendOnline(false)
      }
      await ejecutarSimulacion(ESCENARIOS_DEMO[0].contexto, ESCENARIOS_DEMO[0].id, puntoInit, 500)
    }
    init()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const handleSelectScenario = (escenario) => {
    setContexto(escenario.contexto)
    ejecutarSimulacion(escenario.contexto, escenario.id, puntoBusqueda, radioMetros)
  }

  const handleChangeRadio = (nuevoRadio) => {
    setRadioMetros(nuevoRadio)
    ejecutarSimulacion(contexto, activeScenarioId, puntoBusqueda, nuevoRadio)
  }

  const handleSelectPunto = (nuevoPunto) => {
    setPuntoBusqueda(nuevoPunto)
    ejecutarSimulacion(contexto, activeScenarioId, nuevoPunto, radioMetros)
  }

  const handleEnviarPedidoLibre = async (texto) => {
    setLoading(true)
    setError(null)
    setActiveScenarioId(null)
    try {
      const data = await enviarPedidoLibre(texto, {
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
      if (data.estado_comunidad) {
        setComunidad(data.estado_comunidad)
      }
      setBackendOnline(true)
    } catch (err) {
      setError(`Error al procesar pedido libre: ${err.message}`)
    } finally {
      setLoading(false)
    }
  }

  const handleCrearRequerimiento = async (payload) => {
    setLoading(true)
    setError(null)
    setActiveScenarioId(null)
    try {
      const data = await crearRequerimiento(payload)
      setSagemakerRaw(data.sagemaker_raw)
      setBedrockPlan(data.bedrock_plan)
      setPedidoMetadata({
        texto_original: payload.descripcion,
        tipo_mensaje: `Requerimiento Geolocalizado (${payload.pilar})`,
        pilares_detectados: [payload.pilar],
      })
      if (data.estado_comunidad) {
        setComunidad(data.estado_comunidad)
      }
      setBackendOnline(true)
    } catch (err) {
      setError(`Error al crear requerimiento geolocalizado: ${err.message}`)
    } finally {
      setLoading(false)
    }
  }

  const handleCoordinar = async (accion) => {
    setCoordinatingId(accion.id)
    setError(null)
    try {
      const res = await coordinarAccion({
        accion_id: accion.id,
        solicitud_id: accion.solicitud_id,
        pilar: accion.pilar,
        titulo: accion.titulo,
        voluntario_id: accion.voluntario_asignado?.id,
        voluntario_nombre: accion.voluntario_asignado?.nombre || 'Voluntario asignado',
        destinatario: accion.destinatario_o_comercio?.nombre || 'Vecino/a',
        mensaje_enviado: accion.mensaje_whatsapp,
        canal: accion.canal_sugerido || 'WhatsApp',
      })
      setCoordinatedIds((prev) => ({ ...prev, [accion.id]: true }))
      if (res.estado_comunidad) {
        setComunidad(res.estado_comunidad)
      }
    } catch (err) {
      setError(`No se pudo activar la coordinación: ${err.message}`)
    } finally {
      setCoordinatingId(null)
    }
  }

  return (
    <div className={`min-h-screen bg-amber-50/40 pb-12 ${easyRead ? 'easy-read' : ''}`}>
      <Header
        easyRead={easyRead}
        onToggleEasyRead={() => setEasyRead((v) => !v)}
        backendOnline={backendOnline}
        barrioNombre={comunidad?.barrio?.nombre}
      />

      <main className="mx-auto max-w-7xl px-4 pt-6 sm:px-6">
        {error && (
          <div className="mb-5 flex items-center gap-2.5 rounded-2xl border border-rose-300 bg-rose-50 px-4 py-3 text-sm font-medium text-rose-900">
            <AlertCircle className="h-5 w-5 shrink-0 text-rose-600" />
            <span>{error}</span>
          </div>
        )}

        <ScenarioBar
          activeScenarioId={activeScenarioId}
          onSelectScenario={handleSelectScenario}
          loading={loading}
        />

        <MapaComunitario
          comunidad={comunidad}
          bedrockPlan={bedrockPlan}
          puntoBusqueda={puntoBusqueda}
          radioMetros={radioMetros}
          onChangeRadio={handleChangeRadio}
          onSelectPunto={handleSelectPunto}
          onCrearRequerimiento={handleCrearRequerimiento}
          loading={loading}
        />

        {/* Layout principal en 2 columnas */}
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          {/* Columna Izquierda: Contexto + Salida Cruda SageMaker */}
          <div className="space-y-5 lg:col-span-5">
            <ContextControls
              contexto={contexto}
              onChangeContexto={setContexto}
              onSimular={(ctx) => ejecutarSimulacion(ctx, null, puntoBusqueda, radioMetros)}
              onEnviarPedidoLibre={handleEnviarPedidoLibre}
              loading={loading}
            />
            <SageMakerCard sagemakerRaw={sagemakerRaw} />
          </div>

          {/* Columna Derecha: Copiloto Bedrock + Directorio */}
          <div className="lg:col-span-7">
            <BedrockCopilot
              bedrockPlan={bedrockPlan}
              coordinatedIds={coordinatedIds}
              onCoordinar={handleCoordinar}
              coordinatingId={coordinatingId}
              pedidoMetadata={pedidoMetadata}
            />
            <CommunityDirectory comunidad={comunidad} />
          </div>
        </div>
      </main>
    </div>
  )
}
