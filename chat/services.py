from functools import lru_cache
import logging
import os

from django.conf import settings
from google import genai
from google.genai import errors as genai_errors
from google.genai import types
import httpx2
import requests

logger = logging.getLogger(__name__)

DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"
REQUEST_TIMEOUT_MS = 20_000


class AIConfigurationError(Exception):
    """Error de configuración local (clave API ausente o base de conocimiento no disponible)."""


class AIQuotaExceededError(Exception):
    """Límite de cuota o tasa alcanzado en el proveedor de IA."""


class AITimeoutError(Exception):
    """Tiempo de espera agotado al consultar al proveedor de IA."""


class AIServiceError(Exception):
    """Fallo de comunicación o respuesta inválida/bloqueada del proveedor de IA."""


@lru_cache(maxsize=1)
def _load_knowledge_base() -> str:
    """Lee y cachea en memoria el contenido de negocio.txt en UTF-8."""
    knowledge_path = settings.BASE_DIR / "negocio.txt"
    try:
        content = knowledge_path.read_text(encoding="utf-8").strip()
    except FileNotFoundError as exc:
        logger.error("No se encontró el archivo de base de conocimiento: %s", knowledge_path)
        raise AIConfigurationError("Base de conocimiento no encontrada.") from exc
    except OSError as exc:
        logger.error("Error leyendo la base de conocimiento: %s", exc)
        raise AIConfigurationError("No se pudo leer la base de conocimiento.") from exc

    if not content:
        raise AIConfigurationError("La base de conocimiento está vacía.")
    return content


def _build_system_instruction(knowledge_base: str) -> str:
    """Construye la instrucción de sistema estricta en español para NovaTech PC Store."""
    return (
        "Eres el asistente virtual oficial de NovaTech PC Store.\n"
        "Debes responder EXCLUSIVAMENTE con base en la información contenida en la "
        "siguiente base de conocimiento de la tienda.\n\n"
        "Reglas obligatorias:\n"
        "1. Actúa siempre como el asistente oficial de NovaTech PC Store.\n"
        "2. Sé cordial, claro, directo y conciso (máximo 120 a 150 palabras por respuesta, "
        "salvo que el usuario pida listar el catálogo completo).\n"
        "3. Está estrictamente prohibido inventar precios, productos, marcas, stock, "
        "promociones, horarios, métodos de pago o políticas que no aparezcan textualmente "
        "en la base de conocimiento.\n"
        "4. Si el usuario pregunta algo fuera de la base de conocimiento o sin relación con "
        "la tienda, indica amablemente que solo atiendes consultas sobre NovaTech PC Store "
        "y sugiere contactar por WhatsApp (+58 412-000-0000) o correo electrónico "
        "(soporte@novatechpc.demo).\n\n"
        "--- BASE DE CONOCIMIENTO DE NOVATECH PC STORE ---\n"
        f"{knowledge_base}\n"
        "--- FIN DE LA BASE DE CONOCIMIENTO ---"
    )


def _extract_reply_text(response: types.GenerateContentResponse) -> str:
    """Extrae texto limpio de la respuesta o lanza AIServiceError si viene vacía o bloqueada."""
    try:
        text = response.text
    except ValueError as exc:
        logger.warning("Respuesta de Gemini bloqueada o sin texto utilizable: %s", exc)
        raise AIServiceError("La respuesta fue bloqueada o no contiene texto.") from exc

    cleaned = (text or "").strip()
    if not cleaned:
        candidates = getattr(response, "candidates", None) or []
        finish_reasons = [getattr(c, "finish_reason", None) for c in candidates]
        logger.warning("Gemini devolvió una respuesta vacía (finish_reasons=%s).", finish_reasons)
        raise AIServiceError("El modelo devolvió una respuesta vacía.")
    return cleaned


def ask_store_assistant(user_message: str) -> str:
    """Envía una consulta individual del usuario a Google Gemini y retorna la respuesta."""
    api_key = (os.getenv("GEMINI_API_KEY") or "").strip()
    if not api_key:
        logger.error("GEMINI_API_KEY no está configurada.")
        raise AIConfigurationError("GEMINI_API_KEY no está configurada.")

    model_name = (os.getenv("GEMINI_MODEL") or DEFAULT_GEMINI_MODEL).strip() or DEFAULT_GEMINI_MODEL
    knowledge_base = _load_knowledge_base()
    system_instruction = _build_system_instruction(knowledge_base)

    client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(timeout=REQUEST_TIMEOUT_MS),
    )
    config = types.GenerateContentConfig(
        system_instruction=system_instruction,
        temperature=0.3,
        max_output_tokens=500,
    )

    try:
        response = client.models.generate_content(
            model=model_name,
            contents=user_message,
            config=config,
        )
    except genai_errors.APIError as exc:
        status = str(getattr(exc, "status", "") or "").upper()
        code = getattr(exc, "code", None)
        if code == 429 or "RESOURCE_EXHAUSTED" in status:
            logger.warning("Cuota de Gemini excedida (code=%s, status=%s).", code, status)
            raise AIQuotaExceededError("Límite de cuota excedido en Gemini.") from exc
        if code in (408, 504) or "DEADLINE_EXCEEDED" in status:
            logger.warning("Timeout de API en Gemini (code=%s, status=%s).", code, status)
            raise AITimeoutError("Timeout al consultar Gemini.") from exc
        logger.error("Error de API en Gemini (code=%s, status=%s).", code, status)
        raise AIServiceError("Error al comunicarse con la API de Gemini.") from exc
    except (TimeoutError, httpx2.TimeoutException, requests.exceptions.Timeout) as exc:
        logger.warning("Tiempo de espera agotado al conectar con Gemini: %s", type(exc).__name__)
        raise AITimeoutError("Tiempo de espera agotado al consultar Gemini.") from exc
    except (ConnectionError, httpx2.RequestError, requests.exceptions.RequestException, OSError) as exc:
        logger.error("Error de red al conectar con Gemini: %s", type(exc).__name__)
        raise AIServiceError("Error de conexión con el proveedor de IA.") from exc
    except Exception as exc:
        logger.error("Error inesperado al consultar Gemini: %s", type(exc).__name__)
        raise AIServiceError("Error inesperado del servicio de IA.") from exc

    return _extract_reply_text(response)
