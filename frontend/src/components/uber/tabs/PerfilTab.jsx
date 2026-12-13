import { useState } from 'react'
import {
  Bell,
  CheckCheck,
  History,
  Lock,
  LogOut,
  RotateCcw,
  ShieldAlert,
  SlidersHorizontal,
  UserCheck,
  Volume2,
  VolumeX,
} from 'lucide-react'
import { desbloquearAudioMovil, emitirAlarmaEmergencia, leerEnVozAlta } from '../../../utils/voz'
import {
  BadgeRangoVecino,
  MiniMedallasFila,
  TarjetaPerfilDiscord,
} from '../VitrinaMedallas'

const CATEGORIAS_NOTIF = [
  {
    key: 'alimentos',
    emoji: '🍲',
    label: 'Comida compartida',
    desc: 'Raciones gratis o a bajo costo cercanas',
  },
  {
    key: 'trabajos',
    emoji: '💼',
    label: 'Trabajos vecinales',
    desc: 'Oportunidades con pago estimado',
  },
  {
    key: 'cuidado_mayor',
    emoji: '❤️',
    label: 'Cuidado Mayor',
    desc: 'Acompañamiento, compras y farmacia',
  },
  {
    key: 'manos_barrio',
    emoji: '🛠️',
    label: 'Manos del Barrio',
    desc: 'Oficios, reparaciones y tutorías',
  },
]

const RADIOS_AVISO = [300, 500, 1000, 2000]

function badgeTipoNotif(tipo) {
  const norm = (tipo || '').toLowerCase()
  if (norm === 'emergencia' || norm === 'emergencias') {
    return { label: '🚨 Emergencia', cls: 'bg-rose-100 text-rose-800 border-rose-200' }
  }
  if (norm === 'trabajo' || norm === 'trabajos') {
    return { label: '💼 Trabajo', cls: 'bg-indigo-100 text-indigo-800 border-indigo-200' }
  }
  if (norm === 'cuidado_mayor') {
    return { label: '❤️ Cuidado Mayor', cls: 'bg-pink-100 text-pink-800 border-pink-200' }
  }
  if (norm === 'manos_barrio') {
    return { label: '🛠️ Oficios', cls: 'bg-amber-100 text-amber-900 border-amber-200' }
  }
  return { label: '🍲 Comida', cls: 'bg-emerald-100 text-emerald-800 border-emerald-200' }
}

