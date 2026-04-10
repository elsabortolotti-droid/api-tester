#!/usr/bin/env python3
"""
api_tester.py
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Tool QA per il test automatico di endpoint API REST.
Legge un file JSON con la lista degli endpoint,
esegue le chiamate e verifica status code,
tempo di risposta e schema della risposta.

Utilizzo:
  python3 api_tester.py endpoints.json
  python3 api_tester.py endpoints.json --export report.csv
  python3 api_tester.py endpoints.json --verbose

Requisiti:
  pip install requests jsonschema
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import json
import sys
import csv
import time
import argparse
from pathlib import Path
from datetime import datetime

try:
    import requests
except ImportError:
    print("Errore: installa requests con: pip install requests")
    sys.exit(1)

try:
    import jsonschema
    JSONSCHEMA_OK = True
except ImportError:
    JSONSCHEMA_OK = False

# ── Costanti ──────────────────────────────────────────────────────────────────
DEFAULT_TIMEOUT = 10
STATUS_PASS = "✅ PASS"
STATUS_FAIL = "❌ FAIL"
STATUS_WARN = "⚠️  WARN"


def load_endpoints(filepath):
    """Carica e valida il file JSON degli endpoint."""
    with open(filepath, encoding="utf-8") as f:
        data = json.load(f)

    if isinstance(data, list):
        return data
    if isinstance(data, dict) and "endpoints" in data:
        return data["endpoints"]

    raise ValueError("Il file JSON deve contenere una lista di endpoint o {'endpoints': [...]}")


def check_response(resp, expected):
    """Verifica la risposta contro i criteri attesi. Ritorna lista di risultati."""
    results = []

    # ── Status code ───────────────────────────────────────────────────────────
    expected_status = expected.get("status_code", 200)
    if resp.status_code == expected_status:
        results.append((STATUS_PASS, f"Status code: {resp.status_code}"))
    else:
        results.append((STATUS_FAIL, f"Status code: atteso {expected_status}, ricevuto {resp.status_code}"))

    # ── Tempo di risposta ─────────────────────────────────────────────────────
    max_ms = expected.get("max_response_time_ms", 2000)
    elapsed_ms = int(resp.elapsed.total_seconds() * 1000)
    if elapsed_ms <= max_ms:
        results.append((STATUS_PASS, f"Tempo risposta: {elapsed_ms}ms (max: {max_ms}ms)"))
    else:
        results.append((STATUS_WARN, f"Tempo risposta: {elapsed_ms}ms > {max_ms}ms"))

    # ── Chiavi obbligatorie nel body ──────────────────────────────────────────
    required_keys = expected.get("required_keys", [])
    if required_keys:
        try:
            body = resp.json()
            # Supporta sia oggetti che array
            obj = body[0] if isinstance(body, list) and body else body
            for key in required_keys:
                if key in obj:
                    results.append((STATUS_PASS, f"Chiave '{key}' presente"))
                else:
                    results.append((STATUS_FAIL, f"Chiave '{key}' MANCANTE nel body"))
        except Exception:
            results.append((STATUS_WARN, "Body non è JSON valido — skip verifica chiavi"))

    # ── Validazione schema JSON ───────────────────────────────────────────────
    schema = expected.get("schema")
    if schema and JSONSCHEMA_OK:
        try:
            body = resp.json()
            obj = body[0] if isinstance(body, list) and body else body
            jsonschema.validate(instance=obj, schema=schema)
            results.append((STATUS_PASS, "Schema JSON valido"))
        except jsonschema.ValidationError as e:
            results.append((STATUS_FAIL, f"Schema non valido: {e.message}"))
        except Exception as e:
            results.append((STATUS_WARN, f"Errore validazione schema: {e}"))

    # ── Testo atteso nel body ─────────────────────────────────────────────────
    contains = expected.get("body_contains")
    if contains:
        if contains in resp.text:
            results.append((STATUS_PASS, f"Body contiene: '{contains}'"))
        else:
            results.append((STATUS_FAIL, f"Body NON contiene: '{contains}'"))

    return results


def run_test(endpoint, verbose=False):
    """Esegue il test di un singolo endpoint."""
    name    = endpoint.get("name", endpoint.get("url", "N/A"))
    url     = endpoint["url"]
    method  = endpoint.get("method", "GET").upper()
    headers = endpoint.get("headers", {})
    body    = endpoint.get("body")
    timeout = endpoint.get("timeout", DEFAULT_TIMEOUT)
    expected = endpoint.get("expected", {})

    print(f"\n  🔍 {name}")
    print(f"     {method} {url}")

    try:
        start = time.time()
        resp = requests.request(
            method,
            url,
            headers=headers,
            json=body if body else None,
            timeout=timeout,
            allow_redirects=True
        )
        elapsed = int((time.time() - start) * 1000)

        checks = check_response(resp, expected)
        passed = sum(1 for s, _ in checks if s == STATUS_PASS)
        failed = sum(1 for s, _ in checks if s == STATUS_FAIL)
        warned = sum(1 for s, _ in checks if s == STATUS_WARN)

        overall = STATUS_PASS if failed == 0 else STATUS_FAIL

        if verbose or failed > 0:
            for status, msg in checks:
                print(f"     {status} {msg}")
        else:
            print(f"     {overall} — {passed} check OK, {warned} warning")

        return {
            "name":     name,
            "url":      url,
            "method":   method,
            "status":   overall,
            "http_code": resp.status_code,
            "time_ms":  elapsed,
            "passed":   passed,
            "failed":   failed,
            "warned":   warned,
            "checks":   checks,
            "error":    None
        }

    except requests.exceptions.Timeout:
        print(f"     {STATUS_FAIL} Timeout dopo {timeout}s")
        return {"name": name, "url": url, "method": method, "status": STATUS_FAIL,
                "http_code": None, "time_ms": None, "passed": 0, "failed": 1,
                "warned": 0, "checks": [], "error": "Timeout"}

    except requests.exceptions.ConnectionError as e:
        print(f"     {STATUS_FAIL} Connessione fallita")
        return {"name": name, "url": url, "method": method, "status": STATUS_FAIL,
                "http_code": None, "time_ms": None, "passed": 0, "failed": 1,
                "warned": 0, "checks": [], "error": "Connection Error"}

    except Exception as e:
        print(f"     {STATUS_FAIL} Errore: {e}")
        return {"name": name, "url": url, "method": method, "status": STATUS_FAIL,
                "http_code": None, "time_ms": None, "passed": 0, "failed": 1,
                "warned": 0, "checks": [], "error": str(e)}


def print_summary(results):
    total  = len(results)
    passed = sum(1 for r in results if r["status"] == STATUS_PASS)
    failed = total - passed

    print(f"\n{'━' * 60}")
    print(f"  📊 Riepilogo API Test")
    print(f"  Data   : {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"  Totale : {total} endpoint")
    print(f"  ✅ PASS : {passed}")
    print(f"  ❌ FAIL : {failed}")
    print(f"{'━' * 60}")

    if failed:
        print("\n── ENDPOINT CON ERRORI ──────────────────────────────────")
        for r in results:
            if r["status"] == STATUS_FAIL:
                err = r.get("error") or f"HTTP {r['http_code']}"
                print(f"  ❌ {r['name']} — {err}")

    print(f"\n{'━' * 60}")


def export_csv(results, output_path):
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Nome", "URL", "Metodo", "Status", "HTTP Code",
                         "Tempo (ms)", "Check OK", "Check FAIL", "Errore"])
        for r in results:
            writer.writerow([
                r["name"], r["url"], r["method"],
                "PASS" if r["status"] == STATUS_PASS else "FAIL",
                r["http_code"] or "", r["time_ms"] or "",
                r["passed"], r["failed"], r["error"] or ""
            ])
    print(f"\n  Report CSV salvato in: {output_path}")


def main():
    parser = argparse.ArgumentParser(
        description="API Tester — test automatico di endpoint REST"
    )
    parser.add_argument("input",     help="File JSON con gli endpoint da testare")
    parser.add_argument("--export",  metavar="FILE.csv", help="Esporta risultati in CSV")
    parser.add_argument("--verbose", action="store_true", help="Mostra tutti i check")
    args = parser.parse_args()

    filepath = Path(args.input)
    if not filepath.exists():
        print(f"Errore: '{filepath}' non trovato.")
        sys.exit(1)

    try:
        endpoints = load_endpoints(filepath)
    except Exception as e:
        print(f"Errore nel file JSON: {e}")
        sys.exit(1)

    print(f"\n{'━' * 60}")
    print(f"  🚀 API Tester — {len(endpoints)} endpoint da testare")
    print(f"{'━' * 60}")

    results = []
    for ep in endpoints:
        result = run_test(ep, verbose=args.verbose)
        results.append(result)

    print_summary(results)

    if args.export:
        export_csv(results, args.export)

    failed = sum(1 for r in results if r["status"] == STATUS_FAIL)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
