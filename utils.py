import math

def calculate_weighted_user_score(component_inputs, component_metadata):
    """
    Calculates the student's total weighted score based on inputs.
    
    Args:
        component_inputs: dict of { component_id: {"raw": float, "max": float} }
        component_metadata: dict of { component_id: {"standard_max": float, "weight": float} }
        
    Returns:
        float: Total weighted score.
    """
    total_weighted = 0.0
    for comp_id, user_data in component_inputs.items():
        if comp_id not in component_metadata:
            continue
            
        raw = user_data.get("raw", 0)
        user_max = user_data.get("max", 0)
        
        meta = component_metadata[comp_id]
        std_max = meta["max"]
        weight = meta["weight"]
        
        if user_max > 0:
            # Normalize to standard scale
            std_equivalent = (raw / user_max) * std_max
            weighted_score = std_equivalent * weight
            total_weighted += weighted_score
            
    # Cambridge rounds totals to nearest integer? 
    # Usually standard practice is to keep precision until final step, but thresholds are integers.
    # We'll return float for precision against thresholds.
    return total_weighted

def get_subset_max_weighted(selected_components, component_metadata):
    """
    Calculates the maximum possible weighted score for the selected combination.
    """
    total_max = 0.0
    for comp_id in selected_components:
        if comp_id in component_metadata:
            meta = component_metadata[comp_id]
            total_max += meta["max"] * meta["weight"]
    return total_max

def calculate_effective_thresholds(subset_max_weighted, full_syllabus_thresholds, full_syllabus_max):
    """
    Scales the full syllabus thresholds to the subset.
    
    Args:
        subset_max_weighted: Max weighted score for specific combination.
        full_syllabus_thresholds: Dict of raw thresholds { "A*": 168, ... }
        full_syllabus_max: Max weighted score for full syllabus (e.g. 200 or 260).
        
    Returns:
        Dict of effective thresholds { "A*": 58.8, ... }
    """
    effective = {}
    for grade, raw_threshold in full_syllabus_thresholds.items():
        percentage = raw_threshold / full_syllabus_max
        effective[grade] = percentage * subset_max_weighted
    return effective

def calculate_pum(student_weighted_score, effective_thresholds, subset_max_weighted):
    """
    Interpolates the PUM based on the student's score and effective thresholds.
    """
    t = effective_thresholds
    mark = student_weighted_score
    max_mark = subset_max_weighted
    
    # Define interpolation helper
    def interp(lower_t, upper_t, lower_pum):
        if upper_t == lower_t: return lower_pum # Avoid div by zero
        return lower_pum + ((mark - lower_t) / (upper_t - lower_t)) * 10

    pum = 0
    grade = 'U'
    
    # Check grades from top down
    # Handle A* separately
    a_star = t.get("A*", max_mark * 0.9) # Fallback if missing?
    
    if mark >= a_star:
        # A* range: 90 to 100
        # Usually from Threshold A* to Max Mark? 
        # Or Cambridge says A* is 90. 100 is Max.
        pum = 90 + ((mark - a_star) / (max_mark - a_star)) * 10
        grade = 'A*'
        if pum > 100: pum = 100
    
    elif "A" in t and mark >= t["A"]:
        pum = interp(t["A"], a_star, 80)
        grade = 'A'
        
    elif "B" in t and mark >= t["B"]:
        pum = interp(t["B"], t["A"], 70)
        grade = 'B'
        
    elif "C" in t and mark >= t["C"]:
        pum = interp(t["C"], t["B"], 60)
        grade = 'C'
        
    elif "D" in t and mark >= t["D"]:
        pum = interp(t["D"], t["C"], 50)
        grade = 'D'
        
    elif "E" in t and mark >= t["E"]:
        pum = interp(t["E"], t["D"], 40)
        grade = 'E'
        
    elif "F" in t and mark >= t["F"]:
        pum = interp(t["F"], t["E"], 30)
        grade = 'F'
        
    elif "G" in t and mark >= t["G"]:
        pum = interp(t["G"], t["F"], 20)
        grade = 'G'
        
    else:
        # Ungraded.
        # Linear from 0 to lowest threshold.
        # Find lowest threshold
        lowest_grade = "G" if "G" in t else ("E" if "E" in t else None)
        if lowest_grade:
            lowest_t = t[lowest_grade]
            lowest_pum = 20 if lowest_grade == "G" else 40
            pum = (mark / lowest_t) * lowest_pum
        else:
            pum = 0
        grade = 'U'

    return math.floor(pum), grade
