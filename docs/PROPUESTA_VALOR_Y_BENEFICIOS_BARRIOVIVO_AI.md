# BarrioVivo AI — Funcionalidades, Beneficios para las Personas, Modelo de Negocio y Guía para PPT

> **Documento estratégico y de presentación**  
> **Proyecto:** BarrioVivo AI — Copiloto Comunitario Inteligente (Amazon SageMaker + Amazon Bedrock)  
> **Propósito:** Servir como documento maestro de lectura fácil para comité evaluador, socios estratégicos y transformación directa en una presentación PowerPoint (PPT) clara y convincente.

---

## 1. Resumen Ejecutivo: Qué es BarrioVivo AI

En casi todos los barrios conviven **cuatro problemas silenciosos al mismo tiempo**:

1. **Adultos mayores solos** que no pueden salir a comprar remedios o alimentos cuando llueve o hace frío.
2. **Desperdicio diario de alimentos** en panaderías, verdulerías y hogares, a pocos metros de familias que los necesitan.
3. **Talento y tiempo ocioso sin ingresos** (personas desempleadas, estudiantes o técnicos locales) a metros de vecinos que necesitan ayuda confiable con reparaciones, clases o cuidado.
4. **Desconfianza y descoordinación ante emergencias** (robos, incendios, extravío de niños o mascotas).

**BarrioVivo AI** resuelve esa desconexión uniendo la **experiencia simple de Uber / Uber Eats** con **Inteligencia Artificial AWS (Amazon SageMaker + Amazon Bedrock + Amazon Rekognition)** y **geolocalización hiperlocal (300 m a 1 km)**. No reemplaza a las personas: **convierte predicciones de riesgo y demanda en ayuda real, verificable y humana entre vecinos del mismo pasaje.**

---

## 2. Catálogo Completo de Funcionalidades

| # | Funcionalidad | Qué hace en la práctica | Valor diferencial |
| :-: | :--- | :--- | :--- |
| **1** | **Perfil Dual sin Fricción** | Cada vecino define en qué *necesita apoyo* y en qué *puede ayudar* (o ambas cosas a la vez), con acceso rápido y seguro. | Rompe la división rígida entre "quien pide" y "quien da": todos aportan valor. |
| **2** | **Mapa Vivo del Barrio (Haversine)** | Muestra comida, trabajos, voluntarios, solicitudes y emergencias filtrados por distancia real (`300 m`, `500 m`, `1 km`) y minutos caminando. | Elimina tiempos y costos de traslado: la solución está a 2–5 minutos caminando. |
| **3** | **Mesa Compartida (Uber Eats Solidario)** | Vecinos y comercios publican comida casera o excedentes **gratis o a bajo costo**, con foto verificada por **Amazon Rekognition**, porciones en tiempo real y hora límite de retiro. | Rescata alimentos antes de que se pierdan y evita filas o estigma social. |
| **4** | **Cuidado Mayor y Accesibilidad Total** | Modo **Letra Grande (`52 px`)**, lectura en voz alta (**🔊 Escuchar resumen**) y **dictado por voz (`🎙️ Hablar pedido`)** sin escribir. | Permite que una persona de 80 años use la app sin depender de terceros. |
| **5** | **Manos del Barrio y Micro-Trabajos** | Banco de tiempo/oficios gratuitos, préstamo de herramientas/artículos médicos y publicación de **micro-trabajos locales con pago estimado** (limpieza de canaletas, cuidado de niños, clases, jardinería, mandados). | Genera ingresos inmediatos en el barrio y resuelve tareas urgentes del hogar. |
| **6** | **Match Bilateral + Chat Privado** | Flujo en 4 pasos (`Solicitado → Aceptado → En camino → Completado`). Solo la contraparte asignada puede aceptar (`403` si intenta el solicitante) y coordinan por **chat interno sin exponer teléfonos**. | Protege la privacidad y evita coordinaciones falsas o abusivas. |
| **7** | **Historial Verificable y Calificaciones** | Al cerrar cada ayuda o trabajo, ambos se califican (1–5★ + reseña). Antes de aceptar (especialmente cuidado de niños o ingreso al hogar), se puede revisar el historial completo del vecino. | Construye confianza real y trazable entre desconocidos del mismo barrio. |
| **8** | **Rangos de Juego y Medallas (estilo Discord)** | Progresión de **5 rangos (Bronce → Plata → Oro → Platino → Leyenda)** por XP comunitaria y **6 medallas desbloqueables** integradas en el perfil. | Incentiva la participación continua y visibiliza a los vecinos más confiables. |
| **9** | **Emergencias Comunitarias Obligatorias** | Confirmación en 2 pasos al enviar, difusión general a todo el barrio, protocolo instantáneo de **Amazon Bedrock** priorizando adultos mayores en 1 km, botón **"Estoy a salvo"** y cierre comunitario presencial (`≤ 2 m`). | Respuesta vecinal coordinada en segundos sin falsas alarmas ni cierres remotos maliciosos. |
| **10** | **Notificaciones Ajustables + Seguridad Fija** | Cada vecino elige de qué oportunidades recibir avisos (comida, trabajos, cuidado mayor, oficios) y su radio; **las emergencias jamás se pueden desactivar**. | Cero ruido o spam, con 100 % de cobertura en situaciones críticas. |
| **11** | **Copiloto IA (SageMaker → Bedrock)** | **Amazon SageMaker** predice demanda por clima, hora y días sin contacto; **Amazon Bedrock** redacta emparejamientos explicables y mensajes listos para enviar. | Convierte datos fríos en decisiones preventivas antes de que ocurra una crisis. |

