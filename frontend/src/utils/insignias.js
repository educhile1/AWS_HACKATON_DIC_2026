/**
 * Sistema de rangos tipo juego (Bronce -> Plata -> Oro -> Platino -> Leyenda)
 * y 6 medallas desbloqueables para vecinos en BarrioVivo AI.
 */

export const RANGOS_VECINALES = [
  {
    id: 'bronce',
    nivel: 1,
    nombre: 'Bronce',
    titulo: 'Vecino Semilla',
    emoji: '🥉',
    minXp: 0,
    cardGradient: 'from-amber-900 via-orange-900 to-stone-900',
    ringColor: 'border-amber-600/50',
    barGradient: 'from-amber-400 to-orange-500',
    pillStyle: 'border-amber-300 bg-amber-50 text-amber-900',
    shieldFrom: '#d97706',
    shieldTo: '#92400e',
  },
  {
    id: 'plata',
    nivel: 2,
    nombre: 'Plata',
    titulo: 'Mano Amiga',
    emoji: '🥈',
    minXp: 150,
    cardGradient: 'from-slate-700 via-slate-800 to-slate-900',
    ringColor: 'border-slate-400/50',
    barGradient: 'from-slate-200 to-sky-300',
    pillStyle: 'border-slate-300 bg-slate-100 text-slate-800',
    shieldFrom: '#e2e8f0',
    shieldTo: '#64748b',
  },
  {
    id: 'oro',
    nivel: 3,
    nombre: 'Oro',
    titulo: 'Guardián del Pasaje',
    emoji: '🥇',
    minXp: 320,
    cardGradient: 'from-amber-600 via-yellow-700 to-amber-900',
    ringColor: 'border-amber-300/60',
    barGradient: 'from-yellow-200 to-amber-400',
    pillStyle: 'border-amber-400 bg-amber-100 text-amber-950',
    shieldFrom: '#fde047',
    shieldTo: '#ca8a04',
  },
  {
    id: 'platino',
    nivel: 4,
    nombre: 'Platino',
    titulo: 'Héroe Comunitario',
    emoji: '💎',
    minXp: 550,
    cardGradient: 'from-cyan-700 via-teal-800 to-slate-900',
    ringColor: 'border-cyan-300/60',
    barGradient: 'from-cyan-300 to-emerald-300',
    pillStyle: 'border-cyan-300 bg-cyan-50 text-cyan-950',
    shieldFrom: '#67e8f9',
    shieldTo: '#0e7490',
  },
  {
    id: 'leyenda',
    nivel: 5,
    nombre: 'Leyenda',
    titulo: 'Leyenda del Barrio',
    emoji: '👑',
    minXp: 800,
    cardGradient: 'from-violet-700 via-fuchsia-800 to-amber-700',
    ringColor: 'border-amber-300/70',
    barGradient: 'from-amber-300 via-fuchsia-300 to-cyan-300',
    pillStyle: 'border-violet-300 bg-violet-100 text-violet-950',
    shieldFrom: '#f59e0b',
    shieldTo: '#7c3aed',
  },
]

const MEDALLA_META = {
  primer_paso: {
    emoji: '🌱',
    accent: 'border-sky-300 bg-sky-50 text-sky-950',
    bar: 'bg-sky-500',
  },
  chef_solidario: {
    emoji: '🍲',
    accent: 'border-emerald-300 bg-emerald-50 text-emerald-950',
    bar: 'bg-emerald-500',
  },
  corazon_mayor: {
    emoji: '❤️',
    accent: 'border-rose-300 bg-rose-50 text-rose-950',
    bar: 'bg-rose-500',
  },
  maestro_oficios: {
    emoji: '🛠️',
    accent: 'border-indigo-300 bg-indigo-50 text-indigo-950',
    bar: 'bg-indigo-500',
  },
  escudo_barrio: {
    emoji: '🛡️',
    accent: 'border-amber-300 bg-amber-50 text-amber-950',
    bar: 'bg-amber-500',
  },
  estrella_barrio: {
    emoji: '👑',
    accent: 'border-violet-300 bg-violet-50 text-violet-950',
    bar: 'bg-violet-500',
  },
}

