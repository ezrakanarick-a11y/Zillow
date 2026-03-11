#!/usr/bin/env python3
"""
NYC Sublet Scraper — May–Sept 2026, under $3k/mo
Targets: Craigslist, Furnished Finder, Leasebreak
Run with: python nyc_sublet_scraper.py
"""
import requests
from bs4 import BeautifulSoup
import csv
import time
import json
from datetime import datetime
import re
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}
MAX_PRICE = 3000
TARGET_NEIGHBORHOODS = [
    "tribeca", "soho", "west village", "greenwich village", "lower east side",
    "les", "downtown", "financial district", "fidi", "noho", "nolita",
    "cobble hill", "carroll gardens", "prospect heights", "dumbo",
    "boerum hill", "columbia waterfront", "crown heights", "bed stuy",
    "bedford stuyvesant", "brooklyn heights", "fort greene"
]
results = []
# ──────────────────────────────────────────────
# CRAIGSLIST
# ──────────────────────────────────────────────
def scrape_craigslist():
    print("\n🔍 Scraping Craigslist sublets...")
    base_urls = [
        # Manhattan sublets
        "https://newyork.craigslist.org/search/mnh/sub?max_price=3000&availabilities=1#search=1~list~0~0",
        # Brooklyn sublets
        "https://newyork.craigslist.org/search/brk/sub?max_price=3000&availabilities=1#search=1~list~0~0",
    ]
    # Craigslist now uses a JSON API for search results
    api_urls = [
        "https://newyork.craigslist.org/search/mnh/sub?format=json&max_price=3000&availabilities=1",
        "https://newyork.craigslist.org/search/brk/sub?format=json&max_price=3000&availabilities=1",
    ]
    for url in api_urls:
        try:
            resp = requests.get(url, headers=HEADERS, timeout=15)
            if resp.status_code != 200:
                # Fall back to HTML scraping
                html_url = url.replace("?format=json&", "?").replace("format=json&", "")
                scrape_craigslist_html(html_url)
                continue
            data = resp.json()
            items = data.get("data", {}).get("items", []) if isinstance(data, dict) else []
            for item in items:
                try:
                    price_raw = item.get("Price", item.get("price", ""))
                    price = int(re.sub(r"[^\d]", "", str(price_raw))) if price_raw else 0
                    if price > MAX_PRICE:
                        continue
                    title = item.get("Title", item.get("title", ""))
                    location = item.get("Location", item.get("location", "")).lower()
                    url_listing = item.get("Url", item.get("url", ""))
                    bedrooms = item.get("Bedrooms", item.get("bedrooms", "?"))
                    bathrooms = item.get("Bathrooms", item.get("bathrooms", "?"))
                    neighborhood_match = any(n in location or n in title.lower() for n in TARGET_NEIGHBORHOODS)
                    results.append({
                        "source": "Craigslist",
                        "title": title,
                        "price": f"${price}/mo" if price else price_raw,
                        "bedrooms": bedrooms,
                        "bathrooms": bathrooms,
                        "location": location,
                        "neighborhood_match": "✅" if neighborhood_match else "—",
                        "url": url_listing,
                        "scraped_at": datetime.now().strftime("%Y-%m-%d %H:%M")
                    })
                except Exception as e:
                    continue
            print(f"  ✓ Craigslist JSON: found {len(items)} listings")
        except Exception as e:
            print(f"  ⚠ JSON API failed ({e}), trying HTML...")
            scrape_craigslist_html(url.replace("?format=json&", "?"))
        time.sleep(1.5)
def scrape_craigslist_html(url):
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        soup = BeautifulSoup(resp.text, "html.parser")
        listings = soup.select("li.cl-search-result, .result-row")
        count = 0
        for listing in listings:
            try:
                title_el = listing.select_one(".title, a.posting-title")
                price_el = listing.select_one(".price, .result-price")
                location_el = listing.select_one(".location, .result-hood")
                link_el = listing.select_one("a[href]")
                title = title_el.get_text(strip=True) if title_el else ""
                price_raw = price_el.get_text(strip=True) if price_el else ""
                location = location_el.get_text(strip=True) if location_el else ""
                link = link_el["href"] if link_el else ""
                price_num = int(re.sub(r"[^\d]", "", price_raw)) if price_raw else 0
                if price_num > MAX_PRICE and price_num > 0:
                    continue
                neighborhood_match = any(n in location.lower() or n in title.lower() for n in TARGET_NEIGHBORHOODS)
                results.append({
                    "source": "Craigslist",
                    "title": title,
                    "price": price_raw,
                    "bedrooms": "?",
                    "bathrooms": "?",
                    "location": location,
                    "neighborhood_match": "✅" if neighborhood_match else "—",
                    "url": link if link.startswith("http") else f"https://newyork.craigslist.org{link}",
                    "scraped_at": datetime.now().strftime("%Y-%m-%d %H:%M")
                })
                count += 1
            except:
                continue
        print(f"  ✓ Craigslist HTML: found {count} listings")
    except Exception as e:
        print(f"  ✗ Craigslist HTML scrape failed: {e}")
