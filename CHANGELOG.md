## 1.0.0

- Initial release
- Default fallback chains for Chinese, Portuguese, Spanish, French, German, Italian, Dutch, English, Arabic, Norwegian, Malay
- Three configuration modes: default, override-merge, full-custom
- Django middleware (`LocaleChainMiddleware`) installs gettext fallback chains per-request
- Django settings support via `LOCALE_FALLBACK_CHAINS`
- Programmatic API via `configure()` and `reset()`
- Zero-config mode with 75 built-in fallback chains
- Uses Python's native `gettext.GNUTranslations.add_fallback` mechanism — no monkey-patching
- Compatible with Django 4.2, 5.0, and 5.1
