import fitz
import os
import re
from datetime import datetime
import xml.etree.ElementTree as ET

pdf_dir = r"c:\Users\Administrator\OneDrive\MANGEMENT FILE\Documents\Antigravity\Englabs uk\Bank\metro bank"

# 1. Define Ledgers based on user instructions
# Groups:
# 1. Bank Charges -> Indirect Expenses
# 2. EE Limited -> Indirect Expenses (Internet)
# 3. HMRC -> Duties & Taxes (Taxes(Hmrc) Payable)
# 4,5,6. Creditors -> Sundry Creditors
# 7. Debtors -> Sundry Debtors
# 8. Suspense -> Suspense Account

def get_ledger_info(description):
    desc_upper = description.upper()
    
    if "ACCOUNT MAINTENANCE" in desc_upper or "TRANSACTION CHARGES" in desc_upper or "DEBIT INTEREST" in desc_upper:
        return "Bank Charges", "Indirect Expenses"
    elif "EE LIMITED" in desc_upper:
        return "Ee Limited Internet", "Indirect Expenses"
    elif "HMRC" in desc_upper:
        return "Taxes(Hmrc) Payable", "Duties & Taxes"
    elif "ANAND" in desc_upper or "ANDREW OFFORD" in desc_upper or "JASPINDER KAUR" in desc_upper or "P KAUR" in desc_upper or "DAKSHAT TRIVEDI" in desc_upper or "MANJIT SINGH" in desc_upper or "SAHIL KUMAR" in desc_upper:
        # User 7: Debtors (Subcontractors/Directors maybe, but user said Debtors)
        # Extract the name nicely
        name = description
        if "Inward Payment" in name: name = name.replace("Inward Payment", "").strip()
        if "Outward Faster Payment" in name: name = name.replace("Outward Faster Payment", "").strip()
        if not name: name = "Unknown Debtor"
        # strip bank names
        for b in ["TSB", "LLOYDS BANK PLC", "HSBC UK BANK PLC", "BARCLAYS BANK UK PLC", "STARLING BANK LTD", "NAT WEST BANK PLC"]:
            name = name.replace(b, "").strip()
        return name.title(), "Sundry Debtors"
    elif "CHEQUE DEPOSIT" in desc_upper or "INWARD PAYMENT" in desc_upper or "OUTWARD FASTER PAYMENT" in desc_upper or "UNPAID OUTWARD" in desc_upper or "ACCOUNT TO ACCOUNT" in desc_upper:
        if "WILMER RETAIL" in desc_upper or "GEOMIQ" in desc_upper or "MAXSHELF" in desc_upper or "PRESTIGE" in desc_upper or "EASYSHELF" in desc_upper or "HAYLOCK" in desc_upper or "HEATWORKS" in desc_upper or "KBS STRUCTURAL" in desc_upper or "NABAILE" in desc_upper or "UNION SHOP" in desc_upper:
             # Corporate clients -> Creditors (per instructions 4,5,6)
             name = description
             for k in ["Inward Payment", "Outward Faster Payment", "Account to Account Transfer", "advance", "concret", "concrete pour", "consultancyadvance", "fridge", "shrlving", "plaster", "shelving", "shop front", "sign"]:
                 name = re.compile(re.escape(k), re.IGNORECASE).sub('', name).strip()
             for b in ["TSB", "LLOYDS BANK PLC", "HSBC UK BANK PLC", "BARCLAYS BANK UK PLC", "STARLING BANK LTD", "NAT WEST BANK PLC"]:
                 name = re.compile(re.escape(b), re.IGNORECASE).sub('', name).strip()
             if not name: name = "Unknown Creditor"
             return name.title(), "Sundry Creditors"
        return "Suspense Account", "Suspense Account"
    else:
        # Default to Sundry Creditors for all Card Purchases (per instructions 4,5)
        name = description
        for k in ["Card Purchase Refund", "Card Purchase"]:
             name = re.compile(re.escape(k), re.IGNORECASE).sub('', name).strip()
        if not name: name = "Suspense Account"
        return name.title(), "Sundry Creditors"

