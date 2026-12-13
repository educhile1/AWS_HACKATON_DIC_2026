-- NexoVecinal AI — Esquema Relacional Normalizado
-- Compatible con SQLite 3 (local) y Amazon RDS / Aurora PostgreSQL (AWS).
-- Ordenado topológicamente para respetar todas las claves foráneas (FOREIGN KEY).

CREATE TABLE IF NOT EXISTS barrios (
    id TEXT PRIMARY KEY,
    nombre TEXT NOT NULL,
    comuna TEXT DEFAULT '',
    ciudad TEXT DEFAULT '',
    centro_lat DOUBLE PRECISION NOT NULL,
    centro_lng DOUBLE PRECISION NOT NULL
);

CREATE TABLE IF NOT EXISTS usuarios (
    id TEXT PRIMARY KEY,
    barrio_id TEXT REFERENCES barrios(id) ON DELETE SET NULL,
    nombre TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    pin_hash TEXT NOT NULL,
    es_demo INTEGER NOT NULL DEFAULT 0,
    rol_demo TEXT,
    descripcion TEXT DEFAULT '',
    direccion_ref TEXT DEFAULT '',
    lat DOUBLE PRECISION NOT NULL,
    lng DOUBLE PRECISION NOT NULL,
    necesidades_json TEXT NOT NULL DEFAULT '[]',
    capacidades_json TEXT NOT NULL DEFAULT '[]',
    preferencias_notificaciones_json TEXT NOT NULL DEFAULT '{"alimentos":true,"trabajos":true,"cuidado_mayor":true,"manos_barrio":true,"emergencias":true,"radio_aviso_metros":1000}',
    rating DOUBLE PRECISION NOT NULL DEFAULT 5.0,
    total_calificaciones INTEGER NOT NULL DEFAULT 0,
    ayudas_completadas INTEGER NOT NULL DEFAULT 0,
    avatar_color TEXT DEFAULT '#0f172a',
    creado_en TEXT
);

