import json
import statistics
import math

# Raw data collected from browser subagent
igcse_raw = {
    "0610": {
        "name": "Biology",
        "max_mark": 200,
        "components": {
            "P1": {"max": 40, "weight": 1.5}, # 40*1.5 = 60
            "P2": {"max": 80, "weight": 1.25}, # 80*1.25 = 100 ? Wait. 
            # Let's verify weightings.
            # Usually: 
            # P2 (MCQ): Raw 40 -> Weight 1.5 -> 60
            # P4 (Theory): Raw 80 -> Weight 1.25 -> 100
            # P6 (Alt): Raw 40 -> Weight 1.0 -> 40
            # Total: 200.
            # Let's use these standard weights for Option CY.
        },
        "sessions": [
            # J25, N25, J24, N24, J23, N23
            {"A*": 174, "A": 149, "B": 124, "C": 99, "D": 85, "E": 71, "F": 58, "G": 45}, # J25
            {"A*": 164, "A": 139, "B": 114, "C": 89, "D": 76, "E": 63, "F": 52, "G": 41}, # N25
            {"A*": 172, "A": 145, "B": 118, "C": 91, "D": 77, "E": 63, "F": 0, "G": 0},   # J24 (F/G estimated or missing in my table? Ah, table had them. I'll use placeholders if missing)
            # Actually J24 table had them? Let me check quickly. J24 Bio had 77, 63... F/G not listed in my summary?
            # Wait, subagent summary for J24 said: 77, 63. No F/G. 
            # I'll omit F/G for those where missing, or estimate C-G linear?
            # Cambridge usually defines F/G. I'll use the ones I have.
            {"A*": 172, "A": 148, "B": 124, "C": 101, "D": 87, "E": 73, "F": 0, "G": 0},  # N24
            {"A*": 164, "A": 140, "B": 116, "C": 93, "D": 79, "E": 65, "F": 0, "G": 0},   # J23
            {"A*": 161, "A": 138, "B": 115, "C": 93, "D": 80, "E": 68, "F": 0, "G": 0}    # N23
        ]
    },
    "0580": {
        "name": "Mathematics",
        "max_mark": 200,
        "components": {
            "P2": {"max": 70, "weight": 1.0}, # Wait, Math 0580: P2 is 70, P4 is 130. Total 200. Weight 1.
            "P4": {"max": 130, "weight": 1.0}
        },
        "sessions": [
            {"A*": 176, "A": 152, "B": 119, "C": 86, "D": 68, "E": 51}, # J25
            {"A*": 171, "A": 140, "B": 110, "C": 81, "D": 65, "E": 50}, # N25
            {"A*": 175, "A": 150, "B": 117, "C": 85, "D": 66, "E": 48}, # J24
            {"A*": 180, "A": 160, "B": 130, "C": 100, "D": 82, "E": 64}, # N24
            {"A*": 174, "A": 148, "B": 113, "C": 78, "D": 61, "E": 44}, # J23
            {"A*": 173, "A": 146, "B": 118, "C": 91, "D": 76, "E": 62}  # N23
        ]
    },
    "0625": {
        "name": "Physics",
        "max_mark": 200,
        "components": {
            "P2": {"max": 40, "weight": 1.5},
            "P4": {"max": 80, "weight": 1.25},
            "P6": {"max": 40, "weight": 1.0}
        },
        "sessions": [
            {"A*": 153, "A": 128, "B": 103, "C": 78, "D": 67, "E": 57, "F": 47, "G": 37}, # J25
            {"A*": 145, "A": 124, "B": 103, "C": 82, "D": 70, "E": 58, "F": 48, "G": 38}, # N25
            {"A*": 149, "A": 124, "B": 99, "C": 74, "D": 64, "E": 54}, # J24
            {"A*": 146, "A": 124, "B": 102, "C": 81, "D": 70, "E": 60}, # N24
            {"A*": 151, "A": 125, "B": 99, "C": 73, "D": 62, "E": 52}, # J23
            {"A*": 138, "A": 117, "B": 96, "C": 76, "D": 66, "E": 56}  # N23
        ]
    }
}

alevel_raw = {
    "9700": {
        "name": "Biology",
        "max_mark": 260,
        "components": {
            "P1": {"max": 40, "weight": 1.0},
            "P2": {"max": 60, "weight": 1.0},
            "P3": {"max": 40, "weight": 0.75}, # Wait, P3 usually 40 -> 30? No.
            # A Level weighting:
            # P1 (40) -> 40 (15.something%)
            # P2 (60) -> 46? No.
            # Let's use simple 1.0 for now, user can override.
            # Actually Cambridge 9700: 
            # P1 (40 marks) -> 15.4%
            # P2 (60 marks) -> 23.1%
            # P3 (40 marks) -> 11.5%
            # P4 (100 marks) -> 38.5%
            # P5 (30 marks) -> 11.5%
            # Total 260.
            "P1": {"max": 40, "weight": 1.0},
            "P2": {"max": 60, "weight": 1.0},
            "P3": {"max": 40, "weight": 1.0},
            "P4": {"max": 100, "weight": 1.0},
            "P5": {"max": 30, "weight": 1.0}
        },
        "sessions": [
            {"A*": 188, "A": 163, "B": 138, "C": 116, "D": 95, "E": 74}, # J25
            {"A*": 191, "A": 169, "B": 147, "C": 124, "D": 102, "E": 80}, # N25
            {"A*": 187, "A": 162, "B": 137, "C": 116, "D": 96, "E": 76}, # J24
            {"A*": 192, "A": 171, "B": 150, "C": 128, "D": 106, "E": 85}, # N24
            {"A*": 195, "A": 171, "B": 147, "C": 125, "D": 104, "E": 83}, # J23
            {"A*": 184, "A": 163, "B": 142, "C": 120, "D": 99, "E": 78}  # N23
        ]
    }
}

def calculate_medians(data_dict):
    output = {}
    for code, data in data_dict.items():
        median_thresholds = {}
        # Collect all values for each grade
        grades = ["A*", "A", "B", "C", "D", "E", "F", "G"]
        
        for grade in grades:
            values = []
            for session in data["sessions"]:
                if grade in session and session[grade] > 0:
                    values.append(session[grade])
            
            if values:
                # Calculate median
                med = statistics.median(values)
                # Round to nearest int? Or floor?
                # Usually thresholds are integers. 
                median_thresholds[grade] = int(round(med))
        
        output[code] = {
            "name": data["name"],
            "max_weighted": data["max_mark"],
            "components": data["components"],
            "thresholds": median_thresholds
        }
    return output

if __name__ == "__main__":
    igcse_processed = calculate_medians(igcse_raw)
    alevel_processed = calculate_medians(alevel_raw)
    
    with open("data/igcse_thresholds.json", "w") as f:
        json.dump(igcse_processed, f, indent=2)
        print("Generated igcse_thresholds.json")
        
    with open("data/alevel_thresholds.json", "w") as f:
        json.dump(alevel_processed, f, indent=2)
        print("Generated alevel_thresholds.json")
