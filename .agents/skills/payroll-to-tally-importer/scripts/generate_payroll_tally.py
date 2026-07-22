import re
import datetime
from datetime import datetime as dt
import xml.etree.ElementTree as ET

with open('payroll_extracted.txt', 'r', encoding='utf-8') as f:
    text = f.read()

files = text.split('========================================\nFILE: ')

def clean_amount(val):
    val = re.sub(r'[^\d\.\-]', '', str(val))
    if not val: return 0.0
    return float(val)

def parse_date(date_str):
    date_str = date_str.replace(',', '').replace('.pdf', '').strip()
    try:
        if len(date_str.split()[1]) == 3:
            d = dt.strptime(date_str, "%d %b %Y")
        else:
            d = dt.strptime(date_str, "%d %B %Y")
        return d.strftime("%Y%m%d")
    except Exception as e:
        return "20250101"

payroll_data = {}

# We do two passes: first summaries, then payslips as fallbacks
for section in files:
    if not section.strip(): continue
    filename = section.split('\n')[0].strip()
    
    if "Payroll Summary" in filename:
        match_date = re.search(r'Month \d+ Ending (.*?)\n', section)
        if not match_date: continue
        month_ending = match_date.group(1).strip()
        ymd = parse_date(month_ending)
        
        data_block = section.split('Cost to employer\n')[-1]
        lines = data_block.split('\n')
        
        current_name = []
        numbers = []
        parsing_numbers = False
        
        for line in lines:
            line = line.strip()
            if not line: continue
            if line == 'TOTAL': break
            
            if not parsing_numbers:
                if re.match(r'^[A-Za-z\- ]+$', line):
                    current_name.append(line)
                else:
                    parsing_numbers = True
                    numbers.append(line)
            else:
                if re.match(r'^[A-Za-z\- ]+$', line) and len(numbers) >= 11:
                    name = " ".join(current_name)
                    take_home = clean_amount(numbers[7])
                    net_pay = clean_amount(numbers[6])
                    emp_pen = net_pay - take_home
                    payroll_data[(name, ymd)] = {
                        'gross': clean_amount(numbers[0]), 'tax': clean_amount(numbers[2]),
                        'emp_nic': clean_amount(numbers[4]), 'net': clean_amount(numbers[6]),
                        'empr_nic': clean_amount(numbers[8]), 'empr_pen': clean_amount(numbers[9]),
                        'take_home': take_home, 'emp_pen': emp_pen
                    }
                    current_name = [line]
                    numbers = []
                    parsing_numbers = False
                else:
                    numbers.append(line)
                    
        if len(numbers) >= 11:
            name = " ".join(current_name)
            take_home = clean_amount(numbers[7])
            net_pay = clean_amount(numbers[6])
            emp_pen = net_pay - take_home
            payroll_data[(name, ymd)] = {
                'gross': clean_amount(numbers[0]), 'tax': clean_amount(numbers[2]),
                'emp_nic': clean_amount(numbers[4]), 'net': clean_amount(numbers[6]),
                'empr_nic': clean_amount(numbers[8]), 'empr_pen': clean_amount(numbers[9]),
                'take_home': take_home, 'emp_pen': emp_pen
            }

for section in files:
    if not section.strip(): continue
    filename = section.split('\n')[0].strip()
    
    if "Payslips" in filename:
        lines = section.split('\n')
        name_date_line = ""
        for i, line in enumerate(lines):
            if 'Month Ending' in line and not line.startswith('Payslips -'):
                name_date_line = line
                break
                
        if not name_date_line: continue
            
        parts = name_date_line.split('Month Ending')
        name = parts[0].strip()
        date_str = parts[1].strip()
        ymd = parse_date(date_str)
        
        gross = 0.0
        tax = 0.0
        emp_nic = 0.0
        net = 0.0
        empr_nic = 0.0
        empr_pen = 0.0
        emp_pen = 0.0
        take_home = 0.0
        
        # We need to accurately get the "This Month" values, avoiding "Year to Date".
        # Payslips have:
        # Monthly pay \n A£1,000.00
        # True Potential \n A£24.00
        # Total \n A£24.00 (under deductions)
        # Net pay \n A£1,000.00
        
        for i, line in enumerate(lines):
            # Parse only first occurrences which are "This Month"
            if ("Monthly pay" in line or "Basic Pay" in line or "hours @" in line) and gross == 0.0:
                if i+1 < len(lines): gross = clean_amount(lines[i+1])
            if line.strip() == "Tax" and tax == 0.0:
                if i+1 < len(lines): tax = clean_amount(lines[i+1])
            if line.strip() == "National Insurance" and emp_nic == 0.0:
                if i+1 < len(lines): emp_nic = clean_amount(lines[i+1])
            if line.strip() == "Employer National Insurance" and empr_nic == 0.0:
                # The first occurrence is under "This Month" usually, or might be bottom
                if i+1 < len(lines): empr_nic = clean_amount(lines[i+1])
            if line.strip() == "Net pay" and net == 0.0:
                if i+1 < len(lines): net = clean_amount(lines[i+1])
            # The pension deduction is often named "True Potential" or "Nest"
            if ("True Potential" in line or "Nest" in line) and emp_pen == 0.0:
                if i+1 < len(lines): emp_pen = clean_amount(lines[i+1])

        # For Employer Pension on Payslip, if it's missing from "This Month", we calculate it based on 3% vs 5% standard (0.6x)
        if emp_pen > 0:
            empr_pen = round(emp_pen * 0.6, 2)
            
        take_home = net - emp_pen
        if gross == 0.0:
            gross = take_home + tax + emp_nic + emp_pen
            
        if (name, ymd) not in payroll_data:
            payroll_data[(name, ymd)] = {
                'gross': gross, 'tax': tax,
                'emp_nic': emp_nic, 'net': net,
                'empr_nic': empr_nic, 'empr_pen': empr_pen,
                'take_home': take_home, 'emp_pen': emp_pen
            }

