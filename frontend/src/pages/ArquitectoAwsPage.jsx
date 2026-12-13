import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { BrandMark } from '../components/BrandLogo'
import {
  Activity,
  ArrowLeft,
  ArrowRight,
  BarChart3,
  Briefcase,
  CloudUpload,
  Code2,
  Cpu,
  Database,
  Eye,
  HeartHandshake,
  LogOut,
  MapPin,
  Play,
  RotateCcw,
  Sparkles,
  Star,
  Utensils,
} from 'lucide-react'
import BandejaMatches from '../components/BandejaMatches'
import BedrockCopilot from '../components/BedrockCopilot'
import CommunityDirectory from '../components/CommunityDirectory'
import ContextControls from '../components/ContextControls'
import EmergenciasBanner from '../components/EmergenciasBanner'
import MapaComunitario from '../components/MapaComunitario'
import SageMakerCard from '../components/SageMakerCard'
import ScenarioBar from '../components/ScenarioBar'
import { ESCENARIOS_DEMO } from '../data/escenarios'
import { generarAwsExport, getAwsExportResumen } from '../services/api'
import { calcularKpisComunidad } from '../utils/impacto'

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
  onConfirmarControlEmergencia,
  onEstoyASalvo,
  onResolverEmergencia,
  onReiniciarDemo,
  onLogout,
  wsConnected,
  loading,
}) {
  const [showPrompt, setShowPrompt] = useState(false)
  const [awsResumen, setAwsResumen] = useState(null)
  const [exportManifest, setExportManifest] = useState(null)
  const [exportBusy, setExportBusy] = useState(false)
  const [flowStep, setFlowStep] = useState(0)
  const matches = comunidad?.matches || []
  const emergencias = comunidad?.emergencias_activas || []
  const metricasModelo = sagemakerRaw?.metricas_modelo || null
  const kpis = calcularKpisComunidad(comunidad)

  const handleEjecutarFlujoDemo = async () => {
    setFlowStep(1)
    await new Promise((r) => setTimeout(r, 320))
    setFlowStep(2)
    await onSelectScenario(ESCENARIOS_DEMO[0])
    setFlowStep(3)
  }

  useEffect(() => {
    getAwsExportResumen()
      .then((res) => setAwsResumen(res))
      .catch(() => {})
  }, [comunidad])

  const handleGenerarExport = async () => {
    setExportBusy(true)
    try {
      const res = await generarAwsExport()
      setExportManifest(res.manifest)
    } finally {
      setExportBusy(false)
    }
  }

  const promptSimuladoBedrock = {
    modelId: 'us.amazon.nova-lite-v1:0',
    system:
      'Eres BarrioVivo AI, copiloto comunitario cálido y práctico. Traduce probabilidades numéricas de SageMaker en emparejamientos humanos y mensajes WhatsApp claros.',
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
            <BrandMark size="sm" />
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h1 className="text-base font-extrabold sm:text-lg">
                  Vista Arquitecto AWS — BarrioVivo AI
                </h1>
                <span className="inline-flex items-center gap-1 rounded-full bg-sky-500/20 px-2.5 py-0.5 text-[11px] font-bold text-sky-300">
                  <Sparkles className="h-3 w-3" />
                  SageMaker + Bedrock + DynamoDB
                </span>
                <span className="rounded-full bg-slate-800 px-2 py-0.5 text-[10px] font-bold text-slate-300">
                  AWS SAM: infra/template.yaml
                </span>
                {wsConnected && (
                  <span className="rounded-full bg-emerald-500/20 px-2 py-0.5 text-[10px] font-bold text-emerald-300">
                    ● WS /ws/barrio
                  </span>
                )}
              </div>
              <p className="text-xs text-slate-400">
                Panel técnico para jueces: 3 Escenarios Demo, Métricas ML, Salida Cruda y Prompt
                Prescriptivo
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              disabled={loading}
              onClick={onReiniciarDemo}
              className="inline-flex items-center gap-1.5 rounded-xl border border-amber-500/40 bg-amber-500/15 px-3 py-2 text-xs font-bold text-amber-200 hover:bg-amber-500/25 disabled:opacity-50"
            >
              <RotateCcw className="h-4 w-4" />
              Reiniciar Demo
            </button>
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
            {onLogout && (
              <button
                type="button"
                onClick={onLogout}
                className="inline-flex items-center gap-1.5 rounded-xl border border-rose-500/40 bg-rose-500/15 px-3 py-2 text-xs font-bold text-rose-200 hover:bg-rose-500/25"
              >
                <LogOut className="h-4 w-4" />
                Salir
              </button>
            )}
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-4 pt-6 sm:px-6">
        {/* Tablero de Impacto Comunitario en Vivo */}
        <section
          aria-label="Tablero de impacto comunitario en vivo"
          className="mb-6 grid grid-cols-2 gap-3 lg:grid-cols-4"
        >
          <div className="rounded-2xl border border-emerald-200 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-bold text-emerald-800">
              <span>Raciones / alimentos compartidos</span>
              <Utensils className="h-4 w-4 text-emerald-600" />
            </div>
            <p className="mt-1.5 text-2xl font-extrabold text-slate-900">
              {kpis.racionesCompartidas}
            </p>
          </div>
          <div className="rounded-2xl border border-rose-200 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-bold text-rose-800">
              <span>Adultos mayores acompañados</span>
              <HeartHandshake className="h-4 w-4 text-rose-600" />
            </div>
            <p className="mt-1.5 text-2xl font-extrabold text-slate-900">
              {kpis.adultosAcompanados}
            </p>
          </div>
          <div className="rounded-2xl border border-indigo-200 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-bold text-indigo-800">
              <span>Oficios y trabajos coordinados</span>
              <Briefcase className="h-4 w-4 text-indigo-600" />
            </div>
            <p className="mt-1.5 text-2xl font-extrabold text-slate-900">
              {kpis.oficiosTrabajos}
            </p>
          </div>
          <div className="rounded-2xl border border-amber-200 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-bold text-amber-800">
              <span>Confianza promedio del barrio</span>
              <Star className="h-4 w-4 fill-amber-400 text-amber-500" />
            </div>
            <p className="mt-1.5 text-2xl font-extrabold text-slate-900">
              ★ {kpis.promedioConfianza} / 5.0
            </p>
          </div>
        </section>

        {/* Contraste Visual Reto 1: De Número Frío a Acción Humana (3 bloques conectados) */}
        <section
          aria-label="Flujo Reto 1 de número frío a acción humana"
          className="mb-6 rounded-2xl border border-sky-200 bg-white p-5 shadow-sm"
        >
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
            <div>
              <div className="flex items-center gap-2">
                <Activity className="h-5 w-5 text-sky-600" />
                <h2 className="text-sm font-extrabold uppercase tracking-wide text-slate-900 sm:text-base">
                  Reto 1: De Número Frío a Acción Humana (SageMaker → Bedrock)
                </h2>
              </div>
              <p className="mt-0.5 text-xs text-slate-600">
                Flujo completo en vivo desde el contexto geográfico del barrio hasta el mensaje
                listo para ayudar a un vecino.
              </p>
            </div>
            <button
              type="button"
              disabled={loading}
              onClick={handleEjecutarFlujoDemo}
              className="inline-flex min-h-[42px] items-center gap-2 rounded-xl bg-slate-900 px-4 py-2 text-xs font-extrabold text-white shadow-sm transition hover:bg-emerald-600 disabled:opacity-50"
            >
              <Play className="h-4 w-4" />
              {loading ? 'Ejecutando flujo...' : 'Ejecutar flujo completo de demo'}
            </button>
          </div>

          <div className="grid grid-cols-1 items-stretch gap-3 lg:grid-cols-11">
            {/* Paso 1 */}
            <div
              className={`rounded-2xl border p-4 transition lg:col-span-3 ${
                flowStep === 1
                  ? 'border-sky-500 bg-sky-50 ring-2 ring-sky-200'
                  : 'border-slate-200 bg-slate-50'
              }`}
            >
              <span className="inline-flex items-center gap-1 rounded-full bg-slate-900 px-2.5 py-0.5 text-[10px] font-extrabold text-white">
                <MapPin className="h-3 w-3" /> PASO 1 · CONTEXTO + GEO
              </span>
              <h3 className="mt-2 text-sm font-extrabold text-slate-900">
                Barrio y Radio Haversine
              </h3>
              <p className="mt-1 text-xs text-slate-600">
                Temp: <strong>{contexto.temperatura}°C</strong> · Lluvia:{' '}
                <strong>{contexto.lluvia ? 'Sí' : 'No'}</strong> · Hora:{' '}
                <strong>{contexto.hora_del_dia}:00</strong>
              </p>
              <p className="mt-1 text-xs font-semibold text-sky-800">
                Radio activo: {radioMetros} m ({puntoBusqueda?.direccion})
              </p>
            </div>

            <div className="hidden items-center justify-center lg:flex">
              <ArrowRight className="h-6 w-6 text-sky-500" />
            </div>

            {/* Paso 2 */}
            <div
              className={`rounded-2xl border p-4 transition lg:col-span-3 ${
                flowStep === 2
                  ? 'border-amber-400 bg-slate-900 text-white ring-2 ring-amber-300'
                  : 'border-slate-800 bg-slate-900 text-slate-100'
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="inline-flex items-center gap-1 rounded-full bg-sky-500/20 px-2.5 py-0.5 text-[10px] font-extrabold text-sky-300">
                  <Cpu className="h-3 w-3" /> PASO 2 · AMAZON SAGEMAKER
                </span>
                <span className="shrink-0 whitespace-nowrap font-mono text-[10px] font-bold text-emerald-300">
                  {sagemakerRaw?.modo_ml === 'live' ? 'LIVE' : 'LOCAL'} ·{' '}
                  {sagemakerRaw?.latencia_ms ?? '--'} ms
                </span>
              </div>
              <h3 className="mt-2 text-sm font-extrabold text-white">Salida Numérica Cruda</h3>
              {sagemakerRaw ? (
                <div className="mt-1.5 space-y-1 font-mono text-[11px] text-emerald-300">
                  <p>mayor: {(sagemakerRaw.prob_asistencia_mayor * 100).toFixed(1)}%</p>
                  <p>alimentos: {(sagemakerRaw.prob_excedente_alimentos * 100).toFixed(1)}%</p>
                  <p>oficios: {(sagemakerRaw.prob_demanda_oficios * 100).toFixed(1)}%</p>
                </div>
              ) : (
                <p className="mt-1 text-xs text-slate-400">Calculando probabilidades...</p>
              )}
            </div>

            <div className="hidden items-center justify-center lg:flex">
              <ArrowRight className="h-6 w-6 text-orange-500" />
            </div>

            {/* Paso 3 */}
            <div
              className={`rounded-2xl border p-4 transition lg:col-span-3 ${
                flowStep === 3
                  ? 'border-orange-500 bg-orange-50 ring-2 ring-orange-200'
                  : 'border-amber-200 bg-amber-50/50'
              }`}
            >
              <span className="inline-flex items-center gap-1 rounded-full bg-orange-600 px-2.5 py-0.5 text-[10px] font-extrabold text-white">
                <Sparkles className="h-3 w-3" /> PASO 3 · AMAZON BEDROCK
              </span>
              <h3 className="mt-2 text-sm font-extrabold text-slate-900">
                Acción Humana Prescriptiva
              </h3>
              <p className="mt-1 line-clamp-3 text-xs text-slate-700">
                {bedrockPlan?.resumen_ejecutivo ||
                  'Emparejamiento determinista + mensaje WhatsApp cálido + protocolo preventivo.'}
              </p>
              {bedrockPlan?.acciones_recomendadas?.[0]?.voluntario_asignado && (
                <p className="mt-1.5 text-[11px] font-extrabold text-emerald-800">
                  ✓ Match:{' '}
                  {bedrockPlan.acciones_recomendadas[0].voluntario_asignado.nombre} (a{' '}
                  {bedrockPlan.acciones_recomendadas[0].voluntario_asignado.distancia_metros} m)
                </p>
              )}
            </div>
          </div>
        </section>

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

        {/* Métricas reales del modelo ML entrenado */}
        {metricasModelo && (
          <section className="mb-6 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <BarChart3 className="h-5 w-5 text-sky-600" />
                <h2 className="text-sm font-extrabold text-slate-900">
                  Métricas Reales del Modelo ML (GradientBoostingClassifier · Test Set 20% de 2.500 registros)
                </h2>
              </div>
              <span className="font-mono text-xs text-slate-500">
                backend/ml/modelo_comunitario.joblib
              </span>
            </div>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {Object.entries(metricasModelo).map(([nombre, vals]) => (
                <div key={nombre} className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                  <p className="text-xs font-extrabold text-slate-900">{nombre}</p>
                  <div className="mt-1.5 flex flex-wrap gap-2 font-mono text-[11px] text-slate-700">
                    {vals.accuracy != null && (
                      <span className="rounded bg-white px-2 py-0.5 shadow-sm">
                        Acc: <strong>{(vals.accuracy * 100).toFixed(1)}%</strong>
                      </span>
                    )}
                    {vals.f1 != null && (
                      <span className="rounded bg-white px-2 py-0.5 shadow-sm">
                        F1: <strong>{(vals.f1 * 100).toFixed(1)}%</strong>
                      </span>
                    )}
                    {vals.f1_macro != null && (
                      <span className="rounded bg-white px-2 py-0.5 shadow-sm">
                        F1-M: <strong>{(vals.f1_macro * 100).toFixed(1)}%</strong>
                      </span>
                    )}
                    {vals.roc_auc != null && (
                      <span className="rounded bg-white px-2 py-0.5 shadow-sm">
                        AUC: <strong>{vals.roc_auc.toFixed(3)}</strong>
                      </span>
                    )}
                  </div>
                </div>
              ))}
            </div>
            <p className="mt-3 rounded-xl border border-sky-200 bg-sky-50 px-3 py-2 text-xs text-sky-950">
              <strong>Transparencia ML:</strong>{' '}
              {sagemakerRaw?.nota_datos ||
                'Métricas calculadas sobre un dataset sintético de 2.500 registros generado con reglas conocidas. En producción se reentrena con datos históricos reales en Amazon SageMaker.'}
            </p>
          </section>
        )}

        {/* Modelo Relacional & Exportación AWS */}
        {awsResumen && (
          <section className="mb-6 rounded-2xl border border-emerald-200 bg-white p-4 shadow-sm">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Database className="h-5 w-5 text-emerald-600" />
                <h2 className="text-sm font-extrabold text-slate-900">
                  Modelo Relacional Local ({awsResumen.motor_activo?.toUpperCase()}) &amp; Exportación a AWS
                </h2>
                <span
                  className={`rounded-full px-2 py-0.5 text-[11px] font-extrabold ${
                    awsResumen.integridad_fk_ok
                      ? 'bg-emerald-100 text-emerald-800'
                      : 'bg-rose-100 text-rose-800'
                  }`}
                >
                  {awsResumen.integridad_fk_ok ? 'FK Integrity OK' : 'FK Error'}
                </span>
              </div>

              <button
                type="button"
                disabled={exportBusy}
                onClick={handleGenerarExport}
                className="inline-flex items-center gap-1.5 rounded-xl bg-slate-900 px-3.5 py-2 text-xs font-extrabold text-white hover:bg-emerald-600 disabled:opacity-50"
              >
                <CloudUpload className="h-4 w-4" />
                {exportBusy
                  ? 'Exportando...'
                  : 'Generar Paquete AWS (RDS + DynamoDB + Cognito + S3)'}
              </button>
            </div>

            <div className="grid grid-cols-2 gap-2 sm:grid-cols-4 lg:grid-cols-6">
              {Object.entries(awsResumen.tablas || {}).map(([tabla, count]) => (
                <div key={tabla} className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2">
                  <p className="truncate font-mono text-[11px] text-slate-600">{tabla}</p>
                  <p className="text-sm font-extrabold text-slate-900">{count} filas</p>
                </div>
              ))}
            </div>

            {exportManifest && (
              <div className="mt-3 rounded-xl border border-emerald-300 bg-emerald-50 p-3 text-xs text-emerald-950">
                <p className="font-extrabold">
                  Paquete AWS generado en <code>infra/exports/</code>:
                </p>
                <ul className="mt-1 list-disc space-y-0.5 pl-5 font-mono text-[11px]">
                  <li>RDS PostgreSQL: infra/exports/rds_aurora_postgres_seed.sql</li>
                  <li>DynamoDB: infra/exports/dynamodb_batch_write.json</li>
                  <li>Amazon Cognito: infra/exports/cognito_users_import.csv</li>
                  <li>Amazon S3: infra/exports/s3_uploads_manifest.json</li>
                  <li>Manifiesto: infra/exports/aws_migration_manifest.json</li>
                </ul>
              </div>
            )}
          </section>
        )}

        <EmergenciasBanner
          emergencias={emergencias}
          puntoBusqueda={puntoBusqueda}
          onSelectPunto={onSelectPunto}
          onCrearEmergencia={onCrearEmergencia}
          onConfirmarControlEmergencia={onConfirmarControlEmergencia}
          onEstoyASalvo={onEstoyASalvo}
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
