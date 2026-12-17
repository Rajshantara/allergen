"""Core EU-14 food allergen and dietary verification engine."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from src.eu14_lexicon import (
    EU14_LABELS,
    EU14_TERMS,
    FALSE_POSITIVE_PHRASES,
    NON_VEGAN_EXTRA_TERMS,
    NON_VEGETARIAN_TERMS,
    OFF_TAG_TO_EU14,
)

MAY_CONTAIN_SPLIT_RE = re.compile(
    r"\b(?:(?:may|can)\s+(?:also\s+)?contain(?:\s+traces\s+of)?|"
    r"produced\s+in\s+a\s+factory\s+that\s+handles|"
    r"packed\s+in\s+a\s+facility\s+that\s+handles|"
    r"the\s+factory\s+produces\s+products\s+that\s+contain|"
    r"traces\s+of|kann\s+spuren\s+von|peut\s+contenir)\b",
    flags=re.IGNORECASE,
)


def _compile_word_pattern(term: str) -> re.Pattern[str]:
    escaped = re.escape(term.lower())
    return re.compile(rf"(?<![a-z0-9]){escaped}(?![a-z0-9])", flags=re.IGNORECASE)


def normalize_text(text: str) -> str:
    """Lowercase and normalize punctuation/underscores commonly present in Open Food Facts strings."""
    cleaned = text.replace("_", " ").replace("*", " ")
    return " ".join(cleaned.lower().split())


def split_ingredients_and_traces(ingredients_text: str) -> tuple[str, str]:
    """Separate main ingredient declarations from trailing 'may contain' / cross-contact statements."""
    normalized = normalize_text(ingredients_text)
    match = MAY_CONTAIN_SPLIT_RE.search(normalized)
    if not match:
        return normalized, ""
    return normalized[: match.start()].strip(), normalized[match.start() :].strip()


def extract_eu14_from_off_tags(tags: list[str]) -> set[str]:
    """Map raw Open Food Facts allergen or trace tags into canonical EU-14 allergen keys."""
    found: set[str] = set()
    for raw_tag in tags or []:
        tag = raw_tag.strip().lower()
        if tag in OFF_TAG_TO_EU14:
            found.add(OFF_TAG_TO_EU14[tag])
        else:
            # Handle occasional language-prefixed tags like 'fr:lait' or 'en:wheat-gluten'
            bare = tag.split(":", 1)[-1]
            if bare in EU14_LABELS:
                found.add(bare)
    return found


def detect_allergens_in_text(text: str) -> dict[str, list[str]]:
    """Detect EU-14 allergens and exact matched trigger phrases in ingredient text with false-positive guards."""
    if not text or not text.strip():
        return {}

    base_text = normalize_text(text)
    detections: dict[str, list[str]] = {}

    for allergen, terms in EU14_TERMS.items():
        masked_text = base_text
        for fp_phrase in FALSE_POSITIVE_PHRASES.get(allergen, []):
            fp_pat = _compile_word_pattern(fp_phrase)
            masked_text = fp_pat.sub(" ", masked_text)

        matched_terms: list[str] = []
        # Match longer multi-word terms first to give clearer trigger explanations
        for term in sorted(terms, key=len, reverse=True):
            if _compile_word_pattern(term).search(masked_text):
                if not any(term in existing for existing in matched_terms):
                    matched_terms.append(term)

        if matched_terms:
            detections[allergen] = matched_terms

    return detections


@dataclass
class VerificationResult:
    """Structured allergen and dietary evaluation output for a single product."""

    verdict: str  # "SAFE", "CAUTION", or "UNSAFE"
    summary: str
    confirmed_allergens: dict[str, list[str]] = field(default_factory=dict)
    raw_tag_allergens: list[str] = field(default_factory=list)
    extra_detected_beyond_tags: list[str] = field(default_factory=list)
    trace_allergens: list[str] = field(default_factory=list)
    personal_allergen_hits: list[str] = field(default_factory=list)
    personal_trace_hits: list[str] = field(default_factory=list)
    dietary_conflicts: list[str] = field(default_factory=list)
    missing_ingredients_warning: bool = False


def evaluate_product(
    ingredients_text: str,
    allergens_tags: list[str] | None = None,
    traces_tags: list[str] | None = None,
    user_allergens: list[str] | None = None,
    dietary_preferences: list[str] | None = None,
) -> VerificationResult:
    """Run full EU-14 allergen, hidden-derivative, trace, and dietary verification for one product."""
    allergens_tags = allergens_tags or []
    traces_tags = traces_tags or []
    selected_allergens = set(user_allergens or [])
    selected_diets = set(dietary_preferences or [])

    main_text, inline_trace_text = split_ingredients_and_traces(ingredients_text or "")
    missing_ingredients = len(main_text.strip()) < 3

    # 1. Raw structured tags from Open Food Facts
    tag_allergens = extract_eu14_from_off_tags(allergens_tags)

    # 2. Text-based EU-14 + hidden-derivative detection on main ingredients
    text_detections = detect_allergens_in_text(main_text)

    # Combine confirmed allergens (text trigger explanations + any structured tags)
    confirmed: dict[str, list[str]] = {k: list(v) for k, v in text_detections.items()}
    for tag_key in sorted(tag_allergens):
        if tag_key not in confirmed:
            confirmed[tag_key] = ["declared in Open Food Facts allergen tag"]

    extra_beyond_tags = sorted(set(text_detections.keys()) - tag_allergens)

    # 3. Cross-contact trace warnings (structured traces_tags + inline 'may contain')
    trace_set = extract_eu14_from_off_tags(traces_tags)
    if inline_trace_text:
        trace_set |= set(detect_allergens_in_text(inline_trace_text).keys())
    # Exclude allergens already confirmed as direct ingredients
    trace_only = sorted(trace_set - set(confirmed.keys()))

    # 4. Dietary checks (Vegetarian, Vegan, Lactose-Free, Gluten-Free)
    dietary_conflicts: list[str] = []
    if "Vegetarian" in selected_diets or "Vegan" in selected_diets:
        non_veg_hits = [
            term for term in NON_VEGETARIAN_TERMS if _compile_word_pattern(term).search(main_text)
        ]
        if any(a in confirmed for a in ("fish", "crustaceans", "molluscs")) or non_veg_hits:
            if "Vegetarian" in selected_diets:
                dietary_conflicts.append("Vegetarian (contains meat, fish, seafood, or animal-derived ingredient)")
            if "Vegan" in selected_diets:
                dietary_conflicts.append("Vegan (contains animal-derived ingredient)")

    if "Vegan" in selected_diets:
        extra_non_vegan = [
            term for term in NON_VEGAN_EXTRA_TERMS if _compile_word_pattern(term).search(main_text)
        ]
        if ("milk" in confirmed or "eggs" in confirmed or extra_non_vegan) and not any(
            c.startswith("Vegan") for c in dietary_conflicts
        ):
            dietary_conflicts.append("Vegan (contains milk, eggs, or bee-derived ingredient)")

    if "Lactose-Free" in selected_diets and "milk" in confirmed:
        dietary_conflicts.append("Lactose-Free (contains milk or dairy derivative)")

    if "Gluten-Free" in selected_diets and "gluten" in confirmed:
        dietary_conflicts.append("Gluten-Free (contains gluten-containing cereal)")

    # 5. Personal allergen matches and traffic-light verdict
    personal_hits = sorted(a for a in confirmed if a in selected_allergens)
    personal_traces = sorted(a for a in trace_only if a in selected_allergens)

    if personal_hits or dietary_conflicts:
        verdict = "UNSAFE"
        reasons = []
        if personal_hits:
            names = ", ".join(EU14_LABELS[a] for a in personal_hits)
            reasons.append(f"Detected personal allergen(s): {names}.")
        if dietary_conflicts:
            reasons.append(f"Dietary conflict(s): {'; '.join(dietary_conflicts)}.")
        summary = " ".join(reasons)
    elif missing_ingredients or personal_traces:
        verdict = "CAUTION"
        reasons = []
        if personal_traces:
            names = ", ".join(EU14_LABELS[a] for a in personal_traces)
            reasons.append(f"Cross-contact trace warning for: {names}.")
        if missing_ingredients:
            reasons.append("Ingredient text is missing in the database; check the physical label.")
        summary = " ".join(reasons)
    else:
        verdict = "SAFE"
        if selected_allergens or selected_diets:
            summary = "No selected allergens or dietary conflicts detected in the retrieved ingredient list."
        elif confirmed:
            summary = f"Detected {len(confirmed)} EU-14 allergen(s) in product ingredients (no personal restrictions selected)."
        else:
            summary = "No EU-14 allergens detected in the retrieved ingredient list."

    return VerificationResult(
        verdict=verdict,
        summary=summary,
        confirmed_allergens=confirmed,
        raw_tag_allergens=sorted(tag_allergens),
        extra_detected_beyond_tags=extra_beyond_tags,
        trace_allergens=trace_only,
        personal_allergen_hits=personal_hits,
        personal_trace_hits=personal_traces,
        dietary_conflicts=dietary_conflicts,
        missing_ingredients_warning=missing_ingredients,
    )


def find_safe_alternatives(
    catalog: dict[str, dict],
    current_barcode: str,
    current_categories: str,
    user_allergens: list[str] | None = None,
    dietary_preferences: list[str] | None = None,
    limit: int = 3,
) -> list[dict]:
    """Suggest up to `limit` SAFE products from the local European catalog matching category overlap."""
    target_tokens = {
        tok.strip().lower()
        for tok in (current_categories or "").split(",")
        if len(tok.strip()) >= 4
    }
    scored: list[tuple[int, dict]] = []
    for code, entry in catalog.items():
        if code == current_barcode:
            continue
        ing = entry.get("ingredients_text", "")
        if len(ing.strip()) < 12:
            continue
        res = evaluate_product(
            ingredients_text=ing,
            allergens_tags=entry.get("allergens_tags", []),
            traces_tags=entry.get("traces_tags", []),
            user_allergens=user_allergens,
            dietary_preferences=dietary_preferences,
        )
        if res.verdict != "SAFE":
            continue
        cand_tokens = {
            tok.strip().lower()
            for tok in str(entry.get("categories", "")).split(",")
            if len(tok.strip()) >= 4
        }
        overlap = len(target_tokens & cand_tokens)
        if overlap > 0:
            scored.append((overlap, entry))

    scored.sort(key=lambda pair: (-pair[0], pair[1].get("product_name", "")))
    return [entry for _, entry in scored[:limit]]

