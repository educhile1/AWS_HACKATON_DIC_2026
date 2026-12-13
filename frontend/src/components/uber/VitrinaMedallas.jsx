import { useId, useState } from 'react'
import { CheckCircle2, Lock } from 'lucide-react'
import { calcularProgresoVecino, enriquecerGamificacion } from '../../utils/insignias'

/**
 * Ícono SVG vectorial personalizado estilo medalla de perfil de Discord (24x24).
 */
export function MedallaSvg({ id, unlocked = true, size = 24 }) {
  const uid = useId().replace(/:/g, '')
  const g1 = `m1-${id}-${uid}`

  const commonClass = `shrink-0 transition-transform duration-150 ${
    unlocked ? 'drop-shadow-sm' : 'opacity-40 grayscale'
  }`

  if (id === 'primer_paso') {
    return (
      <svg width={size} height={size} viewBox="0 0 24 24" fill="none" className={commonClass} aria-hidden="true">
        <defs>
          <linearGradient id={g1} x1="2" y1="2" x2="22" y2="22" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#38bdf8" />
            <stop offset="100%" stopColor="#0284c7" />
          </linearGradient>
        </defs>
        <path
          d="M12 2L20.5 6.8V17.2L12 22L3.5 17.2V6.8L12 2Z"
          fill={`url(#${g1})`}
          stroke="white"
          strokeOpacity="0.55"
          strokeWidth="1.2"
        />
        <path
          d="M8.4 12.4L10.8 14.8L15.8 9.6"
          stroke="white"
          strokeWidth="2.2"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    )
  }

  if (id === 'chef_solidario') {
    return (
      <svg width={size} height={size} viewBox="0 0 24 24" fill="none" className={commonClass} aria-hidden="true">
        <defs>
          <linearGradient id={g1} x1="2" y1="2" x2="22" y2="22" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#34d399" />
            <stop offset="100%" stopColor="#059669" />
          </linearGradient>
        </defs>
        <circle cx="12" cy="12" r="10" fill={`url(#${g1})`} stroke="white" strokeOpacity="0.55" strokeWidth="1.2" />
        <path
          d="M6.8 12.6H17.2C17 15.6 14.9 17.3 12 17.3C9.1 17.3 7 15.6 6.8 12.6Z"
          fill="white"
        />
        <path
          d="M9.5 10C9.5 8.8 10.3 8.5 10.3 7.4M12 10C12 8.8 12.8 8.5 12.8 7.4M14.5 10C14.5 8.8 15.3 8.5 15.3 7.4"
          stroke="white"
          strokeWidth="1.5"
          strokeLinecap="round"
        />
      </svg>
    )
  }

  if (id === 'corazon_mayor') {
    return (
      <svg width={size} height={size} viewBox="0 0 24 24" fill="none" className={commonClass} aria-hidden="true">
        <defs>
          <linearGradient id={g1} x1="2" y1="2" x2="22" y2="22" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#fb7185" />
            <stop offset="100%" stopColor="#e11d48" />
          </linearGradient>
        </defs>
        <rect x="2.5" y="2.5" width="19" height="19" rx="6" fill={`url(#${g1})`} stroke="white" strokeOpacity="0.55" strokeWidth="1.2" />
        <path
          d="M12 16.9C12 16.9 7 13.8 7 10.5C7 9 8.1 7.9 9.5 7.9C10.5 7.9 11.4 8.5 12 9.4C12.6 8.5 13.5 7.9 14.5 7.9C15.9 7.9 17 9 17 10.5C17 13.8 12 16.9 12 16.9Z"
          fill="white"
        />
      </svg>
    )
  }

  if (id === 'maestro_oficios') {
    return (
      <svg width={size} height={size} viewBox="0 0 24 24" fill="none" className={commonClass} aria-hidden="true">
        <defs>
          <linearGradient id={g1} x1="2" y1="2" x2="22" y2="22" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#818cf8" />
            <stop offset="100%" stopColor="#4f46e5" />
          </linearGradient>
        </defs>
        <path
          d="M12 2L19.8 5.4L21.5 13.6L16.2 20.6H7.8L2.5 13.6L4.2 5.4L12 2Z"
          fill={`url(#${g1})`}
          stroke="white"
          strokeOpacity="0.55"
          strokeWidth="1.2"
        />
        <path
          d="M13.2 6.8L8.4 13H12L10.8 17.5L15.8 11.2H12.2L13.2 6.8Z"
          fill="white"
        />
      </svg>
    )
  }

  if (id === 'escudo_barrio') {
    return (
      <svg width={size} height={size} viewBox="0 0 24 24" fill="none" className={commonClass} aria-hidden="true">
        <defs>
          <linearGradient id={g1} x1="3" y1="2" x2="21" y2="22" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#fbbf24" />
            <stop offset="100%" stopColor="#d97706" />
          </linearGradient>
        </defs>
        <path
          d="M12 2.2L20 5.6V11.8C20 16.8 16.6 20.7 12 22.3C7.4 20.7 4 16.8 4 11.8V5.6L12 2.2Z"
          fill={`url(#${g1})`}
          stroke="white"
          strokeOpacity="0.6"
          strokeWidth="1.2"
        />
        <path
          d="M12 7.2L13.3 10L16.3 10.4L14.1 12.4L14.7 15.4L12 13.9L9.3 15.4L9.9 12.4L7.7 10.4L10.7 10L12 7.2Z"
          fill="white"
        />
      </svg>
    )
  }

  // estrella_barrio (Corona / Nitro-style)
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" className={commonClass} aria-hidden="true">
      <defs>
        <linearGradient id={g1} x1="2" y1="2" x2="22" y2="22" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#c084fc" />
          <stop offset="55%" stopColor="#9333ea" />
          <stop offset="100%" stopColor="#f59e0b" />
        </linearGradient>
      </defs>
      <circle cx="12" cy="12" r="10" fill={`url(#${g1})`} stroke="white" strokeOpacity="0.65" strokeWidth="1.2" />
      <path
        d="M6.8 15.5L8 9.3L10.7 11.6L12 8.2L13.3 11.6L16 9.3L17.2 15.5H6.8Z"
        fill="white"
      />
    </svg>
  )
}

