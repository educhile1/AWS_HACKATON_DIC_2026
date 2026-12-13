import { AlertTriangle, Flame, MapPin, PawPrint, ShieldAlert, ShieldCheck, Users, Volume2, VolumeX, X } from 'lucide-react'
import { detenerAlarmaEmergencia, emitirAlarmaEmergencia, leerEnVozAlta } from '../../utils/voz'

function metaTipoEmergencia(tipo) {
  switch (tipo) {
    case 'incendio':
      return { Icon: Flame, badge: 'INCENDIO / EMERGENCIA', bg: 'from-red-700 to-rose-700' }
    case 'robo':
      return { Icon: ShieldAlert, badge: 'ROBO / SEGURIDAD', bg: 'from-rose-700 to-red-700' }
    case 'nino_perdido':
      return { Icon: Users, badge: 'NIÑO/A PERDIDO/A', bg: 'from-amber-700 to-rose-700' }
    case 'animal_perdido':
      return { Icon: PawPrint, badge: 'ANIMAL PERDIDO', bg: 'from-amber-600 to-orange-700' }
    default:
      return { Icon: AlertTriangle, badge: 'ALERTA URGENTE', bg: 'from-rose-600 to-red-700' }
  }
}

function etiquetaProximidad(distanciaMetros) {
  if (distanciaMetros == null || Number.isNaN(distanciaMetros)) {
    return { texto: 'Difusión general en tu barrio', urgente: true }
  }
  const d = Math.round(distanciaMetros)
  if (d <= 50) {
    return { texto: `¡EN TU MISMA UBICACIÓN! (${d} m)`, urgente: true }
  }
  if (d <= 350) {
    return { texto: `¡MUY CERCA DE TI! A ${d} m`, urgente: true }
  }
  if (d <= 1000) {
    return { texto: `En tu sector · a ${d} m de ti`, urgente: true }
  }
  return { texto: `Alerta en el barrio · a ${(d / 1000).toFixed(1)} km`, urgente: false }
}

