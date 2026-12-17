# Empirical Verification Setup

## 1. Test Environment
- **Python runtime:** Python 3.14.6 (isolated `.venv`)
- **Core libraries verified:** `streamlit==1.68.0`, `zxing-cpp==3.2.2`, `opencv-python-headless==5.1.0.95`, `pillow==13.0.0`, `requests==2.34.2`, `pytest==9.2.0`
- **Verification date:** `2026-12-17`
- **Reproducible entry point:** `python scripts/run_verification.py --live-api`

## 2. Dataset Audit Setup (`n = 324` European Packaged Products)
- **Source:** `data/off_eu_sample.csv` captured on `2026-12-16` from Open Food Facts API v2 (ODbL).
- **Geographic slices:** United Kingdom (`n = 194`), Latvia (`n = 77`), Ireland (`n = 53`).
- **Comparison:**
  - Baseline: structured `allergens_tags` mapped to EU-14 classes alone.
  - Prototype: combined EU-14 structured tags + derivative-aware ingredient text analysis with false-positive and multilingual trace-clause separation.
- **Uncertainty reporting:** 95% Wilson score confidence intervals for all binomial proportions; median, IQR, and 95th percentile (p95) for latency measurements.

## 3. Barcode Image Decoding Stress Test (`n = 100` Images)
- **Barcodes:** First 20 valid GS1 EAN-13 barcodes from `data/off_eu_sample.csv`, rendered with standard GS1 L/G/R parity encoding.
- **Visual conditions (5 × 20 = 100 images):**
  1. `clean` (crisp high-contrast baseline)
  2. `rotated_12deg` (12-degree camera tilt)
  3. `low_contrast` (grey-on-grey dim store lighting simulation)
  4. `gaussian_blur` (`radius = 1.2` mild camera defocus)
  5. `downscaled_50pct` (50% resolution reduction simulating distant framing)

## 4. Live API Latency Benchmark
- **Protocol:** 10 real catalog barcodes queried sequentially against `https://world.openfoodfacts.org/api/v2/product/{barcode}.json` with custom `User-Agent` header and 0.5 s spacing (`prefer_cache=False`).