function EscudoRangoMini({ rango, size = 18 }) {
  const uid = useId().replace(/:/g, '')
  const gradId = `rank-mini-${uid}`

  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" className="shrink-0" aria-hidden="true">
      <defs>
        <linearGradient id={gradId} x1="3" y1="2" x2="21" y2="22" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor={rango.shieldFrom || '#fde047'} />
          <stop offset="100%" stopColor={rango.shieldTo || '#ca8a04'} />
        </linearGradient>
      </defs>
      <path
        d="M12 2L20 5.5V11.8C20 16.8 16.6 20.6 12 22.2C7.4 20.6 4 16.8 4 11.8V5.5L12 2Z"
        fill={`url(#${gradId})`}
        stroke="white"
        strokeOpacity="0.7"
        strokeWidth="1.3"
      />
      <circle cx="12" cy="11.5" r="2.6" fill="white" fillOpacity="0.92" />
    </svg>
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
      <EscudoRangoMini rango={prog.rango} size={13} />
      <span>{prog.rango.nombre}</span>
      {!compact && <span className="opacity-70">Nv.{prog.rango.nivel}</span>}
    </span>
  )
}

/**
 * Fila ultra-compacta de mini medallas desbloqueadas (estilo lista de miembros de Discord).
 */
export function MiniMedallasFila({ usuario, comunidad = null, max = 4 }) {
  const prog = calcularProgresoVecino(usuario, { comunidad })
  if (!prog) return null
  const activas = prog.medallas.filter((m) => m.desbloqueada).slice(0, max)
  if (activas.length === 0) return null

  return (
    <span className="inline-flex items-center gap-0.5">
      {activas.map((m) => (
        <span key={m.id} title={`${m.nombre}: ${m.descripcion}`}>
          <MedallaSvg id={m.id} unlocked size={15} />
        </span>
      ))}
    </span>
  )
}

/**
 * Bloque compacto estilo Discord para el perfil:
 * - Bandeja pill horizontal con 6 mini medallas SVG (24px) + popover oscuro en hover/tap.
 * - Barra fina de rango y XP sin ocupar espacio vertical excesivo.
 */
