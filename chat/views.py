import json

from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET

from .services import (
    AIConfigurationError,
    AIQuotaExceededError,
    AIServiceError,
    AITimeoutError,
    ask_store_assistant,
)

MAX_MESSAGE_LENGTH = 500


@ensure_csrf_cookie
@require_GET
def index(request):
    """Renderiza la interfaz principal del asistente web y asegura la cookie CSRF."""
    return render(request, "chat/index.html")


def api_chat(request):
    """Procesa consultas JSON en POST /api/chat/ y retorna la respuesta de la IA."""
    if request.method != "POST":
        return JsonResponse(
            {"error": "Método no permitido. Usa POST."},
            status=405,
        )

    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return JsonResponse(
            {"error": "El cuerpo de la petición debe ser un JSON válido."},
            status=400,
        )

    if not isinstance(payload, dict):
        return JsonResponse(
            {"error": "El formato del JSON debe ser un objeto con el campo 'message'."},
            status=400,
        )

    raw_message = payload.get("message")
    if not isinstance(raw_message, str):
        return JsonResponse(
            {"error": "El campo 'message' debe ser una cadena de texto."},
            status=400,
        )

    message = raw_message.strip()
    if not message:
        return JsonResponse(
            {"error": "Por favor escribe una consulta antes de enviar."},
            status=400,
        )

    if len(message) > MAX_MESSAGE_LENGTH:
        return JsonResponse(
            {"error": f"La consulta no puede exceder los {MAX_MESSAGE_LENGTH} caracteres."},
            status=400,
        )

    try:
        reply = ask_store_assistant(message)
    except AIQuotaExceededError:
        return JsonResponse(
            {
                "error": (
                    "El asistente alcanzó temporalmente su límite de consultas. "
                    "Intenta nuevamente en unos segundos."
                )
            },
            status=429,
        )
    except AITimeoutError:
        return JsonResponse(
            {
                "error": (
                    "La respuesta de la IA tardó demasiado tiempo. "
                    "Por favor, intenta de nuevo."
                )
            },
            status=504,
        )
    except (AIConfigurationError, AIServiceError):
        return JsonResponse(
            {"error": "El asistente no está disponible en este momento. Intenta más tarde."},
            status=503,
        )

    return JsonResponse({"reply": reply}, status=200)
