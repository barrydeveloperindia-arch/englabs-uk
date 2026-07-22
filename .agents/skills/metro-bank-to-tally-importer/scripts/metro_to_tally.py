# /// script
# requires-python = ">=3.9"
# dependencies = [
#     "pymupdf",
# ]
# ///

import argparse
import json
import sys
import os
import re
import xml.etree.ElementTree as ET
from datetime import datetime

try:
    import fitz  # PyMuPDF
except ImportError:
    print("Error: PyMuPDF (fitz) is not installed.", file=sys.stderr)
    sys.exit(1)

def get_ledger_info(description):
    desc_upper = description.upper()
    if "ACCOUNT MAINTENANCE" in desc_upper or "TRANSACTION CHARGES" in desc_upper or "DEBIT INTEREST" in desc_upper:
        return "Bank Charges", "Indirect Expenses"
    elif "EE LIMITED" in desc_upper:
        return "Ee Limited Internet", "Indirect Expenses"
    elif "HMRC" in desc_upper:
        return "Taxes(Hmrc) Payable", "Duties & Taxes"
    elif "ANAND" in desc_upper or "ANDREW OFFORD" in desc_upper or "JASPINDER KAUR" in desc_upper or "P KAUR" in desc_upper or "DAKSHAT TRIVEDI" in desc_upper or "MANJIT SINGH" in desc_upper or "SAHIL KUMAR" in desc_upper:
        name = description
        for k in ["Inward Payment", "Outward Faster Payment"]: name = name.replace(k, "").strip()
        if not name: name = "Unknown Debtor"
        for b in ["TSB", "LLOYDS BANK PLC", "HSBC UK BANK PLC", "BARCLAYS BANK UK PLC", "STARLING BANK LTD", "NAT WEST BANK PLC"]: name = name.replace(b, "").strip()
        return name.title(), "Sundry Debtors"
    elif "CHEQUE DEPOSIT" in desc_upper or "INWARD PAYMENT" in desc_upper or "OUTWARD FASTER PAYMENT" in desc_upper or "UNPAID OUTWARD" in desc_upper or "ACCOUNT TO ACCOUNT" in desc_upper:
        if "WILMER RETAIL" in desc_upper or "GEOMIQ" in desc_upper or "MAXSHELF" in desc_upper or "PRESTIGE" in desc_upper or "EASYSHELF" in desc_upper or "HAYLOCK" in desc_upper or "HEATWORKS" in desc_upper or "KBS STRUCTURAL" in desc_upper or "NABAILE" in desc_upper or "UNION SHOP" in desc_upper:
             name = description
             for k in ["Inward Payment", "Outward Faster Payment", "Account to Account Transfer", "advance", "concret", "concrete pour", "consultancyadvance", "fridge", "shrlving", "plaster", "shelving", "shop front", "sign"]:
                 name = re.compile(re.escape(k), re.IGNORECASE).sub('', name).strip()
             for b in ["TSB", "LLOYDS BANK PLC", "HSBC UK BANK PLC", "BARCLAYS BANK UK PLC", "STARLING BANK LTD", "NAT WEST BANK PLC"]:
                 name = re.compile(re.escape(b), re.IGNORECASE).sub('', name).strip()
             if not name: name = "Unknown Creditor"
             return name.title(), "Sundry Creditors"
        return "Suspense Account", "Suspense Account"
    else:
        name = description
        name = re.sub(r'\d{2} [a-zA-Z]{3} \d{4}', '', name).strip()
        for k in ["Card Purchase Refund", "Card Purchase"]: name = re.compile(re.escape(k), re.IGNORECASE).sub('', name).strip()
        if not name: name = "Suspense Account"
        return name.title(), "Sundry Creditors"

