const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000'

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
    ...options,
  })

  if (!response.ok) {
    let detail = `Error HTTP ${response.status}`
    try {
      const data = await response.json()
      if (data?.detail) detail = data.detail
    } catch {
      // mantiene el mensaje por defecto
    }
    throw new Error(detail)
  }

  return response.json()
}

export function getEstadoComunidad() {
  return request('/api/estado-comunidad')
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

export function crearEmergencia(payload) {
  return request('/api/emergencias', {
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
