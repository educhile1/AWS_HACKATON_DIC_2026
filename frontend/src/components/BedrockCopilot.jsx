import { useState } from 'react'
import {
  Check,
  CheckCircle2,
  Clock,
  Copy,
  Handshake,
  HeartHandshake,
  MapPin,
  Megaphone,
  MessageCircle,
  RefreshCw,
  Sparkles,
  Store,
  UserCheck,
  Volume2,
  Wrench,
} from 'lucide-react'
import { leerEnVozAlta } from '../utils/voz'

const PILAR_STYLES = {
  'Cuidado Mayor': {
    badge: 'border-rose-200 bg-rose-100 text-rose-800',
    border: 'border-rose-200',
    iconBg: 'bg-rose-50 text-rose-600',
    Icon: HeartHandshake,
  },
  'Mesa Compartida': {
    badge: 'border-emerald-200 bg-emerald-100 text-emerald-800',
    border: 'border-emerald-200',
    iconBg: 'bg-emerald-50 text-emerald-600',
    Icon: Store,
  },
  'Manos del Barrio': {
    badge: 'border-amber-200 bg-amber-100 text-amber-900',
    border: 'border-amber-200',
    iconBg: 'bg-amber-50 text-amber-700',
    Icon: Wrench,
  },
  'Emergencia General': {
    badge: 'border-rose-300 bg-rose-600 text-white',
    border: 'border-rose-400',
    iconBg: 'bg-rose-100 text-rose-700',
    Icon: Megaphone,
  },
}

