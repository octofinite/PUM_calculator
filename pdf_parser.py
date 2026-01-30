import pdfplumber
import re
import logging

def log(msg):
    print(f"[Parser] {msg}")

def clean_text(text):
    if not text: return ""
    return text.strip()

def parse_int(val):
    if not val: return 0
    # Remove non-numeric except maybe -
    val = str(val).strip()
    if val == '-': return 0
    try:
        return int(float(val))
    except:
        return 0


def find_header_indices(table, keywords, max_scan_rows=3):
    """
    Scans the first 'max_scan_rows' of a table to find columns containing specific keywords.
    Returns: { "keyword": column_index }
    """
    indices = {}
    
    # Pre-process rows to strings
    rows_str = []
    for r in table[:max_scan_rows]:
        rows_str.append( [str(c).lower() if c else "" for c in r] )
        
    for key in keywords:
        found = False
        # Search exact match or inclusion in each column across rows
        # We prefer "highest" row match? Or just any?
        # Let's search column-wise? No, row-wise.
        
        for r_idx, row in enumerate(rows_str):
            for c_idx, cell in enumerate(row):
                if key in cell:
                    indices[key] = c_idx
                    found = True
                    break # Stop searching for this key in this row? NO, stop entirely for this key?
            if found: break
        
        if not found and key == "component": # Fallback for component (sometimes empty header but first col)
            # Check if first column data looks like a component "11", "12"
            # Look at row 'max_scan_rows' + 1
            if len(table) > max_scan_rows:
                first_cell = str(table[max_scan_rows][0]).strip()
                if re.match(r'^\d{2}$', first_cell) or "component" in first_cell.lower():
                     indices[key] = 0
                     
    return indices

def extract_data_from_pdf(pdf_path):
    data = {
        "components": {},
        "options": {}
    }
    
    try:
        with pdfplumber.open(pdf_path) as pdf:
            all_tables = []
            for page in pdf.pages:
                tables = page.extract_tables()
                all_tables.extend(tables)
            
            for table in all_tables:
                if not table or len(table) < 2: continue
                
                # Identify Table Type
                # Scan first 3 rows for signature keywords
                rows_text = " ".join([str(c).lower() for row in table[:3] for c in row if c])
                
                is_component_table = "minimum raw mark" in rows_text or ("maximum" in rows_text and "component" in rows_text and "combination" not in rows_text)
                is_threshold_table = "combination" in rows_text or ("option" in rows_text and "maximum" in rows_text)
                
                # Logic:
                if is_threshold_table:
                    parse_threshold_table(table, data)
                elif is_component_table:
                    parse_component_table(table, data)
                else:
                    # Fallback identification based on content patterns
                    # If first col is 2 digits -> component
                    # If first col is 2 chars (AY) -> threshold
                    try:
                        first_data_cell = str(table[2][0]).strip() if len(table)>2 else ""
                        if re.match(r'^\d{2}$', first_data_cell):
                             parse_component_table(table, data)
                        elif re.match(r'^[A-Z][A-Z0-9]?$', first_data_cell):
                             parse_threshold_table(table, data)
                    except:
                        pass
                         
    except Exception as e:
        log(f"Error parsing {pdf_path}: {e}")
        return None
        
    return data

def parse_component_table(table, data):
    # Find indices
    # We need: Component Code (usually col 0), Max Mark (usually col 1 or labeled "maximum")
    
    indices = find_header_indices(table, ["maximum", "component"], max_scan_rows=3)
    
    comp_idx = indices.get("component", 0)
    max_idx = indices.get("maximum", 1)
    
    # Start iterating from where data likely starts.
    # Skip rows that look like headers (contain text 'mark', 'grade', 'component')
    
    for row in table:
        if not row: continue
        
        # Heuristic: Skip header rows
        row_str = "".join([str(c).lower() for c in row if c])
        if "maximum" in row_str or "minimum" in row_str or "grade" in row_str:
            continue
            
        # Get Component Code
        raw_code = str(row[comp_idx]).strip()
        
        # Sometimes 'Component 12' is the cell content. strip 'Component'
        code = raw_code.replace("Component", "").strip()
        
        if not re.match(r'^\d{2}$', code):
            continue
            
        # Get Max Mark
        try:
            max_val = parse_int(row[max_idx])
            if max_val > 0:
                data["components"][code] = {
                    "max": max_val,
                    "weight": 1.0 
                }
        except:
             continue

def parse_threshold_table(table, data):
    # We need: Option, Combination, Max Mark, Grades
    
    indices = find_header_indices(table, ["option", "combination", "maximum", "total"], max_scan_rows=3)
    
    # Check if 'option' exists
    has_option_col = "option" in indices
    
    opt_idx = indices.get("option", -1)
    
    # If option column is missing, usually Max is Col 0, Combo is Col 1
    # But let indices decide if found
    combo_idx = indices.get("combination", 1)
    max_idx = indices.get("maximum", indices.get("total", 0 if not has_option_col else 2))
    
    # Grade indices are dynamic
    # Search for A*, A, B... in header rows
    grades = ["A*", "A", "B", "C", "D", "E", "F", "G"]
    grade_indices = {}
    
    # Flatten first 3 rows to find grades
    # But grades might be spread (A* in row 2, A in row 2...)
    # We need to find the column index for each grade.
    
    # Strategy: Check each column in first 3 rows for grade letter
    num_cols = len(table[0])
    for c in range(num_cols):
        # check rows 0, 1, 2
        col_text = " ".join([str(table[r][c]).strip() for r in range(min(3, len(table))) if table[r][c]])
        
        for g in grades:
            # Check for exact match or "Grade A"
            # Be careful: "Grade" contains "A"
            # Tokenize?
            tokens = col_text.split()
            if g in tokens or f"Grade {g}" in col_text:
                if g not in grade_indices:
                    grade_indices[g] = c
            elif g == "A*" and ("a*" in col_text.lower()):
                 if g not in grade_indices: grade_indices[g] = c
    
    # Fix for 'B' often being just after 'A' if headers are merged? No, pdfplumber separates.
    # Fallback: if we found A and C but not B, maybe B is between?
    # Usually standard order.
    
    for row in table:
        if not row: continue
        
        # Skip headers
        row_str = "".join([str(c).lower() for c in row if c])
        if "maximum" in row_str or "combination" in row_str or "option" in row_str:
            continue
            
        if has_option_col and opt_idx != -1:
            opt_code = str(row[opt_idx]).strip()
            # If explicit option column exists, we expect valid code
            if not opt_code or not re.match(r'^[A-Z][A-Z0-9]?$', opt_code):
                continue
        else:
            # Synthetic option code based on combo
            # e.g. "22-42-52"
            raw_combo = str(row[combo_idx]).strip() if len(row) > combo_idx else ""
            if not raw_combo: continue
            opt_code = raw_combo.replace(" ", "").replace(",", "-")
            
        combo_str = str(row[combo_idx]).strip() if len(row) > combo_idx else ""
        comps = re.findall(r'\b\d{2}\b', combo_str)
        
        try:
            max_val = parse_int(row[max_idx])
        except:
             max_val = 0
        
        thresholds = {}
        for g, idx in grade_indices.items():
            if idx < len(row):
                val = parse_int(row[idx])
                if val > 0:
                    thresholds[g] = val
                    
        if opt_code and max_val > 0:
            data["options"][opt_code] = {
                "components": comps,
                "max_mark": max_val,
                "thresholds": thresholds
            }
