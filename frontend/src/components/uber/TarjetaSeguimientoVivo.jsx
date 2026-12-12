import { useState } from 'react'
import {
  Check,
  CheckCircle2,
  Clock,
  Copy,
  MessageCircle,
  Navigation,
  RefreshCw,
  Star,
  Volume2,
} from 'lucide-react'
import { leerEnVozAlta } from '../../utils/voz'

export default function TarjetaSeguimientoVivo({
  match,
  usuarioActual,
  usuarios = [],
  voluntarios = [],
  onResponderMatch,
  onFinalizarYCalificar,
  busyMatchId,
}) {
  const [copied, setCopied] = useState(false)
  const [showRating, setShowRating] = useState(false)
  const [rolEvaluador, setRolEvaluador] = useState('receptor')
  const [estrellas, setEstrellas] = useState(5)
  const [comentario, setComentario] = useState('')

  const isPending = match.estado === 'pendiente_aceptacion'
  const isAccepted = match.estado === 'aceptado'
  const isFinished = match.estado === 'finalizado'
  const isBusy = busyMatchId === match.id
  const rolesCalificados = match.roles_calificados || []
  const yaCalificoEsteRol = rolesCalificados.includes(rolEvaluador)

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(match.mensaje_propuesto || '')
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    } catch {
      setCopied(false)
    }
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

  return (
    <article
      className={`rounded-2xl border bg-white p-4 shadow-sm ${
        isAccepted
          ? 'border-emerald-400 ring-2 ring-emerald-100'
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
              Tu vecino está en camino
            </>
          ) : isPending ? (
            <>
              <Clock className="h-3 w-3" />
              Esperando aceptación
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
            aria-label="Leer estado en voz alta"
            onClick={() =>
              leerEnVozAlta(
                `${match.titulo}. Vecino asignado: ${match.voluntario_nombre}, a ${match.distancia_metros} metros. Estado: ${match.estado.replace('_', ' ')}.`
              )
            }
            className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-slate-200 text-slate-700 hover:bg-slate-100 focus-visible:ring-2 focus-visible:ring-slate-900"
          >
            <Volume2 className="h-4 w-4" />
          </button>
          <span className="text-xs font-bold text-slate-600">{match.pilar}</span>
        </div>
      </div>

      {/* Info del vecino asignado */}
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
        </div>
      </div>

      {/* Controles según estado */}
      {isPending && (
        <div className="mt-3.5 grid grid-cols-2 gap-2">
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
            Reasignar
          </button>
        </div>
      )}

      {(isAccepted || isFinished) && (
        <div className="mt-3.5 space-y-2.5">
          <div className="flex gap-2">
            <button
              type="button"
              onClick={handleCopy}
              className="flex min-h-[44px] flex-1 items-center justify-center gap-1.5 rounded-xl border border-emerald-300 bg-emerald-50 px-3 py-2 text-xs font-extrabold text-emerald-900 hover:bg-emerald-100"
            >
              {copied ? <Check className="h-4 w-4" /> : <MessageCircle className="h-4 w-4" />}
              {copied ? 'WhatsApp copiado' : 'WhatsApp / Mensaje'}
            </button>

            <button
              type="button"
              onClick={() => setShowRating((v) => !v)}
              className="flex min-h-[44px] flex-1 items-center justify-center gap-1.5 rounded-xl bg-slate-900 px-3 py-2 text-xs font-extrabold text-white hover:bg-slate-800"
            >
              <Star className="h-4 w-4" />
              Finalizar y Calificar
            </button>
          </div>

          {showRating && (
            <form
              onSubmit={handleEnviarCalificacion}
              className="space-y-2.5 rounded-xl border border-slate-200 bg-slate-50 p-3"
            >
              <div className="flex items-center justify-between gap-2">
                <label className="text-xs font-bold text-slate-700">¿Quién califica?</label>
                <select
                  value={rolEvaluador}
                  onChange={(e) => setRolEvaluador(e.target.value)}
                  className="rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs font-semibold"
                >
                  <option value="receptor">Quien recibió la ayuda</option>
                  <option value="entregador">Quien entregó la ayuda</option>
                </select>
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
                  : 'Enviar Calificación'}
              </button>
            </form>
          )}
        </div>
      )}
    </article>
  )
}