export default function BedrockCopilot({
  bedrockPlan,
  matches = [],
  onProponerMatch,
  onResponderMatch,
  proposingAccionId,
  respondingMatchId,
  pedidoMetadata,
}) {
  const [copiedId, setCopiedId] = useState(null)

  const handleCopy = async (id, text) => {
    try {
      await navigator.clipboard.writeText(text)
      setCopiedId(id)
      setTimeout(() => setCopiedId(null), 2000)
    } catch {
      setCopiedId(null)
    }
  }

  if (!bedrockPlan) {
    return (
      <div className="rounded-2xl border border-slate-200 bg-white p-8 text-center text-slate-500">
        Selecciona un escenario o envía un pedido vecinal para activar el Copiloto Comunitario.
      </div>
    )
  }

  const acciones = bedrockPlan.acciones_recomendadas || []

  return (
    <section
      aria-label="Recomendaciones del Copiloto Comunitario Amazon Bedrock"
      className="space-y-4"
    >
      {/* Cabecera cálida Bedrock */}
      <div className="rounded-2xl border border-amber-200 bg-gradient-to-br from-white via-amber-50/60 to-orange-50/70 p-5 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="flex items-start gap-3">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-orange-600 text-white shadow-sm">
              <Sparkles className="h-5 w-5" />
            </div>
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="text-lg font-extrabold text-slate-900">
                  Copiloto Comunitario — Amazon Bedrock
                </h2>
                <span className="rounded-full bg-orange-100 px-2.5 py-0.5 text-xs font-bold text-orange-800">
                  IA Prescriptiva Humana
                </span>
              </div>
              <p className="mt-1 text-sm leading-relaxed text-slate-700">
                {bedrockPlan.resumen_ejecutivo}
              </p>
            </div>
          </div>

          <span className="rounded-xl border border-amber-300 bg-white px-3 py-1.5 text-xs font-bold text-slate-800">
            {bedrockPlan.nivel_urgencia}
          </span>
        </div>

        {pedidoMetadata && (
          <div className="mt-3 rounded-xl border border-orange-200 bg-white/90 px-3.5 py-2.5 text-xs text-slate-700">
            <span className="font-bold text-orange-800">{pedidoMetadata.tipo_mensaje}:</span> «
            {pedidoMetadata.texto_original}» · Clasificación:{' '}
            <strong>{pedidoMetadata.pilares_detectados.join(' + ')}</strong>
          </div>
        )}
      </div>

      {/* Tarjetas de acción */}
      <div className="space-y-4">
        {acciones.map((accion) => {
          const style = PILAR_STYLES[accion.pilar] || PILAR_STYLES['Manos del Barrio']
          const PilarIcon = style.Icon
          const esEmergencia = Boolean(accion.es_emergencia)

          // Buscar el match activo más reciente asociado a esta acción
          const matchActual = matches.find((m) => m.accion_id === accion.id) || null
          const matchEstado = matchActual?.estado || 'sin_proponer'
          const isProposing = proposingAccionId === accion.id
          const isResponding = matchActual && respondingMatchId === matchActual.id

          const vol = accion.voluntario_asignado || {}
          const dest = accion.destinatario_o_comercio || {}
          const nombreVolMostrar = matchActual ? matchActual.voluntario_nombre : vol.nombre
          const distMostrar = matchActual ? matchActual.distancia_metros : vol.distancia_metros

          return (
            <article
              key={accion.id}
              className={`rounded-2xl border bg-white p-5 shadow-sm transition-all ${
                esEmergencia
                  ? 'border-rose-400 bg-rose-50/20 ring-2 ring-rose-100'
                  : matchEstado === 'aceptado'
                    ? 'border-emerald-400 ring-2 ring-emerald-100'
                    : matchEstado === 'pendiente_aceptacion'
                      ? 'border-amber-400 ring-2 ring-amber-100'
                      : style.border
              }`}
            >
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div className="flex items-center gap-2.5">
                  <div className={`flex h-9 w-9 items-center justify-center rounded-xl ${style.iconBg}`}>
                    <PilarIcon className="h-5 w-5" />
                  </div>
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className={`rounded-full border px-2.5 py-0.5 text-xs font-bold ${style.badge}`}>
                        {accion.pilar}
                      </span>
                      {esEmergencia ? (
                        <span className="rounded-full bg-rose-100 px-2.5 py-0.5 text-[11px] font-extrabold uppercase text-rose-800">
                          DIFUSIÓN GENERAL — NO REQUIERE MATCH
                        </span>
                      ) : (
                        <span className="text-xs font-semibold text-slate-500">
                          Prioridad {accion.prioridad} · Score {(accion.probabilidad_origen * 100).toFixed(0)}%
                        </span>
                      )}
                    </div>
                    <h3 className="mt-1 text-base font-extrabold text-slate-900">
                      {accion.titulo}
                    </h3>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() =>
                    leerEnVozAlta(
                      `${accion.pilar}: ${accion.titulo}. ${accion.alerta_natural}. ${
                        nombreVolMostrar
                          ? `Vecino asignado: ${nombreVolMostrar}, a ${distMostrar} metros.`
                          : ''
                      }`
                    )
                  }
                  className="inline-flex min-h-[38px] shrink-0 items-center gap-1.5 rounded-xl border border-amber-300 bg-amber-50 px-2.5 py-1.5 text-xs font-extrabold text-amber-950 hover:bg-amber-100"
                >
                  <Volume2 className="h-4 w-4" />
                  🔊 Escuchar resumen
                </button>
              </div>

              <p className="mt-3 text-sm leading-relaxed text-slate-700">{accion.alerta_natural}</p>

              {/* Emparejamiento voluntario + destinatario */}
              <div className="mt-4 grid grid-cols-1 gap-3 rounded-xl bg-slate-50 p-3.5 sm:grid-cols-2">
                <div>
                  <div className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-slate-500">
                    {esEmergencia ? (
                      <>
                        <Megaphone className="h-3.5 w-3.5 text-rose-600" />
                        Alcance de alerta
                      </>
                    ) : (
                      <>
                        <UserCheck className="h-3.5 w-3.5 text-emerald-600" />
                        Contraparte sugerida
                      </>
                    )}
                  </div>

                  {esEmergencia ? (
                    <>
                      <p className="mt-1 font-bold text-rose-800">
                        Todo el barrio sin restricción de radio
                      </p>
                      <p className="text-xs text-slate-600">
                        Visible de inmediato en el mapa y banner de emergencias.
                      </p>
                    </>
                  ) : accion.voluntario_asignado ? (
                    <>
                      <p className="mt-1 font-bold text-slate-900">
                        {nombreVolMostrar}{' '}
                        <span className="ml-1 rounded-md bg-emerald-100 px-1.5 py-0.5 text-xs font-bold text-emerald-800">
                          a {distMostrar} m
                        </span>
                      </p>
                      <p className="text-xs text-slate-600">{vol.rol}</p>
                      {vol.recursos?.length > 0 && (
                        <p className="mt-1 text-xs text-slate-500">
                          Recursos: {vol.recursos.slice(0, 3).join(', ')}
                        </p>
                      )}
                    </>
                  ) : (
                    <>
                      <p className="mt-1 font-bold text-amber-800">
                        Sin voluntarios dentro del radio
                      </p>
                      <p className="text-xs text-slate-600">
                        Amplía el radio a 500 m o 1000 m en el mapa.
                      </p>
                    </>
                  )}
                </div>

                <div>
                  <div className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-slate-500">
                    <MapPin className="h-3.5 w-3.5 text-orange-600" />
                    Destinatario / Ubicación
                  </div>
                  <p className="mt-1 font-bold text-slate-900">{dest.nombre}</p>
                  <p className="text-xs text-slate-600">{dest.detalle}</p>
                  <p className="mt-0.5 text-xs font-medium text-slate-500">{dest.ubicacion}</p>
                </div>
              </div>

              <p className="mt-3 text-xs text-slate-600">
                <strong>Criterio:</strong> {accion.justificacion_emparejamiento}
              </p>

              {/* Mensaje listo para WhatsApp / difusión */}
              <div
                className={`mt-4 rounded-xl border p-3.5 ${
                  esEmergencia
                    ? 'border-rose-200 bg-rose-50/70'
                    : 'border-emerald-200 bg-emerald-50/60'
                }`}
              >
                <div className="mb-1.5 flex items-center justify-between gap-2">
                  <span
                    className={`flex items-center gap-1.5 text-xs font-bold ${
                      esEmergencia ? 'text-rose-900' : 'text-emerald-900'
                    }`}
                  >
                    <MessageCircle className="h-4 w-4" />
                    {esEmergencia
                      ? 'Aviso de difusión general listo para compartir'
                      : `Mensaje listo para enviar (${accion.canal_sugerido})`}
                  </span>
                  <button
                    type="button"
                    onClick={() => handleCopy(accion.id, accion.mensaje_whatsapp)}
                    className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs font-bold text-slate-800 transition hover:bg-slate-100"
                  >
                    {copiedId === accion.id ? (
                      <>
                        <Check className="h-3.5 w-3.5 text-emerald-600" />
                        Copiado
                      </>
                    ) : (
                      <>
                        <Copy className="h-3.5 w-3.5" />
                        Copiar mensaje
                      </>
                    )}
                  </button>
                </div>
                <p className="text-sm italic leading-relaxed text-slate-800">
                  “{accion.mensaje_whatsapp}”
                </p>
              </div>

              {/* Acciones de Match Bilateral (o indicador de difusión general para emergencias) */}
              {!esEmergencia && (
                <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-3">
                  <span className="text-xs text-slate-500">
                    {vol.telefono ? `Contacto directo: ${vol.telefono}` : 'Red vecinal verificada'}
                  </span>

                  {!accion.voluntario_asignado ? (
                    <span className="rounded-xl border border-amber-200 bg-amber-50 px-3 py-1.5 text-xs font-bold text-amber-800">
                      Amplía el radio en el mapa para proponer match
                    </span>
                  ) : matchEstado === 'aceptado' ? (
                    <span className="inline-flex items-center gap-1.5 rounded-xl border border-emerald-300 bg-emerald-100 px-3.5 py-2 text-xs font-extrabold text-emerald-900">
                      <CheckCircle2 className="h-4 w-4" />
                      Match Confirmado por ambas partes ({nombreVolMostrar})
                    </span>
                  ) : matchEstado === 'pendiente_aceptacion' && matchActual ? (
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="inline-flex items-center gap-1 rounded-lg bg-amber-100 px-2.5 py-1.5 text-xs font-bold text-amber-900">
                        <Clock className="h-3.5 w-3.5" />
                        Esperando aceptación de {nombreVolMostrar}
                      </span>
                      <button
                        type="button"
                        disabled={isResponding}
                        onClick={() => onResponderMatch(matchActual.id, 'aceptar')}
                        className="inline-flex items-center gap-1 rounded-xl bg-emerald-600 px-3 py-1.5 text-xs font-extrabold text-white shadow-sm hover:bg-emerald-700 disabled:opacity-50"
                      >
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        Aceptar Match
                      </button>
                      <button
                        type="button"
                        disabled={isResponding}
                        onClick={() => onResponderMatch(matchActual.id, 'rechazar')}
                        className="inline-flex items-center gap-1 rounded-xl border border-rose-300 bg-white px-3 py-1.5 text-xs font-bold text-rose-700 hover:bg-rose-50 disabled:opacity-50"
                      >
                        <RefreshCw className="h-3.5 w-3.5" />
                        Rechazar y reasignar
                      </button>
                    </div>
                  ) : (
                    <button
                      type="button"
                      disabled={isProposing}
                      onClick={() => onProponerMatch(accion)}
                      className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2 text-sm font-bold text-white shadow-sm transition hover:bg-indigo-700 disabled:opacity-50"
                    >
                      <Handshake className="h-4 w-4" />
                      {isProposing ? 'Enviando propuesta...' : `Proponer Match a ${vol.nombre}`}
                    </button>
                  )}
                </div>
              )}
            </article>
          )
        })}
      </div>
    </section>
  )
}
