import { useId, useState } from 'react'
import { CheckCircle2, Lock, Star, X } from 'lucide-react'
import { calcularProgresoVecino, enriquecerGamificacion } from '../../utils/insignias'

/**
 * Ícono SVG vectorial personalizado estilo medalla de perfil de Discord (24x24).
 */
export function MedallaSvg({ id, unlocked = true, size = 22 }) {
  const uid = useId().replace(/:/g, '')
  const g1 = `m1-${id}-${uid}`

  const commonClass = `shrink-0 transition-transform duration-150 ${
    unlocked ? 'drop-shadow-sm' : 'opacity-35 grayscale'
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

function EscudoRangoMini({ rango, size = 16 }) {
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
 * Tarjeta de perfil completa inspirada en Discord:
 * - Banner superior con degradado del rango actual y rating en glass pill.
 * - Avatar superpuesto al banner con nivel Nv.X y bandeja de 6 mini-medallas a la derecha.
 * - Popover oscuro interactivo al pasar el mouse o tocar una medalla.
 * - Barra unificada de rango + XP (sin duplicar información).
 */
export function TarjetaPerfilDiscord({
  usuario,
  resumen = null,
  comunidad = null,
  gamificacionBackend = null,
  children = null,
}) {
  const [medallaFija, setMedallaFija] = useState(null)
  const [medallaHover, setMedallaHover] = useState(null)

  if (!usuario) return null

  const prog =
    enriquecerGamificacion(gamificacionBackend) ||
    calcularProgresoVecino(usuario, { resumen, comunidad })

  if (!prog) return null

  const { rango, siguiente_rango: sig, xp, xp_para_siguiente: faltaXp, progreso_pct: pct } = prog
  const ratingVal = Number(resumen?.rating ?? usuario.rating ?? 5.0).toFixed(1)
  const totalCalifs = resumen?.total_calificaciones ?? usuario.total_calificaciones

  const medallaActivaId = medallaHover || medallaFija
  const medallaDetalle = prog.medallas.find((m) => m.id === medallaActivaId) || null

  return (
    <div className="overflow-hidden rounded-2xl border border-slate-200/90 bg-white shadow-sm">
      {/* Banner superior coloreado según el rango (anatomía clásica de Discord) */}
      <div
        className={`relative h-[74px] bg-gradient-to-r px-3.5 pt-2.5 ${rango.cardGradient}`}
      >
        <div className="flex items-center justify-between gap-2">
          <span className="inline-flex items-center gap-1 rounded-full bg-black/25 px-2 py-0.5 text-[10px] font-extrabold text-white/95 backdrop-blur-sm">
            <EscudoRangoMini rango={rango} size={13} />
            {rango.nombre} · {rango.titulo}
          </span>
          <span className="inline-flex items-center gap-1 rounded-full bg-black/25 px-2.5 py-0.5 text-[11px] font-extrabold text-amber-200 backdrop-blur-sm">
            <Star className="h-3 w-3 fill-amber-300 text-amber-300" />
            {ratingVal}
            {totalCalifs != null && (
              <span className="font-semibold text-white/75">({totalCalifs})</span>
            )}
          </span>
        </div>
      </div>

      {/* Cuerpo del perfil */}
      <div className="px-4 pb-4">
        {/* Fila superpuesta: Avatar a la izquierda + Bandeja de mini-medallas Discord a la derecha */}
        <div className="flex items-start justify-between gap-2">
          <div className="relative -mt-7 shrink-0">
            <div
              className="flex h-14 w-14 items-center justify-center rounded-full text-lg font-extrabold text-white shadow-md ring-4 ring-white"
              style={{ backgroundColor: usuario.avatar_color || '#0f172a' }}
            >
              {usuario.nombre?.charAt(0) || 'V'}
            </div>
            <span
              title={`Nivel ${rango.nivel} · ${rango.nombre}`}
              className="absolute -bottom-0.5 -right-1 inline-flex items-center rounded-full bg-slate-900 px-1.5 py-0.5 text-[9px] font-black text-amber-300 ring-2 ring-white"
            >
              Nv.{rango.nivel}
            </span>
          </div>

          {/* Bandeja pill compacta de 6 mini-medallas SVG sobre el área limpia blanca */}
          <div
            role="list"
            aria-label="Medallas del perfil"
            className="mt-2 inline-flex items-center gap-0.5 rounded-xl border border-slate-200 bg-slate-50 px-1.5 py-1 shadow-sm"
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
                      ? 'bg-slate-900/10 ring-1 ring-slate-400'
                      : 'hover:bg-white'
                  }`}
                >
                  <MedallaSvg id={m.id} unlocked={m.desbloqueada} size={20} />
                  {!m.desbloqueada && (
                    <span
                      className="absolute bottom-0 right-0 flex h-3 w-3 items-center justify-center rounded-full bg-slate-700 text-white ring-1 ring-slate-50"
                      aria-hidden="true"
                    >
                      <Lock className="h-2 w-2" />
                    </span>
                  )}
                </button>
              )
            })}
          </div>
        </div>

        {/* Nombre, ubicación y biografía */}
        <div className="mt-2.5">
          <h3 className="text-base font-extrabold leading-tight text-slate-900">
            {usuario.nombre}
          </h3>
          <p className="mt-0.5 text-[11px] font-medium text-slate-500">
            {usuario.direccion_ref ? `${usuario.direccion_ref} · ` : ''}
            {usuario.email_enmascarado || usuario.email || 'PIN demo: 1234'}
          </p>
          {usuario.descripcion && (
            <p className="mt-2 text-xs leading-relaxed text-slate-600">{usuario.descripcion}</p>
          )}
        </div>

        {/* Popover oscuro estilo Discord (aparece suavemente al pasar el cursor o tocar una medalla) */}
        {medallaDetalle && (
          <div
            role="status"
            className="mt-2.5 flex items-center gap-2.5 rounded-xl border border-slate-700/80 bg-slate-900 px-3 py-2 text-white shadow-lg"
          >
            <MedallaSvg id={medallaDetalle.id} unlocked={medallaDetalle.desbloqueada} size={26} />
            <div className="min-w-0 flex-1">
              <div className="flex items-center justify-between gap-2">
                <p className="truncate text-xs font-extrabold text-white">{medallaDetalle.nombre}</p>
                <div className="flex shrink-0 items-center gap-1.5">
                  {medallaDetalle.desbloqueada ? (
                    <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/20 px-2 py-0.5 text-[10px] font-extrabold text-emerald-300">
                      <CheckCircle2 className="h-3 w-3" />
                      Activa
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 rounded-full bg-slate-700/90 px-2 py-0.5 text-[10px] font-extrabold text-slate-200">
                      <Lock className="h-2.5 w-2.5" />
                      {medallaDetalle.progreso_actual}/{medallaDetalle.progreso_meta}
                    </span>
                  )}
                  {medallaFija && (
                    <button
                      type="button"
                      onClick={() => {
                        setMedallaFija(null)
                        setMedallaHover(null)
                      }}
                      aria-label="Cerrar detalle de medalla"
                      className="rounded p-0.5 text-slate-400 hover:bg-white/10 hover:text-white"
                    >
                      <X className="h-3 w-3" />
                    </button>
                  )}
                </div>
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

        {/* Barra de progresión de rango unificada (compacta y limpia) */}
        <div className="mt-3 rounded-xl border border-slate-100 bg-slate-50/90 px-3 py-2">
          <div className="flex items-center gap-2">
            <span className="shrink-0 text-[11px] font-extrabold text-slate-800">
              {rango.nombre}
            </span>
            <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-slate-200">
              <div
                className={`h-full rounded-full bg-gradient-to-r transition-all duration-500 ${rango.barGradient}`}
                style={{ width: `${pct}%` }}
              />
            </div>
            <span className="shrink-0 text-[11px] font-bold text-slate-500">
              {sig ? sig.nombre : 'MÁX'}
            </span>
          </div>
          <div className="mt-1 flex flex-wrap items-center justify-between gap-1 text-[10px] font-semibold text-slate-500">
            <span>
              <strong className="font-mono text-slate-700">{xp} XP</strong>
              {sig ? ` · Faltan ${faltaXp} XP` : ' · Rango máximo'}
            </span>
            <span>
              <strong className="text-slate-700">
                {prog.medallas_desbloqueadas}/{prog.total_medallas}
              </strong>{' '}
              medallas · toca un ícono
            </span>
          </div>
        </div>

        {/* Contenido opcional inferior (necesidades/capacidades y acciones en PerfilTab) */}
        {children && <div className="mt-3 border-t border-slate-100 pt-3">{children}</div>}
      </div>
    </div>
  )
}

export default TarjetaPerfilDiscord
