# Guion Oficial de Presentación (4 min 30 s) — BarrioVivo AI

> **Duración total:** 4 minutos 30 segundos (margen de 30 s bajo el límite de 5 minutos del Reto 1).  
> **Idea fuerza:** *"Un número frío de probabilidad no le resuelve la tarde a un vecino; un copiloto que combina Machine Learning predictivo + IA Generativa humana + geolocalización, sí."*

---

## Checklist Pre-Demo (5 minutos antes de presentar)

Verifica cada punto antes de pararte frente a los jueces:

- [ ] `curl https://<API_URL>/health` responde `{"status":"ok"}`
- [ ] Abrir `/arquitecto` → el badge de Bedrock muestra **LIVE** (no LOCAL)
- [ ] Abrir `/login` → el menú "Usuarios de prueba" despliega los 8 perfiles
- [ ] Si los datos de comida están vencidos, re-sembrar:
  ```powershell
  aws dynamodb batch-write-item --request-items file://infra/exports/dynamodb_batch_write.json
  ```
- [ ] Tener dos ventanas abiertas: una como **Rosa Morales** y otra (incógnito) como **Carlos Riquelme**
- [ ] Vista móvil lista: DevTools → `Ctrl+Shift+M` → iPhone SE (375×667)
- [ ] Bedrock Nova Lite en [consola Bedrock](https://console.aws.amazon.com/bedrock) → Model access → estado **Access granted**

---

## 0:00 – 0:45 · El Dolor Comunitario y la Propuesta del Reto 1
- **Mensaje clave:** En nuestros barrios existen adultos mayores aislados, comercios que pierden comida fresca al cierre y vecinos con herramientas u oficios dispuestos a ayudar. El problema no es la falta de solidaridad, es la **descoordinación en tiempo real**.
- **Conexión técnica Reto 1:** Si un modelo predictivo arroja `prob_asistencia_mayor = 0.99`, ese número crudo no dice *a quién*, *a cuántos metros* ni *cómo hablarle* a una persona mayor. **BarrioVivo AI** conecta **Amazon SageMaker** (predicción de riesgo y demanda) con **Amazon Bedrock** (emparejamiento explicable, mensajes humanos y protocolos) sobre una experiencia móvil tipo **Uber / Uber Eats**.

---

## 0:45 – 2:45 · Demo en Vivo en la App Vecinal (`/login` → `/`)
1. **Ingreso en 1 clic (`0:45 – 1:05`):**
   - Abrir la app en vista móvil (`375px` en DevTools o celular) y mostrar el menú discreto **"Usuarios de prueba"** en la esquina superior derecha.
   - Entrar como **👵 Adulta Mayor (Sra. Rosa Morales)** y activar **Letra Grande**.
2. **Uber Eats Solidario + Accesibilidad por Voz (`1:05 – 1:45`):**
   - En **Explorar → 🍲 Comida**, mostrar la tarjeta 16:9 con badge `GRATIS`, `LISTA PARA SERVIR`, `✓ Foto verificada segura` (Amazon Rekognition / S3 Presigned URL), `porciones_disponibles`, `hora_limite_retiro` y el botón **🔊 Escuchar resumen**.
   - Pulsar **Solicitar ahora**: se descuenta 1 porción y pasa a **En Curso** con la barra de 4 pasos (`Solicitado → Aceptado → En camino → Completado`).
   - En **Publicar → Ayuda**, mostrar brevemente el botón **🎙️ Hablar pedido** (Web Speech API) para que un adulto mayor dicte su necesidad sin escribir.
3. **Match Bilateral en 2 Pestañas + Emergencia Segura (`1:45 – 2:45`):**
   - En la segunda pestaña logueada como **🍲 Carlos Riquelme**, abrir **En Curso**, pulsar **"Ver historial"** para revisar reseñas previas, **Aceptar Match** y enviar la respuesta rápida **"Voy en camino 🚶"** por el chat privado (sin exponer teléfonos).
   - Finalizar y calificar (`5 estrellas`) mostrando cómo se actualizan reputación e insignias.
   - Pulsar **🚨 Alertar**, mostrar la confirmación de seguridad en 2 pasos, el botón **🛡️ Estoy a salvo**, el flujo contextual **Acercarme al punto → Confirmar control (≤ 2 m)** y la opción **Minimizar** del banner.

---

## 2:45 – 4:00 · Vista Arquitecto AWS (`/arquitecto`) y Código Clave
- Hacer clic en **Vista Arquitecto AWS** arriba a la derecha.
- Pulsar **"▶ Ejecutar flujo completo de demo"** y señalar los 3 bloques conectados:
  1. **Paso 1 (Contexto + Geo Haversine):** temperatura, lluvia, hora y radio de `500 m`.
  2. **Paso 2 (Amazon SageMaker):** badge `LIVE / LOCAL`, latencia en `ms`, barras de probabilidad y JSON crudo.
  3. **Paso 3 (Amazon Bedrock):** emparejamiento determinista por cercanía + mensaje humano listo para WhatsApp + visualizador del prompt `Converse API` (`us.amazon.nova-lite-v1:0`).
- Mostrar brevemente que **no hay datos sensibles expuestos**: teléfonos ocultos, correos enmascarados (`r***@barrio.cl`), S3 con bloqueos públicos (`Presigned GET URLs`), paquete AWS SAM (`infra/template.yaml`) liviano para Lambda y exportador relacional (`RDS + DynamoDB + Cognito`).

---

## 4:00 – 4:30 · Impacto Social, Métricas y Cierre
- Señalar el **Tablero de Impacto Comunitario en Vivo** (raciones compartidas, adultos mayores acompañados, oficios/trabajos coordinados y confianza promedio del barrio) y las métricas reales del modelo ML sobre el dataset sintético de 2.500 registros (transparencia técnica explícita).
- **Cierre:** *"BarrioVivo AI demuestra que cuando combinamos predicción en Amazon SageMaker con empatía accionable en Amazon Bedrock, la nube deja de ser solo infraestructura y se convierte en red de apoyo para el barrio."*
