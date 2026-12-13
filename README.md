# BarrioVivo AI — Copiloto Comunitario Inteligente (Reto 1 AWS)

> **Solución Serverless para el Reto 1 (Copilotos Inteligentes: Amazon SageMaker + Amazon Bedrock).**  
> Demuestra cómo transformar probabilidades numéricas frías de Machine Learning en emparejamientos vecinales deterministas, mensajes humanos cálidos y protocolos de resguardo en tiempo real, con una UX estilo **Uber / Uber Eats**.

---

## El Problema (Reto 1) y los 4 Flujos Comunitarios

Una probabilidad estadística aislada (ej. `prob_asistencia_mayor = 0.94`) no ayuda a una vecina mayor que no puede salir con lluvia. **BarrioVivo AI** cierra esa brecha conectando:

1. **Cuidado Mayor:** Acompañamiento, compras y recordatorios para adultos mayores con **Letra Grande (`min-height: 52px`)**, lectura en voz alta y **dictado por voz (`🎙️ Hablar pedido`)**.
2. **Mesa Compartida:** Rescate de excedentes de alimentos y comida casera estilo **Uber Eats**, con control automático de `porciones_disponibles`, `hora_limite_retiro`, **Presigned URLs privadas en S3** y moderación con **Amazon Rekognition**.
3. **Manos del Barrio & Trabajos Vecinales:** Banco de tiempo, oficios, herramientas y micro-trabajos con pago estimado e **historial verificable de calificaciones** antes de aceptar.
4. **Emergencias Comunitarias Seguras:** Confirmación en 2 pasos al enviar, banner minimizable con lectura en voz alta, botón **"Estoy a salvo"** y cierre comunitario en terreno (`≤ 2 m`).

---

## Arquitectura AWS Serverless

```mermaid
flowchart LR
    Web["Amazon Amplify<br/>React 18 + Vite + Leaflet + PWA"] -->|HTTPS REST + Bearer JWT| APIGW["Amazon API Gateway (HTTP API)"]
    Web <-->|"WebSocket /ws/barrio (local) / Polling 15s"| APIGW
    APIGW --> Lambda["AWS Lambda (Python 3.11 + FastAPI + Mangum)"]

    Lambda -->|1. Predicción contexto| SM["Amazon SageMaker<br/>(Endpoint + Fallback heurístico)"]
    Lambda -->|2. Redacción y NLU| BR["Amazon Bedrock<br/>(Converse API / Nova Lite)"]
    Lambda -->|3. Persistencia| DDB["Amazon DynamoDB / RDS Aurora"]
    Lambda -->|4. Fotos privadas| S3["Amazon S3<br/>(Presigned GET URLs)"]
    Lambda -->|5. Moderación segura| REK["Amazon Rekognition<br/>(DetectModerationLabels)"]
    Lambda -->|6. Auth vecinos| COG["Amazon Cognito User Pool"]
```

### Rutas y Artefactos Clave
- **`/` (Experiencia Vecino — Móvil + Desktop):** Login obligatorio en 1 clic, mapa a pantalla completa, Bottom-Sheet móvil (`z-index` ordenado para `375px`), chat privado en tiempo real (sin exponer teléfonos) y seguimiento en 4 pasos.
- **`/arquitecto` (Vista Arquitecto AWS):** Flujo visual **Paso 1 (Contexto + Geo) → Paso 2 (Amazon SageMaker) → Paso 3 (Amazon Bedrock)** con botón *"Ejecutar flujo completo de demo"*, Tablero de Impacto Comunitario en Vivo, métricas ML (dataset sintético de 2.500 registros) y exportador RDS/DynamoDB/Cognito/S3.
- **`infra/template.yaml`:** Plantilla AWS SAM completa (`ApiGateway`, `Lambda`, `DynamoDB`, `S3 privado`, `Cognito`, `SageMaker`, `Bedrock`, `Rekognition`).
- **Datos dummy dinámicos por hora:** Procedimientos almacenados PostgreSQL ([`backend/data/seed_dummy_procedures_postgres.sql`](backend/data/seed_dummy_procedures_postgres.sql)) + SQL/CLI SQLite local ([`backend/scripts/seed_dummy_db.py`](backend/scripts/seed_dummy_db.py)).
- **Manual Técnico Completo (BD + Dummy + Uso Local + Despliegue AWS):** ver [docs/MANUAL_TECNICO_LOCAL_Y_AWS.md](docs/MANUAL_TECNICO_LOCAL_Y_AWS.md).
- **Propuesta de Valor, Beneficios por Segmento y Guía PPT (Word + Markdown):** ver [docs/BarrioVivo_AI_Funcionalidades_Beneficios_y_PPT.docx](docs/BarrioVivo_AI_Funcionalidades_Beneficios_y_PPT.docx) y [docs/PROPUESTA_VALOR_Y_BENEFICIOS_BARRIOVIVO_AI.md](docs/PROPUESTA_VALOR_Y_BENEFICIOS_BARRIOVIVO_AI.md).
- **Libreto de presentación (4 min 30 s):** ver [docs/GUION_DEMO.md](docs/GUION_DEMO.md).

