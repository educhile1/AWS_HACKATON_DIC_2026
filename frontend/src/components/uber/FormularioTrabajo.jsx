import { useState } from 'react'
import { Briefcase, DollarSign, MapPin } from 'lucide-react'

const CATEGORIAS = [
  { value: 'limpieza_canaletas', label: 'Limpieza de canaletas / patio' },
  { value: 'cuidado_ninos', label: 'Cuidado de niños' },
  { value: 'clases_tutorias', label: 'Clases y tutorías' },
  { value: 'mandados_hogar', label: 'Mandados y compras' },
  { value: 'jardineria', label: 'Jardinería / mantención' },
  { value: 'otros', label: 'Otros oficios' },
]

export default function FormularioTrabajo({
  usuarioActual,
  puntoBusqueda,
  onPublicarTrabajo,
  loading,
}) {
  const [titulo, setTitulo] = useState('')
  const [categoria, setCategoria] = useState('limpieza_canaletas')
  const [descripcion, setDescripcion] = useState('')
  const [pagoEstimado, setPagoEstimado] = useState('15000')
  const [modalidadPago, setModalidadPago] = useState('monto_fijo')

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!titulo.trim()) return
    await onPublicarTrabajo({
      titulo: titulo.trim(),
      categoria,
      descripcion: descripcion.trim(),
      pago_estimado: Number(pagoEstimado) || 0,
      modalidad_pago: modalidadPago,
      direccion_ref: puntoBusqueda?.direccion || usuarioActual?.direccion_ref || 'Barrio',
      lat: puntoBusqueda?.lat,
      lng: puntoBusqueda?.lng,
      publicado_por_id: usuarioActual?.id || null,
      publicado_por_nombre: usuarioActual?.nombre || 'Vecino/a del barrio',
    })
    setTitulo('')
    setDescripcion('')
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="space-y-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm"
    >
      <div>
        <h3 className="text-sm font-extrabold text-slate-900">
          Publicar Oportunidad de Trabajo en el Barrio
        </h3>
        <p className="text-[11px] text-slate-500">
          Ofrece un pago estimado por tareas cotidianas. Podrás revisar el historial y calificaciones
          de cada vecino que postule antes de aceptar.
        </p>
      </div>

      <div>
        <label className="mb-1 block text-xs font-bold text-slate-700">Título del trabajo *</label>
        <input
          type="text"
          required
          minLength={4}
          value={titulo}
          onChange={(e) => setTitulo(e.target.value)}
          placeholder="Ej: Limpiar canaletas del techo / Cuidar niños 2 hrs"
          className="min-h-[42px] w-full rounded-xl border border-slate-300 px-3 text-sm focus:border-slate-900 focus:outline-none"
        />
      </div>

      <div>
        <label className="mb-1 block text-xs font-bold text-slate-700">Categoría</label>
        <select
          value={categoria}
          onChange={(e) => setCategoria(e.target.value)}
          className="min-h-[42px] w-full rounded-xl border border-slate-300 bg-slate-50 px-3 text-xs font-bold"
        >
          {CATEGORIAS.map((c) => (
            <option key={c.value} value={c.value}>
              {c.label}
            </option>
          ))}
        </select>
      </div>

      <div className="grid grid-cols-2 gap-2">
        <div>
          <label className="mb-1 block text-xs font-bold text-slate-700">
            Pago estimado (CLP $)
          </label>
          <div className="relative">
            <DollarSign className="pointer-events-none absolute left-2.5 top-3 h-4 w-4 text-slate-400" />
            <input
              type="number"
              min={0}
              step={500}
              value={pagoEstimado}
              onChange={(e) => setPagoEstimado(e.target.value)}
              className="min-h-[42px] w-full rounded-xl border border-slate-300 pl-8 pr-2 text-sm font-bold"
            />
          </div>
        </div>

        <div>
          <label className="mb-1 block text-xs font-bold text-slate-700">Modalidad</label>
          <select
            value={modalidadPago}
            onChange={(e) => setModalidadPago(e.target.value)}
            className="min-h-[42px] w-full rounded-xl border border-slate-300 bg-slate-50 px-2.5 text-xs font-bold"
          >
            <option value="monto_fijo">Monto fijo</option>
            <option value="por_hora">Por hora</option>
            <option value="conversable">Conversable</option>
          </select>
        </div>
      </div>

      <div>
        <label className="mb-1 block text-xs font-bold text-slate-700">
          Detalles y materiales disponibles
        </label>
        <textarea
          rows={2}
          value={descripcion}
          onChange={(e) => setDescripcion(e.target.value)}
          placeholder="Ej: Tengo escalera disponible. Ideal para el sábado en la mañana."
          className="w-full rounded-xl border border-slate-300 p-2.5 text-sm focus:border-slate-900 focus:outline-none"
        />
      </div>

      <p className="flex items-center gap-1 text-[11px] font-semibold text-slate-500">
        <MapPin className="h-3.5 w-3.5 text-indigo-600" />
        Ubicación: {puntoBusqueda?.direccion || 'Centro del barrio'} (acuerdo directo entre vecinos)
      </p>

      <button
        type="submit"
        disabled={loading || titulo.trim().length < 4}
        className="flex min-h-[48px] w-full items-center justify-center gap-2 rounded-2xl bg-indigo-600 px-4 py-3 text-sm font-extrabold text-white shadow-sm hover:bg-indigo-700 disabled:opacity-50"
      >
        <Briefcase className="h-4 w-4" />
        {loading ? 'Publicando...' : 'Publicar Trabajo con Pago Estimado'}
      </button>
    </form>
  )
}