vouchers = []
ledgers = set([("Metro Bank", "Bank Accounts")]) # Add bank ledger

for filename in os.listdir(pdf_dir):
    if not filename.endswith(".pdf"): continue
    
    doc = fitz.open(os.path.join(pdf_dir, filename))
    
    for page in doc:
        blocks = page.get_text("words")
        
        # Group words by Y coordinate
        lines_by_y = {}
        for w in blocks:
            x0, y0, x1, y1, text, block_no, line_no, word_no = w
            y = round(y0 / 5) * 5
            if y not in lines_by_y: lines_by_y[y] = []
            lines_by_y[y].append(w)
            
        # Determine columns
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
        
        # Process transactions
        for y in sorted(lines_by_y.keys()):
            line = sorted(lines_by_y[y], key=lambda i: i[0])
            first_word = line[0][4]
            if first_word.isdigit() and len(first_word) <= 2:
                # Date
                date_str = " ".join([w[4] for w in line if w[0] < col_x['Transaction'] - 10])
                try:
                    dt = datetime.strptime(date_str, "%d %b %Y")
                except:
                    continue # Not a valid date row
                    
                # Description
                desc_words = [w[4] for w in line if w[0] >= col_x['Transaction'] - 10 and (col_x['Money out'] == -1 or w[0] < col_x['Money out'] - 15)]
                desc = " ".join(desc_words)
                
                # Check for Card Purchase multi-line descriptions
                if "Card Purchase" in desc or "Outward Faster" in desc or "Inward Payment" in desc or "Account to Account" in desc:
                    # Look at next lines to append description
                    next_ys = [ny for ny in sorted(lines_by_y.keys()) if ny > y][:1] # Just next line
                    for ny in next_ys:
                        nline = sorted(lines_by_y[ny], key=lambda i: i[0])
                        if not nline[0][4].isdigit(): # If it doesn't start with a date
                            ndesc = " ".join([w[4] for w in nline if w[0] >= col_x['Transaction'] - 10 and w[0] < col_x['Money out'] - 15])
                            if ndesc: desc += " " + ndesc

                if "Balance brought forward" in desc or "Closing Balance" in desc: continue
                
                # Money out
                money_out_str = "".join([w[4] for w in line if col_x['Money out'] != -1 and w[0] >= col_x['Money out'] - 15 and (col_x['Money in'] == -1 or w[0] < col_x['Money in'] - 15)])
                money_out = float(money_out_str.replace(',', '')) if money_out_str else 0.0
                
                # Money in
                money_in_str = "".join([w[4] for w in line if col_x['Money in'] != -1 and w[0] >= col_x['Money in'] - 15 and w[0] < col_x['Balance'] - 15])
                money_in = float(money_in_str.replace(',', '')) if money_in_str else 0.0

                if money_out == 0 and money_in == 0: continue

                ledger_name, ledger_group = get_ledger_info(desc)
                ledgers.add((ledger_name, ledger_group))
                
                vouchers.append({
                    'date': dt.strftime("%Y%m%d"),
                    'desc': desc,
                    'money_out': money_out,
                    'money_in': money_in,
                    'ledger': ledger_name
                })

# Write Masters XML
masters_root = ET.Element("ENVELOPE")
ET.SubElement(masters_root, "HEADER").append(ET.Element("TALLYREQUEST"))
masters_root.find("HEADER/TALLYREQUEST").text = "Import Data"
body = ET.SubElement(masters_root, "BODY")
importdata = ET.SubElement(body, "IMPORTDATA")
reqdesc = ET.SubElement(importdata, "REQUESTDESC")
reportname = ET.SubElement(reqdesc, "REPORTNAME")
reportname.text = "All Masters"
reqdata = ET.SubElement(importdata, "REQUESTDATA")