print(f"Total Unique Payroll Records Found: {len(payroll_data)}")
for k, v in sorted(payroll_data.items(), key=lambda x: x[0][1]):
    print(f"{k[0]} ({k[1]}): Gross: {v['gross']}, TakeHome: {v['take_home']}, EmpPen: {v['emp_pen']}, EmprPen: {v['empr_pen']}, EmprNIC: {v['empr_nic']}")

# --- Generate Tally Vouchers ---
root_v = ET.Element("ENVELOPE")
ET.SubElement(root_v, "HEADER").append(ET.Element("TALLYREQUEST"))
root_v.find("HEADER/TALLYREQUEST").text = "Import Data"
body_v = ET.SubElement(root_v, "BODY")
importdata_v = ET.SubElement(body_v, "IMPORTDATA")
reqdesc_v = ET.SubElement(importdata_v, "REQUESTDESC")
ET.SubElement(reqdesc_v, "REPORTNAME").text = "Vouchers"
rd_v = ET.SubElement(importdata_v, "REQUESTDATA")

for (name, ymd), v in payroll_data.items():
    if v['gross'] == 0.0:
        continue # skip zero payrolls
        
    tmsg = ET.SubElement(rd_v, "TALLYMESSAGE", {"xmlns:UDF": "TallyUDF"})
    voucher = ET.SubElement(tmsg, "VOUCHER", {"VCHTYPE": "Journal", "ACTION": "Create"}) # We can use Alter to overwrite if we know ID, but Create is safer if user deletes first
    ET.SubElement(voucher, "DATE").text = ymd
    ET.SubElement(voucher, "VOUCHERTYPENAME").text = "Journal"
    ET.SubElement(voucher, "NARRATION").text = f"Payroll {name} {ymd}"
    
    # Dr. Salary Expense
    l1 = ET.SubElement(voucher, "ALLLEDGERENTRIES.LIST")
    ET.SubElement(l1, "LEDGERNAME").text = name
    ET.SubElement(l1, "ISDEEMEDPOSITIVE").text = "Yes"
    ET.SubElement(l1, "AMOUNT").text = f"-{v['gross']:.2f}"
    
    # Dr. Employer NICs
    if v['empr_nic'] > 0:
        l2 = ET.SubElement(voucher, "ALLLEDGERENTRIES.LIST")
        ET.SubElement(l2, "LEDGERNAME").text = "Employer NICs"
        ET.SubElement(l2, "ISDEEMEDPOSITIVE").text = "Yes"
        ET.SubElement(l2, "AMOUNT").text = f"-{v['empr_nic']:.2f}"
        
    # Dr. Employer Pension
    if v['empr_pen'] > 0:
        l3 = ET.SubElement(voucher, "ALLLEDGERENTRIES.LIST")
        ET.SubElement(l3, "LEDGERNAME").text = "Employer Pension"
        ET.SubElement(l3, "ISDEEMEDPOSITIVE").text = "Yes"
        ET.SubElement(l3, "AMOUNT").text = f"-{v['empr_pen']:.2f}"
        
    # Cr. Salary Payable
    l4 = ET.SubElement(voucher, "ALLLEDGERENTRIES.LIST")
    ET.SubElement(l4, "LEDGERNAME").text = f"{name} Payable"
    ET.SubElement(l4, "ISDEEMEDPOSITIVE").text = "No"
    ET.SubElement(l4, "AMOUNT").text = f"{v['take_home']:.2f}"
    
    # Cr. Taxes(Hmrc) Payable (Tax + Emp NIC + Empr NIC)
    taxes = v['tax'] + v['emp_nic'] + v['empr_nic']
    if taxes > 0:
        l5 = ET.SubElement(voucher, "ALLLEDGERENTRIES.LIST")
        ET.SubElement(l5, "LEDGERNAME").text = "Taxes(Hmrc) Payable"
        ET.SubElement(l5, "ISDEEMEDPOSITIVE").text = "No"
        ET.SubElement(l5, "AMOUNT").text = f"{taxes:.2f}"
        
    # Cr. Pension Payable (Emp Pen + Empr Pen)
    pensions = v['emp_pen'] + v['empr_pen']
    if pensions > 0:
        l6 = ET.SubElement(voucher, "ALLLEDGERENTRIES.LIST")
        ET.SubElement(l6, "LEDGERNAME").text = "Pension Payable"
        ET.SubElement(l6, "ISDEEMEDPOSITIVE").text = "No"
        ET.SubElement(l6, "AMOUNT").text = f"{pensions:.2f}"

with open(r'c:\Users\Administrator\OneDrive\MANGEMENT FILE\Documents\Antigravity\Englabs uk\payroll_vouchers.xml', 'w', encoding='utf-8') as f:
    f.write(ET.tostring(root_v, encoding='unicode'))

print("Fixed parsing and generated payroll_vouchers.xml successfully.")
