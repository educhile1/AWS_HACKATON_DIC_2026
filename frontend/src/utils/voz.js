/**
 * Utilidades de accesibilidad auditiva (Web Speech API: TTS + Dictado por Voz)
 * y alerta sonora (Web Audio API).
 */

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

export function emitirPitidoAlerta() {
  if (typeof window === 'undefined') return
  if (localStorage.getItem('nexovecinal_mute_sound') === 'true') return

  try {
    const AudioCtx = window.AudioContext || window.webkitAudioContext
    if (!AudioCtx) return
    const ctx = new AudioCtx()
    const osc = ctx.createOscillator()
    const gain = ctx.createGain()
    osc.type = 'sine'
    osc.frequency.setValueAtTime(880, ctx.currentTime)
    osc.frequency.setValueAtTime(660, ctx.currentTime + 0.14)
    gain.gain.setValueAtTime(0.08, ctx.currentTime)
    gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.32)
    osc.connect(gain)
    gain.connect(ctx.destination)
    osc.start()
    osc.stop(ctx.currentTime + 0.34)
  } catch {
    // silenciado si el navegador bloquea autoplay sin gesto previo
  }
}
