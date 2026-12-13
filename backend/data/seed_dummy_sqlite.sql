-- =============================================================================
-- NexoVecinal AI — Script SQL Dummy Dinámico para SQLite 3 (Local)
-- =============================================================================
-- Equivalente directo de `CALL sp_poblar_demo_nexovecinal('America/Santiago', TRUE);`
-- usando expresiones de fecha/hora en vivo de SQLite (`datetime('now','localtime',...)`)
-- con tope seguro a las 23:58 para que las ofertas activas NUNCA venzan por cruce de medianoche.
--
-- Ejecución recomendada:
--   .\backend\.venv\Scripts\python.exe backend\scripts\seed_dummy_db.py
-- O directamente con sqlite3 CLI:
--   sqlite3 backend/data/nexovecinal.db < backend/data/schema_aws.sql
--   sqlite3 backend/data/nexovecinal.db < backend/data/seed_dummy_sqlite.sql
-- =============================================================================

PRAGMA foreign_keys = ON;

BEGIN TRANSACTION;

-- 1. Limpieza en orden topológico (respetando claves foráneas)
DELETE FROM emergencia_confirmaciones;
DELETE FROM mensajes_match;
DELETE FROM acciones_coordinadas;
DELETE FROM notificaciones;
DELETE FROM calificaciones;
DELETE FROM matches;
DELETE FROM ofertas_trabajo;
DELETE FROM ofertas_alimentos;
DELETE FROM emergencias;
DELETE FROM solicitudes;
DELETE FROM comercios;
DELETE FROM adultos_mayores;
DELETE FROM voluntarios;
DELETE FROM usuarios;
DELETE FROM barrios;

-- Tabla temporal de parámetros horarios calculados al instante de ejecución
DROP TABLE IF EXISTS _demo_reloj;
CREATE TEMP TABLE _demo_reloj (
    ahora_iso      TEXT NOT NULL,
    hora_int       INTEGER NOT NULL,
    mins_actual    INTEGER NOT NULL,
    franja         TEXT NOT NULL,
    lim_55         TEXT NOT NULL,
    lim_90         TEXT NOT NULL,
    lim_120        TEXT NOT NULL,
    lim_150        TEXT NOT NULL,
    lim_vencida    TEXT NOT NULL
);

INSERT INTO _demo_reloj (
    ahora_iso, hora_int, mins_actual, franja, lim_55, lim_90, lim_120, lim_150, lim_vencida
)
WITH base AS (
    SELECT
        strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime') AS ahora_iso,
        CAST(strftime('%H', 'now', 'localtime') AS INTEGER) AS h,
        CAST(strftime('%M', 'now', 'localtime') AS INTEGER) AS m
),
calc AS (
    SELECT
        ahora_iso,
        h,
        (h * 60 + m) AS mins,
        CASE
            WHEN h >= 6 AND h < 12 THEN 'manana'
            WHEN h >= 12 AND h < 19 THEN 'tarde'
            ELSE 'noche'
        END AS franja,
        MIN(1438, MAX(5, (h * 60 + m) + 55))  AS m55,
        MIN(1438, MAX(5, (h * 60 + m) + 90))  AS m90,
        MIN(1438, MAX(5, (h * 60 + m) + 120)) AS m120,
        MIN(1438, MAX(5, (h * 60 + m) + 150)) AS m150,
        MIN(1438, MAX(5, (h * 60 + m) - 45))  AS m_old
    FROM base
)
SELECT
    ahora_iso,
    h,
    mins,
    franja,
    printf('%02d:%02d', m55 / 60,   m55 % 60),
    printf('%02d:%02d', m90 / 60,   m90 % 60),
    printf('%02d:%02d', m120 / 60,  m120 % 60),
    printf('%02d:%02d', m150 / 60,  m150 % 60),
    printf('%02d:%02d', m_old / 60, m_old % 60)
FROM calc;

-- 2. Barrio principal
INSERT INTO barrios (id, nombre, comuna, ciudad, centro_lat, centro_lng)
VALUES ('barrio-01', 'Villa Esperanza Norte', 'Providencia / Barrio Italia Sur', 'Santiago', -33.4465, -70.6258);

