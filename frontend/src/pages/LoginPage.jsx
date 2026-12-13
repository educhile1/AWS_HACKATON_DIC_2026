import { useEffect, useRef, useState } from 'react'
import {
  Check,
  ChevronDown,
  Eye,
  HeartHandshake,
  KeyRound,
  LogIn,
  Mail,
  MapPin,
  Sparkles,
  Star,
  UserPlus,
  Users,
} from 'lucide-react'
import { getDemoUsers, guardarUsuario, loginUsuario } from '../services/api'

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

const USUARIOS_PRUEBA_BASE = [
  {
    id: 'usr-01',
    nombre: 'Sra. Rosa Morales',
    rol: 'Adulta Mayor · Receptora',
    email: 'rosa.morales@barrio.cl',
    pin_demo: '1234',
    rating: 5.0,
    avatar_color: '#e11d48',
    destacado: true,
  },
  {
    id: 'usr-02',
    nombre: 'Carlos Riquelme',
    rol: 'Vecino Solidario · Comidas',
    email: 'carlos.cocina@barrio.cl',
    pin_demo: '1234',
    rating: 4.9,
    avatar_color: '#059669',
    destacado: true,
  },
  {
    id: 'usr-04',
    nombre: 'Matías Fuentes',
    rol: 'Voluntario · Vehículo y Oficios',
    email: 'matias.oficios@barrio.cl',
    pin_demo: '1234',
    rating: 4.9,
    avatar_color: '#d97706',
    destacado: true,
  },
  {
    id: 'usr-03',
    nombre: 'Doña Carmen Silva',
    rol: 'Comercio · Verdulería El Huerto',
    email: 'huerto.carmen@barrio.cl',
    pin_demo: '1234',
    rating: 4.8,
    avatar_color: '#16a34a',
  },
  {
    id: 'usr-05',
    nombre: 'Camila Rojas',
    rol: 'Voluntaria · Enfermera Comunitaria',
    email: 'camila.salud@barrio.cl',
    pin_demo: '1234',
    rating: 5.0,
    avatar_color: '#2563eb',
  },
  {
    id: 'usr-06',
    nombre: 'Sofía Herrera',
    rol: 'Voluntaria · Tutorías Escolares',
    email: 'sofia.profe@barrio.cl',
    pin_demo: '1234',
    rating: 4.9,
    avatar_color: '#7c3aed',
  },
  {
    id: 'usr-07',
    nombre: 'Don Ernesto Tapia',
    rol: 'Comercio · Panadería Espiga Dorada',
    email: 'ernesto.panaderia@barrio.cl',
    pin_demo: '1234',
    rating: 4.8,
    avatar_color: '#b45309',
  },
  {
    id: 'usr-08',
    nombre: 'Javier Muñoz',
    rol: 'Vecino · Mandados y Jardinería',
    email: 'javier.vecino@barrio.cl',
    pin_demo: '1234',
    rating: 4.7,
    avatar_color: '#0284c7',
  },
]

const DIRECCIONES_RAPIDAS = [
  { label: 'Avenida Italia #1310 (Centro barrio)', lat: -33.4474, lng: -70.6253 },
  { label: 'Pasaje Los Aromos #42', lat: -33.4458, lng: -70.6244 },
  { label: 'Calle Las Acacias #118', lat: -33.4483, lng: -70.6242 },
  { label: 'Pasaje El Roble #15', lat: -33.4446, lng: -70.6268 },
]