export function enriquecerGamificacion(gamificacionBackend) {
  if (!gamificacionBackend) return null
  const rangoId = gamificacionBackend.rango?.id || 'bronce'
  const rangoVisual = RANGOS_VECINALES.find((r) => r.id === rangoId) || RANGOS_VECINALES[0]
  const sigVisual = gamificacionBackend.siguiente_rango
    ? RANGOS_VECINALES.find((r) => r.id === gamificacionBackend.siguiente_rango.id) || null
    : null

  return {
    ...gamificacionBackend,
    rango: { ...rangoVisual, ...gamificacionBackend.rango },
    siguiente_rango: sigVisual
      ? { ...sigVisual, ...gamificacionBackend.siguiente_rango }
      : null,
    medallas: (gamificacionBackend.medallas || []).map((m) => ({
      ...(MEDALLA_META[m.id] || MEDALLA_META.primer_paso),
      ...m,
    })),
  }
}

export function calcularProgresoVecino(usuario, { resumen = null, comunidad = null } = {}) {
  if (!usuario) return null
  const uid = usuario.id
  const uname = (usuario.nombre || '').trim().toLowerCase()
  const rating = Number(resumen?.rating ?? usuario.rating ?? 5.0)
  const ayudas = Number(resumen?.ayudas_completadas ?? usuario.ayudas_completadas ?? 0)
  const totalCalifs = Number(resumen?.total_calificaciones ?? usuario.total_calificaciones ?? 0)
  const capacidades = (usuario.capacidades || []).map((c) => c.toLowerCase())

  const comidasPub =
    resumen?.comidas_publicadas ??
    (comunidad?.ofertas_alimentos || []).filter((o) => o.ofertante_id === uid).length

  const trabajosPub =
    resumen?.trabajos_publicados ??
    (comunidad?.ofertas_trabajo || []).filter((t) => t.publicado_por_id === uid).length

  const matchesCuidado = (comunidad?.matches || []).filter(
    (m) =>
      m.pilar === 'Cuidado Mayor' &&
      (m.voluntario_id === uid ||
        m.solicitante_id === uid ||
        (uname && (m.voluntario_nombre || '').trim().toLowerCase() === uname) ||
        (uname && (m.destinatario || '').trim().toLowerCase() === uname))
  ).length

  const confirmacionesEmg = (comunidad?.emergencia_confirmaciones || []).filter(
    (c) =>
      c.usuario_id === uid ||
      (uname && (c.usuario_nombre || '').trim().toLowerCase() === uname)
  ).length

  const marcasASalvo = (comunidad?.emergencias_activas || []).reduce((acc, emg) => {
    const found = (emg.vecinos_a_salvo || []).some(
      (s) =>
        s.usuario_id === uid ||
        (uname && (s.usuario_nombre || '').trim().toLowerCase() === uname)
    )
    return acc + (found ? 1 : 0)
  }, 0)

  const bonoRating = rating >= 4.8 && ayudas >= 3 ? 20 : 0
  const xp =
    ayudas * 25 +
    totalCalifs * 15 +
    comidasPub * 30 +
    trabajosPub * 25 +
    confirmacionesEmg * 35 +
    bonoRating

  let rango = RANGOS_VECINALES[0]
  let siguienteRango = RANGOS_VECINALES[1]
  for (let i = 0; i < RANGOS_VECINALES.length; i += 1) {
    if (xp >= RANGOS_VECINALES[i].minXp) {
      rango = RANGOS_VECINALES[i]
      siguienteRango = RANGOS_VECINALES[i + 1] || null
    }
  }

  let progresoPct = 100
  let xpParaSiguiente = 0
  if (siguienteRango) {
    const span = Math.max(1, siguienteRango.minXp - rango.minXp)
    progresoPct = Math.min(100, Math.max(0, Math.round(((xp - rango.minXp) / span) * 100)))
    xpParaSiguiente = Math.max(0, siguienteRango.minXp - xp)
  }

  const tieneCapAlimento = capacidades.some((c) => c.includes('aliment'))
  const tieneCapMayor = capacidades.some((c) => c.includes('mayor') || c.includes('visita'))
  const tieneCapOficio = capacidades.some(
    (c) => c.includes('oficio') || c.includes('transporte') || c.includes('vehículo')
  )
  const tieneCapEmergencia = capacidades.some((c) => c.includes('emergen'))

  const progComida = comidasPub > 0 ? comidasPub : tieneCapAlimento ? 1 : 0
  const progMayor = matchesCuidado > 0 ? matchesCuidado : tieneCapMayor ? 1 : 0
  const progOficio = trabajosPub > 0 ? trabajosPub : tieneCapOficio ? 1 : 0
  const progEscudo =
    confirmacionesEmg + marcasASalvo > 0
      ? confirmacionesEmg + marcasASalvo
      : tieneCapEmergencia
        ? 1
        : 0
  const estrellaOk = rating >= 4.8 && ayudas >= 10

  const medallas = [
    {
      id: 'primer_paso',
      nombre: 'Primer Paso',
      descripcion: 'Perfil comunitario verificado en BarrioVivo AI.',
      requisito: 'Crear cuenta vecinal',
      desbloqueada: true,
      progreso_actual: 1,
      progreso_meta: 1,
      ...MEDALLA_META.primer_paso,
    },
    {
      id: 'chef_solidario',
      nombre: 'Chef Solidario',
      descripcion: 'Comparte o rescata alimentos en Mesa Compartida.',
      requisito: 'Publicar 1 alimento o activar oferta',
      desbloqueada: progComida >= 1,
      progreso_actual: Math.min(progComida, 1),
      progreso_meta: 1,
      ...MEDALLA_META.chef_solidario,
    },
    {
      id: 'corazon_mayor',
      nombre: 'Corazón Mayor',
      descripcion: 'Acompaña o apoya a adultos mayores del barrio.',
      requisito: '1 acción en Cuidado Mayor',
      desbloqueada: progMayor >= 1,
      progreso_actual: Math.min(progMayor, 1),
      progreso_meta: 1,
      ...MEDALLA_META.corazon_mayor,
    },
    {
      id: 'maestro_oficios',
      nombre: 'Maestro de Oficios',
      descripcion: 'Impulsa oficios, vehículo o micro-trabajos vecinales.',
      requisito: 'Publicar 1 trabajo u ofrecer oficios',
      desbloqueada: progOficio >= 1,
      progreso_actual: Math.min(progOficio, 1),
      progreso_meta: 1,
      ...MEDALLA_META.maestro_oficios,
    },
    {
      id: 'escudo_barrio',
      nombre: 'Escudo del Barrio',
      descripcion: 'Cuida la seguridad vecinal en alertas o terreno ≤ 2 m.',
      requisito: 'Apoyar en 1 alerta vecinal',
      desbloqueada: progEscudo >= 1,
      progreso_actual: Math.min(progEscudo, 1),
      progreso_meta: 1,
      ...MEDALLA_META.escudo_barrio,
    },
    {
      id: 'estrella_barrio',
      nombre: 'Estrella 5★',
      descripcion: 'Excelencia sostenida con calificación ≥ 4.8 y 10+ ayudas.',
      requisito: '10 ayudas y ★ ≥ 4.8',
      desbloqueada: estrellaOk,
      progreso_actual: Math.min(ayudas, 10),
      progreso_meta: 10,
      ...MEDALLA_META.estrella_barrio,
    },
  ]

  return {
    xp,
    rango,
    siguiente_rango: siguienteRango,
    xp_para_siguiente: xpParaSiguiente,
    progreso_pct: progresoPct,
    medallas_desbloqueadas: medallas.filter((m) => m.desbloqueada).length,
    total_medallas: medallas.length,
    medallas,
  }
}

/**
 * Compatibilidad: retorna chips compactos de insignias desbloqueadas.
 */
export function calcularInsigniasConfianza(usuario, resumen = null, comunidad = null) {
  const prog = calcularProgresoVecino(usuario, { resumen, comunidad })
  if (!prog) return []
  return prog.medallas
    .filter((m) => m.desbloqueada)
    .map((m) => ({
      id: m.id,
      label: `${m.emoji} ${m.nombre}`,
      style: m.accent,
    }))
}
