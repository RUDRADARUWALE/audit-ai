from __future__ import annotations

from collections import defaultdict

from .models import InvoiceAuditResult


def build_summary(results: list[InvoiceAuditResult]) -> dict:
    billed = round(sum(r.billed_amount for r in results), 2)
    expected = round(sum(r.expected_amount for r in results), 2)
    overcharge = round(sum(r.estimated_overcharge for r in results), 2)

    by_type = defaultdict(float)
    by_vendor = defaultdict(float)

    for result in results:
        vendor = result.invoice.vendor_name
        for finding in result.findings:
            by_type[finding.finding_type] += finding.estimated_overcharge
            by_vendor[vendor] += finding.estimated_overcharge

    return {
        "total_billed": billed,
        "total_expected": expected,
        "total_overcharge": overcharge,
        "overcharge_by_type": {k: round(v, 2) for k, v in sorted(by_type.items())},
        "overcharge_by_vendor": {k: round(v, 2) for k, v in sorted(by_vendor.items())},
        "invoice_count": len(results),
    }
