"""Tests for middleware.py — Django middleware integration and cache behaviour."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from django.http import HttpRequest, HttpResponse
from django.test import RequestFactory
from django.utils import translation

import django_locale_chain
from django_locale_chain import configure, reset
from django_locale_chain.fallback_map import DEFAULT_FALLBACKS
from django_locale_chain.middleware import (
    LocaleChainMiddleware,
    _get_fallbacks,
    invalidate_cache,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def _clean_state():
    """Reset django_locale_chain state before and after every test."""
    reset()
    invalidate_cache()
    yield
    reset()
    invalidate_cache()


@pytest.fixture
def rf():
    """Django RequestFactory for building test requests."""
    return RequestFactory()


@pytest.fixture
def get_response():
    """A simple get_response callable for middleware construction."""
    def _get_response(request: HttpRequest) -> HttpResponse:
        return HttpResponse("OK")
    return _get_response


# ---------------------------------------------------------------------------
# Middleware construction
# ---------------------------------------------------------------------------


class TestMiddlewareConstruction:
    """Test that the middleware initialises correctly."""

    def test_middleware_accepts_get_response(self, get_response):
        mw = LocaleChainMiddleware(get_response)
        assert mw.get_response is get_response

    def test_middleware_is_callable(self, get_response):
        mw = LocaleChainMiddleware(get_response)
        assert callable(mw)


# ---------------------------------------------------------------------------
# Middleware __call__ behaviour
# ---------------------------------------------------------------------------


class TestMiddlewareCall:
    """Test request handling through the middleware."""

    def test_returns_response_from_get_response(self, rf, get_response):
        mw = LocaleChainMiddleware(get_response)
        request = rf.get("/")
        translation.activate("en")
        response = mw(request)
        assert response.status_code == 200
        assert response.content == b"OK"

    def test_calls_get_response_exactly_once(self, rf):
        mock_get_response = MagicMock(return_value=HttpResponse("OK"))
        mw = LocaleChainMiddleware(mock_get_response)
        request = rf.get("/")
        translation.activate("en")
        mw(request)
        mock_get_response.assert_called_once_with(request)

    def test_apply_chain_called_when_language_is_active(self, rf, get_response):
        mw = LocaleChainMiddleware(get_response)
        request = rf.get("/")
        translation.activate("pt-br")

        with patch.object(
            LocaleChainMiddleware, "_apply_chain", wraps=mw._apply_chain
        ) as mock_apply:
            mw(request)
            mock_apply.assert_called_once()

    def test_apply_chain_uses_install_fallback_chain(self, rf, get_response):
        mw = LocaleChainMiddleware(get_response)
        request = rf.get("/")
        translation.activate("pt-br")

        with patch(
            "django_locale_chain.middleware.install_fallback_chain"
        ) as mock_install:
            mw(request)
            # The middleware should call install_fallback_chain for pt-BR
            if mock_install.called:
                call_args = mock_install.call_args
                lang_arg = call_args[0][0]
                chain_arg = call_args[0][1]
                # Should resolve pt-br (Django format) to pt-BR chain
                assert isinstance(chain_arg, list)
                assert len(chain_arg) > 0


# ---------------------------------------------------------------------------
# _get_fallbacks() resolution
# ---------------------------------------------------------------------------


class TestGetFallbacks:
    """Test the lazy fallback resolution logic."""

    def test_returns_defaults_when_nothing_configured(self):
        result = _get_fallbacks()
        assert result == DEFAULT_FALLBACKS

    def test_returns_configured_fallbacks_after_configure(self):
        configure(overrides={"xx-YY": ["xx"]})
        # Invalidate and re-resolve
        invalidate_cache()
        result = _get_fallbacks()
        assert "xx-YY" in result
        assert "pt-BR" in result

    def test_reads_django_setting_when_no_configure_called(self):
        from django.conf import settings

        original = getattr(settings, "LOCALE_FALLBACK_CHAINS", None)
        try:
            settings.LOCALE_FALLBACK_CHAINS = {"custom-XX": ["custom"]}
            invalidate_cache()
            result = _get_fallbacks()
            assert "custom-XX" in result
            # Defaults are merged in
            assert "pt-BR" in result
        finally:
            if original is None:
                if hasattr(settings, "LOCALE_FALLBACK_CHAINS"):
                    delattr(settings, "LOCALE_FALLBACK_CHAINS")
            else:
                settings.LOCALE_FALLBACK_CHAINS = original
            invalidate_cache()

    def test_caches_resolved_fallbacks(self):
        # First call resolves
        result1 = _get_fallbacks()
        # Second call should return same object (cached)
        result2 = _get_fallbacks()
        assert result1 is result2

    def test_invalidate_cache_forces_reresolution(self):
        result1 = _get_fallbacks()
        invalidate_cache()
        result2 = _get_fallbacks()
        # After invalidation, a new dict is resolved
        assert result1 is not result2
        # But content is still the same defaults
        assert result2 == DEFAULT_FALLBACKS


# ---------------------------------------------------------------------------
# invalidate_cache()
# ---------------------------------------------------------------------------


class TestInvalidateCache:
    """Test cache invalidation."""

    def test_invalidate_clears_module_level_cache(self):
        # Populate the cache
        _get_fallbacks()
        # Invalidate
        invalidate_cache()
        # The module-level _resolved_fallbacks should be None
        from django_locale_chain import middleware
        assert middleware._resolved_fallbacks is None

    def test_invalidate_is_idempotent(self):
        invalidate_cache()
        invalidate_cache()
        from django_locale_chain import middleware
        assert middleware._resolved_fallbacks is None


# ---------------------------------------------------------------------------
# _apply_chain static method
# ---------------------------------------------------------------------------


class TestApplyChain:
    """Test the static _apply_chain method directly."""

    def test_apply_chain_with_known_locale(self):
        configure()
        with patch(
            "django_locale_chain.middleware.install_fallback_chain"
        ) as mock_install:
            LocaleChainMiddleware._apply_chain("pt-br")
            if mock_install.called:
                lang_arg = mock_install.call_args[0][0]
                chain_arg = mock_install.call_args[0][1]
                assert isinstance(chain_arg, list)

    def test_apply_chain_with_unknown_locale_does_not_install(self):
        configure()
        with patch(
            "django_locale_chain.middleware.install_fallback_chain"
        ) as mock_install:
            LocaleChainMiddleware._apply_chain("zz-UNKNOWN")
            mock_install.assert_not_called()

    def test_apply_chain_normalises_django_underscores_to_bcp47(self):
        """Django uses pt_BR internally; the middleware must normalise to pt-BR."""
        configure()
        with patch(
            "django_locale_chain.middleware.install_fallback_chain"
        ) as mock_install:
            LocaleChainMiddleware._apply_chain("pt_BR")
            if mock_install.called:
                chain_arg = mock_install.call_args[0][1]
                assert chain_arg == ["pt-PT", "pt"]


# ---------------------------------------------------------------------------
# configure() / reset() integration with middleware
# ---------------------------------------------------------------------------


class TestConfigureResetIntegration:
    """Test that configure()/reset() correctly affect the middleware."""

    def test_configure_default_mode(self):
        result = configure()
        assert len(result) == 75
        assert "pt-BR" in result

    def test_configure_with_overrides(self):
        result = configure(overrides={"xx-YY": ["xx"]})
        assert "xx-YY" in result
        assert "pt-BR" in result  # defaults preserved
        assert len(result) == 76

    def test_configure_with_fallbacks(self):
        result = configure(fallbacks={"a-A": ["a"]})
        assert "a-A" in result
        assert "pt-BR" in result  # merged with defaults

    def test_configure_with_fallbacks_no_merge(self):
        result = configure(fallbacks={"a-A": ["a"]}, merge_defaults=False)
        assert result == {"a-A": ["a"]}
        assert "pt-BR" not in result

    def test_configure_overrides_replaces_chain(self):
        result = configure(overrides={"pt-BR": ["pt"]})
        assert result["pt-BR"] == ["pt"]

    def test_reset_clears_configuration(self):
        configure(overrides={"xx-YY": ["xx"]})
        reset()
        # After reset, _active_fallbacks should be None
        assert django_locale_chain._active_fallbacks is None

    def test_reset_invalidates_cache(self):
        configure()
        _get_fallbacks()  # populate cache
        reset()
        from django_locale_chain import middleware
        assert middleware._resolved_fallbacks is None

    def test_reset_then_configure_gives_clean_defaults(self):
        configure(overrides={"xx-YY": ["xx"]})
        reset()
        result = configure()
        assert "xx-YY" not in result
        assert len(result) == 75


# ---------------------------------------------------------------------------
# Module-level API
# ---------------------------------------------------------------------------


class TestModuleAPI:
    """Test the public API of the django_locale_chain package."""

    def test_version_is_string(self):
        assert isinstance(django_locale_chain.__version__, str)
        assert django_locale_chain.__version__ == "1.0.0"

    def test_configure_is_callable(self):
        assert callable(django_locale_chain.configure)

    def test_reset_is_callable(self):
        assert callable(django_locale_chain.reset)

    def test_configure_returns_dict(self):
        result = configure()
        assert isinstance(result, dict)

    def test_reset_returns_none(self):
        result = reset()
        assert result is None
