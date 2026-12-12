import { Clock, MapPin, Star, Utensils } from 'lucide-react'
import { API_BASE } from '../../services/api'

export default function TarjetaAlimento({ oferta, onSolicitar, requestingId }) {
  const esGratis = oferta.modalidad === 'gratis'
  const estaLista = oferta.estado_alimento === 'lista_para_servir'
  const agotada = Number(oferta.raciones_disponibles || 0) <= 0
  const vencida = oferta.vigente === false
  const porVencer =
    !vencida && oferta.minutos_restantes != null && Number(oferta.minutos_restantes) <= 30
  const bloqueada = agotada || vencida
  const isBusy = requestingId === oferta.id

  const imgSrc = oferta.imagen_url?.startsWith('http')
    ? oferta.imagen_url
    : `${API_BASE}${oferta.imagen_url || '/uploads/alimentos/almuerzo_casero.svg'}`

  return (
    <article
      className={`overflow-hidden rounded-2xl border bg-white shadow-sm transition hover:shadow-md ${
        vencida ? 'border-slate-200 opacity-85' : 'border-slate-200'
      }`}
    >
      {/* Fotografía 16:9 */}
      <div className="relative aspect-video w-full overflow-hidden bg-slate-100">
        <img
          src={imgSrc}
          alt={oferta.titulo}
          className={`h-full w-full object-cover ${vencida ? 'grayscale' : ''}`}
          loading="lazy"
        />

        {/* Badges superiores */}
        <div className="absolute left-3 top-3 flex flex-wrap gap-1.5">
          {vencida ? (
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

        {/* Raciones disponibles + vigencia */}
        <div className="absolute bottom-2.5 left-3 right-3 flex items-center justify-between gap-2">
          {porVencer ? (
            <span className="rounded-full bg-amber-500 px-2.5 py-1 text-xs font-extrabold text-slate-950 shadow">
              Quedan {oferta.minutos_restantes} min
            </span>
          ) : (
            <span className="rounded-full bg-slate-900/85 px-2.5 py-1 text-xs font-bold text-white backdrop-blur-sm">
              Retiro hasta {oferta.disponible_hasta || '20:30'}
            </span>
          )}
          <span className="rounded-full bg-white/95 px-2.5 py-1 text-xs font-extrabold text-slate-900 shadow">
            {agotada ? 'Agotada' : `${oferta.raciones_disponibles} porciones`}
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
        </div>

        <button
          type="button"
          disabled={bloqueada || isBusy}
          onClick={() => onSolicitar(oferta)}
          className="mt-3.5 flex min-h-[48px] w-full items-center justify-center rounded-xl bg-slate-900 px-4 py-3 text-sm font-extrabold text-white transition hover:bg-emerald-600 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-slate-900 disabled:cursor-not-allowed disabled:bg-slate-200 disabled:text-slate-600"
        >
          {vencida
            ? 'Retiro finalizado'
            : agotada
              ? 'Sin porciones disponibles'
              : isBusy
                ? 'Enviando solicitud...'
                : 'Solicitar ahora'}
        </button>
      </div>
    </article>
  )
}
