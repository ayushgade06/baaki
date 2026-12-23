"""Order metadata: source, hash, dates and city classification (Annexure, read from the page by hand)."""
import hashlib, json, pathlib
H = pathlib.Path(__file__).parent
CLC, MIR = "https://clc.gov.in/wp-content/uploads/2026/10/", "https://labourlawindia.com/wp-content/uploads/2026/10/"
AREAS = {"A": "Ahmedabad|Bengaluru|Delhi|Greater Mumbai|Kolkata|Navi Mumbai|Hyderabad|Kanpur|Chennai|Nagpur|Lucknow|Pune|Faridabad|Ghaziabad|Noida|Secunderabad|Gurgaon".split("|"),
 "B": ("Agra|Ajmer|Aligarh|Allahabad|Amravati|Amritsar|Asansol|Aurangabad|Bareilly|Belgaum|Bhavnagar|Bhiwandi|Bhopal|Bhubaneshwar|Bikaner|Bokaro Steel City|Chandigarh|Coimbatore|Cuttack|Dehradun|Dhanbad|"
  "Durgapur|Durg-Bhilai Nagar|Erode|Firozabad|Goa|Gorakhpur|Greater Visakhapatnam|Gulbarga|Guntur|Guwahati|Gwalior|Hubli-Dharwad|Indore|Jabalpur|Jaipur|Jalandhar|Jalandhar Cantt|Jammu|Jamnagar|Jamshedpur|Jhansi|Jodhpur|"
  "Kannur|Kochi|Kolhapur|Kollam|Kota|Kozhikode|Ludhiana|Madurai|Malappuram|Malegaon|Mangalore|Meerut|Moradabad|Mysore|Nanded-Waghala|Nasik|Nellore|Panchkula|Patna|Port Blair|Puducherry|Raipur|Raurkela|Rajkot|Ranchi|"
  "Saharanpur|Salem|Sangli|Shillong|Siliguri|Solapur|Srinagar|Surat|Thiruvananthapuram|Thrissur|Tiruchirappalli|Tiruppur|Ujjain|Vadodara|Varanasi|Vasai-Virar City|Vijayawada|Visakhapatnam|Warangal").split("|")}
O = [
 dict(id="central-2026-10", sphere="central", number="6/1/2026-VDA", title="Central order, 30 September 2026", effective_from="2026-10-01", effective_to="2027-03-31", source_url=CLC + "VDA-Oct-26.pdf", file_url=MIR + "central-sphere-minimum-wages-vda-order-labour-bureau-chandigarh-file-no-6-1-2026-vda-30-se.pdf", runs=[[1, 15], [16, 30]], divisor=26, verdicts=True, split="test"),
 dict(id="central-2026-04", sphere="central", number="1/6(1-7)/2025-LS-II", title="Central order, 30 March 2026", effective_from="2026-04-01", effective_to="2026-09-30", source_url=MIR + "central-sphere-minimum-wages-vda-orders-clc-f-no-1-6-3-2025-ls-ii-30-march-2026.pdf", runs=[[1, 15]], divisor=26, verdicts=True, split="test"),
 dict(id="central-2025-10", sphere="central", number="1/6(1-7)/2025-LS-II", title="Central order, 25 September 2025", effective_from="2025-10-01", effective_to="2026-03-31", source_url=CLC + "VDA-Order-October-2025.pdf", runs=[[1, 8], [9, 18]], divisor=26, verdicts=True, split="dev"),
 dict(id="maharashtra-2025-01", sphere="state", number=None, title="Maharashtra special allowance, January to June 2025", effective_from="2025-01-01", effective_to="2025-06-30", source_url="https://mahakamgar.maharashtra.gov.in/Site/Upload/Pdf/minimum-wages.pdf", runs=[[4, 8]], divisor=26, verdicts=False, split="dev p4-5, test p6-8"),
 dict(id="delhi-2024-10", sphere="state", number="(142)/02/MW/VII", title="Delhi order, October 2024", effective_from="2024-10-01", effective_to="2025-03-31", source_url="https://labour.delhi.gov.in/sites/default/files/Labour/generic_multiple_files/da_oct_2024.pdf", runs=[[1, 1]], divisor=26, verdicts=False, split="dev"),
 dict(id="delhi-2025-04", sphere="state", number="(142)/02/MW/VII", title="Delhi order, 15 April 2025", effective_from="2025-04-01", effective_to="2025-09-30", source_url="https://labour.delhi.gov.in/sites/default/files/Labour/generic_multiple_files/da15april2025.pdf", runs=[[1, 1]], divisor=26, verdicts=False, split="test"),
]
for m in O:
    m["sha256"] = hashlib.sha256((H / "pdf" / f"{m['id']}.pdf").read_bytes()).hexdigest()
    m["areas"] = AREAS if m["sphere"] == "central" else {}
(H / "manifest.json").write_text(json.dumps(O, indent=1), encoding="utf-8")
print([(m["id"], m["sha256"][:10]) for m in O], len(AREAS["A"]), len(AREAS["B"]))
