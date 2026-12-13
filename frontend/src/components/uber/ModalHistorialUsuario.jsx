import { useEffect, useState } from 'react'
import { Award, Briefcase, CheckCircle2, Clock, ShieldCheck, Utensils, X } from 'lucide-react'
import { getHistorialUsuario } from '../../services/api'
import { TarjetaPerfilDiscord } from './VitrinaMedallas'

export default function ModalHistorialUsuario({ open, usuarioId, onClose }) {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (!open || !usuarioId) return
    let active = true
    setLoading(true)
    setError(null)
    getHistorialUsuario(usuarioId)
      .then((res) => {
        if (active) setData(res)
      })
      .catch((err) => {
        if (active) setError(err.message || 'No se pudo cargar el historial.')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [open, usuarioId])

  if (!open || !usuarioId) return null

  const u = data?.usuario
  const res = data?.resumen_historial
  const calificaciones = data?.calificaciones_recibidas || []
  const actividad = data?.actividad_reciente || []

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Historial y reputación vecinal"
      className="fixed inset-0 z-[1100] flex items-end justify-center bg-slate-950/60 p-0 backdrop-blur-sm sm:items-center sm:p-4"
    >
      <div className="max-h-[90vh] w-full max-w-lg overflow-y-auto rounded-t-3xl bg-white p-5 shadow-2xl sm:rounded-3xl">
        <div className="mb-4 flex items-center justify-between border-b border-slate-100 pb-3">
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-5 w-5 text-emerald-600" />
            <h2 className="text-base font-extrabold text-slate-900">
              Historial y Reputación Vecinal
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Cerrar historial"
            className="rounded-xl p-1.5 text-slate-500 hover:bg-slate-100"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {loading && (
          <p className="py-8 text-center text-xs font-bold text-slate-500">
            Cargando historial verificable del vecino...
          </p>
        )}

        {error && (
          <div className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs font-bold text-rose-700">
            {error}
          </div>
        )}

        {!loading && u && (
          <div className="space-y-4">
            {/* Tarjeta de perfil estilo Discord con banner de rango, avatar superpuesto y mini-medallas */}
            <TarjetaPerfilDiscord
              usuario={u}
              resumen={res}
              gamificacionBackend={data?.gamificacion}
            />

            {/* Métricas de confianza */}
            <div className="grid grid-cols-3 gap-2 text-center">
              <div className="rounded-xl border border-emerald-200 bg-emerald-50/70 p-2.5">
                <p className="text-lg font-extrabold text-emerald-900">
                  {res?.ayudas_completadas || 0}
                </p>
                <p className="text-[10px] font-bold text-emerald-800">Ayudas / Trabajos</p>
              </div>
              <div className="rounded-xl border border-indigo-200 bg-indigo-50/70 p-2.5">
                <p className="text-lg font-extrabold text-indigo-900">
                  {res?.trabajos_publicados || 0}
                </p>
                <p className="text-[10px] font-bold text-indigo-800">Trabajos dados</p>
              </div>
              <div className="rounded-xl border border-sky-200 bg-sky-50/70 p-2.5">
                <p className="text-lg font-extrabold text-sky-900">
                  {res?.matches_completados || 0}
                </p>
                <p className="text-[10px] font-bold text-sky-800">Matches cerrados</p>
              </div>
            </div>

            {/* Calificaciones y Reseñas */}
            <div>
              <h4 className="mb-2 flex items-center gap-1.5 text-xs font-extrabold uppercase tracking-wide text-slate-700">
                <Award className="h-4 w-4 text-amber-500" />
                Calificaciones y Reseñas ({calificaciones.length})
              </h4>
              {calificaciones.length === 0 ? (
                <p className="rounded-xl border border-dashed border-slate-200 p-3 text-xs text-slate-500">
                  Este vecino aún no tiene reseñas escritas.
                </p>
              ) : (
                <div className="space-y-2">
                  {calificaciones.map((c) => (
                    <div
                      key={c.id}
                      className="rounded-xl border border-slate-200 bg-white p-3 text-xs shadow-sm"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-extrabold text-slate-900">{c.evaluador_nombre}</span>
                        <span className="inline-flex items-center gap-0.5 font-extrabold text-amber-600">
                          {'★'.repeat(c.estrellas)}
                          <span className="ml-1 text-slate-600">{c.estrellas}/5</span>
                        </span>
                      </div>
                      {c.comentario && <p className="mt-1 text-slate-700">“{c.comentario}”</p>}
                      <p className="mt-1 text-[10px] text-slate-400">
                        Rol evaluador: {c.rol_evaluador} · {c.creada_en?.slice(0, 10) || ''}
                      </p>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Actividad reciente en el barrio */}
            <div>
              <h4 className="mb-2 flex items-center gap-1.5 text-xs font-extrabold uppercase tracking-wide text-slate-700">
                <Clock className="h-4 w-4 text-indigo-600" />
                Qué ha estado haciendo en el barrio ({actividad.length})
              </h4>
              {actividad.length === 0 ? (
                <p className="rounded-xl border border-dashed border-slate-200 p-3 text-xs text-slate-500">
                  Sin actividad registrada todavía.
                </p>
              ) : (
                <div className="space-y-2">
                  {actividad.map((act) => (
                    <div
                      key={`${act.tipo}-${act.id}`}
                      className="flex items-start gap-2.5 rounded-xl border border-slate-200 bg-slate-50 p-2.5 text-xs"
                    >
                      <div className="mt-0.5 rounded-lg bg-white p-1.5 text-slate-700 shadow-sm">
                        {act.tipo === 'trabajo_publicado' ? (
                          <Briefcase className="h-3.5 w-3.5 text-indigo-600" />
                        ) : act.tipo === 'comida_publicada' ? (
                          <Utensils className="h-3.5 w-3.5 text-emerald-600" />
                        ) : (
                          <CheckCircle2 className="h-3.5 w-3.5 text-sky-600" />
                        )}
                      </div>
                      <div className="min-w-0 flex-1">
                        <p className="truncate font-extrabold text-slate-900">{act.titulo}</p>
                        <p className="text-[11px] text-slate-600">
                          {act.rol} · {act.contraparte} ·{' '}
                          <span className="font-bold uppercase">{act.estado}</span>
                        </p>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
