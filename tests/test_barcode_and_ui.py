"""Automated tests for EAN-13 barcode decoding (zxing-cpp), refined lexicon guards, and Streamlit UI."""

from __future__ import annotations

import unittest
from pathlib import Path

from PIL import Image, ImageDraw
from streamlit.testing.v1 import AppTest

from src.allergen_checker import evaluate_product
from src.barcode_decoder import decode_barcodes_from_image

# Standard GS1 EAN-13 encoding tables (L, G, R parity patterns)
_L_CODES = {
    "0": "0001101", "1": "0011001", "2": "0010011", "3": "0111101", "4": "0100011",
    "5": "0110001", "6": "0101111", "7": "0111011", "8": "0110111", "9": "0001011",
}
_G_CODES = {
    "0": "0100111", "1": "0110011", "2": "0011011", "3": "0100001", "4": "0011101",
    "5": "0111001", "6": "0000101", "7": "0010001", "8": "0001001", "9": "0010111",
}
_R_CODES = {
    "0": "1110010", "1": "1100110", "2": "1101100", "3": "1000010", "4": "1011100",
    "5": "1001110", "6": "1010000", "7": "1000100", "8": "1001000", "9": "1110100",
}
_PARITY = {
    "0": "LLLLLL", "1": "LLGLGG", "2": "LLGGLG", "3": "LLGGGL", "4": "LGLLGG",
    "5": "LGGLLG", "6": "LGGGLL", "7": "LGLGLG", "8": "LGLGGL", "9": "LGGLGL",
}


def render_ean13_image(code: str, module_px: int = 3, height_px: int = 120, quiet_modules: int = 12) -> Image.Image:
    """Render a valid 13-digit EAN-13 barcode as a clean PIL RGB image."""
    assert len(code) == 13 and code.isdigit()
    bits = ["101"]
    for digit, parity in zip(code[1:7], _PARITY[code[0]]):
        bits.append(_L_CODES[digit] if parity == "L" else _G_CODES[digit])
    bits.append("01010")
    for digit in code[7:13]:
        bits.append(_R_CODES[digit])
    bits.append("101")
    pattern = "".join(bits)

    width = (len(pattern) + 2 * quiet_modules) * module_px
    height = height_px + 40
    img = Image.new("RGB", (width, height), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    x0 = quiet_modules * module_px
    for idx, bit in enumerate(pattern):
        if bit == "1":
            x = x0 + idx * module_px
            draw.rectangle([x, 20, x + module_px - 1, 20 + height_px], fill=(0, 0, 0))
    return img


class TestRefinedLexiconEdgeCases(unittest.TestCase):
    def test_vegan_soy_yogurt_cultures_not_flagged_as_milk(self) -> None:
        ingredients = (
            "Soya base (water, hulled soya beans), coconut milk, sugar, pectin, "
            "yogurt cultures (S. thermophilus, L. bulgaricus)."
        )
        res = evaluate_product(ingredients, allergens_tags=["en:soybeans"], user_allergens=["milk"])
        self.assertNotIn("milk", res.confirmed_allergens)
        self.assertEqual(res.verdict, "SAFE")

    def test_caramel_colour_e150d_and_bovine_albumin_guards(self) -> None:
        cola = "Water, sugar, carbon dioxide, colorant (ammonium sulfite caramel), phosphoric acid."
        res_cola = evaluate_product(cola, allergens_tags=[], user_allergens=["sulphites"])
        self.assertNotIn("sulphites", res_cola.confirmed_allergens)
        self.assertEqual(res_cola.verdict, "SAFE")

        bar = "Sugar syrup, condensed milk, bovine alimentary albumin, flavouring."
        res_bar = evaluate_product(bar, allergens_tags=["en:milk"], user_allergens=["eggs"], dietary_preferences=["Vegetarian"])
        self.assertNotIn("eggs", res_bar.confirmed_allergens)
        self.assertEqual(res_bar.verdict, "UNSAFE")  # Non-vegetarian due to bovine ingredient

    def test_multilingual_trace_clause_separation(self) -> None:
        de_ing = "Sahne, Magermilch, Zucker. Kann Spuren von Gluten enthalten."
        res = evaluate_product(de_ing, allergens_tags=["en:milk"], user_allergens=["gluten"])
        self.assertNotIn("gluten", res.confirmed_allergens)
        self.assertIn("gluten", res.trace_allergens)
        self.assertEqual(res.verdict, "CAUTION")


class TestBarcodeDecoder(unittest.TestCase):
    def test_decodes_clean_and_low_contrast_ean13(self) -> None:
        code = "5060337221085"
        clean_img = render_ean13_image(code)
        decoded = decode_barcodes_from_image(clean_img)
        self.assertTrue(decoded)
        self.assertEqual(decoded[0].code, code)

        # Low-contrast grey-on-grey simulation
        low_contrast = clean_img.point(lambda p: int(115 + (p / 255.0) * 35))
        decoded_lc = decode_barcodes_from_image(low_contrast)
        self.assertTrue(decoded_lc)
        self.assertEqual(decoded_lc[0].code, code)

    def test_blank_image_returns_empty_list(self) -> None:
        blank = Image.new("RGB", (300, 150), color=(255, 255, 255))
        self.assertEqual(decode_barcodes_from_image(blank), [])


class TestStreamlitAppSmoke(unittest.TestCase):
    def test_app_renders_and_checks_cached_product(self) -> None:
        app_path = str(Path(__file__).resolve().parent.parent / "app.py")
        at = AppTest.from_file(app_path, default_timeout=15)
        at.run()
        self.assertFalse(at.exception)

        # Enable offline cache toggle and enter a cached UK product with missing raw milk tag
        at.sidebar.toggle[0].set_value(True)
        at.text_input[0].set_value("5060337221085")
        at.button[0].click()
        at.run()
        self.assertFalse(at.exception)
        # Default personal allergens include 'milk', so Kefir Drink must trigger UNSAFE error banner
        self.assertTrue(any("UNSAFE" in err.value for err in at.error))


if __name__ == "__main__":
    unittest.main()
