# NexoVecinal AI — Copiloto Comunitario de Apoyo Mutuo

> **MVP Funcional Local** diseñado con arquitectura desacoplada lista para migrar a **AWS Lambda + Amazon SageMaker + Amazon Bedrock + Amazon DynamoDB**.

---

## El Problema

En los barrios existen recursos, buenas intenciones y necesidades urgentes al mismo tiempo, pero desconectados:
- **Adultos mayores** que pasan días sin contacto o no pueden salir a la farmacia cuando llueve.
- **Comercios de barrio** (panaderías, verdulerías, almacenes) que al cierre desechan alimentos frescos por falta de logística rápida.
- **Vecinos con oficios y herramientas** dispuestos a ayudar en un banco de tiempo, pero sin un coordinador inteligente que los conecte con quien lo necesita.

**NexoVecinal AI** resuelve esta desconexión combinando **Machine Learning predictivo** (para anticipar la demanda antes de que sea una crisis) con **IA Generativa prescriptiva** (para traducir probabilidades frías en planes humanos, emparejamientos concretos y mensajes listos para enviar por WhatsApp).

---

## Los 3 Pilares en un Solo Flujo

| Pilar | Objetivo | Ejemplos de acción |
| :--- | :--- | :--- |
| **1. Cuidado Mayor** | Acompañamiento, compras y recordatorios para adultos mayores | Retiro de medicamentos, control preventivo por lluvia o frío, seguimiento tras días sin contacto |
| **2. Mesa Compartida** | Rescate de excedentes de alimentos en comercios hacia familias/comedores | Retiro de pan, frutas, verduras y lácteos antes de la hora de cierre |
| **3. Manos del Barrio** | Banco gratuito de tiempo, oficios y préstamo de herramientas/artículos médicos | Gasfitería, electricidad, tutorías escolares, préstamo de taladro, andador o silla de ruedas |

---

## Arquitectura (Local → AWS Cloud)

### Diagrama Mermaid

```mermaid
flowchart LR
    U[Vecino / Coordinador\nReact + Vite + Tailwind] -->|REST JSON| API[FastAPI / Uvicorn\n→ AWS API Gateway + Lambda]
    API --> SM[sagemaker_adapter.py\nGradientBoostingClassifier\n→ Amazon SageMaker Endpoint]
    API --> DB[repository.py\ncomunidad_db.json\n→ Amazon DynamoDB]
    SM -->|Probabilidades numéricas| BR[bedrock_adapter.py\nPlan prescriptivo + NLU\n→ Amazon Bedrock Converse API]
    DB -->|Voluntarios, Comercios, Mayores| BR
    BR -->|Tarjetas cálidas + WhatsApp| API
```

### Diagrama ASCII y Mapeo de Migración AWS

```text
+-------------------------------------------------------------------+
| FRONTEND (frontend/ - React + Vite + Tailwind + Lucide)           |
|  - Escenarios 1-clic  - Modo Lectura Fácil  - Pedido Libre NLU    |
+---------------------------------+---------------------------------+
                                  | HTTP REST (:8000)
                                  v
+-------------------------------------------------------------------+
| BACKEND (backend/main.py - FastAPI -> AWS Lambda + API Gateway)   |
|                                                                   |
|  1. sagemaker_adapter.py ---------> Amazon SageMaker Endpoint     |
|     (modelo_comunitario.joblib)     (inferencia predictiva GBDT)  |
|                                                                   |
|  2. repository.py ----------------> Amazon DynamoDB               |
|     (data/comunidad_db.json)        (voluntarios/comercios/casos) |
|                                                                   |
|  3. bedrock_adapter.py -----------> Amazon Bedrock (Converse API) |
|     (traducción humana + WhatsApp)  (BEDROCK_MODE=live + boto3)   |
+-------------------------------------------------------------------+
```

---

## Estructura del Proyecto

```text
AWS_HACKATON_DIC_2026/
├── backend/
│   ├── data/
│   │   └── comunidad_db.json         # 6 voluntarios, 4 adultos mayores, 3 comercios, 3 solicitudes
│   ├── ml/
│   │   ├── train_local_model.py      # Genera 2.500 registros y entrena GradientBoostingClassifier
│   │   ├── dataset_comunidad.csv     # Generado al entrenar (2.500 filas)
│   │   └── modelo_comunitario.joblib # Artefacto ML serializado
│   ├── services/
│   │   ├── repository.py             # Simulación DynamoDB sobre JSON
│   │   ├── sagemaker_adapter.py      # Inferencia predictiva local
│   │   └── bedrock_adapter.py        # Copiloto prescriptivo + NLU multi-pilar (+ bloque boto3)
│   ├── main.py                       # API REST FastAPI
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/               # Header, ScenarioBar, ContextControls, SageMakerCard, BedrockCopilot, CommunityDirectory
│   │   ├── data/escenarios.js        # 3 Escenarios de Demo y ejemplos
│   │   ├── services/api.js           # Cliente HTTP hacia FastAPI
│   │   ├── App.jsx
│   │   └── index.css                 # Tailwind + Modo Lectura Fácil
│   └── package.json
├── start_local.sh                    # Arranque automático Linux/macOS/Git Bash
├── start_local.ps1                   # Arranque automático Windows PowerShell
└── README.md
```

---

## Cómo Ejecutar en Local

### Requisitos previos
- **Python 3.11+**
- **Node.js 18+** y **npm**

### Opción A: Script automático

- **Linux / macOS / Git Bash:**
  ```bash
  chmod +x start_local.sh
  ./start_local.sh
  ```
- **Windows PowerShell:**
  ```powershell
  .\start_local.ps1
  ```

El script entrena el modelo ML si aún no existe, levanta FastAPI en `http://localhost:8000` y Vite en `http://localhost:5173`.

