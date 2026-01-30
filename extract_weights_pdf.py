
import pdfplumber
import re

PDF_PATH = "weighting_factors.pdf"

SUBJECTS_TO_FIND = {
    # IGCSE
    "0400": ["1", "2"], # Components 1, 2
    "0610": ["2", "4", "6"],
    "0450": ["1", "2"],
    "0620": ["2", "4", "6"],
    "0478": ["1", "2"],
    "0455": ["1", "2"],
    "0500": ["1", "2"],
    "0475": ["1", "2"],
    "0680": ["1", "2"],
    "0520": ["1", "2", "3", "4"],
    "0460": ["1", "2", "4"],
    "0457": ["1", "2", "3"],
    "0549": ["1", "2"],
    "0470": ["1", "2", "4"],
    "0580": ["2", "4"],
    "0606": ["1", "2"],
    "0625": ["2", "4", "6"],
    "0495": ["1", "2"],
    
    # A Level
    "9706": ["1", "2", "3", "4"],
    "9479": ["1", "2", "3"],
    "9700": ["1", "2", "3", "4", "5"],
    "9609": ["1", "2", "3", "4"],
    "9701": ["1", "2", "3", "4", "5"],
    "9708": ["1", "2", "3", "4"],
    "9093": ["1", "2", "3", "4"],
    "9239": ["1", "2", "3", "4"],
    "9489": ["1", "2", "3", "4"],
    "9709": ["1", "2", "3", "4", "5", "6"],
    "9702": ["1", "2", "3", "4", "5"],
    "9990": ["1", "2", "3", "4"],
    "9699": ["1", "2", "3", "4"],
    "9618": ["1", "2", "3", "4"],
    "9696": ["1", "2", "3", "4"],
    "9231": ["1", "2", "3", "4"],
    "8028": ["1", "2", "3", "4"],
}

def extract_weights():
    extracted = {}
    
    print("Opening PDF...")
    with pdfplumber.open(PDF_PATH) as pdf:
        for page_idx, page in enumerate(pdf.pages):
            tables = page.extract_tables()
            
            for table in tables:
                if not table: continue
                
                for row in table:
                    # Row might contain None
                    clean_row = [str(c).strip() if c else "" for c in row]
                    
                    if len(clean_row) < 6: continue
                    
                    # Columns: Series, Code, Comp, Max Raw, Max Weighted, Weight Factor
                    code = clean_row[1]
                    
                    if code in SUBJECTS_TO_FIND:
                        comp_raw = clean_row[2]
                        weight_str = clean_row[5]
                        
                        try:
                            weight = float(weight_str)
                        except:
                            continue
                            
                        # Comp Parsing: "12" -> "1", "01" -> "1"
                        comp_num = comp_raw
                        if len(comp_raw) == 2 and comp_raw.isdigit():
                            if comp_raw.startswith("0"):
                                comp_num = comp_raw[1]
                            else:
                                comp_num = comp_raw[0]
                        elif len(comp_raw) == 1:
                            comp_num = comp_raw
                                
                        if code not in extracted: extracted[code] = {}
                        
                        # Store first occurrence
                        if comp_num not in extracted[code]:
                            extracted[code][comp_num] = weight

    # Print results
    print("EXTRACTED_DATA = {")
    for code, comps in extracted.items():
        print(f'    "{code}": {{')
        print(f'        "components": {{')
        req_comps = SUBJECTS_TO_FIND.get(code, [])
        for c in req_comps:
            key = f"P{c}" 
            if code in ["0400", "9479", "9239", "0457"]:
                 name = f"Component {c}"
            else:
                 name = f"Paper {c}"
            
            w = comps.get(c, 1.0)
            print(f'            "{key}": {{"name": "{name}", "weight": {w}}},')
        print(f'        }}')
        print(f'    }},')
    print("}")

if __name__ == "__main__":
    extract_weights()
