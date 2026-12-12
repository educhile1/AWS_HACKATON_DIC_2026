export const ESCENARIOS_DEMO = [
  {
    id: 'lluvia-fria',
    titulo: 'Tarde lluviosa y fría',
    subtitulo: 'Dispara Cuidado Mayor + reparación preventiva',
    badge: 'Escenario 1',
    accent: 'rose',
    contexto: {
      temperatura: 9,
      lluvia: 1,
      hora_del_dia: 17,
      dia_semana: 2,
      dias_sin_contacto_mayor: 5,
      cierre_comercio_proximo: 0,
      solicitudes_abiertas: 5,
    },
  },
  {
    id: 'cierre-comercios',
    titulo: '19:30 hrs - Cierre de comercios',
    subtitulo: 'Dispara Mesa Compartida (panadería y verdulería)',
    badge: 'Escenario 2',
    accent: 'emerald',
    contexto: {
      temperatura: 19,
      lluvia: 0,
      hora_del_dia: 19,
      dia_semana: 3,
      dias_sin_contacto_mayor: 1,
      cierre_comercio_proximo: 1,
      solicitudes_abiertas: 4,
    },
  },
  {
    id: 'fin-de-semana',
    titulo: 'Fin de semana escolar y hogar',
    subtitulo: 'Dispara Manos del Barrio (tutorías y herramientas)',
    badge: 'Escenario 3',
    accent: 'amber',
    contexto: {
      temperatura: 22,
      lluvia: 0,
      hora_del_dia: 11,
      dia_semana: 5,
      dias_sin_contacto_mayor: 1,
      cierre_comercio_proximo: 0,
      solicitudes_abiertas: 6,
    },
  },
]

export const EJEMPLOS_PEDIDO_LIBRE = [
  'Mi abuela necesita ayuda con una llave que gotea y no puede ir a la farmacia',
  'En la panadería nos sobraron 12 kilos de marraquetas antes del cierre',
  'Necesitamos tutoría de matemáticas para mi hijo y préstamo de taladro este sábado',
]

export const DIAS_SEMANA = [
  { value: 0, label: 'Lunes' },
  { value: 1, label: 'Martes' },
  { value: 2, label: 'Miércoles' },
  { value: 3, label: 'Jueves' },
  { value: 4, label: 'Viernes' },
  { value: 5, label: 'Sábado' },
  { value: 6, label: 'Domingo' },
]