export default function PerfilTab({
  usuarioActual,
  usuarios = [],
  comunidad = null,
  notifsUsuario = [],
  onOpenOnboarding,
  onVerHistorial,
  onCambiarUsuario,
  onGuardarPreferenciasNotif,
  onMarcarNotifsLeidas,
  onLogout,
  onReiniciarDemo,
  muteSound,
  onToggleMuteSound,
  loading,
}) {
  const [notifPerm, setNotifPerm] = useState(() =>
    typeof Notification !== 'undefined' ? Notification.permission : 'unsupported'
  )
  const [savingPrefs, setSavingPrefs] = useState(false)
  const [sirenaProbada, setSirenaProbada] = useState(false)

  const prefs = {
    alimentos: true,
    trabajos: true,
    cuidado_mayor: true,
    manos_barrio: true,
    radio_aviso_metros: 1000,
    ...(usuarioActual?.preferencias_notificaciones || {}),
    emergencias: true,
  }

  const handleTogglePref = async (key) => {
    if (!onGuardarPreferenciasNotif || savingPrefs) return
    setSavingPrefs(true)
    try {
      await onGuardarPreferenciasNotif({
        ...prefs,
        [key]: !prefs[key],
        emergencias: true,
      })
    } finally {
      setSavingPrefs(false)
    }
  }

  const handleRadioAviso = async (radio) => {
    if (!onGuardarPreferenciasNotif || savingPrefs || prefs.radio_aviso_metros === radio) return
    setSavingPrefs(true)
    try {
      await onGuardarPreferenciasNotif({
        ...prefs,
        radio_aviso_metros: radio,
        emergencias: true,
      })
    } finally {
      setSavingPrefs(false)
    }
  }

  const handleActivarNotificaciones = async () => {
    if (typeof Notification === 'undefined') return
    try {
      const perm = await Notification.requestPermission()
      setNotifPerm(perm)
    } catch {
      setNotifPerm('denied')
    }
  }

  return (
    <div className="space-y-4">
      {usuarioActual && (
        <TarjetaPerfilDiscord usuario={usuarioActual} comunidad={comunidad}>
          <div className="space-y-1.5 text-xs">
            <div>
              <span className="font-bold text-rose-700">Necesita apoyo en: </span>
              <span className="text-slate-700">
                {usuarioActual.necesidades?.length
                  ? usuarioActual.necesidades.join(', ')
                  : 'Sin necesidades marcadas'}
              </span>
            </div>
            <div>
              <span className="font-bold text-emerald-700">Puede ayudar en: </span>
              <span className="text-slate-700">
                {usuarioActual.capacidades?.length
                  ? usuarioActual.capacidades.join(', ')
                  : 'Solo receptor por ahora'}
              </span>
            </div>
          </div>

          <div className="mt-3 grid grid-cols-1 gap-2 sm:grid-cols-2">
            {onVerHistorial && (
              <button
                type="button"
                onClick={() => onVerHistorial(usuarioActual.id)}
                className="flex min-h-[42px] items-center justify-center gap-2 rounded-xl border border-indigo-200 bg-indigo-50 px-3 py-2 text-xs font-extrabold text-indigo-900 hover:bg-indigo-100"
              >
                <History className="h-4 w-4" />
                Mi Historial y Reseñas
              </button>
            )}

            <button
              type="button"
              onClick={onOpenOnboarding}
              className="flex min-h-[42px] items-center justify-center gap-2 rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-xs font-extrabold text-slate-800 hover:bg-slate-100"
            >
              <UserCheck className="h-4 w-4" />
              Editar Perfil Dual
            </button>
          </div>
        </TarjetaPerfilDiscord>
      )}

      {/* Ajustes de Notificaciones por tipo de oportunidad (Emergencias siempre obligatorias) */}
      {usuarioActual && onGuardarPreferenciasNotif && (
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="mb-3 flex items-center justify-between gap-2">
            <div className="flex items-center gap-1.5 text-xs font-extrabold uppercase tracking-wide text-slate-800">
              <SlidersHorizontal className="h-4 w-4 text-emerald-600" />
              Ajustar Notificaciones
            </div>
            <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-bold text-slate-600">
              {savingPrefs ? 'Guardando...' : 'Guardado automático'}
            </span>
          </div>

          {/* Fila fija obligatoria: Emergencias (no desactivable) */}
          <div className="mb-2.5 flex items-center justify-between gap-2 rounded-xl border border-rose-200 bg-rose-50/90 px-3 py-2.5">
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-1.5">
                <ShieldAlert className="h-3.5 w-3.5 shrink-0 text-rose-600" />
                <span className="text-xs font-extrabold text-rose-950">
                  Emergencias vecinales
                </span>
                <span className="inline-flex items-center gap-0.5 rounded-full bg-rose-600 px-2 py-0.5 text-[9px] font-black uppercase text-white">
                  <Lock className="h-2.5 w-2.5" />
                  Siempre activas
                </span>
              </div>
              <p className="mt-0.5 text-[11px] text-rose-900/80">
                Robos, incendios y extravíos no son opcionales y siempre se mostrarán.
              </p>
            </div>
            <button
              type="button"
              disabled
              aria-label="Emergencias siempre activas (obligatorio)"
              aria-checked="true"
              role="switch"
              className="relative inline-flex h-6 w-11 shrink-0 cursor-not-allowed items-center rounded-full bg-rose-600 opacity-90"
            >
              <span className="inline-block h-4 w-4 translate-x-6 rounded-full bg-white shadow" />
            </button>
          </div>

          {/* 4 tipos de oportunidad configurables */}
          <div className="space-y-1.5">
            {CATEGORIAS_NOTIF.map((cat) => {
              const activa = prefs[cat.key] !== false
              return (
                <div
                  key={cat.key}
                  className="flex items-center justify-between gap-2 rounded-xl border border-slate-100 bg-slate-50/70 px-3 py-2"
                >
                  <div className="min-w-0">
                    <p className="text-xs font-extrabold text-slate-900">
                      <span className="mr-1" aria-hidden="true">
                        {cat.emoji}
                      </span>
                      {cat.label}
                    </p>
                    <p className="text-[11px] text-slate-500">{cat.desc}</p>
                  </div>
                  <button
                    type="button"
                    role="switch"
                    aria-checked={activa}
                    aria-label={`Notificar ${cat.label}`}
                    disabled={savingPrefs}
                    onClick={() => handleTogglePref(cat.key)}
                    className={`relative inline-flex h-6 w-11 shrink-0 items-center rounded-full transition ${
                      activa ? 'bg-emerald-600' : 'bg-slate-300'
                    } disabled:opacity-60`}
                  >
                    <span
                      className={`inline-block h-4 w-4 rounded-full bg-white shadow transition-transform ${
                        activa ? 'translate-x-6' : 'translate-x-1'
                      }`}
                    />
                  </button>
                </div>
              )
            })}
          </div>

          {/* Radio de aviso para oportunidades */}
          <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-2.5">
            <span className="text-[11px] font-bold text-slate-600">
              Radio de oportunidades:
            </span>
            <div className="flex items-center gap-1 rounded-xl bg-slate-100 p-1">
              {RADIOS_AVISO.map((r) => (
                <button
                  key={r}
                  type="button"
                  disabled={savingPrefs}
                  onClick={() => handleRadioAviso(r)}
                  className={`rounded-lg px-2 py-1 text-[11px] font-extrabold transition ${
                    prefs.radio_aviso_metros === r
                      ? 'bg-slate-900 text-white'
                      : 'text-slate-600 hover:bg-white'
                  }`}
                >
                  {r >= 1000 ? `${r / 1000} km` : `${r} m`}
                </button>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Preferencias de avisos y sonido */}
      <div className="space-y-2 rounded-2xl border border-slate-200 bg-white p-3.5">
        <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
          <button
            type="button"
            onClick={handleActivarNotificaciones}
            disabled={notifPerm === 'granted' || notifPerm === 'unsupported'}
            className="flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl border border-sky-200 bg-sky-50 px-3 py-2 text-xs font-extrabold text-sky-900 hover:bg-sky-100 disabled:opacity-70"
          >
            <Bell className="h-4 w-4" />
            {notifPerm === 'granted'
              ? 'Avisos del navegador ON'
              : notifPerm === 'unsupported'
                ? 'Avisos no soportados'
                : 'Activar avisos navegador'}
          </button>

          <button
            type="button"
            onClick={() => {
              desbloquearAudioMovil()
              onToggleMuteSound()
            }}
            className="flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-extrabold text-slate-800 hover:bg-slate-100"
          >
            {muteSound ? <VolumeX className="h-4 w-4 text-rose-600" /> : <Volume2 className="h-4 w-4 text-emerald-600" />}
            {muteSound ? 'Sonido alertas: Silenciado' : 'Sonido alertas: Activo'}
          </button>
        </div>

        <button
          type="button"
          onClick={() => {
            desbloquearAudioMovil()
            emitirAlarmaEmergencia({ forzar: true, pulsos: 2 })
            setSirenaProbada(true)
            setTimeout(() => setSirenaProbada(false), 2600)
          }}
          className="flex min-h-[44px] w-full items-center justify-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-extrabold text-rose-800 transition hover:bg-rose-100"
        >
          <Volume2 className="h-4 w-4 shrink-0 text-rose-600" />
          {sirenaProbada
            ? '🔊 Sirena y vibración probadas (audio del teléfono listo ✓)'
            : '🔊 Probar sirena de emergencia y activar audio del teléfono'}
        </button>
      </div>

      {/* Selector rápido de cambio de rol para la demo (login automático PIN 1234) */}
      <div className="rounded-2xl border border-slate-200 bg-white p-4">
        <p className="mb-2 text-xs font-extrabold uppercase tracking-wide text-slate-600">
          Cambiar Usuario Activo (PIN demo: 1234)
        </p>
        <div className="space-y-1.5">
          {usuarios.map((u) => {
            const selected = usuarioActual?.id === u.id
            return (
              <button
                key={u.id}
                type="button"
                onClick={() => onCambiarUsuario(u)}
                className={`flex min-h-[44px] w-full items-center justify-between rounded-xl border px-3 py-2 text-left text-xs transition ${
                  selected
                    ? 'border-slate-900 bg-slate-900 text-white'
                    : 'border-slate-200 bg-slate-50 text-slate-800 hover:bg-slate-100'
                }`}
              >
                <div className="min-w-0 pr-2">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <p className="truncate font-extrabold">{u.nombre}</p>
                    <BadgeRangoVecino usuario={u} comunidad={comunidad} compact />
                    <MiniMedallasFila usuario={u} comunidad={comunidad} max={4} />
                    {u.es_demo && (
                      <span
                        className={`shrink-0 rounded-full px-1.5 py-0.5 text-[10px] font-extrabold ${
                          selected
                            ? 'bg-emerald-400 text-slate-950'
                            : 'bg-emerald-100 text-emerald-800'
                        }`}
                      >
                        DEMO
                      </span>
                    )}
                  </div>
                  <p className={`truncate text-xs ${selected ? 'text-slate-300' : 'text-slate-600'}`}>
                    {u.rol_demo || (u.capacidades?.length ? u.capacidades[0] : u.necesidades?.[0] || 'Vecino')}
                  </p>
                </div>
                <span className="shrink-0 font-bold">★ {Number(u.rating || 5).toFixed(1)}</span>
              </button>
            )
          })}
        </div>
      </div>

      {/* Notificaciones inteligentes por proximidad y preferencias */}
      <div className="rounded-2xl border border-emerald-200 bg-emerald-50/50 p-4">
        <div className="mb-2 flex items-center justify-between gap-2">
          <div className="flex items-center gap-1.5 text-xs font-extrabold text-emerald-900">
            <Bell className="h-4 w-4" />
            Avisos y Oportunidades ({notifsUsuario.length})
          </div>
          {onMarcarNotifsLeidas && notifsUsuario.some((n) => !n.leida) && (
            <button
              type="button"
              onClick={onMarcarNotifsLeidas}
              className="inline-flex items-center gap-1 rounded-lg bg-white px-2 py-1 text-[10px] font-extrabold text-emerald-800 shadow-sm hover:bg-emerald-100"
            >
              <CheckCheck className="h-3 w-3" />
              Marcar leídas
            </button>
          )}
        </div>
        {notifsUsuario.length === 0 ? (
          <p className="text-xs text-slate-600">
            Te avisaremos aquí apenas se publiquen oportunidades de los tipos activados arriba (y
            siempre ante emergencias vecinales).
          </p>
        ) : (
          <div className="space-y-2">
            {notifsUsuario.map((n) => {
              const badge = badgeTipoNotif(n.tipo)
              const esEmg = (n.tipo || '').toLowerCase().includes('emergen')
              return (
                <div
                  key={n.id}
                  className={`rounded-xl border p-3 text-xs shadow-sm ${
                    esEmg
                      ? 'border-rose-200 bg-rose-50/90'
                      : n.leida
                        ? 'border-slate-100 bg-white/80'
                        : 'border-emerald-200 bg-white'
                  }`}
                >
                  <div className="mb-1 flex items-center justify-between gap-2">
                    <span
                      className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[10px] font-extrabold ${badge.cls}`}
                    >
                      {badge.label}
                    </span>
                    {!n.leida && (
                      <span className="rounded-full bg-emerald-600 px-1.5 py-0.5 text-[9px] font-black uppercase text-white">
                        Nueva
                      </span>
                    )}
                  </div>
                  <div className="flex items-start justify-between gap-2">
                    <p className={`font-extrabold ${esEmg ? 'text-rose-900' : 'text-emerald-900'}`}>
                      {n.titulo}
                    </p>
                    <button
                      type="button"
                      aria-label="Leer notificación en voz alta"
                      onClick={() => leerEnVozAlta(`${n.titulo}. ${n.mensaje}`)}
                      className="shrink-0 rounded-lg border border-slate-200 bg-white p-1.5 text-slate-700 hover:bg-slate-100"
                    >
                      <Volume2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                  <p className="mt-1 text-slate-600">{n.mensaje}</p>
                </div>
              )
            })}
          </div>
        )}
      </div>

      {/* Reiniciar demo y Cerrar sesión */}
      <div className="space-y-2">
        <button
          type="button"
          disabled={loading}
          onClick={onReiniciarDemo}
          className="flex min-h-[44px] w-full items-center justify-center gap-2 rounded-xl border border-amber-300 bg-amber-50 px-3 py-2 text-xs font-extrabold text-amber-950 hover:bg-amber-100 disabled:opacity-50"
        >
          <RotateCcw className="h-4 w-4" />
          Reiniciar Datos de Demo (Volver al estado inicial)
        </button>

        {onLogout && (
          <button
            type="button"
            onClick={onLogout}
            className="flex min-h-[44px] w-full items-center justify-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-extrabold text-rose-800 hover:bg-rose-100"
          >
            <LogOut className="h-4 w-4" />
            Cerrar Sesión (Volver al Login)
          </button>
        )}
      </div>
    </div>
  )
}