---

## Credenciales Ficticias de Prueba (Demo Local)

En `/login` puedes usar las tarjetas **"Probar la app en 1 clic"** o ingresar manualmente (PIN universal de demo: `1234`):

| Perfil en 1 clic | Nombre ficticio | Correo demo | Rol en el barrio |
| :--- | :--- | :--- | :--- |
| 👵 **Adulta Mayor** | Sra. Rosa Morales | `rosa.morales@barrio.cl` | Receptora de alimentación y acompañamiento |
| 🚗 **Vecino Voluntario** | Matías Fuentes | `matias.oficios@barrio.cl` | Vehículo, oficios técnicos y emergencias |
| 🍲 **Comercio / Solidario** | Carlos Riquelme | `carlos.cocina@barrio.cl` | Ofrece comidas caseras y apoyo vecinal |

*(Todos los datos, teléfonos, correos y ubicaciones son ficticios para fines de demostración).*

---

## Cómo Ejecutar en Local y Desplegar en AWS

### 1. Ejecución Local (Windows / Linux)
- **Windows:** `.\start_local.ps1`
- **Linux / macOS:** `./start_local.sh`
- **Instalación manual con ML local:**
  ```powershell
  pip install -r backend/requirements-ml-local.txt
  .\backend\.venv\Scripts\python.exe -m pytest backend/tests -v
  cd frontend; npm run build
  ```

### 2. Despliegue Serverless en AWS (Lambda liviana + Amazon Amplify)
`backend/requirements.txt` contiene únicamente el runtime ligero (`fastapi`, `mangum`, `boto3`, `pydantic`, sin `scikit-learn`/`pandas`) y `backend/.samignore` excluye `.venv/`, tests y datasets locales para cumplir holgadamente el límite de **250 MB** de AWS Lambda (con respaldo heurístico automático si no hay endpoint SageMaker activo):

```bash
# 1. Compilar y desplegar Backend Serverless (Lambda + API Gateway + DynamoDB + S3 + IAM)
sam build -t infra/template.yaml
sam deploy --guided
# Durante --guided, completa:
#   - NexoSecret: secreto aleatorio (>=16 caracteres) para firmar tokens Bearer
#   - CorsOrigins: URL pública de tu app en Amazon Amplify (ej. https://main.xxxx.amplifyapp.com)
#   - SageMakerEndpointName / BedrockModelId (por defecto us.amazon.nova-lite-v1:0)
```

**Frontend en Amazon Amplify Hosting (`amplify.yml` incluido en la raíz):**
1. Conecta el repositorio en **Amazon Amplify** (detectará automáticamente `amplify.yml` con `appRoot: frontend`).
2. Configura las variables de entorno en Amplify (ver `frontend/.env.example`):
   - `VITE_API_URL`: URL del output `NexoVecinalApiUrl` de `sam deploy` (sin barra final o con ella, el cliente la normaliza).
   - `VITE_DISABLE_WS`: `true` (evita intentos WebSocket sobre HTTP API y activa polling limpio cada 15s).
3. Agrega la regla **Rewrites and redirects** en Amplify para rutas SPA (`/login`, `/arquitecto`):
   - Source: `</^[^.]+$|\.(?!(css|gif|ico|jpg|js|png|txt|svg|woff|woff2|ttf|map|json)$)([^.]+$)/>` → Target: `/index.html` → Type: `200 (Rewrite)`.

---

## Variables de Entorno

| Variable | Por defecto | Descripción |
| :--- | :--- | :--- |
| `BEDROCK_MODE` | `local` | `live` invoca Amazon Bedrock `converse` con fallback automático al motor local |
| `BEDROCK_MODEL_ID` | `us.amazon.nova-lite-v1:0` | Inference Profile o Model ID en `bedrock-runtime` |
| `SAGEMAKER_ENDPOINT_NAME` | *(vacío)* | Endpoint en `sagemaker-runtime` (usa modelo local o heurística pura si falla) |
| `REKOGNITION_ENABLED` | `false` | `true` (o `UPLOADS_BUCKET` activo) valida fotos con `detect_moderation_labels` |
| `REPO_BACKEND` | `sqlite` | `sqlite` (local relacional FK), `json` o `dynamodb` (`ComunidadDynamoRepository`) |
| `UPLOADS_BUCKET` | *(vacío)* | Bucket S3 privado; genera Presigned GET URLs de 3600s en todos los endpoints |
| `NEXO_REQUIRE_AUTH` | `false` | `true` exige Bearer Token en endpoints mutantes (sin bloquear `/login`, `/me` ni `/demo-users`) |
| `NEXO_SECRET` | *(dev local)* | Secreto HMAC para tokens Bearer (**obligatorio en Lambda vía `infra/template.yaml`**) |
| `NEXO_DISABLE_DEMO_USERS` | `false` | `true` oculta las cuentas demo en `/api/auth/demo-users` |
