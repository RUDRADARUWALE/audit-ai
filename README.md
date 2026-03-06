# AI Invoice Auditor

A practical, code-first starter implementation for detecting vendor billing leakage:

- Ingest invoices from multiple formats (`.json`, `.csv`, `.txt`, and text-extractable `.pdf`)
- Extract normalized invoice fields (vendor, items, GST, HSN, totals)
- Audit against contract rate cards and historical behavior
- Flag:
  - GST rate mismatches
  - HSN code mismatches
  - Duplicate invoices
  - Mystery surcharges
  - Calculation errors
  - Contract rate violations
  - Historical pricing anomalies
- Generate:
  - Per-invoice findings with overcharge estimates
  - Batch summary for a finance-ready dashboard

> Note: OCR for scanned PDFs/images is intentionally pluggable. This starter includes hooks and graceful fallback, but not heavyweight OCR runtime dependencies by default.

## Why overcharges persist (business root-cause lens)

This project is designed around the structural reasons leakage survives:

1. **Rate-card drift**: contract terms change but AP checks don’t.
2. **Layout variability**: each vendor invoice looks different.
3. **Tax complexity**: GST/HSN errors hide in plain sight.
4. **Silent surcharges**: loosely named line items bypass controls.
5. **Weak feedback loops**: teams detect errors late, not at ingest.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Run a full synthetic demo:

```bash
python -m invoice_auditor.synthetic_data --out demo_data
python -m invoice_auditor.cli \
  --invoices demo_data/invoices \
  --contracts demo_data/contracts.json \
  --historical demo_data/historical_prices.json \
  --out demo_data/audit_report.json
```

## Inputs expected

### 1) Invoice files
- `json`: direct structured invoice
- `csv`: one line item per row
- `txt`: key/value blocks + optional item lines
- `pdf`: text-extractable PDF parsed via `pypdf`

### 2) Contracts / rate cards (`contracts.json`)

```json
{
  "Acme Logistics": {
    "allowed_gst_rates": [18],
    "hsn_to_gst": {"9965": 18},
    "item_rate_card": {
      "Freight per KM": 75.0,
      "Loading Charge": 1500.0
    },
    "allowed_surcharge_keywords": ["fuel adjustment"]
  }
}
```

### 3) Historical pricing (`historical_prices.json`)

```json
{
  "Acme Logistics": {
    "Freight per KM": [68, 70, 72, 71, 69]
  }
}
```

## Output shape

`audit_report.json` contains:
- per invoice:
  - normalized fields
  - findings
  - estimated overcharge
- batch summary:
  - total billed
  - total expected
  - total overcharge
  - overcharge by type
  - overcharge by vendor

## Accuracy and productionization path

To push extraction above 95% in real operations:

1. Add OCR engine (`tesseract`/cloud OCR) in `extractor.py`
2. Add vendor-specific parsers for top 10 vendors
3. Add human-in-loop correction UI for low-confidence fields
4. Persist corrected fields to continuously retrain extraction prompts/models
5. Add contract-versioning and validity-date logic

## Command reference

```bash
python -m invoice_auditor.cli --help
```

