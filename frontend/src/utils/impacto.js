/**
 * Calcula los 4 KPIs dinámicos del Tablero de Impacto Comunitario desde el estado real.
 */
export function calcularKpisComunidad(comunidad) {
  const ofertas = comunidad?.ofertas_alimentos || []
  const adultos = comunidad?.adultos_mayores || []
  const trabajos = comunidad?.ofertas_trabajo || []
  const matches = comunidad?.matches || []
  const acciones = comunidad?.acciones_coordinadas || []
  const usuarios = comunidad?.usuarios || []

  const racionesCompartidas = ofertas.reduce(
    (acc, o) => acc + Number(o.cantidad_raciones ?? o.raciones_disponibles ?? 0),
    0
  )

  const matchesCuidado = matches.filter(
    (m) => m.pilar === 'Cuidado Mayor' && ['aceptado', 'finalizado'].includes(m.estado)
  ).length
  const adultosAcompanados = adultos.length + matchesCuidado

  const oficiosMatches = matches.filter(
    (m) =>
      ['Manos del Barrio', 'Trabajos del Barrio'].includes(m.pilar) &&
      ['aceptado', 'finalizado'].includes(m.estado)
  ).length
  const oficiosTrabajos = trabajos.length + oficiosMatches + acciones.length

  const promedioConfianza =
    usuarios.length > 0
      ? (
          usuarios.reduce((acc, u) => acc + Number(u.rating ?? 5.0), 0) / usuarios.length
        ).toFixed(1)
      : '5.0'

  return {
    racionesCompartidas,
    adultosAcompanados,
    oficiosTrabajos,
    promedioConfianza,
  }
}
