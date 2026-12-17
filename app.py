"""Streamlit web interface for the EU-14 Food Allergen Barcode Checker."""

from __future__ import annotations

import html
import re
import time
from io import BytesIO

import streamlit as st
from PIL import Image

from src.allergen_checker import VerificationResult, evaluate_product, find_safe_alternatives
from src.barcode_decoder import decode_barcodes_from_image
from src.eu14_lexicon import EU14_LABELS
from src.off_client import OpenFoodFactsClient, ProductRecord, clean_barcode, is_valid_ean_checksum

st.set_page_config(
    page_title="EU-14 Food Allergen Barcode Checker",
    page_icon="🔍",
    layout="wide",
)

# Quick demo barcodes from the real cached Open Food Facts sample (including UK & Latvia items)
FEATURED_DEMO_BARCODES: list[tuple[str, str]] = [
    ("5060337221085", "Kefir Drink Original (UK — missing raw milk tag)"),
    ("20255428", "Tapioca & Prawn Crackers (Latvia — missing raw crustacean tag)"),
    ("5410041435702", "TUC Original Crackers (missing raw sulphites tag)"),
    ("8410076801180", "Crunchy Oats & Honey (missing raw gluten tag)"),
    ("20466190", "Alaska Pollok Fillets (Latvia — missing raw fish tag)"),
    ("5411188119098", "Alpro Soy & Coconut (tests dairy-free false-positive guard)"),
]


@st.cache_resource
def get_off_client() -> OpenFoodFactsClient:
    return OpenFoodFactsClient()


def highlight_triggers(ingredients_text: str, confirmed_allergens: dict[str, list[str]]) -> str:
    """Return safe HTML highlighting detected allergen trigger terms inside the ingredient string."""
    escaped = html.escape(ingredients_text)
    terms: list[str] = []
    for triggers in confirmed_allergens.values():
        for trig in triggers:
            if trig and not trig.startswith("declared in "):
                terms.append(trig)
    if not terms:
        return escaped

    unique_terms = sorted(set(terms), key=len, reverse=True)
    pattern = re.compile(
        r"(?<![A-Za-z0-9])(" + "|".join(re.escape(t) for t in unique_terms) + r")(?![A-Za-z0-9])",
        flags=re.IGNORECASE,
    )
    return pattern.sub(
        r'<mark style="background-color:#FFE3A3;padding:1px 4px;border-radius:3px;"><b>\1</b></mark>',
        escaped,
    )


