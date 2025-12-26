import json
import requests
from bs4 import BeautifulSoup
from dateutil import parser
from datetime import date

HEADERS = {
    "User-Agent": "Mozilla/5.0"
}


def get_inputs():
    """
    Collect user inputs from terminal
    """
    company = input("Enter company name (example: slack): ").strip()
    start_date = input("Enter start date (YYYY-MM-DD): ").strip()
    end_date = input("Enter end date (YYYY-MM-DD): ").strip()
    source = input("Enter source (g2 / capterra / trustpilot): ").strip().lower()

    return company, start_date, end_date, source


def parse_date_safe(date_str):
    """
    Convert string to date safely
    """
    try:
        return parser.parse(date_str).date()
    except Exception:
        return None


def fetch_page(url):
    """
    Download and parse a web page
    """
    response = requests.get(url, headers=HEADERS, timeout=10)
    response.raise_for_status()
    return BeautifulSoup(response.text, "lxml")

def scrape_g2(company, start_date, end_date):
    """
    Scrape reviews from G2
    """
    print("\nStarting G2 scraping...")
    reviews = []
    page = 1

    while True:
        url = f"https://www.g2.com/products/{company}/reviews?page={page}"
        print(f"Fetching page {page}...")

        try:
            soup = fetch_page(url)
        except Exception:
            print("No more pages or page blocked.")
            break

        review_cards = soup.select("div.paper")

        if not review_cards:
            print("No reviews found on this page.")
            break

        for card in review_cards:
            try:
                title_tag = card.select_one("h3")
                body_tag = card.select_one("div[itemprop='reviewBody']")
                date_tag = card.select_one("time")

                if not title_tag or not body_tag or not date_tag:
                    continue

                title = title_tag.text.strip()
                review_text = body_tag.text.strip()
                review_date = parse_date_safe(date_tag.get("datetime"))

                if not review_date:
                    continue

                if start_date <= review_date <= end_date:
                    reviews.append({
                        "title": title,
                        "review": review_text,
                        "date": str(review_date),
                        "source": "g2"
                    })

            except Exception:
                continue

        page += 1

    print(f"G2 scraping completed. Collected {len(reviews)} reviews.")
    return reviews

def scrape_capterra(company, start_date, end_date):
    """
    Scrape reviews from Capterra
    """
    print("\nStarting Capterra scraping...")
    reviews = []
    page = 1

    while True:
        url = f"https://www.capterra.com/p/{company}/reviews/?page={page}"
        print(f"Fetching page {page}...")

        try:
            soup = fetch_page(url)
        except Exception:
            print("No more pages or page blocked.")
            break

        review_blocks = soup.select("div#reviews div.review")

        if not review_blocks:
            print("No reviews found on this page.")
            break

        for block in review_blocks:
            try:
                title_tag = block.select_one("h3")
                body_tag = block.select_one("p")
                date_tag = block.select_one("time")
                rating_tag = block.select_one("span.star-rating")

                if not title_tag or not body_tag or not date_tag:
                    continue

                title = title_tag.text.strip()
                review_text = body_tag.text.strip()
                review_date = parse_date_safe(date_tag.text)

                rating = None
                if rating_tag and rating_tag.has_attr("aria-label"):
                    rating = rating_tag["aria-label"]

                if review_date and start_date <= review_date <= end_date:
                    reviews.append({
                        "title": title,
                        "review": review_text,
                        "date": str(review_date),
                        "rating": rating,
                        "source": "capterra"
                    })

            except Exception:
                continue

        page += 1

    print(f"Capterra scraping completed. Collected {len(reviews)} reviews.")
    return reviews

def scrape_trustpilot(company, start_date, end_date):
    """
    Scrape reviews from Trustpilot (Bonus source)
    """
    print("\nStarting Trustpilot scraping...")
    reviews = []
    page = 1

    while True:
        url = f"https://www.trustpilot.com/review/{company}?page={page}"
        print(f"Fetching page {page}...")

        try:
            soup = fetch_page(url)
        except Exception:
            break

        review_blocks = soup.select("article")

        if not review_blocks:
            break

        for block in review_blocks:
            try:
                title_tag = block.select_one("h2")
                body_tag = block.select_one("p")
                date_tag = block.select_one("time")

                if not title_tag or not body_tag or not date_tag:
                    continue

                review_date = parse_date_safe(date_tag.get("datetime"))

                if review_date and start_date <= review_date <= end_date:
                    reviews.append({
                        "title": title_tag.text.strip(),
                        "review": body_tag.text.strip(),
                        "date": str(review_date),
                        "source": "trustpilot"
                    })

            except Exception:
                continue

        page += 1

    print(f"Trustpilot scraping completed. Collected {len(reviews)} reviews.")
    return reviews



import re

def save_to_json(reviews, company, source):
    """
    Save reviews to JSON file (safe filename)
    """
    safe_company = re.sub(r"[^a-zA-Z0-9_-]", "_", company)
    filename = f"{safe_company}_{source}_reviews.json"

    with open(filename, "w", encoding="utf-8") as f:
        json.dump(reviews, f, indent=2, ensure_ascii=False)

    print(f"\nSaved {len(reviews)} reviews to {filename}")



def main():
    company, start, end, source = get_inputs()

    start_date = parse_date_safe(start)
    end_date = parse_date_safe(end)

    if not start_date or not end_date:
        print("Invalid date format. Use YYYY-MM-DD")
        return

    if start_date > end_date:
        print("Start date must be before end date")
        return

    print("\nInputs accepted successfully.")
    print("Company:", company)
    print("Date range:", start_date, "to", end_date)
    print("Source:", source)

    if source == "g2":
        reviews = scrape_g2(company, start_date, end_date)

    elif source == "capterra":
        reviews = scrape_capterra(company, start_date, end_date)

    elif source == "trustpilot":
        reviews = scrape_trustpilot(company, start_date, end_date)

    else:
        print("Invalid source. Use g2 / capterra / trustpilot")
        return

    if not reviews:
        print("No reviews collected. This may be due to site restrictions.")

    save_to_json(reviews, company, source)




if __name__ == "__main__":
    main()
