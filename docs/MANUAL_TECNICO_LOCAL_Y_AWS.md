# Manual Técnico Integral — BarrioVivo AI (Local + AWS)

> Guía completa de arquitectura, **modelo relacional de base de datos (15 tablas)**, **procedimientos almacenados y scripts de datos dummy dinámicos por hora**, **uso en entorno local** e **implementación paso a paso en AWS Serverless + RDS + Amplify**.

---

## Tabla de Contenidos

1. [Arquitectura General (Local vs. AWS)](#1-arquitectura-general-local-vs-aws)
2. [Modelo de Base de Datos Relacional (15 Tablas + FKs)](#2-modelo-de-base-de-datos-relacional-15-tablas--fks)
3. [Procedimientos Almacenados y Datos Dummy Dinámicos por Hora](#3-procedimientos-almacenados-y-datos-dummy-dinámicos-por-hora)
4. [Guía Completa de Uso Local (Windows y Linux/macOS)](#4-guía-completa-de-uso-local-windows-y-linuxmacos)
5. [Guía Paso a Paso de Implementación en AWS](#5-guía-paso-a-paso-de-implementación-en-aws)
6. [Referencia de Variables de Entorno y Endpoints Clave](#6-referencia-de-variables-de-entorno-y-endpoints-clave)
7. [Solución de Problemas Frecuentes (Troubleshooting)](#7-solución-de-problemas-frecuentes-troubleshooting)

---

## 1. Arquitectura General (Local vs. AWS)

**BarrioVivo AI** fusiona un motor de **Machine Learning predictivo** (Amazon SageMaker / `GradientBoostingClassifier` local con fallback heurístico) con **IA Generativa prescriptiva** (Amazon Bedrock `converse` API / Nova Lite), geolocalización **Haversine** y una interfaz móvil/escritorio estilo **Uber / Uber Eats**.

```mermaid
flowchart TB
    subgraph Cliente["Frontend (React 18 + Vite + Tailwind + Leaflet)"]
        UI_Vecino["/ (Vista Vecino: Mapa, Comida, Trabajos, Chat, Emergencias)"]
        UI_Login["/login (Acceso en 1 clic + PIN)"]
        UI_Arq["/arquitecto (Vista Arquitecto AWS: SageMaker -> Bedrock + KPIs)"]
    end

    subgraph EdgeAWS["Borde & Distribución (AWS)"]
        Amplify["Amazon Amplify Hosting<br/>(amplify.yml + Rewrite SPA 200)"]
        APIGW["Amazon API Gateway<br/>(HTTP API /{proxy+})"]
    end

    subgraph Compute["Backend API (Python 3.11 + FastAPI + Mangum)"]
        API["AWS Lambda / Uvicorn Local<br/>backend/main.py"]
        Auth["Auth Bearer HMAC / Cognito"]
        Repo["Capa Repositorio Intercambiable<br/>SQLite | JSON | DynamoDB"]
    end

    subgraph AI["Servicios de IA AWS"]
        SM["Amazon SageMaker<br/>(Endpoint + joblib local + Heurística)"]
        BR["Amazon Bedrock<br/>(us.amazon.nova-lite-v1:0)"]
        REK["Amazon Rekognition<br/>(DetectModerationLabels)"]
    end

    subgraph Data["Persistencia y Archivos"]
        SQLite["SQLite 3 Local<br/>backend/data/nexovecinal.db"]
        DDB["Amazon DynamoDB<br/>(ComunidadTable + 5 tablas escalamiento)"]
        RDS["Amazon RDS / Aurora PostgreSQL<br/>(schema_aws.sql + SPs PL/pgSQL)"]
        S3["Amazon S3 Privado<br/>(Presigned GET URLs 3600s)"]
        COG["Amazon Cognito User Pool"]
    end

    Cliente --> Amplify --> APIGW --> API
    API --> Auth --> COG
    API --> SM
    API --> BR
    API --> REK
    API --> S3
    API --> Repo
    Repo --> SQLite
    Repo --> DDB
    Repo -.->|"export_to_aws.py / psql"| RDS
```

### Equivalencia Local vs. AWS

| Componente | Entorno Local | Entorno AWS | Archivo clave |
| :--- | :--- | :--- | :--- |
| **Frontend Web/Móvil** | Vite Dev Server (`:5173`) | Amazon Amplify Hosting | `amplify.yml`, `frontend/` |
| **API Backend** | FastAPI + Uvicorn (`:8000`) | API Gateway HTTP API + AWS Lambda (`Mangum`) | `backend/main.py`, `infra/template.yaml` |
| **Base de Datos** | SQLite 3 (`nexovecinal.db`) con FK `ON` | Amazon DynamoDB (`REPO_BACKEND=dynamodb`) o RDS/Aurora PostgreSQL | `backend/data/schema_aws.sql` |
| **Datos Dummy Dinámicos** | `seed_dummy_sqlite.sql` + `seed_dummy_db.py` | Procedimientos almacenados `seed_dummy_procedures_postgres.sql` | `backend/scripts/seed_dummy_db.py` |
| **ML Predictivo** | `GradientBoostingClassifier` (`modelo_comunitario.joblib`) | Amazon SageMaker Endpoint + fallback heurístico | `backend/services/sagemaker_adapter.py` |
| **IA Generativa** | Motor prescriptivo estructurado local | Amazon Bedrock Converse (`us.amazon.nova-lite-v1:0`) | `backend/services/bedrock/live.py` |
| **Moderación de Fotos** | Validación binaria raster + marca `aprobada_local` | Amazon Rekognition (`DetectModerationLabels`) | `backend/main.py` |
| **Almacenamiento Fotos** | Disco local `/uploads/alimentos/` | Amazon S3 privado + Presigned GET URLs (3600s) | `backend/main.py` |
| **Tiempo Real** | WebSocket `/ws/barrio` | Polling automático 15 s (`VITE_DISABLE_WS=true`) | `frontend/src/App.jsx` |

---

## 2. Modelo de Base de Datos Relacional (15 Tablas + FKs)

El esquema oficial reside en [`backend/data/schema_aws.sql`](../backend/data/schema_aws.sql). Está diseñado en **SQL estándar compatible con SQLite 3 (local) y Amazon RDS / Aurora PostgreSQL (AWS)**, ordenado topológicamente para garantizar integridad referencial (`PRAGMA foreign_keys = ON` en SQLite y restricciones nativas en PostgreSQL).

### Diagrama Entidad-Relación (ER)

```mermaid
erDiagram
    barrios ||--o{ usuarios : "agrupa"
    barrios ||--o{ comercios : "contiene"

    usuarios ||--o{ voluntarios : "puede_ser"
    usuarios ||--o{ adultos_mayores : "puede_ser"
    usuarios ||--o{ comercios : "administra"
    usuarios ||--o{ ofertas_alimentos : "publica"
    usuarios ||--o{ ofertas_trabajo : "publica"
    usuarios ||--o{ solicitudes : "crea"
    usuarios ||--o{ matches : "solicita_o_atiende"
    usuarios ||--o{ mensajes_match : "envia"
    usuarios ||--o{ calificaciones : "evalua_o_recibe"
    usuarios ||--o{ emergencias : "reporta"
    usuarios ||--o{ emergencia_confirmaciones : "confirma_en_terreno"
    usuarios ||--o{ notificaciones : "recibe"

    comercios ||--o{ ofertas_alimentos : "origina"
    ofertas_alimentos ||--o{ matches : "genera"
    ofertas_alimentos ||--o{ notificaciones : "dispara"
    ofertas_trabajo ||--o{ matches : "postulacion"
    solicitudes ||--o{ matches : "coordina"
    solicitudes ||--o{ acciones_coordinadas : "registra"
    voluntarios ||--o{ matches : "asignado"
    voluntarios ||--o{ acciones_coordinadas : "ejecuta"
    matches ||--o{ mensajes_match : "contiene_chat"
    matches ||--o{ calificaciones : "origina_resena"
    matches ||--o{ acciones_coordinadas : "traza"
    emergencias ||--o{ emergencia_confirmaciones : "valida_cierre_2m"
    emergencias ||--o{ notificaciones : "alerta"

    barrios {
        TEXT id PK
        TEXT nombre
        TEXT comuna
        TEXT ciudad
        DOUBLE centro_lat
        DOUBLE centro_lng
    }
    usuarios {
        TEXT id PK
        TEXT barrio_id FK
        TEXT nombre
        TEXT email UK
        TEXT pin_hash
        INTEGER es_demo
        TEXT rol_demo
        DOUBLE lat
        DOUBLE lng
        TEXT necesidades_json
        TEXT capacidades_json
        DOUBLE rating
        INTEGER total_calificaciones
        INTEGER ayudas_completadas
    }
    ofertas_alimentos {
        TEXT id PK
        TEXT ofertante_id FK
        TEXT comercio_id FK
        TEXT titulo
        INTEGER cantidad_raciones
        INTEGER raciones_disponibles
        TEXT modalidad
        INTEGER precio_simbolico
        TEXT estado_alimento
        TEXT imagen_url
        TEXT moderacion_estado
        TEXT disponible_hasta
        TEXT estado
    }
    ofertas_trabajo {
        TEXT id PK
        TEXT publicado_por_id FK
        TEXT titulo
        TEXT categoria
        INTEGER pago_estimado
        TEXT modalidad_pago
        INTEGER requiere_historial_verificado
        TEXT estado
    }
    matches {
        TEXT id PK
        TEXT solicitud_id FK
        TEXT alimento_id FK
        TEXT trabajo_id FK
        TEXT solicitante_id FK
        TEXT voluntario_usuario_id FK
        TEXT voluntario_perfil_id FK
        TEXT pilar
        TEXT estado
        INTEGER distancia_metros
        TEXT roles_calificados_json
    }
    mensajes_match {
        TEXT id PK
        TEXT match_id FK
        TEXT remitente_id FK
        TEXT rol_remitente
        TEXT texto
        TEXT creado_en
    }
    emergencias {
        TEXT id PK
        TEXT reportado_por_usuario_id FK
        TEXT tipo
        TEXT titulo
        DOUBLE lat
        DOUBLE lng
        TEXT protocolo_json
        TEXT adultos_mayores_en_zona_json
        TEXT vecinos_a_salvo_json
        TEXT estado
    }
    emergencia_confirmaciones {
        TEXT id PK
        TEXT emergencia_id FK
        TEXT usuario_id FK
        DOUBLE lat
        DOUBLE lng
        DOUBLE distancia_metros
    }
```

### Diccionario de Tablas (15 Tablas)

| # | Tabla | PK / FKs principales | Propósito y reglas de negocio |
| :-: | :--- | :--- | :--- |
| 1 | `barrios` | PK `id` | Polígono/centro geográfico del barrio (`centro_lat`, `centro_lng`) usado como referencia Haversine por defecto. |
| 2 | `usuarios` | PK `id`, FK `barrio_id`, UK `email` | Perfiles duales (`necesidades_json` y `capacidades_json`), `pin_hash` (PBKDF2-HMAC-SHA256) y métricas de reputación (`rating`, `ayudas_completadas`). En la API pública se oculta `pin_hash` y se enmascara el correo (`r***@barrio.cl`). |
| 3 | `voluntarios` | PK `id`, FK `usuario_id` | Directorio operativo con habilidades (`gasfiteria`, `enfermeria`, `tutoria_escolar`), recursos y disponibilidad para emparejamiento del Copiloto. El `telefono` jamás se expone en el feed público. |
| 4 | `adultos_mayores` | PK `id`, FK `usuario_id` | Registro de resguardo con `dias_sin_contacto`, movilidad y `condicion_salud` (campo estrictamente privado: nunca sale en `GET /api/estado-comunidad`). |
| 5 | `comercios` | PK `id`, FKs `barrio_id`, `propietario_usuario_id` | Panaderías, verdulerías y almacenes locales con `horario_cierre` y excedente habitual para **Mesa Compartida**. |
| 6 | `ofertas_alimentos` | PK `id`, FKs `ofertante_id`, `comercio_id` | Feed estilo Uber Eats: `raciones_disponibles` (descuenta 1 al solicitar), `modalidad` (`gratis` / `bajo_costo`), `estado_alimento` (`lista_para_servir` / `cruda_insumos`), `disponible_hasta`, `imagen_url` (ruta local o `s3://...` resuelta a Presigned URL) y `moderacion_estado` (`aprobada_rekognition` / `aprobada_local`). |
| 7 | `ofertas_trabajo` | PK `id`, FK `publicado_por_id` | Micro-trabajos vecinales remunerados (`limpieza_canaletas`, `cuidado_ninos`, `clases_tutorias`, `mandados_hogar`, `jardineria`, `otros`), con `pago_estimado`, `modalidad_pago` y bandera `requiere_historial_verificado`. |
| 8 | `solicitudes` | PK `id`, FK `solicitante_usuario_id` | Necesidades abiertas por pilar (`Cuidado Mayor`, `Mesa Compartida`, `Manos del Barrio`), urgencia y coordenadas geográficas. |
| 9 | `matches` | PK `id`, FKs `solicitud_id`, `alimento_id`, `trabajo_id`, `solicitante_id`, `voluntario_usuario_id`, `voluntario_perfil_id` | Flujo bilateral en 4 pasos: `pendiente_aceptacion` → `aceptado` → `finalizado` (o `rechazado` con reasignación automática). Control estricto de rol: solo el ofertante/voluntario puede aceptar o rechazar (`403` si intenta el solicitante). |
| 10 | `mensajes_match` | PK `id`, FKs `match_id` (`ON DELETE CASCADE`), `remitente_id` | Chat interno privado dentro de cada match (`entregador` / `receptor`), evitando exponer teléfonos personales. |
| 11 | `calificaciones` | PK `id`, FKs `match_id`, `evaluador_id`, `evaluado_id` | Reputación bidireccional (1 a 5 estrellas + comentario) que alimenta el historial verificable (`GET /api/usuarios/{id}/historial`) y las insignias de confianza. |
| 12 | `emergencias` | PK `id`, FK `reportado_por_usuario_id` | Alertas urgentes en difusión general (`robo`, `incendio`, `nino_perdido`, `animal_perdido`), protocolo Bedrock (`protocolo_json`), adultos mayores en 1 km (`adultos_mayores_en_zona_json`) y contador seguro (`vecinos_a_salvo_json`). |
| 13 | `emergencia_confirmaciones` | PK `id`, FKs `emergencia_id` (`ON DELETE CASCADE`), `usuario_id` | Registro de validaciones presenciales en terreno exigiendo distancia Haversine estricta **≤ 2.0 m**; al alcanzar 2 confirmaciones distintas, cierra automáticamente la emergencia. |
| 14 | `notificaciones` | PK `id`, FKs `usuario_id` (`ON DELETE CASCADE`), `alimento_id`, `emergencia_id` | Alertas inteligentes por proximidad generadas al publicar comida o reportar emergencias. |
| 15 | `acciones_coordinadas` | PK `id`, FKs `match_id`, `solicitud_id`, `voluntario_perfil_id` | Bitácora de recomendaciones del copiloto ejecutadas desde la vista de coordinación. |

### Índices Definidos en `schema_aws.sql`
- `idx_usuarios_email` (`usuarios.email`)
- `idx_ofertas_estado` (`ofertas_alimentos.estado`)
- `idx_matches_estado` (`matches.estado`)
- `idx_emergencias_estado` (`emergencias.estado`)
- `idx_trabajos_estado` (`ofertas_trabajo.estado`)
- `idx_notificaciones_usuario` (`notificaciones.usuario_id`)
- `idx_mensajes_match_id` (`mensajes_match.match_id`)
- `idx_emg_conf_emergencia` (`emergencia_confirmaciones.emergencia_id`)

---

## 3. Procedimientos Almacenados y Datos Dummy Dinámicos por Hora

Para que las demostraciones siempre luzcan realistas **sin importar la hora del día** (evitando ofertas de comida vencidas o fechas antiguas), se implementó un sistema de poblado dinámico basado en el reloj real (`America/Santiago`):

### Artefactos de Poblado Dummy

1. **PostgreSQL / Amazon RDS (`backend/data/seed_dummy_procedures_postgres.sql`):**
   - `fn_hora_limite_hoy(p_ahora TIMESTAMP, p_minutos_delta INTEGER) RETURNS TEXT`: calcula la hora límite `HH:MM` sumando/restando minutos al reloj actual con tope seguro en `23:58` (evita saltos a `00:15` que invalidarían la vigencia intradía).
   - `PROCEDURE sp_limpiar_demo_nexovecinal()`: vacía las 15 tablas en orden topológico sin violar FKs.
   - `PROCEDURE sp_poblar_actores_barrio(p_ahora TIMESTAMP)`: carga barrio, 8 vecinos, 6 voluntarios, 4 adultos mayores (con `ultimo_contacto` relativo al día actual) y 3 comercios.
   - `PROCEDURE sp_poblar_actividad_dinamica_demo(p_ahora TIMESTAMP)`: detecta automáticamente la **franja horaria** (`manana` 06–11 h, `tarde` 12–18 h, `noche` 19–05 h), adapta el menú de alimentos al horario y genera timestamps relativos (`NOW() - INTERVAL '...'`) para alimentos, trabajos, solicitudes, matches, chat, calificaciones, emergencias, confirmaciones y notificaciones.
   - `PROCEDURE sp_poblar_demo_nexovecinal(p_timezone TEXT DEFAULT 'America/Santiago', p_limpiar BOOLEAN DEFAULT TRUE, p_hora_referencia TIMESTAMP DEFAULT NULL)`: procedimiento orquestador principal.
2. **SQLite 3 Local (`backend/data/seed_dummy_sqlite.sql`):**
   - Traducción 1:1 en SQL puro de SQLite usando `strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime', ...)` y tabla temporal `_demo_reloj` con la misma lógica de franjas y tope `23:58`.
3. **Ejecutor CLI Unificado (`backend/scripts/seed_dummy_db.py`):**
   - Permite poblar SQLite local, sincronizar `comunidad_db.json`, regenerar `infra/exports/` o invocar el procedimiento almacenado directamente en PostgreSQL/RDS.

### Comandos de Ejecución de Datos Dummy

**En local (SQLite + sincronización JSON + paquete AWS):**
```powershell
# Windows PowerShell
.\backend\.venv\Scripts\python.exe backend\scripts\seed_dummy_db.py --sync-json --export-aws
```
```bash
# Linux / macOS
./backend/.venv/bin/python backend/scripts/seed_dummy_db.py --sync-json --export-aws
```

**En Amazon RDS / Aurora PostgreSQL (vía `psql`):**
```bash
# 1. Crear esquema relacional (15 tablas + índices)
psql "$DATABASE_URL" -f backend/data/schema_aws.sql

# 2. Instalar los procedimientos almacenados y ejecutar poblado inicial
psql "$DATABASE_URL" -f backend/data/seed_dummy_procedures_postgres.sql

# 3. Re-ejecutar en cualquier momento (ej. 5 minutos antes de la presentación):
psql "$DATABASE_URL" -c "CALL sp_poblar_demo_nexovecinal('America/Santiago', TRUE);"

# Opcional: simular una hora específica (ej. 18:30):
psql "$DATABASE_URL" -c "CALL sp_poblar_demo_nexovecinal('America/Santiago', TRUE, TIMESTAMP '2026-12-12 18:30:00');"
```

### Catálogo de Datos Dummy Generados (59 Registros en 15 Tablas)

#### A. Credenciales Ficticias de Vecinos (PIN universal: `1234`)

| ID | Nombre ficticio | Correo demo | Rol / Perfil | Rating | Acceso 1 clic |
| :--- | :--- | :--- | :--- | :-: | :--- |
| `usr-01` | **Sra. Rosa Morales** | `rosa.morales@barrio.cl` | Adulta Mayor · Receptora (`es_demo=1`) | ★ 5.0 | 👵 Adulta Mayor |
| `usr-02` | **Carlos Riquelme** | `carlos.cocina@barrio.cl` | Vecino Voluntario · Cocinero (`es_demo=1`) | ★ 4.9 | 🍲 Comercio / Solidario |
| `usr-03` | **Doña Carmen Silva** | `huerto.carmen@barrio.cl` | Verdulería El Huerto (insumos crudos) | ★ 4.8 | — |
| `usr-04` | **Matías Fuentes** | `matias.oficios@barrio.cl` | Gasfíter/Eléctrico con vehículo | ★ 4.9 | 🚗 Vecino Voluntario |
| `usr-05` | **Camila Rojas** | `camila.salud@barrio.cl` | Enfermera comunitaria | ★ 5.0 | — |
| `usr-06` | **Sofía Herrera** | `sofia.profe@barrio.cl` | Profesora de matemáticas y tutorías | ★ 4.9 | — |
| `usr-07` | **Don Ernesto Tapia** | `ernesto.panaderia@barrio.cl` | Panadería La Espiga Dorada | ★ 4.8 | — |
| `usr-08` | **Javier Muñoz** | `javier.vecino@barrio.cl` | Mandados, jardinería y emergencias | ★ 4.7 | — |

#### B. Ofertas de Alimentos Dinámicas (5 Ofertas)

| ID | Oferta (adaptada según franja horaria) | Raciones | Modalidad | Ventana horaria relativa | Propósito en Demo |
| :--- | :--- | :-: | :--- | :--- | :--- |
| `alim-01` | Desayuno Tibio / Cazuela Almuerzo / Cazuela Cena Tibia | `4 / 5` | **GRATIS** · Lista | `Ahora + 90 min` (≤ 23:58) | Oferta principal lista para solicitar |
| `alim-02` | Canasta de Verduras y Zapallo Fresco | `6 / 6` | **BAJO COSTO ($1.000)** · Cruda | `Ahora + 120 min` (≤ 23:58) | Muestra precio simbólico e insumos crudos |
| `alim-03` | Marraquetas / Pan Artesanal / Rescate de Cierre | `2 / 5` | **GRATIS** · Lista | `Ahora + 55 min` (≤ 23:58) | Dispara etiqueta **"Últimas porciones"** |
| `alim-04` | Colaciones / Porotos con Riendas / Crema de Zapallo | `5 / 5` | **BAJO COSTO ($1.500)** · Lista | `Ahora + 150 min` (≤ 23:58) | Variedad de oferta vecinal |
| `alim-05` | Fruta Madura para Compota (Turno Anterior) | `3 / 4` | **GRATIS** · Cruda | `Ahora - 45 min` | Demuestra bloqueo **"Retiro finalizado"** |

#### C. Actividad Viva Complementaria
- **5 Micro-trabajos vecinales (`ofertas_trabajo`):** limpieza de canaletas (`$15.000`), cuidado de niños con historial verificado (`$18.000`), clases de matemáticas (`$10.000/h`), jardinería (`$14.000`) y mandados de farmacia (`$8.000`).
- **3 Matches bilaterales (`matches`) + 5 mensajes de chat (`mensajes_match`):** uno en `pendiente_aceptacion` (Rosa → Carlos), uno en `aceptado` en camino (Camila → Rosa, visible en tarjeta flotante sobre el mapa) y uno `finalizado` (Matías → Carmen).
- **6 Calificaciones históricas (`calificaciones`):** pueblan el modal **"Ver historial"** e insignias de confianza.
- **2 Emergencias (`emergencias`) + 1 confirmación `≤ 2 m` (`emergencia_confirmaciones`):** `emg-01` activa con **1/2 confirmaciones en terreno** (a `0.67 m`) y **2 vecinos a salvo**, lista para demostrar el cierre comunitario con solo un clic adicional a `≤ 2 m`.

---

## 4. Guía Completa de Uso Local (Windows y Linux/macOS)

### 4.1 Prerrequisitos — Instalación en Windows desde Cero

Verifica el estado de tu ambiente ejecutando esto en PowerShell:

```powershell
python --version; node --version; npm --version; aws --version; sam --version
```

Instala lo que falte en este orden:

#### Python 3.11
Requerido para el backend, el entrenamiento ML local y los tests. La versión 3.11.x garantiza paridad exacta con el runtime de AWS Lambda.

1. Descargar el instalador desde [python.org/downloads/release/python-3119](https://www.python.org/downloads/release/python-3119/) → **Windows installer (64-bit)**
2. Ejecutar el instalador. **Crítico:** marcar ✅ `Add Python to PATH` antes de hacer clic en Install
3. Cerrar y abrir una nueva ventana de PowerShell
4. Verificar: `python --version` → `Python 3.11.x`

> Si Windows App Control bloquea `pip.exe`, usa siempre `python -m pip install ...` en vez de `pip.exe` directamente.

#### Node.js (si `node --version` no responde)
Requerido para el frontend React + Vite.

1. Descargar desde [nodejs.org](https://nodejs.org/) → versión LTS
2. Verificar: `node --version` y `npm --version`

#### AWS CLI (para despliegue en AWS)
1. Descargar el MSI desde [aws.amazon.com/cli](https://aws.amazon.com/cli/) → "Windows x86_64 MSI"
2. Instalar y abrir PowerShell nuevo
3. Verificar: `aws --version`

#### SAM CLI (para despliegue en AWS)
1. Descargar el MSI desde [docs.aws.amazon.com/serverless-application-model](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html)
2. Instalar y abrir PowerShell nuevo
3. Verificar: `sam --version`

### 4.2 Inicio Rápido en 1 Comando

**Windows (PowerShell):**
```powershell
.\start_local.ps1
```

**Linux / macOS:**
```bash
chmod +x start_local.sh
./start_local.sh
```

El script automáticamente:
1. Verifica que los puertos `8000` (backend) y `5173` (frontend) estén libres.
2. Crea `backend/.venv` e instala `backend/requirements-ml-local.txt` (usando `python -m pip`).
3. Entrena el modelo ML local (`backend/ml/modelo_comunitario.joblib`, 2.500 registros sintéticos) si no existe.
4. Instala `frontend/node_modules` si falta y levanta FastAPI (`http://localhost:8000`) + Vite (`http://localhost:5173`).

### 4.3 Instalación y Arranque Manual Paso a Paso

```powershell
# 1. Crear entorno virtual Python e instalar dependencias completas (ML + tests)
python -m venv backend\.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements-ml-local.txt

# 2. Entrenar modelo predictivo local (genera dataset_comunidad.csv y modelo_comunitario.joblib)
.\backend\.venv\Scripts\python.exe backend\ml\train_local_model.py

# 3. Poblar BD local SQLite con datos dummy dinámicos adaptados a la hora actual
.\backend\.venv\Scripts\python.exe backend\scripts\seed_dummy_db.py --sync-json

# 4. Levantar Backend (Terminal 1)
Set-Location backend
.\.venv\Scripts\python.exe -m uvicorn main:app --host 0.0.0.0 --port 8000

# 5. Levantar Frontend (Terminal 2)
Set-Location frontend
npm install
npm run dev -- --host 0.0.0.0 --port 5173
```

*(Nota Windows: si Windows App Control bloquea `pip.exe`, usa siempre `.\backend\.venv\Scripts\python.exe -m pip ...`).*

### 4.4 Verificación Automática (Tests y Build)

```powershell
# Suite completa de pruebas backend (29+ tests: seguridad, SQLite, Rekognition, Presigned URLs, SAM, dummy)
.\backend\.venv\Scripts\python.exe -m pytest backend\tests -v

# Compilación de producción del frontend (React + Vite)
Set-Location frontend; npm run build
```

### 4.5 Recorrido Guiado de Pruebas en Local

1. **Login sin fricción (`http://localhost:5173/login`):** haz clic en cualquiera de las 3 tarjetas de acceso en 1 clic (ej. **👵 Adulta Mayor — Sra. Rosa Morales**).
2. **Explorar Comida y Accesibilidad (`/`):**
   - Revisa las ofertas vigentes con etiqueta `✓ Foto verificada segura`, porciones restantes y tiempo caminando.
   - Activa **Letra Grande** en la barra superior y prueba **🔊 Escuchar resumen**.
3. **Prueba Bilateral en 2 Pestañas (Match + Chat Privado):**
   - **Pestaña A (Sra. Rosa Morales):** solicita una porción de comida o revisa `match-demo-01` en la pestaña **En Curso** y envía un mensaje rápido (`¡Muchas gracias! 🙏`).
   - **Pestaña B (ventana incógnito como Carlos Riquelme, `carlos.cocina@barrio.cl` / PIN `1234`):** entra a **En Curso**, acepta el match (si Rosa intentara aprobar su propio pedido, el backend responde `403`), responde por chat y finaliza para probar la **calificación bidireccional**.
4. **Micro-Trabajos e Historial Verificable:** entra a la píldora **💼 Trabajos**, haz clic en **"Ver historial"** del ofertante para revisar sus calificaciones previas y postula a un trabajo.
5. **Emergencia y Cierre en Terreno (`≤ 2 m`):** en el banner rojo superior prueba **🛡️ Estoy a salvo**, luego **📍 Ir al punto (demo)** y **Confirmar control (≤ 2 m)** (con los datos dummy ya existe 1/2 confirmación, por lo que esta segunda cierra automáticamente la alerta).
6. **Vista Móvil (`375px`):** presiona `F12` en Chrome/Edge → `Ctrl + Shift + M` → elige **iPhone SE (375×667)** o accede desde tu celular en la misma Wi-Fi usando `http://<IP_LOCAL_DE_TU_PC>:5173`.
7. **Vista Arquitecto AWS (`http://localhost:5173/arquitecto`):** haz clic en **"Ejecutar flujo completo de demo"** para visualizar el paso a paso **Contexto + Geo → Amazon SageMaker → Amazon Bedrock**, los 4 KPIs en vivo, las métricas ML y el botón **"Generar Paquete AWS"**.

---

## 5. Guía Paso a Paso de Implementación en AWS

### 5.0 Costos Estimados (Cuenta Nueva con Capa Gratuita, Región us-east-1)

| Servicio | Uso en demo | Costo estimado/mes |
| :--- | :--- | :--- |
| AWS Lambda | < 1 M invocaciones/mes | **$0** (capa gratuita) |
| Amazon DynamoDB | < 25 GB almacenamiento | **$0** (capa gratuita) |
| Amazon S3 | Fotos de alimentos (~50 MB) | **~$0.01** |
| Amazon Bedrock Nova Lite | ~$0.00015/llamada (~500 tokens) | **~$0.05–$0.10** |
| Amazon Amplify Hosting | Build + hosting estático | **$0** (capa gratuita) |
| Amazon Rekognition | < 1.000 imágenes/mes | **$0** (capa gratuita) |
| **Total estimado** | | **< $1/mes** |

> **SageMaker:** Un endpoint real cuesta ~$0.10/hora mínimo (siempre encendido). Para demos, dejar `SageMakerEndpointName` vacío activa el fallback heurístico en Python puro sin costo adicional. El badge en `/arquitecto` mostrará `live-fallback-heuristico` en lugar de `live`, pero el comportamiento de la app es idéntico.

### 5.1 Prerrequisitos en tu Cuenta AWS

#### Configurar credenciales AWS CLI

```powershell
# 1. Crear Access Keys en la consola AWS:
#    - Ir a console.aws.amazon.com → tu nombre de usuario (arriba derecha) → Security credentials
#    - Bajar hasta "Access keys" → Create access key → elegir "CLI" → Next → Create
#    - Copiar el Access Key ID y el Secret Access Key (solo se muestran una vez)

# 2. Configurar AWS CLI:
aws configure
# AWS Access Key ID:     (pega tu key)
# AWS Secret Access Key: (pega tu secret)
# Default region name:   us-east-1
# Default output format: json

# 3. Verificar que la conexión funciona:
aws sts get-caller-identity
# Debe mostrar AccountId, UserId y Arn
```

#### Habilitar Amazon Bedrock Nova Lite

1. Ir a [console.aws.amazon.com/bedrock](https://console.aws.amazon.com/bedrock) (asegúrate de estar en región **us-east-1**)
2. Menú izquierdo → **Model access** → **Modify model access**
3. Marcar ✅ **Amazon Nova Lite** → **Save changes**
4. Esperar ~2 minutos hasta que el estado diga **Access granted**

#### Verificar empaquetado liviano (< 250 MB)

- `backend/requirements.txt` contiene únicamente dependencias runtime (`fastapi`, `uvicorn`, `pydantic`, `python-multipart`, `mangum`, `boto3`, `httpx`), dejando `scikit-learn`/`pandas` fuera en `requirements-ml-local.txt`.
- `backend/.samignore` excluye `.venv/`, `tests/`, `*.joblib`, `dataset_comunidad.csv` y `nexovecinal.db`.

### 5.2 Paso 1 — Despliegue del Backend Serverless (AWS SAM)

```powershell
# Desde la raíz del repositorio:
sam build -t infra/template.yaml
sam deploy --guided
```

**Valores recomendados durante `sam deploy --guided`:**

| Parámetro SAM | Valor recomendado | Descripción |
| :--- | :--- | :--- |
| `Stack Name` | `barriovivo-prod` | Nombre del stack CloudFormation |
| `AWS Region` | `us-east-1` | Región con Bedrock Nova Lite + Rekognition |
| `EnvironmentName` | `prod` | Sufijo de tablas DynamoDB, S3 y Cognito |
| `RepoBackend` | `dynamodb` | Motor serverless activo en Lambda |
| `SageMakerEndpointName` | *(dejar vacío)* | Sin endpoint: Lambda usa fallback heurístico automático sin costo |
| `BedrockModelId` | `us.amazon.nova-lite-v1:0` | Inference Profile de Amazon Nova Lite |
| `CorsOrigins` | *(dejar vacío por ahora)* | Se actualiza después del despliegue de Amplify |
| `NexoSecret` | Cadena aleatoria ≥ 16 chars | Secreto HMAC para tokens Bearer (`NoEcho: true`) |
| `DisableDemoUsers` | `false` *(hackatón)* | Controla visibilidad de `/api/auth/demo-users` |
| `DemoClockTime` | `18:30` *(hackatón 24/7)* | Fija reloj demo para jueces o usa `''` para reloj real |

Al terminar, anota los **Outputs** de CloudFormation:
- `NexoVecinalApiUrl` (ej. `https://abc123xyz.execute-api.us-east-1.amazonaws.com/`)
- `AlimentosBucketName` (ej. `nexovecinal-alimentos-prod-123456789012`)
- `ComunidadTableName` (ej. `nexovecinal-comunidad-prod`)
- `UserPoolId` y `UserPoolClientId`

### 5.3 Paso 2 — Subir Imágenes Base a Amazon S3 Privado

El bucket S3 creado por SAM bloquea 100 % el acceso público (`PublicAccessBlockConfiguration`). Las fotos nuevas subidas desde la app pasan por **Amazon Rekognition** (`DetectModerationLabels`), se guardan como `s3://<bucket>/alimentos/...` y se entregan al navegador con **Presigned GET URLs** válidas por 3600 s.

Para sincronizar las ilustraciones de muestra al bucket:
```powershell
aws s3 sync backend/uploads/alimentos/ s3://<AlimentosBucketName>/alimentos/
```

### 5.4 Paso 3 — Poblado de Datos en AWS (DynamoDB y/o RDS PostgreSQL)

#### Opción A: Amazon DynamoDB (activo por defecto en `infra/template.yaml`)
- **Arranque automático:** La primera petición contra Lambda detecta `ComunidadTable` vacía y siembra automáticamente desde `backend/data/comunidad_db.seed.json`.
- **Cargar los 59 datos dummy dinámicos en DynamoDB:**
  ```bash
  # 1. Generar los datos dummy dinámicos en local + export AWS
  python backend/scripts/seed_dummy_db.py --sync-json --export-aws

  # 2. (Opcional) Cargar las tablas dedicadas de escalamiento vía BatchWriteItem:
  aws dynamodb batch-write-item --request-items file://infra/exports/dynamodb_batch_write.json
  ```

#### Opción B: Amazon RDS / Aurora PostgreSQL (con Procedimientos Almacenados)
Si aprovisionas una instancia PostgreSQL 14+ en Amazon RDS / Aurora Serverless v2:
```bash
export DATABASE_URL="postgresql://<usuario>:<password>@<rds-endpoint>:5432/nexovecinal"

# 1. Crear las 15 tablas + índices + claves foráneas
psql "$DATABASE_URL" -f backend/data/schema_aws.sql

# 2. Instalar y ejecutar los procedimientos almacenados dinámicos por hora
psql "$DATABASE_URL" -f backend/data/seed_dummy_procedures_postgres.sql

# O desde Python:
python backend/scripts/seed_dummy_db.py --postgres-url "$DATABASE_URL" --timezone America/Santiago
```

### 5.5 Paso 4 — Amazon SageMaker y Amazon Bedrock

#### Amazon Bedrock (`BEDROCK_MODE=live`)
Ya queda conectado automáticamente en Lambda con el permiso IAM `bedrock:InvokeModel` sobre `foundation-model/*` e `inference-profile/*`. Ante cualquier fallo de cuota o región, registra traza completa en **AWS CloudWatch Logs** (`logger.exception`) y aplica fallback determinista al motor local sin interrumpir la demo.

#### Amazon SageMaker — Los 3 modos de inferencia ML

El adaptador `backend/services/sagemaker_adapter.py` intenta los modos en este orden de prioridad:

| Modo | Cuándo se activa | Costo | Badge en `/arquitecto` |
| :--- | :--- | :--- | :--- |
| **1. Endpoint real SageMaker** | `SAGEMAKER_ENDPOINT_NAME` tiene valor y el endpoint está activo | ~$0.10/hora mínimo | `LIVE` |
| **2. Modelo joblib local** | No aplica en Lambda (filesystem read-only) | $0 | `local` |
| **3. Fallback heurístico** | `SAGEMAKER_ENDPOINT_NAME` vacío **o** endpoint inactivo | **$0** | `live-fallback-heuristico` |

**Para demos y hackatones:** dejar `SageMakerEndpointName` vacío durante `sam deploy --guided`. El sistema usa el modo 3 automáticamente. Las probabilidades resultantes (`Cuidado Mayor`, `Mesa Compartida`, `Manos del Barrio`) son equivalentes a las del modelo entrenado y la experiencia de usuario es idéntica.

Si en el futuro quieres activar un endpoint real:
1. Entrenar y desplegar el modelo en SageMaker bajo el nombre `nexovecinal-predictivo-prod`
2. Re-desplegar con: `sam deploy --parameter-overrides SageMakerEndpointName=nexovecinal-predictivo-prod`

### 5.6 Paso 5 — Despliegue del Frontend en Amazon Amplify Hosting

1. En la consola de **Amazon Amplify**, elige **Create new app → GitHub** y selecciona este repositorio y la rama `main`.
2. Amplify detectará automáticamente [`amplify.yml`](../amplify.yml) (`appRoot: frontend`, `npm ci`, `npm run build`, `dist/`).
3. En **Hosting → Environment variables**, define:
   - `VITE_API_URL` = `<NexoVecinalApiUrl>` (sin barra final o con ella; `api.js` la normaliza automáticamente).
   - `VITE_DISABLE_WS` = `true` (desactiva intentos WebSocket sobre HTTP API y deja polling limpio cada 15 s).
4. En **Hosting → Rewrites and redirects**, agrega esta regla obligatoria para React Router (`/login`, `/arquitecto`):
   - **Source address:** `</^[^.]+$|\.(?!(css|gif|ico|jpg|js|png|txt|svg|woff|woff2|ttf|map|json)$)([^.]+$)/>`
   - **Target address:** `/index.html`
   - **Type:** `200 (Rewrite)`
5. Una vez publicada la URL de Amplify (ej. `https://main.d1234abcd.amplifyapp.com`), actualiza `CorsOrigins` en SAM si usaste un valor provisional:
   ```bash
   sam deploy --parameter-overrides CorsOrigins=https://main.d1234abcd.amplifyapp.com
   ```

### 5.7 Paso 6 — Verificación Post-Despliegue y Limpieza de Costos

```bash
# 1. Salud del API en Lambda
curl -s https://<API_URL>/health
# Esperado: {"status":"ok"}

# 2. Usuarios demo disponibles (no bloqueado por NEXO_REQUIRE_AUTH=true)
curl -s https://<API_URL>/api/auth/demo-users

# 3. Login + token Bearer + verificar estado
TOKEN=$(curl -s -X POST https://<API_URL>/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"rosa.morales@barrio.cl","pin":"1234"}' | jq -r .token)
curl -s -H "Authorization: Bearer $TOKEN" https://<API_URL>/api/auth/me

# 4. Revisar logs en tiempo real de Bedrock / SageMaker / Rekognition
sam logs -n NexoVecinalApiFunction --stack-name nexovecinal-ai-prod --tail
```

**Para eliminar todos los recursos al finalizar la hackatón y evitar costos:**
```bash
aws s3 rm s3://<AlimentosBucketName> --recursive
sam delete --stack-name nexovecinal-ai-prod
```

---

## 6. Referencia de Variables de Entorno y Endpoints Clave

### Variables de Entorno Backend (`backend/.env.example`)

| Variable | Local por defecto | AWS SAM (`template.yaml`) | Función |
| :--- | :--- | :--- | :--- |
| `REPO_BACKEND` | `sqlite` | `dynamodb` | Motor de persistencia (`sqlite`, `json`, `dynamodb`) |
| `BEDROCK_MODE` | `local` | `live` | Habilita invocación real de Amazon Bedrock `converse` |
| `BEDROCK_MODEL_ID` | `us.amazon.nova-lite-v1:0` | `!Ref BedrockModelId` | Model ID o Inference Profile en Bedrock |
| `SAGEMAKER_ENDPOINT_NAME` | *(vacío)* | `!Ref SageMakerEndpointName` | Endpoint real en `sagemaker-runtime` |
| `REKOGNITION_ENABLED` | `false` | `'true'` | Valida fotos subidas con `DetectModerationLabels` |
| `UPLOADS_BUCKET` | *(vacío)* | `!Ref AlimentosUploadsBucket` | Bucket S3 privado con Presigned GET URLs (3600 s) |
| `CORS_ORIGINS` | `http://localhost:5173,...` | `!Ref CorsOrigins` | Orígenes HTTP/CORS permitidos |
| `NEXO_REQUIRE_AUTH` | `false` | `'true'` | Exige Bearer Token en todos los endpoints mutantes |
| `NEXO_SECRET` | *(dev fallback)* | `!Ref NexoSecret` | Clave secreta HMAC para firmar/validar tokens |
| `NEXO_DISABLE_DEMO_USERS` | `false` | `!Ref DisableDemoUsers` | Desactiva `/api/auth/demo-users` en producción real |
| `NEXO_TIMEZONE` | `America/Santiago` | `America/Santiago` | Zona horaria de vigencia de ofertas de comida |
| `NEXO_HORA_DEMO` | *(vacío)* | `18:30` (configurable) | Reloj fijo opcional `HH:MM` para evaluaciones 24/7 |

### Endpoints REST Principales

- **Salud y Auth:** `GET /health`, `GET /api/auth/demo-users`, `POST /api/auth/login`, `GET /api/auth/me`
- **Estado y Usuarios:** `GET /api/estado-comunidad`, `GET/POST /api/usuarios`, `GET /api/usuarios/{id}/historial`
- **Alimentos (Uber Eats):** `GET/POST /api/alimentos`, `POST /api/alimentos/{id}/solicitar`
- **Micro-Trabajos:** `GET/POST /api/trabajos`, `POST /api/trabajos/{id}/postular`
- **Matches y Chat:** `GET /api/matches`, `POST /api/matches/proponer`, `POST /api/matches/{id}/responder`, `POST /api/matches/{id}/finalizar`, `GET/POST /api/matches/{id}/mensajes`
- **Calificaciones:** `POST /api/calificaciones`
- **Emergencias:** `GET/POST /api/emergencias`, `POST /api/emergencias/{id}/estoy-a-salvo`, `POST /api/emergencias/{id}/confirmar-control`, `POST /api/emergencias/{id}/resolver`
- **Copiloto IA & Export AWS:** `POST /api/simular-copiloto`, `POST /api/pedido-libre`, `POST /api/requerimientos`, `POST /api/coordinar-accion`, `GET /api/export/aws-resumen`, `POST /api/export/aws-generar`, `POST /api/demo/reiniciar`

---

## 7. Solución de Problemas Frecuentes (Troubleshooting)

| Síntoma | Causa probable | Solución |
| :--- | :--- | :--- |
| **`python` redirige a Microsoft Store** | Python no instalado o no en PATH | Instalar desde python.org marcando ✅ `Add Python to PATH`, luego abrir PowerShell nuevo |
| **`aws` no se reconoce en PowerShell** | AWS CLI no instalado | Instalar el MSI desde aws.amazon.com/cli y abrir PowerShell nuevo |
| **`sam` no se reconoce en PowerShell** | SAM CLI no instalado | Instalar el MSI desde la guía oficial de SAM CLI y abrir PowerShell nuevo |
| **`AccessDeniedException` al llamar Bedrock** | Modelo no habilitado en la cuenta | Ir a Bedrock → Model access → habilitar **Amazon Nova Lite** → esperar "Access granted" |
| **`Retiro finalizado` en comidas demo** | La hora local actual superó `disponible_hasta` del seed base. | Ejecuta `python backend/scripts/seed_dummy_db.py` (recalcula horas futuras al instante) o define `NEXO_HORA_DEMO=18:30`. |
| **Error 401 al crear/editar en AWS** | `NEXO_REQUIRE_AUTH=true` activo y sin sesión iniciada. | Inicia sesión en `/login` para obtener el `Bearer Token` (o verifica que `NEXO_SECRET` sea estable en Lambda). |
| **Error 403 al aceptar un match** | El usuario logueado es el **solicitante**, no el ofertante/voluntario. | Abre otra pestaña/incógnito con la cuenta del ofertante/voluntario (ej. Carlos Riquelme) para aceptar. |
| **Error 403 en `Confirmar control (≤ 2 m)`** | El punto activo del mapa está a más de 2 metros de la emergencia. | Usa **📍 Ir al punto (demo)** o acércate al marcador exacto en el mapa antes de confirmar. |
| **404 al recargar `/arquitecto` en Amplify** | Falta la regla SPA Rewrite en Amazon Amplify. | Configura la regla `200 (Rewrite)` → `/index.html` indicada en la Sección 5.6. |
| **Bloqueo de `pip.exe` en Windows** | Política de Windows App Control / Smart App Control. | Ejecuta siempre `.\backend\.venv\Scripts\python.exe -m pip install ...` en vez de `pip.exe`. |
| **Puerto 8000 o 5173 ocupado** | Instancia previa corriendo en segundo plano. | Libera con `taskkill /F /T /PID <PID>` o usa `$env:API_PORT=8001; $env:WEB_PORT=5174; .\start_local.ps1`. |
| **Límite de 250 MB en `sam build`** | Carpeta `.venv/` o `.joblib` copiada a la build. | Verifica que exista `backend/.samignore` y usa `sam build -t infra/template.yaml`. |