# ──────────────────────────────────────────────
# FURNISHED FINDER
# ──────────────────────────────────────────────
def scrape_furnished_finder():
    print("\n🔍 Scraping Furnished Finder...")
    urls = [
        "https://www.furnishedfinder.com/housing/New-York/New-York?bedrooms=0,1&price_to=3000",
        "https://www.furnishedfinder.com/housing/Brooklyn/New-York?bedrooms=0,1&price_to=3000",
    ]
    for url in urls:
        try:
            resp = requests.get(url, headers=HEADERS, timeout=15)
            soup = BeautifulSoup(resp.text, "html.parser")
            cards = soup.select(".listing-card, .property-card, article")
            count = 0
            for card in cards:
                try:
                    title = card.select_one("h2, h3, .title")
                    price = card.select_one(".price, .rate, [class*='price']")
                    location = card.select_one(".location, .address, [class*='location']")
                    link = card.select_one("a[href]")
                    title_text = title.get_text(strip=True) if title else ""
                    price_text = price.get_text(strip=True) if price else ""
                    location_text = location.get_text(strip=True) if location else ""
                    href = link["href"] if link else ""
                    price_num = int(re.sub(r"[^\d]", "", price_text)) if price_text else 0
                    if price_num > MAX_PRICE and price_num > 0:
                        continue
                    neighborhood_match = any(n in location_text.lower() or n in title_text.lower() for n in TARGET_NEIGHBORHOODS)
                    results.append({
                        "source": "Furnished Finder",
                        "title": title_text,
                        "price": price_text,
                        "bedrooms": "?",
                        "bathrooms": "?",
                        "location": location_text,
                        "neighborhood_match": "✅" if neighborhood_match else "—",
                        "url": href if href.startswith("http") else f"https://www.furnishedfinder.com{href}",
                        "scraped_at": datetime.now().strftime("%Y-%m-%d %H:%M")
                    })
                    count += 1
                except:
                    continue
            print(f"  ✓ Furnished Finder: found {count} listings from {url.split('?')[0]}")
        except Exception as e:
            print(f"  ✗ Furnished Finder failed: {e}")
        time.sleep(2)
# ──────────────────────────────────────────────
# LEASEBREAK (NYC specialty)
# ──────────────────────────────────────────────
def scrape_leasebreak():
    print("\n🔍 Scraping Leasebreak...")
    url = "https://leasebreak.com/listings?city=New+York&max_price=3000"
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        soup = BeautifulSoup(resp.text, "html.parser")
        cards = soup.select(".listing, .property, article, [class*='listing']")
        count = 0
        for card in cards:
            try:
                title = card.select_one("h2, h3, .listing-title")
                price = card.select_one(".price, [class*='price']")
                location = card.select_one(".neighborhood, .location, [class*='neighborhood']")
                link = card.select_one("a[href]")
                title_text = title.get_text(strip=True) if title else ""
                price_text = price.get_text(strip=True) if price else ""
                location_text = location.get_text(strip=True) if location else ""
                href = link["href"] if link else ""
                price_num = int(re.sub(r"[^\d]", "", price_text)) if price_text else 0
                if price_num > MAX_PRICE and price_num > 0:
                    continue
                neighborhood_match = any(n in location_text.lower() or n in title_text.lower() for n in TARGET_NEIGHBORHOODS)
                results.append({
                    "source": "Leasebreak",
                    "title": title_text,
                    "price": price_text,
                    "bedrooms": "?",
                    "bathrooms": "?",
                    "location": location_text,
                    "neighborhood_match": "✅" if neighborhood_match else "—",
                    "url": href if href.startswith("http") else f"https://leasebreak.com{href}",
                    "scraped_at": datetime.now().strftime("%Y-%m-%d %H:%M")
                })
                count += 1
            except:
                continue
        print(f"  ✓ Leasebreak: found {count} listings")
    except Exception as e:
        print(f"  ✗ Leasebreak failed: {e}")
# ──────────────────────────────────────────────
# OUTPUT
# ──────────────────────────────────────────────
def save_results():
    if not results:
        print("\n⚠ No results found. Sites may require JS rendering — see notes below.")
        return
    filename = f"nyc_sublets_{datetime.now().strftime('%Y%m%d_%H%M')}.csv"
    fieldnames = ["source", "title", "price", "bedrooms", "bathrooms", "location", "neighborhood_match", "url", "scraped_at"]
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)
    print(f"\n✅ Saved {len(results)} listings to {filename}")
    # Summary
    by_source = {}
    neighborhood_hits = 0
    for r in results:
        by_source[r["source"]] = by_source.get(r["source"], 0) + 1
        if r["neighborhood_match"] == "✅":
            neighborhood_hits += 1
    print("\n📊 Summary:")
    for source, count in by_source.items():
        print(f"   {source}: {count} listings")
    print(f"   Target neighborhood matches: {neighborhood_hits}")
    print(f"\n🗂 Open {filename} to review all listings.")
# ──────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 55)
    print("  NYC Sublet Scraper — May–Sept 2026, max $3k/mo")
    print("=" * 55)
    scrape_craigslist()
    scrape_furnished_finder()
    scrape_leasebreak()
    save_results()
    print("\n📝 Notes:")
    print("  • Facebook Marketplace requires login — search manually:")
    print("    https://www.facebook.com/marketplace/nyc/propertyrentals")
    print("    Filter: Monthly rent ≤ $3000, May availability")
    print("  • StreetEasy blocks scrapers — use directly:")
    print("    https://streeteasy.com/for-rent/nyc?price=-3000")
    print("  • For JS-heavy sites, try: pip install playwright && playwright install")
    print("    Then swap requests.get() for playwright page.goto()")
