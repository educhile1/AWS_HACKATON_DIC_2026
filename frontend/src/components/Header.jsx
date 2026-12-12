import { Eye, HeartHandshake, Sparkles, Wifi, WifiOff } from 'lucide-react'

export default function Header({ easyRead, onToggleEasyRead, backendOnline, barrioNombre }) {
  return (
    <header className="sticky top-0 z-30 border-b border-amber-200/80 bg-white/95 backdrop-blur-md">
      <div className="mx-auto flex max-w-7xl flex-col gap-3 px-4 py-3.5 sm:flex-row sm:items-center sm:justify-between sm:px-6">
        <div className="flex items-center gap-3.5">
          <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-gradient-to-br from-orange-500 to-amber-600 text-white shadow-md shadow-orange-200">
            <HeartHandshake className="h-6 w-6" />
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-xl font-extrabold tracking-tight text-slate-900 sm:text-2xl">
                NexoVecinal AI
              </h1>
              <span className="inline-flex items-center gap-1.5 rounded-full border border-sky-200 bg-sky-50 px-2.5 py-0.5 text-xs font-semibold text-sky-800">
                <Sparkles className="h-3.5 w-3.5 text-sky-600" />
                Powered by AWS Architecture (SageMaker + Bedrock)
              </span>
            </div>
            <p className="text-xs text-slate-600 sm:text-sm">
              Copiloto comunitario de apoyo mutuo · {barrioNombre || 'Villa Esperanza Norte'}
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <span
            className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold ${
              backendOnline
                ? 'border border-emerald-200 bg-emerald-50 text-emerald-700'
                : 'border border-rose-200 bg-rose-50 text-rose-700'
            }`}
          >
            {backendOnline ? <Wifi className="h-3.5 w-3.5" /> : <WifiOff className="h-3.5 w-3.5" />}
            {backendOnline ? 'API Local Conectada' : 'API Desconectada'}
          </span>

          <button
            type="button"
            onClick={onToggleEasyRead}
            aria-pressed={easyRead}
            className={`inline-flex items-center gap-2 rounded-xl border px-3.5 py-2 text-xs font-bold transition-all sm:text-sm ${
              easyRead
                ? 'border-amber-600 bg-amber-600 text-white shadow-sm'
                : 'border-slate-300 bg-slate-50 text-slate-700 hover:border-amber-400 hover:bg-amber-50'
            }`}
          >
            <Eye className="h-4 w-4" />
            <span>Modo Lectura Fácil (Letra Grande): {easyRead ? 'ON' : 'OFF'}</span>
          </button>
        </div>
      </div>
    </header>
  )
}
