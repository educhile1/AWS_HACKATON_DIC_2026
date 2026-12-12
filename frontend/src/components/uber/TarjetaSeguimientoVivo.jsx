import { useEffect, useState } from 'react'
import {
  CheckCircle2,
  Clock,
  History,
  Lock,
  MessageCircle,
  Navigation,
  RefreshCw,
  Send,
  Star,
  Volume2,
} from 'lucide-react'
import { leerEnVozAlta } from '../../utils/voz'

const PASOS_UBER = [
  { num: 1, label: '1. Solicitado' },
  { num: 2, label: '2. Aceptado' },
  { num: 3, label: '3. En camino' },
  { num: 4, label: '4. Completado' },
]

const RESPUESTAS_RAPIDAS = ['Voy en camino 🚶', 'Ya llegué afuera 📍', '¡Muchas gracias! 🙏']

export default function TarjetaSeguimientoVivo({
  match,
  mensajes = [],
  usuarioActual,
  usuarios = [],
  voluntarios = [],
  onResponderMatch,
  onEnviarMensajeMatch,
  onFinalizarYCalificar,
  onVerHistorial,
  busyMatchId,
}) {
  const [showChat, setShowChat] = useState(false)
  const [textoChat, setTextoChat] = useState('')
  const [sendingChat, setSendingChat] = useState(false)
  const [showRating, setShowRating] = useState(false)
  const [estrellas, setEstrellas] = useState(5)
  const [comentario, setComentario] = useState('')

  const isPending = match.estado === 'pendiente_aceptacion'
  const isAccepted = match.estado === 'aceptado'
  const isFinished = match.estado === 'finalizado'
  const isBusy = busyMatchId === match.id

  const inicial = (match.voluntario_nombre || 'V').charAt(0).toUpperCase()
  const usuarioMatch = usuarios.find(
    (u) =>
      (match.voluntario_id && u.id === match.voluntario_id) ||
      (match.voluntario_nombre &&
        u.nombre?.toLowerCase() === match.voluntario_nombre.toLowerCase())
  )
  const volMatch = voluntarios.find(
    (v) =>
      (match.voluntario_id && v.id === match.voluntario_id) ||
      (match.voluntario_nombre &&
        v.nombre?.toLowerCase() === match.voluntario_nombre.toLowerCase())
  )
  const ratingReal = Number(usuarioMatch?.rating ?? volMatch?.calificacion ?? 5.0).toFixed(1)

  const uid = usuarioActual?.id
  const uname = (usuarioActual?.nombre || '').trim().toLowerCase()
  const esOfertante = Boolean(
    usuarioActual &&
      ((uid && match.voluntario_id === uid) ||
        (uid && volMatch?.usuario_id === uid) ||
        (uname && (match.voluntario_nombre || '').trim().toLowerCase() === uname))
  )
  const esSolicitante = Boolean(
    usuarioActual &&
      ((uid && match.solicitante_id === uid) ||
        (uname && (match.destinatario || '').trim().toLowerCase() === uname))
  )

  const [rolEvaluador, setRolEvaluador] = useState(esOfertante ? 'entregador' : 'receptor')
  useEffect(() => {
    setRolEvaluador(esOfertante ? 'entregador' : 'receptor')
  }, [esOfertante, uid])

  const rolesCalificados = match.roles_calificados || []
  const yaCalificoEsteRol = rolesCalificados.includes(rolEvaluador)

  const contraparteNombre = esOfertante ? match.destinatario : match.voluntario_nombre
  const contraparteIdRaw = esOfertante
    ? match.solicitante_id
    : usuarioMatch?.id || volMatch?.usuario_id || match.voluntario_id
  const contraparteUsuarioId = usuarios.some((u) => u.id === contraparteIdRaw)
    ? contraparteIdRaw
    : usuarios.find(
        (u) =>
          contraparteNombre &&
          u.nombre?.trim().toLowerCase() === contraparteNombre.trim().toLowerCase()
      )?.id || null

  // Progreso de 4 pasos estilo Uber
  const tieneMensajeEnCamino = mensajes.some((m) =>
    /en camino|llegu|afuera/i.test(m.texto || '')
  )
  const pasoActual = isFinished
    ? 4
    : isAccepted && tieneMensajeEnCamino
      ? 3
      : isAccepted
        ? 2
        : 1

  const enviarRapido = async (texto) => {
    if (!texto?.trim() || !onEnviarMensajeMatch) return
    setSendingChat(true)
    try {
      await onEnviarMensajeMatch(match.id, texto.trim())
    } finally {
      setSendingChat(false)
    }
  }

  const handleEnviarChat = async (e) => {
    e.preventDefault()
    if (!textoChat.trim()) return
    await enviarRapido(textoChat.trim())
    setTextoChat('')
  }

  const handleEnviarCalificacion = async (e) => {
    e.preventDefault()
    const evaluadoEsVoluntario = rolEvaluador === 'receptor'
    await onFinalizarYCalificar({
      match_id: match.id,
      rol_evaluador: rolEvaluador,
      evaluador_nombre:
        usuarioActual?.nombre || (evaluadoEsVoluntario ? match.destinatario : match.voluntario_nombre),
      evaluado_id: evaluadoEsVoluntario ? match.voluntario_id : match.solicitante_id,
      evaluado_nombre: evaluadoEsVoluntario ? match.voluntario_nombre : match.destinatario,
      estrellas,
      comentario,
    })
    setComentario('')
    setShowRating(false)
  }

  return (
    <article
      className={`rounded-2xl border bg-white p-4 shadow-sm ${
        isAccepted
          ? 'border-emerald-400 ring-2 ring-emerald-100'
          : isPending && esOfertante
            ? 'border-amber-400 ring-2 ring-amber-100'
            : isPending
              ? 'border-amber-300 ring-1 ring-amber-100'
              : 'border-slate-200'
      }`}
    >
      {/* Banner estado tipo Uber */}
      <div className="mb-3 flex items-center justify-between gap-2">
        <span
          className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-extrabold ${
            isAccepted
              ? 'bg-emerald-600 text-white'
              : isPending && esOfertante
                ? 'bg-amber-500 text-slate-950'
                : isPending
                  ? 'bg-amber-100 text-amber-900'
                  : isFinished
                    ? 'bg-slate-800 text-white'
                    : 'bg-slate-100 text-slate-700'
          }`}
        >
          {isAccepted ? (
            <>
              <Navigation className="h-3 w-3" />
              {pasoActual >= 3 ? 'En camino al punto' : 'Match aceptado'}
            </>
          ) : isPending && esOfertante ? (
            <>
              <Clock className="h-3 w-3" />
              Solicitud por aprobar
            </>
          ) : isPending ? (
            <>
              <Clock className="h-3 w-3" />
              Esperando confirmación
            </>
          ) : isFinished ? (
            <>
              <CheckCircle2 className="h-3 w-3" />
              Ayuda completada
            </>
          ) : (
            'Reasignado / Rechazado'
          )}
        </span>
        <div className="flex items-center gap-1.5">
          <button
            type="button"
            aria-label="Escuchar resumen del seguimiento"
            onClick={() =>
              leerEnVozAlta(
                `${match.titulo}. Vecino asignado: ${match.voluntario_nombre}, a ${match.distancia_metros} metros. Paso actual: ${PASOS_UBER[pasoActual - 1]?.label}.`
              )
            }
            className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-slate-200 text-slate-700 hover:bg-slate-100 focus-visible:ring-2 focus-visible:ring-slate-900"
          >
            <Volume2 className="h-4 w-4" />
          </button>
          <span className="text-xs font-bold text-slate-600">{match.pilar}</span>
        </div>
      </div>

      {/* Barra de progreso visual de 4 pasos */}
      <div className="mb-3.5 rounded-xl bg-slate-50 p-2.5">
        <div className="grid grid-cols-4 gap-1">
          {PASOS_UBER.map((paso) => {
            const activo = paso.num <= pasoActual
            const actual = paso.num === pasoActual
            return (
              <div key={paso.num} className="flex flex-col items-center text-center">
                <div
                  className={`h-1.5 w-full rounded-full transition-colors ${
                    activo ? 'bg-emerald-500' : 'bg-slate-200'
                  }`}
                />
                <span
                  className={`mt-1 text-[10px] leading-tight ${
                    actual
                      ? 'font-extrabold text-emerald-800'
                      : activo
                        ? 'font-bold text-slate-700'
                        : 'font-medium text-slate-400'
                  }`}
                >
                  {paso.label}
                </span>
              </div>
            )
          })}
        </div>
      </div>

      {/* Info del vecino asignado + etiqueta de tu rol */}
      <div className="flex items-center gap-3">
        <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-slate-900 text-base font-extrabold text-white">
          {inicial}
        </div>
        <div className="min-w-0 flex-1">
          <div className="flex items-center justify-between gap-2">
            <p className="truncate text-sm font-extrabold text-slate-900">
              {match.voluntario_nombre}
            </p>
            <span className="inline-flex items-center gap-1 text-xs font-bold text-slate-800">
              <Star className="h-3.5 w-3.5 fill-amber-400 text-amber-400" />
              {ratingReal}
            </span>
          </div>
          <p className="truncate text-xs text-slate-600">{match.titulo}</p>
          <p className="text-xs font-semibold text-emerald-700">
            a {match.distancia_metros} m · Destino: {match.destinatario}
          </p>
          {(esOfertante || esSolicitante) && (
            <span className="mt-1 inline-block rounded-md bg-slate-100 px-2 py-0.5 text-[10px] font-extrabold text-slate-700">
              Tu rol: {esOfertante ? 'Entregador / Ofertante' : 'Solicitante / Receptor'}
            </span>
          )}
          {contraparteUsuarioId && onVerHistorial && (
            <button
              type="button"
              onClick={() => onVerHistorial(contraparteUsuarioId)}
              className="mt-1.5 inline-flex items-center gap-1 rounded-lg border border-indigo-200 bg-indigo-50 px-2.5 py-1 text-[11px] font-extrabold text-indigo-900 hover:bg-indigo-100"
            >
              <History className="h-3.5 w-3.5" />
              Ver historial de {contraparteNombre}
            </button>
          )}
        </div>
      </div>

      {/* Controles diferenciados según rol en pendiente */}
      {isPending && (
        esOfertante ? (
          <div className="mt-3.5 space-y-2">
            <p className="rounded-xl bg-amber-50 px-3 py-2 text-xs font-bold text-amber-950">
              🔔 {match.destinatario} solicitó tu apoyo. ¿Confirmas la entrega o retiro?
            </p>
            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                disabled={isBusy}
                onClick={() => onResponderMatch(match.id, 'aceptar')}
                className="flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl bg-emerald-600 px-3 py-2 text-xs font-extrabold text-white hover:bg-emerald-700 disabled:opacity-50"
              >
                <CheckCircle2 className="h-4 w-4" />
                Aceptar Match
              </button>
              <button
                type="button"
                disabled={isBusy}
                onClick={() => onResponderMatch(match.id, 'rechazar')}
                className="flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl border border-rose-300 bg-rose-50 px-3 py-2 text-xs font-bold text-rose-700 hover:bg-rose-100 disabled:opacity-50"
              >
                <RefreshCw className="h-4 w-4" />
                Rechazar / Reasignar
              </button>
            </div>
          </div>
        ) : (
          <div className="mt-3.5 rounded-xl border border-amber-200 bg-amber-50/70 px-3 py-2.5 text-xs text-amber-950">
            <p className="font-extrabold">
              ⏳ Esperando confirmación de {match.voluntario_nombre}...
            </p>
            <p className="mt-0.5 text-[11px] text-amber-800">
              Solo el vecino ofertante o voluntario asignado puede aceptar o reasignar esta solicitud.
            </p>
          </div>
        )
      )}

      {/* Botón Chat Privado + Finalizar y Calificar */}
      {(isAccepted || isFinished || isPending) && (
        <div className="mt-3.5 space-y-2.5">
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => setShowChat((v) => !v)}
              className="flex min-h-[44px] flex-1 items-center justify-center gap-1.5 rounded-xl border border-sky-300 bg-sky-50 px-3 py-2 text-xs font-extrabold text-sky-900 hover:bg-sky-100"
            >
              <MessageCircle className="h-4 w-4" />
              Chat Rápido ({mensajes.length})
            </button>

            {(isAccepted || isFinished) && (
              <button
                type="button"
                onClick={() => setShowRating((v) => !v)}
                className="flex min-h-[44px] flex-1 items-center justify-center gap-1.5 rounded-xl bg-slate-900 px-3 py-2 text-xs font-extrabold text-white hover:bg-slate-800"
              >
                <Star className="h-4 w-4" />
                Finalizar y Calificar
              </button>
            )}
          </div>

          {showChat && (
            <div className="space-y-2.5 rounded-xl border border-sky-200 bg-sky-50/50 p-3">
              <div className="flex items-center justify-between text-[11px] font-bold text-sky-900">
                <span className="inline-flex items-center gap-1">
                  <Lock className="h-3 w-3" />
                  Chat interno en vivo · Teléfonos ocultos
                </span>
                <span className="text-sky-700">{mensajes.length} msgs</span>
              </div>

              {/* 3 botones de respuesta rápida en 1 toque */}
              <div className="flex flex-wrap gap-1.5">
                {RESPUESTAS_RAPIDAS.map((rapida) => (
                  <button
                    key={rapida}
                    type="button"
                    disabled={sendingChat}
                    onClick={() => enviarRapido(rapida)}
                    className="min-h-[34px] rounded-full border border-sky-300 bg-white px-2.5 py-1 text-[11px] font-extrabold text-sky-900 shadow-sm transition hover:bg-sky-100 disabled:opacity-50"
                  >
                    {rapida}
                  </button>
                ))}
              </div>

              <div className="max-h-40 space-y-1.5 overflow-y-auto pr-1">
                {mensajes.length === 0 ? (
                  <p className="rounded-lg bg-white/80 p-2 text-[11px] text-slate-600">
                    Toca una respuesta rápida arriba o escribe un mensaje sin compartir tu teléfono.
                  </p>
                ) : (
                  mensajes.map((msg) => {
                    const esMio =
                      (uid && msg.remitente_id === uid) ||
                      (uname && (msg.remitente_nombre || '').trim().toLowerCase() === uname)
                    return (
                      <div
                        key={msg.id}
                        className={`rounded-xl px-2.5 py-1.5 text-xs ${
                          esMio
                            ? 'ml-6 bg-slate-900 text-white'
                            : 'mr-6 border border-slate-200 bg-white text-slate-800'
                        }`}
                      >
                        <div className="flex items-center justify-between gap-2 text-[10px] opacity-80">
                          <span className="font-extrabold">{msg.remitente_nombre}</span>
                          <span>{msg.creado_en?.slice(11, 16) || ''}</span>
                        </div>
                        <p className="mt-0.5 leading-snug">{msg.texto}</p>
                      </div>
                    )
                  })
                )}
              </div>

              <form onSubmit={handleEnviarChat} className="flex gap-1.5">
                <input
                  type="text"
                  value={textoChat}
                  onChange={(e) => setTextoChat(e.target.value)}
                  placeholder="Escribe un mensaje..."
                  maxLength={500}
                  className="min-h-[38px] flex-1 rounded-xl border border-slate-300 bg-white px-3 text-xs focus:border-slate-900 focus:outline-none"
                />
                <button
                  type="submit"
                  disabled={sendingChat || !textoChat.trim()}
                  className="inline-flex min-h-[38px] items-center justify-center rounded-xl bg-slate-900 px-3 text-xs font-extrabold text-white hover:bg-emerald-600 disabled:opacity-50"
                >
                  <Send className="h-3.5 w-3.5" />
                </button>
              </form>
            </div>
          )}

          {(isAccepted || isFinished) && showRating && (
            <form
              onSubmit={handleEnviarCalificacion}
              className="space-y-2.5 rounded-xl border border-amber-200 bg-amber-50/40 p-3"
            >
              <div className="flex items-center justify-between gap-2">
                <label className="text-xs font-bold text-slate-700">Tu rol al calificar</label>
                <span className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs font-extrabold text-slate-800">
                  {rolEvaluador === 'entregador'
                    ? 'Quien entregó la ayuda'
                    : 'Quien recibió la ayuda'}
                </span>
              </div>

              <div className="flex items-center gap-1">
                {[1, 2, 3, 4, 5].map((n) => (
                  <button
                    key={n}
                    type="button"
                    onClick={() => setEstrellas(n)}
                    className="p-1 focus-visible:ring-2 focus-visible:ring-slate-900"
                    aria-label={`${n} estrellas`}
                    aria-pressed={n <= estrellas}
                  >
                    <Star
                      className={`h-6 w-6 ${
                        n <= estrellas ? 'fill-amber-400 text-amber-400' : 'text-slate-300'
                      }`}
                    />
                  </button>
                ))}
                <span className="ml-2 text-xs font-bold text-slate-700">{estrellas}/5</span>
              </div>

              <input
                type="text"
                value={comentario}
                onChange={(e) => setComentario(e.target.value)}
                placeholder="Comentario breve de agradecimiento o feedback..."
                className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs"
              />

              <button
                type="submit"
                disabled={isBusy || yaCalificoEsteRol}
                className="min-h-[42px] w-full rounded-xl bg-amber-500 px-3 py-2 text-xs font-extrabold text-slate-950 hover:bg-amber-400 disabled:opacity-50"
              >
                {yaCalificoEsteRol
                  ? `Ya calificaste como ${rolEvaluador}`
                  : 'Finalizar Ayuda y Enviar Calificación'}
              </button>
            </form>
          )}
        </div>
      )}
    </article>
  )
}
