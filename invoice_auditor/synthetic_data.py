from __future__ import annotations

import argparse
import json
from pathlib import Path


def generate(out: Path) -> None:
    invoices_dir = out / "invoices"
    invoices_dir.mkdir(parents=True, exist_ok=True)

    contracts = {
        "Acme Logistics": {
            "allowed_gst_rates": [18],
            "hsn_to_gst": {"9965": 18},
            "item_rate_card": {
                "Freight per KM": 75.0,
                "Loading Charge": 1500.0,
                "Fuel Adjustment": 500.0,
            },
            "allowed_surcharge_keywords": ["fuel adjustment"],
        }
    }

    historical = {
        "Acme Logistics": {
            "Freight per KM": [68, 70, 72, 71, 69],
            "Loading Charge": [1400, 1450, 1500, 1500, 1490],
        }
    }

    clean_invoice = {
        "invoice_id": "ACME-1001",
        "vendor_name": "Acme Logistics",
        "invoice_date": "2026-01-10",
        "items": [
            {
                "description": "Freight per KM",
                "quantity": 100,
                "unit_rate": 75,
                "amount": 7500,
                "hsn_code": "9965",
                "gst_rate": 18,
            },
            {
                "description": "Loading Charge",
                "quantity": 1,
                "unit_rate": 1500,
                "amount": 1500,
                "hsn_code": "9965",
                "gst_rate": 18,
            },
        ],
        "subtotal": 9000,
        "gst_amount": 1620,
        "total_amount": 10620,
    }

    bad_invoice = {
        "invoice_id": "ACME-1002",
        "vendor_name": "Acme Logistics",
        "invoice_date": "2026-01-11",
        "items": [
            {
                "description": "Freight per KM",
                "quantity": 100,
                "unit_rate": 98,
                "amount": 9800,
                "hsn_code": "9965",
                "gst_rate": 28,
            },
            {
                "description": "Misc Handling",
                "quantity": 1,
                "unit_rate": 1000,
                "amount": 1000,
                "hsn_code": "9965",
                "gst_rate": 18,
            },
        ],
        "subtotal": 10800,
        "gst_amount": 3560,
        "total_amount": 14360,
    }

    dup_invoice = {**bad_invoice}

    (invoices_dir / "inv_clean.json").write_text(json.dumps(clean_invoice, indent=2))
    (invoices_dir / "inv_bad.json").write_text(json.dumps(bad_invoice, indent=2))
    (invoices_dir / "inv_duplicate.json").write_text(json.dumps(dup_invoice, indent=2))

    (out / "contracts.json").write_text(json.dumps(contracts, indent=2))
    (out / "historical_prices.json").write_text(json.dumps(historical, indent=2))


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate synthetic invoice auditing data")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    generate(args.out)
    print(f"Synthetic data generated at: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
