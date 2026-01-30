
import pdfplumber

def inspect_pdf():
    print("Inspecting PDF structure...")
    with pdfplumber.open("weighting_factors.pdf") as pdf:
        # Check first few pages
        for i in range(3): 
            if i >= len(pdf.pages): break
            print(f"--- Page {i} ---")
            tables = pdf.pages[i].extract_tables()
            for t in tables:
                for row in t[:5]: # First 5 rows
                    print(row)

if __name__ == "__main__":
    inspect_pdf()
