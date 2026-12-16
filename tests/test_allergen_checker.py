"""Automated unit tests for the EU-14 allergen engine and Open Food Facts client."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from src.allergen_checker import detect_allergens_in_text, evaluate_product
from src.off_client import OpenFoodFactsClient, clean_barcode, is_valid_ean_checksum


class TestAllergenDetection(unittest.TestCase):
    def test_detects_hidden_derivatives_for_milk_gluten_sesame_eggs_sulphites(self) -> None:
        ingredients = (
            "Durum semolina, whey protein concentrate, sodium caseinate, ghee, "
            "tahini paste, dried albumin, preservative (E223)."
        )
        found = detect_allergens_in_text(ingredients)
        self.assertIn("gluten", found)
        self.assertIn("milk", found)
        self.assertIn("sesame", found)
        self.assertIn("eggs", found)
        self.assertIn("sulphites", found)

    def test_false_positive_and_negation_guards(self) -> None:
        ingredients = (
            "Water, coconut milk (18%), cocoa butter, roasted butternut squash, "
            "buckwheat flour, cream of tartar, sea salt. Gluten-free and dairy-free recipe."
        )
        found = detect_allergens_in_text(ingredients)
        self.assertNotIn("milk", found)
        self.assertNotIn("gluten", found)
        self.assertNotIn("tree_nuts", found)

    def test_separates_may_contain_traces_from_confirmed_ingredients(self) -> None:
        ingredients = "Rolled oats, sugar, sunflower oil. May contain traces of peanuts and almonds."
        result = evaluate_product(
            ingredients_text=ingredients,
            allergens_tags=["en:gluten"],
            traces_tags=[],
            user_allergens=["peanuts"],
        )
        self.assertIn("gluten", result.confirmed_allergens)
        self.assertNotIn("peanuts", result.confirmed_allergens)
        self.assertIn("peanuts", result.trace_allergens)
        self.assertIn("tree_nuts", result.trace_allergens)
        self.assertEqual(result.verdict, "CAUTION")

    def test_flags_extra_allergens_missing_from_raw_off_tags(self) -> None:
        result = evaluate_product(
            ingredients_text="Sugar, palm oil, hazelnuts (13%), skimmed milk powder, whey powder, soy lecithin.",
            allergens_tags=["en:nuts"],  # Deliberately incomplete raw tags
            user_allergens=["milk"],
        )
        self.assertEqual(result.verdict, "UNSAFE")
        self.assertIn("milk", result.extra_detected_beyond_tags)
        self.assertIn("soybeans", result.extra_detected_beyond_tags)

    def test_dietary_conflicts_vegetarian_and_vegan(self) -> None:
        result_non_veg = evaluate_product(
            ingredients_text="Water, sugar, pork gelatin, citric acid.",
            dietary_preferences=["Vegetarian"],
        )
        self.assertEqual(result_non_veg.verdict, "UNSAFE")
        self.assertTrue(result_non_veg.dietary_conflicts)

        result_non_vegan = evaluate_product(
            ingredients_text="Roasted oats, honey (10%), sunflower oil.",
            dietary_preferences=["Vegan"],
        )
        self.assertEqual(result_non_vegan.verdict, "UNSAFE")

    def test_safe_product_for_selected_profile(self) -> None:
        result = evaluate_product(
            ingredients_text="Tomatoes (99%), sea salt, basil.",
            allergens_tags=[],
            traces_tags=[],
            user_allergens=["milk", "gluten", "peanuts"],
            dietary_preferences=["Vegetarian", "Vegan", "Gluten-Free"],
        )
        self.assertEqual(result.verdict, "SAFE")


class TestBarcodeAndCacheClient(unittest.TestCase):
    def test_ean13_checksum_validation(self) -> None:
        self.assertEqual(clean_barcode("301762-0422003"), "3017620422003")
        self.assertTrue(is_valid_ean_checksum("3017620422003"))  # Nutella EAN-13
        self.assertFalse(is_valid_ean_checksum("3017620422009"))  # Invalid check digit
        self.assertFalse(is_valid_ean_checksum("12345"))

    def test_offline_cache_lookup(self) -> None:
        sample = {
            "3017620422003": {
                "barcode": "3017620422003",
                "product_name": "Nutella",
                "brands": "Ferrero",
                "categories": "Spreads",
                "ingredients_text": "Sugar, palm oil, hazelnuts, skimmed milk powder, fat-reduced cocoa, soy lecithin.",
                "allergens_tags": ["en:milk", "en:nuts", "en:soybeans"],
                "traces_tags": [],
                "source_url": "https://world.openfoodfacts.org/product/3017620422003",
            }
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            cache_file = Path(tmpdir) / "cache.json"
            cache_file.write_text(json.dumps(sample), encoding="utf-8")
            client = OpenFoodFactsClient(cache_path=cache_file)
            record = client.lookup_product("3017620422003", prefer_cache=True)
            self.assertIsNotNone(record)
            assert record is not None
            self.assertEqual(record.product_name, "Nutella")
            self.assertEqual(record.retrieval_source, "local_cache_fallback")


if __name__ == "__main__":
    unittest.main()
