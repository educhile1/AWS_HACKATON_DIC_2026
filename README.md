# NexoVecinal AI — Copiloto Comunitario de Apoyo Mutuo

> **MVP Funcional Local + Arquitectura Cloud AWS** que combina Machine Learning predictivo (**Amazon SageMaker**), IA Generativa prescriptiva (**Amazon Bedrock**) y una interfaz estilo **Uber / Uber Eats** en tiempo real.

---

## El Problema y los 3 Pilares

| Pilar | Objetivo | Ejemplos de acción |
| :--- | :--- | :--- |
| **1. Cuidado Mayor** | Acompañamiento, compras y recordatorios para adultos mayores | Retiro de medicamentos, visita preventiva por lluvia/frío, lectura en voz alta y Letra Grande |
| **2. Mesa Compartida** | Rescate de excedentes en comercios y comida casera vecinal | Ofertas con foto real, vigencia (`disponible_hasta`), `GRATIS` o `BAJO COSTO` y notificaciones cercanas |
| **3. Manos del Barrio** | Banco gratuito de tiempo, oficios y préstamo de artículos | Gasfitería, electricidad, tutorías escolares, préstamo de herramientas/artículos médicos |

*(Excepción comunitaria: **Emergencias de robo, incendio, niños/animales perdidos** se difunden en general a todo el barrio sin esperar match, priorizando el resguardo de adultos mayores en la zona).*

---

## Arquitectura (Local → AWS Cloud)

```mermaid
flowchart LR
    U[Vecino / Coordinador\nReact + Vite + Leaflet + PWA] -->|REST + Bearer Token| API[FastAPI + Mangum\n→ API Gateway + AWS Lambda]
    U <-->|Eventos livianos /ws/barrio| API
    API --> SM[sagemaker_adapter.py\nGBDT / invoke_endpoint\n→ Amazon SageMaker]
    API --> DB[repository.py / DynamoDB\n→ Amazon DynamoDB]
    API --> S3[uploads / S3 + Rekognition\n→ Amazon S3]
    SM -->|Probabilidades| BR[services/bedrock/\nConverse API + Fallback\n→ Amazon Bedrock]
    DB -->|Contexto filtrado Haversine| BR
```

### Rutas de la Aplicación
- **`/` (Experiencia Vecino — Estilo Uber / Uber Eats + PWA):** Mapa a pantalla completa con clustering, animaciones de ruta en vivo, sincronización WebSocket (`/ws/barrio`) con respaldo por polling, buscador de calles + GPS, roles duales, tarjetas de alimentos con foto y vigencia, alertas urgentes con audio/voz y calificaciones bidireccionales.
- **`/arquitecto` (Vista Arquitecto AWS — Carga diferida `React.lazy`):** 3 Escenarios Demo, Salida Cruda SageMaker, Prompt Bedrock, métricas ML y botón **Reiniciar Demo**.
- **`infra/template.yaml` (AWS SAM):** Despliegue serverless en API Gateway + Lambda (`main.handler` con Mangum) + DynamoDB (`REPO_BACKEND=dynamodb`) + S3 (`UPLOADS_BUCKET`) + IAM para SageMaker, Bedrock y Rekognition.
- **Guion de 3 minutos:** ver [docs/GUION_DEMO.md](docs/GUION_DEMO.md).

---

## Seguridad, Privacidad y Transparencia ML

- **Privacidad pública:** `GET /api/estado-comunidad` y `/api/usuarios` nunca exponen teléfonos personales, condiciones de salud, hashes de PIN ni correos completos (se enmascaran como `r***@barrio.cl`).
- **Subida segura de imágenes:** `POST /api/alimentos` rechaza `.svg` y archivos no raster o mayores a 5 MB; `/uploads/*` responde con `X-Content-Type-Options: nosniff` y `Content-Security-Policy`.
- **Sesión ligera:** Acceso con correo + PIN (demo: `1234` para los 5 vecinos precargados) usando token firmado PBKDF2/HMAC (`NEXO_REQUIRE_AUTH=true` en producción; en AWS reemplazable por Amazon Cognito JWT authorizer).
- **Transparencia del modelo ML:** Las métricas mostradas en `/arquitecto` provienen de un **dataset sintético de 2.500 registros** generado con reglas conocidas (`backend/ml/train_local_model.py`). En producción se reentrena con datos históricos reales en Amazon SageMaker.

---

## Variables de Entorno

| Variable | Por defecto | Descripción |
| :--- | :--- | :--- |
| `BEDROCK_MODE` | `local` | `live` invoca Amazon Bedrock `converse` con fallback automático al motor local |
| `BEDROCK_MODEL_ID` | `anthropic.claude-3-5-sonnet-20240620-v1:0` | Modelo usado por `bedrock-runtime` |
| `SAGEMAKER_ENDPOINT_NAME` | *(vacío)* | Si se define, invoca endpoint real en `sagemaker-runtime` (con fallback local) |
| `REPO_BACKEND` | `json` | `json` (seed local) o `dynamodb` (`ComunidadDynamoRepository`) |
| `COMUNIDAD_TABLE` | `nexovecinal-comunidad-prod` | Tabla DynamoDB cuando `REPO_BACKEND=dynamodb` |
| `UPLOADS_BUCKET` | *(vacío)* | Bucket S3 para fotos subidas; vacío usa disco local |
| `CORS_ORIGINS` | `http://localhost:5173,...` | Orígenes CORS permitidos separados por coma |
| `NEXO_REQUIRE_AUTH` | `false` | `true` exige `Authorization: Bearer` en endpoints mutantes |
| `NEXO_SECRET` | *(clave dev)* | Secreto HMAC para firmar tokens (**cambiar obligatoriamente en producción**) |
| `NEXO_HORA_DEMO` | *(hora real)* | Formato `HH:MM` para simular horarios en demos de vigencia |

---

## Cómo Ejecutar, Probar y Desplegar

- **Arranque automático (Windows):** `.\start_local.ps1` (o `API_PORT=8001 WEB_PORT=5174 .\start_local.ps1`).
- **Arranque automático (Linux/macOS):** `./start_local.sh`.
- **Instalación manual backend local (con entrenamiento ML):**
  ```powershell
  pip install -r backend/requirements-ml-local.txt
  ```
- **Empaquetado Serverless en AWS (Lambda liviano < 50 MB con `requirements.txt`):**
  ```bash
  sam build -t infra/template.yaml
  sam deploy --guided
  ```
- **Reiniciar datos de demo:** Botón **Reiniciar Demo** en Perfil / `/arquitecto` o `POST /api/demo/reiniciar` (restaura `backend/data/comunidad_db.json` desde `comunidad_db.seed.json`).
- **Ejecutar pruebas automatizadas (`pytest`):**
  ```powershell
  .\backend\.venv\Scripts\python.exe -m pytest backend/tests -q
  ```
- **Compilar frontend:**
  ```powershell
  cd frontend; npm run build
  ```
