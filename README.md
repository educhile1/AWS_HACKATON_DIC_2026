# BarrioVivo AI — Copiloto Comunitario Inteligente (Reto 1 AWS)

> **Solución Serverless Full-Stack para el Reto 1 (Copilotos Inteligentes: Amazon SageMaker + Amazon Bedrock).**  
> Transforma probabilidades numéricas frías de Machine Learning en emparejamientos vecinales deterministas, mensajes humanos cálidos, economía circular alimentaria, micro-trabajos locales y protocolos de emergencia en tiempo real, con una experiencia móvil y de escritorio inspirada en **Uber / Uber Eats** y **Discord**.

---

## Tabla de Contenidos

0. [Prerequisitos — Instalación desde Cero en Windows](#0-prerequisitos--instalación-desde-cero-en-windows)
1. [El Problema y la Propuesta de Valor](#1-el-problema-y-la-propuesta-de-valor)
2. [Funcionalidades Principales](#2-funcionalidades-principales)
3. [Arquitectura AWS Serverless](#3-arquitectura-aws-serverless)
4. [Flujo de IA: Amazon SageMaker → Amazon Bedrock + Rekognition](#4-flujo-de-ia-amazon-sagemaker--amazon-bedrock--rekognition)
5. [Modelo de Base de Datos (15 Tablas) y Datos Dummy Dinámicos por Hora](#5-modelo-de-base-de-datos-15-tablas-y-datos-dummy-dinámicos-por-hora)
6. [Usuarios de Prueba (Demo Local)](#6-usuarios-de-prueba-demo-local)
7. [Ejecución Local (PC y Teléfonos en la Misma Wi-Fi)](#7-ejecución-local-pc-y-teléfonos-en-la-misma-wi-fi)
8. [Despliegue Completo en AWS (Desde Cero)](#8-despliegue-completo-en-aws-desde-cero)
9. [Referencia de API REST y WebSocket](#9-referencia-de-api-rest-y-websocket)
10. [Variables de Entorno](#10-variables-de-entorno)
11. [Seguridad, Privacidad y Accesibilidad](#11-seguridad-privacidad-y-accesibilidad)
12. [Pruebas Automatizadas y CI](#12-pruebas-automatizadas-y-ci)
13. [Estructura del Repositorio y Documentación Complementaria](#13-estructura-del-repositorio-y-documentación-complementaria)

---

## 1. El Problema y la Propuesta de Valor

En los barrios conviven cuatro brechas cotidianas que no son falta de solidaridad, sino **falta de coordinación, confianza y prevención en tiempo real**:

- **Adultos mayores aislados** con dificultad para salir a comprar medicamentos o alimentos con frío o lluvia.
- **Desperdicio de alimentos** en panaderías, verdulerías, almacenes y hogares a pocos metros de familias o estudiantes que los necesitan.
- **Talento local sin ingresos flexibles** (personas desempleadas, estudiantes, oficios técnicos) a cuadras de vecinos que necesitan reparaciones, clases o cuidado confiable.
- **Descoordinación en emergencias** (robos, incendios, extravío de niños o mascotas) y miedo a interactuar con desconocidos.

Una probabilidad estadística aislada (ej. `prob_asistencia_mayor = 0.99`) no resuelve el día de una vecina mayor. **BarrioVivo AI** cierra la brecha entre la predicción y la acción humana uniendo **Amazon SageMaker**, **Amazon Bedrock**, **Amazon Rekognition** y **geolocalización Haversine** en una sola aplicación móvil-first.

---

## 2. Funcionalidades Principales

### 2.1 Cuatro Pilares Comunitarios Integrados
1. **🍲 Mesa Compartida (Uber Eats Solidario):**
   - Publicación en < 30 s de comida casera o excedentes comerciales en modalidad **Gratis** o **Bajo costo simbólico**, estado **Lista para servir** o **Cruda / Insumos**.
   - Control automático de **`porciones_disponibles`** (descuenta 1 al solicitar, muestra **"Últimas porciones"** cuando quedan ≤ 2 y **"Agotado"** en 0) y **`hora_limite_retiro`** (expiración automática en zona horaria `America/Santiago`).
   - Subida real de imágenes con validación binaria raster (`PNG/JPG/WEBP/GIF ≤ 5 MB`, bloqueo estricto de SVG/XSS), moderación con **Amazon Rekognition** (`✓ Foto verificada segura`) y entrega por **S3 Presigned GET URLs** en AWS.
2. **❤️ Cuidado Mayor y Accesibilidad Universal:**
   - Acompañamiento, retiro de farmacia y visitas preventivas priorizadas por clima adverso y días sin contacto.
   - Modo **Letra Grande (Lectura Fácil)** (`min-height: 52 px`, alto contraste), lectura en voz alta (**🔊 Escuchar resumen**) y **dictado por voz (`🎙️ Hablar pedido`)** vía Web Speech API.
3. **🛠️ Manos del Barrio & Micro-Trabajos Remunerados:**
   - Banco gratuito de tiempo, oficios (gasfitería, electricidad, carpintería, tutorías) y préstamo de herramientas o artículos médicos.
   - **Micro-trabajos vecinales con pago estimado** (`limpieza_canaletas`, `cuidado_ninos`, `clases_tutorias`, `mandados_hogar`, `jardineria`, `otros`), exigiendo o recomendando **historial verificable** antes de aceptar.
4. **🚨 Emergencias Comunitarias Obligatorias:**
   - Difusión general inmediata (sin espera de match ni filtro de radio) para **Robo / Seguridad**, **Incendio**, **Niño/a perdido/a** y **Animal perdido**, protegida con confirmación en 2 pasos al enviar.
   - Protocolo preventivo generado por **Amazon Bedrock** destacando adultos mayores dentro de 1 km.
   - Banner superior compacto y **minimizable** con lectura por voz, contador comunitario **"🛡️ Estoy a salvo"** y botón contextual único **`Acercarme al punto → Confirmar control (≤ 2 m)`** (cierre automático tras 2 validaciones presenciales a distancia Haversine ≤ 2.0 m).

### 2.2 Confianza, Gamificación y Notificaciones Inteligentes
- **Login ordenado + Menú «Usuarios de prueba» (`/login`):** Formulario centrado sin scroll y menú desplegable discreto en la esquina superior derecha con los **8 perfiles dummy** (ingreso en 1 clic o botón *Rellenar*).
- **Match Bilateral en 4 Pasos + Chat Privado:** Flujo visual `1. Solicitado → 2. Aceptado → 3. En camino → 4. Completado`. Control estricto de rol en servidor (`HTTP 403` si el solicitante intenta aprobar su propio pedido), reasignación automática en caso de rechazo y **chat interno en tiempo real sin exponer teléfonos** con 3 respuestas rápidas (`Voy en camino 🚶`, `Ya llegué afuera 📍`, `¡Muchas gracias! 🙏`).
- **Tarjeta de Perfil estilo Discord, 5 Rangos de Juego y 6 Medallas Desbloqueables:**
  - Banner superior coloreado por rango, avatar superpuesto con nivel (`Nv.1–Nv.5`), bandeja pill compacta de **6 mini-medallas vectoriales SVG** con popover oscuro de detalle/progreso al pasar el mouse o tocar, y barra unificada de XP.
  - **5 Rangos:** `🥉 Bronce (Vecino Semilla, 0 XP)` → `🥈 Plata (Mano Amiga, 150 XP)` → `🥇 Oro (Guardián del Pasaje, 320 XP)` → `💎 Platino (Héroe Comunitario, 550 XP)` → `👑 Leyenda (Leyenda del Barrio, 800+ XP)`.
  - **6 Medallas:** `Primer Paso`, `Chef Solidario`, `Corazón Mayor`, `Maestro de Oficios`, `Escudo del Barrio` y `Estrella 5★` (10+ ayudas y rating ≥ 4.8).
- **Notificaciones Ajustables con Emergencias Obligatorias:**
  - En **Perfil → Ajustar Notificaciones**, cada vecino activa o desactiva avisos por tipo de oportunidad (**Comida compartida**, **Trabajos vecinales**, **Cuidado Mayor**, **Manos del Barrio**) y elige su radio (`300 m` / `500 m` / `1 km` / `2 km`).
  - **Emergencias vecinales** está bloqueado en **`SIEMPRE ACTIVAS`** tanto en frontend como en backend (`emergencias: True` forzado en servidor y sin límite de radio).
- **Vista Arquitecto AWS (`/arquitecto`):**
  - Flujo visual interactivo **Paso 1 (Contexto + Geo Haversine) → Paso 2 (Amazon SageMaker) → Paso 3 (Amazon Bedrock)** con botón *"Ejecutar flujo completo de demo"*.
  - **Tablero de Impacto Comunitario en Vivo** (4 KPIs dinámicos), métricas ML transparentes (dataset sintético de 2.500 registros), visualizador de prompt `Converse API` y exportador a RDS/DynamoDB/Cognito/S3.

---

## 3. Arquitectura AWS Serverless

```mermaid
flowchart LR
    Web["Amazon Amplify Hosting<br/>React 18 + Vite + Tailwind + Leaflet + PWA"] -->|HTTPS REST + Bearer Token| APIGW["Amazon API Gateway<br/>(HTTP API /{proxy+})"]
    Web <-->|"WebSocket /ws/barrio (local) · Polling 15s (AWS)"| APIGW
    APIGW --> Lambda["AWS Lambda<br/>Python 3.11 + FastAPI + Mangum"]

    Lambda -->|1. Predicción contexto| SM["Amazon SageMaker<br/>(Endpoint + joblib local + Heurística)"]
    Lambda -->|2. Redacción y NLU| BR["Amazon Bedrock<br/>(Converse API · us.amazon.nova-lite-v1:0)"]
    Lambda -->|3. Moderación fotos| REK["Amazon Rekognition<br/>(DetectModerationLabels)"]
    Lambda -->|4. Fotos privadas| S3["Amazon S3 Privado<br/>(Presigned GET URLs 3600s)"]
    Lambda -->|5. Persistencia| DDB["Amazon DynamoDB<br/>(ComunidadTable + 5 tablas escalamiento)"]
    Lambda -.->|"Migración / SPs PL/pgSQL"| RDS["Amazon RDS / Aurora PostgreSQL<br/>(15 tablas con FKs)"]
    Lambda -->|6. Identidad| COG["Amazon Cognito User Pool"]
```

### Rutas de la Aplicación Web
- **`/login`:** Inicio de sesión, registro de cuenta vecinal con perfil dual y menú desplegable **Usuarios de prueba**.
- **`/`:** Experiencia principal estilo Uber / Uber Eats (mapa a pantalla completa, barra lateral dinámica con `ResizeObserver` en escritorio, Bottom-Sheet deslizable en móvil `375 px` y pestañas `Explorar`, `Publicar`, `En Curso`, `Perfil`).
- **`/arquitecto`:** Panel técnico para jueces (cargado con `React.lazy`) con el contraste **SageMaker → Bedrock**, escenarios demo, métricas ML, emergencias y exportación AWS.

---

## 4. Flujo de IA: Amazon SageMaker → Amazon Bedrock + Rekognition

1. **Predicción (`backend/services/sagemaker_adapter.py`):**
   - Evalúa 7 variables de contexto (`temperatura`, `lluvia`, `hora_del_dia`, `dia_semana`, `dias_sin_contacto_mayor`, `cierre_comercio_proximo`, `solicitudes_abiertas`).
   - Orden de ejecución en Lambda/local:
     1. Endpoint real `SAGEMAKER_ENDPOINT_NAME` (`sagemaker-runtime`).
     2. Carga perezosa local de `backend/ml/modelo_comunitario.joblib` (`GradientBoostingClassifier` entrenado con `backend/ml/train_local_model.py` sobre 2.500 registros sintéticos).
     3. Respaldo determinista en Python puro (`modo_ml: "live-fallback-heuristico"`) para AWS Lambda read-only sin `scikit-learn`/`pandas`.
2. **Emparejamiento Determinista + Redacción Prescriptiva (`backend/services/bedrock/`):**
   - El filtrado por distancia Haversine y selección de voluntarios/comercios es 100 % determinista y auditable.
   - Con `BEDROCK_MODE=live`, `backend/services/bedrock/live.py` invoca `bedrock-runtime.converse` usando `BEDROCK_MODEL_ID` (por defecto Inference Profile `us.amazon.nova-lite-v1:0`), registra excepciones en CloudWatch (`logger.exception`) y aplica fallback automático al motor local estructurado si el modelo no está disponible.
   - El clasificador de pedidos libres (`nlu.py`) usa límites de palabra (evitando falsos positivos como `"pantalla" ≠ "pan"` o `"solamente" ≠ "sola"`) y deriva emergencias detectadas a difusión general.
3. **Moderación de Imágenes (`backend/main.py`):**
   - Al activar `UPLOADS_BUCKET` o `REKOGNITION_ENABLED=true`, cada imagen subida se inspecciona con `rekognition.detect_moderation_labels(MinConfidence=75.0)` rechazando contenido inapropiado con `HTTP 400` y marcando las aprobadas como `aprobada_rekognition` (o `aprobada_local` en desarrollo).

---

## 5. Modelo de Base de Datos (15 Tablas) y Datos Dummy Dinámicos por Hora

El esquema relacional completo reside en [`backend/data/schema_aws.sql`](backend/data/schema_aws.sql), compatible con **SQLite 3** (local con `PRAGMA foreign_keys = ON`) y **Amazon RDS / Aurora PostgreSQL**:

| Bloque | Tablas (15) | Detalle clave |
| :--- | :--- | :--- |
| **Actores del Barrio** | `barrios`, `usuarios`, `voluntarios`, `adultos_mayores`, `comercios` | Perfiles duales, `preferencias_notificaciones_json`, coordenadas `lat/lng`, `pin_hash` PBKDF2 y reputación. |
| **Ofertas y Demanda** | `ofertas_alimentos`, `ofertas_trabajo`, `solicitudes` | Raciones disponibles, `moderacion_estado`, horarios límite, pagos estimados y categorías. |
| **Coordinación y Confianza** | `matches`, `mensajes_match`, `calificaciones`, `acciones_coordinadas` | Flujo bilateral de 4 pasos, chat privado sin teléfonos y reseñas históricas (alimentan rangos y medallas). |
| **Seguridad y Avisos** | `emergencias`, `emergencia_confirmaciones`, `notificaciones` | Difusión general, `vecinos_a_salvo_json`, validaciones presenciales `≤ 2 m` y avisos por preferencia. |

### Poblado Dummy Dinámico según la Hora Real
Para que las demos siempre tengan ofertas vigentes y fechas realistas sin importar la hora:
- **PostgreSQL / Amazon RDS (Procedimientos Almacenados PL/pgSQL):** [`backend/data/seed_dummy_procedures_postgres.sql`](backend/data/seed_dummy_procedures_postgres.sql) define la función `fn_hora_limite_hoy` (con tope seguro `23:58`) y 4 procedimientos almacenados (`sp_limpiar_demo_nexovecinal`, `sp_poblar_actores_barrio`, `sp_poblar_actividad_dinamica_demo`, `sp_poblar_demo_nexovecinal`) que adaptan el menú a la franja horaria (**mañana / tarde / noche**) y generan **59 registros** con timestamps relativos.
- **SQLite Local:** [`backend/data/seed_dummy_sqlite.sql`](backend/data/seed_dummy_sqlite.sql) y el ejecutor CLI [`backend/scripts/seed_dummy_db.py`](backend/scripts/seed_dummy_db.py):

```powershell
# Poblar SQLite local con 59 registros dinámicos + sincronizar JSON + generar export AWS
.\backend\.venv\Scripts\python.exe backend\scripts\seed_dummy_db.py --sync-json --export-aws
```

```bash
# En Amazon RDS / Aurora PostgreSQL (vía psql)
psql "$DATABASE_URL" -f backend/data/schema_aws.sql
psql "$DATABASE_URL" -f backend/data/seed_dummy_procedures_postgres.sql
# Re-ejecutar antes de cualquier demo:
psql "$DATABASE_URL" -c "CALL sp_poblar_demo_nexovecinal('America/Santiago', TRUE);"
```

---

## 6. Usuarios de Prueba (Demo Local)

Todos los usuarios ficticios están disponibles desde el menú desplegable **«Usuarios de prueba»** en `/login` (PIN universal: **`1234`**):

| ID | Nombre ficticio | Correo demo | Rol en el barrio | Rango inicial |
| :--- | :--- | :--- | :--- | :--- |
| `usr-01` | **Sra. Rosa Morales** | `rosa.morales@barrio.cl` | Adulta Mayor · Receptora | 🥇 Oro (Nv.3) |
| `usr-02` | **Carlos Riquelme** | `carlos.cocina@barrio.cl` | Vecino Voluntario · Comidas | 💎 Platino (Nv.4) |
| `usr-04` | **Matías Fuentes** | `matias.oficios@barrio.cl` | Vehículo, oficios y emergencias | 👑 Leyenda (Nv.5) |
| `usr-03` | **Doña Carmen Silva** | `huerto.carmen@barrio.cl` | Comercio · Verdulería El Huerto | 👑 Leyenda (Nv.5) |
| `usr-05` | **Camila Rojas** | `camila.salud@barrio.cl` | Voluntaria · Enfermera comunitaria | 💎 Platino (Nv.4) |
| `usr-06` | **Sofía Herrera** | `sofia.profe@barrio.cl` | Voluntaria · Tutorías escolares | 🥇 Oro (Nv.3) |
| `usr-07` | **Don Ernesto Tapia** | `ernesto.panaderia@barrio.cl` | Comercio · Panadería Espiga Dorada | 💎 Platino (Nv.4) |
| `usr-08` | **Javier Muñoz** | `javier.vecino@barrio.cl` | Mandados, jardinería y emergencias | 🥈 Plata (Nv.2) |

*(Todos los nombres, correos, teléfonos y coordenadas corresponden a datos ficticios de demostración).*

---

## 0. Prerequisitos — Instalación desde Cero en Windows

Antes de ejecutar el proyecto en local o desplegarlo en AWS, verifica que tienes estas herramientas instaladas. Si alguna falta, instálalas en este orden.

### Verificación rápida

Abre PowerShell y ejecuta:
```powershell
python --version; node --version; npm --version; aws --version; sam --version
```

Resultado esperado: todas las herramientas responden con su versión. Si alguna dice "no se reconoce" o redirige a la Microsoft Store, instálala con los pasos de abajo.

### 1. Python 3.11

1. Descarga el instalador desde [python.org/downloads/release/python-3119](https://www.python.org/downloads/release/python-3119/) → **Windows installer (64-bit)**
2. Ejecuta el instalador. **Crítico:** marca ✅ `Add Python to PATH` antes de hacer clic en Install
3. Cierra y abre una nueva ventana de PowerShell
4. Verifica: `python --version` → debe mostrar `Python 3.11.x`

> **Nota Windows:** si `pip` es bloqueado por Windows App Control, usa siempre `python -m pip install ...` en vez de `pip.exe` directamente.

### 2. AWS CLI

1. Descarga el MSI desde [aws.amazon.com/cli](https://aws.amazon.com/cli/) → "Windows x86_64 MSI"
2. Instala y cierra/abre PowerShell
3. Verifica: `aws --version`

### 3. SAM CLI

1. Descarga el MSI desde [docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html)
2. Instala y cierra/abre PowerShell
3. Verifica: `sam --version`

### 4. Node.js (ya instalado si ves v18+ en la verificación)

1. Si falta, descarga desde [nodejs.org](https://nodejs.org/) → versión LTS
2. Verifica: `node --version` y `npm --version`

---

## 7. Ejecución Local (PC y Teléfonos en la Misma Wi-Fi)

### Opción A — Inicio Automático en 1 Comando
- **Windows (PowerShell):**
  ```powershell
  .\start_local.ps1
  ```
- **Linux / macOS:**
  ```bash
  chmod +x start_local.sh
  ./start_local.sh
  ```

### Opción B — Arranque Manual Paso a Paso
```powershell
# 1. Crear entorno virtual e instalar dependencias locales (API + ML + pytest)
python -m venv backend\.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements-ml-local.txt

# 2. Entrenar modelo predictivo local (2.500 registros sintéticos)
.\backend\.venv\Scripts\python.exe backend\ml\train_local_model.py

# 3. Poblar BD local SQLite con datos dummy adaptados a la hora actual
.\backend\.venv\Scripts\python.exe backend\scripts\seed_dummy_db.py --sync-json

# 4. Terminal 1 — Backend FastAPI (puerto 8000)
Set-Location backend
.\.venv\Scripts\python.exe -m uvicorn main:app --host 0.0.0.0 --port 8000

# 5. Terminal 2 — Frontend Vite (puerto 5173)
Set-Location frontend
npm install
npm run dev -- --host 0.0.0.0 --port 5173
```

### Probar desde un Teléfono en la Misma Red Wi-Fi
1. El frontend detecta automáticamente el host (`frontend/src/services/api.js`) y el backend permite orígenes privados LAN (`192.168.x.x`, `10.x.x.x`, `172.16–31.x.x`) cuando corre en desarrollo local.
2. Abre en el celular `http://<IP_LOCAL_DE_TU_PC>:5173` (la IP aparece al iniciar Vite bajo `Network:`).
3. Si Windows Firewall bloquea el acceso entrante en tu red Wi-Fi privada, habilita los puertos en PowerShell como Administrador:
   ```powershell
   New-NetFirewallRule -DisplayName "BarrioVivo Vite 5173" -Direction Inbound -Protocol TCP -LocalPort 5173 -Action Allow -Profile Private
   New-NetFirewallRule -DisplayName "BarrioVivo API 8000" -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow -Profile Private
   ```

---

## 8. Despliegue Completo en AWS (Desde Cero)

> **Prerequisitos completados:** Python 3.11, AWS CLI, SAM CLI y Node.js instalados (ver sección 0).  
> **Región:** `us-east-1` (N. Virginia) — tiene disponibles Lambda, DynamoDB, S3, Bedrock Nova Lite, Rekognition y Amplify.

### Costos Estimados (Cuenta Nueva con Capa Gratuita)

| Servicio | Uso en demo | Costo estimado/mes |
| :--- | :--- | :--- |
| AWS Lambda | < 1 M invocaciones/mes | **$0** (capa gratuita) |
| Amazon DynamoDB | < 25 GB almacenamiento | **$0** (capa gratuita) |
| Amazon S3 | Fotos de alimentos (~50 MB) | **~$0.01** |
| Amazon Bedrock Nova Lite | ~$0.00015/llamada | **~$0.05–$0.10** |
| Amazon Amplify Hosting | Build + hosting estático | **$0** (capa gratuita) |
| Amazon Rekognition | < 1.000 imágenes/mes | **$0** (capa gratuita) |
| **Total estimado** | | **< $1/mes** |

> **Nota SageMaker:** El parámetro `SageMakerEndpointName` se deja **vacío** durante el despliegue. El sistema cae automáticamente al fallback heurístico en Python puro (`modo_ml: "live-fallback-heuristico"`), que funciona igual en la demo sin ningún costo adicional. Un endpoint SageMaker real costaría ~$0.10/hora mínimo siempre encendido.

---

### Paso 1 — Configurar credenciales AWS

```powershell
aws configure
# AWS Access Key ID:     (crea una en la consola AWS → tu nombre de usuario → Security credentials → Access keys → Create access key → CLI)
# AWS Secret Access Key: (misma página, cópiala antes de cerrar)
# Default region name:   us-east-1
# Default output format: json

# Verificar que la conexión funciona:
aws sts get-caller-identity
# Debe mostrar tu AccountId, UserId y Arn
```

### Paso 2 — Habilitar Amazon Bedrock Nova Lite

1. Ir a [console.aws.amazon.com/bedrock](https://console.aws.amazon.com/bedrock) (asegúrate de estar en región **us-east-1**, arriba a la derecha)
2. Menú izquierdo → **Model access** → **Modify model access**
3. Marcar ✅ **Amazon Nova Lite** → **Save changes**
4. Esperar ~2 minutos hasta que el estado diga **Access granted**

### Paso 3 — Construir el backend con SAM

```powershell
cd C:\Users\eduar\Documents\GitHub\AWS_HACKATON_DIC_2026
sam build -t infra/template.yaml
```

Resultado esperado: `Build Succeeded` y carpeta `.aws-sam/build/` creada. SAM lee `backend/.samignore` y excluye `.venv/`, los modelos `.joblib`, la BD SQLite y los tests, manteniendo el paquete bajo 250 MB.

### Paso 4 — Desplegar la infraestructura completa

```powershell
sam deploy --guided
```

Responder así a cada pregunta:

| Parámetro | Valor |
| :--- | :--- |
| Stack Name | `barriovivo-prod` |
| AWS Region | `us-east-1` |
| NexoSecret | Cadena aleatoria ≥ 16 chars, ej: `BarrioVivo2025SecretoDemo!` |
| CorsOrigins | Dejar vacío por ahora (se actualiza en el Paso 8) |
| BedrockModelId | `us.amazon.nova-lite-v1:0` |
| SageMakerEndpointName | *(dejar vacío — usa fallback heurístico automáticamente)* |
| DemoClockTime | `18:30` |
| DisableDemoUsers | `false` |
| Confirm changes before deploy | `y` |
| Allow SAM CLI IAM role creation | `y` |
| Save arguments to samconfig.toml | `y` |

SAM crea en paralelo: Lambda, API Gateway (HTTP API), DynamoDB (6 tablas), S3 (bucket privado), Cognito User Pool y todos los roles IAM. Al terminar, muestra los **Outputs** de CloudFormation. Copiar:
- `NexoVecinalApiUrl` — URL pública del backend
- `AlimentosBucketName` — nombre del bucket S3

### Paso 5 — Verificar el backend

```powershell
# Reemplaza <API_URL> con el valor de NexoVecinalApiUrl (incluye la barra final)
curl https://<API_URL>/health
# Esperado: {"status":"ok",...}

curl https://<API_URL>/api/auth/demo-users
# Esperado: lista con los 8 usuarios demo
```

### Paso 6 — Subir imágenes de ejemplo a S3

```powershell
aws s3 sync backend/uploads/alimentos/ s3://<AlimentosBucketName>/alimentos/
# Verificar:
aws s3 ls s3://<AlimentosBucketName>/alimentos/
```

### Paso 7 — Desplegar el frontend en Amazon Amplify

1. Ir a [console.aws.amazon.com/amplify](https://console.aws.amazon.com/amplify) → **New app** → **Host web app**
2. Elegir **GitHub** → autorizar → seleccionar repositorio `AWS_HACKATON_DIC_2026` → rama `main`
3. Amplify detecta [`amplify.yml`](amplify.yml) automáticamente — no cambiar nada en la configuración de build
4. En **Environment variables** agregar:
   - `VITE_API_URL` = valor de `NexoVecinalApiUrl` del Paso 4
   - `VITE_DISABLE_WS` = `true`
5. **Save and deploy** — esperar ~3–5 minutos
6. Copiar la URL generada (ej. `https://main.xxxx.amplifyapp.com`)
7. En **Rewrites and redirects** → **Add rule** (obligatorio para que `/login` y `/arquitecto` funcionen al recargar):
   - **Source address:** `</^[^.]+$|\.(?!(css|gif|ico|jpg|js|png|txt|svg|woff|woff2|ttf|map|json)$)([^.]+$)/>`
   - **Target address:** `/index.html`
   - **Type:** `200 (Rewrite)`

### Paso 8 — Actualizar CORS con la URL real de Amplify

```powershell
# Reemplaza la URL con la de tu app en Amplify
sam deploy --parameter-overrides CorsOrigins=https://main.xxxx.amplifyapp.com
```

Esto re-despliega solo los parámetros cambiados sin borrar datos.

### Paso 9 — Cargar datos demo en DynamoDB

```powershell
# Genera los 59 registros dummy dinámicos adaptados a la hora actual
python backend/scripts/seed_dummy_db.py --sync-json --export-aws

# Carga en DynamoDB
aws dynamodb batch-write-item --request-items file://infra/exports/dynamodb_batch_write.json
```

### Paso 10 — Verificar la app completa

Abrir `https://main.xxxx.amplifyapp.com` y verificar:
- Login con `carlos.cocina@barrio.cl` / PIN `1234`
- Mapa con vecinos y ofertas de comida vigentes
- Ir a `/arquitecto` → **Ejecutar flujo completo de demo** → el badge de Bedrock debe mostrar **LIVE** y la llamada a Nova Lite devuelve un mensaje comunitario real

### Ver logs en tiempo real

```powershell
sam logs -n NexoVecinalApiFunction --stack-name barriovivo-prod --tail
```

### Eliminar todos los recursos al finalizar

```powershell
aws s3 rm s3://<AlimentosBucketName> --recursive
sam delete --stack-name barriovivo-prod
```

---

## 9. Referencia de API REST y WebSocket

| Grupo | Endpoints | Descripción |
| :--- | :--- | :--- |
| **Salud y Auth** | `GET /health`, `GET /api/auth/demo-users`, `POST /api/auth/login`, `GET /api/auth/me` | Login por correo + PIN (HMAC Bearer), sesión y perfiles demo. |
| **Comunidad y Perfil** | `GET /api/estado-comunidad`, `GET/POST /api/usuarios`, `GET /api/usuarios/{id}/historial` | Estado público sanitizado, perfil dual, historial verificable y gamificación (rangos + medallas). |
| **Notificaciones** | `PUT /api/usuarios/{id}/notificaciones-config`, `POST /api/usuarios/{id}/notificaciones/marcar-leidas` | Ajuste de categorías opcionales y radio (`emergencias` siempre obligatorio). |
| **Alimentos** | `GET/POST /api/alimentos`, `POST /api/alimentos/{id}/solicitar` | Feed Uber Eats, subida con Rekognition/S3 Presigned URLs, stock y vigencia. |
| **Micro-Trabajos** | `GET/POST /api/trabajos`, `POST /api/trabajos/{id}/postular` | Oportunidades vecinales con pago estimado y postulación con revisión de historial. |
| **Matches y Chat** | `GET /api/matches`, `POST /api/matches/proponer`, `POST /api/matches/{id}/responder`, `POST /api/matches/{id}/finalizar`, `GET/POST /api/matches/{id}/mensajes`, `POST /api/calificaciones` | Match bilateral protegido por rol (`403`), chat interno privado y calificación bidireccional. |
| **Emergencias** | `GET/POST /api/emergencias`, `POST /api/emergencias/{id}/estoy-a-salvo`, `POST /api/emergencias/{id}/confirmar-control`, `POST /api/emergencias/{id}/resolver` | Difusión general obligatoria, protocolo Bedrock, vecinos seguros y cierre presencial `≤ 2 m`. |
| **IA y Export** | `POST /api/simular-copiloto`, `POST /api/pedido-libre`, `POST /api/requerimientos`, `POST /api/coordinar-accion`, `GET /api/export/aws-resumen`, `POST /api/export/aws-generar`, `POST /api/demo/reiniciar` | Simulación SageMaker → Bedrock, NLU en lenguaje natural y exportación AWS. |
| **Tiempo Real** | `WS /ws/barrio` | Eventos ligeros con `categoria_notif` para refresco y avisos filtrados por preferencia. |

---

## 10. Variables de Entorno

Ver plantillas completas en [`backend/.env.example`](backend/.env.example) y [`frontend/.env.example`](frontend/.env.example).

| Variable | Por defecto | Descripción |
| :--- | :--- | :--- |
| `REPO_BACKEND` | `sqlite` | `sqlite` (local relacional FK), `json` o `dynamodb` (`ComunidadDynamoRepository`) |
| `BEDROCK_MODE` | `local` | `live` invoca Amazon Bedrock `converse` con fallback automático al motor local |
| `BEDROCK_MODEL_ID` | `us.amazon.nova-lite-v1:0` | Inference Profile o Model ID en `bedrock-runtime` |
| `SAGEMAKER_ENDPOINT_NAME` | *(vacío)* | Endpoint real en `sagemaker-runtime` (usa joblib local o heurística pura si falla) |
| `REKOGNITION_ENABLED` | `false` | `true` (o `UPLOADS_BUCKET` activo) modera fotos con `DetectModerationLabels` |
| `UPLOADS_BUCKET` | *(vacío)* | Bucket S3 privado; entrega Presigned GET URLs (3600 s) en todos los endpoints |
| `NEXO_REQUIRE_AUTH` | `false` | `true` exige Bearer Token en endpoints mutantes (sin bloquear `/login`, `/me` ni `/demo-users`) |
| `NEXO_SECRET` | *(dev local)* | Secreto HMAC dinámico para tokens Bearer (**obligatorio en Lambda vía `infra/template.yaml`**) |
| `NEXO_DISABLE_DEMO_USERS` | `false` | `true` oculta cuentas demo en `/api/auth/demo-users` |
| `NEXO_TIMEZONE` | `America/Santiago` | Zona horaria para vigencia de alimentos |
| `NEXO_HORA_DEMO` | *(vacío)* | Opcional `HH:MM` (ej. `18:30`) para evaluaciones 24/7 |
| `CORS_ORIGINS` | *(localhost + LAN)* | Orígenes permitidos separados por coma (en AWS: URL de Amplify) |
| `VITE_API_URL` | *(autodetecta host:8000)* | URL pública de API Gateway en Amazon Amplify |
| `VITE_DISABLE_WS` | `false` | `true` en AWS HTTP API para ir directo a polling cada 15 s |

---

## 11. Seguridad, Privacidad y Accesibilidad

- **Privacidad por diseño:** Teléfonos de voluntarios/comercios, `condicion_salud` de adultos mayores y `pin_hash` nunca se exponen en `GET /api/estado-comunidad`; correos enmascarados (`r***@barrio.cl`) y chat interno privado dentro de cada match.
- **Seguridad en subidas y S3:** Validación por firma binaria mágica (bloqueo de SVG/scripts), cabeceras `X-Content-Type-Options: nosniff` + `Content-Security-Policy` en `/uploads`, moderación con **Amazon Rekognition** y bucket S3 privado con `PublicAccessBlockConfiguration` + Presigned GET URLs.
- **Control de acceso:** Verificación de rol bilateral (`403` si el solicitante intenta aprobar su propio match o editar preferencias de otro vecino), validación presencial `≤ 2.0 m` en cierre de emergencias y protección Bearer en todos los endpoints mutantes con `NEXO_REQUIRE_AUTH=true`.
- **Accesibilidad:** Modo **Letra Grande**, lectura en voz alta (`SpeechSynthesis`), dictado por voz (`SpeechRecognition`) y diseño móvil táctil probado en `375 px`.

---

## 12. Pruebas Automatizadas y CI

El repositorio incluye **GitHub Actions** ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) que ejecuta la suite backend (`pytest`) y el build de producción del frontend (`npm run build`) en cada `push` y `pull_request`:

```powershell
# Ejecutar los 32 tests automatizados del backend (7 módulos)
.\backend\.venv\Scripts\python.exe -m pytest backend\tests -v

# Compilar build de producción del frontend
Set-Location frontend; npm run build
```

Cobertura de los **7 módulos de prueba (32 tests)**:
- `test_aws_serverless_readiness.py`: fallback heurístico Lambda, Bedrock Inference Profile + logging CloudWatch, S3 Presigned URLs en mutaciones, Rekognition, `NEXO_SECRET` dinámico, `.samignore` y `amplify.yml`.
- `test_relacional_y_export_aws.py`: integridad FK en SQLite (15 tablas), usuarios demo, persistencia de `moderacion_estado`, SQL ejecutable del exportador AWS y poblado dummy dinámico + procedimientos PostgreSQL.
- `test_roles_chat_emergencias.py`: guardas de rol bilateral (`403`), chat sin teléfonos, confirmación `≤ 2 m`, stock de porciones y contador *"Estoy a salvo"*.
- `test_trabajos_e_historial.py`: micro-trabajos, historial verificable, gamificación (rangos + desbloqueo de medallas) y preferencias de notificación con emergencias obligatorias.
- `test_seguridad_auth.py`: rechazo de SVG/archivos > 5 MB, headers seguros, ocultamiento de datos sensibles y login PIN/HMAC.
- `test_ia_nlu_vigencia.py`: límites de palabra en NLU, Bedrock live + fallback, SageMaker sintético y vigencia horaria.
- `test_flujos_ws_dynamo.py`: flujo completo de alimento → match → calificación → reinicio, WebSocket liviano y repositorio DynamoDB simulado.

---

## 13. Estructura del Repositorio y Documentación Complementaria

```text
AWS_HACKATON_DIC_2026/
├── amplify.yml                        # Build automática del frontend en Amazon Amplify
├── start_local.ps1 / start_local.sh   # Scripts de arranque rápido local (Windows / Linux)
├── .github/workflows/ci.yml           # Pipeline CI (pytest + Vite build)
├── infra/
│   ├── template.yaml                  # Plantilla AWS SAM (API Gateway, Lambda, DynamoDB, S3, Cognito, IAM)
│   └── exports/                       # Artefactos generados para migración RDS/DynamoDB/Cognito/S3
├── backend/
│   ├── main.py                        # API FastAPI + WebSocket + Rekognition + S3 Presigned + Mangum
│   ├── requirements.txt               # Runtime liviano para AWS Lambda (< 250 MB)
│   ├── requirements-ml-local.txt      # Dependencias ML/test locales (scikit-learn, pandas, pytest)
│   ├── .samignore                     # Excluye .venv, tests, .joblib y BD local en `sam build`
│   ├── data/
│   │   ├── schema_aws.sql             # Esquema relacional oficial (15 tablas + índices + FKs)
│   │   ├── seed_dummy_procedures_postgres.sql  # Procedimientos almacenados PL/pgSQL dinámicos
│   │   └── seed_dummy_sqlite.sql      # Script SQL dinámico equivalente para SQLite 3
│   ├── ml/train_local_model.py        # Entrenamiento local GradientBoostingClassifier (2.500 registros)
│   ├── scripts/
│   │   ├── seed_dummy_db.py           # CLI de poblado dummy dinámico (SQLite / PostgreSQL)
│   │   └── export_to_aws.py           # Generador de bundle RDS + DynamoDB + Cognito + S3
│   ├── services/
│   │   ├── sagemaker_adapter.py       # SageMaker Endpoint -> joblib perezoso -> fallback heurístico
│   │   ├── bedrock/                   # Motor prescriptivo local + live.py (Converse API Nova Lite)
│   │   ├── gamificacion.py            # Motor de 5 rangos XP y 6 medallas desbloqueables
│   │   ├── repository.py              # Repositorio base + Haversine + notificaciones por preferencia
│   │   ├── repository_sqlite.py       # Persistencia SQLite 3 con FKs y auto-migraciones
│   │   ├── repository_dynamodb.py     # Persistencia Amazon DynamoDB
│   │   ├── auth.py                    # PIN PBKDF2-SHA256 + Bearer Token HMAC dinámico
│   │   └── ws_manager.py              # Difusión WebSocket liviana por categoría
│   └── tests/                         # 7 módulos · 32 pruebas automatizadas pytest
├── frontend/
│   ├── public/                        # icon.svg (logo vectorial BarrioVivo AI) y manifest.json
│   └── src/
│       ├── pages/                     # LoginPage.jsx, UberCommunityPage.jsx, ArquitectoAwsPage.jsx
│       ├── components/                # BrandLogo.jsx, SageMakerCard.jsx, BedrockCopilot.jsx, etc.
│       └── components/uber/           # VitrinaMedallas.jsx (Discord), TarjetaAlimento.jsx, tabs/...
└── docs/
    ├── MANUAL_TECNICO_LOCAL_Y_AWS.md  # Manual técnico completo (ER 15 tablas, SPs, local y AWS)
    ├── BarrioVivo_AI_Funcionalidades_Beneficios_y_PPT.docx  # Documento Word listo para PPT
    ├── PROPUESTA_VALOR_Y_BENEFICIOS_BARRIOVIVO_AI.md        # Análisis personas, negocio y 10 slides
    └── GUION_DEMO.md                  # Libreto cronometrado de presentación (4 min 30 s)
```

### Documentos de Referencia
- **[Manual Técnico Integral (Local + AWS + Modelo BD + SPs)](docs/MANUAL_TECNICO_LOCAL_Y_AWS.md)**
- **[Documento Word de Funcionalidades, Beneficios y Guía PPT (.docx)](docs/BarrioVivo_AI_Funcionalidades_Beneficios_y_PPT.docx)** · **[Versión Markdown](docs/PROPUESTA_VALOR_Y_BENEFICIOS_BARRIOVIVO_AI.md)**
- **[Guion Oficial de Presentación (4 min 30 s)](docs/GUION_DEMO.md)**

---

## Troubleshooting — Errores Frecuentes

| Síntoma | Causa | Solución |
| :--- | :--- | :--- |
| `python` redirige a Microsoft Store | Python no instalado o no en PATH | Instalar desde python.org marcando ✅ `Add Python to PATH`, luego abrir PowerShell nuevo |
| `aws` no se reconoce en PowerShell | AWS CLI no instalado | Instalar el MSI desde aws.amazon.com/cli y abrir PowerShell nuevo |
| `sam` no se reconoce en PowerShell | SAM CLI no instalado | Instalar el MSI desde la guía oficial de SAM CLI y abrir PowerShell nuevo |
| `AccessDeniedException` al llamar Bedrock | Modelo no habilitado en la cuenta | Ir a Bedrock → Model access → habilitar **Amazon Nova Lite** → esperar "Access granted" |
| `Retiro finalizado` en comidas demo | La hora local superó `disponible_hasta` del seed | Ejecutar `python backend/scripts/seed_dummy_db.py` o definir `NEXO_HORA_DEMO=18:30` |
| Error 401 al crear/editar en AWS | `NEXO_REQUIRE_AUTH=true` sin sesión activa | Iniciar sesión en `/login` para obtener el Bearer Token |
| Error 403 al aceptar un match | Usuario logueado es el solicitante, no el ofertante | Usar otra pestaña/incógnito con la cuenta del ofertante para aceptar |
| 404 al recargar `/arquitecto` en Amplify | Falta la regla SPA Rewrite en Amplify | Configurar la regla `200 (Rewrite)` → `/index.html` del Paso 7 |
| Límite 250 MB en `sam build` | `.venv/` o `.joblib` incluidos en el paquete | Verificar que existe `backend/.samignore` antes de ejecutar `sam build` |
| Bloqueo de `pip.exe` en Windows | Política Windows App Control / Smart App Control | Usar siempre `python -m pip install ...` en vez de `pip.exe` directamente |
| Puerto 8000 o 5173 ocupado en local | Instancia previa corriendo en segundo plano | `taskkill /F /T /PID <PID>` o usar `$env:API_PORT=8001` antes de `.\start_local.ps1` |