-- 3. 8 Vecinos (PIN demo universal: 1234)
INSERT INTO usuarios (
    id, barrio_id, nombre, email, pin_hash, es_demo, rol_demo, descripcion,
    direccion_ref, lat, lng, necesidades_json, capacidades_json,
    rating, total_calificaciones, ayudas_completadas, avatar_color, creado_en
) VALUES
('usr-01', 'barrio-01', 'Sra. Rosa Morales', 'rosa.morales@barrio.cl',
 '29300f79df0b139840caaeb03fa555197b35a92ea8149e2618150fb3b2571f7b',
 1, 'Adulta Mayor · Receptora',
 'Adulta mayor de 81 años. Vivo en Pasaje Los Aromos y agradezco apoyo con compras y almuerzos en días fríos.',
 'Pasaje Los Aromos #42', -33.4458, -70.6244,
 '["Alimentación", "Acompañamiento / Cuidado mayor"]', '[]',
 5.0, 8, 8, '#e11d48', strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-45 days')),

('usr-02', 'barrio-01', 'Carlos Riquelme', 'carlos.cocina@barrio.cl',
 '29300f79df0b139840caaeb03fa555197b35a92ea8149e2618150fb3b2571f7b',
 1, 'Vecino Voluntario · Cocinero y Apoyo',
 'Vecino apasionado por la cocina casera. Siempre preparo porciones extra para compartir en el barrio.',
 'Avenida Italia #1310', -33.4474, -70.6253,
 '["Préstamo de artículos o tutorías"]', '["Compartir / ofrecer alimentos", "Apoyo en emergencias"]',
 4.9, 14, 14, '#059669', strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-40 days')),

('usr-03', 'barrio-01', 'Doña Carmen Silva', 'huerto.carmen@barrio.cl',
 '29300f79df0b139840caaeb03fa555197b35a92ea8149e2618150fb3b2571f7b',
 0, 'Comercio Local · Verdulería',
 'Dueña de Verdulería El Huerto. Comparto canastas de verduras e insumos frescos antes del cierre.',
 'Calle Las Acacias #95', -33.4449, -70.6237,
 '["Reparaciones / Oficios del hogar"]', '["Compartir / ofrecer alimentos"]',
 4.8, 19, 19, '#16a34a', strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-38 days')),

('usr-04', 'barrio-01', 'Matías Fuentes', 'matias.oficios@barrio.cl',
 '29300f79df0b139840caaeb03fa555197b35a92ea8149e2618150fb3b2571f7b',
 0, 'Voluntario · Oficios y Vehículo',
 'Técnico gasfíter y eléctrico con furgón utilitario. Ayudo con fugas, electricidad y traslados.',
 'Calle Las Acacias #118', -33.4483, -70.6242,
 '["Alimentación"]', '["Transporte / Vehículo", "Oficios técnicos", "Apoyo en emergencias"]',
 4.9, 19, 19, '#d97706', strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-32 days')),

('usr-05', 'barrio-01', 'Camila Rojas', 'camila.salud@barrio.cl',
 '29300f79df0b139840caaeb03fa555197b35a92ea8149e2618150fb3b2571f7b',
 0, 'Voluntaria · Enfermera Comunitaria',
 'Enfermera comunitaria. Apoyo a adultos mayores con control de presión, compras y emergencias.',
 'Pasaje Los Aromos #18', -33.4452, -70.6249,
 '["Reparaciones / Oficios del hogar"]', '["Visitas y compras para mayores", "Apoyo en emergencias"]',
 5.0, 14, 14, '#2563eb', strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-28 days')),

('usr-06', 'barrio-01', 'Sofía Herrera', 'sofia.profe@barrio.cl',
 '29300f79df0b139840caaeb03fa555197b35a92ea8149e2618150fb3b2571f7b',
 0, 'Voluntaria · Tutorías Escolares',
 'Profesora de matemáticas y alfabetización digital para escolares y adultos mayores del sector.',
 'Calle Santa Isabel #410', -33.4437, -70.6275,
 '["Alimentación"]', '["Visitas y compras para mayores", "Oficios técnicos"]',
 4.9, 11, 11, '#7c3aed', strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-22 days')),

('usr-07', 'barrio-01', 'Don Ernesto Tapia', 'ernesto.panaderia@barrio.cl',
 '29300f79df0b139840caaeb03fa555197b35a92ea8149e2618150fb3b2571f7b',
 0, 'Comercio Local · Panadería',
 'Panadero artesanal en La Espiga Dorada. Rescatamos pan del día y queques para familias cercanas.',
 'Avenida Central #150', -33.4476, -70.6251,
 '[]', '["Compartir / ofrecer alimentos"]',
 4.8, 16, 16, '#b45309', strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-20 days')),

('usr-08', 'barrio-01', 'Javier Muñoz', 'javier.vecino@barrio.cl',
 '29300f79df0b139840caaeb03fa555197b35a92ea8149e2618150fb3b2571f7b',
 0, 'Vecino · Apoyo General y Mandados',
 'Estudiante universitario con tiempo disponible en tardes y fines de semana para mandados y jardinería.',
 'Pasaje El Roble #58', -33.4461, -70.6279,
 '["Préstamo de artículos o tutorías"]', '["Transporte / Vehículo", "Apoyo en emergencias"]',
 4.7, 6, 6, '#0284c7', strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-14 days'));

-- 4. 6 Voluntarios
INSERT INTO voluntarios (
    id, usuario_id, nombre, edad, rol, habilidades_json, disponibilidad,
    disponible, distancia_metros, lat, lng, recursos_json, telefono,
    sector, calificacion, acciones_completadas
) VALUES
('vol-01', 'usr-05', 'Camila Rojas', 32, 'Enfermera comunitaria',
 '["enfermeria", "acompanamiento", "compras", "farmacia", "control_presion"]',
 'Tardes y emergencias vecinales', 1, 167, -33.4452, -70.6249,
 '["botiquin", "tensiometro", "bicicleta_carga"]', '+56 9 8412 3301', 'Pasaje Los Aromos', 5.0, 14),
('vol-02', 'usr-04', 'Matías Fuentes', 41, 'Técnico gasfíter y eléctrico',
 '["gasfiteria", "electricidad", "reparaciones_hogar", "sellado_techumbres"]',
 'Tardes después de las 17:00 y fines de semana', 1, 249, -33.4483, -70.6242,
 '["caja_herramientas_completa", "llave_inglesa", "taladro_inalambrico", "escalera_plegable"]',
 '+56 9 7654 2190', 'Calle Las Acacias', 4.9, 19),
('vol-03', 'usr-06', 'Sofía Herrera', 26, 'Profesora de matemáticas y apoyo escolar',
 '["tutoria_escolar", "matematicas", "lectura", "apoyo_digital", "acompanamiento"]',
 'Sábados, domingos y tardes de semana', 1, 349, -33.4437, -70.6275,
 '["notebook", "guias_escolares", "impresora"]', '+56 9 6123 8840', 'Calle Santa Isabel', 4.9, 11),
('vol-04', 'usr-02', 'Carlos Riquelme', 54, 'Conductor y logística alimentaria',
 '["transporte", "rescate_alimentos", "compras", "reparto_solidario"]',
 'Todos los días desde las 18:30 hasta las 22:30', 1, 110, -33.4474, -70.6253,
 '["vehiculo_furgon", "cajas_termicas", "bolsas_reutilizables"]', '+56 9 9301 5512', 'Avenida Italia', 4.9, 27),
('vol-05', 'usr-08', 'Javier Muñoz', 24, 'Apoyo en mandados y jardinería',
 '["compras", "mandados", "jardineria", "limpieza_canaletas", "acompanamiento"]',
 'Tardes y fines de semana', 1, 200, -33.4461, -70.6279,
 '["bicicleta", "herramientas_jardin", "carro_feria"]', '+56 9 5234 1198', 'Pasaje El Roble', 4.7, 6),
('vol-06', NULL, 'Diego Paredes', 36, 'Carpintero y préstamo de artículos médicos',
 '["carpinteria", "prestamo_herramientas", "articulos_medicos", "reparaciones_hogar"]',
 'Lunes a domingo con aviso de 1 hora', 1, 395, -33.4496, -70.6271,
 '["silla_ruedas_prestamo", "muletas", "sierra_electrica", "escalera"]', '+56 9 7781 4402', 'Avenida Central', 4.8, 12);

-- 5. 4 Adultos mayores (fechas de último contacto relativas al día actual)
INSERT INTO adultos_mayores (
    id, usuario_id, nombre, edad, condicion_movilidad, condicion_salud,
    ultimo_contacto, dias_sin_contacto, direccion_ref, lat, lng,
    preferencia_contacto, necesidad_habitual
) VALUES
('am-01', 'usr-01', 'Sra. Rosa Morales', 81, 'Movilidad reducida con bastón',
 'Hipertensión controlada (medicamentos diarios)',
 date('now', 'localtime', '-4 days'), 4,
 'Pasaje Los Aromos #42', -33.4458, -70.6244,
 'Audio de voz claro o letra grande', 'Compras de farmacia y cena tibia en días fríos'),
('am-02', NULL, 'Don Héctor Valdés', 78, 'Camina distancias cortas',
 'Control de diabetes tipo 2',
 date('now', 'localtime', '-5 days'), 5,
 'Calle Las Acacias #64', -33.4478, -70.6269,
 'Llamada telefónica por la tarde', 'Acompañamiento al consultorio y revisión de calefactor'),
('am-03', NULL, 'Sra. Marta Alarcón', 84, 'Usa andador en interiores',
 'Artritis severa (evitar frío y humedad)',
 date('now', 'localtime', '-6 days'), 6,
 'Pasaje El Roble #15', -33.4446, -70.6268,
 'Visita breve en puerta', 'Retiro de medicamentos y revisión preventiva si llueve'),
('am-04', NULL, 'Don Luis Contreras', 76, 'Autónomo con precaución en escaleras',
 'Visión disminuida (requiere letra grande)',
 date('now', 'localtime', '-2 days'), 2,
 'Avenida Central #205', -33.4488, -70.6255,
 'Mensaje de voz por WhatsApp', 'Ayuda con trámites digitales y compras de almacén');

-- 6. 3 Comercios locales
INSERT INTO comercios (
    id, barrio_id, propietario_usuario_id, nombre, rubro, encargado,
    horario_cierre, distancia_metros, lat, lng, excedente_habitual,
    direccion_ref, destino_sugerido, telefono
) VALUES
('com-01', 'barrio-01', 'usr-07', 'Panadería La Espiga Dorada', 'Panadería artesanal',
 'Don Ernesto Tapia', '20:30', 138, -33.4476, -70.6251,
 '14 kg de marraquetas, hallullas y queques del día',
 'Avenida Central #150', 'Comedor Solidario Villa Esperanza (6 familias)', '+56 9 4410 2233'),
('com-02', 'barrio-01', 'usr-03', 'Verdulería El Huerto de Doña Carmen', 'Frutas y verduras',
 'Doña Carmen Silva', '20:15', 264, -33.4449, -70.6237,
 '3 cajones de tomates, zapallos, manzanas y hojas verdes maduras',
 'Calle Las Acacias #95', 'Olla Comunitaria Pasaje El Roble y hogares con adultos mayores', '+56 9 5588 1094'),
('com-03', 'barrio-01', NULL, 'Almacén Don Pepe', 'Abarrotes y lácteos',
 'José ''Pepe'' Navarro', '21:30', 438, -33.4494, -70.6290,
 'Yogures, leche y packs de abarrotes próximos a fecha de consumo preferente',
 'Pasaje Los Aromos #10', 'Familias con niños en etapa escolar y adultos mayores del sector', '+56 9 6732 8890');

-- 7. 5 Ofertas de alimentos dinámicas según hora del día (4 vigentes + 1 expirada de muestra)
INSERT INTO ofertas_alimentos (
    id, ofertante_id, comercio_id, titulo, descripcion,
    cantidad_raciones, raciones_disponibles, modalidad, precio_simbolico,
    estado_alimento, imagen_url, moderacion_estado, ofertante_nombre,
    ofertante_rating, direccion_ref, lat, lng, disponible_hasta, estado, creada_en
)
SELECT
    'alim-01', 'usr-02', NULL,
    CASE franja
        WHEN 'manana' THEN 'Desayuno Tibio: Pan Amasado y Avena Casera'
        WHEN 'tarde'  THEN 'Cazuela Casera de Ave (Almuerzo del Día)'
        ELSE               'Cazuela Casera de Ave (Cena Tibia)'
    END,
    CASE franja
        WHEN 'manana' THEN 'Recién horneado esta mañana con avena tibia y fruta picada. Ideal para adultos mayores del pasaje.'
        WHEN 'tarde'  THEN 'Preparada hoy con zapallo, choclo y cilantro fresco. Porciones tibias listas para retirar o acercar.'
        ELSE               'Recién recalentada con zapallo, choclo y cilantro. Ideal para cena liviana de adultos mayores o familias.'
    END,
    5, 4, 'gratis', 0, 'lista_para_servir', '/uploads/alimentos/almuerzo_casero.svg', 'aprobada_rekognition',
    'Carlos Riquelme', 4.9, 'Avenida Italia #1310', -33.4474, -70.6253,
    'Hoy hasta las ' || lim_90, 'disponible', strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-25 minutes')
FROM _demo_reloj;

INSERT INTO ofertas_alimentos (
    id, ofertante_id, comercio_id, titulo, descripcion,
    cantidad_raciones, raciones_disponibles, modalidad, precio_simbolico,
    estado_alimento, imagen_url, moderacion_estado, ofertante_nombre,
    ofertante_rating, direccion_ref, lat, lng, disponible_hasta, estado, creada_en
)
SELECT
    'alim-02', 'usr-03', 'com-02',
    'Canasta de Verduras y Zapallo Fresco',
    'Bolsa con tomates maduros, lechuga, zanahorias y zapallo listo para cocinar en casa.',
    6, 6, 'bajo_costo', 1000, 'cruda_insumos', '/uploads/alimentos/canasta_verduras.svg', 'aprobada_rekognition',
    'Doña Carmen Silva', 4.8, 'Calle Las Acacias #95', -33.4449, -70.6237,
    'Hoy hasta las ' || lim_120, 'disponible', strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-40 minutes')
FROM _demo_reloj;

INSERT INTO ofertas_alimentos (
    id, ofertante_id, comercio_id, titulo, descripcion,
    cantidad_raciones, raciones_disponibles, modalidad, precio_simbolico,
    estado_alimento, imagen_url, moderacion_estado, ofertante_nombre,
    ofertante_rating, direccion_ref, lat, lng, disponible_hasta, estado, creada_en
)
SELECT
    'alim-03', 'usr-07', 'com-01',
    CASE franja
        WHEN 'manana' THEN 'Pack de Marraquetas Tibias del Primer Horneo'
        WHEN 'tarde'  THEN 'Bolsa de Pan Artesanal y Queque Casero'
        ELSE               'Rescate de Cierre: Pan Artesanal y Empanaditas'
    END,
    'Últimas bolsas recién rescatadas en Panadería La Espiga Dorada para evitar desperdicio.',
    5, 2, 'gratis', 0, 'lista_para_servir', '/uploads/alimentos/almuerzo_casero.svg', 'aprobada_rekognition',
    'Don Ernesto Tapia', 4.8, 'Avenida Central #150', -33.4476, -70.6251,
    'Hoy hasta las ' || lim_55, 'disponible', strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-18 minutes')
FROM _demo_reloj;

INSERT INTO ofertas_alimentos (
    id, ofertante_id, comercio_id, titulo, descripcion,
    cantidad_raciones, raciones_disponibles, modalidad, precio_simbolico,
    estado_alimento, imagen_url, moderacion_estado, ofertante_nombre,
    ofertante_rating, direccion_ref, lat, lng, disponible_hasta, estado, creada_en
)
SELECT
    'alim-04', 'usr-05', NULL,
    CASE franja
        WHEN 'manana' THEN 'Colaciones Saludables (Yogur + Fruta + Pan Integral)'
        WHEN 'tarde'  THEN 'Porotos con Riendas Recién Hechos (Porción Abundante)'
        ELSE               'Crema de Zapallo y Verduras con Crutones Caseros'
    END,
    'Porciones individuales selladas en envase térmico, bajas en sodio y preparadas con higiene.',
    5, 5, 'bajo_costo', 1500, 'lista_para_servir', '/uploads/alimentos/almuerzo_casero.svg', 'aprobada_local',
    'Camila Rojas', 5.0, 'Pasaje Los Aromos #18', -33.4452, -70.6249,
    'Hoy hasta las ' || lim_150, 'disponible', strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-12 minutes')
FROM _demo_reloj;

INSERT INTO ofertas_alimentos (
    id, ofertante_id, comercio_id, titulo, descripcion,
    cantidad_raciones, raciones_disponibles, modalidad, precio_simbolico,
    estado_alimento, imagen_url, moderacion_estado, ofertante_nombre,
    ofertante_rating, direccion_ref, lat, lng, disponible_hasta, estado, creada_en
)
SELECT
    'alim-05', 'usr-03', 'com-02',
    'Fruta Madura para Compota (Turno Anterior)',
    'Oferta de muestra del turno anterior para evidenciar el control automático de vigencia horaria.',
    4, 3, 'gratis', 0, 'cruda_insumos', '/uploads/alimentos/canasta_verduras.svg', 'aprobada_local',
    'Doña Carmen Silva', 4.8, 'Calle Las Acacias #95', -33.4449, -70.6237,
    'Hoy hasta las ' || lim_vencida, 'disponible', strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-3 hours')
FROM _demo_reloj;

-- 8. 5 Micro-trabajos vecinales con pago estimado
INSERT INTO ofertas_trabajo (
    id, publicado_por_id, publicado_por_nombre, publicado_por_rating,
    titulo, descripcion, categoria, pago_estimado, modalidad_pago,
    requiere_historial_verificado, direccion_ref, lat, lng, estado, creada_en
) VALUES
('trab-01', 'usr-01', 'Sra. Rosa Morales', 5.0,
 'Limpieza de canaletas y hojas del patio',
 'Necesito ayuda para despejar canaletas de lluvia y barrer hojas secas del antejardín antes del fin de semana. Tengo escalera y bolsas.',
 'limpieza_canaletas', 15000, 'monto_fijo', 0,
 'Pasaje Los Aromos #42', -33.4458, -70.6244, 'abierta', strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-3 hours')),

('trab-02', 'usr-03', 'Doña Carmen Silva', 4.8,
 'Cuidado de niños por 3 horas (tarde de sábado)',
 'Busco vecina o vecino con buenas referencias del barrio para cuidar a mis dos nietos (6 y 9 años) mientras atiendo la verdulería.',
 'cuidado_ninos', 18000, 'monto_fijo', 1,
 'Calle Las Acacias #95', -33.4449, -70.6237, 'abierta', strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-2 hours')),

('trab-03', 'usr-02', 'Carlos Riquelme', 4.9,
 'Clases particulares de matemáticas 7° básico',
 'Dos sesiones semanales de apoyo en fracciones y geometría para mi sobrino. Puede ser en casa o biblioteca vecinal.',
 'clases_tutorias', 10000, 'por_hora', 0,
 'Avenida Italia #1310', -33.4474, -70.6253, 'abierta', strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-95 minutes')),

('trab-04', 'usr-07', 'Don Ernesto Tapia', 4.8,
 'Poda liviana de cerco y corte de pasto antejardín',
 'Trabajo de 2 horas para emparejar el antejardín de la panadería. Incluye orilladora y bolsas de jardín.',
 'jardineria', 14000, 'monto_fijo', 0,
 'Avenida Central #150', -33.4476, -70.6251, 'abierta', strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-50 minutes')),

('trab-05', 'usr-05', 'Camila Rojas', 5.0,
 'Retiro de insumos de farmacia y feria para adulto mayor',
 'Necesito apoyo puntual para retirar recetas y frutas frescas para Don Luis y entregarlas en Avenida Central.',
 'mandados_hogar', 8000, 'conversable', 0,
 'Pasaje Los Aromos #18', -33.4452, -70.6249, 'abierta', strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-20 minutes'));

-- 9. 4 Solicitudes activas
INSERT INTO solicitudes (
    id, solicitante_usuario_id, pilar, solicitante, descripcion,
    urgencia, estado, direccion_ref, lat, lng, creada_en
) VALUES
('sol-01', 'usr-01', 'Cuidado Mayor', 'Sra. Marta Alarcón',
 'Necesita retiro de medicamentos para la artritis en la farmacia y revisión rápida si baja la temperatura.',
 'alta', 'abierta', 'Pasaje El Roble #15', -33.4446, -70.6268,
 strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-2 hours')),
('sol-02', NULL, 'Mesa Compartida', 'Comedor Solidario Villa Esperanza',
 'Requiere apoyo de vehículo vecinal para trasladar pan y verduras de cierre hacia 6 familias del pasaje.',
 'media', 'abierta', 'Avenida Italia #1320', -33.4479, -70.6248,
 strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-75 minutes')),
('sol-03', NULL, 'Manos del Barrio', 'Familia González (Pasaje Los Aromos)',
 'Llave del lavaplatos con fuga leve y apoyo en matemáticas de 7° básico para el fin de semana.',
 'media', 'abierta', 'Pasaje Los Aromos #74', -33.4454, -70.6285,
 strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-40 minutes')),
('sol-04', 'usr-01', 'Cuidado Mayor', 'Sra. Rosa Morales',
 'Consulta por acompañamiento breve para control de presión y retiro de remedios mañana temprano.',
 'media', 'abierta', 'Pasaje Los Aromos #42', -33.4458, -70.6244,
 strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-15 minutes'));

-- 10. 3 Matches en distintos estados (pendiente, aceptado en curso, finalizado)
INSERT INTO matches (
    id, accion_id, solicitud_id, alimento_id, trabajo_id, solicitante_id,
    voluntario_usuario_id, voluntario_perfil_id, voluntario_id_raw, pilar, titulo,
    voluntario_nombre, voluntario_telefono, destinatario, direccion_ref, distancia_metros,
    mensaje_propuesto, lat_origen, lng_origen, lat_destino, lng_destino,
    voluntarios_rechazados_json, roles_calificados_json, estado, motivo_rechazo,
    creado_en, respondido_en, finalizado_en
)
SELECT
    'match-demo-01', NULL, NULL, 'alim-01', NULL, 'usr-01',
    'usr-02', NULL, 'usr-02', 'Mesa Compartida',
    'Entrega de alimento: ' || (SELECT titulo FROM ofertas_alimentos WHERE id = 'alim-01'),
    'Carlos Riquelme', '', 'Sra. Rosa Morales', 'Pasaje Los Aromos #42', 196,
    'Hola Carlos, te solicito una porción tibia de tu comida compartida. ¡Muchas gracias!',
    -33.4474, -70.6253, -33.4458, -70.6244,
    '[]', '[]', 'pendiente_aceptacion', NULL,
    strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-8 minutes'), NULL, NULL;

INSERT INTO matches (
    id, accion_id, solicitud_id, alimento_id, trabajo_id, solicitante_id,
    voluntario_usuario_id, voluntario_perfil_id, voluntario_id_raw, pilar, titulo,
    voluntario_nombre, voluntario_telefono, destinatario, direccion_ref, distancia_metros,
    mensaje_propuesto, lat_origen, lng_origen, lat_destino, lng_destino,
    voluntarios_rechazados_json, roles_calificados_json, estado, motivo_rechazo,
    creado_en, respondido_en, finalizado_en
) VALUES
('match-demo-02', 'acc-demo-01', 'sol-01', NULL, NULL, 'usr-01',
 'usr-05', 'vol-01', 'usr-05', 'Cuidado Mayor',
 'Acompañamiento y control de presión preventiva',
 'Camila Rojas', '', 'Sra. Rosa Morales', 'Pasaje Los Aromos #42', 82,
 'Hola Sra. Rosa, ya salí con el tensiómetro y paso en 5 minutos por su casa.',
 -33.4452, -70.6249, -33.4458, -70.6244,
 '[]', '[]', 'aceptado', NULL,
 strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-32 minutes'),
 strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-24 minutes'), NULL),

('match-demo-03', 'acc-demo-02', 'sol-03', NULL, NULL, 'usr-03',
 'usr-04', 'vol-02', 'usr-04', 'Manos del Barrio',
 'Revisión y cambio de goma de llave en verdulería',
 'Matías Fuentes', '', 'Doña Carmen Silva', 'Calle Las Acacias #95', 381,
 'Hola Doña Carmen, llevo llave inglesa y repuesto para dejar lista la fuga hoy mismo.',
 -33.4483, -70.6242, -33.4449, -70.6237,
 '[]', '["receptor"]', 'finalizado', NULL,
 strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-27 hours'),
 strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-26 hours'),
 strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-25 hours'));

-- 11. 5 Mensajes de chat interno
INSERT INTO mensajes_match (
    id, match_id, remitente_id, remitente_nombre, rol_remitente, texto, creado_en
) VALUES
('msg-demo-01', 'match-demo-02', 'usr-05', 'Camila Rojas', 'entregador',
 'Hola Sra. Rosa, ya acepté la visita. Voy en camino con el tensiómetro 🚶',
 strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-22 minutes')),
('msg-demo-02', 'match-demo-02', 'usr-01', 'Sra. Rosa Morales', 'receptor',
 '¡Muchas gracias Camila! La espero con la puerta del antejardín abierta 🙏',
 strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-18 minutes')),
('msg-demo-03', 'match-demo-02', 'usr-05', 'Camila Rojas', 'entregador',
 'Ya llegué afuera 📍',
 strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-5 minutes')),
('msg-demo-04', 'match-demo-01', 'usr-01', 'Sra. Rosa Morales', 'receptor',
 'Hola Carlos, avísame cuando puedas pasar o si me lo acerca un vecino.',
 strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-6 minutes')),
('msg-demo-05', 'match-demo-01', 'usr-02', 'Carlos Riquelme', 'entregador',
 '¡Hola Sra. Rosa! En 5 minutos te confirmo y te lo llevo calentito.',
 strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-3 minutes'));

-- 12. 6 Calificaciones históricas
INSERT INTO calificaciones (
    id, match_id, evaluador_id, evaluado_id, evaluado_id_raw,
    rol_evaluador, evaluador_nombre, evaluado_nombre, estrellas, comentario, creada_en
) VALUES
('cal-demo-01', NULL, 'usr-03', 'usr-02', 'usr-02', 'receptor',
 'Doña Carmen Silva', 'Carlos Riquelme', 5,
 'Muy puntual y confiable entregando almuerzos caseros en el barrio.',
 strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-3 days')),
('cal-demo-02', NULL, 'usr-05', 'usr-01', 'usr-01', 'entregador',
 'Camila Rojas', 'Sra. Rosa Morales', 5,
 'Vecina muy amable, excelente comunicación y trato.',
 strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-2 days')),
('cal-demo-03', 'match-demo-03', 'usr-03', 'usr-04', 'usr-04', 'receptor',
 'Doña Carmen Silva', 'Matías Fuentes', 5,
 'Arregló la fuga en 20 minutos y dejó todo limpio. 100% recomendable.',
 strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-1 day')),
('cal-demo-04', NULL, 'usr-01', 'usr-05', 'usr-05', 'receptor',
 'Sra. Rosa Morales', 'Camila Rojas', 5,
 'Muy cariñosa y preocupada por el control de presión y mis remedios.',
 strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-4 days')),
('cal-demo-05', NULL, 'usr-02', 'usr-06', 'usr-06', 'receptor',
 'Carlos Riquelme', 'Sofía Herrera', 5,
 'Excelente paciencia explicando matemáticas de 7° básico.',
 strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-5 days')),
('cal-demo-06', NULL, 'usr-04', 'usr-03', 'usr-03', 'entregador',
 'Matías Fuentes', 'Doña Carmen Silva', 5,
 'Siempre comparte verduras frescas con las familias del pasaje.',
 strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-6 days'));

-- 13. 2 Emergencias comunitarias (1 activa con 1/2 confirmaciones <= 2 m + 2 vecinos a salvo)
INSERT INTO emergencias (
    id, reportado_por_usuario_id, tipo, etiqueta, titulo, descripcion,
    reportado_por, direccion_ref, lat, lng, difusion, requiere_aceptacion,
    protocolo_json, adultos_mayores_en_zona_json, vecinos_a_salvo_json,
    estado, creada_en, resuelta_en
) VALUES
('emg-01', 'usr-08', 'animal_perdido', 'Animal perdido',
 'Perro extraviado cerca de Plaza Vecinal',
 'Perrito mestizo color miel con collar rojo se soltó hace 18 minutos frente a la plaza. Responde al nombre de Toby.',
 'Javier Muñoz', 'Esquina Plaza Vecinal / Av. Italia', -33.4469, -70.6261,
 'general', 0,
 '{"resumen":"Protocolo de búsqueda vecinal activo en 500 m alrededor de Plaza Vecinal. Mantener portones abiertos y avisar en el mapa si se avista.","pasos":["Revisar antejardines y pasajes cercanos sin asustar al animal.","Reportar avistamiento exacto en la app o acercarse al punto."]}',
 '[{"id":"am-01","nombre":"Sra. Rosa Morales","direccion_ref":"Pasaje Los Aromos #42","distancia_metros":201}]',
 '[{"usuario_id":"usr-01","usuario_nombre":"Sra. Rosa Morales","confirmado_en":"' || strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-10 minutes') || '"},{"usuario_id":"usr-02","usuario_nombre":"Carlos Riquelme","confirmado_en":"' || strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-7 minutes') || '"}]',
 'activa', strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-18 minutes'), NULL),

('emg-02', 'usr-04', 'robo', 'Robo / Seguridad',
 'Alerta preventiva resuelta en Pasaje El Roble',
 'Se reportó vehículo sospechoso estacionado con luces apagadas; patrulla municipal confirmó zona segura.',
 'Matías Fuentes', 'Pasaje El Roble #30', -33.4450, -70.6272,
 'general', 0,
 '{"resumen":"Protocolo preventivo de resguardo vecinal finalizado sin incidentes.","pasos":["Mantener iluminación exterior encendida.","Confirmar estado de adultos mayores del pasaje."]}',
 '[]', '[]',
 'resuelta',
 strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-51 hours'),
 strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-50 hours'));

-- 14. 1 Confirmación presencial <= 2 m (queda 1/2 lista para probar el cierre comunitario)
INSERT INTO emergencia_confirmaciones (
    id, emergencia_id, usuario_id, usuario_nombre, lat, lng, distancia_metros, creada_en
) VALUES
('conf-demo-01', 'emg-01', 'usr-04', 'Matías Fuentes', -33.446905, -70.626104, 0.67,
 strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-6 minutes'));

-- 15. 4 Notificaciones inteligentes recientes
INSERT INTO notificaciones (
    id, usuario_id, usuario_nombre, alimento_id, emergencia_id, tipo, prioridad,
    titulo, mensaje, distancia_metros, minutos_caminando, leida, creada_en
)
SELECT
    'notif-demo-01', 'usr-01', 'Sra. Rosa Morales', 'alim-01', NULL, 'alimento', 'alta',
    'Comida tibia gratis a 196 m de ti',
    'Carlos Riquelme compartió ' || (SELECT titulo FROM ofertas_alimentos WHERE id = 'alim-01') || ' disponible hasta las ' || lim_90 || '.',
    196, 3, 0, strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-24 minutes')
FROM _demo_reloj;

INSERT INTO notificaciones (
    id, usuario_id, usuario_nombre, alimento_id, emergencia_id, tipo, prioridad,
    titulo, mensaje, distancia_metros, minutos_caminando, leida, creada_en
)
SELECT
    'notif-demo-02', 'usr-01', 'Sra. Rosa Morales', 'alim-03', NULL, 'alimento', 'alta',
    'Últimas 2 porciones en Panadería La Espiga Dorada',
    'Don Ernesto Tapia compartió ' || (SELECT titulo FROM ofertas_alimentos WHERE id = 'alim-03') || ' a 211 m (~3 min caminando).',
    211, 3, 0, strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-17 minutes')
FROM _demo_reloj;

INSERT INTO notificaciones (
    id, usuario_id, usuario_nombre, alimento_id, emergencia_id, tipo, prioridad,
    titulo, mensaje, distancia_metros, minutos_caminando, leida, creada_en
) VALUES
('notif-demo-03', 'usr-04', 'Matías Fuentes', 'alim-02', NULL, 'alimento', 'media',
 'Canasta de verduras a bajo costo ($1.000)',
 'Doña Carmen Silva publicó canasta fresca en Calle Las Acacias #95.',
 381, 5, 0, strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-38 minutes')),
('notif-demo-04', 'usr-02', 'Carlos Riquelme', NULL, 'emg-01', 'emergencia', 'alta',
 'Alerta general: Perro extraviado cerca de Plaza Vecinal',
 'Javier Muñoz reportó mascota extraviada a 91 m de tu ubicación.',
 91, 2, 1, strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-18 minutes'));

-- 16. 2 Acciones coordinadas históricas
INSERT INTO acciones_coordinadas (
    id, accion_id, match_id, solicitud_id, voluntario_perfil_id, voluntario_id_raw,
    pilar, titulo, voluntario_nombre, destinatario, mensaje_enviado, canal, estado, coordinada_en
) VALUES
('coord-demo-01', 'acc-demo-01', 'match-demo-02', 'sol-01', 'vol-01', 'vol-01',
 'Cuidado Mayor', 'Control de presión preventivo a Sra. Rosa Morales',
 'Camila Rojas', 'Sra. Rosa Morales',
 'Hola Sra. Rosa, Camila pasará hoy por su casa para control preventivo y compras.',
 'Chat interno', 'coordinada', strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-24 minutes')),
('coord-demo-02', 'acc-demo-02', 'match-demo-03', 'sol-03', 'vol-02', 'vol-02',
 'Manos del Barrio', 'Reparación preventiva de llave en Verdulería El Huerto',
 'Matías Fuentes', 'Doña Carmen Silva',
 'Hola Doña Carmen, Matías coordinó visita con herramientas para sellar fuga de agua.',
 'Chat interno', 'coordinada', strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', '-26 hours'));

DROP TABLE IF EXISTS _demo_reloj;

COMMIT;
