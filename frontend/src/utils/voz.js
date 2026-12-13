/**
 * Utilidades de accesibilidad auditiva (Web Speech API: TTS + Dictado por Voz)
 * y sistema de alarma sonora + vibración háptica optimizado para teléfonos móviles
 * (Android Chrome / iOS Safari) usando un AudioContext singleton desbloqueable.
 */

let sharedAudioCtx = null
let audioDesbloqueado = false
let unlockListenersInstalled = false
let activeAlarmNodes = []
let activeAlarmTimer = null

function obtenerAudioContext() {
  if (typeof window === 'undefined') return null
  const AudioCtx = window.AudioContext || window.webkitAudioContext
  if (!AudioCtx) return null
  if (!sharedAudioCtx || sharedAudioCtx.state === 'closed') {
    sharedAudioCtx = new AudioCtx()
  }
  return sharedAudioCtx
}

/**
 * Desbloquea el canal Web Audio del navegador móvil dentro de un gesto real del usuario
 * (toque, clic o tecla) reproduciendo un micro-buffer silencioso estándar para iOS/Android.
 */
export function desbloquearAudioMovil() {
  const ctx = obtenerAudioContext()
  if (!ctx) return false
  try {
    if (ctx.state === 'suspended') {
      const p = ctx.resume()
      if (p && typeof p.catch === 'function') p.catch(() => {})
    }
    const buffer = ctx.createBuffer(1, 1, 22050)
    const src = ctx.createBufferSource()
    src.buffer = buffer
    src.connect(ctx.destination)
    if (typeof src.start === 'function') src.start(0)
    if (ctx.state === 'running') {
      audioDesbloqueado = true
    } else {
      setTimeout(() => {
        if (ctx.state === 'running') audioDesbloqueado = true
      }, 60)
    }
    return true
  } catch {
    return false
  }
}

export function instalarDesbloqueoAudioMovil() {
  if (typeof window === 'undefined' || unlockListenersInstalled) return
  unlockListenersInstalled = true

  const onUserGesture = () => {
    desbloquearAudioMovil()
    if (sharedAudioCtx && sharedAudioCtx.state === 'running') {
      audioDesbloqueado = true
      window.removeEventListener('pointerdown', onUserGesture)
      window.removeEventListener('touchstart', onUserGesture)
      window.removeEventListener('click', onUserGesture)
      window.removeEventListener('keydown', onUserGesture)
    }
  }

  window.addEventListener('pointerdown', onUserGesture, { passive: true })
  window.addEventListener('touchstart', onUserGesture, { passive: true })
  window.addEventListener('click', onUserGesture, { passive: true })
  window.addEventListener('keydown', onUserGesture, { passive: true })
}

export function estaAudioDesbloqueado() {
  return Boolean(audioDesbloqueado || (sharedAudioCtx && sharedAudioCtx.state === 'running'))
}

export function detenerAlarmaEmergencia() {
  if (activeAlarmTimer) {
    clearTimeout(activeAlarmTimer)
    activeAlarmTimer = null
  }
  for (const node of activeAlarmNodes) {
    try {
      if (typeof node.stop === 'function') node.stop()
      if (typeof node.disconnect === 'function') node.disconnect()
    } catch {
      // ignora nodos ya detenidos
    }
  }
  activeAlarmNodes = []
  try {
    if (typeof navigator !== 'undefined' && typeof navigator.vibrate === 'function') {
      navigator.vibrate(0)
    }
  } catch {
    // silencioso
  }
}

export function vibrarEmergencia() {
  try {
    if (typeof navigator !== 'undefined' && typeof navigator.vibrate === 'function') {
      return navigator.vibrate([380, 120, 380, 120, 520, 140, 380])
    }
  } catch {
    // navegador sin soporte háptico
  }
  return false
}

/**
 * Emite una sirena bitonal urgente (920 Hz <-> 1280 Hz) con 4 pulsos claros + vibración móvil.
 * Retorna estado para que la UI pueda mostrar un botón de activación si el móvil bloqueó autoplay.
 */
