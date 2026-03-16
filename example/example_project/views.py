import json

from django.http import JsonResponse
from django.utils.translation import get_language, gettext


def index(request):
    """Return three translated strings as JSON to demonstrate fallback behaviour.

    Expected results when requesting pt-BR:
      - greeting:  "Oi"      (from pt_BR locale — direct match)
      - farewell:  "Adeus"   (from pt locale — fallback)
      - welcome:   "Welcome to LocaleChain"  (from en locale — final fallback)
    """
    return JsonResponse(
        {
            "language": get_language(),
            "greeting": gettext("greeting"),
            "farewell": gettext("farewell"),
            "welcome": gettext("welcome"),
        },
        json_dumps_params={"ensure_ascii": False},
    )
