import { useState } from 'react'
import {
  AlertTriangle,
  Check,
  CheckCircle2,
  Copy,
  Flame,
  MapPin,
  Megaphone,
  PawPrint,
  Plus,
  ShieldAlert,
  Users,
  X,
} from 'lucide-react'

const TIPOS_EMERGENCIA = [
  { value: 'robo', label: 'Robo / Seguridad', Icon: ShieldAlert, color: 'bg-rose-600' },
  { value: 'incendio', label: 'Incendio / Fuego', Icon: Flame, color: 'bg-red-700' },
  { value: 'nino_perdido', label: 'Niño o niña perdido/a', Icon: Users, color: 'bg-amber-600' },
  { value: 'animal_perdido', label: 'Animal / Mascota perdida', Icon: PawPrint, color: 'bg-orange-600' },
]

function distanciaMetrosExacta(lat1, lng1, lat2, lng2) {
  if (lat1 == null || lng1 == null || lat2 == null || lng2 == null) return null
  const R = 6371000
  const toRad = (deg) => (deg * Math.PI) / 180
  const dLat = toRad(Number(lat2) - Number(lat1))
  const dLng = toRad(Number(lng2) - Number(lng1))
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(toRad(Number(lat1))) * Math.cos(toRad(Number(lat2))) * Math.sin(dLng / 2) ** 2
  const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a))
  return R * c
}

