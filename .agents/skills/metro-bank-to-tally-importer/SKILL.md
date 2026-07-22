---
name: metro-bank-to-tally-importer
description: >-
  Parses Metro Bank PDF statements to extract transactions, groups them by
  merchant/type, maps them to Tally ledgers, and generates Tally ERP9/Prime
  compatible masters.xml and vouchers.xml.
---

# Metro Bank to Tally Importer

## Overview
This skill automates the extraction of transaction data from Metro Bank PDF statements and converts it into Tally ERP9 / Tally Prime compatible XML files (`masters.xml` for ledgers and `vouchers.xml` for Payment/Receipt entries).

## Dependencies
- Requires `uv` for executing the Python script in an isolated environment.
- Python dependencies: `PyMuPDF` (installed automatically via inline script metadata).

## Quick Start
To process a statement and generate both masters and vouchers:
```bash
uv run scripts/metro_to_tally.py process --input "Statement.pdf" --masters-output "masters.xml" --vouchers-output "vouchers.xml"
```

## Utility Scripts

The skill provides a Python script `scripts/metro_to_tally.py` with the following commands:

### `process`
Parses the PDF, identifies unique transactions, maps them to default Tally ledgers, and generates both `masters.xml` and `vouchers.xml`.

**Usage:**
```bash
uv run scripts/metro_to_tally.py process --input <path_to_pdf_directory> --masters-output <path_to_masters_xml> --vouchers-output <path_to_vouchers_xml>
```

## Common Mistakes
- **Incorrect PDF format:** Ensure the input is a native Metro Bank PDF statement, not a scanned image.
- **Unmapped Ledgers:** The script uses a basic heuristic for ledger mapping. Some unique transactions may fall back to a "Suspense" or "Sundry Creditors" account and require manual correction in Tally.
