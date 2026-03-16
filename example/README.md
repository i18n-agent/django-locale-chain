# django-locale-chain Example

A minimal Django project demonstrating locale fallback chains.

## Setup

```bash
# Install the library (editable mode from parent directory)
cd .. && pip install -e .

# Install dependencies
cd example
pip install -r requirements.txt

# Run the server
python manage.py runserver 8111
```

## Test the Fallback Chain

The example configures a fallback chain: `pt-BR -> pt -> en`

Three translation strings are defined with partial coverage:

| Key       | en (default)             | pt       | pt_BR |
|-----------|--------------------------|----------|-------|
| greeting  | Hello                    | Ola      | Oi    |
| farewell  | Goodbye                  | Adeus    | --    |
| welcome   | Welcome to LocaleChain   | --       | --    |

When requesting with `Accept-Language: pt-BR`:

```bash
curl -H "Accept-Language: pt-BR" http://localhost:8111/
```

Expected response:

```json
{
  "language": "pt-br",
  "greeting": "Oi",
  "farewell": "Adeus",
  "welcome": "Welcome to LocaleChain"
}
```

- **greeting** resolves from `pt_BR` (direct match)
- **farewell** falls back to `pt` (first fallback in chain)
- **welcome** falls back to `en` (project default language)