def render_verdict_card(product: ProductRecord, result: VerificationResult, elapsed_ms: float) -> None:
    """Display the traffic-light verdict, allergen breakdown, highlighted ingredients, and alternatives."""
    if result.verdict == "UNSAFE":
        st.error(f"**UNSAFE FOR YOUR PROFILE** — {result.summary}")
    elif result.verdict == "CAUTION":
        st.warning(f"**CAUTION** — {result.summary}")
    else:
        st.success(f"**SAFE FOR YOUR PROFILE** — {result.summary}")

    col_meta, col_stats = st.columns([2, 1])
    with col_meta:
        st.subheader(product.product_name)
        brand_label = product.brands if product.brands and product.brands != "NA" else "Not specified"
        st.caption(
            f"Barcode: `{product.barcode}` | Brand: {brand_label} | "
            f"Source: `{product.retrieval_source}` | Checked in {elapsed_ms:.1f} ms"
        )
        if product.categories and product.categories != "NA":
            st.caption(f"Categories: {product.categories[:140]}")
        st.markdown(f"[View record on Open Food Facts]({product.source_url})")
    with col_stats:
        m1, m2 = st.columns(2)
        m1.metric("EU-14 Found", len(result.confirmed_allergens))
        m2.metric("Extra vs Raw Tags", len(result.extra_detected_beyond_tags))

    st.divider()

    col_left, col_right = st.columns(2)
    with col_left:
        st.markdown("#### Detected EU-14 Allergens")
        if result.confirmed_allergens:
            for key, triggers in sorted(result.confirmed_allergens.items()):
                label = EU14_LABELS.get(key, key)
                is_personal = key in result.personal_allergen_hits
                is_extra = key in result.extra_detected_beyond_tags
                badges = []
                if is_personal:
                    badges.append("**[PERSONAL ALERT]**")
                if is_extra:
                    badges.append("`caught beyond raw OFF tags`")
                badge_str = " ".join(badges)
                st.markdown(f"- **{label}** {badge_str} — triggers: `{', '.join(triggers)}`")
        else:
            st.info("No EU-14 allergens detected in the retrieved ingredient text or tags.")

    with col_right:
        st.markdown("#### Cross-Contact Traces & Dietary Checks")
        if result.trace_allergens:
            trace_names = [EU14_LABELS.get(k, k) for k in result.trace_allergens]
            st.warning("May contain traces of: " + ", ".join(trace_names))
        else:
            st.caption("No cross-contact trace warnings declared in Open Food Facts.")

        if result.dietary_conflicts:
            for conflict in result.dietary_conflicts:
                st.error(f"Dietary conflict: {conflict}")
        else:
            st.caption("No dietary conflicts detected for selected preferences.")

    st.markdown("#### Ingredient List (Triggers Highlighted)")
    if product.ingredients_text:
        highlighted_html = highlight_triggers(product.ingredients_text, result.confirmed_allergens)
        st.markdown(
            f'<div style="background:#F7F9F8;border:1px solid #DCE3E0;padding:12px;border-radius:6px;line-height:1.6;">'
            f"{highlighted_html}</div>",
            unsafe_allow_html=True,
        )
    else:
        st.warning("Ingredient text is not available for this barcode in Open Food Facts.")

    with st.expander("Raw Open Food Facts Tags vs Prototype Verification"):
        raw_labels = [EU14_LABELS.get(k, k) for k in result.raw_tag_allergens] or ["None"]
        extra_labels = [EU14_LABELS.get(k, k) for k in result.extra_detected_beyond_tags] or ["None"]
        st.write("**Raw `allergens_tags` mapped to EU-14:**", ", ".join(raw_labels))
        st.write("**Additional EU-14 allergens detected from ingredient text:**", ", ".join(extra_labels))


