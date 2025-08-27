# -*- coding: utf-8 -*-
"""
Created on Mon Aug 25 14:43:34 2025

@author: eholt
"""



import csv
import time
import statistics
from collections import Counter
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup


try:
    import matplotlib.pyplot as plt
    HAS_PLOT = True
except Exception:
    HAS_PLOT = False

BASE_URL = "https://books.toscrape.com/"
HEADERS = {"User-Agent": "Mozilla/5.0 (educational scraper)"}

RATING_MAP = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}

def get_soup(url: str) -> BeautifulSoup:
    resp = requests.get(url, headers=HEADERS, timeout=15)
    resp.encoding = "utf-8"  
    return BeautifulSoup(resp.text, "html.parser")


def scrape_all_books():
    """Walk pages starting at BASE_URL, following Next links."""
    url = BASE_URL
    all_books = []
    page = 1

    while True:
        print(f"Scraping page {page}: {url}")
        soup = get_soup(url)

        for card in soup.select("article.product_pod"):
            # title
            a = card.select_one("h3 a")
            title = a.get("title", "").strip()

            # price 
            import re

            price_text = card.select_one(".price_color").get_text(strip=True)
            # keep only digits and dot, loose else
            clean = re.sub(r"[^0-9.]+", "", price_text)
            price = float(clean)


            # rating 
            rating_tag = card.select_one(".star-rating")
            rating_val = None
            if rating_tag and rating_tag.has_attr("class"):
                for cls in rating_tag["class"]:
                    if cls in RATING_MAP:
                        rating_val = RATING_MAP[cls]
                        break

            # availability
            avail_tag = card.select_one("p.instock.availability")
            availability = " ".join(avail_tag.get_text(strip=True).split()) if avail_tag else ""

            # product page url
            rel = a.get("href", "")
            product_url = urljoin(url, rel)

            all_books.append({
                "title": title,
                "price": price,
                "rating": rating_val if rating_val is not None else 0,
                "availability": availability,
                "url": product_url
            })

        # follow next
        next_a = soup.select_one("li.next > a")
        if not next_a:
            break
        url = urljoin(url, next_a.get("href"))
        page += 1
        time.sleep(0.5)  

    return all_books

def write_csv(rows, path="books.csv"):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["title", "price", "rating", "availability", "url"])
        w.writeheader()
        w.writerows(rows)
    print(f"Saved: {path}")

def write_report(rows, path="report.txt"):
    prices = [r["price"] for r in rows]
    ratings = [r["rating"] for r in rows]
    counts_by_rating = Counter(ratings)

    top10 = sorted(rows, key=lambda r: r["price"], reverse=True)[:10]

    with open(path, "w", encoding="utf-8") as f:
        f.write("BOOKS TO SCRAPE — SUMMARY REPORT\n")
        f.write("=" * 36 + "\n\n")
        f.write(f"Total books: {len(rows)}\n")
        f.write(f"Average price: £{statistics.mean(prices):.2f}\n")
        f.write(f"Min price: £{min(prices):.2f}\n")
        f.write(f"Max price: £{max(prices):.2f}\n\n")
        f.write("Counts by rating (1-5):\n")
        for r in range(1, 6):
            f.write(f"  {r}★: {counts_by_rating.get(r, 0)}\n")

        f.write("\nTop 10 most expensive:\n")
        for i, row in enumerate(top10, 1):
            f.write(f"{i:>2}. £{row['price']:.2f} — {row['title']}\n")
            f.write(f"    {row['url']}\n")
    print(f"Saved: {path}")

def make_chart(rows, path="price_histogram.png"):
    if not HAS_PLOT:
        print("(matplotlib not installed — skipping chart)")
        return
    prices = [r["price"] for r in rows]
    plt.figure()
    plt.hist(prices, bins=20)
    plt.title("Book Prices (Histogram)")
    plt.xlabel("Price (£)")
    plt.ylabel("Count")
    plt.tight_layout()
    plt.savefig(path, dpi=120)
    print(f"Saved: {path}")

def main():
    books = scrape_all_books()
    if not books:
        print("No books found. Try running again.")
        return
   # write_csv(books, "books.csv")
    #write_report(books, "report.txt")
    make_chart(books, "price_histogram.png")
    print("\nDone! Saved to: books.csv and report.txt.")

if __name__ == "__main__":
    main()
