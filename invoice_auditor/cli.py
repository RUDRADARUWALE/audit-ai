from __future__ import annotations

import argparse
import json
from pathlib import Path

from .engine import audit_batch


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="AI Invoice Auditor")
    parser.add_argument("--invoices", type=Path, required=True, help="Folder with invoice files")
    parser.add_argument("--contracts", type=Path, required=False, help="Path to contracts JSON")
    parser.add_argument("--historical", type=Path, required=False, help="Path to historical JSON")
    parser.add_argument("--out", type=Path, required=True, help="Output audit report JSON")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    report = audit_batch(args.invoices, args.contracts, args.historical)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2))

    print(json.dumps(report["summary"], indent=2))
    print(f"\nReport written to: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
