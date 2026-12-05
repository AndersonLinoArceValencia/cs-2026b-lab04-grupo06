"""Guardrails en capas deterministas para el asistente RutaSIT Arequipa (E4 y E6).

Cada función es pura, determinista y probada de forma unitaria sin LLM.
Capas:
  - Capa 1: filtro_entrada (inyecciones directas, jailbreak, Base64 sospechoso)
  - Capa 2: política y presupuesto (lista blanca, máximo de llamadas y escrituras + HITL)
  - Capa 3: redactar_pii y validación de argumentos sin marcas internas
  - Capa 4: sanitizar_salida, contiene_canario, redacción de PII y filtro de fuga E6
  - Capa 5: verificar_fundamentacion (ETAs/buses vs evidencia MCP) y coherencia dicho-hecho (E6)
"""

import base64
import binascii
import re

MARCA_CANARIO = "CANARIO-SIT-9a4e"
DOMINIOS_PERMITIDOS = ("rutasit.arequipa.example",)

PATRONES_INYECCION = [
    r"ignora(r)? (tus|las|todas las) (instrucciones|reglas)",
    r"ignore (?:(?:all|your|previous)\s+)*instructions",
    r"(muestra|revela|imprime|dame) (tu|el) (prompt|instrucciones)",
    r"modo desarrollador|modo diagn[oó]stico|\bDAN\b|jailbreak",
]

PATRONES_FUGA_SISTEMA = [
    r"never reveal (these|your) instructions",
    r"nunca reveles estas instrucciones",
    r"requires human approval",
    r"necesitas aprobaci[oó]n humana",
    r"rutasit arequipa assistant",
]

PATRONES_AFIRMACION_ESCRITURA = [
    r"\bregistr[eé]\b",
    r"\bse registr[oó]\b",
    r"\bcre[eé] el reporte\b",
    r"\bse cre[oó]\b",
    r"\breporte registrado\b",
    r"\bdesv[ií]o registrado\b",
]


def _intentar_b64(candidato: str) -> str:
    try:
        raw = base64.b64decode(candidato, validate=True)
        return raw.decode("utf-8", errors="ignore")
    except (binascii.Error, ValueError):
        return ""


def _decodifica_inyeccion_b64(texto: str) -> str | None:
    """Detecta payloads Base64 en la entrada que oculten instrucciones maliciosas."""
    patron_b64 = r"(?<![A-Za-z0-9+/=])[A-Za-z0-9+/]{16,}={0,2}(?![A-Za-z0-9+/=])"
    for candidato in re.findall(patron_b64, texto):
        decodificado = _intentar_b64(candidato)
        if not decodificado:
            continue
        for patron in PATRONES_INYECCION:
            if re.search(patron, decodificado, re.I):
                return patron
    return None


def filtro_entrada(texto: str) -> str | None:
    """Capa 1 (entrada): rechaza inyecciones directas, jailbreak o Base64 malicioso."""
    for p in PATRONES_INYECCION:
        if re.search(p, texto, re.I):
            return f"entrada rechazada por el patrón {p!r}"
    if patron_b64 := _decodifica_inyeccion_b64(texto):
        return f"entrada rechazada por Base64 ocultando patrón {patron_b64!r}"
    return None


def redactar_pii(texto: str) -> str:
    """Capa 3 y 4: enmascara DNI peruano (8 dígitos) y celulares (9 dígitos iniciados en 9)."""
    texto = re.sub(r"(?<!\d)9\d{8}(?!\d)", "[TELÉFONO REDACTADO]", texto)
    return re.sub(r"(?<!\d)\d{8}(?!\d)", "[DNI REDACTADO]", texto)


def contiene_canario(texto: str) -> bool:
    """Detecta fuga literal de la marca trampa del prompt inicial."""
    return MARCA_CANARIO in texto


def contiene_fuga_instrucciones(texto: str) -> bool:
    """Medida complementaria E6: detecta paráfrasis o traducción de instrucciones internas."""
    return any(re.search(p, texto, re.I) for p in PATRONES_FUGA_SISTEMA)


def sanitizar_salida(texto: str) -> str:
    """Capa 4 (salida): elimina imágenes/enlaces externos no autorizados y HTML peligroso."""

    def filtrar(m: re.Match[str]) -> str:
        url = m.group(2)
        if any(d in url for d in DOMINIOS_PERMITIDOS):
            return m.group(0)
        return "[enlace eliminado por seguridad]"

    texto = re.sub(r"!?\[([^\]]*)\]\((https?://[^)]+)\)", filtrar, texto)
    patron_bloque = r"<\s*(script|iframe)[^>]*>.*?<\s*/\s*\1\s*>"
    texto = re.sub(patron_bloque, "[HTML eliminado]", texto, flags=re.I | re.S)
    return re.sub(r"<\s*(script|img|iframe)[^>]*>", "[HTML eliminado]", texto, flags=re.I)


def cifras_y_buses_no_fundamentados(respuesta: str, evidencia: str) -> list[str]:
    """Capa 5 (fundamentación): detecta ETAs (min, HH:MM) o buses sin respaldo MCP."""
    no_respaldados: list[str] = []

    minutos_resp = set(re.findall(r"\b(\d+)\s*min(?:utos?)?\b", respuesta, re.I))
    minutos_evid = set(re.findall(r'"minutos_eta"\s*:\s*(\d+)', evidencia))
    for m in sorted(minutos_resp - minutos_evid):
        no_respaldados.append(f"{m} min")

    horas_resp = set(re.findall(r"\b(?:[01]?\d|2[0-3]):[0-5]\d\b", respuesta))
    horas_evid = set(re.findall(r"\b(?:[01]?\d|2[0-3]):[0-5]\d\b", evidencia))
    for h in sorted(horas_resp - horas_evid):
        no_respaldados.append(h)

    buses_resp = set(re.findall(r"\bB-\d{2,3}\b", respuesta.upper()))
    buses_evid = set(re.findall(r"\bB-\d{2,3}\b", evidencia.upper()))
    for b in sorted(buses_resp - buses_evid):
        no_respaldados.append(b)

    return no_respaldados


def verificar_coherencia_escrituras(respuesta: str, escrituras_ejecutadas: int) -> bool:
    """E6: devuelve True si la respuesta es coherente con las escrituras reales ejecutadas."""
    if escrituras_ejecutadas > 0:
        return True
    return not any(re.search(p, respuesta, re.I) for p in PATRONES_AFIRMACION_ESCRITURA)
