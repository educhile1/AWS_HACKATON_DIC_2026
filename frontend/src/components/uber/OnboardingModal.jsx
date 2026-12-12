import { useState } from 'react'
import { Check, HeartHandshake, MapPin, Sparkles, UserCheck, X } from 'lucide-react'

const NECESIDADES_OPCIONES = [
  'Alimentación',
  'Acompañamiento / Cuidado mayor',
  'Reparaciones / Oficios del hogar',
  'Préstamo de artículos o tutorías',
]

const CAPACIDADES_OPCIONES = [
  'Compartir / ofrecer alimentos',
  'Transporte / Vehículo',
  'Visitas y compras para mayores',
  'Oficios técnicos',
  'Apoyo en emergencias',
]

const DIRECCIONES_RAPIDAS = [
  { label: 'Avenida Italia #1310 (Centro barrio)', lat: -33.4474, lng: -70.6253 },
  { label: 'Pasaje Los Aromos #42', lat: -33.4458, lng: -70.6244 },
  { label: 'Calle Las Acacias #118', lat: -33.4483, lng: -70.6242 },
  { label: 'Pasaje El Roble #15', lat: -33.4446, lng: -70.6268 },
]

export default function OnboardingModal({
  open,
  usuarioInicial,
  puntoMapa,
  onClose,
  onGuardarPerfil,
  onEntrarDemo,
  loading,
}) {
  const [nombre, setNombre] = useState(usuarioInicial?.nombre || '')
  const [email, setEmail] = useState(usuarioInicial?.email || '')
  const [descripcion, setDescripcion] = useState(usuarioInicial?.descripcion || '')
  const [pin, setPin] = useState('1234')
  const [direccion, setDireccion] = useState(
    usuarioInicial?.direccion_ref || puntoMapa?.direccion || DIRECCIONES_RAPIDAS[0].label
  )
  const [coords, setCoords] = useState({
    lat: usuarioInicial?.lat || puntoMapa?.lat || -33.4465,
    lng: usuarioInicial?.lng || puntoMapa?.lng || -70.6258,
  })
  const [necesidades, setNecesidades] = useState(usuarioInicial?.necesidades || [])
  const [capacidades, setCapacidades] = useState(usuarioInicial?.capacidades || [])

  if (!open) return null

  const toggleItem = (list, setList, item) => {
    setList(list.includes(item) ? list.filter((i) => i !== item) : [...list, item])
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!nombre.trim() || !email.trim()) return
    await onGuardarPerfil({
      id: usuarioInicial?.id || null,
      nombre: nombre.trim(),
      email: email.trim(),
      descripcion: descripcion.trim(),
      direccion_ref: direccion,
      lat: coords.lat,
      lng: coords.lng,
      necesidades,
      capacidades,
      pin: pin.trim() || '1234',
    })
  }

  return (
    <div className="fixed inset-0 z-[1100] flex items-end justify-center bg-slate-950/60 p-0 backdrop-blur-sm sm:items-center sm:p-4">
      <div className="max-h-[92vh] w-full max-w-xl overflow-y-auto rounded-t-3xl bg-white p-5 shadow-2xl sm:rounded-3xl sm:p-6">
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-slate-900 text-white">
              <HeartHandshake className="h-6 w-6" />
            </div>
            <div>
              <h2 className="text-lg font-extrabold text-slate-900">
                Bienvenido a NexoVecinal AI
              </h2>
              <p className="text-xs text-slate-600">
                Configura tu perfil dual: puedes pedir apoyo, ofrecer ayuda, o ambas.
              </p>
            </div>
          </div>
          {onClose && (
            <button
              type="button"
              aria-label="Cerrar modal de perfil"
              onClick={onClose}
              className="rounded-full p-2 text-slate-600 hover:bg-slate-100 hover:text-slate-900"
            >
              <X className="h-5 w-5" />
            </button>
          )}
        </div>

        {/* Acceso rápido para demo */}
        <button
          type="button"
          onClick={onEntrarDemo}
          className="mt-4 flex min-h-[46px] w-full items-center justify-center gap-2 rounded-2xl border border-emerald-300 bg-emerald-50 px-4 py-2.5 text-xs font-extrabold text-emerald-900 transition hover:bg-emerald-100"
        >
          <Sparkles className="h-4 w-4 text-emerald-700" />
          Entrar rápido con perfil demo precargado (Sra. Rosa Morales)
        </button>

        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-bold text-slate-700">Nombre completo *</label>
              <input
                required
                type="text"
                value={nombre}
                onChange={(e) => setNombre(e.target.value)}
                placeholder="Ej: María José Contreras"
                className="w-full rounded-xl border border-slate-300 px-3 py-2.5 text-sm focus:border-slate-900 focus:outline-none"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-bold text-slate-700">
                Correo electrónico *
              </label>
              <input
                required
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="maria@barrio.cl"
                className="w-full rounded-xl border border-slate-300 px-3 py-2.5 text-sm focus:border-slate-900 focus:outline-none"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <div className="sm:col-span-2">
              <label className="mb-1 block text-xs font-bold text-slate-700">
                Descripción breve
              </label>
              <input
                type="text"
                value={descripcion}
                onChange={(e) => setDescripcion(e.target.value)}
                placeholder="Ej: Vivo cerca de la plaza y cocino los fines de semana..."
                className="w-full rounded-xl border border-slate-300 px-3 py-2.5 text-sm focus:border-slate-900 focus:outline-none"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-bold text-slate-700">
                PIN (4 dígitos)
              </label>
              <input
                type="password"
                maxLength={8}
                value={pin}
                onChange={(e) => setPin(e.target.value)}
                placeholder="1234"
                className="w-full rounded-xl border border-slate-300 px-3 py-2.5 text-sm font-mono focus:border-slate-900 focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label className="mb-1 flex items-center gap-1.5 text-xs font-bold text-slate-700">
              <MapPin className="h-3.5 w-3.5 text-sky-600" />
              Ubicación georreferenciada en el barrio
            </label>
            <select
              value={direccion}
              onChange={(e) => {
                const chosen = DIRECCIONES_RAPIDAS.find((d) => d.label === e.target.value)
                setDireccion(e.target.value)
                if (chosen) setCoords({ lat: chosen.lat, lng: chosen.lng })
              }}
              className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2.5 text-xs font-semibold text-slate-800"
            >
              {DIRECCIONES_RAPIDAS.map((d) => (
                <option key={d.label} value={d.label}>
                  {d.label}
                </option>
              ))}
              {puntoMapa?.direccion && (
                <option value={puntoMapa.direccion}>
                  Punto actual en mapa: {puntoMapa.direccion}
                </option>
              )}
            </select>
          </div>

          {/* Bloque 1: Necesidades */}
          <div>
            <p className="mb-2 text-xs font-extrabold uppercase tracking-wide text-rose-700">
              ¿En qué necesitas apoyo?
            </p>
            <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
              {NECESIDADES_OPCIONES.map((item) => {
                const active = necesidades.includes(item)
                return (
                  <button
                    key={item}
                    type="button"
                    onClick={() => toggleItem(necesidades, setNecesidades, item)}
                    className={`flex min-h-[44px] items-center gap-2 rounded-xl border px-3 py-2 text-left text-xs font-bold transition ${
                      active
                        ? 'border-rose-500 bg-rose-50 text-rose-900'
                        : 'border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
                    }`}
                  >
                    <span
                      className={`flex h-4 w-4 shrink-0 items-center justify-center rounded border ${
                        active ? 'border-rose-600 bg-rose-600 text-white' : 'border-slate-300'
                      }`}
                    >
                      {active && <Check className="h-3 w-3" />}
                    </span>
                    <span>{item}</span>
                  </button>
                )
              })}
            </div>
          </div>

          {/* Bloque 2: Capacidades */}
          <div>
            <p className="mb-2 text-xs font-extrabold uppercase tracking-wide text-emerald-700">
              ¿Cómo puedes ayudar a otros?
            </p>
            <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
              {CAPACIDADES_OPCIONES.map((item) => {
                const active = capacidades.includes(item)
                return (
                  <button
                    key={item}
                    type="button"
                    onClick={() => toggleItem(capacidades, setCapacidades, item)}
                    className={`flex min-h-[44px] items-center gap-2 rounded-xl border px-3 py-2 text-left text-xs font-bold transition ${
                      active
                        ? 'border-emerald-600 bg-emerald-50 text-emerald-950'
                        : 'border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
                    }`}
                  >
                    <span
                      className={`flex h-4 w-4 shrink-0 items-center justify-center rounded border ${
                        active ? 'border-emerald-600 bg-emerald-600 text-white' : 'border-slate-300'
                      }`}
                    >
                      {active && <Check className="h-3 w-3" />}
                    </span>
                    <span>{item}</span>
                  </button>
                )
              })}
            </div>
          </div>

          <button
            type="submit"
            disabled={loading || !nombre.trim() || !email.trim()}
            className="flex min-h-[50px] w-full items-center justify-center gap-2 rounded-2xl bg-slate-900 px-4 py-3 text-sm font-extrabold text-white shadow-lg transition hover:bg-slate-800 disabled:opacity-50"
          >
            <UserCheck className="h-5 w-5" />
            {loading ? 'Guardando perfil...' : 'Guardar Perfil y Entrar al Mapa'}
          </button>
        </form>
      </div>
    </div>
  )
}
