import json
import os
import shutil
from subject_definitions import IGCSE_SUBJECTS, ALEVEL_SUBJECTS, YEARS, SERIES
from threshold_scraper import manage_scraping
from pdf_parser import extract_data_from_pdf
from data_aggregator import aggregate_sessions

def main():
    print("Starting Cambridge Threshold Extraction...")
    
    # Define scope
    # IGCSE
    print("\n--- Processing IGCSE ---")
    igcse_pdfs = manage_scraping("IGCSE", IGCSE_SUBJECTS, YEARS, SERIES)
    
    igcse_final = {}
    for code, series_files in igcse_pdfs.items():
        print(f"Processing {IGCSE_SUBJECTS[code]} ({code})...")
        sessions_data = {}
        for s_id, pdf_path in series_files.items():
            parsed = extract_data_from_pdf(pdf_path)
            if parsed:
                sessions_data[s_id] = parsed
        
        aggregated = aggregate_sessions(code, IGCSE_SUBJECTS[code], sessions_data)
        if aggregated:
            igcse_final[code] = aggregated
        else:
            print(f"  Warning: No valid data aggregated for {code}")
            
    # Save IGCSE
    with open("data/igcse_thresholds_new.json", "w") as f:
        json.dump(igcse_final, f, indent=2)
    print("Saved data/igcse_thresholds_new.json")

    # A Level
    print("\n--- Processing A Level ---")
    alevel_pdfs = manage_scraping("ALEVEL", ALEVEL_SUBJECTS, YEARS, SERIES)
    
    alevel_final = {}
    for code, series_files in alevel_pdfs.items():
        print(f"Processing {ALEVEL_SUBJECTS[code]} ({code})...")
        sessions_data = {}
        for s_id, pdf_path in series_files.items():
            parsed = extract_data_from_pdf(pdf_path)
            if parsed:
                sessions_data[s_id] = parsed
                
        aggregated = aggregate_sessions(code, ALEVEL_SUBJECTS[code], sessions_data)
        if aggregated:
            alevel_final[code] = aggregated
        else:
            print(f"  Warning: No valid data aggregated for {code}")

    # Save A Level
    with open("data/alevel_thresholds_new.json", "w") as f:
        json.dump(alevel_final, f, indent=2)
    print("Saved data/alevel_thresholds_new.json")
    
    # Cleanup? Maybe keep PDFs for debugging
    print("\nDone! Please review the '_new' JSON files before renaming.")

if __name__ == "__main__":
    main()
