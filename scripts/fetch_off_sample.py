#!/usr/bin/env python3
"""Fetch a reproducible sample of European packaged food products from Open Food Facts API v2 (ODbL)."""

import csv
import json
import time
from datetime import date
from pathlib import Path

import requests

USER_AGENT = "EU14AllergenBarcodeChecker/0.1 (academic-prototype; https://github.com/Rajshantara/allergen)"
SEARCH_URL = "https://world.openfoodfacts.org/api/v2/search"
FIELDS = ",".join([
    "code",
    "product_name",
    "brands",
    "categories",
    "countries_tags",
    "ingredients_text_en",
    "ingredients_text",
    "allergens_tags",
    "traces_tags",
])

# Use a small number of broad, paginated requests to respect Open Food Facts' 10 req/min search rate limit
QUERIES = [
    {"countries_tags_en": "united-kingdom", "page": 1, "page_size": 100},
    {"countries_tags_en": "united-kingdom", "page": 2, "page_size": 100},
    {"countries_tags_en": "ireland", "page": 1, "page_size": 100},
    {"countries_tags_en": "latvia", "page": 1, "page_size": 100},
]


def is_valid_barcode(code: str) -> bool:
    return code.isdigit() and len(code) in (8, 12, 13, 14)


def fetch_page(query: dict, max_retries: int = 3) -> list[dict]:
    params = {
        **query,
        "fields": FIELDS,
        "sort_by": "unique_scans_n",
    }
    headers = {"User-Agent": USER_AGENT}
    for attempt in range(1, max_retries + 1):
        resp = requests.get(SEARCH_URL, params=params, headers=headers, timeout=30)
        if resp.status_code in (429, 502, 503, 504) and attempt < max_retries:
            wait_s = 6 * attempt
            print(f"  HTTP {resp.status_code} on {query}; retrying in {wait_s}s...")
            time.sleep(wait_s)
            continue
        resp.raise_for_status()
        return resp.json().get("products", [])
    return []


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    data_dir = root / "data"
    data_dir.mkdir(exist_ok=True)

    today = date.today().isoformat()
    seen_codes: set[str] = set()
    records: list[dict] = []

    for idx, q in enumerate(QUERIES):
        if idx > 0:
            time.sleep(6.5)  # Stay strictly under 10 requests/minute
        try:
            products = fetch_page(q)
        except requests.RequestException as exc:
            print(f"WARN: failed fetching {q}: {exc}")
            continue

        added = 0
        for item in products:
            code = str(item.get("code", "")).strip()
            if not is_valid_barcode(code) or code in seen_codes:
                continue

            name = str(item.get("product_name", "")).strip()
            ing_en = str(item.get("ingredients_text_en", "")).strip()
            ing_raw = str(item.get("ingredients_text", "")).strip()
            ingredients = ing_en if len(ing_en) >= 12 else ing_raw

            if not name or len(ingredients) < 12:
                continue

            ascii_ratio = sum(1 for ch in ingredients if ord(ch) < 128) / max(len(ingredients), 1)
            if ascii_ratio < 0.80:
                continue

            seen_codes.add(code)
            allergens_tags = item.get("allergens_tags") or []
            traces_tags = item.get("traces_tags") or []

            records.append({
                "barcode": code,
                "product_name": name,
                "brands": str(item.get("brands", "")).strip() or "NA",
                "country_query": q["countries_tags_en"],
                "categories": str(item.get("categories", "")).strip() or "NA",
                "ingredients_text": " ".join(ingredients.split()),
                "allergens_tags": ";".join(sorted(set(str(t) for t in allergens_tags))) or "NA",
                "traces_tags": ";".join(sorted(set(str(t) for t in traces_tags))) or "NA",
                "source_url": f"https://world.openfoodfacts.org/product/{code}",
                "source_type": "open_food_facts_api_v2_odbl",
                "date_captured": today,
            })
            added += 1

        print(f"Fetched {q['countries_tags_en']} p.{q['page']}: kept {added} products (total={len(records)})")

    csv_path = data_dir / "off_eu_sample.csv"
    fieldnames = [
        "barcode",
        "product_name",
        "brands",
        "country_query",
        "categories",
        "ingredients_text",
        "allergens_tags",
        "traces_tags",
        "source_url",
        "source_type",
        "date_captured",
    ]
    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)

    cache = {
        rec["barcode"]: {
            "barcode": rec["barcode"],
            "product_name": rec["product_name"],
            "brands": rec["brands"],
            "categories": rec["categories"],
            "ingredients_text": rec["ingredients_text"],
            "allergens_tags": [] if rec["allergens_tags"] == "NA" else rec["allergens_tags"].split(";"),
            "traces_tags": [] if rec["traces_tags"] == "NA" else rec["traces_tags"].split(";"),
            "source_url": rec["source_url"],
            "date_captured": rec["date_captured"],
        }
        for rec in records
    }
    json_path = data_dir / "products_cache.json"
    json_path.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Saved {len(records)} products to {csv_path} and {json_path}")


if __name__ == "__main__":
    main()
