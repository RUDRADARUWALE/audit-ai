from __future__ import annotations

import json
from pathlib import Path

from .dashboard import build_summary
from .extractor import parse_invoice_folder
from .models import InvoiceAuditResult
from .rules import (
    check_calculation_errors,
    check_duplicates,
    check_gst_and_hsn,
    check_historical_pricing,
    check_mystery_surcharges,
    check_rate_card,
)


def _load_json(path: Path | None) -> dict:
    if path is None:
        return {}
    return json.loads(path.read_text())


def audit_batch(
    invoices_folder: Path,
    contracts_path: Path | None = None,
    historical_path: Path | None = None,
) -> dict:
    invoices = parse_invoice_folder(invoices_folder)
    contracts = _load_json(contracts_path)
    historical = _load_json(historical_path)

    duplicates = check_duplicates(invoices)

    results: list[InvoiceAuditResult] = []
    for invoice in invoices:
        contract = contracts.get(invoice.vendor_name, {})
        findings = []
        findings.extend(check_calculation_errors(invoice))
        findings.extend(check_gst_and_hsn(invoice, contract))
        findings.extend(check_rate_card(invoice, contract))
        findings.extend(check_mystery_surcharges(invoice, contract))
        findings.extend(check_historical_pricing(invoice, historical))
        findings.extend(duplicates.get(invoice.invoice_id, []))
        results.append(InvoiceAuditResult(invoice=invoice, findings=findings))

    summary = build_summary(results)

    return {
        "summary": summary,
        "invoices": [
            {
                "invoice_id": r.invoice.invoice_id,
                "vendor_name": r.invoice.vendor_name,
                "invoice_date": r.invoice.invoice_date,
                "total_amount": r.invoice.total_amount,
                "estimated_overcharge": r.estimated_overcharge,
                "expected_amount": r.expected_amount,
                "findings": [
                    {
                        "type": f.finding_type,
                        "severity": f.severity,
                        "message": f.message,
                        "estimated_overcharge": f.estimated_overcharge,
                        "metadata": f.metadata,
                    }
                    for f in r.findings
                ],
            }
            for r in results
        ],
    }
