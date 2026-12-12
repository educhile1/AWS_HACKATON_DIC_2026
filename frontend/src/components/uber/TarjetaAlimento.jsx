import { Clock, MapPin, ShieldCheck, Star, Utensils, Volume2 } from 'lucide-react'
import { resolveAssetUrl } from '../../services/api'
import { leerEnVozAlta } from '../../utils/voz'

export default function TarjetaAlimento({ oferta, onSolicitar, requestingId }) {
  const esGratis = oferta.modalidad === 'gratis'
  const estaLista = oferta.estado_alimento === 'lista_para_servir'
  const porciones = Number(oferta.porciones_disponibles ?? oferta.raciones_disponibles ?? 0)
  const agotada = porciones <= 0
  const ultimasPorciones = !agotada && porciones <= 2
  const vencida = oferta.vigente === false
  const porVencer =
    !vencida && oferta.minutos_restantes != null && Number(oferta.minutos_restantes) <= 30
  const bloqueada = agotada || vencida
  const isBusy = requestingId === oferta.id
  const horaLimite = oferta.hora_limite_retiro || oferta.disponible_hasta || 'Hoy hasta las 20:30'

  const imgSrc = resolveAssetUrl(oferta.imagen_url)

  const handleEscucharResumen = () => {
    const precioTxt = esGratis ? 'gratis' : `a bajo costo de ${oferta.precio_simbolico} pesos`
    const estadoTxt = estaLista ? 'lista para servir' : 'cruda o insumos para cocinar'
    const dispTxt = agotada ? 'agotada' : `quedan ${porciones} porciones, retiro ${horaLimite}`
    leerEnVozAlta(
      `${oferta.titulo}, ofrecido por ${oferta.ofertante_nombre}. ${precioTxt}, ${estadoTxt}. Está a ${
        oferta.distancia_metros ?? 0
      } metros, unos ${oferta.minutos_caminando ?? 2} minutos caminando. ${dispTxt}.`
    )
  }

  return (
    <article
      className={`overflow-hidden rounded-2xl border bg-white shadow-sm transition hover:shadow-md ${
        vencida || agotada ? 'border-slate-200 opacity-90' : 'border-slate-200'
      }`}
    >
      {/* Fotografía 16:9 */}
      <div className="relative aspect-video w-full overflow-hidden bg-slate-100">
        <img
          src={imgSrc}
          alt={oferta.titulo}
          className={`h-full w-full object-cover ${vencida || agotada ? 'grayscale' : ''}`}
          loading="lazy"
        />

        {/* Badges superiores */}
        <div className="absolute left-3 top-3 flex flex-wrap gap-1.5">
          {agotada ? (
            <span className="rounded-full bg-slate-900 px-3 py-1 text-xs font-extrabold tracking-wide text-white shadow-sm">
              Agotado
            </span>
          ) : vencida ? (
            <span className="rounded-full bg-rose-700 px-3 py-1 text-xs font-extrabold tracking-wide text-white shadow-sm">
              Retiro finalizado
            </span>
          ) : (
            <span
              className={`rounded-full px-3 py-1 text-xs font-extrabold tracking-wide shadow-sm ${
                esGratis ? 'bg-emerald-600 text-white' : 'bg-amber-500 text-slate-950'
              }`}
            >
              {esGratis ? 'GRATIS' : `BAJO COSTO · $${oferta.precio_simbolico}`}
            </span>
          )}
          <span className="rounded-full bg-slate-950/85 px-2.5 py-1 text-xs font-bold text-white backdrop-blur-sm">
            {estaLista ? 'LISTA PARA SERVIR' : 'CRUDA / INSUMOS'}
          </span>
        </div>

        {/* Porciones disponibles + hora límite */}
        <div className="absolute bottom-2.5 left-3 right-3 flex flex-wrap items-center justify-between gap-2">
          {porVencer ? (
            <span className="rounded-full bg-amber-500 px-2.5 py-1 text-xs font-extrabold text-slate-950 shadow">
              Quedan {oferta.minutos_restantes} min
            </span>
          ) : (
            <span className="rounded-full bg-slate-900/85 px-2.5 py-1 text-xs font-bold text-white backdrop-blur-sm">
              Retiro: {horaLimite}
            </span>
          )}
          <span
            className={`rounded-full px-2.5 py-1 text-xs font-extrabold shadow ${
              agotada
                ? 'bg-rose-600 text-white'
                : ultimasPorciones
                  ? 'bg-amber-400 text-slate-950'
                  : 'bg-white/95 text-slate-900'
            }`}
          >
            {agotada
              ? 'Agotado (0)'
              : ultimasPorciones
                ? `Últimas porciones (${porciones})`
                : `${porciones} porciones`}
          </span>
        </div>
      </div>

      {/* Cuerpo tarjeta */}
      <div className="p-4">
        <div className="flex items-start justify-between gap-2">
          <h3 className="text-base font-extrabold leading-snug text-slate-900">{oferta.titulo}</h3>
          <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-slate-100 px-2 py-0.5 text-xs font-extrabold text-slate-800">
            <Star className="h-3.5 w-3.5 fill-amber-400 text-amber-400" />
            {Number(oferta.ofertante_rating || 5).toFixed(1)}
          </span>
        </div>

        <p className="mt-1 line-clamp-2 text-xs leading-relaxed text-slate-600">
          {oferta.descripcion}
        </p>

        <div className="mt-2.5 flex flex-wrap items-center gap-3 text-xs font-semibold text-slate-700">
          <span className="inline-flex items-center gap-1 text-emerald-700">
            <MapPin className="h-3.5 w-3.5" />a {oferta.distancia_metros ?? 0} m
          </span>
          <span className="inline-flex items-center gap-1 text-slate-600">
            <Clock className="h-3.5 w-3.5" />~{oferta.minutos_caminando ?? 2} min caminando
          </span>
          <span className="inline-flex items-center gap-1 text-slate-600">
            <Utensils className="h-3.5 w-3.5" />
            {oferta.ofertante_nombre}
          </span>
          <span
            title={
              oferta.moderacion_estado === 'aprobada_rekognition'
                ? 'Validada con Amazon Rekognition'
                : 'Verificación de seguridad local activa'
            }
            className="inline-flex items-center gap-1 rounded-full border border-emerald-200 bg-emerald-50 px-2 py-0.5 text-[11px] font-bold text-emerald-800"
          >
            <ShieldCheck className="h-3 w-3" />✓ Foto verificada segura
          </span>
        </div>

        <div className="mt-3.5 flex gap-2">
          <button
            type="button"
            onClick={handleEscucharResumen}
            aria-label="Escuchar resumen de la oferta"
            className="inline-flex min-h-[48px] items-center justify-center gap-1.5 rounded-2xl border border-amber-300 bg-amber-50 px-3 py-2 text-xs font-extrabold text-amber-950 hover:bg-amber-100"
          >
            <Volume2 className="h-4 w-4 shrink-0" />
            <span>Escuchar resumen</span>
          </button>

          <button
            type="button"
            disabled={bloqueada || isBusy}
            onClick={() => onSolicitar(oferta)}
            className="flex min-h-[48px] flex-1 items-center justify-center rounded-2xl bg-slate-900 px-4 py-2.5 text-sm font-extrabold text-white transition hover:bg-emerald-600 disabled:cursor-not-allowed disabled:bg-slate-300 disabled:text-slate-600"
          >
            {agotada
              ? 'Agotado'
              : vencida
                ? 'Horario finalizado'
                : isBusy
                  ? 'Reservando porción...'
                  : 'Solicitar ahora'}
          </button>
        </div>
      </div>
    </article>
  )
}
