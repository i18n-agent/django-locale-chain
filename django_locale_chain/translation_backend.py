"""
Custom translation backend that injects gettext fallback chains into
Django's translation catalogues.

Django's :class:`~django.utils.translation.trans_real.DjangoTranslation`
loads ``.mo`` files for a single locale and optionally falls back to the
project's default language.  This module extends that behaviour so that
an ordered chain of intermediate locales is consulted first — using
Python's native :meth:`gettext.GNUTranslations.add_fallback` mechanism.

Usage is handled automatically by the middleware or by calling
:func:`django_locale_chain.configure`; direct use of this module is only
necessary for advanced customisation.
"""

from __future__ import annotations

import gettext as gettext_module
from typing import TYPE_CHECKING

from django.utils.translation import trans_real

if TYPE_CHECKING:
    from collections.abc import Sequence


def _to_django_locale(code: str) -> str:
    """Convert a BCP 47 locale code to a Django-style underscore code.

    Django uses underscores between language and region (``pt_BR``) while
    BCP 47 uses hyphens (``pt-BR``).  Sub-tags beyond the first separator
    are also converted (``zh_Hant_TW``).

    >>> _to_django_locale("pt-BR")
    'pt_BR'
    >>> _to_django_locale("zh-Hant-TW")
    'zh_Hant_TW'
    >>> _to_django_locale("en")
    'en'
    """
    return code.replace("-", "_")


def _to_bcp47(code: str) -> str:
    """Convert a Django underscore locale code to BCP 47 hyphenated form.

    >>> _to_bcp47("pt_BR")
    'pt-BR'
    >>> _to_bcp47("zh_Hant_TW")
    'zh-Hant-TW'
    """
    return code.replace("_", "-")


def _load_translation_catalog(language: str) -> gettext_module.NullTranslations | None:
    """Attempt to load a Django translation catalog for *language*.

    Returns the underlying :class:`gettext.GNUTranslations` (or
    :class:`gettext.NullTranslations`) object, or ``None`` if the
    language has no catalogue at all.

    This goes through Django's own ``DjangoTranslation`` so that all
    configured locale paths, app catalogues, and the default domain are
    respected.
    """
    django_code = _to_django_locale(language)
    try:
        translation = trans_real.DjangoTranslation(django_code)
    except (FileNotFoundError, OSError):
        return None

    # DjangoTranslation wraps a gettext catalog internally.  The public
    # interface exposes it via the ``_catalog`` attribute, but the actual
    # GNUTranslations/NullTranslations instance is stored as ``_info``
    # is populated from.  We can access the underlying gettext object
    # directly — DjangoTranslation *is* a GNUTranslations subclass.
    return translation


def install_fallback_chain(
    language: str,
    chain: Sequence[str],
) -> None:
    """Wire gettext fallback catalogues for *language*.

    After calling this function, any ``gettext`` / ``ugettext`` lookup
    for *language* that finds no translation in the primary catalogue
    will walk *chain* in order before reaching the project default.

    Parameters
    ----------
    language:
        The locale code (BCP 47 or Django-style) whose catalogue should
        receive fallbacks.
    chain:
        Ordered sequence of locale codes to try as fallbacks.
    """
    django_lang = _to_django_locale(language)

    # Fetch (or create) the primary translation object for the language.
    primary = trans_real.translation(django_lang)
    if primary is None:
        return

    # Build the fallback chain: load each locale's catalogue and link
    # them together using gettext's native add_fallback().
    #
    # We need to be careful: add_fallback() appends to the *end* of the
    # existing fallback chain, so we process the chain list in order.
    # We also need to detach any previously installed fallbacks to avoid
    # duplication across multiple configure() calls.
    #
    # The primary DjangoTranslation may already have a fallback to the
    # default language — we preserve that at the very end of the chain.

    # Save existing terminal fallback (usually the default language).
    existing_fallback = _get_terminal_fallback(primary)

    # Reset the fallback chain on the primary object.
    primary._fallback = None  # type: ignore[attr-defined]

    for fallback_lang in chain:
        catalog = _load_translation_catalog(fallback_lang)
        if catalog is not None:
            # Detach *its* own fallback chain so we control the order.
            catalog._fallback = None  # type: ignore[attr-defined]
            primary.add_fallback(catalog)

    # Re-attach the original terminal fallback (default language) at the
    # very end so it remains the ultimate fallback.
    if existing_fallback is not None:
        primary.add_fallback(existing_fallback)


def _get_terminal_fallback(
    translation: gettext_module.NullTranslations,
) -> gettext_module.NullTranslations | None:
    """Walk the fallback chain and return the last non-None entry."""
    current = translation
    last: gettext_module.NullTranslations | None = None
    seen: set[int] = {id(current)}

    while True:
        fb = getattr(current, "_fallback", None)
        if fb is None:
            break
        if id(fb) in seen:
            # Guard against circular references.
            break
        seen.add(id(fb))
        last = fb
        current = fb

    return last


def clear_fallback_chain(language: str) -> None:
    """Remove any custom fallback chain previously installed for *language*.

    This restores the translation object to Django's default behaviour
    where only the project default language acts as a fallback.
    """
    django_lang = _to_django_locale(language)

    try:
        primary = trans_real.translation(django_lang)
    except Exception:
        return

    if primary is None:
        return

    # Find the terminal fallback (default language) and keep only that.
    terminal = _get_terminal_fallback(primary)
    primary._fallback = terminal  # type: ignore[attr-defined]
