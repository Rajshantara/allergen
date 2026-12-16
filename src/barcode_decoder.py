"""Barcode decoding utility using zxing-cpp with simple contrast enhancement fallback."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageOps


@dataclass
class DecodedBarcode:
    """Single barcode result decoded from an image."""

    code: str
    format_name: str
    pass_used: str  # "raw" or "enhanced_grayscale"


def decode_barcodes_from_image(image: Image.Image) -> list[DecodedBarcode]:
    """Decode one or more barcodes from a PIL image using zxing-cpp."""
    try:
        import zxingcpp
    except ImportError as exc:
        raise RuntimeError("zxing-cpp is required for image barcode decoding (pip install zxing-cpp).") from exc

    rgb_array = np.array(image.convert("RGB"))
    results = zxingcpp.read_barcodes(rgb_array)
    if results:
        return [
            DecodedBarcode(code=r.text.strip(), format_name=str(r.format), pass_used="raw")
            for r in results
            if r.text and r.text.strip()
        ]

    # Fallback pass: auto-contrasted grayscale image helps under dim lighting or low contrast
    gray_enhanced = ImageOps.autocontrast(image.convert("L"))
    gray_array = np.array(gray_enhanced)
    retry_results = zxingcpp.read_barcodes(gray_array)
    return [
        DecodedBarcode(code=r.text.strip(), format_name=str(r.format), pass_used="enhanced_grayscale")
        for r in retry_results
        if r.text and r.text.strip()
    ]
