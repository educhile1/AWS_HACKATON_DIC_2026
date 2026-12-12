import { CloudRain, Store, Wrench, Zap } from 'lucide-react'
import { ESCENARIOS_DEMO } from '../data/escenarios'

const ICONOS = {
  'lluvia-fria': CloudRain,
  'cierre-comercios': Store,
  'fin-de-semana': Wrench,
}

const ESTILOS_ACTIVOS = {
  rose: 'border-rose-500 bg-rose-50/90 ring-2 ring-rose-200',
  emerald: 'border-emerald-500 bg-emerald-50/90 ring-2 ring-emerald-200',
  amber: 'border-amber-500 bg-amber-50/90 ring-2 ring-amber-200',
}

export default function ScenarioBar({ activeScenarioId, onSelectScenario, loading }) {
  return (
    <section aria-label="Escenarios rápidos de demostración" className="mb-6">
      <div className="mb-2.5 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Zap className="h-4 w-4 text-amber-600" />
          <h2 className="text-sm font-bold uppercase tracking-wider text-slate-700">
            Escenarios de Demo en 1 Clic
          </h2>
        </div>
        <span className="text-xs text-slate-500">
          Simula contexto del barrio → SageMaker predice → Bedrock coordina
        </span>
      </div>

      <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
        {ESCENARIOS_DEMO.map((esc) => {
          const Icon = ICONOS[esc.id] || Zap
          const isActive = activeScenarioId === esc.id

          return (
            <button
              key={esc.id}
              type="button"
              disabled={loading}
              onClick={() => onSelectScenario(esc)}
              className={`group flex items-start gap-3 rounded-2xl border p-3.5 text-left transition-all disabled:opacity-60 ${
                isActive
                  ? ESTILOS_ACTIVOS[esc.accent]
                  : 'border-slate-200 bg-white hover:border-amber-300 hover:bg-amber-50/40'
              }`}
            >
              <div
                className={`mt-0.5 flex h-10 w-10 shrink-0 items-center justify-center rounded-xl ${
                  isActive
                    ? 'bg-slate-900 text-white'
                    : 'bg-slate-100 text-slate-700 group-hover:bg-amber-100 group-hover:text-amber-800'
                }`}
              >
                <Icon className="h-5 w-5" />
              </div>
              <div className="min-w-0 flex-1">
                <span className="inline-block rounded-md bg-slate-900/5 px-2 py-0.5 text-[11px] font-bold text-slate-700">
                  {esc.badge}
                </span>
                <p className="mt-1 font-bold text-slate-900">{esc.titulo}</p>
                <p className="mt-0.5 text-xs text-slate-600">{esc.subtitulo}</p>
              </div>
            </button>
          )
        })}
      </div>
    </section>
  )
}