---

## 3. Análisis de Beneficios por Dimensión

### 3.1 Alimentación y Economía Circular
- **Reducción del desperdicio alimentario:** Rescata pan, verduras, abarrotes y comida preparada antes del cierre comercial o descomposición doméstica.
- **Acceso digno y económico:** Permite elegir entre raciones **gratis** o **bajo costo simbólico** (ej. `$1.000–$1.500`), reduciendo el gasto mensual en alimentación de hogares vulnerables, estudiantes y adultos mayores.
- **Seguridad e higiene visual:** Las fotografías pasan por validación binaria y **Amazon Rekognition**, junto con fecha/hora límite automática (`vigente` / `Retiro finalizado`) y control exacto de porciones.
- **Impacto ambiental medible:** Menos residuos orgánicos en rellenos sanitarios y menor huella de carbono por traslados (entregas a pie en `≤ 500 m`).

### 3.2 Comunidad, Seguridad y Capital Social
- **Reconstrucción del tejido vecinal:** Vuelve a conectar a personas que viven a 100 metros pero no se conocen, usando reputación verificable como puente de confianza.
- **Protección colectiva en emergencias:** La difusión general obligatoria, el contador **"Estoy a salvo"** y la verificación presencial (`≤ 2 m`) protegen especialmente a niños, mascotas y adultos mayores.
- **Cultura de reciprocidad (gamificación positiva):** Los rangos (**Bronce a Leyenda**) y las **6 medallas** premian ayudar, compartir y cuidar, haciendo visible el aporte cívico.

### 3.3 Inclusión Digital y Accesibilidad
- **Brecha generacional superada:** Tipografía ampliada, alto contraste, botones grandes para el pulgar, lectura en voz alta y pedidos por voz eliminan la barrera tecnológica para adultos mayores o personas con baja visión.
- **Privacidad desde el diseño:** Teléfonos ocultos, correos enmascarados (`r***@barrio.cl`), chat interno protegido y fotografías en S3 privado mediante URLs firmadas temporales.

---

## 4. Beneficios Detallados por Segmento de Personas

### 4.1 Adultos Mayores (Tercera Edad)
- **Autonomía y seguridad diaria:** Pueden pedir compras de farmacia, comidas tibias o pequeñas reparaciones sin exponerse a lluvia, frío o caídas.
- **Acompañamiento preventivo:** El modelo predictivo detecta cuántos días llevan sin contacto + clima adverso y sugiere proactivamente una visita antes de que ocurra una emergencia médica o de aislamiento.
- **Resguardo prioritario en alertas:** Ante incendios o incidentes de seguridad, Bedrock identifica automáticamente a los adultos mayores dentro de 1 km para priorizar su verificación.
- **Facilidad de uso real:** Letra Grande, botón **🔊 Escuchar** y dictado por voz (`🎙️ Hablar pedido`).
- **Rol activo y dignidad:** También pueden ofrecer apoyo (ej. cuidar plantas, enseñar oficios, recomendar vecinos o publicar trabajos sencillos), fortaleciendo su autoestima y pertenencia.

