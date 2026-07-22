import fitz
import os
import glob
import json

folder = r'C:\Users\Administrator\OneDrive\MANGEMENT FILE\Documents\Antigravity\Englabs uk\PAYROLl\englabsuk'
pdfs = glob.glob(os.path.join(folder, '*.pdf'))

out = ""
for f in pdfs:
    out += f"\n\n========================================\n"
    out += f"FILE: {os.path.basename(f)}\n"
    out += f"========================================\n"
    try:
        with fitz.open(f) as doc:
            if doc.needs_pass:
                doc.authenticate("12345")
            for i, page in enumerate(doc):
                out += f"\n--- Page {i+1} ---\n"
                out += page.get_text()
    except Exception as e:
        out += f"Error reading {f}: {e}\n"

with open('payroll_extracted.txt', 'w', encoding='utf-8') as fh:
    fh.write(out)

print("Extraction complete. Wrote to payroll_extracted.txt")
