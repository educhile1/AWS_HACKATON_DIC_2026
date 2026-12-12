import { useState } from 'react'
import {
  Clock,
  CloudRain,
  MessageSquarePlus,
  Mic,
  MicOff,
  Play,
  Send,
  SlidersHorizontal,
  Thermometer,
} from 'lucide-react'
import { DIAS_SEMANA, EJEMPLOS_PEDIDO_LIBRE } from '../data/escenarios'
import { iniciarDictadoVoz } from '../utils/voz'

export default function ContextControls({
  contexto,
  onChangeContexto,
  onSimular,
  onEnviarPedidoLibre,
  loading,
}) {
  const [textoLibre, setTextoLibre] = useState('')
  const [escuchando, setEscuchando] = useState(false)
  const [vozMsg, setVozMsg] = useState(null)

  const handleHablar = () => {
    setVozMsg(null)
    setEscuchando(true)
    const rec = iniciarDictadoVoz({
      onResult: (texto) => setTextoLibre((prev) => (prev ? `${prev} ${texto}` : texto)),
      onError: (err) => setVozMsg(err),
      onEnd: () => setEscuchando(false),
    })
    if (!rec) setEscuchando(false)
  }

  const handleField = (key, value) => {
    onChangeContexto({ ...contexto, [key]: value })
  }

  const handleSubmitLibre = (e) => {
    e.preventDefault()
    if (!textoLibre.trim()) return
    onEnviarPedidoLibre(textoLibre.trim())
  }

  return (
    <div className="space-y-5">
      {/* Tarjeta 1: Controles de contexto barrial */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="mb-4 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <SlidersHorizontal className="h-5 w-5 text-amber-600" />
            <h2 className="text-base font-bold text-slate-900">
              Variables de Contexto del Barrio
            </h2>
          </div>
          <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-xs font-semibold text-amber-800">
            Input ML
          </span>
        </div>

        <div className="space-y-4">
          {/* Temperatura */}
          <div>
            <div className="mb-1 flex items-center justify-between text-sm">
              <label htmlFor="slider-temp" className="flex items-center gap-1.5 font-medium text-slate-700">
                <Thermometer className="h-4 w-4 text-orange-500" />
                Temperatura ambiente
              </label>
              <span className="font-mono font-bold text-slate-900">{contexto.temperatura}°C</span>
            </div>
            <input
              id="slider-temp"
              type="range"
              min="4"
              max="34"
              step="1"
              value={contexto.temperatura}
              onChange={(e) => handleField('temperatura', Number(e.target.value))}
              className="h-2 w-full cursor-pointer accent-amber-600"
            />
          </div>

          {/* Hora y Día */}
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <div className="mb-1 flex items-center justify-between text-sm">
                <label htmlFor="slider-hora" className="flex items-center gap-1.5 font-medium text-slate-700">
                  <Clock className="h-4 w-4 text-sky-600" />
                  Hora del día
                </label>
                <span className="font-mono font-bold text-slate-900">
                  {String(contexto.hora_del_dia).padStart(2, '0')}:00
                </span>
              </div>
              <input
                id="slider-hora"
                type="range"
                min="7"
                max="22"
                step="1"
                value={contexto.hora_del_dia}
                onChange={(e) => handleField('hora_del_dia', Number(e.target.value))}
                className="h-2 w-full cursor-pointer accent-sky-600"
              />
            </div>

            <div>
              <label htmlFor="select-dia" className="mb-1 block text-sm font-medium text-slate-700">
                Día de la semana
              </label>
              <select
                id="select-dia"
                value={contexto.dia_semana}
                onChange={(e) => handleField('dia_semana', Number(e.target.value))}
                className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-sm font-medium text-slate-800 focus:border-amber-500 focus:outline-none"
              >
                {DIAS_SEMANA.map((d) => (
                  <option key={d.value} value={d.value}>
                    {d.label}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {/* Días sin contacto + Solicitudes abiertas */}
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <div className="mb-1 flex items-center justify-between text-sm">
                <label htmlFor="slider-dias" className="font-medium text-slate-700">
                  Días sin contacto mayor
                </label>
                <span className="font-mono font-bold text-rose-700">
                  {contexto.dias_sin_contacto_mayor}d
                </span>
              </div>
              <input
                id="slider-dias"
                type="range"
                min="0"
                max="7"
                step="1"
                value={contexto.dias_sin_contacto_mayor}
                onChange={(e) => handleField('dias_sin_contacto_mayor', Number(e.target.value))}
                className="h-2 w-full cursor-pointer accent-rose-600"
              />
            </div>

            <div>
              <div className="mb-1 flex items-center justify-between text-sm">
                <label htmlFor="slider-solicitudes" className="font-medium text-slate-700">
                  Solicitudes abiertas
                </label>
                <span className="font-mono font-bold text-slate-900">
                  {contexto.solicitudes_abiertas}
                </span>
              </div>
              <input
                id="slider-solicitudes"
                type="range"
                min="0"
                max="10"
                step="1"
                value={contexto.solicitudes_abiertas}
                onChange={(e) => handleField('solicitudes_abiertas', Number(e.target.value))}
                className="h-2 w-full cursor-pointer accent-amber-600"
              />
            </div>
          </div>

          {/* Toggles booleanos */}
          <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
            <button
              type="button"
              onClick={() => handleField('lluvia', contexto.lluvia ? 0 : 1)}
              className={`flex items-center justify-between rounded-xl border px-3.5 py-2.5 text-sm font-semibold transition-all ${
                contexto.lluvia
                  ? 'border-sky-500 bg-sky-50 text-sky-900'
                  : 'border-slate-200 bg-slate-50 text-slate-600 hover:bg-slate-100'
              }`}
            >
              <span className="flex items-center gap-2">
                <CloudRain className="h-4 w-4" />
                Lluvia activa
              </span>
              <span className="rounded-md bg-white px-2 py-0.5 text-xs font-bold shadow-sm">
                {contexto.lluvia ? 'SÍ' : 'NO'}
              </span>
            </button>

            <button
              type="button"
              onClick={() =>
                handleField('cierre_comercio_proximo', contexto.cierre_comercio_proximo ? 0 : 1)
              }
              className={`flex items-center justify-between rounded-xl border px-3.5 py-2.5 text-sm font-semibold transition-all ${
                contexto.cierre_comercio_proximo
                  ? 'border-emerald-500 bg-emerald-50 text-emerald-900'
                  : 'border-slate-200 bg-slate-50 text-slate-600 hover:bg-slate-100'
              }`}
            >
              <span>Cierre comercio próximo</span>
              <span className="rounded-md bg-white px-2 py-0.5 text-xs font-bold shadow-sm">
                {contexto.cierre_comercio_proximo ? 'SÍ' : 'NO'}
              </span>
            </button>
          </div>

          <button
            type="button"
            disabled={loading}
            onClick={() => onSimular(contexto)}
            className="flex w-full items-center justify-center gap-2 rounded-xl bg-slate-900 px-4 py-3 text-sm font-bold text-white shadow-sm transition hover:bg-slate-800 disabled:opacity-60"
          >
            <Play className="h-4 w-4" />
            {loading ? 'Analizando barrio...' : 'Ejecutar Predicción + Copiloto'}
          </button>
        </div>
      </div>

      {/* Tarjeta 2: Pedido libre en lenguaje natural */}
      <form
        onSubmit={handleSubmitLibre}
        className="rounded-2xl border border-amber-200 bg-white p-5 shadow-sm"
      >
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <MessageSquarePlus className="h-5 w-5 text-orange-600" />
            <h2 className="text-base font-bold text-slate-900">
              Escribir pedido o aporte vecinal en lenguaje natural
            </h2>
          </div>
          <button
            type="button"
            onClick={handleHablar}
            disabled={escuchando}
            className={`inline-flex min-h-[38px] items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-extrabold transition ${
              escuchando
                ? 'border-rose-500 bg-rose-600 text-white animate-pulse'
                : 'border-amber-300 bg-amber-50 text-amber-950 hover:bg-amber-100'
            }`}
          >
            {escuchando ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
            {escuchando ? 'Escuchando...' : '🎙️ Hablar pedido'}
          </button>
        </div>
        {vozMsg && (
          <p className="mb-2 rounded-lg bg-amber-50 px-2.5 py-1.5 text-xs font-semibold text-amber-900">
            {vozMsg}
          </p>
        )}

        <textarea
          rows={3}
          value={textoLibre}
          onChange={(e) => setTextoLibre(e.target.value)}
          placeholder='Ej: "Mi abuela necesita ayuda con una llave que gotea y no puede ir a la farmacia"'
          className="w-full rounded-xl border border-slate-300 bg-amber-50/30 p-3 text-sm text-slate-800 placeholder:text-slate-400 focus:border-orange-500 focus:bg-white focus:outline-none"
        />

        <div className="mt-2.5 flex flex-wrap gap-1.5">
          {EJEMPLOS_PEDIDO_LIBRE.map((ejemplo, idx) => (
            <button
              key={idx}
              type="button"
              onClick={() => setTextoLibre(ejemplo)}
              className="rounded-full border border-slate-200 bg-slate-50 px-2.5 py-1 text-left text-[11px] font-medium text-slate-600 transition hover:border-orange-300 hover:bg-orange-50 hover:text-orange-800"
            >
              Usar ejemplo {idx + 1}
            </button>
          ))}
          <button
            type="button"
            onClick={() =>
              setTextoLibre('Urgente: se perdió un niño de 6 años con polera azul cerca de la plaza')
            }
            className="rounded-full border border-rose-200 bg-rose-50 px-2.5 py-1 text-left text-[11px] font-bold text-rose-700 transition hover:bg-rose-100"
          >
            Probar Emergencia General
          </button>
        </div>

        <button
          type="submit"
          disabled={loading || !textoLibre.trim()}
          className="mt-3.5 flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-orange-600 to-amber-600 px-4 py-2.5 text-sm font-bold text-white shadow-sm transition hover:from-orange-700 hover:to-amber-700 disabled:opacity-50"
        >
          <Send className="h-4 w-4" />
          Clasificar en Pilares y Generar Plan
        </button>
      </form>
    </div>
  )
}
