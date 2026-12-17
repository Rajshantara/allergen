#!/usr/bin/env python3
"""Run full reproducible empirical verification for the EU-14 Food Allergen Barcode Checker.

Outputs saved under results/:
- results/allergen_coverage_by_class.csv
- results/extra_detections_sample.csv
- results/barcode_decoding_benchmark.csv
- results/verification_summary.json
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
import sys
import time
from collections import Counter
from datetime import date
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.allergen_checker import evaluate_product
from src.barcode_decoder import decode_barcodes_from_image
from src.eu14_lexicon import EU14_LABELS
from src.off_client import OpenFoodFactsClient, is_valid_ean_checksum

# Standard GS1 EAN-13 bit patterns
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


def wilson_ci_95(successes: int, total: int) -> tuple[float, float]:
    """Compute 95% Wilson score confidence interval for a binomial proportion."""
    if total == 0:
        return 0.0, 0.0
    z = 1.959963984540054
    p = successes / total
    denom = 1.0 + (z * z) / total
    center = (p + (z * z) / (2.0 * total)) / denom
    half_width = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * total)) / total)) / denom
    return max(0.0, center - half_width), min(1.0, center + half_width)


def percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = (len(ordered) - 1) * (pct / 100.0)
    lo = math.floor(idx)
    hi = math.ceil(idx)
    if lo == hi:
        return ordered[lo]
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (idx - lo)


def render_ean13(code: str, module_px: int = 3, height_px: int = 120, quiet_modules: int = 12) -> Image.Image:
    bits = ["101"]
    for digit, parity in zip(code[1:7], _PARITY[code[0]]):
        bits.append(_L_CODES[digit] if parity == "L" else _G_CODES[digit])
    bits.append("01010")
    for digit in code[7:13]:
        bits.append(_R_CODES[digit])
    bits.append("101")
    pattern = "".join(bits)

    width = (len(pattern) + 2 * quiet_modules) * module_px
    height = height_px + 44
    img = Image.new("RGB", (width, height), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    x0 = quiet_modules * module_px
    for idx, bit in enumerate(pattern):
        if bit == "1":
            x = x0 + idx * module_px
            draw.rectangle([x, 22, x + module_px - 1, 22 + height_px], fill=(0, 0, 0))
    return img


def degrade_image(base_img: Image.Image, condition: str) -> Image.Image:
    if condition == "clean":
        return base_img
    if condition == "rotated_12deg":
        return base_img.rotate(12, expand=True, fillcolor=(255, 255, 255))
    if condition == "low_contrast":
        return base_img.point(lambda p: int(115 + (p / 255.0) * 35))
    if condition == "gaussian_blur":
        return base_img.filter(ImageFilter.GaussianBlur(radius=1.2))
    if condition == "downscaled_50pct":
        w, h = base_img.size
        return base_img.resize((max(1, w // 2), max(1, h // 2)), Image.Resampling.BILINEAR)
    raise ValueError(f"Unknown condition: {condition}")


def run_dataset_audit(rows: list[dict], results_dir: Path) -> dict:
    total = len(rows)
    raw_any = 0
    proto_any = 0
    extra_any = 0

    raw_class_counts: Counter[str] = Counter()
    proto_class_counts: Counter[str] = Counter()
    extra_class_counts: Counter[str] = Counter()
    country_totals: Counter[str] = Counter()
    country_extra: Counter[str] = Counter()

    extra_rows: list[dict] = []
    local_latencies_ms: list[float] = []

    for r in rows:
        country = r.get("country_query", "unknown")
        country_totals[country] += 1
        tags = [] if r["allergens_tags"] == "NA" else r["allergens_tags"].split(";")
        traces = [] if r["traces_tags"] == "NA" else r["traces_tags"].split(";")

        t0 = time.perf_counter()
        res = evaluate_product(
            ingredients_text=r["ingredients_text"],
            allergens_tags=tags,
            traces_tags=traces,
            user_allergens=["milk", "gluten"],
        )
        local_latencies_ms.append((time.perf_counter() - t0) * 1000.0)

        if res.raw_tag_allergens:
            raw_any += 1
        if res.confirmed_allergens:
            proto_any += 1
        if res.extra_detected_beyond_tags:
            extra_any += 1
            country_extra[country] += 1
            extra_rows.append({
                "barcode": r["barcode"],
                "product_name": r["product_name"],
                "country_query": country,
                "raw_allergens_tags": r["allergens_tags"],
                "extra_eu14_detected": ";".join(res.extra_detected_beyond_tags),
                "matched_triggers": "; ".join(
                    f"{a}: {', '.join(res.confirmed_allergens[a])}"
                    for a in res.extra_detected_beyond_tags
                ),
                "source_url": r["source_url"],
            })

        for a in res.raw_tag_allergens:
            raw_class_counts[a] += 1
        for a in res.confirmed_allergens:
            proto_class_counts[a] += 1
        for a in res.extra_detected_beyond_tags:
            extra_class_counts[a] += 1

    # Export per-allergen coverage table
    class_csv = results_dir / "allergen_coverage_by_class.csv"
    with class_csv.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=[
                "allergen_key",
                "eu14_label",
                "raw_off_tag_count",
                "prototype_detected_count",
                "extra_beyond_raw_tags",
                "prototype_prevalence_pct",
                "ci95_low_pct",
                "ci95_high_pct",
            ],
        )
        writer.writeheader()
        for key, label in EU14_LABELS.items():
            cnt = proto_class_counts[key]
            lo, hi = wilson_ci_95(cnt, total)
            writer.writerow({
                "allergen_key": key,
                "eu14_label": label,
                "raw_off_tag_count": raw_class_counts[key],
                "prototype_detected_count": cnt,
                "extra_beyond_raw_tags": extra_class_counts[key],
                "prototype_prevalence_pct": round(100.0 * cnt / total, 2),
                "ci95_low_pct": round(100.0 * lo, 2),
                "ci95_high_pct": round(100.0 * hi, 2),
            })

    # Export exact extra-detected products for transparent error/benefit audit
    extra_csv = results_dir / "extra_detections_sample.csv"
    with extra_csv.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=[
                "barcode",
                "product_name",
                "country_query",
                "raw_allergens_tags",
                "extra_eu14_detected",
                "matched_triggers",
                "source_url",
            ],
        )
        writer.writeheader()
        writer.writerows(extra_rows)

    raw_lo, raw_hi = wilson_ci_95(raw_any, total)
    proto_lo, proto_hi = wilson_ci_95(proto_any, total)
    extra_lo, extra_hi = wilson_ci_95(extra_any, total)

    return {
        "n_products": total,
        "country_breakdown": {
            c: {"total": country_totals[c], "extra_detected": country_extra[c]}
            for c in sorted(country_totals)
        },
        "raw_off_tags_with_any_eu14": {
            "count": raw_any,
            "pct": round(100.0 * raw_any / total, 2),
            "ci95_pct": [round(100.0 * raw_lo, 2), round(100.0 * raw_hi, 2)],
        },
        "prototype_with_any_eu14": {
            "count": proto_any,
            "pct": round(100.0 * proto_any / total, 2),
            "ci95_pct": [round(100.0 * proto_lo, 2), round(100.0 * proto_hi, 2)],
        },
        "products_with_extra_allergen_beyond_raw_tags": {
            "count": extra_any,
            "pct": round(100.0 * extra_any / total, 2),
            "ci95_pct": [round(100.0 * extra_lo, 2), round(100.0 * extra_hi, 2)],
        },
        "total_extra_allergen_instances": sum(extra_class_counts.values()),
        "local_evaluation_latency_ms": {
            "median": round(statistics.median(local_latencies_ms), 3),
            "iqr": round(percentile(local_latencies_ms, 75) - percentile(local_latencies_ms, 25), 3),
            "p95": round(percentile(local_latencies_ms, 95), 3),
            "max": round(max(local_latencies_ms), 3),
        },
    }


def run_barcode_stress_test(rows: list[dict], results_dir: Path) -> dict:
    # Select first 20 valid GS1 EAN-13 barcodes from our real Open Food Facts catalog
    ean13_codes = [
        r["barcode"]
        for r in rows
        if len(r["barcode"]) == 13 and is_valid_ean_checksum(r["barcode"])
    ][:20]

    conditions = ["clean", "rotated_12deg", "low_contrast", "gaussian_blur", "downscaled_50pct"]
    summary_rows: list[dict] = []
    total_tests = 0
    total_exact_matches = 0
    all_decode_ms: list[float] = []

    for cond in conditions:
        exact_matches = 0
        enhanced_rescues = 0
        cond_ms: list[float] = []

        for code in ean13_codes:
            base_img = render_ean13(code)
            test_img = degrade_image(base_img, cond)
            t0 = time.perf_counter()
            decoded = decode_barcodes_from_image(test_img)
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            cond_ms.append(elapsed_ms)
            all_decode_ms.append(elapsed_ms)
            total_tests += 1

            if decoded and decoded[0].code == code:
                exact_matches += 1
                total_exact_matches += 1
                if decoded[0].pass_used == "enhanced_grayscale":
                    enhanced_rescues += 1

        n = len(ean13_codes)
        lo, hi = wilson_ci_95(exact_matches, n)
        summary_rows.append({
            "condition": cond,
            "n_images": n,
            "exact_decoded": exact_matches,
            "success_rate_pct": round(100.0 * exact_matches / n, 1),
            "ci95_low_pct": round(100.0 * lo, 1),
            "ci95_high_pct": round(100.0 * hi, 1),
            "enhanced_grayscale_rescues": enhanced_rescues,
            "median_decode_ms": round(statistics.median(cond_ms), 2),
            "p95_decode_ms": round(percentile(cond_ms, 95), 2),
        })

    out_csv = results_dir / "barcode_decoding_benchmark.csv"
    with out_csv.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(summary_rows[0].keys()))
        writer.writeheader()
        writer.writerows(summary_rows)

    overall_lo, overall_hi = wilson_ci_95(total_exact_matches, total_tests)
    return {
        "n_barcodes_tested": len(ean13_codes),
        "n_conditions": len(conditions),
        "n_total_images": total_tests,
        "overall_exact_decoded": total_exact_matches,
        "overall_success_rate_pct": round(100.0 * total_exact_matches / total_tests, 2),
        "overall_ci95_pct": [round(100.0 * overall_lo, 2), round(100.0 * overall_hi, 2)],
        "median_decode_ms": round(statistics.median(all_decode_ms), 2),
        "p95_decode_ms": round(percentile(all_decode_ms, 95), 2),
        "by_condition": summary_rows,
    }


def run_live_api_latency(rows: list[dict], n_calls: int = 10) -> dict:
    client = OpenFoodFactsClient()
    sample_codes = [r["barcode"] for r in rows[:n_calls]]
    latencies_ms: list[float] = []
    live_hits = 0
    cache_fallbacks = 0

    for idx, code in enumerate(sample_codes):
        if idx > 0:
            time.sleep(0.5)
        t0 = time.perf_counter()
        record = client.lookup_product(code, prefer_cache=False)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        if record is not None:
            if record.retrieval_source == "open_food_facts_api_v2":
                live_hits += 1
                latencies_ms.append(elapsed_ms)
            else:
                cache_fallbacks += 1

    if not latencies_ms:
        return {"n_attempted": n_calls, "live_hits": 0, "cache_fallbacks": cache_fallbacks}

    return {
        "n_attempted": n_calls,
        "live_hits": live_hits,
        "cache_fallbacks": cache_fallbacks,
        "median_ms": round(statistics.median(latencies_ms), 1),
        "iqr_ms": round(percentile(latencies_ms, 75) - percentile(latencies_ms, 25), 1),
        "p95_ms": round(percentile(latencies_ms, 95), 1),
        "min_ms": round(min(latencies_ms), 1),
        "max_ms": round(max(latencies_ms), 1),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Execute empirical verification suite.")
    parser.add_argument("--live-api", action="store_true", help="Also benchmark 10 live Open Food Facts API v2 calls.")
    args = parser.parse_args()

    data_csv = ROOT / "data" / "off_eu_sample.csv"
    results_dir = ROOT / "results"
    results_dir.mkdir(exist_ok=True)

    rows = list(csv.DictReader(data_csv.open(encoding="utf-8")))
    dataset_metrics = run_dataset_audit(rows, results_dir)
    barcode_metrics = run_barcode_stress_test(rows, results_dir)
    live_api_metrics = run_live_api_latency(rows, n_calls=10) if args.live_api else {"skipped": True}

    summary = {
        "verification_date": date.today().isoformat(),
        "dataset_audit": dataset_metrics,
        "barcode_decoding_benchmark": barcode_metrics,
        "live_api_latency": live_api_metrics,
    }
    summary_path = results_dir / "verification_summary.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
