import os
import requests
from bs4 import BeautifulSoup
import time
from urllib.parse import urljoin
from subject_definitions import IGCSE_SUBJECTS, ALEVEL_SUBJECTS, IGCSE_BASE_URL, ALEVEL_BASE_URL

# For logging
def log(msg):
    print(f"[Scraper] {msg}")

def get_series_url(base_url, series, year):
    # Pattern: base_url + year + "/" + series or something?
    # Based on browser exploration:
    # https://www.cambridgeinternational.org/.../grade-threshold-tables/june-2024/
    return f"{base_url}{series}-{year}/"

def scrape_pdf_url(series_url, subject_code):
    try:
        response = requests.get(series_url, timeout=10)
        if response.status_code != 200:
            log(f"Failed to access {series_url} (Status: {response.status_code})")
            return None
        
        soup = BeautifulSoup(response.content, 'lxml')
        
        # Look for links containing the subject code and "grade-threshold-table"
        # The links are usually like: /Images/123456-subject-name-code-series-year-grade-threshold-table.pdf
        for link in soup.find_all('a', href=True):
            href = link['href']
            if href.endswith('.pdf') and f"-{subject_code}-" in href and "grade-threshold-table" in href:
                full_url = urljoin("https://www.cambridgeinternational.org", href)
                return full_url
                
        # Fallback: Sometimes format might vary slightly
        for link in soup.find_all('a', href=True):
            href = link['href']
            if href.endswith('.pdf') and subject_code in href and "grade-threshold" in href:
                full_url = urljoin("https://www.cambridgeinternational.org", href)
                return full_url

        return None
    except Exception as e:
        log(f"Error scraping {series_url}: {e}")
        return None

def download_pdf(url, save_path):
    try:
        response = requests.get(url, timeout=15)
        if response.status_code == 200:
            with open(save_path, 'wb') as f:
                f.write(response.content)
            return True
        else:
            log(f"Failed to download PDF from {url}")
            return False
    except Exception as e:
        log(f"Error downloading {url}: {e}")
        return False

def manage_scraping(level, subjects, years, series_list):
    base_url = IGCSE_BASE_URL if level == "IGCSE" else ALEVEL_BASE_URL
    results = {} # subject_code -> { "series_id": "path_to_pdf" }
    
    pdf_dir = f"data/pdfs/{level}"
    os.makedirs(pdf_dir, exist_ok=True)
    
    for year in years:
        for series in series_list:
            series_id = f"{series}_{year}"
            page_url = get_series_url(base_url, series, year)
            log(f"Checking {page_url}...")
            
            # Optimization: Fetch page once per series
            try:
                resp = requests.get(page_url, timeout=10)
                if resp.status_code == 404:
                    log(f"Series page not found (yet?): {series_id}")
                    continue
                soup = BeautifulSoup(resp.content, 'lxml')
            except Exception as e:
                log(f"Could not load page {page_url}: {e}")
                continue

            for code, name in subjects.items():
                # Find link in this specific soup
                pdf_url = None
                # Check for link with code
                # Usually href contains "-{code}-"
                target_str = f"-{code}-"
                
                links = soup.find_all('a', href=True)
                for link in links:
                    href = link['href']
                    if "grade-threshold-table" in href and target_str in href:
                        pdf_url = urljoin("https://www.cambridgeinternational.org", href)
                        break
                
                if not pdf_url:
                    # Try looser match
                    for link in links:
                        href = link['href']
                        if "grade-threshold" in href and code in href:
                            pdf_url = urljoin("https://www.cambridgeinternational.org", href)
                            break
                
                if pdf_url:
                    filename = f"{code}_{series_id}.pdf"
                    filepath = os.path.join(pdf_dir, filename)
                    
                    if os.path.exists(filepath):
                        # log(f"Skipping {filename}, already exists.")
                        if code not in results: results[code] = {}
                        results[code][series_id] = filepath
                    else:
                        log(f"Downloading {filename}...")
                        if download_pdf(pdf_url, filepath):
                            if code not in results: results[code] = {}
                            results[code][series_id] = filepath
                        else:
                            log(f"Failed to download {code} {series_id}")
                        time.sleep(0.5) # Be polite
                else:
                    # log(f"No PDF found for {name} ({code}) in {series_id}")
                    pass
                    
    return results
