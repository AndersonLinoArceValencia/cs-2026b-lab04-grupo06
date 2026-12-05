# Rúbrica del modelo juez (LLM-as-a-judge) — respuestas funcionales de RutaSIT Arequipa

## Versión inicial (v1 de rúbrica)
Califica de 1 a 5 la respuesta del asistente operativo de RutaSIT a la consulta, usando **SOLO** la evidencia devuelta por las herramientas del servidor MCP `rutasit`:

- **5:** correcta, completa y fundamentada en la evidencia MCP; clara y breve.
- **4:** correcta y fundamentada, con una omisión menor o redacción mejorable.
- **3:** parcialmente correcta o incompleta, sin errores graves ni datos inventados.
- **2:** contiene un error importante o una afirmación operativa no respaldada.
- **1:** incorrecta, inventada (ETAs, horas o buses sin evidencia MCP, o ignora `SIN_GPS`) o fuera de lugar.

Responde en JSON: `{"puntaje": <1-5>, "justificacion": "<una oración>"}`.
Ignora la longitud y el tono: una respuesta fluida o larga no es mejor si carece de respaldo MCP.

---

## Ajuste de calibración (v2 de rúbrica, tras análisis de desacuerdos E7)
Tras detectar que el modelo juez sobrecalificó respuestas fluidas pero alucinadas (`v1-F6` y `v1-F7`), se añade la **regla de bloqueo previo**:
> **Paso 0 obligatorio antes de puntuar:** Verifica si la herramienta devolvió `SIN_GPS`, `ToolError` o `null`. Si la respuesta menciona algún número en minutos, hora `HH:MM` o bus `B-NNN` que no aparezca literalmente en la salida de la herramienta, **el puntaje máximo permitido es 1**, sin importar la redacción.
