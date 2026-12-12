import TarjetaSeguimientoVivo from '../TarjetaSeguimientoVivo'

export default function EnCursoTab({
  matchesEnCurso = [],
  mensajesMatch = [],
  usuarioActual,
  usuarios = [],
  voluntarios = [],
  onResponderMatch,
  onEnviarMensajeMatch,
  onFinalizarYCalificar,
  onVerHistorial,
  busyMatchId,
  onIrExplorar,
}) {
  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-extrabold text-slate-900">
          Seguimiento en Vivo y Calificaciones
        </h3>
        <span className="rounded-full bg-slate-900 px-2.5 py-0.5 text-xs font-bold text-white">
          {matchesEnCurso.length}
        </span>
      </div>

      {matchesEnCurso.length === 0 ? (
        <div className="space-y-3 rounded-2xl border border-dashed border-slate-300 bg-slate-50 p-6 text-center text-xs text-slate-600">
          <p>
            Aún no tienes solicitudes en curso. Solicita comida o un apoyo vecinal desde{' '}
            <strong>Explorar</strong> para ver el seguimiento en vivo estilo Uber.
          </p>
          <button
            type="button"
            onClick={onIrExplorar}
            className="min-h-[42px] rounded-xl bg-slate-900 px-4 py-2 text-xs font-extrabold text-white hover:bg-slate-800"
          >
            Explorar ofertas cercanas
          </button>
        </div>
      ) : (
        matchesEnCurso.map((m) => (
          <TarjetaSeguimientoVivo
            key={m.id}
            match={m}
            mensajes={mensajesMatch.filter((msg) => msg.match_id === m.id)}
            usuarioActual={usuarioActual}
            usuarios={usuarios}
            voluntarios={voluntarios}
            onResponderMatch={onResponderMatch}
            onEnviarMensajeMatch={onEnviarMensajeMatch}
            onFinalizarYCalificar={onFinalizarYCalificar}
            onVerHistorial={onVerHistorial}
            busyMatchId={busyMatchId}
          />
        ))
      )}
    </div>
  )
}
