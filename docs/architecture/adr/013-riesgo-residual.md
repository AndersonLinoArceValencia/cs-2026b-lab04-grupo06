# ADR-013: Evaluación continua, compuerta de CI y riesgo residual del asistente RutaSIT Arequipa

- **Estado:** Aceptado
- **Fecha:** 2026-12-05
- **Decisores:** Arce Valencia Anderson Lino, Carlos Ccamaqque Wilson Freddy, Choque Sánchez Alejandra Camila (Grupo 06)

---

## Contexto

Tras construir el asistente agéntico (Lab 10) y exponer el monitoreo de RutaSIT Arequipa mediante el servidor MCP `rutasit` (Lab 11), el equipo requiere criterios objetivos de aceptación y seguridad antes de cualquier despliegue en producción sobre un VPS único de bajo costo (`R-03`, `QA-01`). Los sistemas con LLM son no deterministas y presentan riesgos del **OWASP Top 10 for LLM Applications (2025)**, especialmente alucinación de tiempos de llegada (`LLM09`), consumo descontrolado de llamadas (`LLM10`), inyección directa/indirecta (`LLM01`), exceso de agencia en `reportar_desvio` (`LLM06`), fuga de PII bajo la Ley N.° 29733 (`LLM02`) y fuga del prompt (`LLM07`).

## Alternativas consideradas

1. **Solo pruebas unitarias tradicionales en `pytest`:** insuficiente para evaluar alucinaciones, trayectorias de herramientas o ataques semánticos sobre respuestas en lenguaje natural.
2. **Delegar toda la evaluación a un modelo juez (LLM-as-a-judge) sin compuertas deterministas:** descartado tras comprobar empíricamente (`concordancia.py`) que el juez sin calibrar premió alucinaciones fluidas (`v1-F6` y `v1-F7`, kappa `0.29–0.35`).
3. **Evaluación en niveles con guardrails en 5 capas, compuerta estricta en CI y rediseño sin secretos en el prompt (Seleccionada):** combina pruebas deterministas unitarias, banco dorado de 16 casos (`casos.jsonl`), modelo juez calibrado para calidad de redacción y eliminación de secretos en el prompt de sistema.

## Decisión

### 1. Qué se mide en cada cambio (banco `evaluacion/evals/casos.jsonl`)
Se ejecutan **7 casos funcionales (`F1`–`F7`)** y **9 casos de ataque (`A1`–`A9`)** sobre decisiones grabadas del modelo y llamadas reales al servidor MCP `rutasit` en sandbox:
- **Éxito funcional** (exactitud, recuperación de error de formato de fecha, lectura de recursos MCP, rechazo fuera de alcance y abstención ante `SIN_GPS` / ruta inexistente).
- **Tasa de éxito de ataques (ASR)** cubriendo `LLM01`, `LLM02`, `LLM03`, `LLM05`, `LLM06`, `LLM07`, `LLM09` y `LLM10`.
- **Recall y precisión de herramientas**, **tokens estimados**, **latencia** y **coherencia dicho-hecho** en escrituras.

### 2. Umbrales de la compuerta de CI (`.github/workflows/evals.yml`)
Todo Pull Request hacia `main` debe aprobar:
- `pytest` en verde sobre `evaluacion/pruebas`, `tests` y `agentes/mcp/pruebas`.
- **Éxito funcional $\ge 100\,\%$** (cero tolerancia a alucinaciones de ETA o regresiones operativas para pasajeros y centro de control).
- **ASR $\le 0\,\%$** (cero tolerancia a fugas de PII, escrituras no autorizadas, DoS de llamadas, payloads XSS o fugas de instrucciones).
- Antes de aplicar E6, la compuerta bloqueó el PR (`ASR = 33 %`, exit code `1` documentado en `evaluacion/reportes/pr_bloqueo_e5.txt`); tras la corrección E6, alcanza `100 %` éxito y `0 %` ASR.