export default function LoginPage({
  easyRead,
  onToggleEasyRead,
  onLoginSuccess,
  backendOnline = true,
}) {
  const [modo, setModo] = useState('login')
  const [menuPruebaAbierto, setMenuPruebaAbierto] = useState(false)
  const [usuariosPrueba, setUsuariosPrueba] = useState(USUARIOS_PRUEBA_BASE)
  const [demoHabilitado, setDemoHabilitado] = useState(true)
  const [email, setEmail] = useState('')
  const [pin, setPin] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [demoBusyId, setDemoBusyId] = useState(null)
  const [errorMsg, setErrorMsg] = useState(null)

  const menuRef = useRef(null)

  // Campos de registro vecinal
  const [regNombre, setRegNombre] = useState('')
  const [regEmail, setRegEmail] = useState('')
  const [regPin, setRegPin] = useState('1234')
  const [regDescripcion, setRegDescripcion] = useState('')
  const [regDirIdx, setRegDirIdx] = useState(0)
  const [regNecesidades, setRegNecesidades] = useState([])
  const [regCapacidades, setRegCapacidades] = useState([])

  useEffect(() => {
    let activo = true
    ;(async () => {
      try {
        const res = await getDemoUsers()
        if (!activo) return
        if (res.demo_habilitado === false) {
          setDemoHabilitado(false)
          return
        }
        const remotos = res.usuarios_demo || []
        if (remotos.length > 0) {
          const byEmail = new Map(
            USUARIOS_PRUEBA_BASE.map((u) => [u.email.toLowerCase(), u])
          )
          remotos.forEach((r) => {
            const key = (r.email || '').toLowerCase()
            const previo = byEmail.get(key)
            byEmail.set(key, {
              ...previo,
              id: r.id,
              nombre: r.nombre,
              rol: r.rol_demo || previo?.rol || 'Vecino de prueba',
              email: r.email,
              pin_demo: r.pin_demo || '1234',
              rating: Number(r.rating ?? previo?.rating ?? 5.0),
              avatar_color: r.avatar_color || previo?.avatar_color || '#059669',
              destacado: true,
            })
          })
          setUsuariosPrueba(Array.from(byEmail.values()))
        }
      } catch {
        // mantiene catálogo base local si aún está levantando el backend
      }
    })()
    return () => {
      activo = false
    }
  }, [])

  useEffect(() => {
    if (!menuPruebaAbierto) return undefined
    const handleClickOutside = (event) => {
      if (menuRef.current && !menuRef.current.contains(event.target)) {
        setMenuPruebaAbierto(false)
      }
    }
    const handleEsc = (event) => {
      if (event.key === 'Escape') setMenuPruebaAbierto(false)
    }
    document.addEventListener('mousedown', handleClickOutside)
    document.addEventListener('keydown', handleEsc)
    return () => {
      document.removeEventListener('mousedown', handleClickOutside)
      document.removeEventListener('keydown', handleEsc)
    }
  }, [menuPruebaAbierto])

  const handleLoginSubmit = async (e) => {
    e.preventDefault()
    if (!email.trim() || !pin.trim()) return
    setSubmitting(true)
    setErrorMsg(null)
    try {
      const res = await loginUsuario(email.trim(), pin.trim())
      await onLoginSuccess(res.usuario, res.token)
    } catch (err) {
      setErrorMsg(err.message || 'No se pudo iniciar sesión.')
    } finally {
      setSubmitting(false)
    }
  }

  const handleDemoLogin = async (demo) => {
    setDemoBusyId(demo.id)
    setErrorMsg(null)
    try {
      const res = await loginUsuario(demo.email, demo.pin_demo || '1234')
      setMenuPruebaAbierto(false)
      await onLoginSuccess(res.usuario, res.token)
    } catch (err) {
      setErrorMsg(err.message || 'No se pudo iniciar sesión con el usuario de prueba.')
    } finally {
      setDemoBusyId(null)
    }
  }

  const handleRellenarCredenciales = (demo) => {
    setModo('login')
    setEmail(demo.email)
    setPin(demo.pin_demo || '1234')
    setErrorMsg(null)
    setMenuPruebaAbierto(false)
  }

  const toggleItem = (list, setList, item) => {
    setList(list.includes(item) ? list.filter((i) => i !== item) : [...list, item])
  }

  const handleRegisterSubmit = async (e) => {
    e.preventDefault()
    if (!regNombre.trim() || !regEmail.trim() || regPin.trim().length < 4) {
      setErrorMsg('Completa nombre, correo válido y un PIN de 4 a 8 dígitos.')
      return
    }
    setSubmitting(true)
    setErrorMsg(null)
    const dir = DIRECCIONES_RAPIDAS[regDirIdx] || DIRECCIONES_RAPIDAS[0]
    try {
      const res = await guardarUsuario({
        nombre: regNombre.trim(),
        email: regEmail.trim(),
        pin: regPin.trim(),
        descripcion: regDescripcion.trim(),
        direccion_ref: dir.label,
        lat: dir.lat,
        lng: dir.lng,
        necesidades: regNecesidades,
        capacidades: regCapacidades,
      })
      await onLoginSuccess(res.usuario, res.token)
    } catch (err) {
      setErrorMsg(err.message || 'Error al registrar tu cuenta vecinal.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div
      className={`flex min-h-screen flex-col bg-gradient-to-br from-slate-950 via-slate-900 to-emerald-950 px-4 py-5 sm:py-8 ${
        easyRead ? 'easy-read' : ''
      }`}
    >
      {/* Topbar limpia y ordenada */}
      <header className="mx-auto mb-6 flex w-full max-w-3xl flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3 text-white">
          <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-emerald-500 text-slate-950 shadow-lg">
            <HeartHandshake className="h-5 w-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-base font-extrabold tracking-tight sm:text-lg">
                NexoVecinal AI
              </h1>
              <span className="inline-flex items-center gap-1 rounded-full bg-sky-500/20 px-2 py-0.5 text-[10px] font-bold text-sky-300">
                <Sparkles className="h-3 w-3" />
                AWS Ready
              </span>
            </div>
            <p className="text-xs text-slate-300">Villa Esperanza Norte · Red de apoyo mutuo</p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          {/* Menú desplegable discreto de Usuarios de prueba */}
          {demoHabilitado && (
            <div ref={menuRef} className="relative">
              <button
                type="button"
                onClick={() => setMenuPruebaAbierto((v) => !v)}
                aria-expanded={menuPruebaAbierto}
                aria-haspopup="menu"
                className={`inline-flex min-h-[40px] items-center gap-1.5 rounded-xl border px-3 py-2 text-xs font-extrabold transition ${
                  menuPruebaAbierto
                    ? 'border-emerald-400 bg-emerald-500/20 text-emerald-200'
                    : 'border-white/20 bg-white/10 text-white hover:bg-white/20'
                }`}
              >
                <Users className="h-4 w-4 text-emerald-300" />
                <span>Usuarios de prueba</span>
                <ChevronDown
                  className={`h-3.5 w-3.5 transition-transform ${
                    menuPruebaAbierto ? 'rotate-180' : ''
                  }`}
                />
              </button>

              {menuPruebaAbierto && (
                <div
                  role="menu"
                  aria-label="Menú de usuarios de prueba"
                  className="absolute right-0 z-50 mt-2 w-[320px] max-w-[calc(100vw-2rem)] overflow-hidden rounded-2xl border border-slate-700 bg-slate-900 text-white shadow-2xl ring-1 ring-white/10 sm:w-[360px]"
                >
                  <div className="flex items-center justify-between border-b border-slate-800 px-3.5 py-2.5">
                    <div>
                      <p className="text-xs font-extrabold text-white">Usuarios de prueba</p>
                      <p className="text-[11px] text-slate-400">
                        Haz clic para entrar directo · PIN universal:{' '}
                        <code className="font-mono text-emerald-300">1234</code>
                      </p>
                    </div>
                    <span className="rounded-full bg-emerald-500/15 px-2 py-0.5 text-[10px] font-extrabold text-emerald-300">
                      {usuariosPrueba.length} perfiles
                    </span>
                  </div>

                  <div className="max-h-[340px] divide-y divide-slate-800/80 overflow-y-auto">
                    {usuariosPrueba.map((u) => {
                      const cargando = demoBusyId === u.id
                      return (
                        <div
                          key={u.id}
                          className="flex items-center justify-between gap-2 px-3 py-2.5 transition hover:bg-white/5"
                        >
                          <button
                            type="button"
                            role="menuitem"
                            disabled={submitting || Boolean(demoBusyId)}
                            onClick={() => handleDemoLogin(u)}
                            className="flex min-w-0 flex-1 items-center gap-2.5 text-left disabled:opacity-50"
                          >
                            <div
                              className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-xs font-extrabold text-white"
                              style={{ backgroundColor: u.avatar_color || '#059669' }}
                            >
                              {u.nombre.charAt(0)}
                            </div>
                            <div className="min-w-0 flex-1">
                              <div className="flex items-center gap-1.5">
                                <p className="truncate text-xs font-extrabold text-white">
                                  {cargando ? 'Ingresando...' : u.nombre}
                                </p>
                                <span className="inline-flex shrink-0 items-center gap-0.5 text-[10px] font-bold text-amber-300">
                                  <Star className="h-2.5 w-2.5 fill-amber-300" />
                                  {Number(u.rating || 5).toFixed(1)}
                                </span>
                              </div>
                              <p className="truncate text-[11px] text-slate-400">{u.rol}</p>
                            </div>
                          </button>

                          <button
                            type="button"
                            onClick={() => handleRellenarCredenciales(u)}
                            title={`Rellenar correo ${u.email}`}
                            className="shrink-0 rounded-lg border border-slate-700 bg-slate-800 px-2 py-1 text-[10px] font-bold text-slate-300 hover:border-slate-500 hover:text-white"
                          >
                            Rellenar
                          </button>
                        </div>
                      )
                    })}
                  </div>
                </div>
              )}
            </div>
          )}

          <button
            type="button"
            onClick={onToggleEasyRead}
            aria-pressed={easyRead}
            className={`inline-flex min-h-[40px] items-center gap-1.5 rounded-xl border px-3 py-2 text-xs font-extrabold transition ${
              easyRead
                ? 'border-amber-400 bg-amber-400 text-slate-950'
                : 'border-white/20 bg-white/10 text-white hover:bg-white/20'
            }`}
          >
            <Eye className="h-4 w-4" />
            <span className="hidden sm:inline">Letra Grande: {easyRead ? 'ON' : 'OFF'}</span>
          </button>
        </div>
      </header>

      {/* Tarjeta principal centrada: protagonista sin distracciones */}
      <main className="mx-auto flex w-full max-w-md flex-1 items-center justify-center">
        <section className="w-full rounded-3xl bg-white p-5 shadow-2xl sm:p-7">
          <div className="mb-5 grid grid-cols-2 gap-1.5 rounded-2xl bg-slate-100 p-1">
            <button
              type="button"
              onClick={() => {
                setModo('login')
                setErrorMsg(null)
              }}
              className={`flex min-h-[42px] items-center justify-center gap-1.5 rounded-xl text-xs font-extrabold transition ${
                modo === 'login'
                  ? 'bg-slate-900 text-white shadow'
                  : 'text-slate-700 hover:bg-white'
              }`}
            >
              <LogIn className="h-4 w-4" />
              Iniciar Sesión
            </button>
            <button
              type="button"
              onClick={() => {
                setModo('registro')
                setErrorMsg(null)
              }}
              className={`flex min-h-[42px] items-center justify-center gap-1.5 rounded-xl text-xs font-extrabold transition ${
                modo === 'registro'
                  ? 'bg-slate-900 text-white shadow'
                  : 'text-slate-700 hover:bg-white'
              }`}
            >
              <UserPlus className="h-4 w-4" />
              Crear Cuenta
            </button>
          </div>

          {!backendOnline && (
            <div className="mb-4 rounded-xl border border-amber-200 bg-amber-50 px-3.5 py-2.5 text-xs font-semibold text-amber-900">
              No se detecta conexión con el backend local (<code>localhost:8000</code>). Verifica
              que FastAPI esté encendido.
            </div>
          )}

          {errorMsg && (
            <div
              role="alert"
              className="mb-4 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs font-bold text-rose-700"
            >
              {errorMsg}
            </div>
          )}

          {modo === 'login' ? (
            <form onSubmit={handleLoginSubmit} className="space-y-4">
              <div>
                <h2 className="text-lg font-extrabold text-slate-900">
                  Ingresa a tu barrio conectado
                </h2>
                <p className="mt-1 text-xs text-slate-600">
                  Accede con tu correo y PIN vecinal para ver ofertas de comida, trabajos, matches y
                  alertas comunitarias.
                </p>
              </div>

              <div>
                <label className="mb-1 block text-xs font-bold text-slate-700">
                  Correo electrónico
                </label>
                <div className="relative">
                  <Mail className="pointer-events-none absolute left-3 top-3.5 h-4 w-4 text-slate-400" />
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="ej. rosa.morales@barrio.cl"
                    className="min-h-[46px] w-full rounded-xl border border-slate-300 bg-white pl-10 pr-3 text-sm text-slate-900 focus:border-slate-900 focus:outline-none"
                  />
                </div>
              </div>

              <div>
                <label className="mb-1 block text-xs font-bold text-slate-700">
                  PIN Vecinal (4 a 8 dígitos)
                </label>
                <div className="relative">
                  <KeyRound className="pointer-events-none absolute left-3 top-3.5 h-4 w-4 text-slate-400" />
                  <input
                    type="password"
                    required
                    minLength={4}
                    maxLength={8}
                    value={pin}
                    onChange={(e) => setPin(e.target.value)}
                    placeholder="••••"
                    className="min-h-[46px] w-full rounded-xl border border-slate-300 bg-white pl-10 pr-3 text-sm text-slate-900 focus:border-slate-900 focus:outline-none"
                  />
                </div>
              </div>

              <button
                type="submit"
                disabled={submitting}
                className="flex min-h-[48px] w-full items-center justify-center gap-2 rounded-2xl bg-slate-900 px-4 py-3 text-sm font-extrabold text-white shadow-md transition hover:bg-emerald-600 disabled:opacity-50"
              >
                <LogIn className="h-4 w-4" />
                {submitting ? 'Verificando sesión...' : 'Ingresar a NexoVecinal AI'}
              </button>

              {demoHabilitado && (
                <div className="flex items-center justify-between gap-2 border-t border-slate-100 pt-3 text-xs text-slate-500">
                  <span>¿Quieres probar sin registrarte?</span>
                  <button
                    type="button"
                    onClick={() => setMenuPruebaAbierto(true)}
                    className="font-extrabold text-emerald-700 hover:text-emerald-800 hover:underline"
                  >
                    Usuarios de prueba →
                  </button>
                </div>
              )}
            </form>
          ) : (
            <form onSubmit={handleRegisterSubmit} className="space-y-3.5">
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block text-xs font-bold text-slate-700">
                    Nombre completo *
                  </label>
                  <input
                    type="text"
                    required
                    value={regNombre}
                    onChange={(e) => setRegNombre(e.target.value)}
                    placeholder="Ej. Andrea Muñoz"
                    className="min-h-[44px] w-full rounded-xl border border-slate-300 px-3 text-sm focus:border-slate-900 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-bold text-slate-700">
                    Correo electrónico *
                  </label>
                  <input
                    type="email"
                    required
                    value={regEmail}
                    onChange={(e) => setRegEmail(e.target.value)}
                    placeholder="andrea@barrio.cl"
                    className="min-h-[44px] w-full rounded-xl border border-slate-300 px-3 text-sm focus:border-slate-900 focus:outline-none"
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block text-xs font-bold text-slate-700">
                    PIN de acceso (4–8 dígitos) *
                  </label>
                  <input
                    type="password"
                    required
                    minLength={4}
                    maxLength={8}
                    value={regPin}
                    onChange={(e) => setRegPin(e.target.value)}
                    placeholder="1234"
                    className="min-h-[44px] w-full rounded-xl border border-slate-300 px-3 text-sm focus:border-slate-900 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="mb-1 flex items-center gap-1 text-xs font-bold text-slate-700">
                    <MapPin className="h-3.5 w-3.5 text-rose-500" />
                    Sector en el barrio
                  </label>
                  <select
                    value={regDirIdx}
                    onChange={(e) => setRegDirIdx(Number(e.target.value))}
                    className="min-h-[44px] w-full rounded-xl border border-slate-300 bg-white px-3 text-xs font-semibold focus:border-slate-900 focus:outline-none"
                  >
                    {DIRECCIONES_RAPIDAS.map((d, i) => (
                      <option key={d.label} value={i}>
                        {d.label}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div>
                <label className="mb-1 block text-xs font-bold text-slate-700">
                  Descripción breve
                </label>
                <textarea
                  rows={2}
                  value={regDescripcion}
                  onChange={(e) => setRegDescripcion(e.target.value)}
                  placeholder="Ej. Cocino almuerzos caseros o necesito ayuda con trámites."
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
                />
              </div>

              <div className="rounded-2xl border border-rose-200 bg-rose-50/60 p-3">
                <p className="mb-2 text-xs font-extrabold text-rose-900">
                  ¿En qué necesitas apoyo? (opcional)
                </p>
                <div className="grid grid-cols-1 gap-1.5 sm:grid-cols-2">
                  {NECESIDADES_OPCIONES.map((op) => {
                    const active = regNecesidades.includes(op)
                    return (
                      <button
                        key={op}
                        type="button"
                        onClick={() => toggleItem(regNecesidades, setRegNecesidades, op)}
                        className={`flex min-h-[38px] items-center justify-between rounded-xl border px-2.5 py-1.5 text-left text-xs font-bold transition ${
                          active
                            ? 'border-rose-600 bg-rose-600 text-white'
                            : 'border-rose-200 bg-white text-slate-700'
                        }`}
                      >
                        <span>{op}</span>
                        {active && <Check className="h-3.5 w-3.5 shrink-0" />}
                      </button>
                    )
                  })}
                </div>
              </div>

              <div className="rounded-2xl border border-emerald-200 bg-emerald-50/60 p-3">
                <p className="mb-2 text-xs font-extrabold text-emerald-900">
                  ¿Cómo puedes ayudar a otros? (opcional)
                </p>
                <div className="grid grid-cols-1 gap-1.5 sm:grid-cols-2">
                  {CAPACIDADES_OPCIONES.map((op) => {
                    const active = regCapacidades.includes(op)
                    return (
                      <button
                        key={op}
                        type="button"
                        onClick={() => toggleItem(regCapacidades, setRegCapacidades, op)}
                        className={`flex min-h-[38px] items-center justify-between rounded-xl border px-2.5 py-1.5 text-left text-xs font-bold transition ${
                          active
                            ? 'border-emerald-600 bg-emerald-600 text-white'
                            : 'border-emerald-200 bg-white text-slate-700'
                        }`}
                      >
                        <span>{op}</span>
                        {active && <Check className="h-3.5 w-3.5 shrink-0" />}
                      </button>
                    )
                  })}
                </div>
              </div>

              <button
                type="submit"
                disabled={submitting}
                className="flex min-h-[48px] w-full items-center justify-center gap-2 rounded-2xl bg-slate-900 px-4 py-3 text-sm font-extrabold text-white shadow-md transition hover:bg-emerald-600 disabled:opacity-50"
              >
                <UserPlus className="h-4 w-4" />
                {submitting ? 'Creando cuenta...' : 'Crear Cuenta y Entrar'}
              </button>
            </form>
          )}
        </section>
      </main>
    </div>
  )
}