### 4.2 Niños, Niñas y Familias con Hijos
- **Seguridad inmediata:** Alertas comunitarias obligatorias ante extravío de niños o incidentes en plazas y pasajes cercanos.
- **Apoyo escolar accesible:** Acceso a tutorías de matemáticas, lectura o idiomas con profesoras y estudiantes del mismo barrio (gratuitas o a bajo costo).
- **Cuidado confiable ante imprevistos:** Posibilidad de encontrar cuidadores locales revisando previamente su **historial verificable de calificaciones, reseñas y medallas**.
- **Alivio en el presupuesto familiar:** Ahorro mediante rescate de alimentos frescos (verduras, pan, comidas caseras) y préstamo gratuito de herramientas o artículos escolares.

### 4.3 Estudiantes (Escolares, Técnicos y Universitarios)
- **Ingresos flexibles compatibles con clases:** Pueden tomar micro-trabajos hiperlocales de 1 a 3 horas (clases particulares, mandados, jardinería, limpieza de canaletas, apoyo digital a mayores) sin gastar en pasajes.
- **Alimentación económica o gratuita:** Acceso a comidas caseras a bajo costo y canastas de cierre comercial cerca de su vivienda o pensión.
- **Currículum comunitario verificable:** Sus reseñas, medallas (**Maestro de Oficios**, **Estrella 5★**) y rango (**Oro/Platino**) validan puntualidad y responsabilidad ante futuros empleadores.
- **Propósito y red local:** Canaliza el voluntariado juvenil de forma rápida, segura y con resultados visibles en minutos.

### 4.4 Personas Desempleadas o en Transición Laboral
- **Liquidez inmediata sin barreras de entrada:** Permite ofrecer trabajos cotidianos (gasfitería, electricidad, pintura, aseo, cocina, mudanzas cortas, mandados) y recibir ingresos el mismo día, sin comisiones abusivas ni oficinas lejanas.
- **Visibilidad hiperlocal del oficio:** Vecinos a menos de 500 m descubren sus habilidades y reciben notificaciones automáticas cuando buscan oportunidades de ese tipo.
- **Reducción del costo de vida durante la cesantía:** Acceso digno a **Mesa Compartida** y préstamo de herramientas para realizar trabajos sin endeudarse comprando equipo.
- **Reputación portable y contención social:** Cada trabajo bien hecho construye un historial verificable que combate el estigma del desempleo y mantiene a la persona activa y conectada con su comunidad.

### 4.5 Personas Empleadas / Trabajadores Activos
- **Ahorro de tiempo valioso:** Resuelven rápidamente tareas del hogar (reparar una fuga, cortar el pasto, limpiar canaletas, retirar encargos) contratando a vecinos verificados a pocas cuadras.
- **Tranquilidad por familiares mayores:** Si sus padres o abuelos viven solos en el barrio, saben que existe una red vecinal con alertas preventivas y voluntarios confiables cerca.
- **Ingreso complementario flexible:** Pueden ofrecer habilidades técnicas o su vehículo en tardes o fines de semana ajustando sus notificaciones únicamente a trabajos u oficios.
- **Solidaridad sin fricción:** Compartir porciones sobrantes de comida o prestar una herramienta toma menos de 30 segundos desde el celular.

### 4.6 Dueñas/os de Casa, Emprendedores Domésticos y Cuidadores
- **Monetización desde el hogar:** Pueden ofrecer almuerzos caseros a bajo costo, repostería o cuidado puntual de niños/mayores a vecinos cercanos sin pagar arriendo de local ni comisiones de apps tradicionales (25 %–35 %).
- **Economía colaborativa práctica:** Préstamo de artículos médicos (muletas, silla de ruedas, tensiómetro) y herramientas de uso esporádico.
- **Notificaciones a medida:** Pueden activar solo las categorías que les interesan (ej. `Comida` y `Trabajos`) sin recibir ruido innecesario.

---

## 5. Análisis de Beneficios de Negocio y Modelo de Sostenibilidad