export default function VitrinaMedallas({
  usuario,
  resumen = null,
  comunidad = null,
  gamificacionBackend = null,
}) {
  const [medallaFija, setMedallaFija] = useState(null)
  const [medallaHover, setMedallaHover] = useState(null)

  const prog =
    enriquecerGamificacion(gamificacionBackend) ||
    calcularProgresoVecino(usuario, { resumen, comunidad })

  if (!prog) return null

  const { rango, siguiente_rango: sig, xp, xp_para_siguiente: faltaXp, progreso_pct: pct } = prog
  const medallaActivaId = medallaHover || medallaFija
  const medallaDetalle = prog.medallas.find((m) => m.id === medallaActivaId) || null

  return (
    <div className="mt-3 space-y-2 border-t border-slate-100 pt-3">
      {/* Bandeja estilo Discord: pill compacta de mini-medallas */}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div
          role="list"
          aria-label="Medallas del perfil"
          className="inline-flex items-center gap-1 rounded-xl border border-slate-200/90 bg-slate-100/90 px-2 py-1 shadow-inner"
        >
          {prog.medallas.map((m) => {
            const isSelected = medallaActivaId === m.id
            return (
              <button
                key={m.id}
                type="button"
                role="listitem"
                aria-label={`${m.nombre} (${m.desbloqueada ? 'Desbloqueada' : `Bloqueada ${m.progreso_actual}/${m.progreso_meta}`})`}
                aria-pressed={medallaFija === m.id}
                onMouseEnter={() => setMedallaHover(m.id)}
                onMouseLeave={() => setMedallaHover(null)}
                onFocus={() => setMedallaHover(m.id)}
                onBlur={() => setMedallaHover(null)}
                onClick={() => setMedallaFija((prev) => (prev === m.id ? null : m.id))}
                className={`relative flex h-7 w-7 items-center justify-center rounded-lg transition hover:scale-110 focus:outline-none ${
                  isSelected
                    ? 'bg-slate-900/15 ring-2 ring-slate-900/40'
                    : 'hover:bg-white/80'
                }`}
              >
                <MedallaSvg id={m.id} unlocked={m.desbloqueada} size={22} />
                {!m.desbloqueada && (
                  <span
                    className="absolute -bottom-0.5 -right-0.5 flex h-3.5 w-3.5 items-center justify-center rounded-full bg-slate-700 text-white ring-1 ring-white"
                    aria-hidden="true"
                  >
                    <Lock className="h-2 w-2" />
                  </span>
                )}
              </button>
            )
          })}
        </div>

        <span className="text-[11px] font-bold text-slate-500">
          <strong className="text-slate-800">
            {prog.medallas_desbloqueadas}/{prog.total_medallas}
          </strong>{' '}
          medallas
        </span>
      </div>

      {/* Tooltip / Popover oscuro estilo Discord (se muestra al pasar el mouse o tocar una medalla) */}
      {medallaDetalle && (
        <div
          role="status"
          className="flex items-center gap-2.5 rounded-xl bg-slate-900 px-3 py-2 text-white shadow-lg"
        >
          <MedallaSvg id={medallaDetalle.id} unlocked={medallaDetalle.desbloqueada} size={28} />
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center justify-between gap-1.5">
              <p className="text-xs font-extrabold text-white">{medallaDetalle.nombre}</p>
              {medallaDetalle.desbloqueada ? (
                <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/20 px-2 py-0.5 text-[10px] font-extrabold text-emerald-300">
                  <CheckCircle2 className="h-3 w-3" />
                  Desbloqueada
                </span>
              ) : (
                <span className="inline-flex items-center gap-1 rounded-full bg-slate-700 px-2 py-0.5 text-[10px] font-extrabold text-slate-200">
                  <Lock className="h-2.5 w-2.5" />
                  {medallaDetalle.progreso_actual}/{medallaDetalle.progreso_meta}
                </span>
              )}
            </div>
            <p className="mt-0.5 text-[11px] text-slate-300">
              {medallaDetalle.desbloqueada
                ? medallaDetalle.descripcion
                : `Para desbloquear: ${medallaDetalle.requisito}`}
            </p>
            {!medallaDetalle.desbloqueada && (
              <div className="mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-slate-700">
                <div
                  className={`h-full rounded-full ${medallaDetalle.bar}`}
                  style={{
                    width: `${Math.min(
                      100,
                      Math.round(
                        (Number(medallaDetalle.progreso_actual || 0) /
                          Math.max(1, Number(medallaDetalle.progreso_meta || 1))) *
                          100
                      )
                    )}%`,
                  }}
                />
              </div>
            )}
          </div>
        </div>
      )}

      {/* Barra fina de Rango + XP (compacta, estilo nivel de juego) */}
      <div className="rounded-xl bg-slate-50 px-2.5 py-2">
        <div className="flex items-center justify-between gap-2 text-[11px]">
          <div className="flex min-w-0 items-center gap-1.5">
            <EscudoRangoMini rango={rango} size={16} />
            <span className="truncate font-extrabold text-slate-900">
              Nv.{rango.nivel} {rango.nombre}
            </span>
            <span className="hidden truncate text-slate-500 sm:inline">· {rango.titulo}</span>
          </div>
          <span className="shrink-0 font-mono text-[11px] font-extrabold text-slate-700">
            {xp} XP
          </span>
        </div>
        <div className="mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-slate-200">
          <div
            className={`h-full rounded-full bg-gradient-to-r transition-all duration-500 ${rango.barGradient}`}
            style={{ width: `${pct}%` }}
          />
        </div>
        <p className="mt-1 text-[10px] font-semibold text-slate-500">
          {sig
            ? `Faltan ${faltaXp} XP para ${sig.nombre} (${sig.titulo}) · Toca una medalla para ver detalle`
            : 'Rango máximo alcanzado · Toca una medalla para ver detalle'}
        </p>
      </div>
    </div>
  )
}
