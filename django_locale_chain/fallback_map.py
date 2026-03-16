"""
Default locale fallback chains and utilities for merging user overrides.

Each key is a locale code (BCP 47 with hyphens) and its value is an ordered
list of fallback locales to try when a translation is missing.  The final
implicit fallback to the project's ``LANGUAGE_CODE`` (usually ``"en"``) is
handled by Django itself and is **not** listed here.
"""

from __future__ import annotations

from typing import Mapping

DEFAULT_FALLBACKS: dict[str, list[str]] = {
    # ── Chinese ──────────────────────────────────────────────────────────
    "zh-Hant-HK": ["zh-Hant-TW", "zh-Hant"],
    "zh-Hant-MO": ["zh-Hant-HK", "zh-Hant-TW", "zh-Hant"],
    "zh-Hant-TW": ["zh-Hant"],
    "zh-Hans-SG": ["zh-Hans"],
    "zh-Hans-MY": ["zh-Hans"],
    # ── Portuguese ───────────────────────────────────────────────────────
    "pt-BR": ["pt-PT", "pt"],
    "pt-PT": ["pt"],
    "pt-AO": ["pt-PT", "pt"],
    "pt-MZ": ["pt-PT", "pt"],
    # ── Spanish ──────────────────────────────────────────────────────────
    "es-419": ["es"],
    "es-MX": ["es-419", "es"],
    "es-AR": ["es-419", "es"],
    "es-CO": ["es-419", "es"],
    "es-CL": ["es-419", "es"],
    "es-PE": ["es-419", "es"],
    "es-VE": ["es-419", "es"],
    "es-EC": ["es-419", "es"],
    "es-GT": ["es-419", "es"],
    "es-CU": ["es-419", "es"],
    "es-BO": ["es-419", "es"],
    "es-DO": ["es-419", "es"],
    "es-HN": ["es-419", "es"],
    "es-PY": ["es-419", "es"],
    "es-SV": ["es-419", "es"],
    "es-NI": ["es-419", "es"],
    "es-CR": ["es-419", "es"],
    "es-PA": ["es-419", "es"],
    "es-UY": ["es-419", "es"],
    "es-PR": ["es-419", "es"],
    # ── French ───────────────────────────────────────────────────────────
    "fr-CA": ["fr"],
    "fr-BE": ["fr"],
    "fr-CH": ["fr"],
    "fr-LU": ["fr"],
    "fr-MC": ["fr"],
    "fr-SN": ["fr"],
    "fr-CI": ["fr"],
    "fr-ML": ["fr"],
    "fr-CM": ["fr"],
    "fr-MG": ["fr"],
    "fr-CD": ["fr"],
    # ── German ───────────────────────────────────────────────────────────
    "de-AT": ["de"],
    "de-CH": ["de"],
    "de-LU": ["de"],
    "de-LI": ["de"],
    # ── Italian ──────────────────────────────────────────────────────────
    "it-CH": ["it"],
    # ── Dutch ────────────────────────────────────────────────────────────
    "nl-BE": ["nl"],
    # ── English ──────────────────────────────────────────────────────────
    "en-GB": ["en"],
    "en-AU": ["en-GB", "en"],
    "en-NZ": ["en-AU", "en-GB", "en"],
    "en-IN": ["en-GB", "en"],
    "en-CA": ["en"],
    "en-ZA": ["en-GB", "en"],
    "en-IE": ["en-GB", "en"],
    "en-SG": ["en-GB", "en"],
    # ── Arabic ───────────────────────────────────────────────────────────
    "ar-SA": ["ar"],
    "ar-EG": ["ar"],
    "ar-AE": ["ar"],
    "ar-MA": ["ar"],
    "ar-DZ": ["ar"],
    "ar-IQ": ["ar"],
    "ar-KW": ["ar"],
    "ar-QA": ["ar"],
    "ar-BH": ["ar"],
    "ar-OM": ["ar"],
    "ar-JO": ["ar"],
    "ar-LB": ["ar"],
    "ar-TN": ["ar"],
    "ar-LY": ["ar"],
    "ar-SD": ["ar"],
    "ar-YE": ["ar"],
    # ── Norwegian ────────────────────────────────────────────────────────
    "nb": ["no"],
    "nn": ["nb", "no"],
    # ── Malay ────────────────────────────────────────────────────────────
    "ms-MY": ["ms"],
    "ms-SG": ["ms"],
    "ms-BN": ["ms"],
}


def merge_fallbacks(
    overrides: Mapping[str, list[str]] | None = None,
    *,
    base: Mapping[str, list[str]] | None = None,
    merge_defaults: bool = True,
) -> dict[str, list[str]]:
    """Build a fallback map by merging *overrides* on top of a base map.

    Parameters
    ----------
    overrides:
        Per-locale fallback chains that take precedence over the base map.
        When a key already exists in the base map its chain is **replaced**
        entirely (not concatenated).
    base:
        Starting fallback map.  Defaults to :data:`DEFAULT_FALLBACKS`.
    merge_defaults:
        If ``True`` (the default) start from *base* and layer *overrides* on
        top.  If ``False`` return only *overrides* (or an empty dict when
        *overrides* is ``None``).

    Returns
    -------
    dict[str, list[str]]
        A new dict — the inputs are never mutated.
    """
    if not merge_defaults:
        if overrides is None:
            return {}
        return {k: list(v) for k, v in overrides.items()}

    if base is None:
        base = DEFAULT_FALLBACKS

    result = {k: list(v) for k, v in base.items()}

    if overrides:
        for key, chain in overrides.items():
            result[key] = list(chain)

    return result