### 5.1 Beneficios para Comercios Locales (Panaderías, Verdulerías, Almacenes)
- **Conversión de merma en ingreso o ahorro:** En vez de botar pan, frutas maduras o abarrotes próximos a vencer, los ofrecen a bajo costo simbólico o donación organizada antes del cierre.
- **Atracción de clientes recurrentes (tráfico local):** Quien retira una canasta o rescate conoce el local, su calidad y vuelve como cliente regular en horario normal.
- **Marketing hiperlocal gratuito y reputación:** El comercio aparece destacado en el mapa con estrellas, medalla **Chef Solidario** y notificaciones directas a vecinos cercanos.
- **Cumplimiento ESG / reducción de residuos:** Menor volumen de basura orgánica y respaldo trazable de impacto social comunitario.

### 5.2 Beneficios para Municipalidades, Juntas de Vecinos y ONG
- **Prevención proactiva basada en datos (SageMaker):** Permite anticipar picos de necesidad en adultos mayores ante frentes de mal tiempo, reduciendo derivaciones tardías a urgencias o asistencia municipal.
- **Visibilidad en tiempo real con privacidad:** El tablero de impacto muestra KPIs agregados (raciones rescatadas, mayores acompañados, oficios coordinados, confianza promedio) sin exponer datos clínicos ni teléfonos.
- **Seguridad ciudadana participativa:** Alertas inmediatas con confirmación presencial (`≤ 2 m`) que reducen falsas alarmas y fortalecen la coordinación con patrullas municipales.
- **Despliegue de bajo costo:** Al correr 100 % Serverless en AWS (Lambda + DynamoDB Pay-Per-Request + S3 + Amplify), el costo operativo escala estrictamente con el uso real.

### 5.3 Modelo de Negocio Sostenible (Triple Impacto: Social + Económico + Ambiental)

| Línea de Ingreso / Sostenibilidad | Cliente / Pagador | Qué incluye | Principio ético |
| :--- | :--- | :--- | :--- |
| **1. Capa Ciudadana Gratuita** | Vecinos (`$0`) | Comida compartida, cuidado mayor, emergencias, chat y medallas 100 % gratis. | Nunca cobrar por ayuda solidaria ni emergencias. |
| **2. SaaS Municipal / B2G ("BarrioVivo Comuna")** | Municipalidades, corporaciones sociales, fundaciones | Panel comunal de impacto, alertas integradas, analítica predictiva SageMaker, reportes ESG y soporte. | Ingreso recurrente predecible (licencia mensual por comuna/barrio). |
| **3. Plan Comercio Aliado (B2B Local)** | Panaderías, verdulerías, supermercados de barrio | Publicación rápida de excedentes, analítica de mermas evitadas, sello verificado y alertas por cierre. | Plan base gratuito + plan Pro de bajo monto mensual. |
| **4. Patrocinios ESG y Alianzas Corporativas** | Empresas de retail, farmacias, aseguradoras, bancos | Auspicio de campañas de rescate alimentario, botiquines comunitarios o infraestructura cloud con métricas auditables. | Financiamiento directo del impacto social medible. |
| **5. Comisión Ética Opcional en Micro-Trabajos** | Opcional en pagos digitales futuros (ej. 3 %–5 %) | Pago seguro en garantía (escrow) y seguro básico de micro-servicios (muy por debajo del 20 %–35 % de plataformas tradicionales). | Mantiene el mayor ingreso en manos del vecino trabajador. |

### 5.4 Ventaja Competitiva (Por qué es difícil de copiar)
1. **Todo en un solo ecosistema barrial:** Mientras otras apps separan comida, avisos clasificados, seguridad o voluntariado, BarrioVivo AI cruza los 4 flujos en un mismo mapa y reputación.
2. **IA Predictiva + Generativa con propósito real:** SageMaker anticipa la necesidad y Bedrock la traduce en empatía accionable.
3. **Efecto de red hiperlocal (Moat):** Cada calificación, medalla y rango acumulado crea un historial de confianza valioso que retiene a vecinos y comercios en el tiempo.
4. **Arquitectura AWS Serverless lista para escalar:** De un barrio piloto a cientos de comunas sin rediseñar el backend.

---

## 6. Guía Lista para Transformar en PowerPoint (Presentación Simple de 10 Diapositivas)

> **Regla de oro para tu PPT:** Máximo **3 a 4 viñetas cortas** por diapositiva, tipografía grande (`≥ 22 pt`), 1 idea central por lámina y mucho aire visual.

---

