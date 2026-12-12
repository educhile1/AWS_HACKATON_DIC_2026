import { useEffect, useState } from 'react'
import {
  Check,
  Eye,
  HeartHandshake,
  KeyRound,
  LogIn,
  Mail,
  MapPin,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  Star,
  UserPlus,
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

const PERFILES_BARRIO_RAPIDOS = [
  {
    id: 'usr-01',
    emoji: '👵',
    titulo: 'Adulta Mayor',
    subtitulo: 'Necesita alimentación y acompañamiento',
    nombre: 'Sra. Rosa Morales',
    email: 'rosa.morales@barrio.cl',
    pin: '1234',
    accent: 'border-rose-400/50 bg-rose-500/20 hover:bg-rose-500/30 text-rose-100',
  },
  {
    id: 'usr-04',
    emoji: '🚗',
    titulo: 'Vecino Voluntario',
    subtitulo: 'Tiene vehículo, oficios y apoya en emergencias',
    nombre: 'Matías Fuentes',
    email: 'matias.oficios@barrio.cl',
    pin: '1234',
    accent: 'border-sky-400/50 bg-sky-500/20 hover:bg-sky-500/30 text-sky-100',
  },
  {
    id: 'usr-02',
    emoji: '🍲',
    titulo: 'Comercio / Vecino Solidario',
    subtitulo: 'Comparte almuerzos y canastas de comida',
    nombre: 'Carlos Riquelme',
    email: 'carlos.cocina@barrio.cl',
    pin: '1234',
    accent: 'border-emerald-400/50 bg-emerald-500/20 hover:bg-emerald-500/30 text-emerald-100',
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
  const [demoUsers, setDemoUsers] = useState([])
  const [cargandoDemos, setCargandoDemos] = useState(true)
  const [email, setEmail] = useState('')
  const [pin, setPin] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [demoBusyId, setDemoBusyId] = useState(null)
  const [errorMsg, setErrorMsg] = useState(null)

  // Campos de registro vecinal
  const [regNombre, setRegNombre] = useState('')
  const [regEmail, setRegEmail] = useState('')
  const [regPin, setRegPin] = useState('1234')
  const [regDescripcion, setRegDescripcion] = useState('')
  const [regDirIdx, setRegDirIdx] = useState(0)
  const [regNecesidades, setRegNecesidades] = useState([])
  const [regCapacidades, setRegCapacidades] = useState([])

  const cargarDemos = async () => {
    setCargandoDemos(true)
    try {
      const res = await getDemoUsers()
      setDemoUsers(res.usuarios_demo || [])
    } catch {
      setDemoUsers([])
    } finally {
      setCargandoDemos(false)
    }
  }

  useEffect(() => {
    cargarDemos()
  }, [])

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
      await onLoginSuccess(res.usuario, res.token)
    } catch (err) {
      setErrorMsg(err.message || 'No se pudo iniciar sesión con la cuenta demo.')
    } finally {
      setDemoBusyId(null)
    }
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
      className={`min-h-screen bg-gradient-to-br from-slate-950 via-slate-900 to-emerald-950 px-4 py-6 sm:py-10 ${
        easyRead ? 'easy-read' : ''
      }`}
    >
      <div className="mx-auto max-w-5xl">
        {/* Topbar */}
        <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3 text-white">
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-emerald-500 text-slate-950 shadow-lg">
              <HeartHandshake className="h-6 w-6" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-lg font-extrabold tracking-tight sm:text-xl">
                  NexoVecinal AI
                </h1>
                <span className="inline-flex items-center gap-1 rounded-full bg-sky-500/20 px-2.5 py-0.5 text-[11px] font-bold text-sky-300">
                  <Sparkles className="h-3 w-3" />
                  AWS Ready
                </span>
              </div>
              <p className="text-xs text-slate-300">
                Red vecinal inteligente · Villa Esperanza Norte
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={onToggleEasyRead}
            aria-pressed={easyRead}
            className={`inline-flex min-h-[42px] items-center gap-1.5 rounded-xl border px-3 py-2 text-xs font-extrabold transition ${
              easyRead
                ? 'border-amber-400 bg-amber-400 text-slate-950'
                : 'border-white/20 bg-white/10 text-white hover:bg-white/20'
            }`}
          >
            <Eye className="h-4 w-4" />
            Letra Grande: {easyRead ? 'ON' : 'OFF'}
          </button>
        </div>

        {/* Sección superior 1 clic: Probar la app con 3 Perfiles de Barrio */}
        <section
          aria-label="Probar la app en 1 clic"
          className="mb-6 rounded-3xl border border-emerald-400/30 bg-white/10 p-4 text-white backdrop-blur-md sm:p-5"
        >
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-sm font-extrabold sm:text-base">
                ⚡ Probar la app en 1 clic (Perfiles de Barrio)
              </h2>
              <p className="text-xs text-slate-300">
                Ingresa al instante sin escribir contraseñas y prueba cada rol del barrio:
              </p>
            </div>
            <span className="rounded-full bg-emerald-400/20 px-2.5 py-1 text-[11px] font-extrabold text-emerald-300">
              Acceso instantáneo
            </span>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            {PERFILES_BARRIO_RAPIDOS.map((perfil) => (
              <button
                key={perfil.id}
                type="button"
                disabled={submitting || demoBusyId === perfil.id}
                onClick={() => handleDemoLogin(perfil)}
                className={`flex min-h-[96px] flex-col justify-between rounded-2xl border p-4 text-left shadow-lg transition active:scale-[0.99] disabled:opacity-50 ${perfil.accent}`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-2xl" aria-hidden="true">
                    {perfil.emoji}
                  </span>
                  <span className="rounded-full bg-white/15 px-2.5 py-0.5 text-[10px] font-extrabold uppercase tracking-wide text-white">
                    {demoBusyId === perfil.id ? 'Entrando...' : 'Entrar 1 clic →'}
                  </span>
                </div>
                <div className="mt-2">
                  <p className="text-sm font-extrabold text-white">{perfil.titulo}</p>
                  <p className="mt-0.5 text-xs text-white/85">{perfil.subtitulo}</p>
                </div>
              </button>
            ))}
          </div>
        </section>

        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          {/* Columna izquierda: 2 Usuarios Demo para probar flujo completo */}
          <section className="space-y-4 lg:col-span-5">
            <div className="rounded-3xl border border-white/15 bg-white/10 p-5 text-white backdrop-blur-md">
              <div className="mb-1 flex items-center justify-between gap-2">
                <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-400/20 px-2.5 py-1 text-[11px] font-extrabold text-emerald-300">
                  <ShieldCheck className="h-3.5 w-3.5" />
                  2 Usuarios Demo Listos
                </span>
                <button
                  type="button"
                  onClick={cargarDemos}
                  aria-label="Recargar cuentas demo"
                  className="rounded-lg p-1.5 text-slate-300 hover:bg-white/10 hover:text-white"
                >
                  <RefreshCw className={`h-4 w-4 ${cargandoDemos ? 'animate-spin' : ''}`} />
                </button>
              </div>
              <h2 className="mt-2 text-base font-extrabold">
                Prueba ambos lados del barrio en 1 clic
              </h2>
              <p className="mt-1 text-xs leading-relaxed text-slate-300">
                Inicia sesión como <strong className="text-white">receptora</strong> o{' '}
                <strong className="text-white">voluntario ofertante</strong> (incluso en dos
                pestañas distintas) para probar publicación de comida, match bilateral y
                calificaciones reales.
              </p>

              <div className="mt-4 space-y-3">
                {!backendOnline && demoUsers.length === 0 && !cargandoDemos && (
                  <div className="rounded-2xl border border-rose-400/40 bg-rose-500/20 p-3 text-xs text-rose-100">
                    No se pudo conectar con la API local en <code>localhost:8000</code>. Verifica
                    que el backend FastAPI esté encendido y pulsa recargar.
                  </div>
                )}

                {demoUsers.map((demo, idx) => (
                  <div
                    key={demo.id}
                    className="rounded-2xl border border-white/15 bg-slate-950/70 p-4 shadow-lg"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex items-center gap-2.5">
                        <div
                          className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full text-sm font-extrabold text-white"
                          style={{ backgroundColor: demo.avatar_color || '#059669' }}
                        >
                          {demo.nombre.charAt(0)}
                        </div>
                        <div>
                          <span className="text-[10px] font-extrabold uppercase tracking-wider text-emerald-300">
                            Usuario Demo {idx + 1} · {demo.rol_demo}
                          </span>
                          <h3 className="text-sm font-extrabold text-white">{demo.nombre}</h3>
                        </div>
                      </div>
                      <span className="inline-flex items-center gap-1 rounded-full bg-amber-400/20 px-2 py-0.5 text-xs font-extrabold text-amber-300">
                        <Star className="h-3 w-3 fill-amber-300" />
                        {Number(demo.rating || 5).toFixed(1)}
                      </span>
                    </div>

                    <p className="mt-2 text-xs text-slate-300">{demo.descripcion}</p>

                    <div className="mt-2.5 flex flex-wrap items-center gap-2 rounded-xl bg-white/5 px-2.5 py-1.5 font-mono text-[11px] text-slate-200">
                      <span>Correo: {demo.email}</span>
                      <span className="text-slate-500">|</span>
                      <span>PIN: {demo.pin_demo}</span>
                    </div>

                    <button
                      type="button"
                      disabled={submitting || demoBusyId === demo.id}
                      onClick={() => handleDemoLogin(demo)}
                      className="mt-3 flex min-h-[44px] w-full items-center justify-center gap-2 rounded-xl bg-emerald-500 px-3 py-2 text-xs font-extrabold text-slate-950 transition hover:bg-emerald-400 disabled:opacity-50"
                    >
                      <LogIn className="h-4 w-4" />
                      {demoBusyId === demo.id
                        ? 'Ingresando...'
                        : `Entrar como ${demo.nombre}`}
                    </button>
                  </div>
                ))}
              </div>
            </div>
          </section>

          {/* Columna derecha: Login manual o Creación de Cuenta Vecinal */}
          <section className="rounded-3xl bg-white p-5 shadow-2xl sm:p-7 lg:col-span-7">
            <div className="mb-5 grid grid-cols-2 gap-2 rounded-2xl bg-slate-100 p-1">
              <button
                type="button"
                onClick={() => {
                  setModo('login')
                  setErrorMsg(null)
                }}
                className={`flex min-h-[44px] items-center justify-center gap-2 rounded-xl text-xs font-extrabold transition ${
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
                className={`flex min-h-[44px] items-center justify-center gap-2 rounded-xl text-xs font-extrabold transition ${
                  modo === 'registro'
                    ? 'bg-slate-900 text-white shadow'
                    : 'text-slate-700 hover:bg-white'
                }`}
              >
                <UserPlus className="h-4 w-4" />
                Crear Cuenta Vecinal
              </button>
            </div>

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
                    Usa tu correo y PIN vecinal para ver ofertas de comida, solicitar apoyo,
                    responder matches o activar alertas comunitarias.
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

                <div className="rounded-2xl border border-slate-200 bg-slate-50 p-3.5 text-xs text-slate-600">
                  <p className="font-extrabold text-slate-800">
                    Modelo Relacional + Exportación AWS integrada
                  </p>
                  <p className="mt-1">
                    Todas las cuentas, ofertas, matches, emergencias y calificaciones se persisten
                    en SQLite relacional con claves foráneas y se exportan con 1 clic a{' '}
                    <strong>Amazon Cognito, RDS PostgreSQL, DynamoDB y S3</strong> desde{' '}
                    <code>Vista Arquitecto AWS</code>.
                  </p>
                </div>
              </form>
            ) : (
              <form onSubmit={handleRegisterSubmit} className="space-y-4">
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
                  <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                    {NECESIDADES_OPCIONES.map((op) => {
                      const active = regNecesidades.includes(op)
                      return (
                        <button
                          key={op}
                          type="button"
                          onClick={() => toggleItem(regNecesidades, setRegNecesidades, op)}
                          className={`flex min-h-[40px] items-center justify-between rounded-xl border px-3 py-1.5 text-left text-xs font-bold transition ${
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
                  <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                    {CAPACIDADES_OPCIONES.map((op) => {
                      const active = regCapacidades.includes(op)
                      return (
                        <button
                          key={op}
                          type="button"
                          onClick={() => toggleItem(regCapacidades, setRegCapacidades, op)}
                          className={`flex min-h-[40px] items-center justify-between rounded-xl border px-3 py-1.5 text-left text-xs font-bold transition ${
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
        </div>
      </div>
    </div>
  )
}
