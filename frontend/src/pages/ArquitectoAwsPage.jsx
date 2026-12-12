import { useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowLeft, Code2, Eye, Sparkles } from 'lucide-react'
import BandejaMatches from '../components/BandejaMatches'
import BedrockCopilot from '../components/BedrockCopilot'
import CommunityDirectory from '../components/CommunityDirectory'
import ContextControls from '../components/ContextControls'
import EmergenciasBanner from '../components/EmergenciasBanner'
import MapaComunitario from '../components/MapaComunitario'
import SageMakerCard from '../components/SageMakerCard'
import ScenarioBar from '../components/ScenarioBar'

export default function ArquitectoAwsPage({
  easyRead,
  onToggleEasyRead,
  activeScenarioId,
  onSelectScenario,
  contexto,
  onChangeContexto,
  onSimular,
  onEnviarPedidoLibre,
  sagemakerRaw,
  bedrockPlan,
  pedidoMetadata,
  comunidad,
  puntoBusqueda,
  radioMetros,
  onChangeRadio,
  onSelectPunto,
  onCrearRequerimiento,
  onProponerMatch,
  onResponderMatch,
  onCrearEmergencia,
  onResolverEmergencia,
  loading,
}) {
  const [showPrompt, setShowPrompt] = useState(false)
  const matches = comunidad?.matches || []
  const emergencias = comunidad?.emergencias_activas || []

  const promptSimuladoBedrock = {
    modelId: 'anthropic.claude-3-5-sonnet-20240620-v1:0',
    system:
      'Eres NexoVecinal AI, copiloto comunitario cálido y práctico. Traduce probabilidades numéricas de SageMaker en emparejamientos humanos y mensajes WhatsApp claros.',
    input_sagemaker: sagemakerRaw
      ? {
          prob_asistencia_mayor: sagemakerRaw.prob_asistencia_mayor,
          prob_excedente_alimentos: sagemakerRaw.prob_excedente_alimentos,
          prob_demanda_oficios: sagemakerRaw.prob_demanda_oficios,
          categoria_dominante: sagemakerRaw.categoria_dominante,
          indice_prioridad_global: sagemakerRaw.indice_prioridad_global,
        }
      : {},
    radio_haversine_m: radioMetros,
  }

  return (
    <div className={`min-h-screen bg-amber-50/40 pb-12 ${easyRead ? 'easy-read' : ''}`}>
      <header className="sticky top-0 z-30 border-b border-slate-200 bg-slate-900 text-white">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3.5 sm:px-6">
          <div className="flex items-center gap-3">
            <Link
              to="/"
              className="inline-flex items-center gap-1.5 rounded-xl bg-white/10 px-3 py-2 text-xs font-extrabold text-white transition hover:bg-white/20"
            >
              <ArrowLeft className="h-4 w-4" />
              Volver a la App (Vista Vecino)
            </Link>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-base font-extrabold sm:text-lg">
                  Vista Arquitecto AWS — NexoVecinal AI
                </h1>
                <span className="inline-flex items-center gap-1 rounded-full bg-sky-500/20 px-2.5 py-0.5 text-[11px] font-bold text-sky-300">
                  <Sparkles className="h-3 w-3" />
                  SageMaker + Bedrock + DynamoDB
                </span>
              </div>
              <p className="text-xs text-slate-400">
                Panel técnico para jueces: 3 Escenarios Demo, Salida Cruda ML y Prompt Prescriptivo
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setShowPrompt((v) => !v)}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-800 px-3 py-2 text-xs font-bold text-slate-200 hover:bg-slate-700"
            >
              <Code2 className="h-4 w-4 text-emerald-400" />
              {showPrompt ? 'Ocultar Prompt Bedrock' : 'Ver Prompt Bedrock'}
            </button>
            <button
              type="button"
              onClick={onToggleEasyRead}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-800 px-3 py-2 text-xs font-bold text-slate-200 hover:bg-slate-700"
            >
              <Eye className="h-4 w-4" />
              Letra Grande: {easyRead ? 'ON' : 'OFF'}
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-4 pt-6 sm:px-6">
        {showPrompt && (
          <div className="mb-6 rounded-2xl border border-slate-800 bg-slate-950 p-4 text-slate-100">
            <p className="mb-2 font-mono text-xs font-bold text-emerald-400">
              Payload enviado a Amazon Bedrock Converse API (simulado en local / BEDROCK_MODE=live):
            </p>
            <pre className="overflow-auto font-mono text-xs leading-relaxed text-sky-200">
              {JSON.stringify(promptSimuladoBedrock, null, 2)}
            </pre>
          </div>
        )}

        <EmergenciasBanner
          emergencias={emergencias}
          puntoBusqueda={puntoBusqueda}
          onCrearEmergencia={onCrearEmergencia}
          onResolverEmergencia={onResolverEmergencia}
          loading={loading}
        />

        <ScenarioBar
          activeScenarioId={activeScenarioId}
          onSelectScenario={onSelectScenario}
          loading={loading}
        />

        <MapaComunitario
          comunidad={comunidad}
          bedrockPlan={bedrockPlan}
          matches={matches}
          puntoBusqueda={puntoBusqueda}
          radioMetros={radioMetros}
          onChangeRadio={onChangeRadio}
          onSelectPunto={onSelectPunto}
          onCrearRequerimiento={onCrearRequerimiento}
          loading={loading}
        />

        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          <div className="space-y-5 lg:col-span-5">
            <ContextControls
              contexto={contexto}
              onChangeContexto={onChangeContexto}
              onSimular={(ctx) => onSimular(ctx, null)}
              onEnviarPedidoLibre={onEnviarPedidoLibre}
              loading={loading}
            />
            <SageMakerCard sagemakerRaw={sagemakerRaw} />
          </div>

          <div className="lg:col-span-7">
            <BedrockCopilot
              bedrockPlan={bedrockPlan}
              matches={matches}
              onProponerMatch={onProponerMatch}
              onResponderMatch={onResponderMatch}
              pedidoMetadata={pedidoMetadata}
            />
            <BandejaMatches matches={matches} onResponderMatch={onResponderMatch} />
            <CommunityDirectory comunidad={comunidad} />
          </div>
        </div>
      </main>
    </div>
  )
}