### Diapositiva 1 — Portada
- **Título:** **BarrioVivo AI**
- **Subtítulo:** Copiloto Comunitario Inteligente para el Apoyo Mutuo, la Alimentación y la Seguridad Barrial
- **Badge / Pie:** Powered by AWS (Amazon SageMaker + Amazon Bedrock + Amazon Rekognition)
- **Visual sugerido:** Nuevo logotipo SVG de **BarrioVivo AI** + captura limpia de la app móvil/escritorio con el mapa vivo.
- **Qué decir (15 s):** *"Presentamos BarrioVivo AI: una plataforma que transforma la solidaridad desconectada de nuestros barrios en ayuda real, rápida y segura usando IA en AWS."*

---

### Diapositiva 2 — El Problema Real (El Dolor del Barrio)
- **Título:** En cada barrio sobra ayuda, pero falta coordinación
- **Bullets:**
  - **Adultos mayores aislados:** dificultad para comprar remedios o comida con lluvia y frío.
  - **Alimentos perdidos:** comercios y hogares botan comida fresca a metros de quien la necesita.
  - **Talento sin ingresos:** desempleados y estudiantes sin acceso rápido a micro-trabajos confiables.
  - **Desconfianza y riesgo:** emergencias lentas y miedo a abrir la puerta a desconocidos.
- **Visual sugerido:** 4 íconos limpios en cuadrícula 2×2.
- **Qué decir (30 s):** *"El problema no es falta de solidaridad; es falta de coordinación, confianza y prevención en tiempo real."*

---

### Diapositiva 3 — La Solución: BarrioVivo AI
- **Título:** La fluidez de Uber y Uber Eats aplicada a la comunidad
- **Bullets:**
  - **4 pilares en un solo mapa:** Comida compartida, Cuidado Mayor, Micro-Trabajos/Oficios y Emergencias.
  - **Hiperlocal (`300 m – 1 km`):** soluciones a minutos caminando, sin costos de traslado.
  - **Perfil Dual:** cualquier vecino puede pedir apoyo, ayudar o generar ingresos.
  - **Accesible para todos:** Letra Grande, lectura en voz alta y pedidos hablados por voz.
- **Visual sugerido:** Captura principal de `/` mostrando el mapa, tarjetas de comida y seguimiento en vivo.
- **Qué decir (30 s):** *"Fusionamos cuatro necesidades cotidianas en una sola app móvil, tan fácil de usar que sirve tanto para un estudiante como para una persona de 80 años."*

---

### Diapositiva 4 — Cómo Funciona la IA (Reto 1 AWS: De Dato Frío a Acción Humana)
- **Título:** Amazon SageMaker predice · Amazon Bedrock acompaña
- **Bullets:**
  - **Paso 1 — Contexto + Geo:** clima, hora, días sin contacto y radio Haversine.
  - **Paso 2 — Amazon SageMaker:** calcula probabilidades de riesgo y demanda por pilar.
  - **Paso 3 — Amazon Bedrock:** empareja al vecino ideal y redacta un mensaje cálido y protocolo.
  - **Amazon Rekognition + S3 Privado:** verifica que cada foto de alimento sea segura.
- **Visual sugerido:** Captura de la barra de 3 pasos en `/arquitecto` (`Contexto → SageMaker → Bedrock`).
- **Qué decir (40 s):** *"Una probabilidad aislada de 0.99 no ayuda a una abuela; combinar SageMaker con Bedrock sí convierte ese dato en un vecino tocando su puerta con los remedios."*

---

### Diapositiva 5 — Confianza, Seguridad y Gamificación
- **Título:** Confianza verificable que motiva a participar
- **Bullets:**
  - **Match Bilateral + Chat Privado:** solo la contraparte acepta y nadie expone su teléfono.
  - **Historial y Reseñas:** transparencia antes de aceptar cuidado de niños o trabajos en casa.
  - **Rangos (Bronce → Leyenda) y 6 Medallas:** estilo Discord, premian la colaboración constante.
  - **Emergencias Obligatorias:** nunca se pueden silenciar, incluyen *"Estoy a salvo"* y cierre presencial (`≤ 2 m`).
- **Visual sugerido:** Captura de la **Tarjeta de Perfil estilo Discord** con medallas + banner de alerta.
- **Qué decir (35 s):** *"La confianza se diseña: chat sin teléfonos, historial verificable, medallas que premian ayudar y emergencias que nunca se ocultan."*

---

