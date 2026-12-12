import { useState } from 'react'
import { CheckCircle2, Heart, Store, Users } from 'lucide-react'

export default function CommunityDirectory({ comunidad }) {
  const [tab, setTab] = useState('voluntarios')

  if (!comunidad) return null

  const {
    voluntarios = [],
    comercios = [],
    adultos_mayores: adultosMayores = [],
    acciones_coordinadas: accionesCoordinadas = [],
    resumen = {},
  } = comunidad

  const tabs = [
    { id: 'voluntarios', label: `Voluntarios (${resumen.total_voluntarios ?? voluntarios.length})`, Icon: Users },
    { id: 'comercios', label: `Comercios (${resumen.total_comercios ?? comercios.length})`, Icon: Store },
    { id: 'mayores', label: `Adultos Mayores (${resumen.total_adultos_mayores ?? adultosMayores.length})`, Icon: Heart },
    {
      id: 'coordinaciones',
      label: `Coordinadas (${resumen.acciones_coordinadas ?? accionesCoordinadas.length})`,
      Icon: CheckCircle2,
    },
  ]

  return (
    <section
      aria-label="Directorio resumido de la red vecinal activa"
      className="mt-6 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
    >
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-base font-extrabold text-slate-900">
            Red Vecinal Activa ({comunidad.barrio?.nombre || 'Barrio'})
          </h2>
          <p className="text-xs text-slate-500">
            Solicitudes abiertas: {resumen.solicitudes_abiertas ?? 0} · Voluntarios disponibles:{' '}
            {resumen.voluntarios_disponibles ?? voluntarios.length}
          </p>
        </div>
      </div>

      {/* Pestañas */}
      <div className="mb-4 flex flex-wrap gap-2 border-b border-slate-100 pb-3">
        {tabs.map(({ id, label, Icon }) => (
          <button
            key={id}
            type="button"
            onClick={() => setTab(id)}
            className={`inline-flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-bold transition ${
              tab === id
                ? 'bg-slate-900 text-white'
                : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
            }`}
          >
            <Icon className="h-3.5 w-3.5" />
            {label}
          </button>
        ))}
      </div>

      {/* Contenido por pestaña */}
      {tab === 'voluntarios' && (
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          {voluntarios.map((v) => (
            <div key={v.id} className="rounded-xl border border-slate-200 bg-slate-50/60 p-3">
              <div className="flex items-center justify-between gap-2">
                <p className="font-bold text-slate-900">{v.nombre}</p>
                <span className="rounded-md bg-emerald-100 px-2 py-0.5 text-xs font-bold text-emerald-800">
                  {v.distancia_metros} m
                </span>
              </div>
              <p className="text-xs font-medium text-slate-600">{v.rol}</p>
              <p className="mt-1 text-xs text-slate-500">
                Recursos: {(v.recursos || []).slice(0, 3).join(', ')}
              </p>
            </div>
          ))}
        </div>
      )}

      {tab === 'comercios' && (
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
          {comercios.map((c) => (
            <div key={c.id} className="rounded-xl border border-emerald-200 bg-emerald-50/40 p-3">
              <p className="font-bold text-slate-900">{c.nombre}</p>
              <p className="text-xs font-semibold text-emerald-800">Cierre: {c.horario_cierre} hrs</p>
              <p className="mt-1 text-xs text-slate-600">{c.excedente_habitual}</p>
            </div>
          ))}
        </div>
      )}

      {tab === 'mayores' && (
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          {adultosMayores.map((am) => (
            <div key={am.id} className="rounded-xl border border-rose-200 bg-rose-50/40 p-3">
              <div className="flex items-center justify-between gap-2">
                <p className="font-bold text-slate-900">
                  {am.nombre} ({am.edad} años)
                </p>
                <span className="rounded-md bg-rose-100 px-2 py-0.5 text-xs font-bold text-rose-800">
                  {am.dias_sin_contacto}d sin contacto
                </span>
              </div>
              <p className="mt-1 text-xs text-slate-600">{am.condicion_movilidad}</p>
              <p className="mt-0.5 text-xs text-slate-500">{am.direccion_ref}</p>
            </div>
          ))}
        </div>
      )}

      {tab === 'coordinaciones' && (
        <div className="space-y-2">
          {accionesCoordinadas.length === 0 ? (
            <p className="rounded-xl bg-slate-50 p-4 text-center text-xs text-slate-500">
              Aún no hay coordinaciones activadas en esta sesión. Haz clic en “Activar Coordinación”
              en cualquiera de las tarjetas superiores.
            </p>
          ) : (
            accionesCoordinadas.map((ac) => (
              <div
                key={ac.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-emerald-200 bg-emerald-50/50 p-3"
              >
                <div>
                  <p className="text-sm font-bold text-slate-900">{ac.titulo}</p>
                  <p className="text-xs text-slate-600">
                    {ac.pilar} · Voluntario: <strong>{ac.voluntario_nombre}</strong> →{' '}
                    {ac.destinatario}
                  </p>
                </div>
                <span className="rounded-full bg-emerald-600 px-2.5 py-0.5 text-xs font-bold text-white">
                  Coordinada
                </span>
              </div>
            ))
          )}
        </div>
      )}
    </section>
  )
}
