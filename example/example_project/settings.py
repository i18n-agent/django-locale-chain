"""
Minimal Django settings for the django-locale-chain example project.
"""

import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SECRET_KEY = "example-secret-key-not-for-production"

DEBUG = True

ALLOWED_HOSTS = ["*"]

INSTALLED_APPS = [
    "django.contrib.contenttypes",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django_locale_chain.middleware.LocaleChainMiddleware",
    "django.middleware.common.CommonMiddleware",
]

ROOT_URLCONF = "example_project.urls"

LANGUAGE_CODE = "en"

LANGUAGES = [
    ("en", "English"),
    ("pt", "Portuguese"),
    ("pt-br", "Brazilian Portuguese"),
]

USE_I18N = True

LOCALE_PATHS = [
    os.path.join(BASE_DIR, "locale"),
]

# Custom fallback chain for this example:
# pt-BR -> pt -> en (project default)
#
# With the default chains this would be pt-BR -> pt-PT -> pt -> en,
# but we have no pt-PT locale in this example so we simplify.
LOCALE_FALLBACK_CHAINS = {
    "pt-BR": ["pt"],
}