### Opción B: Ejecución manual paso a paso

1. **Preparar Backend y entrenar el modelo ML:**
   ```bash
   python -m venv backend/.venv
   # Linux/macOS:
   source backend/.venv/bin/activate
   # Windows PowerShell:
   # .\backend\.venv\Scripts\Activate.ps1

   pip install -r backend/requirements.txt
   python backend/ml/train_local_model.py
   uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
   ```
   *(Nota: desde la carpeta `backend/` también puedes ejecutar `uvicorn main:app --port 8000 --reload`.)*

2. **Levantar Frontend (en otra terminal):**
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

3. Abrir en el navegador: **http://localhost:5173**

---

## Guía Rápida para la Demo de Hackatón

1. **Mapa Comunitario + Radio Real (Haversine + OpenStreetMap)**:
   - Cambia el radio entre **300 m**, **500 m** y **1000 m** para ver cómo el círculo filtra en tiempo real a voluntarios (azul), adultos mayores (rojo), comercios (verde) y requerimientos activos (naranja).
   - Haz clic en cualquier punto del mapa o elige una dirección para crear un nuevo requerimiento (`POST /api/requerimientos`) y observar la línea punteada que conecta al voluntario más cercano con la distancia exacta en metros.
2. **Escenario 1 — "Tarde lluviosa y fría"**: Muestra cómo SageMaker eleva `prob_asistencia_mayor` y `prob_demanda_oficios`, y Bedrock genera tarjetas para acompañar a un adulto mayor y revisar filtraciones preventivas.
3. **Escenario 2 — "19:30 hrs - Cierre de comercios"**: Dispara `Mesa Compartida`, asignando al voluntario con furgón más cercano para rescatar excedentes de panadería y verdulería antes del cierre.
4. **Escenario 3 — "Fin de semana escolar y hogar"**: Activa `Manos del Barrio` con tutorías escolares y reparación/préstamo de herramientas.
5. **Texto Libre Multi-Pilar**: Ingresa `"Mi abuela necesita ayuda con una llave que gotea y no puede ir a la farmacia"` para demostrar la clasificación simultánea en **Cuidado Mayor + Manos del Barrio** dentro del radio activo.
6. **Contraste Técnico vs. Humano + Accesibilidad**: Compara la tarjeta oscura **"Salida Cruda — Amazon SageMaker"** con el **"Copiloto Comunitario — Amazon Bedrock"**, activa el toggle **Modo Lectura Fácil (Letra Grande)** y presiona **"Activar Coordinación"**.

---

## Rutas de la Aplicación

- **`/` (Experiencia Vecino — Estilo Uber / Uber Eats + PWA):** Mapa a pantalla completa, sincronización en tiempo real por WebSocket (`/ws/barrio`), buscador de calles + GPS, barra lateral flotante en desktop, bottom-sheet deslizable y barra de 4 pestañas en móvil (`Explorar`, `Publicar`, `En Curso`, `Mi Perfil`), tarjetas de alimentos con vigencia y subida validada de foto (<= 5 MB en `/uploads/alimentos/`), alertas urgentes con protocolo Bedrock para adultos mayores, animación de ruta en vivo y calificaciones bidireccionales de 1 a 5 estrellas.
- **`/arquitecto` (Vista Arquitecto AWS para Jueces):** Panel técnico separado con las variables de contexto del barrio, métricas reales del modelo ML, salida cruda de Amazon SageMaker, prompt estructurado de Amazon Bedrock y los 3 escenarios demo en 1 clic.
- **`infra/template.yaml` (AWS SAM):** Plantilla IaC lista para desplegar en API Gateway + Lambda + DynamoDB + S3 + Rekognition + SageMaker + Bedrock.

---

## Endpoints de la API (`backend/main.py`)

- `GET /api/estado-comunidad` — Estado completo de usuarios, alimentos, voluntarios, adultos mayores, matches y emergencias.
- `GET /api/usuarios` / `POST /api/usuarios` — Perfiles con roles duales (`necesidades` + `capacidades`).
- `GET /api/alimentos` / `POST /api/alimentos` (`multipart/form-data`) — Publicación con subida de imagen en `backend/uploads/alimentos/` + notificación inteligente por proximidad.
- `POST /api/alimentos/{id}/solicitar` — Solicitud de alimento con match bilateral.
- `POST /api/simular-copiloto` — Ejecuta SageMaker → filtrado Haversine (`lat`, `lng`, `radio_metros`) → Bedrock.
- `POST /api/pedido-libre` — Clasifica texto informal; si detecta emergencia la difunde en general, si no propone match dentro del `radio_metros`.
- `POST /api/requerimientos` — Crea un requerimiento geolocalizado desde el mapa y dispara propuesta de match por cercanía.
- `GET /api/matches` / `POST /api/matches/proponer` / `POST /api/matches/{id}/responder` / `POST /api/matches/{id}/finalizar` — Flujo bilateral **Necesidad ↔ Aceptación** y cierre.
- `POST /api/calificaciones` — Calificación bidireccional (1–5 estrellas) con recálculo automático de reputación.
- `GET /api/emergencias` / `POST /api/emergencias` / `POST /api/emergencias/{id}/resolver` — Difusión general inmediata con protocolo Bedrock y resguardo de adultos mayores.

---

## Modo AWS Bedrock Live (Opcional)

Por defecto el sistema funciona 100% en local sin credenciales AWS. Para conectar con Amazon Bedrock real en producción:
1. Instala `boto3` en el entorno virtual y configura tus credenciales AWS (`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_REGION`).
2. Descomenta el bloque `client.converse(...)` en `backend/services/bedrock_adapter.py`.
3. Exporta `BEDROCK_MODE=live`.
