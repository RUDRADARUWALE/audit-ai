from __future__ import annotations

from collections import defaultdict
from statistics import mean, pstdev

from .models import Finding, Invoice


MYSTERY_SURCHARGE_HINTS = {
    "misc",
    "other",
    "service fee",
    "handling",
    "adjustment",
    "admin fee",
}


def check_calculation_errors(invoice: Invoice) -> list[Finding]:
    findings: list[Finding] = []
    recomputed_subtotal = round(sum(item.amount for item in invoice.items), 2)
    recomputed_gst = round(
        sum(item.amount * ((item.gst_rate or 0.0) / 100.0) for item in invoice.items), 2
    )
    recomputed_total = round(recomputed_subtotal + recomputed_gst, 2)

    delta = round(invoice.total_amount - recomputed_total, 2)
    if abs(delta) > 1.0:
        findings.append(
            Finding(
                finding_type="calculation_error",
                severity="high",
                message=f"Invoice total mismatch: billed {invoice.total_amount}, expected {recomputed_total}",
                estimated_overcharge=max(delta, 0.0),
                metadata={"expected_total": recomputed_total},
            )
        )

    return findings


def check_gst_and_hsn(invoice: Invoice, contract: dict) -> list[Finding]:
    findings: list[Finding] = []
    allowed_rates = set(contract.get("allowed_gst_rates", []))
    hsn_map = contract.get("hsn_to_gst", {})

    for item in invoice.items:
        if item.gst_rate is not None and allowed_rates and item.gst_rate not in allowed_rates:
            estimated = item.amount * (item.gst_rate - min(allowed_rates)) / 100 if allowed_rates else 0
            findings.append(
                Finding(
                    finding_type="gst_rate_mismatch",
                    severity="high",
                    message=f"GST {item.gst_rate}% not allowed for item '{item.description}'",
                    estimated_overcharge=max(round(estimated, 2), 0.0),
                )
            )

        if item.hsn_code and item.gst_rate is not None and item.hsn_code in hsn_map:
            expected = float(hsn_map[item.hsn_code])
            if abs(expected - item.gst_rate) > 0.01:
                estimated = item.amount * (item.gst_rate - expected) / 100
                findings.append(
                    Finding(
                        finding_type="hsn_gst_mismatch",
                        severity="medium",
                        message=f"HSN {item.hsn_code} expects GST {expected}%, found {item.gst_rate}%",
                        estimated_overcharge=max(round(estimated, 2), 0.0),
                    )
                )

    return findings


def check_rate_card(invoice: Invoice, contract: dict) -> list[Finding]:
    findings: list[Finding] = []
    rate_card = contract.get("item_rate_card", {})

    for item in invoice.items:
        expected_rate = rate_card.get(item.description)
        if expected_rate is None:
            continue
        if item.unit_rate > float(expected_rate):
            overcharge = (item.unit_rate - float(expected_rate)) * item.quantity
            findings.append(
                Finding(
                    finding_type="rate_card_violation",
                    severity="high",
                    message=f"Item '{item.description}' unit rate {item.unit_rate} exceeds contract {expected_rate}",
                    estimated_overcharge=round(max(overcharge, 0.0), 2),
                    metadata={"contract_rate": expected_rate},
                )
            )

    return findings


def check_mystery_surcharges(invoice: Invoice, contract: dict) -> list[Finding]:
    findings: list[Finding] = []
    allowed_terms = {x.lower() for x in contract.get("allowed_surcharge_keywords", [])}

    for item in invoice.items:
        desc_lower = item.description.lower()
        if any(hint in desc_lower for hint in MYSTERY_SURCHARGE_HINTS):
            if not any(term in desc_lower for term in allowed_terms):
                findings.append(
                    Finding(
                        finding_type="mystery_surcharge",
                        severity="medium",
                        message=f"Potential unexplained surcharge line: '{item.description}'",
                        estimated_overcharge=round(item.amount, 2),
                    )
                )

    return findings


def check_historical_pricing(invoice: Invoice, historical: dict) -> list[Finding]:
    findings: list[Finding] = []
    vendor_hist = historical.get(invoice.vendor_name, {})

    for item in invoice.items:
        series = vendor_hist.get(item.description, [])
        if len(series) < 3:
            continue
        mu = mean(series)
        sigma = pstdev(series) or 1.0
        z = (item.unit_rate - mu) / sigma
        if z > 2.5:
            estimated = (item.unit_rate - mu) * item.quantity
            findings.append(
                Finding(
                    finding_type="historical_price_anomaly",
                    severity="medium",
                    message=(
                        f"Unit rate spike for '{item.description}': {item.unit_rate} vs historical mean {mu:.2f}"
                    ),
                    estimated_overcharge=round(max(estimated, 0.0), 2),
                    metadata={"z_score": round(z, 2), "historical_mean": round(mu, 2)},
                )
            )

    return findings


def check_duplicates(invoices: list[Invoice]) -> dict[str, list[Finding]]:
    by_key = defaultdict(list)
    for inv in invoices:
        key = (inv.vendor_name.lower(), inv.invoice_id.lower(), round(inv.total_amount, 2))
        by_key[key].append(inv)

    findings_by_invoice: dict[str, list[Finding]] = defaultdict(list)
    for _, group in by_key.items():
        if len(group) > 1:
            for dup in group[1:]:
                findings_by_invoice[dup.invoice_id].append(
                    Finding(
                        finding_type="duplicate_invoice",
                        severity="high",
                        message=(
                            f"Possible duplicate of invoice '{group[0].invoice_id}' for vendor '{dup.vendor_name}'"
                        ),
                        estimated_overcharge=round(dup.total_amount, 2),
                    )
                )

    return findings_by_invoice
