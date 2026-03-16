"""
Django middleware that installs locale fallback chains after the active
language has been determined.

Place this middleware **after** Django's built-in
:class:`~django.middleware.locale.LocaleMiddleware` (or any custom
middleware that calls ``translation.activate()``) so that the active
language is already set when this middleware runs.

Example ``MIDDLEWARE`` in ``settings.py``::

    MIDDLEWARE = [
        ...
        "django.middleware.locale.LocaleMiddleware",
        "django_locale_chain.middleware.LocaleChainMiddleware",
        ...
    ]

The middleware reads its configuration from two sources (in priority order):

1. The result of a prior :func:`django_locale_chain.configure` call.
2. The ``LOCALE_FALLBACK_CHAINS`` Django setting (a ``dict[str, list[str]]``).

If neither is configured the canonical :data:`~django_locale_chain.fallback_map.DEFAULT_FALLBACKS`
are applied automatically (zero-config mode).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from django.utils import translation

from .fallback_map import DEFAULT_FALLBACKS, merge_fallbacks
from .translation_backend import _to_bcp47, install_fallback_chain

if TYPE_CHECKING:
    from collections.abc import Callable

    from django.http import HttpRequest, HttpResponse


# Module-level cache of the resolved fallback map so we don't rebuild it
# on every request.  Populated on first request or when configure() is
# called from __init__.
_resolved_fallbacks: dict[str, list[str]] | None = None


def _get_fallbacks() -> dict[str, list[str]]:
    """Return the active fallback map, resolving it lazily if needed."""
    global _resolved_fallbacks  # noqa: PLW0603

    if _resolved_fallbacks is not None:
        return _resolved_fallbacks

    # Check if django_locale_chain.configure() has been called — it stores the
    # resolved map on the package module.
    from . import _active_fallbacks

    if _active_fallbacks is not None:
        _resolved_fallbacks = _active_fallbacks
        return _resolved_fallbacks

    # Try the Django setting.
    try:
        from django.conf import settings

        setting_chains: dict[str, list[str]] | None = getattr(
            settings, "LOCALE_FALLBACK_CHAINS", None
        )
    except Exception:
        setting_chains = None

    if setting_chains is not None:
        _resolved_fallbacks = merge_fallbacks(overrides=setting_chains)
    else:
        # Zero-config: use the full default set.
        _resolved_fallbacks = dict(DEFAULT_FALLBACKS)

    return _resolved_fallbacks


def invalidate_cache() -> None:
    """Force the middleware to re-resolve the fallback map on the next request.

    Called internally by :func:`django_locale_chain.configure` and
    :func:`django_locale_chain.reset`.
    """
    global _resolved_fallbacks  # noqa: PLW0603
    _resolved_fallbacks = None


class LocaleChainMiddleware:
    """Middleware that applies gettext fallback chains per-request.

    The middleware installs fallback catalogues for the **current** active
    language on every request.  Because Django's translation machinery
    caches catalogue objects, the fallback wiring is effectively done
    once per language per process and subsequent requests for the same
    language are virtually free.
    """

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        language = translation.get_language()
        if language:
            self._apply_chain(language)
        return self.get_response(request)

    @staticmethod
    def _apply_chain(language: str) -> None:
        """Install the fallback chain for *language* if one is configured."""
        fallbacks = _get_fallbacks()

        # Try both the raw language code and the BCP 47 normalised form
        # because Django may report the language as "pt_BR" or "pt-br".
        bcp47 = _to_bcp47(language)

        chain = fallbacks.get(bcp47) or fallbacks.get(language)
        if chain:
            install_fallback_chain(language, chain)
