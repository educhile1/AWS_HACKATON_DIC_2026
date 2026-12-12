import { Cpu, Terminal } from 'lucide-react'

function ProbabilityBar({ label, value, colorClass }) {
  const pct = Math.round((value || 0) * 100)
  return (
    <div>
      <div className="mb-1 flex items-center justify-between text-xs">
        <span className="font-mono text-slate-300">{label}</span>
        <span className="font-mono font-bold text-white">
          {(value ?? 0).toFixed(4)} ({pct}%)
        </span>
      </div>
      <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-800">
        <div
          className={`h-full rounded-full transition-all duration-500 ${colorClass}`}
          style={{ width: `${Math.max(4, pct)}%` }}
        />
      </div>
    </div>
  )
}

export default function SageMakerCard({ sagemakerRaw }) {
  if (!sagemakerRaw) return null

  return (
    <section
      aria-label="Salida cruda del modelo predictivo Amazon SageMaker"
      className="rounded-2xl border border-slate-800 bg-slate-900 p-5 text-slate-100 shadow-lg"
    >
      <div className="mb-4 flex flex-wrap items-start justify-between gap-2">
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-sky-500/20 text-sky-400">
            <Cpu className="h-5 w-5" />
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="text-sm font-extrabold uppercase tracking-wide text-white">
                Salida Cruda — Amazon SageMaker
              </h2>
              <span
                className={`rounded-full px-2 py-0.5 font-mono text-[10px] font-extrabold uppercase ${
                  sagemakerRaw.modo_ml === 'live'
                    ? 'bg-emerald-500/20 text-emerald-300'
                    : sagemakerRaw.modo_ml?.includes('fallback')
                      ? 'bg-amber-500/20 text-amber-300'
                      : 'bg-sky-500/20 text-sky-300'
                }`}
              >
                {sagemakerRaw.modo_ml === 'live'
                  ? 'LIVE'
                  : sagemakerRaw.modo_ml?.includes('fallback')
                    ? 'FALLBACK'
                    : 'LOCAL'}
              </span>
            </div>
            <p className="font-mono text-[11px] text-slate-400">
              {sagemakerRaw.endpoint_simulado} · {sagemakerRaw.latencia_ms} ms
            </p>
          </div>
        </div>

        <div className="rounded-xl border border-sky-500/40 bg-sky-500/15 px-3 py-1.5 text-right">
          <p className="text-[10px] font-semibold uppercase tracking-wider text-sky-300">
            Índice Prioridad Global
          </p>
          <p className="font-mono text-lg font-extrabold text-white">
            {sagemakerRaw.indice_prioridad_global} / 100
          </p>
        </div>
      </div>

      {/* Barras numéricas */}
      <div className="space-y-3 rounded-xl border border-slate-800 bg-slate-950/60 p-3.5">
        <ProbabilityBar
          label="prob_asistencia_mayor"
          value={sagemakerRaw.prob_asistencia_mayor}
          colorClass="bg-rose-500"
        />
        <ProbabilityBar
          label="prob_excedente_alimentos"
          value={sagemakerRaw.prob_excedente_alimentos}
          colorClass="bg-emerald-500"
        />
        <ProbabilityBar
          label="prob_demanda_oficios"
          value={sagemakerRaw.prob_demanda_oficios}
          colorClass="bg-amber-400"
        />
      </div>

      <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-xs">
        <span className="text-slate-400">
          Categoría dominante:{' '}
          <strong className="font-semibold text-amber-300">
            {sagemakerRaw.categoria_dominante}
          </strong>
        </span>
        <span className="font-mono text-slate-400">
          umbral={sagemakerRaw.umbral_activacion ?? 0.45}
        </span>
      </div>

      {/* JSON técnico */}
      <div className="mt-3.5">
        <div className="mb-1.5 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
          <Terminal className="h-3.5 w-3.5" />
          Payload JSON Predictivo (sin procesar para usuario final)
        </div>
        <pre className="max-h-56 overflow-auto rounded-xl border border-slate-800 bg-black/50 p-3 font-mono text-[11px] leading-relaxed text-emerald-300">
          {JSON.stringify(
            {
              prob_asistencia_mayor: sagemakerRaw.prob_asistencia_mayor,
              prob_excedente_alimentos: sagemakerRaw.prob_excedente_alimentos,
              prob_demanda_oficios: sagemakerRaw.prob_demanda_oficios,
              indice_prioridad_global: sagemakerRaw.indice_prioridad_global,
              categoria_dominante: sagemakerRaw.categoria_dominante,
              pilares_activados: sagemakerRaw.pilares_activados,
            },
            null,
            2
          )}
        </pre>
      </div>
    </section>
  )
}