def main() -> None:
    client = get_off_client()

    st.title("EU-14 Food Allergen Barcode Checker")
    st.write(
        "Free, registration-free browser prototype for checking packaged grocery barcodes against "
        "the **14 mandatory European Union food allergens** (Regulation (EU) No 1169/2011, Annex II) "
        "and common hidden ingredient derivatives."
    )

    # Sidebar: Personal Allergy & Dietary Profile
    with st.sidebar:
        st.header("Personal Safety Profile")
        st.caption("Select allergens and dietary rules to personalize the verdict.")

        allergen_options = list(EU14_LABELS.keys())
        user_allergens = st.multiselect(
            "EU-14 Allergens to avoid",
            options=allergen_options,
            default=["milk", "gluten"],
            format_func=lambda k: EU14_LABELS[k],
        )

        dietary_preferences = st.multiselect(
            "Dietary preferences",
            options=["Vegetarian", "Vegan", "Lactose-Free", "Gluten-Free"],
            default=[],
        )

        prefer_cache = st.toggle(
            "Use local EU catalog cache first (instant offline mode)",
            value=False,
            help="When enabled, checks the cached 324-product European Open Food Facts snapshot before calling the live API.",
        )

        st.divider()
        st.caption(
            "**Data source:** Open Food Facts API v2 (ODbL). "
            "**Disclaimer:** Informational aid only; always verify the physical product label."
        )

    # Main input tabs: Camera Scan | Upload Barcode Photo | Manual / Demo Barcode
    tab_manual, tab_upload, tab_camera = st.tabs(
        ["Enter Barcode / Demo Products", "Upload Barcode Photo", "Scan with Camera"]
    )

    selected_barcode: str | None = None

    with tab_manual:
        c1, c2 = st.columns([2, 1])
        with c1:
            manual_code = st.text_input(
                "Enter EAN-13 / EAN-8 / UPC barcode",
                placeholder="e.g., 5060337221085 or 20255428",
            )
        with c2:
            st.write("")
            st.write("")
            manual_submit = st.button("Check Barcode", type="primary", use_container_width=True)

        if manual_submit and manual_code.strip():
            selected_barcode = clean_barcode(manual_code)

        st.markdown("**Or test instantly with cached real European & Latvian products:**")
        demo_map = {label: code for code, label in FEATURED_DEMO_BARCODES}
        for code, label in client.list_cached_barcodes(limit=25):
            if code not in demo_map.values():
                demo_map[f"{label} [{code}]"] = code

        chosen_demo = st.selectbox("Select a cached sample product", options=list(demo_map.keys()))
        if st.button("Load Selected Sample Product"):
            selected_barcode = demo_map[chosen_demo]

    with tab_upload:
        uploaded = st.file_uploader(
            "Upload a barcode image (PNG, JPG, JPEG, WEBP)",
            type=["png", "jpg", "jpeg", "webp"],
        )
        if uploaded is not None:
            img = Image.open(BytesIO(uploaded.getvalue()))
            st.image(img, caption="Uploaded barcode image", width=320)
            try:
                decoded = decode_barcodes_from_image(img)
            except RuntimeError as exc:
                st.error(str(exc))
                decoded = []

            if decoded:
                best = decoded[0]
                st.success(
                    f"Decoded barcode `{best.code}` ({best.format_name}, pass: `{best.pass_used}`)"
                )
                selected_barcode = clean_barcode(best.code)
            else:
                st.error("No barcode detected in the uploaded image. Try a sharper photo or manual entry.")

    with tab_camera:
        cam_photo = st.camera_input("Take a photo of a grocery product barcode")
        if cam_photo is not None:
            img = Image.open(BytesIO(cam_photo.getvalue()))
            try:
                decoded = decode_barcodes_from_image(img)
            except RuntimeError as exc:
                st.error(str(exc))
                decoded = []

            if decoded:
                best = decoded[0]
                st.success(
                    f"Decoded barcode `{best.code}` ({best.format_name}, pass: `{best.pass_used}`)"
                )
                selected_barcode = clean_barcode(best.code)
            else:
                st.error("Could not decode a barcode from the camera frame. Hold the barcode closer and retry.")

    # Persist last checked barcode in session state so sidebar profile changes re-evaluate immediately
    if selected_barcode:
        st.session_state["active_barcode"] = selected_barcode

    active_barcode = st.session_state.get("active_barcode")
    if active_barcode:
        if not is_valid_ean_checksum(active_barcode):
            st.info(
                f"Note: `{active_barcode}` did not match a standard GS1 EAN/UPC check digit; attempting lookup anyway."
            )

        t0 = time.perf_counter()
        with st.spinner(f"Looking up barcode {active_barcode}..."):
            product = client.lookup_product(active_barcode, prefer_cache=prefer_cache)
        if product is None:
            st.error(
                f"Product `{active_barcode}` was not found in Open Food Facts or the local cache. "
                "Please check the barcode digits or try another product."
            )
            return

        result = evaluate_product(
            ingredients_text=product.ingredients_text,
            allergens_tags=product.allergens_tags,
            traces_tags=product.traces_tags,
            user_allergens=user_allergens,
            dietary_preferences=dietary_preferences,
        )
        elapsed_ms = (time.perf_counter() - t0) * 1000.0

        render_verdict_card(product, result, elapsed_ms)

        # Safer same-category alternatives from local catalog when product is UNSAFE or CAUTION
        if result.verdict in ("UNSAFE", "CAUTION"):
            alternatives = find_safe_alternatives(
                catalog=client._cache,
                current_barcode=product.barcode,
                current_categories=product.categories,
                user_allergens=user_allergens,
                dietary_preferences=dietary_preferences,
                limit=3,
            )
            if alternatives:
                st.markdown("#### Safer Alternatives from Cached European Catalog")
                for alt in alternatives:
                    st.markdown(
                        f"- **{alt['product_name']}** ({alt.get('brands', 'NA')}) — "
                        f"barcode `{alt['barcode']}` ([Open Food Facts]({alt.get('source_url', '')}))"
                    )


if __name__ == "__main__":
    main()
