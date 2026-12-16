# Scope & Assumptions

## In-Scope (Prototype & Verification)
- Single focused input workflow: packaged grocery product barcodes (browser camera photo, uploaded image, manual EAN-13/EAN-8 entry, and preloaded European demo products).
- All 14 mandatory EU food allergens defined under Regulation (EU) No 1169/2011, Annex II:
  1. Cereals containing gluten
  2. Crustaceans
  3. Eggs
  4. Fish
  5. Peanuts
  6. Soybeans
  7. Milk
  8. Tree nuts
  9. Celery
  10. Mustard
  11. Sesame seeds
  12. Sulphur dioxide and sulphites
  13. Lupin
  14. Molluscs
- Rule-based EU-14 allergen and hidden-derivative lookup table with false-positive/negation guards (e.g., `gluten-free`, `dairy-free`, `cocoa butter`, `coconut milk`, `butternut squash`).
- Cross-contact trace warning separation (`traces_tags` and "may contain" phrases).
- Basic ingredient-based dietary preference flags (Vegetarian, Vegan, Lactose-Free, Gluten-Free).
- Open Food Facts API v2 live lookup with local offline JSON cache fallback.
- Automated unit tests and practical empirical testing on a real sampled European Open Food Facts dataset (`n >= 200` products) plus test barcode images.

## Explicitly Out-of-Scope
- Full-label OCR on printed ingredient paragraphs.
- Image recognition of unpacked or cooked restaurant dishes.
- Dish-name recipe lookup.
- Machine learning / deep learning model training or paid third-party LLM APIs.
- User accounts, login systems, or paid cloud databases.
- Clinical medical advice, allergy severity scoring, or quantitative ppm threshold laboratory testing.
- Formal human-subject trials or ethics-board consumer panels (deferred to future work).

## Core Assumptions
- Ingredient text retrieved from Open Food Facts reflects what contributors or manufacturers uploaded at the capture date; it is treated as an informational aid rather than a legal substitute for reading physical packaging.
- Ingredient parsing targets English ingredient lists (`ingredients_text_en` or English `ingredients_text`), with common European multilingual equivalents included where practical.
