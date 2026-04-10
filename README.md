# 🚀 API Tester

Tool QA per il test automatico di endpoint API REST. Legge un file JSON con la lista degli endpoint da testare, esegue le chiamate HTTP e verifica status code, tempo di risposta, chiavi obbligatorie nel body e schema JSON.

## Funzionalità

- Supporto GET, POST, PUT, PATCH, DELETE
- Verifica status code atteso
- Verifica tempo di risposta con soglia configurabile
- Verifica presenza di chiavi obbligatorie nel body JSON
- Validazione schema JSON (con jsonschema)
- Verifica testo atteso nel body
- Export report CSV
- Exit code 1 se ci sono test falliti (integrabile in CI/CD)

## Utilizzo

```bash
# Installa dipendenze
pip install requests jsonschema

# Esegui i test
python3 api_tester.py endpoints_example.json

# Modalità verbose (mostra tutti i check)
python3 api_tester.py endpoints_example.json --verbose

# Esporta report CSV
python3 api_tester.py endpoints_example.json --export report.csv
```

## Struttura file JSON

```json
{
  "endpoints": [
    {
      "name": "Get utenti",
      "url": "https://api.example.com/users",
      "method": "GET",
      "headers": {
        "Authorization": "Bearer TOKEN"
      },
      "expected": {
        "status_code": 200,
        "max_response_time_ms": 2000,
        "required_keys": ["id", "name", "email"],
        "body_contains": "admin"
      }
    },
    {
      "name": "Crea risorsa",
      "url": "https://api.example.com/posts",
      "method": "POST",
      "body": {
        "title": "Test",
        "userId": 1
      },
      "expected": {
        "status_code": 201,
        "required_keys": ["id", "title"]
      }
    }
  ]
}
```

## Esempio output

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  🚀 API Tester — 4 endpoint da testare
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  🔍 Get tutti gli utenti
     GET https://jsonplaceholder.typicode.com/users
     ✅ PASS — 3 check OK, 0 warning

  🔍 Crea nuovo post
     POST https://jsonplaceholder.typicode.com/posts
     ✅ PASS — 3 check OK, 0 warning

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  📊 Riepilogo API Test
  Totale : 4 endpoint
  ✅ PASS : 4
  ❌ FAIL : 0
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

## Requisiti

- Python 3.7+
- [requests](https://pypi.org/project/requests/)
- [jsonschema](https://pypi.org/project/jsonschema/) (opzionale, per validazione schema)

## Contesto

Progetto Python sviluppato per approfondire il QA testing su API REST. L'API testing è una delle competenze più richieste nei ruoli QA automation nel 2026 — questo tool permette di automatizzare verifiche che normalmente vengono fatte manualmente con Postman o strumenti simili.
