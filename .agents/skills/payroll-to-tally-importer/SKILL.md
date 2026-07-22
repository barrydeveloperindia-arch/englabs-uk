---
name: payroll-to-tally-importer
description: Extracts monthly payroll data from summary and payslip PDFs, deduplicates records, and generates Tally ERP9/Prime compatible XMLs for masters and journal vouchers.
---

# Payroll to Tally Importer

This skill automates the extraction of payroll data from a mix of "Payroll Summary" and "Payslips" PDFs and imports them into Tally as Journal Vouchers.

## How it works
1. **Extraction (`extract_payroll.py`)**: Uses `PyMuPDF (fitz)` to read all PDFs in a target folder. It authenticates with the provided password if they are encrypted, and dumps all text.
2. **XML Generation (`generate_payroll_tally.py`)**: Parses the raw text to extract Employee Names, Dates, Gross Pay, Taxes, Employee NICs, Employer NICs, Net Pay, Employee Pension, and Employer Pension. It accurately deduplicates records if an employee appears in both a Summary and a Payslip for the same month. It dynamically generates `payroll_masters.xml` to create any missing ledgers (Employee Name, Employer NICs, Employer Pension, etc.) and `payroll_vouchers.xml` containing the perfectly balanced double-entry Journal Vouchers.
3. **Tally Push (`push_payroll.py`)**: Pushes the XMLs to Tally running locally on `http://localhost:9000`.

## Tally Journal Voucher Structure
- **Debit**: Employee Salary Expense (Gross Pay)
- **Debit**: Employer NICs Expense
- **Debit**: Employer Pension Expense
- **Credit**: Employee Salary Payable (Take-home Pay)
- **Credit**: Taxes(Hmrc) Payable (Tax + Emp NIC + Empr NIC)
- **Credit**: Pension Payable (Emp Pension + Empr Pension)
