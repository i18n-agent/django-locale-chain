"""
django-locale-chain — Configurable locale fallback chains for Django's i18n.

Provides seamless fallback resolution so that, for example, a user browsing
in ``pt-BR`` sees ``pt-PT`` translations when a Brazilian-specific string
is missing, before falling back to the project's default language.

Quick start::

    # In settings.py — zero-config, all 75 default chains are active:
    MIDDLEWARE = [
        ...
        "django.middleware.locale.LocaleMiddleware",
        "django_locale_chain.middleware.LocaleChainMiddleware",
        ...
    ]

    # Or configure programmatically (e.g. in AppConfig.ready()):
    from django_locale_chain import configure
    configure()

See :func:`configure` and :func:`reset` for the full API.
"""

from __future__ import annotations

from typing import Mapping

__version__ = "1.0.0"

# Internal state — holds the fallback map produced by the last
# configure() call.  ``None`` means "not yet configured" (the middleware
# will fall back to the Django setting or the defaults).
_active_fallbacks: dict[str, list[str]] | None = None


def configure(
    overrides: Mapping[str, list[str]] | None = None,
    *,
    fallbacks: Mapping[str, list[str]] | None = None,
    merge_defaults: bool = True,
) -> dict[str, list[str]]:
    """Activate locale fallback chains.

    This is the primary entry point for programmatic configuration.  It
    must be called **before** the first request is processed (typically in
    an ``AppConfig.ready()`` hook or at module level in ``settings.py``).

    Parameters
    ----------
    overrides:
        Per-locale chains that are merged on top of the defaults.
        Ignored when *fallbacks* is provided.
    fallbacks:
        A complete fallback map.  When given, *overrides* is ignored and
        this map is used as-is (subject to *merge_defaults*).
    merge_defaults:
        If ``True`` (the default) the canonical default chains are
        included as the base layer.  Set to ``False`` to use *only* the
        explicitly provided chains.

    Returns
    -------
    dict[str, list[str]]
        The resolved fallback map that is now active.

    Examples
    --------
    >>> # Zero-config — all 75 default chains
    >>> configure()  # doctest: +SKIP

    >>> # Add an extra Spanish fallback
    >>> configure(overrides={"pt-BR": ["pt-PT", "pt", "es"]})  # doctest: +SKIP

    >>> # Full custom, no defaults
    >>> configure(fallbacks={"pt-BR": ["pt-PT"]}, merge_defaults=False)  # doctest: +SKIP
    """
    global _active_fallbacks  # noqa: PLW0603

    from .fallback_map import merge_fallbacks
    from .middleware import invalidate_cache

    if fallbacks is not None:
        resolved = merge_fallbacks(
            overrides=dict(fallbacks),
            merge_defaults=merge_defaults,
        )
    else:
        resolved = merge_fallbacks(
            overrides=dict(overrides) if overrides else None,
            merge_defaults=merge_defaults,
        )

    _active_fallbacks = resolved
    invalidate_cache()
    return dict(resolved)


def reset() -> None:
    """Remove all custom configuration and restore default behaviour.

    After calling this the middleware will re-resolve fallbacks from the
    Django setting or the built-in defaults on the next request.
    """
    global _active_fallbacks  # noqa: PLW0603

    from .middleware import invalidate_cache

    _active_fallbacks = None
    invalidate_cache()
