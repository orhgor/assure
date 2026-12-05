"""Public-copy gates that still apply after the Oct 30 style restore."""

from __future__ import annotations

import json
import re
import sys
from html import unescape
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "marketing"))
from cache_versions import LANDING_CSS  # noqa: E402

DIST = ROOT / "dist"

PAGES = {
    "/": DIST / "index.html",
    "/about": DIST / "about" / "index.html",
    "/architecture": DIST / "architecture" / "index.html",
    "/trust": DIST / "trust" / "index.html",
    "/privacy": DIST / "privacy" / "index.html",
    "/terms": DIST / "terms" / "index.html",
    "/solutions": DIST / "solutions" / "index.html",
    "/contact-us": DIST / "contact-us" / "index.html",
}

BANNED = re.compile(
    r"on this machine|on this computer|stays on your computer|keys never leave your machine|"
    r"filter, not a guarantee|No contradiction survives|Z3 SMT ENGINE|v4\.12|JDF v2|"
    r"PEM engine|openrouter|The Deterministic Truth Engine|Paste a paragraph on the landing page|"
    r"Solo High-Stakes Creators|Journalists & Fact-Checkers|#0F5C4D",
    re.I,
)
LEAKS = ("substrate_vault", "jdf_revisions", "user_activity_log", "audit_log", "groundrails", "start_char", "end_char", "node_id")


def _pages():
    missing = [str(p) for p in PAGES.values() if not p.is_file()]
    if missing:
        pytest.skip("marketing dist is not built: " + ", ".join(missing))
    return {name: path.read_text(encoding="utf-8") for name, path in PAGES.items()}


def test_banned_strings_absent():
    for name, html in _pages().items():
        match = BANNED.search(html)
        assert match is None, (name, match.group(0) if match else "")


def test_no_table_leaks_or_confirm():
    for name, html in _pages().items():
        for leak in LEAKS:
            assert leak not in html, (name, leak)
        assert "[CONFIRM]" not in html, name








