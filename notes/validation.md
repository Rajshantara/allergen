# Executed Validation & Verification Results

All numbers below were generated directly by `scripts/run_verification.py --live-api` on **2026-12-17** and match `results/verification_summary.json`, `results/allergen_coverage_by_class.csv`, `results/extra_detections_sample.csv`, and `results/barcode_decoding_benchmark.csv` verbatim.

## 1. Automated Software & UI Tests
- Command: `pytest -v`
- Result: **14 / 14 PASSED (100%)** covering:
  - EU-14 hidden derivatives (`semolina`, `whey`, `caseinate`, `ghee`, `tahini`, `albumin`, `E223`),
  - False-positive & negation guards (`gluten-free`, `cocoa butter`, `coconut milk`, `yogurt cultures`, `ammonium sulfite caramel`, `bovine alimentary albumin`),
  - Multilingual cross-contact trace separation (`may contain`, `can contain`, `may also contain`, `Kann Spuren von`),
  - Dietary conflicts (Vegetarian, Vegan, Lactose-Free, Gluten-Free),
  - GS1 EAN-13 checksum validation and offline JSON cache fallback,
  - Real `zxing-cpp` decoding on clean, low-contrast, and blank images,
  - Headless Streamlit `AppTest` smoke test verifying `app.py` renders and returns `UNSAFE` for `5060337221085` (Kefir Drink Original) under default milk/gluten profile.

## 2. Open Food Facts Dataset Coverage Audit (`n = 324`)
- **Products with ≥1 EU-14 allergen via raw `allergens_tags` alone:** `236 / 324` (**72.84%**, 95% Wilson CI: `[67.75%, 77.39%]`).
- **Products with ≥1 EU-14 allergen via prototype derivative module:** `242 / 324` (**74.69%**, 95% Wilson CI: `[69.69%, 79.12%]`).
- **Products with additional EU-14 allergens detected beyond raw tags:** `11 / 324` (**3.40%**, 95% Wilson CI: `[1.91%, 5.98%]`), broken down by country slice:
  - Latvia: `4 / 77` (5.19%) — including `20255428` (*Tapioca and prawn crackers classic*, empty raw tags → caught **crustaceans: shrimp**), `20466190` (*Alaska Pollok Fillets*, empty raw tags → caught **fish: cod**), `5410041435702` (*TUC Original* → caught **sulphites: sodium metabisulfite**), and `4056489413455` (*Rolled Oat Flakes*, empty raw tags → caught **gluten: oat**).
  - Ireland: `3 / 53` (5.66%) — including `5060337221085` (*Kefir Drink Original*, empty raw tags → caught **milk: kefir, milk**), `8712566134144` (*Dijon Originale* → caught **sulphites: potassium metabisulphite**), and `8410076600479` (*Crunchy Oats & Dark Chocolate* → caught **gluten: oats**).
  - United Kingdom: `4 / 194` (2.06%) — including `8410076801180` (*Crunchy oats&honey* → **gluten: oats**), `6410500090014` (*Knäckebrot* → **soybeans: soy lecithin**), `8410076801197` (*Crunchy Oats & Dark Chocolate* → **gluten: oat**), and `4056489238072` (*Aceto Balsamico Di Modena* → **sulphites: sulfite**).
- **Iterative error analysis:** An initial pre-refinement audit flagged 24 products, of which 13 were false positives or trace clauses (plant-based soy `yogurt cultures`/`yogurt ferments`, E150d `ammonium sulfite caramel`, `bovine alimentary albumin`, and `may also contain` / `Kann Spuren von` / `the factory produces products that contain`). Refining the exclusion and trace-splitting rules removed all 13 false alarms, yielding 11/11 verified true-positive extra detections in the final audit.

## 3. Controlled Barcode Decoding Stress Test (`n = 100` EAN-13 Images)
- **Overall exact decode accuracy:** `95 / 100` (**95.00%**, 95% Wilson CI: `[88.82%, 97.85%]`), median decode time **2.82 ms** (p95: **4.55 ms**).
- **Per-condition results (20 images each):**
  - `clean`: `20 / 20` (100.0%, 95% CI `[83.9%, 100.0%]`), median 2.65 ms
  - `rotated_12deg`: `20 / 20` (100.0%, 95% CI `[83.9%, 100.0%]`), median 3.17 ms
  - `low_contrast`: `20 / 20` (100.0%, 95% CI `[83.9%, 100.0%]`), median 3.11 ms
  - `gaussian_blur`: `20 / 20` (100.0%, 95% CI `[83.9%, 100.0%]`), median 2.72 ms
  - `downscaled_50pct`: `15 / 20` (75.0%, 95% CI `[53.1%, 88.8%]`), median 1.91 ms
- **Observed limitation:** Decoding reliability drops to 75% when barcode width is halved (`downscaled_50pct`), confirming that shoppers should hold the camera close enough to fill the frame or fall back to manual barcode entry.

## 4. Verification Latency
- **Local EU-14 rule evaluation (`n = 324`):** median **2.32 ms** (IQR 1.83 ms, p95 6.40 ms).
- **Live Open Food Facts API v2 lookup (`n = 10`, 10/10 live hits):** median **227.5 ms** (IQR 43.0 ms, p95 262.4 ms, range 173.7–267.8 ms).
- **Combined end-to-end estimate (barcode decode + live API + allergen check):** ~233 ms median, well within practical everyday shopping expectations.
