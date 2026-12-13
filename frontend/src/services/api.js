function resolveDefaultApiBase() {
  if (import.meta.env.VITE_API_URL) {
    return import.meta.env.VITE_API_URL
  }
  if (typeof window !== 'undefined' && window.location?.hostname) {
    const host = window.location.hostname
    if (host && host !== 'localhost' && host !== '127.0.0.1') {
      return `${window.location.protocol}//${host}:8000`
    }
  }
  return 'http://localhost:8000'
}

export const API_BASE = resolveDefaultApiBase().replace(/\/+$/, '')

export function resolveAssetUrl(url, fallback = '/uploads/alimentos/almuerzo_casero.svg') {
  const target = (url || fallback || '').trim()
  if (!target) return ''
  if (/^(https?:|data:|blob:)/i.test(target)) {
    return target
  }
  const normalizedPath = target.startsWith('/') ? target : `/${target}`
  return `${API_BASE}${normalizedPath}`
}

async function request(path, options = {}) {
  const isFormData = options.body instanceof FormData
  const token = localStorage.getItem('nexovecinal_token')
  const authHeader = token ? { Authorization: `Bearer ${token}` } : {}

  const headers = isFormData
    ? { ...authHeader, ...(options.headers || {}) }
    : { 'Content-Type': 'application/json', ...authHeader, ...(options.headers || {}) }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  })

  if (!response.ok) {
    let detail = `Error HTTP ${response.status}`
    try {
      const data = await response.json()
      if (data?.detail) detail = data.detail
    } catch {
      // mantiene mensaje por defecto
    }
    throw new Error(detail)
  }

  return response.json()
}

export function getEstadoComunidad() {
  return request('/api/estado-comunidad')
}

export function loginUsuario(email, pin) {
  return request('/api/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, pin }),
  })
}

export function getAuthMe() {
  return request('/api/auth/me')
}

export function getDemoUsers() {
  return request('/api/auth/demo-users')
}

export function getAwsExportResumen() {
  return request('/api/export/aws-resumen')
}

export function generarAwsExport() {
  return request('/api/export/aws-generar', {
    method: 'POST',
  })
}

export function reiniciarDemo() {
  return request('/api/demo/reiniciar', {
    method: 'POST',
  })
}

export function guardarUsuario(payload) {
  return request('/api/usuarios', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export function actualizarPreferenciasNotificaciones(usuarioId, payload) {
  return request(`/api/usuarios/${usuarioId}/notificaciones-config`, {
    method: 'PUT',
    body: JSON.stringify({ ...payload, emergencias: true }),
  })
}

export function marcarNotificacionesLeidas(usuarioId) {
  return request(`/api/usuarios/${usuarioId}/notificaciones/marcar-leidas`, {
    method: 'POST',
  })
}

export function getAlimentos({ lat = null, lng = null, radio_metros = null } = {}) {
  const params = new URLSearchParams()
  if (lat != null) params.set('lat', String(lat))
  if (lng != null) params.set('lng', String(lng))
  if (radio_metros != null) params.set('radio_metros', String(radio_metros))
  const qs = params.toString()
  return request(`/api/alimentos${qs ? `?${qs}` : ''}`)
}

export function publicarAlimento(formData) {
  return request('/api/alimentos', {
    method: 'POST',
    body: formData,
  })
}

export function solicitarAlimento(alimentoId, payload) {
  return request(`/api/alimentos/${alimentoId}/solicitar`, {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export function getTrabajos({ lat = null, lng = null, radio_metros = null } = {}) {
  const params = new URLSearchParams()
  if (lat != null) params.set('lat', String(lat))
  if (lng != null) params.set('lng', String(lng))
  if (radio_metros != null) params.set('radio_metros', String(radio_metros))
  const qs = params.toString()
  return request(`/api/trabajos${qs ? `?${qs}` : ''}`)
}

export function publicarTrabajo(payload) {
  return request('/api/trabajos', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export function postularTrabajo(trabajoId, payload) {
  return request(`/api/trabajos/${trabajoId}/postular`, {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export function getHistorialUsuario(usuarioId) {
  return request(`/api/usuarios/${usuarioId}/historial`)
}

export function simularCopiloto(payload) {
  return request('/api/simular-copiloto', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export function enviarPedidoLibre(
  texto,
  {
    solicitante = 'Vecino/a en demo',
    lat = null,
    lng = null,
    direccion_ref = null,
    radio_metros = 500,
  } = {}
) {
  return request('/api/pedido-libre', {
    method: 'POST',
    body: JSON.stringify({
      texto,
      solicitante,
      registrar_en_bd: true,
      lat,
      lng,
      direccion_ref,
      radio_metros,
    }),
  })
}

export function crearRequerimiento(payload) {
  return request('/api/requerimientos', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export function proponerMatch(payload) {
  return request('/api/matches/proponer', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export function responderMatch(matchId, payload) {
  return request(`/api/matches/${matchId}/responder`, {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export function finalizarMatch(matchId) {
  return request(`/api/matches/${matchId}/finalizar`, {
    method: 'POST',
  })
}

export function getMensajesMatch(matchId) {
  return request(`/api/matches/${matchId}/mensajes`)
}

export function enviarMensajeMatch(matchId, payload) {
  return request(`/api/matches/${matchId}/mensajes`, {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export function crearCalificacion(payload) {
  return request('/api/calificaciones', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export function getEmergencias({ lat = null, lng = null } = {}) {
  const params = new URLSearchParams()
  if (lat != null) params.set('lat', String(lat))
  if (lng != null) params.set('lng', String(lng))
  const qs = params.toString()
  return request(`/api/emergencias${qs ? `?${qs}` : ''}`, { cache: 'no-store' })
}

export function crearEmergencia(payload) {
  return request('/api/emergencias', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export function confirmarControlEmergencia(emergenciaId, payload) {
  return request(`/api/emergencias/${emergenciaId}/confirmar-control`, {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export function marcarEstoyASalvo(emergenciaId, payload = {}) {
  return request(`/api/emergencias/${emergenciaId}/estoy-a-salvo`, {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export function resolverEmergencia(emergenciaId) {
  return request(`/api/emergencias/${emergenciaId}/resolver`, {
    method: 'POST',
  })
}

export function coordinarAccion(payload) {
  return request('/api/coordinar-accion', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}
