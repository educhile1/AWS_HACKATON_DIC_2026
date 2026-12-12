import { useState } from 'react'
import { Mic, MicOff, Send } from 'lucide-react'
import FormularioAlimento from '../FormularioAlimento'
import FormularioTrabajo from '../FormularioTrabajo'
import { iniciarDictadoVoz, soportadoReconocimientoVoz } from '../../../utils/voz'

export default function PublicarTab({
  publishMode,
  onChangePublishMode,
  reqPilar,
  onChangeReqPilar,
  usuarioActual,
  puntoBusqueda,
  radioMetros,
  onPublicarAlimento,
  onPublicarTrabajo,
  onCrearRequerimiento,
  onAfterPublishAlimento,
  onAfterPublishTrabajo,
  onAfterPublishReq,
  loading,
}) {
  const [reqDesc, setReqDesc] = useState('')
  const [escuchando, setEscuchando] = useState(false)
  const [vozMsg, setVozMsg] = useState(null)
  const vozSoportada = soportadoReconocimientoVoz()

  const handleHablarPedido = () => {
    setVozMsg(null)
    setEscuchando(true)
    const rec = iniciarDictadoVoz({
      onResult: (texto) => {
        setReqDesc((prev) => (prev ? `${prev} ${texto}` : texto))
        setVozMsg('Pedido transcrito por voz. Revisa y publica cuando estés listo.')
      },
      onError: (err) => setVozMsg(err),
      onEnd: () => setEscuchando(false),
    })
    if (!rec) setEscuchando(false)
  }

  const handleCrearReqSimple = async (e) => {
    e.preventDefault()
    if (!reqDesc.trim()) return
    await onCrearRequerimiento({
      pilar: reqPilar,
      solicitante: usuarioActual?.nombre || 'Vecino/a del barrio',
      descripcion: reqDesc.trim(),
      direccion_ref: puntoBusqueda?.direccion || usuarioActual?.direccion_ref || 'Barrio',
      lat: puntoBusqueda.lat,
      lng: puntoBusqueda.lng,
      urgencia: 'media',
      radio_metros: radioMetros,
    })
    setReqDesc('')
    onAfterPublishReq(reqPilar)
  }

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-3 gap-1.5 rounded-2xl bg-slate-100 p-1">
        <button
          type="button"
          onClick={() => onChangePublishMode('alimento')}
          className={`min-h-[44px] rounded-xl px-2 text-xs font-extrabold transition ${
            publishMode === 'alimento' ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-600'
          }`}
        >
          🍲 Comida
        </button>
        <button
          type="button"
          onClick={() => onChangePublishMode('trabajo')}
          className={`min-h-[44px] rounded-xl px-2 text-xs font-extrabold transition ${
            publishMode === 'trabajo' ? 'bg-white text-indigo-700 shadow-sm' : 'text-slate-600'
          }`}
        >
          💼 Trabajo ($)
        </button>
        <button
          type="button"
          onClick={() => onChangePublishMode('apoyo')}
          className={`min-h-[44px] rounded-xl px-2 text-xs font-extrabold transition ${
            publishMode === 'apoyo' ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-600'
          }`}
        >
          🛠️ Ayuda
        </button>
      </div>

      {publishMode === 'alimento' ? (
        <FormularioAlimento
          usuarioActual={usuarioActual}
          puntoBusqueda={puntoBusqueda}
          onPublicarAlimento={async (fd) => {
            await onPublicarAlimento(fd)
            onAfterPublishAlimento()
          }}
          loading={loading}
        />
      ) : publishMode === 'trabajo' ? (
        <FormularioTrabajo
          usuarioActual={usuarioActual}
          puntoBusqueda={puntoBusqueda}
          onPublicarTrabajo={async (payload) => {
            await onPublicarTrabajo(payload)
            if (onAfterPublishTrabajo) onAfterPublishTrabajo()
          }}
          loading={loading}
        />
      ) : (
        <form
          onSubmit={handleCrearReqSimple}
          className="space-y-3 rounded-2xl border border-slate-200 bg-white p-4"
        >
          <h3 className="text-sm font-extrabold text-slate-900">
            Solicitar Acompañamiento u Oficio
          </h3>
          <div>
            <label className="mb-1 block text-xs font-bold text-slate-700">Categoría</label>
            <select
              value={reqPilar}
              onChange={(e) => onChangeReqPilar(e.target.value)}
              className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2.5 text-xs font-bold"
            >
              <option value="Cuidado Mayor">👵 Cuidado Mayor (compras / farmacia / visita)</option>
              <option value="Manos del Barrio">🛠️ Manos del Barrio (oficios / herramientas)</option>
            </select>
          </div>
          <div>
            <div className="mb-1.5 flex items-center justify-between gap-2">
              <label className="block text-xs font-bold text-slate-700">
                ¿Qué necesitas en {puntoBusqueda?.direccion}?
              </label>
              <button
                type="button"
                onClick={handleHablarPedido}
                disabled={escuchando}
                aria-label="Hablar pedido usando el micrófono"
                className={`inline-flex min-h-[38px] items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-extrabold transition ${
                  escuchando
                    ? 'border-rose-500 bg-rose-600 text-white animate-pulse'
                    : vozSoportada
                      ? 'border-amber-300 bg-amber-50 text-amber-950 hover:bg-amber-100'
                      : 'border-slate-200 bg-slate-100 text-slate-600'
                }`}
              >
                {escuchando ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
                {escuchando ? 'Escuchando...' : '🎙️ Hablar pedido'}
              </button>
            </div>
            {vozMsg && (
              <p className="mb-1.5 rounded-lg bg-amber-50 px-2.5 py-1.5 text-[11px] font-semibold text-amber-900">
                {vozMsg}
              </p>
            )}
            <textarea
              rows={3}
              required
              value={reqDesc}
              onChange={(e) => setReqDesc(e.target.value)}
              placeholder="Ej: Necesito ayuda con una llave que gotea o retiro en farmacia..."
              className="w-full rounded-xl border border-slate-300 p-3 text-sm"
            />
          </div>
          <button
            type="submit"
            disabled={loading || !reqDesc.trim()}
            className="flex min-h-[48px] w-full items-center justify-center gap-2 rounded-2xl bg-slate-900 px-4 py-3 text-sm font-extrabold text-white hover:bg-slate-800 disabled:opacity-50"
          >
            <Send className="h-4 w-4" />
            Publicar Solicitud en el Mapa
          </button>
        </form>
      )}
    </div>
  )
}
