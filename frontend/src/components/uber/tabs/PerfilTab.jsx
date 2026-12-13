import { useState } from 'react'
import { Bell, History, LogOut, RotateCcw, Star, UserCheck, Volume2, VolumeX } from 'lucide-react'
import { leerEnVozAlta } from '../../../utils/voz'
import VitrinaMedallas, { BadgeRangoVecino, MiniMedallasFila } from '../VitrinaMedallas'

export default function PerfilTab({
  usuarioActual,
  usuarios = [],
  comunidad = null,
  notifsUsuario = [],
  onOpenOnboarding,
  onVerHistorial,
  onCambiarUsuario,
  onLogout,
  onReiniciarDemo,
  muteSound,
  onToggleMuteSound,
  loading,
}) {
  const [notifPerm, setNotifPerm] = useState(() =>
    typeof Notification !== 'undefined' ? Notification.permission : 'unsupported'
  )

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
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-3">
              <div
                className="flex h-12 w-12 items-center justify-center rounded-full text-base font-extrabold text-white"
                style={{ backgroundColor: usuarioActual.avatar_color || '#0f172a' }}
              >
                {usuarioActual.nombre.charAt(0)}
              </div>
              <div>
                <div className="flex flex-wrap items-center gap-1.5">
                  <h3 className="text-base font-extrabold text-slate-900">{usuarioActual.nombre}</h3>
                  <BadgeRangoVecino usuario={usuarioActual} comunidad={comunidad} />
                </div>
                <p className="text-xs text-slate-600">
                  {usuarioActual.email_enmascarado || usuarioActual.email || 'PIN demo: 1234'}
                </p>
              </div>
            </div>
            <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2.5 py-1 text-xs font-extrabold text-amber-900">
              <Star className="h-3.5 w-3.5 fill-amber-500 text-amber-500" />
              {Number(usuarioActual.rating || 5).toFixed(1)}
            </span>
          </div>

          <p className="mt-2.5 text-xs text-slate-600">{usuarioActual.descripcion}</p>

          {/* Medallas compactas estilo Discord + barra fina de rango y XP */}
          <VitrinaMedallas usuario={usuarioActual} comunidad={comunidad} />

          <div className="mt-3 space-y-2 text-xs">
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

          <div className="mt-3.5 grid grid-cols-1 gap-2 sm:grid-cols-2">
            {onVerHistorial && (
              <button
                type="button"
                onClick={() => onVerHistorial(usuarioActual.id)}
                className="flex min-h-[44px] items-center justify-center gap-2 rounded-xl border border-indigo-200 bg-indigo-50 px-3 py-2 text-xs font-extrabold text-indigo-900 hover:bg-indigo-100"
              >
                <History className="h-4 w-4" />
                Mi Historial y Reseñas
              </button>
            )}

            <button
              type="button"
              onClick={onOpenOnboarding}
              className="flex min-h-[44px] items-center justify-center gap-2 rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-xs font-extrabold text-slate-800 hover:bg-slate-100"
            >
              <UserCheck className="h-4 w-4" />
              Editar Perfil Dual
            </button>
          </div>
        </div>
      )}

      {/* Preferencias de avisos y sonido */}
      <div className="grid grid-cols-1 gap-2 rounded-2xl border border-slate-200 bg-white p-3.5 sm:grid-cols-2">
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
          onClick={onToggleMuteSound}
          className="flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-extrabold text-slate-800 hover:bg-slate-100"
        >
          {muteSound ? <VolumeX className="h-4 w-4 text-rose-600" /> : <Volume2 className="h-4 w-4 text-emerald-600" />}
          {muteSound ? 'Sonido alertas: Silenciado' : 'Sonido alertas: Activo'}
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

      {/* Notificaciones inteligentes por proximidad */}
      <div className="rounded-2xl border border-emerald-200 bg-emerald-50/50 p-4">
        <div className="mb-2 flex items-center gap-1.5 text-xs font-extrabold text-emerald-900">
          <Bell className="h-4 w-4" />
          Notificaciones Inteligentes Cercanas ({notifsUsuario.length})
        </div>
        {notifsUsuario.length === 0 ? (
          <p className="text-xs text-slate-600">
            Publica una oferta de comida para generar notificaciones automáticas por proximidad
            (Haversine + SageMaker + Bedrock).
          </p>
        ) : (
          <div className="space-y-2">
            {notifsUsuario.map((n) => (
              <div key={n.id} className="rounded-xl bg-white p-3 text-xs shadow-sm">
                <div className="flex items-start justify-between gap-2">
                  <p className="font-extrabold text-emerald-800">{n.titulo}</p>
                  <button
                    type="button"
                    aria-label="Leer notificación en voz alta"
                    onClick={() => leerEnVozAlta(`${n.titulo}. ${n.mensaje}`)}
                    className="shrink-0 rounded-lg border border-slate-200 p-1.5 text-slate-700 hover:bg-slate-100"
                  >
                    <Volume2 className="h-3.5 w-3.5" />
                  </button>
                </div>
                <p className="mt-1 text-slate-600">{n.mensaje}</p>
              </div>
            ))}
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