export default function EmergenciasBanner({
  emergencias = [],
  puntoBusqueda,
  onSelectPunto,
  onCrearEmergencia,
  onConfirmarControlEmergencia,
  onEstoyASalvo,
  onResolverEmergencia,
  loading,
}) {
  const [mostrarForm, setMostrarForm] = useState(false)
  const [tipo, setTipo] = useState('robo')
  const [titulo, setTitulo] = useState('')
  const [descripcion, setDescripcion] = useState('')
  const [reportadoPor, setReportadoPor] = useState('')
  const [copiedId, setCopiedId] = useState(null)

  const activas = emergencias.filter((e) => e.estado === 'activa')

  const handleCopy = async (emg) => {
    const texto = `[ALERTA GENERAL - ${emg.etiqueta.toUpperCase()}] ${emg.titulo}. Ubicación: ${emg.direccion_ref}. ${emg.descripcion}`
    try {
      await navigator.clipboard.writeText(texto)
      setCopiedId(emg.id)
      setTimeout(() => setCopiedId(null), 2000)
    } catch {
      setCopiedId(null)
    }
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!descripcion.trim()) return
    await onCrearEmergencia({
      tipo,
      titulo: titulo.trim() || null,
      descripcion: descripcion.trim(),
      reportado_por: reportadoPor.trim() || 'Vecino/a del barrio',
      direccion_ref: puntoBusqueda?.direccion || 'Sector del barrio',
      lat: puntoBusqueda?.lat,
      lng: puntoBusqueda?.lng,
    })
    setTitulo('')
    setDescripcion('')
    setMostrarForm(false)
  }

  return (
    <section
      aria-label="Alertas de emergencia en difusión general"
      className="mb-6 rounded-2xl border-2 border-rose-300 bg-gradient-to-r from-rose-50 via-white to-amber-50 p-4 shadow-sm sm:p-5"
    >
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-start gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-rose-600 text-white shadow-sm">
            <Megaphone className="h-5 w-5" />
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="text-sm font-extrabold uppercase tracking-wide text-rose-950 sm:text-base">
                Alertas de Emergencia — Difusión General (sin espera de match)
              </h2>
              <span className="rounded-full bg-rose-600 px-2.5 py-0.5 text-[11px] font-extrabold text-white">
                {activas.length} {activas.length === 1 ? 'activa' : 'activas'} · Visible para todo el barrio
              </span>
            </div>
            <p className="mt-0.5 text-xs text-rose-900/80">
              Excepción al match bilateral: robos, incendios, niños perdidos y animales perdidos se
              muestran inmediatamente a toda la comunidad sin filtro de radio ni confirmación previa.
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={() => setMostrarForm((v) => !v)}
          className="inline-flex shrink-0 items-center gap-1.5 rounded-xl bg-rose-600 px-3.5 py-2 text-xs font-extrabold text-white shadow-sm transition hover:bg-rose-700"
        >
          {mostrarForm ? <X className="h-4 w-4" /> : <Plus className="h-4 w-4" />}
          {mostrarForm ? 'Cerrar formulario' : 'Reportar Emergencia General'}
        </button>
      </div>

      {/* Formulario rápido de emergencia */}
      {mostrarForm && (
        <form
          onSubmit={handleSubmit}
          className="mt-4 grid grid-cols-1 gap-3 rounded-2xl border border-rose-200 bg-white p-4 sm:grid-cols-12"
        >
          <div className="sm:col-span-4">
            <label className="mb-1 block text-xs font-bold text-slate-700">
              Tipo de emergencia
            </label>
            <select
              value={tipo}
              onChange={(e) => setTipo(e.target.value)}
              className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-xs font-semibold text-slate-900 focus:border-rose-500 focus:outline-none"
            >
              {TIPOS_EMERGENCIA.map((t) => (
                <option key={t.value} value={t.value}>
                  {t.label}
                </option>
              ))}
            </select>
          </div>

          <div className="sm:col-span-4">
            <label className="mb-1 block text-xs font-bold text-slate-700">
              Título breve (opcional)
            </label>
            <input
              type="text"
              value={titulo}
              onChange={(e) => setTitulo(e.target.value)}
              placeholder="Ej: Niño con polera azul extraviado"
              className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs text-slate-900 focus:border-rose-500 focus:outline-none"
            />
          </div>

          <div className="sm:col-span-4">
            <label className="mb-1 block text-xs font-bold text-slate-700">
              Reportado por
            </label>
            <input
              type="text"
              value={reportadoPor}
              onChange={(e) => setReportadoPor(e.target.value)}
              placeholder="Ej: Vecino Pasaje El Roble"
              className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs text-slate-900 focus:border-rose-500 focus:outline-none"
            />
          </div>

          <div className="sm:col-span-9">
            <label className="mb-1 block text-xs font-bold text-slate-700">
              Descripción para difusión inmediata (usará punto del mapa:{' '}
              {puntoBusqueda?.direccion || 'Centro barrio'})
            </label>
            <input
              type="text"
              value={descripcion}
              onChange={(e) => setDescripcion(e.target.value)}
              placeholder="Describe qué ocurrió, características o hacia dónde dirigirse..."
              className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs text-slate-900 focus:border-rose-500 focus:outline-none"
            />
          </div>

          <div className="flex items-end sm:col-span-3">
            <button
              type="submit"
              disabled={loading || !descripcion.trim()}
              className="flex w-full items-center justify-center gap-1.5 rounded-xl bg-rose-600 px-3 py-2 text-xs font-extrabold text-white hover:bg-rose-700 disabled:opacity-50"
            >
              <AlertTriangle className="h-4 w-4" />
              Difundir a Todo el Barrio
            </button>
          </div>
        </form>
      )}

      {/* Lista de emergencias activas */}
      {activas.length > 0 && (
        <div className="mt-4 grid grid-cols-1 gap-3 md:grid-cols-2">
          {activas.map((emg) => {
            const meta = TIPOS_EMERGENCIA.find((t) => t.value === emg.tipo) || TIPOS_EMERGENCIA[0]
            const TipoIcon = meta.Icon
            return (
              <div
                key={emg.id}
                className="flex flex-col justify-between rounded-xl border border-rose-200 bg-white p-3.5 shadow-sm"
              >
                <div>
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span
                      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-[11px] font-extrabold text-white ${meta.color}`}
                    >
                      <TipoIcon className="h-3.5 w-3.5" />
                      {emg.etiqueta}
                    </span>
                    <span className="rounded-md bg-rose-100 px-2 py-0.5 text-[10px] font-extrabold uppercase text-rose-800">
                      Confirmaciones ≤ 2 m: {emg.total_confirmaciones_cierre || 0}/2
                    </span>
                    <span className="rounded-md bg-emerald-100 px-2 py-0.5 text-[10px] font-extrabold text-emerald-900">
                      🛡️ {emg.total_vecinos_a_salvo || 0} a salvo
                    </span>
                  </div>

                  <h3 className="mt-2 text-sm font-extrabold text-slate-900">{emg.titulo}</h3>
                  <p className="mt-1 text-xs leading-relaxed text-slate-700">{emg.descripcion}</p>
                  <p className="mt-1.5 flex items-center gap-1 text-[11px] font-medium text-slate-500">
                    <MapPin className="h-3.5 w-3.5 shrink-0 text-rose-600" />
                    {emg.direccion_ref} · Reporta: {emg.reportado_por}
                  </p>
                </div>

                <div className="mt-3 flex flex-wrap items-center justify-end gap-2 border-t border-rose-100 pt-2.5">
                  {onEstoyASalvo && (
                    <button
                      type="button"
                      disabled={loading}
                      onClick={() => onEstoyASalvo(emg.id)}
                      className="inline-flex items-center gap-1 whitespace-nowrap rounded-lg border border-emerald-400 bg-emerald-100 px-2.5 py-1 text-[11px] font-extrabold text-emerald-950 hover:bg-emerald-200 disabled:opacity-50"
                    >
                      🛡️ Estoy a salvo
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() => handleCopy(emg)}
                    className="inline-flex items-center gap-1 whitespace-nowrap rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-[11px] font-bold text-slate-700 hover:bg-slate-100"
                  >
                    {copiedId === emg.id ? (
                      <>
                        <Check className="h-3.5 w-3.5 text-emerald-600" />
                        Alerta copiada
                      </>
                    ) : (
                      <>
                        <Copy className="h-3.5 w-3.5" />
                        Copiar alerta
                      </>
                    )}
                  </button>

                  {(() => {
                    const dist = distanciaMetrosExacta(
                      puntoBusqueda?.lat,
                      puntoBusqueda?.lng,
                      emg.lat,
                      emg.lng
                    )
                    const enRango2m = dist !== null && dist <= 2.0
                    if (!enRango2m && onSelectPunto && onConfirmarControlEmergencia) {
                      return (
                        <button
                          type="button"
                          onClick={() =>
                            onSelectPunto({
                              lat: emg.lat,
                              lng: emg.lng,
                              direccion: emg.direccion_ref,
                            })
                          }
                          className="inline-flex items-center gap-1 whitespace-nowrap rounded-lg border border-rose-300 bg-rose-50 px-2.5 py-1 text-[11px] font-bold text-rose-800 hover:bg-rose-100"
                        >
                          <MapPin className="h-3.5 w-3.5" />
                          Acercarme al punto ({dist != null ? `${dist.toFixed(1)} m` : '≤ 2 m'})
                        </button>
                      )
                    }
                    return (
                      <button
                        type="button"
                        disabled={loading}
                        onClick={() =>
                          onConfirmarControlEmergencia
                            ? onConfirmarControlEmergencia(emg.id, puntoBusqueda)
                            : onResolverEmergencia(emg.id)
                        }
                        className="inline-flex items-center gap-1 whitespace-nowrap rounded-lg border border-emerald-300 bg-emerald-50 px-2.5 py-1 text-[11px] font-bold text-emerald-800 hover:bg-emerald-100 disabled:opacity-50"
                      >
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        Confirmar Control (≤ 2 m)
                      </button>
                    )
                  })()}
                </div>
              </div>
            )
          })}
        </div>
      )}
    </section>
  )
}