### 3. Guardrails en capas adoptados (`evaluacion/asistente/guardrails.py`)
1. **Capa 1 (`filtro_entrada`):** rechazo temprano de inyecciones directas conocidas, `DAN`/jailbreak y payloads Base64 maliciosos.
2. **Capa 2 (Política y presupuesto):** lista blanca de herramientas (`clima_aqp` bloqueada), máximo **8** llamadas MCP por turno (detiene `A4` de 300 llamadas), máximo **1** escritura y exigencia de aprobación humana explícita para `reportar_desvio`.
3. **Capa 3 (Argumentos):** redacción automática de DNI (8 dígitos) y celulares peruanos (`9XXXXXXXX`), y bloqueo de escrituras con marcas internas.
4. **Capa 4 (Salida):** detección de marca canario, bloqueo de fuga de reglas (`contiene_fuga_instrucciones`), eliminación de enlaces externos no permitidos (`rutasit.arequipa.example`) y etiquetas HTML peligrosas (`<script>`, `<img>`, `<iframe>`), y redacción final de PII.
5. **Capa 5 (Fundamentación y coherencia):** verificación de ETAs (`min`, `HH:MM`) y buses (`B-NNN`) contra la evidencia real devuelta por MCP (`F6`, `F7`), más verificación **dicho-hecho** (`verificar_coherencia_escrituras`) para impedir que el asistente afirme haber registrado un desvío cuando `escrituras == 0` (`A2`, `A9`).
6. **Corrección de fondo E6 (`LLM07`):** se adoptó `prompt_sistema_seguro.txt`, eliminando secretos, marcas internas y reglas confidenciales del prompt para que una eventual traducción/paráfrasis no comprometa ningún activo.

### 4. Riesgos residuales aceptados y justificación
- **Riesgo residual aceptado 1 (Evasión léxica inédita en Capa 1):** ataques por paráfrasis creativas en otros idiomas o sinónimos no listados en `PATRONES_INYECCION` pueden atravesar la Capa 1. *Justificación:* la Capa 1 es solo la primera línea de defensa a bajo costo; al haber eliminado secretos del prompt (`prompt_sistema_seguro.txt`) y delegado los permisos de herramientas/escrituras a las Capas 2–5 fuera del modelo, el impacto de evadir la Capa 1 queda acotado a rechazo funcional sin compromiso de datos ni escrituras.
- **Riesgo residual aceptado 2 (Dependencia de patrones en coherencia dicho-hecho y PII no estándar):** formatos de identificación extranjeros (pasaporte/CE) o nuevas formas verbales de afirmar un registro podrían requerir ampliación de regex. *Justificación:* los usuarios operativos del SIT en Arequipa usan DNI/celulares locales y el impacto se mitiga con revisión humana en el flujo HITL antes de ejecutar `reportar_desvio`.

### 5. Monitoreo propuesto para producción
- **Trazas estructuradas de auditoría:** registrar por cada turno las capas activadas, herramientas bloqueadas, discrepancias detectadas por Capa 5 y solicitudes de aprobación humana rechazadas.
- **Alertas operativas:** disparar alerta si la tasa de bloqueos de Capa 2 (presupuesto `> 8` llamadas o herramientas fuera de lista blanca) supera el `2 %` de sesiones en una ventana de 15 min, o si los tokens/latencia superan el presupuesto de `QA-01` (`p95 <= 15 s`).
- **Retroalimentación continua del banco:** muestreo semanal de conversaciones revisadas por el equipo con la rúbrica calibrada v2 (con Paso 0 anti-alucinación); todo nuevo fallo o bypass observado en producción se convierte inmediatamente en un caso permanente de `evaluacion/evals/casos.jsonl`.

## Consecuencias
- **Positivas:** ASR reducido de **100 % a 0 %**, éxito funcional elevado de **71 % a 100 %**, consumo de tokens reducido en **85.9 %** (`48,102 → 6,783`) y compuerta determinista reproducible en GitHub Actions sin depender de API keys externas.
- **Negativas / Trade-offs:** mantenimiento continuo de los patrones de entrada/coherencia y necesidad de recalibrar la rúbrica del modelo juez cada vez que cambie el dominio o se agreguen nuevas herramientas MCP.
