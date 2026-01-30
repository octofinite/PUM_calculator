import statistics
import json
import os

def calculate_median_thresholds(threshold_list):
    """
    threshold_list: [{"A*": 150, "A": 120...}, {"A*": 155...}]
    Returns: {"A*": 152, "A": 121...}
    """
    if not threshold_list: return {}
    
    grades = ["A*", "A", "B", "C", "D", "E", "F", "G"]
    aggregated = {g: [] for g in grades}
    
    for t in threshold_list:
        for g in grades:
            if g in t:
                aggregated[g].append(t[g])
                
    medians = {}
    for g, values in aggregated.items():
        if values:
            medians[g] = int(round(statistics.median(values)))
            
    return medians



from official_weights import OFFICIAL_WEIGHTS

def select_best_option(options_data, subject_code):
    """
    Selects the 'main' standard option to use as a baseline for thresholds.
    """
    if not options_data: return None
    
    # helper: count components
    def get_comp_count(opt_code):
        return len(options_data[opt_code]["components"])
        
    def is_extended_or_standard(opt_code):
        comps = options_data[opt_code]["components"]
        # Prefer "AY", "AX" etc which are usually standard
        # Prefer options with 2, 4 (IGCSE Sciences)
        # Prefer options with 1, 3 (A Level)
        score = 0
        if opt_code.startswith('A') or opt_code.startswith('Y'): score += 1
        
        # Check standard Extended components for IGCSE
        if any(c.startswith('2') for c in comps) and any(c.startswith('4') for c in comps):
            score += 2
            
        return score
        
    sorted_opts = sorted(options_data.keys(), key=lambda x: (get_comp_count(x), is_extended_or_standard(x), x), reverse=True)
    return sorted_opts[0]

def aggregate_sessions(subject_code, subject_name, sessions_results):
    if not sessions_results:
        return None
        
    # Determine which components to output
    required_comps_config = OFFICIAL_WEIGHTS.get(subject_code)
    
    final_components = {}
    total_weighted_max = 0
    
    # We need to find the raw max marks for each required component
    # Scan all sessions in reverse chronological order (newest first)
    sorted_s_ids = sorted(sessions_results.keys(), reverse=True)
    
    if required_comps_config:
        req_comp_map = required_comps_config["components"]
        
        for comp_key, comp_info in req_comp_map.items():
            # comp_key is "P1", "P2" etc.
            # We need to find the corresponding component code in the PDF data.
            # Usually strict mapping: "P1" -> "11", "12", "13", "01", "1"
            # We look for any component starting with the digits in comp_key (e.g. "1")
            
            target_digit = comp_key[1:] # "1" from "P1"
            found_raw_max = 0
            found = False
            
            # Find in sessions
            for s_id in sorted_s_ids:
                s_data = sessions_results[s_id]
                if not s_data or "components" not in s_data: continue
                
                # Look for matching component code
                for code, c_data in s_data["components"].items():
                    # Match logic: 
                    # If code is "12", does it match "P1"? Yes, starts with 1.
                    # If code is "01", matches "P1".
                    clean_code = code.lstrip("0") if code != "0" else "0"
                    if clean_code.startswith(target_digit):
                        found_raw_max = c_data["max"]
                        found = True
                        break
                if found: break
            
            if not found:
                # Default to 0 or estimated?
                # User won't be able to calculate PUM if max is 0.
                pass
                
            weight = comp_info["weight"]
            final_components[comp_key] = {
                "name": comp_info["name"],
                "max": found_raw_max,
                "weight": weight
            }
            total_weighted_max += (found_raw_max * weight)
            
    else:
        # Fallback to old logic if not in OFFICIAL_WEIGHTS (shouldn't happen for requested list)
        return None 

    # Thresholds
    # We need to fetch thresholds for the "Standard" option to use as a base.
    # Then scale if necessary.
    
    all_thresholds = []
    
    # 1. Identify a "Standard Option" max mark from the templates
    # (The max mark of the option containing the most components)
    standard_max_mark = 0
    
    for s_id in sorted_s_ids:
        s_data = sessions_results[s_id]
        if not s_data or "options" not in s_data: continue
        
        best_opt = select_best_option(s_data["options"], subject_code)
        if best_opt:
            standard_max_mark = s_data["options"][best_opt]["max_mark"]
            if standard_max_mark > 0: break
            
    if standard_max_mark == 0:
        standard_max_mark = total_weighted_max # Fallback
        
    # 2. Collect thresholds from "Standard" options
    for s_id, s_data in sessions_results.items():
        if not s_data: continue
        best_opt = select_best_option(s_data["options"], subject_code)
        if best_opt:
            all_thresholds.append(s_data["options"][best_opt]["thresholds"])
            
    medians = calculate_median_thresholds(all_thresholds)
    
    # 3. Scaling
    # If our calculated total_weighted_max differs from standard_max_mark (e.g. 9709 case),
    # we extrapolate the thresholds.
    # e.g. if Standard is 250, but we have 6 papers summing to 300? (Actually 9709 P1..6 sum is 125+125+50+50+50+50? No.)
    # 9709 P1(75), P2(50), P3(75), P4(50), P5(50), P6(50). Weights 1.0.
    # Sum = 75+50+75+50+50+50 = 350?
    # Standard A Level is usually P1+P3+P4+P5 = 75+75+50+50 = 250.
    # So if we output 350, we must scale thresholds by (350/250).
    
    if medians and standard_max_mark > 0 and total_weighted_max > 0:
        ratio = total_weighted_max / standard_max_mark
        # Only scale if diff is significant (> 1 mark diff?)
        if abs(total_weighted_max - standard_max_mark) > 5:
            # Scale
            for g in medians:
                medians[g] = int(round(medians[g] * ratio))
                
    return {
        "name": subject_name,
        "max_weighted": round(total_weighted_max), # Integer usually
        "components": final_components,
        "thresholds": medians
    }

