import requests 
import pandas as pd
import time, random
import openpyxl
from bs4 import BeautifulSoup
from urllib.parse import urljoin

# Constants
BASE_URL = "https://quotes.toscrape.com/"  
TIMEOUT = 15
MAX_RETRIES = 3
RETRYABLE_CODES = {429, 500, 502, 503, 504}
HEADERS = {"User-Agent" : "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.3"}

# method for request page with timeout
def fetch_soup(session, url, max_retries=MAX_RETRIES):
    backoff = 1.0
    for attempt in range(1, max_retries + 1):
        try:
            response = session.get(url, timeout=TIMEOUT)
            if response.status_code == 404:
                print(f"Page not found (404) for URL: {url}")
                return None  

            if response.status_code in RETRYABLE_CODES:
                raise requests.HTTPError(f"Retryable error: {response.status_code}")
            response.raise_for_status()
            return BeautifulSoup(response.text, "html.parser")
        
        except (requests.ConnectionError, requests.Timeout, requests.HTTPError) as e:
            if attempt == max_retries:
                raise
            sleep_for = backoff + random.uniform(0, 0.5)  # jitter
            print(f"[retry {attempt}] {e} → sleeping {sleep_for:.2f}s")
            time.sleep(sleep_for)
            backoff *= 2

# Main method to scrape the quotes
def scrape_quotes():
    rows = []
    pages = 0
    authors = set()
    # use session For requests
    with requests.Session() as s:
        url = BASE_URL
        while True:
            soup = fetch_soup(s, url)
            if soup is None: 
                break
            quotes = soup.select("div.quote")
            for quote in quotes:
                text = quote.select_one("span.text").get_text(strip=True)
                author = quote.select_one("small.author").get_text(strip=True)
                tags = ",".join(t.get_text(strip=True) for t in quote.select("div.tags a.tag"))            
                rows.append(
                    {
                        "Text": text,
                        "Author": author,
                        "Tags": tags
                    }
                )
                authors.add(author)
                pages += 1
            next_link = soup.select_one("li.next a")
            if next_link:
                url = urljoin(BASE_URL, next_link['href'])
            else:
                break
    return rows, authors, pages

# Running the scraper and saving data
rows, authors, pages = scrape_quotes()

# Saving to CSV, Excel, and JSON

df = pd.DataFrame(rows)
df.dropna(inplace=True)
df.fillna("Missed", inplace=True)
df["Author"] = df["Author"].str.strip()
df.to_csv("quote_scraper.csv", index=False, encoding="utf-8")
df.to_excel("quote_scraper.xlsx", index=False)
df.to_json("quote_scraper.json", orient="records", lines=True)

# Output summary
print(f"Scraped {len(rows)} quotes from {pages} pages and total across authors {len(authors)}")