def _visible(html: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", unescape(html))).strip()






def test_v3_security_trust_faq():
    for rel in ["trust/index.html", "index.html"]:
        p = DIST / rel
        if not p.is_file():
            pytest.skip("marketing dist is not built: " + rel)
        raw = p.read_text(encoding="utf-8")
        for token in ("trust-metrics-bar-inline", "trust-metrics-bar", "trust-metric-value-inline",
                      "metric-value", "0 Bytes", "Z3-Verified", "100%</div>",
                      "Page-and-line citation traceability", "External data egress"):
            assert token not in raw, (rel, token)
def test_v3_vertical_pages():
    pages = {
        "use-cases/insurance/index.html": ("Insurance claims review", "Insurance claims review"),
        "use-cases/bonus-reconciliation/index.html": ("Bonus and rebate reconciliation", "Bonus and rebate reconciliation"),
        "use-cases/government/index.html": ("Government document checks", "Government document checks"),
    }
    for rel, tokens in pages.items():
        p = DIST / rel
        if not p.is_file():
            pytest.skip("marketing dist is not built: " + rel)
        html = p.read_text(encoding="utf-8")
        assert f"landing.css?v={LANDING_CSS}" in html, rel
        t = _visible(html)
        for token in tokens:
            assert token in t, (rel, token)


def _og_png_dimensions(path: Path) -> tuple[int, int]:
    """Width/height from the PNG IHDR chunk (no Pillow dependency)."""
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", f"{path} is not a PNG file"
    return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")


def test_og_image_is_1200x630_everywhere():
    """The OG image must exist and be exactly 1200x630 — source and dist copy."""
    # Check legacy image still exists
    src_legacy = ROOT / "marketing" / "static" / "og-image.png"
    assert src_legacy.is_file(), "og-image.png is missing from marketing/static"
    width, height = _og_png_dimensions(src_legacy)
    assert (width, height) == (1200, 630), (
        f"og-image.png is {width}x{height}; link previews need exactly 1200x630"
    )
    dist_legacy = DIST / "static" / "og-image.png"
    if dist_legacy.is_file():
        assert dist_legacy.read_bytes() == src_legacy.read_bytes(), (
            "dist/static/og-image.png differs from marketing/static/og-image.png"
        )

    # Check 8 new locale-specific images
    LOCALES = ("en", "es", "zh", "fr", "de", "ja", "tr", "ar")
    for locale in LOCALES:
        src = ROOT / "marketing" / "static" / "og" / f"og-{locale}-v2.png"
        assert src.is_file(), f"og-{locale}-v2.png is missing from marketing/static/og"
        width, height = _og_png_dimensions(src)
        assert (width, height) == (1200, 630), (
            f"og-{locale}-v2.png is {width}x{height}; link previews need exactly 1200x630"
        )
        assert src.stat().st_size < 300_000, (
            f"og-{locale}-v2.png is {src.stat().st_size} bytes; must be under 300 KB"
        )
        dist_img = DIST / "static" / "og" / f"og-{locale}-v2.png"
        if dist_img.is_file():
            assert dist_img.read_bytes() == src.read_bytes(), (
                f"dist/static/og/og-{locale}-v2.png differs from marketing/static/og/og-{locale}-v2.png"
            )


_LDJSON_RE = re.compile(
    r'<script type="application/ld\+json">(.*?)</script>',
    re.DOTALL,
)
_HOME_LOCALES = ("en", "es", "zh", "fr", "de", "ja", "tr", "ar")


def _home_pages() -> dict[str, str]:
    pages = {
        locale: (DIST / "index.html" if locale == "en" else DIST / locale / "index.html")
        for locale in _HOME_LOCALES
    }
    missing = [str(path) for path in pages.values() if not path.is_file()]
    if missing:
        pytest.skip("marketing dist is not built: " + ", ".join(missing))
    return {locale: path.read_text(encoding="utf-8") for locale, path in pages.items()}


def _json_ld_blocks(html: str) -> list[dict]:
    return [json.loads(unescape(raw.strip())) for raw in _LDJSON_RE.findall(html)]


def test_software_application_schema_has_category_and_operating_system():
    """Google Rich Results requires two of offers, aggregateRating, applicationCategory, operatingSystem."""
    for locale, html in _home_pages().items():
        blocks = _json_ld_blocks(html)
        apps = [block for block in blocks if block.get("@type") == "SoftwareApplication"]
        assert len(apps) == 1, (locale, [block.get("@type") for block in blocks])
        app = apps[0]
        assert app.get("applicationCategory") == "BusinessApplication", locale
        assert app.get("operatingSystem") == "Web", locale
        assert "offers" not in app, locale
        assert "aggregateRating" not in app, locale

STEPS = ["Upload the document package", "Read and cross-check",
         "Check and draft", "A person decides"]

# WP3: /architecture/ shows the component-named pipeline (7 steps) instead of
# the de-branded four-step flow used on the marketing pages.
ARCH_STEPS = ["Upload the document package", "ParSure reads every page",
              "DraftSure writes the draft", "CrossSure and Z3 check the figures",
              "Red-Hat review", "A person decides", "The decision is recorded"]
EN_COPY_PAGES = ["index.html", "about/index.html", "architecture/index.html", "solutions/index.html",
                 "pricing/index.html", "trust/index.html", "contact-us/index.html",
                 "use-cases/index.html", "use-cases/insurance/index.html", "use-cases/government/index.html"]


def _dist_text(rel: str) -> tuple[str, str]:
    p = DIST / rel
    if not p.is_file():
        pytest.skip("marketing dist is not built: " + rel)
    html = p.read_text(encoding="utf-8")
    return html, _visible(re.sub(r"<script\b.*?</script>", " ", html, flags=re.S))


def test_home_copy_matches_the_code():
    html, t = _dist_text("index.html")
    for token in ("Do the figures across your files contradict each other? Check.", "See a sample check", "Request a proof of concept", "What sets AssureProof apart from other document and AI tools?",
                  "Illustrative example, simulated data, not a customer result",
                  "For finance, claims, procurement and public sector teams"):
        assert token in t, token
    assert '<meta property="og:image" content="https://assureproof.com/static/og/og-en-v2.png">' in html


def test_four_steps_in_order_on_core_pages():
    for rel in ["index.html", "solutions/index.html"]:
        _, t = _dist_text(rel)
        at = t.find(STEPS[0])
        assert at >= 0, (rel, STEPS[0])
        for step in STEPS[1:]:
            nxt = t.find(step, at)
            assert nxt > at, (rel, "step missing or out of order: " + step)
            at = nxt


def test_architecture_pipeline_in_order():
    html, t = _dist_text("architecture/index.html")
    at = t.find(ARCH_STEPS[0])
    assert at >= 0, ARCH_STEPS[0]
    for step in ARCH_STEPS[1:]:
        nxt = t.find(step, at)
        assert nxt > at, ("architecture", "pipeline step missing or out of order: " + step)
        at = nxt
    for token in ("Glossary", "Integrations and capabilities", "Product limits"):
        assert token in t, token
    assert 'href="/trust/"' in html


def test_hero_ctas_point_to_evidence_and_poc():
    """The hero primary button opens /poc/. The sample-check link opens /evidence/."""
    html, visible = _dist_text("index.html")
    assert 'href="/poc/" class="btn-primary"' in html
    assert 'href="/evidence/" class="hero-sample-link"' in html
    assert "See a sample check" in visible
    assert "Request a proof of concept" in visible
    assert "See the proof" not in visible
    assert 'href="/#how" class="btn-text"' not in html
    assert 'href="/#how" class="btn-primary"' not in html


def test_evidence_page_renders_worked_examples():
    html, t = _dist_text("evidence/index.html")
    for token in ("Evidence and method", "Worked examples",
                  "Invoice over contract cap", "Claim payout over sub-limit",
                  "Commission multiplier", "Results from proof-of-concept reports are available on request."):
        assert token in t, token
    assert 'href="/poc/"' in html or 'href="/contact-us/"' in html


def test_use_case_pages_link_to_architecture():
    for rel in ["use-cases/insurance/index.html", "use-cases/government/index.html",
                "use-cases/procurement/index.html", "use-cases/finance/index.html",
                "use-cases/bonus-reconciliation/index.html"]:
        html, t = _dist_text(rel)
        assert 'href="/architecture/"' in html, rel
        assert "How the check works, end to end" in t, rel


def test_no_export_lock_or_agent_claims():
    for rel in EN_COPY_PAGES:
        _, t = _dist_text(rel)
        low = t.lower()
        for bad in ("export locked", "export blocked", "export is flagged", "export flagged",
                    "or an agent", "optional adversarial", "stops export", "nothing is approved automatically"):
            assert bad not in low, (rel, bad)


def test_poc_page_has_no_dates_or_slots():
    html, t = _dist_text("poc/index.html")
    for token in ("Yes, proceed", "Work email", "Me and a colleague (add their role)",
                  "5–10 sample cases (up to 50 files)"):
        assert token in t, token
    for bad in ("Dec 10", "Dec 20", "slot", "5-day", "zero IT setup", "free", "Me + Title", "Trust & Privacy FAQ"):
        assert bad not in t, bad
    assert "<form" in html and "/contact-submit" in html
    iframes = re.findall(r"<iframe\b[^>]*>", html, flags=re.I)
    assert len(iframes) == 1, iframes
    assert "https://www.googletagmanager.com/ns.html?id=GTM-MFG9R9SV" in iframes[0]
    assert "form" not in iframes[0].lower(), "no third-party form iframes"


def test_locale_poc_pages_have_full_head():
    for locale in ("es", "zh", "fr", "de", "ja", "tr", "ar"):
        html, _ = _dist_text(f"{locale}/poc/index.html")
        assert html.count('hreflang="') >= 9, locale
        assert f'<html lang="{locale}"' in html, locale
def test_home_order_and_faq_schema():
    html, t = _dist_text("index.html")
    # Home FAQ block (and its FAQPage schema) was removed on 29 Nov.
    order = ["Do the figures across your files contradict each other? Check.",
             "How it works", "Read and cross-check", "Check and draft",
             "What a check looks like",
             "What sets AssureProof apart from other document and AI tools?",
             "Catch the mismatch before the money or the approval goes out.",
             "You choose where your documents and models run.",
             "Bring a real packet. See what doesn't match.", "Request a proof of concept"]
    at = 0
    for token in order:
        nxt = t.find(token, at)
        assert nxt >= at, token
        at = nxt
def test_home_icons_are_inline_svg():
    from pathlib import Path
    html = Path("dist/index.html").read_text()
    assert "data-icon=" not in html
    for cls in ("delta-icon", "use-case-icon use-case-icon--gov", "use-case-icon use-case-icon--ins"):
        i = html.find(f'class="{cls}"')
        assert i != -1, cls
        assert "<svg" in html[i:i + 300], cls


def test_locale_og_images_and_meta_tags():
    """Each locale home page and one non-home page must have its locale-specific OG image and meta tags."""
    LOCALES = ("en", "es", "zh", "fr", "de", "ja", "tr", "ar")
    LOCALE_TO_OG = {
        "en": "en_US",
        "es": "es_ES",
        "zh": "zh_CN",
        "fr": "fr_FR",
        "de": "de_DE",
        "ja": "ja_JP",
        "tr": "tr_TR",
        "ar": "ar_AE",
    }
    for locale in LOCALES:
        # Home page
        home_rel = "index.html" if locale == "en" else f"{locale}/index.html"
        html, _ = _dist_text(home_rel)
        expected_og_image = f'https://assureproof.com/static/og/og-{locale}-v2.png'
        assert f'<meta property="og:image" content="{expected_og_image}">' in html, f"{home_rel}: missing og:image"
        assert '<meta property="og:image:alt" content="' in html, f"{home_rel}: missing og:image:alt"
        assert '<meta property="og:image:type" content="image/png">' in html, f"{home_rel}: missing og:image:type"
        assert '<meta property="og:site_name" content="AssureProof">' in html, f"{home_rel}: missing og:site_name"
        assert f'<meta name="twitter:image" content="{expected_og_image}">' in html, f"{home_rel}: missing twitter:image"
        assert f'<meta property="og:locale" content="{LOCALE_TO_OG[locale]}">' in html, f"{home_rel}: missing og:locale"
        # Non-home page (faq)
        faq_rel = "faq/index.html" if locale == "en" else f"{locale}/faq/index.html"
        html, _ = _dist_text(faq_rel)
        assert f'<meta property="og:image" content="{expected_og_image}">' in html, f"{faq_rel}: missing og:image"
        assert '<meta property="og:image:alt" content="' in html, f"{faq_rel}: missing og:image:alt"
        assert '<meta property="og:image:type" content="image/png">' in html, f"{faq_rel}: missing og:image:type"
        assert '<meta property="og:site_name" content="AssureProof">' in html, f"{faq_rel}: missing og:site_name"
        assert f'<meta name="twitter:image" content="{expected_og_image}">' in html, f"{faq_rel}: missing twitter:image"
        assert f'<meta property="og:locale" content="{LOCALE_TO_OG[locale]}">' in html, f"{faq_rel}: missing og:locale"