export function emitirAlarmaEmergencia({ forzar = false, pulsos = 4 } = {}) {
  if (typeof window === 'undefined') {
    return { reproducido: false, bloqueadoPorNavegador: false, vibro: false }
  }

  const vibro = vibrarEmergencia()

  if (!forzar && localStorage.getItem('nexovecinal_mute_sound') === 'true') {
    return { reproducido: false, bloqueadoPorNavegador: false, vibro, silenciadoPorUsuario: true }
  }

  try {
    const ctx = obtenerAudioContext()
    if (!ctx) {
      return { reproducido: false, bloqueadoPorNavegador: false, vibro }
    }

    if (ctx.state === 'suspended') {
      const res = ctx.resume()
      if (res && typeof res.catch === 'function') res.catch(() => {})
    }

    // Si después de intentar resume() sigue suspendido (sin gesto previo en el celular), avisamos a la UI
    if (ctx.state !== 'running' && !forzar) {
      return { reproducido: false, bloqueadoPorNavegador: true, vibro }
    }

    detenerAlarmaEmergencia()
    audioDesbloqueado = true

    const now = ctx.currentTime + 0.02
    const masterGain = ctx.createGain()
    masterGain.gain.setValueAtTime(0.32, now)
    masterGain.connect(ctx.destination)

    const oscPrincipal = ctx.createOscillator()
    const oscArmonico = ctx.createOscillator()
    const gainArmonico = ctx.createGain()
    gainArmonico.gain.setValueAtTime(0.28, now)

    oscPrincipal.type = 'triangle'
    oscArmonico.type = 'sine'

    const durPulso = 0.24
    const pausa = 0.08
    const paso = durPulso * 2 + pausa
    const totalDur = Math.max(1, pulsos) * paso

    for (let i = 0; i < Math.max(1, pulsos); i += 1) {
      const t0 = now + i * paso
      const tMid = t0 + durPulso
      const tEnd = tMid + durPulso

      oscPrincipal.frequency.setValueAtTime(920, t0)
      oscPrincipal.frequency.setValueAtTime(1280, tMid)

      oscArmonico.frequency.setValueAtTime(1840, t0)
      oscArmonico.frequency.setValueAtTime(2560, tMid)

      masterGain.gain.setValueAtTime(0.34, t0)
      masterGain.gain.setValueAtTime(0.34, tEnd - 0.02)
      masterGain.gain.setValueAtTime(0.001, tEnd)
    }

    masterGain.gain.setValueAtTime(0.0001, now + totalDur + 0.03)

    oscPrincipal.connect(masterGain)
    oscArmonico.connect(gainArmonico)
    gainArmonico.connect(masterGain)

    oscPrincipal.start(now)
    oscArmonico.start(now)
    oscPrincipal.stop(now + totalDur + 0.05)
    oscArmonico.stop(now + totalDur + 0.05)

    activeAlarmNodes = [oscPrincipal, oscArmonico, gainArmonico, masterGain]
    activeAlarmTimer = setTimeout(() => {
      activeAlarmNodes = []
      activeAlarmTimer = null
    }, Math.ceil((totalDur + 0.15) * 1000))

    return { reproducido: true, bloqueadoPorNavegador: false, vibro }
  } catch {
    return { reproducido: false, bloqueadoPorNavegador: true, vibro }
  }
}

export function emitirPitidoAlerta(opts = {}) {
  return emitirAlarmaEmergencia(opts)
}

export function leerEnVozAlta(texto) {
  if (typeof window === 'undefined' || !('speechSynthesis' in window) || !texto) {
    return false
  }
  try {
    window.speechSynthesis.cancel()
    const utterance = new SpeechSynthesisUtterance(String(texto))
    utterance.lang = 'es-CL'
    utterance.rate = 0.95
    window.speechSynthesis.speak(utterance)
    return true
  } catch {
    return false
  }
}

export function soportadoReconocimientoVoz() {
  if (typeof window === 'undefined') return false
  return Boolean(window.SpeechRecognition || window.webkitSpeechRecognition)
}

export function iniciarDictadoVoz({ onResult, onError, onEnd, lang = 'es-CL' } = {}) {
  if (typeof window === 'undefined') return null
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition
  if (!SpeechRec) {
    if (onError) onError('Tu navegador no soporta dictado por voz. Escribe tu pedido abajo.')
    return null
  }
  try {
    const recognition = new SpeechRec()
    recognition.lang = lang
    recognition.interimResults = false
    recognition.maxAlternatives = 1
    recognition.onresult = (event) => {
      const transcript = event?.results?.[0]?.[0]?.transcript || ''
      if (transcript && onResult) onResult(transcript.trim())
    }
    recognition.onerror = (event) => {
      const code = event?.error || 'unknown'
      const msg =
        code === 'not-allowed'
          ? 'Permiso de micrófono denegado. Habilítalo o escribe tu pedido.'
          : 'No se pudo captar voz claramente. Intenta de nuevo o escribe.'
      if (onError) onError(msg)
    }
    recognition.onend = () => {
      if (onEnd) onEnd()
    }
    recognition.start()
    return recognition
  } catch {
    if (onError) onError('No se pudo iniciar el micrófono en este dispositivo.')
    return null
  }
}
