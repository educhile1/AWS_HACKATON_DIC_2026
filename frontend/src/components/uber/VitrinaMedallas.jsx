import { useId } from 'react'
import { CheckCircle2, Lock, Sparkles, Trophy } from 'lucide-react'
import { calcularProgresoVecino, enriquecerGamificacion } from '../../utils/insignias'

function EscudoRangoSvg({ rango }) {
  const uid = useId().replace(/:/g, '')
  const gradId = `rank-grad-${uid}`

  return (
    <div className="relative flex h-12 w-12 shrink-0 items-center justify-center">
      <svg viewBox="0 0 48 48" className="h-12 w-12 drop-shadow-md" aria-hidden="true">
        <defs>
          <linearGradient id={gradId} x1="6" y1="4" x2="42" y2="44" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor={rango.shieldFrom || '#fde047'} />
            <stop offset="100%" stopColor={rango.shieldTo || '#ca8a04'} />
          </linearGradient>
        </defs>
        <path
          d="M24 3L41 10.5V23C41 33.4 33.9 41.3 24 45C14.1 41.3 7 33.4 7 23V10.5L24 3Z"
          fill={`url(#${gradId})`}
          stroke="white"
          strokeOpacity="0.65"
          strokeWidth="2"
        />
      </svg>
      <span className="absolute text-lg" aria-hidden="true">
        {rango.emoji}
      </span>
    </div>
  )
}

export function BadgeRangoVecino({ usuario, resumen = null, comunidad = null, compact = false }) {
  const prog = calcularProgresoVecino(usuario, { resumen, comunidad })
  if (!prog) return null

  return (
    <span
      title={`Nivel ${prog.rango.nivel} · ${prog.rango.nombre} (${prog.rango.titulo}) · ${prog.xp} XP`}
      className={`inline-flex items-center gap-1 whitespace-nowrap rounded-full border px-2 py-0.5 text-[10px] font-extrabold ${prog.rango.pillStyle}`}
    >
      <span aria-hidden="true">{prog.rango.emoji}</span>
      <span>{prog.rango.nombre}</span>
      {!compact && <span className="opacity-75">· Nv.{prog.rango.nivel}</span>}
    </span>
  )
}

export default function VitrinaMedallas({
  usuario,
  resumen = null,
  comunidad = null,
  gamificacionBackend = null,
  cols = 2,
}) {
  const prog =
    enriquecerGamificacion(gamificacionBackend) ||
    calcularProgresoVecino(usuario, { resumen, comunidad })

  if (!prog) return null

  const { rango, siguiente_rango: sig, xp, xp_para_siguiente: faltaXp, progreso_pct: pct } = prog

  return (
    <div className="space-y-3">
      {/* Tarjeta de Rango tipo juego con barra XP */}
      <div
        className={`rounded-2xl border bg-gradient-to-br p-3.5 text-white shadow-md ${rango.cardGradient} ${rango.ringColor}`}
      >
        <div className="flex items-center gap-3">
          <EscudoRangoSvg rango={rango} />
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center justify-between gap-1">
              <span className="inline-flex items-center gap-1 rounded-full bg-white/15 px-2 py-0.5 text-[10px] font-extrabold uppercase tracking-wider text-amber-200">
                <Trophy className="h-3 w-3" />
                Rango Nv. {rango.nivel} · {rango.nombre}
              </span>
              <span className="font-mono text-xs font-extrabold text-emerald-200">{xp} XP</span>
            </div>
            <p className="mt-1 truncate text-sm font-extrabold text-white">{rango.titulo}</p>
            <p className="text-[11px] text-white/80">
              {sig
                ? `Faltan ${faltaXp} XP para ${sig.emoji} ${sig.nombre} (${sig.titulo})`
                : '¡Has alcanzado el rango máximo del barrio!'}
            </p>
          </div>
        </div>

        {/* Barra de progreso hacia el siguiente rango */}
        <div className="mt-2.5">
          <div className="h-2 w-full overflow-hidden rounded-full bg-black/35">
            <div
              className={`h-full rounded-full bg-gradient-to-r transition-all duration-500 ${rango.barGradient}`}
              style={{ width: `${pct}%` }}
            />
          </div>
          <div className="mt-1 flex items-center justify-between text-[10px] font-bold text-white/75">
            <span>{pct}% hacia el próximo rango</span>
            <span>
              {prog.medallas_desbloqueadas}/{prog.total_medallas} medallas desbloqueadas
            </span>
          </div>
        </div>
      </div>

      {/* Vitrina de Medallas Desbloqueables */}
      <div className="rounded-2xl border border-slate-200 bg-white p-3.5">
        <div className="mb-2.5 flex items-center justify-between gap-2">
          <div className="flex items-center gap-1.5 text-xs font-extrabold uppercase tracking-wide text-slate-800">
            <Sparkles className="h-3.5 w-3.5 text-amber-500" />
            Medallas del Barrio
          </div>
          <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-extrabold text-amber-900">
            {prog.medallas_desbloqueadas} / {prog.total_medallas}
          </span>
        </div>

        <div className={`grid gap-2 ${cols === 3 ? 'grid-cols-2 sm:grid-cols-3' : 'grid-cols-2'}`}>
          {prog.medallas.map((m) => {
            const pctMedalla = Math.min(
              100,
              Math.round((Number(m.progreso_actual || 0) / Math.max(1, Number(m.progreso_meta || 1))) * 100)
            )
            return (
              <div
                key={m.id}
                className={`flex flex-col justify-between rounded-xl border p-2.5 transition ${
                  m.desbloqueada
                    ? `${m.accent} shadow-sm`
                    : 'border-dashed border-slate-200 bg-slate-50/80 text-slate-500'
                }`}
              >
                <div className="flex items-start justify-between gap-1">
                  <span
                    className={`text-xl leading-none ${m.desbloqueada ? '' : 'opacity-45 grayscale'}`}
                    aria-hidden="true"
                  >
                    {m.emoji}
                  </span>
                  {m.desbloqueada ? (
                    <span className="inline-flex items-center gap-0.5 rounded-full bg-white/80 px-1.5 py-0.5 text-[9px] font-extrabold text-emerald-700">
                      <CheckCircle2 className="h-2.5 w-2.5" />
                      Activa
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-0.5 rounded-full bg-slate-200/80 px-1.5 py-0.5 text-[9px] font-extrabold text-slate-600">
                      <Lock className="h-2.5 w-2.5" />
                      {m.progreso_actual}/{m.progreso_meta}
                    </span>
                  )}
                </div>

                <div className="mt-1.5">
                  <p className="text-xs font-extrabold leading-tight">{m.nombre}</p>
                  <p className="mt-0.5 text-[10px] leading-snug opacity-80">
                    {m.desbloqueada ? m.descripcion : m.requisito}
                  </p>
                </div>

                {!m.desbloqueada && (
                  <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-slate-200">
                    <div
                      className={`h-full rounded-full ${m.bar}`}
                      style={{ width: `${pctMedalla}%` }}
                    />
                  </div>
                )}
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}
