import { Briefcase, Clock, History, MapPin, ShieldAlert, Star } from 'lucide-react'

const CATEGORIA_META = {
  limpieza_canaletas: { label: 'Limpieza / Canaletas', badge: 'bg-sky-100 text-sky-900' },
  cuidado_ninos: { label: 'Cuidado de niños', badge: 'bg-rose-100 text-rose-900' },
  clases_tutorias: { label: 'Clases y tutorías', badge: 'bg-indigo-100 text-indigo-900' },
  mandados_hogar: { label: 'Mandados / Compras', badge: 'bg-amber-100 text-amber-900' },
  jardineria: { label: 'Jardinería / Patio', badge: 'bg-emerald-100 text-emerald-900' },
  otros: { label: 'Otros oficios', badge: 'bg-slate-100 text-slate-800' },
}

export default function TarjetaTrabajo({
  trabajo,
  usuarioActual,
  onPostular,
  onVerHistorial,
  busy = false,
}) {
  const cat = CATEGORIA_META[trabajo.categoria] || CATEGORIA_META.otros
  const esPropio = Boolean(
    usuarioActual?.id &&
      trabajo.publicado_por_id &&
      usuarioActual.id === trabajo.publicado_por_id
  )
  const abierto = trabajo.estado === 'abierta'
  const pago = Number(trabajo.pago_estimado || 0)
  const pagoFormateado =
    pago > 0
      ? `$${pago.toLocaleString('es-CL')} ${
          trabajo.modalidad_pago === 'por_hora'
            ? '/ hora'
            : trabajo.modalidad_pago === 'conversable'
              ? '(estimado)'
              : 'estimado'
        }`
      : 'Pago conversable'

  return (
    <article className="overflow-hidden rounded-2xl border border-slate-200 bg-white p-4 shadow-sm transition hover:shadow-md">
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
        <span className={`rounded-full px-2.5 py-0.5 text-[11px] font-extrabold ${cat.badge}`}>
          {cat.label}
        </span>
        <span className="rounded-full bg-indigo-600 px-3 py-1 text-xs font-extrabold text-white shadow-sm">
          {pagoFormateado}
        </span>
      </div>

      <h3 className="text-sm font-extrabold leading-snug text-slate-900">{trabajo.titulo}</h3>
      <p className="mt-1 text-xs leading-relaxed text-slate-600">{trabajo.descripcion}</p>

      {trabajo.requiere_historial_verificado && (
        <div className="mt-2.5 flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 px-2.5 py-2 text-[11px] font-bold text-rose-900">
          <ShieldAlert className="mt-0.5 h-3.5 w-3.5 shrink-0 text-rose-600" />
          <span>
            Tarea de alta confianza: quien publica revisará tu historial de calificaciones antes de aceptar.
          </span>
        </div>
      )}

      <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-2.5 text-xs text-slate-600">
        <div className="flex items-center gap-1.5">
          <MapPin className="h-3.5 w-3.5 text-indigo-600" />
          <span className="font-semibold">
            {trabajo.distancia_metros != null ? `a ${trabajo.distancia_metros} m` : trabajo.direccion_ref}
          </span>
          {trabajo.minutos_caminando != null && (
            <span className="inline-flex items-center gap-0.5 text-slate-500">
              · <Clock className="h-3 w-3" /> {trabajo.minutos_caminando} min
            </span>
          )}
        </div>

        <div className="flex items-center gap-2">
          <span className="font-bold text-slate-800">{trabajo.publicado_por_nombre}</span>
          <span className="inline-flex items-center gap-0.5 font-extrabold text-amber-600">
            <Star className="h-3.5 w-3.5 fill-amber-400 text-amber-400" />
            {Number(trabajo.publicado_por_rating || 5).toFixed(1)}
          </span>
        </div>
      </div>

      <div className="mt-3 flex gap-2">
        {trabajo.publicado_por_id && (
          <button
            type="button"
            onClick={() => onVerHistorial(trabajo.publicado_por_id)}
            className="inline-flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-xs font-extrabold text-slate-800 hover:bg-slate-100"
          >
            <History className="h-4 w-4 text-indigo-600" />
            Ver historial
          </button>
        )}

        <button
          type="button"
          disabled={!abierto || esPropio || busy}
          onClick={() => onPostular(trabajo)}
          className="inline-flex min-h-[44px] flex-1 items-center justify-center gap-1.5 rounded-xl bg-slate-900 px-3 py-2 text-xs font-extrabold text-white transition hover:bg-indigo-600 disabled:cursor-not-allowed disabled:bg-slate-300 disabled:text-slate-600"
        >
          <Briefcase className="h-4 w-4" />
          {esPropio
            ? 'Tu publicación'
            : !abierto
              ? 'En evaluación / Asignado'
              : busy
                ? 'Enviando...'
                : 'Postular a este trabajo'}
        </button>
      </div>
    </article>
  )
}