for ledger_name, ledger_group in ledgers:
    tallymsg = ET.SubElement(reqdata, "TALLYMESSAGE", {"xmlns:UDF": "TallyUDF"})
    ledger = ET.SubElement(tallymsg, "LEDGER", {"NAME": ledger_name, "ACTION": "Create"})
    name_list = ET.SubElement(ledger, "NAME.LIST")
    ET.SubElement(name_list, "NAME").text = ledger_name
    ET.SubElement(ledger, "PARENT").text = ledger_group
    ET.SubElement(ledger, "ISBILLWISEON").text = "No"

tree = ET.ElementTree(masters_root)
tree.write(r"c:\Users\Administrator\OneDrive\MANGEMENT FILE\Documents\Antigravity\Englabs uk\masters.xml", xml_declaration=True, encoding="utf-8")

# Write Vouchers XML
vouchers_root = ET.Element("ENVELOPE")
ET.SubElement(vouchers_root, "HEADER").append(ET.Element("TALLYREQUEST"))
vouchers_root.find("HEADER/TALLYREQUEST").text = "Import Data"
vbody = ET.SubElement(vouchers_root, "BODY")
vimportdata = ET.SubElement(vbody, "IMPORTDATA")
vreqdesc = ET.SubElement(vimportdata, "REQUESTDESC")
vreportname = ET.SubElement(vreqdesc, "REPORTNAME")
vreportname.text = "Vouchers"
vreqdata = ET.SubElement(vimportdata, "REQUESTDATA")

for i, v in enumerate(vouchers):
    tallymsg = ET.SubElement(vreqdata, "TALLYMESSAGE", {"xmlns:UDF": "TallyUDF"})
    
    vchtype = "Receipt" if v['money_in'] > 0 else "Payment"
    
    voucher = ET.SubElement(tallymsg, "VOUCHER", {"VCHTYPE": vchtype, "ACTION": "Create"})
    ET.SubElement(voucher, "DATE").text = v['date']
    ET.SubElement(voucher, "VOUCHERTYPENAME").text = vchtype
    ET.SubElement(voucher, "VOUCHERNUMBER").text = str(i + 1)
    ET.SubElement(voucher, "NARRATION").text = v['desc']
    
    # Ledger Entry 1 (Bank)
    l1 = ET.SubElement(voucher, "ALLLEDGERENTRIES.LIST")
    ET.SubElement(l1, "LEDGERNAME").text = "Metro Bank"
    # For Receipt, Bank is debited (ISDEEMEDPOSITIVE = Yes, Amount = Negative)
    # For Payment, Bank is credited (ISDEEMEDPOSITIVE = No, Amount = Positive)
    is_deemed_positive_bank = "Yes" if vchtype == "Receipt" else "No"
    amt_bank = -v['money_in'] if vchtype == "Receipt" else v['money_out']
    
    ET.SubElement(l1, "ISDEEMEDPOSITIVE").text = is_deemed_positive_bank
    ET.SubElement(l1, "AMOUNT").text = f"{amt_bank:.2f}"
    
    # Ledger Entry 2 (Party/Expense)
    l2 = ET.SubElement(voucher, "ALLLEDGERENTRIES.LIST")
    ET.SubElement(l2, "LEDGERNAME").text = v['ledger']
    # For Receipt, Party is credited (ISDEEMEDPOSITIVE = No, Amount = Positive)
    # For Payment, Expense/Party is debited (ISDEEMEDPOSITIVE = Yes, Amount = Negative)
    is_deemed_positive_party = "No" if vchtype == "Receipt" else "Yes"
    amt_party = v['money_in'] if vchtype == "Receipt" else -v['money_out']
    
    ET.SubElement(l2, "ISDEEMEDPOSITIVE").text = is_deemed_positive_party
    ET.SubElement(l2, "AMOUNT").text = f"{amt_party:.2f}"

tree = ET.ElementTree(vouchers_root)
tree.write(r"c:\Users\Administrator\OneDrive\MANGEMENT FILE\Documents\Antigravity\Englabs uk\vouchers.xml", xml_declaration=True, encoding="utf-8")

print(f"Generated {len(ledgers)} Ledgers and {len(vouchers)} Vouchers.")