CREATE TABLE IF NOT EXISTS voluntarios (
    id TEXT PRIMARY KEY,
    usuario_id TEXT REFERENCES usuarios(id) ON DELETE SET NULL,
    nombre TEXT NOT NULL,
    edad INTEGER,
    rol TEXT DEFAULT '',
    habilidades_json TEXT NOT NULL DEFAULT '[]',
    disponibilidad TEXT DEFAULT '',
    disponible INTEGER NOT NULL DEFAULT 1,
    distancia_metros INTEGER NOT NULL DEFAULT 0,
    lat DOUBLE PRECISION NOT NULL,
    lng DOUBLE PRECISION NOT NULL,
    recursos_json TEXT NOT NULL DEFAULT '[]',
    telefono TEXT DEFAULT '',
    sector TEXT DEFAULT '',
    calificacion DOUBLE PRECISION NOT NULL DEFAULT 5.0,
    acciones_completadas INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS adultos_mayores (
    id TEXT PRIMARY KEY,
    usuario_id TEXT REFERENCES usuarios(id) ON DELETE SET NULL,
    nombre TEXT NOT NULL,
    edad INTEGER,
    condicion_movilidad TEXT DEFAULT '',
    condicion_salud TEXT DEFAULT '',
    ultimo_contacto TEXT DEFAULT '',
    dias_sin_contacto INTEGER NOT NULL DEFAULT 0,
    direccion_ref TEXT DEFAULT '',
    lat DOUBLE PRECISION NOT NULL,
    lng DOUBLE PRECISION NOT NULL,
    preferencia_contacto TEXT DEFAULT '',
    necesidad_habitual TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS comercios (
    id TEXT PRIMARY KEY,
    barrio_id TEXT REFERENCES barrios(id) ON DELETE SET NULL,
    propietario_usuario_id TEXT REFERENCES usuarios(id) ON DELETE SET NULL,
    nombre TEXT NOT NULL,
    rubro TEXT DEFAULT '',
    encargado TEXT DEFAULT '',
    horario_cierre TEXT DEFAULT '',
    distancia_metros INTEGER NOT NULL DEFAULT 0,
    lat DOUBLE PRECISION NOT NULL,
    lng DOUBLE PRECISION NOT NULL,
    excedente_habitual TEXT DEFAULT '',
    direccion_ref TEXT DEFAULT '',
    destino_sugerido TEXT DEFAULT '',
    telefono TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS ofertas_alimentos (
    id TEXT PRIMARY KEY,
    ofertante_id TEXT REFERENCES usuarios(id) ON DELETE SET NULL,
    comercio_id TEXT REFERENCES comercios(id) ON DELETE SET NULL,
    titulo TEXT NOT NULL,
    descripcion TEXT DEFAULT '',
    cantidad_raciones INTEGER NOT NULL DEFAULT 1,
    raciones_disponibles INTEGER NOT NULL DEFAULT 1,
    modalidad TEXT NOT NULL DEFAULT 'gratis',
    precio_simbolico INTEGER NOT NULL DEFAULT 0,
    estado_alimento TEXT NOT NULL DEFAULT 'lista_para_servir',
    imagen_url TEXT DEFAULT '',
    moderacion_estado TEXT NOT NULL DEFAULT 'aprobada_local',
    ofertante_nombre TEXT DEFAULT '',
    ofertante_rating DOUBLE PRECISION NOT NULL DEFAULT 5.0,
    direccion_ref TEXT DEFAULT '',
    lat DOUBLE PRECISION NOT NULL,
    lng DOUBLE PRECISION NOT NULL,
    disponible_hasta TEXT DEFAULT '',
    estado TEXT NOT NULL DEFAULT 'disponible',
    creada_en TEXT
);

CREATE TABLE IF NOT EXISTS solicitudes (
    id TEXT PRIMARY KEY,
    solicitante_usuario_id TEXT REFERENCES usuarios(id) ON DELETE SET NULL,
    pilar TEXT NOT NULL,
    solicitante TEXT NOT NULL,
    descripcion TEXT NOT NULL,
    urgencia TEXT NOT NULL DEFAULT 'media',
    estado TEXT NOT NULL DEFAULT 'abierta',
    direccion_ref TEXT DEFAULT '',
    lat DOUBLE PRECISION NOT NULL,
    lng DOUBLE PRECISION NOT NULL,
    creada_en TEXT,
    aceptada_en TEXT,
    coordinada_en TEXT
);

CREATE TABLE IF NOT EXISTS ofertas_trabajo (
    id TEXT PRIMARY KEY,
    publicado_por_id TEXT REFERENCES usuarios(id) ON DELETE SET NULL,
    publicado_por_nombre TEXT NOT NULL,
    publicado_por_rating DOUBLE PRECISION NOT NULL DEFAULT 5.0,
    titulo TEXT NOT NULL,
    descripcion TEXT DEFAULT '',
    categoria TEXT NOT NULL DEFAULT 'hogar_mantencion',
    pago_estimado INTEGER NOT NULL DEFAULT 0,
    modalidad_pago TEXT NOT NULL DEFAULT 'monto_fijo',
    requiere_historial_verificado INTEGER NOT NULL DEFAULT 0,
    direccion_ref TEXT DEFAULT '',
    lat DOUBLE PRECISION NOT NULL,
    lng DOUBLE PRECISION NOT NULL,
    estado TEXT NOT NULL DEFAULT 'abierta',
    creada_en TEXT
);

CREATE TABLE IF NOT EXISTS matches (
    id TEXT PRIMARY KEY,
    accion_id TEXT,
    solicitud_id TEXT REFERENCES solicitudes(id) ON DELETE SET NULL,
    alimento_id TEXT REFERENCES ofertas_alimentos(id) ON DELETE SET NULL,
    trabajo_id TEXT REFERENCES ofertas_trabajo(id) ON DELETE SET NULL,
    solicitante_id TEXT REFERENCES usuarios(id) ON DELETE SET NULL,
    voluntario_usuario_id TEXT REFERENCES usuarios(id) ON DELETE SET NULL,
    voluntario_perfil_id TEXT REFERENCES voluntarios(id) ON DELETE SET NULL,
    voluntario_id_raw TEXT,
    pilar TEXT NOT NULL,
    titulo TEXT NOT NULL,
    voluntario_nombre TEXT DEFAULT '',
    voluntario_telefono TEXT DEFAULT '',
    destinatario TEXT DEFAULT '',
    direccion_ref TEXT DEFAULT '',
    distancia_metros INTEGER NOT NULL DEFAULT 0,
    mensaje_propuesto TEXT DEFAULT '',
    lat_origen DOUBLE PRECISION,
    lng_origen DOUBLE PRECISION,
    lat_destino DOUBLE PRECISION,
    lng_destino DOUBLE PRECISION,
    voluntarios_rechazados_json TEXT NOT NULL DEFAULT '[]',
    roles_calificados_json TEXT NOT NULL DEFAULT '[]',
    estado TEXT NOT NULL DEFAULT 'pendiente_aceptacion',
    motivo_rechazo TEXT,
    creado_en TEXT,
    respondido_en TEXT,
    finalizado_en TEXT
);

CREATE TABLE IF NOT EXISTS calificaciones (
    id TEXT PRIMARY KEY,
    match_id TEXT REFERENCES matches(id) ON DELETE SET NULL,
    evaluador_id TEXT REFERENCES usuarios(id) ON DELETE SET NULL,
    evaluado_id TEXT REFERENCES usuarios(id) ON DELETE SET NULL,
    evaluado_id_raw TEXT,
    rol_evaluador TEXT NOT NULL,
    evaluador_nombre TEXT DEFAULT '',
    evaluado_nombre TEXT DEFAULT '',
    estrellas INTEGER NOT NULL,
    comentario TEXT DEFAULT '',
    creada_en TEXT
);

CREATE TABLE IF NOT EXISTS emergencias (
    id TEXT PRIMARY KEY,
    reportado_por_usuario_id TEXT REFERENCES usuarios(id) ON DELETE SET NULL,
    tipo TEXT NOT NULL,
    etiqueta TEXT NOT NULL,
    titulo TEXT NOT NULL,
    descripcion TEXT DEFAULT '',
    reportado_por TEXT DEFAULT '',
    direccion_ref TEXT DEFAULT '',
    lat DOUBLE PRECISION NOT NULL,
    lng DOUBLE PRECISION NOT NULL,
    difusion TEXT NOT NULL DEFAULT 'general',
    requiere_aceptacion INTEGER NOT NULL DEFAULT 0,
    protocolo_json TEXT,
    adultos_mayores_en_zona_json TEXT NOT NULL DEFAULT '[]',
    vecinos_a_salvo_json TEXT NOT NULL DEFAULT '[]',
    estado TEXT NOT NULL DEFAULT 'activa',
    creada_en TEXT,
    resuelta_en TEXT
);

CREATE TABLE IF NOT EXISTS notificaciones (
    id TEXT PRIMARY KEY,
    usuario_id TEXT REFERENCES usuarios(id) ON DELETE CASCADE,
    usuario_nombre TEXT DEFAULT '',
    alimento_id TEXT REFERENCES ofertas_alimentos(id) ON DELETE SET NULL,
    emergencia_id TEXT REFERENCES emergencias(id) ON DELETE SET NULL,
    tipo TEXT DEFAULT 'alerta',
    prioridad TEXT DEFAULT 'media',
    titulo TEXT NOT NULL,
    mensaje TEXT NOT NULL,
    distancia_metros INTEGER,
    minutos_caminando INTEGER,
    leida INTEGER NOT NULL DEFAULT 0,
    creada_en TEXT
);

CREATE TABLE IF NOT EXISTS acciones_coordinadas (
    id TEXT PRIMARY KEY,
    accion_id TEXT,
    match_id TEXT REFERENCES matches(id) ON DELETE SET NULL,
    solicitud_id TEXT REFERENCES solicitudes(id) ON DELETE SET NULL,
    voluntario_perfil_id TEXT REFERENCES voluntarios(id) ON DELETE SET NULL,
    voluntario_id_raw TEXT,
    pilar TEXT NOT NULL,
    titulo TEXT NOT NULL,
    voluntario_nombre TEXT DEFAULT '',
    destinatario TEXT DEFAULT '',
    mensaje_enviado TEXT DEFAULT '',
    canal TEXT DEFAULT 'WhatsApp',
    estado TEXT NOT NULL DEFAULT 'coordinada',
    coordinada_en TEXT
);

CREATE INDEX IF NOT EXISTS idx_usuarios_email ON usuarios(email);
CREATE INDEX IF NOT EXISTS idx_ofertas_estado ON ofertas_alimentos(estado);
CREATE INDEX IF NOT EXISTS idx_matches_estado ON matches(estado);
CREATE INDEX IF NOT EXISTS idx_emergencias_estado ON emergencias(estado);
CREATE INDEX IF NOT EXISTS idx_trabajos_estado ON ofertas_trabajo(estado);
CREATE INDEX IF NOT EXISTS idx_notificaciones_usuario ON notificaciones(usuario_id);

CREATE TABLE IF NOT EXISTS mensajes_match (
    id TEXT PRIMARY KEY,
    match_id TEXT NOT NULL REFERENCES matches(id) ON DELETE CASCADE,
    remitente_id TEXT REFERENCES usuarios(id) ON DELETE SET NULL,
    remitente_nombre TEXT NOT NULL,
    rol_remitente TEXT NOT NULL DEFAULT 'vecino',
    texto TEXT NOT NULL,
    creado_en TEXT
);

CREATE TABLE IF NOT EXISTS emergencia_confirmaciones (
    id TEXT PRIMARY KEY,
    emergencia_id TEXT NOT NULL REFERENCES emergencias(id) ON DELETE CASCADE,
    usuario_id TEXT REFERENCES usuarios(id) ON DELETE SET NULL,
    usuario_nombre TEXT NOT NULL,
    lat DOUBLE PRECISION NOT NULL,
    lng DOUBLE PRECISION NOT NULL,
    distancia_metros DOUBLE PRECISION NOT NULL,
    creada_en TEXT
);

CREATE INDEX IF NOT EXISTS idx_mensajes_match_id ON mensajes_match(match_id);
CREATE INDEX IF NOT EXISTS idx_emg_conf_emergencia ON emergencia_confirmaciones(emergencia_id);
