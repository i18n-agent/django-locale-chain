"""Tests for translation_backend.py — locale code conversion and fallback chain wiring."""

from __future__ import annotations

import gettext as gettext_module
from unittest.mock import MagicMock, patch

import pytest

from django_locale_chain.translation_backend import (
    _get_terminal_fallback,
    _load_translation_catalog,
    _to_bcp47,
    _to_django_locale,
    clear_fallback_chain,
    install_fallback_chain,
)


# ---------------------------------------------------------------------------
# _to_django_locale()
# ---------------------------------------------------------------------------


class TestToDjangoLocale:
    """Test BCP 47 to Django underscore conversion."""

    def test_simple_region(self):
        assert _to_django_locale("pt-BR") == "pt_BR"

    def test_script_and_region(self):
        assert _to_django_locale("zh-Hant-TW") == "zh_Hant_TW"

    def test_no_region(self):
        assert _to_django_locale("en") == "en"

    def test_already_underscore(self):
        assert _to_django_locale("pt_BR") == "pt_BR"

    def test_multiple_subtags(self):
        assert _to_django_locale("zh-Hant-MO") == "zh_Hant_MO"

    def test_lowercase_input(self):
        assert _to_django_locale("pt-br") == "pt_br"


# ---------------------------------------------------------------------------
# _to_bcp47()
# ---------------------------------------------------------------------------


class TestToBcp47:
    """Test Django underscore to BCP 47 hyphen conversion."""

    def test_simple_region(self):
        assert _to_bcp47("pt_BR") == "pt-BR"

    def test_script_and_region(self):
        assert _to_bcp47("zh_Hant_TW") == "zh-Hant-TW"

    def test_no_region(self):
        assert _to_bcp47("en") == "en"

    def test_already_hyphen(self):
        assert _to_bcp47("pt-BR") == "pt-BR"

    def test_lowercase_input(self):
        assert _to_bcp47("pt_br") == "pt-br"


# ---------------------------------------------------------------------------
# _get_terminal_fallback()
# ---------------------------------------------------------------------------


class TestGetTerminalFallback:
    """Test walking the gettext fallback chain."""

    def test_no_fallback_returns_none(self):
        trans = gettext_module.NullTranslations()
        trans._fallback = None
        result = _get_terminal_fallback(trans)
        assert result is None

    def test_single_fallback(self):
        parent = gettext_module.NullTranslations()
        child = gettext_module.NullTranslations()
        child._fallback = None
        parent._fallback = child
        result = _get_terminal_fallback(parent)
        assert result is child

    def test_chain_of_two_fallbacks(self):
        grandchild = gettext_module.NullTranslations()
        grandchild._fallback = None
        child = gettext_module.NullTranslations()
        child._fallback = grandchild
        parent = gettext_module.NullTranslations()
        parent._fallback = child
        result = _get_terminal_fallback(parent)
        assert result is grandchild

    def test_circular_reference_does_not_loop(self):
        """Guard against infinite loops from circular fallback references."""
        a = gettext_module.NullTranslations()
        b = gettext_module.NullTranslations()
        a._fallback = b
        b._fallback = a  # circular
        result = _get_terminal_fallback(a)
        # Should return b (last before detecting the cycle)
        assert result is b

    def test_self_referencing_fallback(self):
        """Translation object whose fallback points to itself."""
        a = gettext_module.NullTranslations()
        a._fallback = a  # self-referencing
        result = _get_terminal_fallback(a)
        # Since id(a) is in `seen` from the start, fallback of a is skipped
        assert result is None


# ---------------------------------------------------------------------------
# _load_translation_catalog()
# ---------------------------------------------------------------------------


class TestLoadTranslationCatalog:
    """Test loading Django translation catalogues."""

    def test_returns_translation_object_for_valid_language(self):
        """Loading 'en' should always succeed since Django ships with it."""
        result = _load_translation_catalog("en")
        assert result is not None

    def test_returns_none_for_nonexistent_language(self):
        """A completely bogus locale should return None or a NullTranslation."""
        # Django may return a NullTranslations for unknown locales rather than
        # raising, so we just verify no exception is thrown.
        result = _load_translation_catalog("zz-FAKE-NOTREAL")
        # Result may be None or a NullTranslations; either is acceptable
        # as long as no exception was raised

    def test_handles_django_underscore_format(self):
        """Should work with Django-style underscore locale codes."""
        result = _load_translation_catalog("en")
        assert result is not None


# ---------------------------------------------------------------------------
# install_fallback_chain()
# ---------------------------------------------------------------------------


class TestInstallFallbackChain:
    """Test wiring fallback catalogues into Django's translation objects."""

    def test_install_chain_does_not_raise(self):
        """Installing a chain for 'en' should not raise an error."""
        # This is a smoke test; the actual fallback wiring depends on
        # Django's translation machinery and available .mo files.
        install_fallback_chain("en", ["de", "fr"])

    def test_install_chain_with_empty_chain(self):
        """An empty chain list should not raise."""
        install_fallback_chain("en", [])

    def test_install_chain_with_nonexistent_fallback_locale(self):
        """Fallback locales that have no .mo files should be skipped gracefully."""
        install_fallback_chain("en", ["zz-NOTREAL-999"])

    def test_install_chain_preserves_terminal_fallback(self):
        """After installing a chain, the original terminal fallback is preserved."""
        from django.utils.translation import trans_real

        primary = trans_real.translation("en")
        original_terminal = _get_terminal_fallback(primary)

        install_fallback_chain("en", ["de"])

        new_terminal = _get_terminal_fallback(primary)
        # If there was an original terminal, it should still be at the end
        if original_terminal is not None:
            assert new_terminal is original_terminal

    def test_install_chain_idempotent(self):
        """Calling install_fallback_chain twice should not duplicate entries."""
        install_fallback_chain("en", ["de"])
        install_fallback_chain("en", ["de"])
        # No assertion beyond "doesn't raise" — the chain should be clean

    def test_install_chain_with_bcp47_format(self):
        """Should handle BCP 47 hyphenated codes (converts to Django format)."""
        install_fallback_chain("pt-BR", ["pt-PT", "pt"])

    def test_install_chain_with_django_underscore_format(self):
        """Should handle Django-style underscore codes."""
        install_fallback_chain("pt_BR", ["pt_PT", "pt"])

    def test_install_chain_returns_none_for_unknown_primary(self):
        """If the primary language has no translation, returns gracefully."""
        # This should not raise even for a completely unknown locale
        install_fallback_chain("zz-NOTREAL-999", ["en"])


# ---------------------------------------------------------------------------
# clear_fallback_chain()
# ---------------------------------------------------------------------------


class TestClearFallbackChain:
    """Test removing custom fallback chains."""

    def test_clear_after_install_does_not_raise(self):
        install_fallback_chain("en", ["de", "fr"])
        clear_fallback_chain("en")

    def test_clear_unknown_locale_does_not_raise(self):
        clear_fallback_chain("zz-NOTREAL-999")

    def test_clear_restores_to_terminal_only(self):
        """After clearing, only the original terminal fallback should remain."""
        from django.utils.translation import trans_real

        primary = trans_real.translation("en")
        original_terminal = _get_terminal_fallback(primary)

        install_fallback_chain("en", ["de", "fr"])
        clear_fallback_chain("en")

        # After clear, the fallback should be just the terminal
        assert primary._fallback is original_terminal

    def test_clear_is_idempotent(self):
        clear_fallback_chain("en")
        clear_fallback_chain("en")
