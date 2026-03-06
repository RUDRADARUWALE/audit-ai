from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from .models import Invoice, LineItem


def _to_float(v: Any, default: float = 0.0) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def parse_json_invoice(path: Path) -> Invoice:
    data = json.loads(path.read_text())
    items = [
        LineItem(
            description=i.get("description", ""),
            quantity=_to_float(i.get("quantity", 0)),
            unit_rate=_to_float(i.get("unit_rate", 0)),
            amount=_to_float(i.get("amount", 0)),
            hsn_code=i.get("hsn_code"),
            gst_rate=_to_float(i.get("gst_rate"), default=0.0),
        )
        for i in data.get("items", [])
    ]

    return Invoice(
        invoice_id=data.get("invoice_id", path.stem),
        vendor_name=data.get("vendor_name", "UNKNOWN_VENDOR"),
        invoice_date=data.get("invoice_date", "1970-01-01"),
        items=items,
        subtotal=_to_float(data.get("subtotal")),
        gst_amount=_to_float(data.get("gst_amount")),
        total_amount=_to_float(data.get("total_amount")),
        currency=data.get("currency", "INR"),
        raw_source=str(path),
    )


def parse_csv_invoice(path: Path) -> Invoice:
    rows = list(csv.DictReader(path.read_text().splitlines()))
    if not rows:
        raise ValueError(f"CSV invoice has no rows: {path}")

    meta = rows[0]
    items: list[LineItem] = []
    for row in rows:
        items.append(
            LineItem(
                description=row.get("description", ""),
                quantity=_to_float(row.get("quantity", 0)),
                unit_rate=_to_float(row.get("unit_rate", 0)),
                amount=_to_float(row.get("amount", 0)),
                hsn_code=row.get("hsn_code") or None,
                gst_rate=_to_float(row.get("gst_rate"), default=0.0),
            )
        )

    subtotal = round(sum(i.amount for i in items), 2)
    gst = round(sum(i.amount * ((i.gst_rate or 0) / 100) for i in items), 2)
    total = round(subtotal + gst, 2)

    return Invoice(
        invoice_id=meta.get("invoice_id", path.stem),
        vendor_name=meta.get("vendor_name", "UNKNOWN_VENDOR"),
        invoice_date=meta.get("invoice_date", "1970-01-01"),
        items=items,
        subtotal=subtotal,
        gst_amount=gst,
        total_amount=total,
        raw_source=str(path),
    )


def parse_pdf_invoice(path: Path) -> Invoice:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise RuntimeError("pypdf not installed. Install requirements.txt") from exc

    reader = PdfReader(str(path))
    text = "\n".join((page.extract_text() or "") for page in reader.pages)

    # Lightweight fallback parser for simple key:value text-based PDFs.
    pairs = {}
    for line in text.splitlines():
        if ":" in line:
            key, val = line.split(":", 1)
            pairs[key.strip().lower()] = val.strip()

    return Invoice(
        invoice_id=pairs.get("invoice_id", path.stem),
        vendor_name=pairs.get("vendor_name", "UNKNOWN_VENDOR"),
        invoice_date=pairs.get("invoice_date", "1970-01-01"),
        items=[],
        subtotal=_to_float(pairs.get("subtotal")),
        gst_amount=_to_float(pairs.get("gst_amount")),
        total_amount=_to_float(pairs.get("total_amount")),
        raw_source=str(path),
    )


def parse_txt_invoice(path: Path) -> Invoice:
    pairs = {}
    items: list[LineItem] = []
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line:
            continue
        if line.lower().startswith("item|"):
            # item|description|qty|rate|amount|hsn|gst
            _, desc, qty, rate, amount, hsn, gst = (line.split("|") + ["", ""])[:7]
            items.append(
                LineItem(
                    description=desc,
                    quantity=_to_float(qty),
                    unit_rate=_to_float(rate),
                    amount=_to_float(amount),
                    hsn_code=hsn or None,
                    gst_rate=_to_float(gst),
                )
            )
            continue
        if ":" in line:
            k, v = line.split(":", 1)
            pairs[k.strip().lower()] = v.strip()

    subtotal = _to_float(pairs.get("subtotal"), default=round(sum(i.amount for i in items), 2))
    gst = _to_float(
        pairs.get("gst_amount"),
        default=round(sum(i.amount * ((i.gst_rate or 0) / 100) for i in items), 2),
    )
    total = _to_float(pairs.get("total_amount"), default=round(subtotal + gst, 2))

    return Invoice(
        invoice_id=pairs.get("invoice_id", path.stem),
        vendor_name=pairs.get("vendor_name", "UNKNOWN_VENDOR"),
        invoice_date=pairs.get("invoice_date", "1970-01-01"),
        items=items,
        subtotal=subtotal,
        gst_amount=gst,
        total_amount=total,
        raw_source=str(path),
    )


def parse_invoice(path: Path) -> Invoice:
    suffix = path.suffix.lower()
    if suffix == ".json":
        return parse_json_invoice(path)
    if suffix == ".csv":
        return parse_csv_invoice(path)
    if suffix == ".txt":
        return parse_txt_invoice(path)
    if suffix == ".pdf":
        return parse_pdf_invoice(path)
    raise ValueError(f"Unsupported invoice format: {path.suffix}")


def parse_invoice_folder(folder: Path) -> list[Invoice]:
    invoices = []
    for path in sorted(folder.iterdir()):
        if path.is_file() and path.suffix.lower() in {".json", ".csv", ".txt", ".pdf"}:
            invoices.append(parse_invoice(path))
    return invoices
