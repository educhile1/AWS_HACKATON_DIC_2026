# Guion de Presentación (3 Minutos) — NexoVecinal AI

## Minuto 0:00 – 0:35 · El Problema y la Experiencia Ciudadana (`/`)
- Abrir `http://localhost:5173/` en dos ventanas (o computador + teléfono en la misma red).
- Mostrar el **mapa a pantalla completa estilo Uber / Uber Eats**, el selector de radio (`300 m / 500 m / 1 km`) y la simplicidad para vecinos sin conocimientos técnicos.
- Activar el botón **Letra Grande** para adultos mayores.

## Minuto 0:35 – 1:25 · Alerta Urgente en Tiempo Real + Protocolo Bedrock
- Hacer clic en **🚨 Alertar** en la primera pestaña, elegir **Incendio / Emergencia** y enviar.
- Mostrar cómo la **segunda pestaña recibe el aviso por WebSocket `/ws/barrio` en tiempo real**, suena la alerta y aparece el **círculo rojo pulsante** en el mapa.
- Destacar el **protocolo generado por Bedrock** que identifica automáticamente a los **adultos mayores registrados dentro de la zona afectada** para su resguardo prioritario, con botón de **lectura en voz alta**.

## Minuto 1:25 – 2:20 · Uber Eats Solidario, Match Bilateral y Calificación
- En **Explorar → 🍲 Comida**, mostrar las tarjetas con foto real, badge `GRATIS` / `BAJO COSTO`, vigencia de retiro y tiempo caminando.
- Presionar **Solicitar ahora**, pasar a **En Curso** (o usar la **mini-tarjeta flotante**):
  1. Mostrar el estado **Esperando aceptación**.
  2. Aceptar el match -> el mapa cambia a **línea verde sólida con marcador animado avanzando en ruta**.
  3. Hacer clic en **Finalizar y Calificar** -> calificar con 5 estrellas y mostrar cómo se recalcula en vivo el promedio del vecino.

## Minuto 2:20 – 3:00 · Vista Arquitecto AWS (`/arquitecto`) y Cierre
- Hacer clic en **Vista Arquitecto AWS** arriba a la derecha.
- Mostrar:
  1. Los **3 Escenarios Demo** en 1 clic (`Tarde lluviosa`, `Cierre de comercios`, `Fin de semana`).
  2. La **Salida Cruda de Amazon SageMaker** frente a la **traducción cálida de Amazon Bedrock** (con visualizador del Prompt Converse API).
  3. Las **Métricas del modelo ML** con transparencia explícita sobre el dataset sintético de 2.500 registros y la plantilla AWS SAM (`infra/template.yaml`: Lambda + Mangum + DynamoDB + S3 + Rekognition + SageMaker + Bedrock).
- Terminar presionando **Reiniciar Demo** para dejar el entorno listo para preguntas.
