"""Open Food Facts API v2 client with barcode validation and local offline cache fallback."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import requests

USER_AGENT = "EU14AllergenBarcodeChecker/0.1 (academic-prototype; https://github.com/Rajshantara/allergen)"
API_PRODUCT_URL = "https://world.openfoodfacts.org/api/v2/product/{barcode}.json"
API_FIELDS = "code,product_name,brands,categories,ingredients_text_en,ingredients_text,allergens_tags,traces_tags,image_front_small_url"


def clean_barcode(raw: str) -> str:
    """Strip spaces and hyphens from a barcode string."""
    return "".join(ch for ch in (raw or "").strip() if ch.isdigit())


def is_valid_ean_checksum(barcode: str) -> bool:
    """Validate GS1 check digit for standard EAN-8, UPC-A (12), EAN-13, or GTIN-14 codes."""
    code = clean_barcode(barcode)
    if len(code) not in (8, 12, 13, 14):
        return False
    digits = [int(d) for d in code]
    check_digit = digits[-1]
    body = digits[:-1]
    total = 0
    for idx, digit in enumerate(reversed(body)):
        total += digit * (3 if idx % 2 == 0 else 1)
    expected = (10 - (total % 10)) % 10
    return check_digit == expected


@dataclass
class ProductRecord:
    """Normalized product record returned by live Open Food Facts API or local cache."""

    barcode: str
    product_name: str
    brands: str
    categories: str
    ingredients_text: str
    allergens_tags: list[str]
    traces_tags: list[str]
    source_url: str
    retrieval_source: str  # "open_food_facts_api_v2" or "local_cache_fallback"
    image_url: str = ""


class OpenFoodFactsClient:
    """Fetch product records by barcode from Open Food Facts API v2 with local JSON cache fallback."""

    def __init__(self, cache_path: Path | None = None, timeout_s: float = 8.0) -> None:
        default_cache = Path(__file__).resolve().parent.parent / "data" / "products_cache.json"
        self.cache_path = cache_path or default_cache
        self.timeout_s = timeout_s
        self._cache: dict[str, dict] = self._load_cache()

    def _load_cache(self) -> dict[str, dict]:
        if not self.cache_path.exists():
            return {}
        try:
            return json.loads(self.cache_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {}

    def list_cached_barcodes(self, limit: int = 15) -> list[tuple[str, str]]:
        """Return (barcode, display_label) pairs from the local fallback cache for quick demos."""
        items: list[tuple[str, str]] = []
        for code, entry in list(self._cache.items())[:limit]:
            brand = entry.get("brands", "")
            label = f"{entry.get('product_name', 'Unknown')} ({brand})" if brand and brand != "NA" else entry.get("product_name", "Unknown")
            items.append((code, label))
        return items

    def lookup_cache(self, barcode: str) -> ProductRecord | None:
        code = clean_barcode(barcode)
        entry = self._cache.get(code)
        if not entry:
            return None
        return ProductRecord(
            barcode=code,
            product_name=entry.get("product_name", "Unknown Product"),
            brands=entry.get("brands", "NA"),
            categories=entry.get("categories", "NA"),
            ingredients_text=entry.get("ingredients_text", ""),
            allergens_tags=list(entry.get("allergens_tags", [])),
            traces_tags=list(entry.get("traces_tags", [])),
            source_url=entry.get("source_url", f"https://world.openfoodfacts.org/product/{code}"),
            retrieval_source="local_cache_fallback",
            image_url=entry.get("image_url", ""),
        )

    def lookup_product(self, barcode: str, prefer_cache: bool = False) -> ProductRecord | None:
        """Retrieve a product by barcode, falling back to local cache if live API fails."""
        code = clean_barcode(barcode)
        if not code:
            return None

        if prefer_cache:
            cached = self.lookup_cache(code)
            if cached is not None:
                return cached

        try:
            resp = requests.get(
                API_PRODUCT_URL.format(barcode=code),
                params={"fields": API_FIELDS},
                headers={"User-Agent": USER_AGENT},
                timeout=self.timeout_s,
            )
            if resp.status_code == 200:
                payload = resp.json()
                if payload.get("status") == 1 and isinstance(payload.get("product"), dict):
                    p = payload["product"]
                    ing_en = str(p.get("ingredients_text_en") or "").strip()
                    ing_raw = str(p.get("ingredients_text") or "").strip()
                    ingredients = ing_en if len(ing_en) >= 8 else ing_raw
                    return ProductRecord(
                        barcode=code,
                        product_name=str(p.get("product_name") or "Unknown Product").strip(),
                        brands=str(p.get("brands") or "NA").strip(),
                        categories=str(p.get("categories") or "NA").strip(),
                        ingredients_text=" ".join(ingredients.split()),
                        allergens_tags=[str(t) for t in (p.get("allergens_tags") or [])],
                        traces_tags=[str(t) for t in (p.get("traces_tags") or [])],
                        source_url=f"https://world.openfoodfacts.org/product/{code}",
                        retrieval_source="open_food_facts_api_v2",
                        image_url=str(p.get("image_front_small_url") or ""),
                    )
        except requests.RequestException:
            pass

        return self.lookup_cache(code)
