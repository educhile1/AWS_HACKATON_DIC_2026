/**
 * Calcula insignias comunitarias de confianza a partir del perfil e historial del vecino.
 */
export function calcularInsigniasConfianza(usuario, resumen = null) {
  if (!usuario) return []
  const rating = Number(resumen?.rating ?? usuario.rating ?? 5.0)
  const ayudas = Number(resumen?.ayudas_completadas ?? usuario.ayudas_completadas ?? 0)
  const comidasPub = Number(resumen?.comidas_publicadas ?? 0)
  const capacidades = (usuario.capacidades || []).map((c) => c.toLowerCase())

  const insignias = [
    {
      id: 'verificado',
      label: '✓ Vecino Verificado',
      style: 'border-sky-200 bg-sky-50 text-sky-900',
    },
  ]

  if (rating >= 4.8 && ayudas >= 5) {
    insignias.push({
      id: 'estrella',
      label: '⭐ Ayudante Estrella',
      style: 'border-amber-300 bg-amber-50 text-amber-900',
    })
  }

  if (comidasPub > 0 || capacidades.some((c) => c.includes('alimento'))) {
    insignias.push({
      id: 'rescatista',
      label: '🍲 Rescatista de Alimentos',
      style: 'border-emerald-200 bg-emerald-50 text-emerald-900',
    })
  }

  return insignias
}
