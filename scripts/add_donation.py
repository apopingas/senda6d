#!/usr/bin/env python3
"""Registra un aporte real desde Vaki en docs/data/donations.json.

Solo usa la biblioteca estándar de Python. Recalcula automáticamente
total_net_usd, total_gross_usd, count y last_updated.

Ejemplos:
    python3 scripts/add_donation.py --alias "Anónimo" --amount 42000 --currency COP --net-usd 9.20 --note "Vaki apoyo App Store"
    python3 scripts/add_donation.py --alias "Camila" --amount 10 --currency USD --rate 1.0 --net-usd 9.10
    python3 scripts/add_donation.py --amount 100000 --currency COP --rate 4200 --net-usd 22.10
"""

from __future__ import annotations

import argparse
from datetime import date
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
LEDGER_PATH = REPO_ROOT / "docs" / "data" / "donations.json"


def load_ledger(path: Path) -> dict:
    if not path.exists():
        return {
            "currency": "USD",
            "goal_net_usd": 100.0,
            "platform": "Vaki",
            "purpose": "Apple Developer Program annual fee (free, signed App Store release)",
            "total_net_usd": 0.0,
            "total_gross_usd": 0.0,
            "count": 0,
            "last_updated": None,
            "donations": [],
            "expenses": [],
        }
    return json.loads(path.read_text(encoding="utf-8"))


def recompute(ledger: dict) -> dict:
    donations = ledger.get("donations", [])
    total_net = round(sum(float(d.get("net_usd", 0.0)) for d in donations), 2)
    total_gross = round(sum(float(d.get("gross_usd", 0.0)) for d in donations), 2)
    ledger["total_net_usd"] = total_net
    ledger["total_gross_usd"] = total_gross
    ledger["count"] = len(donations)
    if donations:
        ledger["last_updated"] = max(str(d.get("date", "")) for d in donations)
    else:
        ledger["last_updated"] = None
    return ledger


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Registra un aporte real de Vaki en docs/data/donations.json"
    )
    parser.add_argument("--date", default=date.today().isoformat(), help="Fecha YYYY-MM-DD (por defecto hoy)")
    parser.add_argument("--alias", default="Anónimo", help='Alias público o "Anónimo"')
    parser.add_argument("--platform", default="Vaki", help='Plataforma (por defecto "Vaki")')
    parser.add_argument("--amount", type=float, required=True, help="Monto bruto original aportado")
    parser.add_argument("--currency", choices=["COP", "USD"], required=True, help="Moneda original (COP o USD)")
    parser.add_argument(
        "--rate",
        type=float,
        default=None,
        help="Tasa de cambio COP por 1 USD (obligatoria si --currency COP y quieres calcular gross_usd exacto)",
    )
    parser.add_argument("--net-usd", type=float, required=True, help="Monto neto final recibido en USD tras comisiones")
    parser.add_argument("--note", default="", help="Nota pública opcional (sin datos privados)")
    parser.add_argument("--ledger", type=Path, default=LEDGER_PATH, help="Ruta a donations.json")
    args = parser.parse_args()

    if args.amount <= 0 or args.net_usd < 0:
        raise SystemExit("Error: --amount debe ser > 0 y --net-usd debe ser >= 0.")

    if args.currency == "USD":
        gross_usd = round(args.amount, 2)
        fx_rate = 1.0
    else:
        if args.rate is None or args.rate <= 0:
            raise SystemExit("Error: para aportes en COP indica --rate (COP por 1 USD), ej: --rate 4200.")
        fx_rate = round(args.rate, 4)
        gross_usd = round(args.amount / args.rate, 2)

    entry = {
        "date": args.date,
        "alias": args.alias.strip() or "Anónimo",
        "platform": args.platform.strip() or "Vaki",
        "gross_amount": round(args.amount, 2),
        "currency": args.currency,
        "fx_rate_cop_per_usd": fx_rate if args.currency == "COP" else None,
        "gross_usd": gross_usd,
        "net_usd": round(args.net_usd, 2),
        "note": args.note.strip(),
    }

    ledger = load_ledger(args.ledger)
    ledger.setdefault("donations", []).append(entry)
    ledger = recompute(ledger)

    args.ledger.parent.mkdir(parents=True, exist_ok=True)
    args.ledger.write_text(json.dumps(ledger, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"Aporte registrado en {args.ledger}:")
    print(f"  Fecha     : {entry['date']}")
    print(f"  Alias     : {entry['alias']}")
    print(f"  Bruto     : {entry['gross_amount']:.2f} {entry['currency']} (~${entry['gross_usd']:.2f} USD)")
    print(f"  Neto USD  : ${entry['net_usd']:.2f} USD")
    print(f"  Total neto: ${ledger['total_net_usd']:.2f} / ${ledger['goal_net_usd']:.2f} USD ({ledger['count']} aportes)")


if __name__ == "__main__":
    main()