def process_directory(pdf_dir, masters_output, vouchers_output):
    vouchers = []
    ledgers = set([("Metro Bank", "Bank Accounts")])
    for filename in os.listdir(pdf_dir):
        if not filename.endswith(".pdf"): continue
        doc = fitz.open(os.path.join(pdf_dir, filename))
        for page in doc:
            blocks = page.get_text("words")
            lines_by_y = {}
            for w in blocks:
                y = round(w[1] / 5) * 5
                if y not in lines_by_y: lines_by_y[y] = []
                lines_by_y[y].append(w)
                
            col_x = {'Date': -1, 'Transaction': -1, 'Money out': -1, 'Money in': -1, 'Balance': -1}
            for y in sorted(lines_by_y.keys()):
                line = sorted(lines_by_y[y], key=lambda i: i[0])
                line_str = " ".join([w[4] for w in line])
                if "Date" in line_str and "Transaction" in line_str:
                    for w in line:
                        if "Date" in w[4]: col_x['Date'] = w[0]
                        if "Transaction" in w[4]: col_x['Transaction'] = w[0]
                        if "out" in w[4] or ("Money" in w[4] and col_x['Money out'] == -1): col_x['Money out'] = w[0]
                        elif "in" in w[4] or "Money" in w[4]: col_x['Money in'] = w[0]
                        if "Balance" in w[4]: col_x['Balance'] = w[0]
                    break
                    
            if col_x['Date'] == -1: continue
            
            for y in sorted(lines_by_y.keys()):
                line = sorted(lines_by_y[y], key=lambda i: i[0])
                first_word = line[0][4]
                if first_word.isdigit() and len(first_word) <= 2:
                    date_str = " ".join([w[4] for w in line if w[0] < col_x['Transaction'] - 10])
                    try: dt = datetime.strptime(date_str, "%d %b %Y")
                    except: continue
                    desc_words = [w[4] for w in line if w[0] >= col_x['Transaction'] - 10 and (col_x['Money out'] == -1 or w[0] < col_x['Money out'] - 15)]
                    desc = " ".join(desc_words)
                    
                    if "Card Purchase" in desc or "Outward Faster" in desc or "Inward Payment" in desc or "Account to Account" in desc:
                        next_ys = [ny for ny in sorted(lines_by_y.keys()) if ny > y][:1]
                        for ny in next_ys:
                            nline = sorted(lines_by_y[ny], key=lambda i: i[0])
                            if not nline[0][4].isdigit():
                                ndesc = " ".join([w[4] for w in nline if w[0] >= col_x['Transaction'] - 10 and w[0] < col_x['Money out'] - 15])
                                if ndesc: desc += " " + ndesc
    
                    if "Balance brought forward" in desc or "Closing Balance" in desc: continue
                    
                    m_out_str = "".join([w[4] for w in line if col_x['Money out'] != -1 and w[0] >= col_x['Money out'] - 15 and (col_x['Money in'] == -1 or w[0] < col_x['Money in'] - 15)])
                    money_out = float(m_out_str.replace(',', '')) if m_out_str else 0.0
                    m_in_str = "".join([w[4] for w in line if col_x['Money in'] != -1 and w[0] >= col_x['Money in'] - 15 and w[0] < col_x['Balance'] - 15])
                    money_in = float(m_in_str.replace(',', '')) if m_in_str else 0.0
    
                    if money_out == 0 and money_in == 0: continue
                    ledger_name, ledger_group = get_ledger_info(desc)
                    ledgers.add((ledger_name, ledger_group))
                    vouchers.append({'date': dt.strftime("%Y%m%d"), 'desc': desc, 'money_out': money_out, 'money_in': money_in, 'ledger': ledger_name})

    generate_masters_xml(ledgers, masters_output)
    generate_vouchers_xml(vouchers, vouchers_output)
    print(f"Success! Processed {len(ledgers)} ledgers and {len(vouchers)} vouchers.")

def generate_masters_xml(ledgers, output_path):
    root = ET.Element("ENVELOPE")
    ET.SubElement(root, "HEADER").append(ET.Element("TALLYREQUEST"))
    root.find("HEADER/TALLYREQUEST").text = "Import Data"
    reqdata = ET.SubElement(ET.SubElement(ET.SubElement(root, "BODY"), "IMPORTDATA"), "REQUESTDATA")
    for name, group in ledgers:
        ledger = ET.SubElement(ET.SubElement(reqdata, "TALLYMESSAGE", {"xmlns:UDF": "TallyUDF"}), "LEDGER", {"NAME": name, "ACTION": "Create"})
        ET.SubElement(ET.SubElement(ledger, "NAME.LIST"), "NAME").text = name
        ET.SubElement(ledger, "PARENT").text = group
        ET.SubElement(ledger, "ISBILLWISEON").text = "No"
    ET.ElementTree(root).write(output_path, xml_declaration=True, encoding="utf-8")

def generate_vouchers_xml(vouchers, output_path):
    root = ET.Element("ENVELOPE")
    ET.SubElement(root, "HEADER").append(ET.Element("TALLYREQUEST"))
    root.find("HEADER/TALLYREQUEST").text = "Import Data"
    reqdata = ET.SubElement(ET.SubElement(ET.SubElement(root, "BODY"), "IMPORTDATA"), "REQUESTDATA")
    for i, v in enumerate(vouchers):
        vchtype = "Receipt" if v['money_in'] > 0 else "Payment"
        voucher = ET.SubElement(ET.SubElement(reqdata, "TALLYMESSAGE", {"xmlns:UDF": "TallyUDF"}), "VOUCHER", {"VCHTYPE": vchtype, "ACTION": "Create"})
        ET.SubElement(voucher, "DATE").text = v['date']
        ET.SubElement(voucher, "VOUCHERTYPENAME").text = vchtype
        ET.SubElement(voucher, "VOUCHERNUMBER").text = str(i + 1)
        ET.SubElement(voucher, "NARRATION").text = v['desc']
        
        l1 = ET.SubElement(voucher, "ALLLEDGERENTRIES.LIST")
        ET.SubElement(l1, "LEDGERNAME").text = "Metro Bank"
        ET.SubElement(l1, "ISDEEMEDPOSITIVE").text = "Yes" if vchtype == "Receipt" else "No"
        ET.SubElement(l1, "AMOUNT").text = f"{-v['money_in'] if vchtype == 'Receipt' else v['money_out']:.2f}"
        
        l2 = ET.SubElement(voucher, "ALLLEDGERENTRIES.LIST")
        ET.SubElement(l2, "LEDGERNAME").text = v['ledger']
        ET.SubElement(l2, "ISDEEMEDPOSITIVE").text = "No" if vchtype == "Receipt" else "Yes"
        ET.SubElement(l2, "AMOUNT").text = f"{v['money_in'] if vchtype == 'Receipt' else -v['money_out']:.2f}"
    ET.ElementTree(root).write(output_path, xml_declaration=True, encoding="utf-8")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("command")
    parser.add_argument("--input", required=True)
    parser.add_argument("--masters-output", required=True)
    parser.add_argument("--vouchers-output", required=True)
    args = parser.parse_args()
    if args.command == "process":
        process_directory(args.input, args.masters_output, args.vouchers_output)
