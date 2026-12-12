import { useState } from 'react'
import { AlertTriangle, Flame, MapPin, PawPrint, ShieldAlert, Users, X } from 'lucide-react'

const OPCIONES_PRINCIPALES = [
  {
    tipo: 'robo',
    label: 'Robo / Seguridad',
    Icon: ShieldAlert,
    style: 'border-rose-500 bg-rose-600 text-white',
    idle: 'border-rose-200 bg-rose-50 text-rose-900',
  },
  {
    tipo: 'incendio',
    label: 'Incendio / Emergencia',
    Icon: Flame,
    style: 'border-red-700 bg-red-700 text-white',
    idle: 'border-red-200 bg-red-50 text-red-900',
  },
]

const OPCIONES_EXTRA = [
  { tipo: 'nino_perdido', label: 'Niño/a perdido/a', Icon: Users },
  { tipo: 'animal_perdido', label: 'Animal perdido', Icon: PawPrint },
]

export default function ModalAlertaUrgente({
  open,
  puntoBusqueda,
  usuarioActual,
  onClose,
  onEnviarAlerta,
  loading,
}) {
  const [tipo, setTipo] = useState('robo')
  const [descripcion, setDescripcion] = useState('')
  const [confirmando, setConfirmando] = useState(false)

  if (!open) return null

  const etiquetaTipo =
    OPCIONES_PRINCIPALES.find((o) => o.tipo === tipo)?.label ||
    OPCIONES_EXTRA.find((o) => o.tipo === tipo)?.label ||
    tipo

  const handlePaso1 = (e) => {
    e.preventDefault()
    if (!descripcion.trim()) return
    setConfirmando(true)
  }

  const handleConfirmarEnvio = async () => {
    await onEnviarAlerta({
      tipo,
      descripcion: descripcion.trim(),
      reportado_por: usuarioActual?.nombre || 'Vecino/a del barrio',
      direccion_ref: puntoBusqueda?.direccion || 'Sector del barrio',
      lat: puntoBusqueda?.lat,
      lng: puntoBusqueda?.lng,
    })
    setDescripcion('')
    setConfirmando(false)
    onClose()
  }

  const handleCerrar = () => {
    setConfirmando(false)
    onClose()
  }

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Alertar a mi barrio"
      className="fixed inset-0 z-[1100] flex items-end justify-center bg-slate-950/65 p-0 backdrop-blur-sm sm:items-center sm:p-4"
    >
      <div className="max-h-[92vh] w-full max-w-lg overflow-y-auto rounded-t-3xl border-t-4 border-rose-600 bg-white p-5 shadow-2xl sm:rounded-3xl sm:border-2">
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-rose-600 text-white">
              <AlertTriangle className="h-6 w-6" />
            </div>
            <div>
              <h2 className="text-lg font-extrabold text-rose-950">Alertar a mi Barrio</h2>
              <p className="text-xs text-slate-600">
                Difusión general inmediata (500 m – 1 km) con protocolo Bedrock y resguardo de
                adultos mayores.
              </p>
            </div>
          </div>
          <button
            type="button"
            aria-label="Cerrar modal de alerta urgente"
            onClick={handleCerrar}
            className="rounded-full p-2 text-slate-600 hover:bg-slate-100 hover:text-slate-900"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {!confirmando ? (
          <form onSubmit={handlePaso1} className="mt-4 space-y-4">
            <div className="grid grid-cols-2 gap-3">
              {OPCIONES_PRINCIPALES.map(({ tipo: t, label, Icon, style, idle }) => (
                <button
                  key={t}
                  type="button"
                  onClick={() => setTipo(t)}
                  className={`flex min-h-[74px] flex-col items-center justify-center gap-1.5 rounded-2xl border-2 p-3 text-center text-xs font-extrabold transition ${
                    tipo === t ? style : idle
                  }`}
                >
                  <Icon className="h-6 w-6" />
                  <span>{label}</span>
                </button>
              ))}
            </div>

            <div className="grid grid-cols-2 gap-2">
              {OPCIONES_EXTRA.map(({ tipo: t, label, Icon }) => (
                <button
                  key={t}
                  type="button"
                  onClick={() => setTipo(t)}
                  className={`flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl border px-3 py-2 text-xs font-bold transition ${
                    tipo === t
                      ? 'border-amber-600 bg-amber-600 text-white'
                      : 'border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100'
                  }`}
                >
                  <Icon className="h-4 w-4" />
                  {label}
                </button>
              ))}
            </div>

            <div className="flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50/70 px-3 py-2 text-xs text-rose-900">
              <MapPin className="h-4 w-4 shrink-0 text-rose-600" />
              <span className="truncate font-semibold">
                Ubicación de alerta: {puntoBusqueda?.direccion || 'Centro barrio'}
              </span>
            </div>

            <div>
              <label className="mb-1 block text-xs font-bold text-slate-700">
                Descripción corta de la emergencia
              </label>
              <textarea
                rows={3}
                required
                value={descripcion}
                onChange={(e) => setDescripcion(e.target.value)}
                placeholder="Ej: Principio de incendio en bodega del pasaje / intento de robo en esquina Av. Italia..."
                className="w-full rounded-xl border border-slate-300 p-3 text-sm focus:border-rose-600 focus:outline-none"
              />
            </div>

            <button
              type="submit"
              disabled={loading || !descripcion.trim()}
              className="flex min-h-[50px] w-full items-center justify-center gap-2 rounded-2xl bg-rose-600 px-4 py-3 text-sm font-extrabold text-white shadow-lg transition hover:bg-rose-700 disabled:opacity-50"
            >
              <AlertTriangle className="h-5 w-5" />
              Revisar antes de avisar al barrio →
            </button>
          </form>
        ) : (
          <div className="mt-4 space-y-4">
            <div className="rounded-2xl border-2 border-rose-400 bg-rose-50 p-4 text-xs text-rose-950">
              <p className="font-extrabold uppercase tracking-wide text-rose-700">
                Confirmación de envío urgente
              </p>
              <p className="mt-1.5 text-sm font-extrabold text-slate-900">{etiquetaTipo}</p>
              <p className="mt-1 text-slate-700">{descripcion}</p>
              <p className="mt-2 font-semibold text-rose-800">
                📍 {puntoBusqueda?.direccion || 'Centro barrio'} · Se notificará de inmediato a
                todo el barrio.
              </p>
            </div>

            <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
              <button
                type="button"
                onClick={() => setConfirmando(false)}
                disabled={loading}
                className="min-h-[48px] rounded-2xl border border-slate-300 bg-white px-4 py-2.5 text-xs font-extrabold text-slate-800 hover:bg-slate-50"
              >
                Volver a editar
              </button>
              <button
                type="button"
                disabled={loading}
                onClick={handleConfirmarEnvio}
                className="flex min-h-[48px] items-center justify-center gap-2 rounded-2xl bg-rose-600 px-4 py-2.5 text-xs font-extrabold text-white shadow-lg hover:bg-rose-700 disabled:opacity-50"
              >
                <AlertTriangle className="h-4 w-4" />
                {loading ? 'Enviando...' : 'Confirmar y avisar al barrio'}
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
