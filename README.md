# EU-14 Food Allergen Barcode Checker

Web-based barcode information system for automated EU-14 food allergen detection and ingredient verification, developed as a Bachelor thesis prototype (`42484 Information Systems`).

[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://allergen-g5sbzdw4tnswn35mwtobzk.streamlit.app/)
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Rajshantara/allergen/blob/main/notebooks/verification_report.ipynb)

- **Live Web Prototype:** https://allergen-g5sbzdw4tnswn35mwtobzk.streamlit.app/

## Overview

Shoppers with food allergies or dietary restrictions need a fast way to verify packaged groceries, yet most existing food-checking tools require installing mobile apps, creating user accounts, or paying for subscriptions, and many rely only on incomplete crowdsourced database tags.

This prototype provides a free, registration-free browser application (`app.py`, deployable on Streamlit Community Cloud) that:
1. Decodes packaged grocery product barcodes (EAN-13, EAN-8, UPC-A) via browser camera (`st.camera_input`), uploaded image, or manual entry using `zxing-cpp`.
2. Retrieves product details and ingredient lists from the **Open Food Facts API v2** (with an automatic local 324-product European fallback cache).
3. Analyses both structured `allergens_tags` and raw `ingredients_text` against the **14 mandatory EU allergens** in **Regulation (EU) No 1169/2011 (Annex II)**, catching hidden derivatives (*whey, casein, ghee, semolina, tahini, albumin, E220-E228*) while guarding against false positives (*gluten-free, cocoa butter, coconut milk, yogurt cultures, ammonium sulfite caramel*).
4. Separates cross-contact trace warnings (`traces_tags` and inline `"may contain"` / `"Kann Spuren von"` clauses), checks basic dietary preferences (Vegetarian, Vegan, Lactose-Free, Gluten-Free), highlights trigger terms, suggests safer same-category catalog alternatives, and returns a clear **SAFE / CAUTION / UNSAFE** traffic-light verdict.

## Verified Results Summary (`2026-12-17`)

- **Automated tests (`pytest -v`):** **14 / 14 passed (100%)** including `zxing-cpp` barcode decoding and Streamlit `AppTest`.
- **Open Food Facts EU product audit (`n = 324` products from UK, Latvia, and Ireland):**
  - Raw `allergens_tags` alone flagged EU-14 allergens on **72.84%** of products (`236 / 324`, 95% CI `[67.75%, 77.39%]`).
  - The prototype derivative module flagged **74.69%** (`242 / 324`, 95% CI `[69.69%, 79.12%]`), catching verified additional EU-14 allergens missing from raw database tags on **11 / 324 products (3.40%**, 95% CI `[1.91%, 5.98%]`), including 4 Latvian store items (shrimp crackers, Alaska cod fillets, TUC sulphites, rolled oats).
- **Controlled barcode image decoding test (`n = 100` EAN-13 images, 5 visual conditions):**
  - Overall exact decode rate: **95.00%** (`95 / 100`, 95% CI `[88.82%, 97.85%]`), median decode time **2.82 ms** (p95 **4.55 ms**).
  - 100% decode accuracy on `clean`, `rotated_12deg`, `low_contrast`, and `gaussian_blur`; 75.0% (`15 / 20`) on `downscaled_50pct`.
- **Verification latency:** Local rule check median **2.32 ms** (p95 **6.40 ms**); live Open Food Facts API v2 lookup (`n = 10`, 10/10 hits) median **227.5 ms** (IQR **43.0 ms**, p95 **262.4 ms**).

Full executed outputs are stored in `results/` and documented in `notes/validation.md`.

## Repository Structure

```text
allergen/
├── .streamlit/              # Clean Streamlit theme configuration
├── data/                    # Sourced 324-product Open Food Facts EU sample & offline cache (ODbL)
├── notebooks/               # Reproducible verification notebook (Jupyter / Google Colab)
├── notes/                   # Scope assumptions, decision log, experiment setup, and validation notes
├── results/                 # Executed verification CSV/JSON tables matching thesis figures
├── scripts/                 # Data collection (fetch_off_sample.py) and verification (run_verification.py)
├── src/                     # Core EU-14 lexicon, allergen engine, OFF API client, barcode decoder
├── tests/                   # Automated unit, barcode decoding, and Streamlit AppTest suite
├── app.py                   # Streamlit web application entry point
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
pytest -v
streamlit run app.py
```

To reproduce all verification tables in `results/`:

```bash
python scripts/run_verification.py --live-api
```

## Free Cloud Deployment (Streamlit Community Cloud)

1. Sign in to [share.streamlit.io](https://share.streamlit.io) with GitHub (or Proton/email + connected GitHub account).
2. Select repository `Rajshantara/allergen`, branch `main`, and main file path `app.py`.
3. Click **Deploy** (no API keys or paid secrets required).

## Data Attribution & Food Safety Disclaimer

Product data is sourced from **Open Food Facts** (`https://world.openfoodfacts.org`) under the **Open Database License (ODbL)** and Database Contents License (DbCL). This prototype is an academic decision-support tool; consumers with severe food allergies must always verify the physical ingredient label before consumption.
