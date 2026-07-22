import urllib.request

def send_to_tally(filename):
    with open(filename, 'r', encoding='utf-8') as f:
        xml_data = f.read()
    
    print(f"Sending {filename} to Tally...")
    req = urllib.request.Request("http://localhost:9000", data=xml_data.encode('utf-8'), headers={'Content-Type': 'text/xml'})
    try:
        response = urllib.request.urlopen(req)
        resp_data = response.read().decode('utf-8', errors='ignore')
        print(f"Response for {filename}:")
        print(resp_data[:500] + "..." if len(resp_data) > 500 else resp_data)
    except Exception as e:
        print(f"Error communicating with Tally: {e}")

# First send masters to create ledgers
send_to_tally(r"c:\Users\Administrator\OneDrive\MANGEMENT FILE\Documents\Antigravity\Englabs uk\payroll_masters.xml")

# Then send vouchers
send_to_tally(r"c:\Users\Administrator\OneDrive\MANGEMENT FILE\Documents\Antigravity\Englabs uk\payroll_vouchers.xml")