export default function AlertaEntranteModal({
  alertaEntrante,
  distanciaMetros,
  yaASalvo,
  loading,
  onEstoyASalvo,
  onVerEnMapa,
  onCerrar,
  onSonidoActivado,
}) {
  if (!alertaEntrante?.emergencia) return null

  const emg = alertaEntrante.emergencia
  const sonidoBloqueado = Boolean(alertaEntrante.sonidoBloqueado)
  const { Icon, badge, bg } = metaTipoEmergencia(emg.tipo)
  const prox = etiquetaProximidad(distanciaMetros)

  const handleSonarAhora = () => {
    emitirAlarmaEmergencia({ forzar: true, pulsos: 4 })
    if (onSonidoActivado) onSonidoActivado()
  }

  const handleSilenciar = () => {
    detenerAlarmaEmergencia()
  }

  const handleCerrar = () => {
    detenerAlarmaEmergencia()
    onCerrar()
  }

  const handleVerEnMapa = () => {
    detenerAlarmaEmergencia()
    onVerEnMapa(emg)
  }

  return (
    <div
      role="alertdialog"
      aria-modal="true"
      aria-label={`Alerta vecinal urgente: ${emg.etiqueta}`}
      className="fixed inset-0 z-[1250] flex items-end justify-center bg-slate-950/75 p-2 backdrop-blur-sm sm:items-center sm:p-4"
    >
      <div className="w-full max-w-md overflow-hidden rounded-3xl border-4 border-rose-500 bg-white shadow-2xl">
        {/* Cabecera roja de máxima prioridad */}
        <div className={`relative bg-gradient-to-r ${bg} px-4 py-4 text-white`}>
          <div className="flex items-start justify-between gap-2">
            <div className="flex items-center gap-3">
              <div className="relative flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-white/20 ring-4 ring-white/25">
                <span className="absolute inset-0 animate-ping rounded-2xl bg-white/30" />
                <Icon className="relative h-7 w-7 text-white" />
              </div>
              <div className="min-w-0">
                <span className="inline-block rounded-full bg-white/20 px-2.5 py-0.5 text-[10px] font-black uppercase tracking-wider">
                  🚨 Alerta Vecinal Instantánea
                </span>
                <h2 className="mt-1 text-base font-black leading-tight uppercase">
                  {badge}
                </h2>
              </div>
            </div>
            <button
              type="button"
              onClick={handleCerrar}
              aria-label="Cerrar aviso de emergencia"
              className="rounded-full bg-white/15 p-1.5 text-white hover:bg-white/30"
            >
              <X className="h-5 w-5" />
            </button>
          </div>

          <div className="mt-3 flex flex-wrap items-center gap-2">
            <span
              className={`inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-xs font-black ${
                prox.urgente
                  ? 'bg-amber-300 text-slate-950 shadow-sm'
                  : 'bg-white/20 text-white'
              }`}
            >
              <MapPin className="h-3.5 w-3.5" />
              {prox.texto}
            </span>
          </div>
        </div>

        {/* Cuerpo desplazable de la alerta */}
        <div className="max-h-[42vh] space-y-2.5 overflow-y-auto p-3.5 sm:max-h-[55vh] sm:p-4">
          {sonidoBloqueado && (
            <button
              type="button"
              onClick={handleSonarAhora}
              className="flex min-h-[46px] w-full animate-pulse items-center justify-center gap-2 rounded-2xl border-2 border-amber-400 bg-amber-300 px-3 py-2 text-xs font-black text-slate-950 shadow-md hover:bg-amber-400"
            >
              <Volume2 className="h-5 w-5 shrink-0" />
              TOCAR AQUÍ PARA ACTIVAR SIRENA DE ALERTA
            </button>
          )}

          <div className="rounded-2xl border border-rose-200 bg-rose-50/80 p-3">
            <p className="text-xs font-extrabold uppercase tracking-wide text-rose-800">
              📍 {emg.direccion_ref}
            </p>
            <p className="mt-1 text-sm font-extrabold text-slate-900">{emg.titulo}</p>
            <p className="mt-1 text-xs leading-relaxed text-slate-700">{emg.descripcion}</p>
            {emg.reportado_por && (
              <p className="mt-1 text-[11px] font-semibold text-slate-500">
                Reportado por: {emg.reportado_por}
              </p>
            )}
          </div>

          {emg.protocolo?.resumen && (
            <div className="rounded-2xl border border-slate-200 bg-slate-50 p-2.5 text-xs text-slate-800">
              <p className="font-extrabold text-slate-900">🤖 Protocolo sugerido (Bedrock):</p>
              <p className="mt-0.5 line-clamp-3 leading-relaxed text-slate-700">
                {emg.protocolo.resumen}
              </p>
            </div>
          )}
        </div>

        {/* Footer fijo siempre visible en teléfonos: controles de audio + acciones principales */}
        <div className="space-y-2 border-t border-slate-100 bg-white px-3.5 py-3 sm:px-4">
          <div className="grid grid-cols-3 gap-2">
            <button
              type="button"
              onClick={handleSonarAhora}
              className="flex min-h-[40px] items-center justify-center gap-1 rounded-xl border border-rose-200 bg-rose-50 px-2 py-1.5 text-[11px] font-extrabold text-rose-800 hover:bg-rose-100"
            >
              <Volume2 className="h-3.5 w-3.5 shrink-0" />
              Sirena
            </button>
            <button
              type="button"
              onClick={handleSilenciar}
              className="flex min-h-[40px] items-center justify-center gap-1 rounded-xl border border-slate-200 bg-slate-100 px-2 py-1.5 text-[11px] font-extrabold text-slate-700 hover:bg-slate-200"
            >
              <VolumeX className="h-3.5 w-3.5 shrink-0" />
              Silenciar
            </button>
            <button
              type="button"
              onClick={() =>
                leerEnVozAlta(
                  `Alerta urgente de ${emg.etiqueta} en ${emg.direccion_ref}. ${
                    emg.protocolo?.resumen || emg.descripcion
                  }`
                )
              }
              className="flex min-h-[40px] items-center justify-center gap-1 rounded-xl border border-sky-200 bg-sky-50 px-2 py-1.5 text-[11px] font-extrabold text-sky-900 hover:bg-sky-100"
            >
              <Volume2 className="h-3.5 w-3.5 shrink-0" />
              Leer voz
            </button>
          </div>

          <div className="grid grid-cols-2 gap-2">
            {onEstoyASalvo && (
              <button
                type="button"
                disabled={loading || yaASalvo}
                onClick={() => {
                  detenerAlarmaEmergencia()
                  onEstoyASalvo(emg.id)
                }}
                className={`flex min-h-[46px] items-center justify-center gap-1.5 rounded-2xl px-3 py-2 text-xs font-extrabold transition ${
                  yaASalvo
                    ? 'bg-emerald-100 text-emerald-800'
                    : 'bg-emerald-500 text-slate-950 shadow-md hover:bg-emerald-400'
                }`}
              >
                <ShieldCheck className="h-4 w-4 shrink-0" />
                {yaASalvo ? '✓ A salvo' : 'Estoy a salvo'}
              </button>
            )}

            <button
              type="button"
              onClick={handleVerEnMapa}
              className="flex min-h-[46px] items-center justify-center gap-1.5 rounded-2xl bg-slate-900 px-3 py-2 text-xs font-extrabold text-white shadow-md hover:bg-slate-800"
            >
              <MapPin className="h-4 w-4 shrink-0" />
              Ver en el mapa
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