### Diapositiva 6 — Beneficios para Cada Persona del Barrio
- **Título:** Impacto directo en todas las edades y realidades
- **Tabla / 4 bloques visuales:**
  - **👵 Adultos Mayores:** autonomía, compras en mal clima, voz + Letra Grande y resguardo prioritario.
  - **👨‍👩‍👧 Familias y Niños:** alertas seguras, tutorías locales, cuidadores con historial y ahorro en comida.
  - **🎓 Estudiantes:** ingresos flexibles por hora, comida accesible y reputación temprana.
  - **💼 Empleados y Desempleados:** ingresos inmediatos en el barrio, ahorro de tiempo y red de apoyo real.
- **Visual sugerido:** 4 tarjetas con íconos y 1 beneficio estrella por segmento.
- **Qué decir (40 s):** *"BarrioVivo AI no es para un solo nicho: genera valor diario para adultos mayores, familias, estudiantes, desempleados y trabajadores."*

---

### Diapositiva 7 — Beneficios para Comercios y Negocio Sostenible
- **Título:** Impacto social con modelo económico viable
- **Bullets:**
  - **Comercios de barrio:** transforman mermas de cierre en ingresos, tráfico local y fidelización.
  - **Municipalidades (B2G):** suscripción SaaS para prevención social, alertas y métricas en vivo.
  - **Comercios Aliados (B2B) y Patrocinios ESG:** visibilidad verificada e impacto ambiental auditable.
  - **Capa ciudadana 100 % gratis:** nunca se cobra por pedir comida, cuidar mayores ni emergencias.
- **Visual sugerido:** Diagrama de 3 círculos (Vecinos Gratis · Comercios B2B · Municipalidades B2G/ESG).
- **Qué decir (35 s):** *"El modelo es sostenible porque el valor económico lo capturan comercios que reducen mermas y municipios que previenen crisis, manteniendo gratis la ayuda vecinal."*

---

### Diapositiva 8 — Arquitectura Cloud AWS (Serverless y Escalable)
- **Título:** Diseñada para escalar de 1 barrio a todo el país
- **Bullets:**
  - **Frontend:** Amazon Amplify Hosting (React + Vite + Leaflet móvil y escritorio).
  - **Backend Serverless:** API Gateway + AWS Lambda (Python 3.11 / FastAPI / Mangum).
  - **IA & Seguridad:** SageMaker + Bedrock (Nova Lite) + Rekognition + S3 privado (Presigned URLs).
  - **Datos:** DynamoDB Pay-Per-Request + esquema relacional RDS/Aurora PostgreSQL (15 tablas).
- **Visual sugerido:** Diagrama de arquitectura AWS limpio (de `README.md`).
- **Qué decir (30 s):** *"Arquitectura 100 % Serverless con AWS SAM: costo casi cero al partir y capacidad inmediata para escalar a miles de barrios con seguridad de producción."*

---

### Diapositiva 9 — Demo en Vivo y Métricas de Impacto
- **Título:** Probado, medible y listo para operar
- **Bullets:**
  - **Tablero de impacto en vivo:** raciones rescatadas, mayores acompañados, trabajos y confianza (`★ 4.9`).
  - **Calidad validada:** 32 pruebas automatizadas (`pytest`), datos dinámicos por hora y soporte móvil real.
  - **Transparencia ML:** modelo entrenado sobre 2.500 registros sintéticos listo para reentrenar con datos reales en SageMaker.
- **Visual sugerido:** Captura de los 4 KPIs en `/arquitecto` + demostración en celular/navegador.
- **Qué decir (25 s):** *"No es solo una idea en láminas: es una aplicación completa, probada en móvil y escritorio, y empaquetada para desplegar en AWS."*

---

### Diapositiva 10 — Cierre y Llamado a la Acción
- **Título:** Tecnología en la nube con corazón de barrio
- **Frase central grande:** *"Cuando unimos la predicción de Amazon SageMaker con la empatía accionable de Amazon Bedrock, la nube deja de ser solo infraestructura y se convierte en la red de apoyo del barrio."*
- **Cierre:** **BarrioVivo AI** — Datos de contacto / QR al repositorio GitHub y demo en vivo.
- **Qué decir (15 s):** *"Gracias por escucharnos. Con BarrioVivo AI, cada barrio puede volver a cuidarse en tiempo real."*
