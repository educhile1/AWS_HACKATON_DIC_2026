import { useState } from 'react'
import { Check, CheckCircle2, Clock, Copy, Handshake, RefreshCw, XCircle } from 'lucide-react'

export default function BandejaMatches({
  matches = [],
  onResponderMatch,
  respondingMatchId,
}) {
  const [copiedId, setCopiedId] = useState(null)

  const pendientes = matches.filter((m) => m.estado === 'pendiente_aceptacion')
  const aceptados = matches.filter((m) => m.estado === 'aceptado')

  const handleCopy = async (m) => {
    try {
      await navigator.clipboard.writeText(m.mensaje_propuesto || '')
      setCopiedId(m.id)
      setTimeout(() => setCopiedId(null), 2000)
    } catch {
      setCopiedId(null)
    }
  }

  return (
    <section
      aria-label="Bandeja de Match Bilateral entre necesidad y aceptación"
      className="mt-6 rounded-2xl border border-indigo-200 bg-white p-5 shadow-sm"
    >
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-600 text-white">
            <Handshake className="h-5 w-5" />
          </div>
          <div>
            <h2 className="text-base font-extrabold text-slate-900">
              Match Bilateral: Necesidad ↔ Aceptación de la Contraparte
            </h2>
            <p className="text-xs text-slate-600">
              Cada apoyo comunitario queda pendiente hasta que el voluntario acepta (o rechaza y se
              reasigna automáticamente).
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 text-xs font-bold">
          <span className="rounded-full bg-amber-100 px-2.5 py-1 text-amber-900">
            {pendientes.length} pendientes
          </span>
          <span className="rounded-full bg-emerald-100 px-2.5 py-1 text-emerald-900">
            {aceptados.length} confirmados
          </span>
        </div>
      </div>

      {matches.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-200 bg-slate-50 p-4 text-center text-xs text-slate-500">
          Todavía no hay propuestas de match enviadas. Haz clic en{' '}
          <strong>“Proponer Match”</strong> en cualquier tarjeta del Copiloto Bedrock para iniciar la
          aceptación bilateral.
        </div>
      ) : (
        <div className="space-y-3">
          {matches.map((m) => {
            const isPending = m.estado === 'pendiente_aceptacion'
            const isAccepted = m.estado === 'aceptado'
            const isBusy = respondingMatchId === m.id

            return (
              <div
                key={m.id}
                className={`rounded-xl border p-4 transition-all ${
                  isAccepted
                    ? 'border-emerald-300 bg-emerald-50/50'
                    : isPending
                      ? 'border-amber-300 bg-amber-50/40'
                      : 'border-slate-200 bg-slate-50 opacity-80'
                }`}
              >
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="rounded-md bg-slate-900/5 px-2 py-0.5 text-[11px] font-bold text-slate-700">
                        {m.pilar}
                      </span>
                      {isPending && (
                        <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2.5 py-0.5 text-[11px] font-extrabold text-amber-900">
                          <Clock className="h-3 w-3" />
                          Esperando aceptación de {m.voluntario_nombre}
                        </span>
                      )}
                      {isAccepted && (
                        <span className="inline-flex items-center gap-1 rounded-full bg-emerald-600 px-2.5 py-0.5 text-[11px] font-extrabold text-white">
                          <CheckCircle2 className="h-3 w-3" />
                          Match Confirmado por ambas partes
                        </span>
                      )}
                      {m.estado === 'rechazado' && (
                        <span className="inline-flex items-center gap-1 rounded-full bg-rose-100 px-2.5 py-0.5 text-[11px] font-extrabold text-rose-800">
                          <XCircle className="h-3 w-3" />
                          Rechazado (Reasignado)
                        </span>
                      )}
                    </div>
                    <h3 className="mt-1.5 text-sm font-extrabold text-slate-900">{m.titulo}</h3>
                    <p className="text-xs text-slate-600">
                      Voluntario: <strong>{m.voluntario_nombre}</strong> ({m.distancia_metros} m) ↔{' '}
                      <strong>{m.destinatario}</strong> · {m.direccion_ref}
                    </p>
                  </div>

                  {isAccepted && m.voluntario_telefono && (
                    <span className="rounded-lg bg-white px-2.5 py-1 font-mono text-xs font-bold text-emerald-800 shadow-sm">
                      {m.voluntario_telefono}
                    </span>
                  )}
                </div>

                {m.motivo_rechazo && (
                  <p className="mt-2 text-xs text-rose-700">Motivo: {m.motivo_rechazo}</p>
                )}

                {isPending && (
                  <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-amber-200/70 pt-3">
                    <span className="text-[11px] font-medium text-slate-600">
                      Simula la respuesta de {m.voluntario_nombre}:
                    </span>
                    <div className="flex flex-wrap gap-2">
                      <button
                        type="button"
                        disabled={isBusy}
                        onClick={() => onResponderMatch(m.id, 'aceptar')}
                        className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-3.5 py-1.5 text-xs font-extrabold text-white shadow-sm hover:bg-emerald-700 disabled:opacity-50"
                      >
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        Aceptar como {m.voluntario_nombre}
                      </button>
                      <button
                        type="button"
                        disabled={isBusy}
                        onClick={() => onResponderMatch(m.id, 'rechazar')}
                        className="inline-flex items-center gap-1.5 rounded-xl border border-rose-300 bg-white px-3 py-1.5 text-xs font-bold text-rose-700 hover:bg-rose-50 disabled:opacity-50"
                      >
                        <RefreshCw className="h-3.5 w-3.5" />
                        No puedo (Reasignar)
                      </button>
                    </div>
                  </div>
                )}

                {isAccepted && m.mensaje_propuesto && (
                  <div className="mt-3 flex flex-wrap items-center justify-between gap-2 rounded-lg bg-white px-3 py-2 text-xs text-slate-700">
                    <span className="italic">“{m.mensaje_propuesto}”</span>
                    <button
                      type="button"
                      onClick={() => handleCopy(m)}
                      className="inline-flex items-center gap-1 rounded-md border border-emerald-300 px-2 py-1 text-[11px] font-bold text-emerald-800 hover:bg-emerald-50"
                    >
                      {copiedId === m.id ? <Check className="h-3 w-3" /> : <Copy className="h-3 w-3" />}
                      {copiedId === m.id ? 'Copiado' : 'Copiar'}
                    </button>
                  </div>
                )}
              </div>
            )
          })}
        </div>
      )}
    </section>
  )
}
