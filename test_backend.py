from utils import calculate_weighted_user_score, get_subset_max_weighted, calculate_effective_thresholds, calculate_pum

def test_full_syllabus_igcse():
    print("Testing Full Syllabus IGCSE...")
    # Mock Data
    inputs = {
        "P2": {"raw": 30, "max": 40}, # Standard
        "P4": {"raw": 60, "max": 80},
        "P6": {"raw": 30, "max": 40}
    }
    meta = {
        "P2": {"max": 40, "weight": 1.5},
        "P4": {"max": 80, "weight": 1.25},
        "P6": {"max": 40, "weight": 1.0}
    }
    # Weighted:
    # P2: 30 * 1.5 = 45
    # P4: 60 * 1.25 = 75
    # P6: 30 * 1.0 = 30
    # Total = 150.
    
    total = calculate_weighted_user_score(inputs, meta)
    assert total == 150, f"Expected 150, got {total}"
    
    subset_max = get_subset_max_weighted(["P2", "P4", "P6"], meta)
    # Max: (40*1.5=60) + (80*1.25=100) + (40*1=40) = 200.
    assert subset_max == 200, f"Expected 200, got {subset_max}"
    
    thresholds = {"A*": 168, "A": 142}
    eff = calculate_effective_thresholds(subset_max, thresholds, 200)
    assert eff["A*"] == 168, f"Expected 168, got {eff['A*']}"
    
    # PUM Interp
    # 150 is between A(142) and A*(168).
    # PUM = 80 + (150-142)/(168-142)*10 = 80 + 8/26*10 = 80 + 3.07 = 83.
    pum, grade = calculate_pum(total, eff, subset_max)
    print(f"Total: {total}, PUM: {pum}, Grade: {grade}")
    assert grade == 'A', f"Expected A, got {grade}"
    assert pum == 83, f"Expected 83, got {pum}"
    print("Full Syllabus IGCSE Checks Passed.")

def test_partial_alevel_custom_max():
    print("Testing Partial A-Level with Custom Max...")
    # Scenario: P1 only. Standard Max 40. Custom Max 20. Raw 15.
    # Weight 1.0. Full Max 260. A* 190.
    inputs = {"P1": {"raw": 15, "max": 20}}
    meta = {"P1": {"max": 40, "weight": 1.0}}
    
    # Standard Equivalent: (15/20)*40 = 30.
    # Weighted: 30 * 1.0 = 30.
    total = calculate_weighted_user_score(inputs, meta)
    assert total == 30, f"Expected 30, got {total}"
    
    subset_max = get_subset_max_weighted(["P1"], meta)
    assert subset_max == 40, f"Expected 40, got {subset_max}"
    
    full_t = {"A*": 190, "A": 166} # J25 approximate
    eff = calculate_effective_thresholds(subset_max, full_t, 260)
    
    # Eff A* = (40/260) * 190 = 29.23
    # Eff A = (40/260) * 166 = 25.53
    print(f"Effective A*: {eff['A*']:.2f}, Effective A: {eff['A']:.2f}")
    
    # Mark 30 > 29.23. Should be A*.
    pum, grade = calculate_pum(total, eff, subset_max)
    print(f"Total: {total}, PUM: {pum}, Grade: {grade}")
    
    assert grade == 'A*', f"Expected A*, got {grade}"
    assert pum >= 90, f"Expected >=90, got {pum}"
    
    # Test slightly lower mark
    # Raw 10/20 -> Std 20.
    # 20 is below A (25.53). Check lower grades.
    print("Partial A-Level Check Passed.")

if __name__ == "__main__":
    test_full_syllabus_igcse()
    test_partial_alevel_custom_max()
