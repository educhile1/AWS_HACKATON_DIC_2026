/**
 * Utilidades de accesibilidad auditiva (Web Speech API) y alerta sonora (Web Audio API).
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
