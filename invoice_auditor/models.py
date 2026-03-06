from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class LineItem:
    description: str
    quantity: float
    unit_rate: float
    amount: float
    hsn_code: str | None = None
    gst_rate: float | None = None


@dataclass
class Invoice:
    invoice_id: str
    vendor_name: str
    invoice_date: str
    items: list[LineItem]
    subtotal: float
    gst_amount: float
    total_amount: float
    currency: str = "INR"
    raw_source: str | None = None


@dataclass
class Finding:
    finding_type: str
    severity: str
    message: str
    estimated_overcharge: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class InvoiceAuditResult:
    invoice: Invoice
    findings: list[Finding]

    @property
    def billed_amount(self) -> float:
        return self.invoice.total_amount

    @property
    def estimated_overcharge(self) -> float:
        return round(sum(f.estimated_overcharge for f in self.findings), 2)

    @property
    def expected_amount(self) -> float:
        return round(max(self.billed_amount - self.estimated_overcharge, 0.0), 2)
