# EU-14 Food Allergen Barcode Checker

Web-based barcode information system for automated EU-14 food allergen detection and ingredient verification, developed as a Bachelor thesis prototype (`42484 Information Systems`).

## Overview

Shoppers with food allergies or dietary restrictions often struggle to read dense ingredient lists in grocery stores. Most existing food-checking tools require installing mobile apps, creating accounts, or paying for subscriptions, and many rely only on raw crowdsourced allergen tags that can be incomplete.

This project provides a free, registration-free browser prototype that:
1. Decodes packaged grocery product barcodes (EAN-13, EAN-8, UPC-A) from a browser camera, uploaded photo, or manual code entry using `zxing-cpp`.
2. Retrieves official product details and ingredient lists from the **Open Food Facts API v2** (with a local offline JSON fallback cache for demo reliability).
3. Analyses both structured `allergens_tags` and raw `ingredients_text` against the **14 mandatory EU allergens** defined in **Regulation (EU) No 1169/2011 (Annex II)**, catching hidden derivatives (such as *whey*, *casein*, *ghee*, *semolina*, *tahini*, *albumin*, and sulphite codes *E220-E228*) while applying false-positive and negation guards (such as *gluten-free*, *cocoa butter*, and *coconut milk*).
4. Separates cross-contact trace warnings (`traces_tags` / "may contain") and flags common dietary preferences (Vegetarian, Vegan, Lactose-Free, Gluten-Free) using a clear **SAFE / CAUTION / UNSAFE** traffic-light verdict.

## Repository Structure

```text
allergen/
├── data/                    # Sourced Open Food Facts EU product sample & offline cache (ODbL)
├── notes/                   # Scope assumptions, engineering decision log, and references
├── scripts/                 # Reproducible data collection and verification scripts
├── src/                     # Core barcode decoder, Open Food Facts client, and EU-14 engine
├── tests/                   # Automated unit tests
├── requirements.txt         # Python dependencies
└── README.md
```

## Quick Start (Local)

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# Linux / macOS:
# source .venv/bin/activate

pip install -r requirements.txt
python -m unittest discover -s tests -v
```

## Data Attribution & License

Product records are retrieved from **Open Food Facts** (`https://world.openfoodfacts.org`) and distributed under the **Open Database License (ODbL)**; individual contents are licensed under the Database Contents License (DbCL).

## Food Safety Disclaimer

This prototype is an educational decision-support tool built for academic research. Crowdsourced databases and automated ingredient parsers can contain omissions or manufacturer reformulation delays. Consumers with severe food allergies must always verify the physical ingredient label on the product package before consumption.
