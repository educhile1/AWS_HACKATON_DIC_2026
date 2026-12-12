import { useState } from 'react'
import { Camera, MapPin, Send, Utensils } from 'lucide-react'

export default function FormularioAlimento({
  usuarioActual,
  puntoBusqueda,
  onPublicarAlimento,
  loading,
}) {
  const [titulo, setTitulo] = useState('')
  const [descripcion, setDescripcion] = useState('')
  const [raciones, setRaciones] = useState(5)
  const [modalidad, setModalidad] = useState('gratis')
  const [precioSimbolico, setPrecioSimbolico] = useState(1000)
  const [estadoAlimento, setEstadoAlimento] = useState('lista_para_servir')
  const [disponibleHasta, setDisponibleHasta] = useState('Hoy hasta las 20:30')
  const [archivo, setArchivo] = useState(null)
  const [previewUrl, setPreviewUrl] = useState(null)

  const handleFileChange = (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    setArchivo(file)
    setPreviewUrl(URL.createObjectURL(file))
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!titulo.trim()) return

    const formData = new FormData()
    formData.append('titulo', titulo.trim())
    formData.append('descripcion', descripcion.trim())
    formData.append('cantidad_raciones', String(raciones))
    formData.append('porciones_disponibles', String(raciones))
    formData.append('modalidad', modalidad)
    formData.append('precio_simbolico', String(modalidad === 'gratis' ? 0 : precioSimbolico))
    formData.append('estado_alimento', estadoAlimento)
    formData.append('disponible_hasta', disponibleHasta)
    formData.append('hora_limite_retiro', disponibleHasta)
    if (usuarioActual?.id) formData.append('ofertante_id', usuarioActual.id)
    formData.append('ofertante_nombre', usuarioActual?.nombre || 'Vecino ofertante')
    formData.append(
      'direccion_ref',
      puntoBusqueda?.direccion || usuarioActual?.direccion_ref || 'Villa Esperanza Norte'
    )
    if (puntoBusqueda?.lat != null) formData.append('lat', String(puntoBusqueda.lat))
    if (puntoBusqueda?.lng != null) formData.append('lng', String(puntoBusqueda.lng))
    formData.append('radio_notificacion', '1000')
    if (archivo) formData.append('imagen', archivo)

    await onPublicarAlimento(formData)
    setTitulo('')
    setDescripcion('')
    setArchivo(null)
    setPreviewUrl(null)
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-3.5 rounded-2xl border border-slate-200 bg-white p-4">
      <div className="flex items-center gap-2">
        <Utensils className="h-5 w-5 text-emerald-600" />
        <h3 className="text-sm font-extrabold text-slate-900">
          Publicar Comida en 30 Segundos
        </h3>
      </div>

      {/* Subida de foto real con vista previa */}
      <label className="flex cursor-pointer flex-col items-center justify-center overflow-hidden rounded-2xl border-2 border-dashed border-slate-300 bg-slate-50 p-3 text-center transition hover:border-emerald-500 hover:bg-emerald-50/40">
        {previewUrl ? (
          <img
            src={previewUrl}
            alt="Vista previa del alimento"
            className="aspect-video w-full rounded-xl object-cover"
          />
        ) : (
          <div className="py-3">
            <Camera className="mx-auto h-7 w-7 text-slate-400" />
            <p className="mt-1 text-xs font-bold text-slate-700">
              Subir foto real del plato o insumos
            </p>
            <p className="text-[11px] text-slate-500">JPG, PNG o WEBP (se guarda en el servidor)</p>
          </div>
        )}
        <input type="file" accept="image/*" onChange={handleFileChange} className="hidden" />
      </label>

      <div>
        <label className="mb-1 block text-xs font-bold text-slate-700">Título de la oferta *</label>
        <input
          required
          type="text"
          value={titulo}
          onChange={(e) => setTitulo(e.target.value)}
          placeholder="Ej: 4 porciones de lentejas caseras"
          className="w-full rounded-xl border border-slate-300 px-3 py-2.5 text-sm focus:border-slate-900 focus:outline-none"
        />
      </div>

      <div>
        <label className="mb-1 block text-xs font-bold text-slate-700">Descripción breve</label>
        <textarea
          rows={2}
          value={descripcion}
          onChange={(e) => setDescripcion(e.target.value)}
          placeholder="Ej: Preparado hoy, traer envase o retiro en portón..."
          className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
        />
      </div>

      <div className="grid grid-cols-3 gap-2">
        <div>
          <label className="mb-1 block text-xs font-bold text-slate-700">Porciones</label>
          <input
            type="number"
            min="1"
            max="50"
            value={raciones}
            onChange={(e) => setRaciones(Number(e.target.value))}
            className="w-full rounded-xl border border-slate-300 px-2.5 py-2 text-sm font-bold"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs font-bold text-slate-700">Estado</label>
          <select
            value={estadoAlimento}
            onChange={(e) => setEstadoAlimento(e.target.value)}
            className="w-full rounded-xl border border-slate-300 bg-slate-50 px-2 py-2 text-xs font-bold"
          >
            <option value="lista_para_servir">Lista para servir</option>
            <option value="cruda_insumos">Cruda / Insumos</option>
          </select>
        </div>
        <div>
          <label className="mb-1 block text-xs font-bold text-slate-700">Retiro hasta</label>
          <select
            value={disponibleHasta}
            onChange={(e) => setDisponibleHasta(e.target.value)}
            className="w-full rounded-xl border border-slate-300 bg-slate-50 px-2 py-2 text-xs font-bold"
          >
            <option value="Hoy hasta las 19:30">Hoy hasta las 19:30</option>
            <option value="Hoy hasta las 20:30">Hoy hasta las 20:30</option>
            <option value="Hoy hasta las 21:30">Hoy hasta las 21:30</option>
            <option value="Todo el día">Todo el día</option>
          </select>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-2">
        <button
          type="button"
          onClick={() => setModalidad('gratis')}
          className={`min-h-[44px] rounded-xl border px-3 py-2 text-xs font-extrabold ${
            modalidad === 'gratis'
              ? 'border-emerald-600 bg-emerald-600 text-white'
              : 'border-slate-200 bg-slate-50 text-slate-700'
          }`}
        >
          GRATIS
        </button>
        <button
          type="button"
          onClick={() => setModalidad('bajo_costo')}
          className={`min-h-[44px] rounded-xl border px-3 py-2 text-xs font-extrabold ${
            modalidad === 'bajo_costo'
              ? 'border-amber-500 bg-amber-500 text-slate-950'
              : 'border-slate-200 bg-slate-50 text-slate-700'
          }`}
        >
          BAJO COSTO
        </button>
      </div>

      {modalidad === 'bajo_costo' && (
        <div>
          <label className="mb-1 block text-xs font-bold text-slate-700">
            Monto simbólico ($ CLP)
          </label>
          <input
            type="number"
            min="100"
            step="100"
            value={precioSimbolico}
            onChange={(e) => setPrecioSimbolico(Number(e.target.value))}
            className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm font-bold"
          />
        </div>
      )}

      <div className="flex items-center gap-2 rounded-xl bg-slate-50 px-3 py-2 text-[11px] text-slate-600">
        <MapPin className="h-3.5 w-3.5 shrink-0 text-emerald-600" />
        <span className="truncate">
          Ubicación: {puntoBusqueda?.direccion || usuarioActual?.direccion_ref}
        </span>
      </div>

      <button
        type="submit"
        disabled={loading || !titulo.trim()}
        className="flex min-h-[48px] w-full items-center justify-center gap-2 rounded-2xl bg-emerald-600 px-4 py-3 text-sm font-extrabold text-white shadow-sm hover:bg-emerald-700 disabled:opacity-50"
      >
        <Send className="h-4 w-4" />
        {loading ? 'Publicando y notificando...' : 'Publicar Alimento y Notificar Cercanos'}
      </button>
    </form>
  )
}
