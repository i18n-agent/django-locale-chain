"""Pytest configuration — minimal Django settings for django_locale_chain tests."""

from __future__ import annotations

import django
from django.conf import settings


def pytest_configure(config):
    """Configure minimal Django settings before any test collection."""
    if not settings.configured:
        settings.configure(
            DATABASES={
                "default": {
                    "ENGINE": "django.db.backends.sqlite3",
                    "NAME": ":memory:",
                }
            },
            INSTALLED_APPS=[
                "django.contrib.contenttypes",
            ],
            MIDDLEWARE=[
                "django.middleware.locale.LocaleMiddleware",
                "django_locale_chain.middleware.LocaleChainMiddleware",
            ],
            LANGUAGE_CODE="en",
            LANGUAGES=[
                ("en", "English"),
                ("pt-br", "Brazilian Portuguese"),
                ("pt", "Portuguese"),
                ("fr", "French"),
                ("fr-ca", "Canadian French"),
                ("de", "German"),
                ("de-at", "Austrian German"),
                ("es", "Spanish"),
                ("es-mx", "Mexican Spanish"),
                ("zh-hans", "Simplified Chinese"),
                ("zh-hant", "Traditional Chinese"),
                ("ar", "Arabic"),
                ("nb", "Norwegian Bokmal"),
                ("nn", "Norwegian Nynorsk"),
            ],
            USE_I18N=True,
            ROOT_URLCONF="tests.urls",
            SECRET_KEY="test-secret-key-for-django-locale-chain",
        )
        django.setup()
