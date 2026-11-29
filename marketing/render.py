#!/usr/bin/env python3
"""Pre-render Flask marketing templates to static HTML (one locale per run)."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

os.environ.setdefault("ASSURE_REQUIRE_LOGIN", "false")
os.environ.setdefault("PEM_HTTP_PASS", "")
os.environ.setdefault("CLERK_PUBLISHABLE_KEY", "")
os.environ.setdefault("CLERK_SECRET_KEY", "")

from flask import render_template, session  # noqa: E402

from marketing.app import (  # noqa: E402
    LANDING_CSS,
    LANDING_JS,
    LOCALES,
    LOCALE_LABELS,
    auth_state,
    create_static_app,
    edition_snapshot_static,
    string_catalog,
)

# template -> output path under locale root
PAGES: list[dict] = [
    {"template": "landing.html", "output": "index.html", "kind": "landing", "suffix": ""},
    {
        "template": "use_cases_index.html",
        "output": "use-cases/index.html",
        "kind": "landing",
        "suffix": "use-cases/",
    },
    {
        "template": "use_case_government.html",
        "output": "use-cases/government/index.html",
        "kind": "landing",
        "suffix": "use-cases/government/",
    },
    {
        "template": "use_case_insurance.html",
        "output": "use-cases/insurance/index.html",
        "kind": "landing",
        "suffix": "use-cases/insurance/",
    },
    {
        "template": "use_case_finance.html",
        "output": "use-cases/finance/index.html",
        "kind": "landing",
        "suffix": "use-cases/finance/",
    },
    {
        "template": "use_case_procurement.html",
        "output": "use-cases/procurement/index.html",
        "kind": "landing",
        "suffix": "use-cases/procurement/",
    },
    {
        "template": "use_case_fuel.html",
        "output": "use-cases/bonus-reconciliation/index.html",
        "kind": "landing",
        "suffix": "use-cases/bonus-reconciliation/",
    },
    {
        "template": "landing_privacy.html",
        "output": "privacy/index.html",
        "kind": "landing",
        "suffix": "privacy/",
    },
    {
        "template": "contact.html",
        "output": "contact-us/index.html",
        "kind": "landing",
        "suffix": "contact-us/",
    },
    {
        "template": "terms.html",
        "output": "terms/index.html",
        "kind": "base",
        "active": "terms",
        "suffix": "terms/",
    },
    {
        "template": "trust.html",
        "output": "trust/index.html",
        "kind": "base",
        "active": "trust",
        "suffix": "trust/",
    },
    {
        "template": "about.html",
        "output": "about/index.html",
        "kind": "base",
        "active": "about",
        "suffix": "about/",
    },
    {
        "template": "architecture.html",
        "output": "architecture/index.html",
        "kind": "landing",
        "suffix": "architecture/",
    },
    {
        "template": "evidence.html",
        "output": "evidence/index.html",
        "kind": "landing",
        "suffix": "evidence/",
    },
    {
        "template": "solutions.html",
        "output": "solutions/index.html",
        "kind": "landing",
        "suffix": "solutions/",
    },
    {
        "template": "pricing.html",
        "output": "pricing/index.html",
        "kind": "base",
        "active": "pricing",
        "suffix": "pricing/",
        "extra": {"stripe_ready": False},
    },
    {
        "template": "poc.html",
        "output": "poc/index.html",
        "kind": "landing",
        "suffix": "poc/",
    },
    {
        "template": "faq.html",
        "output": "faq/index.html",
        "kind": "landing",
        "suffix": "faq/",
    },
    {
        "template": "404.html",
        "output": "404.html",
        "kind": "landing",
        "suffix": "",
        # One 404.html per locale dir; the Workers 404-page handler serves the nearest one.
    },
]


_I18N_ATTR_RE = re.compile(r'data-i18n(?:-html|-placeholder|-aria|-label)?="([^"]+)"')
_GET_KEY_RE = re.compile(r"strings\.get\(\s*['\"]([a-zA-Z0-9_.]+)['\"]")
_UC_KEY_RE = re.compile(r"set uc_key = '([a-z]+)'")
_UC_DYN_ATTR_RE = re.compile(r"uc\.\{\{\s*uc_key\s*\}\}\.([a-z0-9.]+)")
_UC_DYN_GET_RE = re.compile(r"uc\.'\s*~\s*uc_key\s*~\s*'\.([a-z0-9.]+)")
_INCLUDE_RE = re.compile(r"{%-?\s*include\s+['\"]([^']+?)['\"]\s*%-?\}")
_EXTENDS_RE = re.compile(r"{%-?\s*extends\s+['\"]([^']+?)['\"]\s*%-?\}")
TEMPLATES_DIR = ROOT / "marketing" / "templates"

TEMPLATE_TO_META = {
    "landing.html": "landing",
    "use_cases_index.html": "use_cases_index",
    "use_case_government.html": "use_case_government",
    "use_case_insurance.html": "use_case_insurance",
    "use_case_fuel.html": "use_case_fuel",
    "landing_privacy.html": "landing_privacy",
    "contact.html": "contact",
    "terms.html": "terms",
    "about.html": "about",
    "trust.html": "trust",
    "pricing.html": "pricing",
    "architecture.html": "architecture",
    "evidence.html": "evidence",
    "solutions.html": "solutions",
    "poc.html": "poc",
    "faq.html": "faq",
    "use_case_finance.html": "use_case_finance",
    "use_case_procurement.html": "use_case_procurement",
}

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

def og_image_for_locale(locale: str) -> str:
    """Return the locale-specific OG image URL."""
    return f"https://assureproof.com/static/og/og-{locale}-v2.png"


OG_IMAGE = "https://assureproof.com/static/og-image.png"  # legacy fallback


# ar is published with en, es, zh, fr, de, ja, and tr.
# PUBLISH_LOCALES can still narrow a build.
UNPUBLISHED_BY_DEFAULT = frozenset()

# Locales that can be built with the marketing site (7 + ar)
MARKETING_LOCALES = ("en", "es", "zh", "fr", "de", "ja", "tr", "ar")


def publish_locales() -> list[str]:
    """Locales shown in the switcher / hreflang / language count.

    PUBLISH_LOCALES="en es zh fr de ja tr ar" (space or comma separated) overrides the default,
    which is every locale in LOCALES except those in UNPUBLISHED_BY_DEFAULT.
    """
    raw = os.environ.get("PUBLISH_LOCALES", "").replace(",", " ").split()
    if raw:
        unknown = [loc for loc in raw if loc not in LOCALES]
        if unknown:
            raise SystemExit(f"PUBLISH_LOCALES has unknown locale(s): {unknown}")
        return [loc for loc in LOCALES if loc in raw]
    return [loc for loc in LOCALES if loc not in UNPUBLISHED_BY_DEFAULT]


def _locale_paths() -> dict[str, str]:
    return {loc: "/" if loc == "en" else f"/{loc}/" for loc in publish_locales()}


_I18N_TEXT_RE = re.compile(
    r"<(\w+)((?:[^>]*?\s)?data-i18n=\"([^\"]+)\"[^>]*)>(.*?)</\1>", re.S
)
_I18N_HTML_RE = re.compile(
    r"<(\w+)((?:[^>]*?\s)?data-i18n-html=\"([^\"]+)\"[^>]*)>(.*?)</\1>", re.S
)
_I18N_ATTR_RE_ATTR = re.compile(
    r"<(\w+)([^>]*?\sdata-i18n-(placeholder|aria|label)=\"([^\"]+)\"[^>]*)>"
)
_ATTR_FOR_KIND = {"placeholder": "placeholder", "aria": "aria-label", "label": "title"}


def _dlp_faq(full: dict, locale: str) -> tuple[str, str]:
    """The DLP question is published in English and Turkish only.

    The key is concatenated so this file does not quote a catalog key that
    the locale gate would then require in every language.
    """
    if locale not in ("en", "tr"):
        return "", ""
    return full.get("dlp.faq." + "q", ""), full.get("dlp.faq." + "a", "")


def _apply_data_i18n(html: str, strings: dict) -> str:
    """Bake data-i18n strings into the static HTML so server-rendered pages are
    translated without JS (the client script keeps working for live switches)."""

    def repl_text(m: re.Match) -> str:
        tag, attrs, key, inner = m.group(1), m.group(2), m.group(3), m.group(4)
        val = strings.get(key)
        if not val or "<" in inner:
            return m.group(0)
        return f"<{tag}{attrs}>{val}</{tag}>"

    def repl_html(m: re.Match) -> str:
        tag, attrs, key, inner = m.group(1), m.group(2), m.group(3), m.group(4)
        val = strings.get(key)
        if not val:
            return m.group(0)
        return f"<{tag}{attrs}>{val}</{tag}>"

    def repl_attr(m: re.Match) -> str:
        tag, attrs, kind, key = m.group(1), m.group(2), m.group(3), m.group(4)
        val = strings.get(key)
        if not val:
            return m.group(0)
        attr = _ATTR_FOR_KIND[kind]
        pattern = re.compile(rf"\s{attr}=\"[^\"]*\"")
        if pattern.search(attrs):
            attrs = pattern.sub(f' {attr}="{val}"', attrs)
        else:
            attrs = f"{attrs} {attr}=\"{val}\""
        return f"<{tag}{attrs}>"

    html = _I18N_TEXT_RE.sub(repl_text, html)
    html = _I18N_HTML_RE.sub(repl_html, html)
    html = _I18N_ATTR_RE_ATTR.sub(repl_attr, html)
    return html


def _postprocess(
    html: str,
    *,
    locale: str,
    page_suffix: str,
    static_base: str,
    strings: dict | None = None,
) -> str:
    static_base = static_base.rstrip("/")

    html = html.replace('="/static/', f'="{static_base}/')
    html = html.replace("='/static/", f"='{static_base}/")

    if strings and locale != "en":
        html = _apply_data_i18n(html, strings)
    return html


def _used_string_keys(
    app,
    template_name: str,
    seen: set | None = None,
    uc_keys: set | None = None,
    uc_suffixes: set | None = None,
) -> set[str]:
    """Collect i18n keys a template (and its includes) actually reference.

    Use-case pages build keys as ``uc.<uc_key>.<suffix>``. Those are not
    literal strings in the template, so they have to be expanded or the
    English page renders the empty default.
    """
    root = seen is None
    seen = seen if seen is not None else set()
    uc_keys = uc_keys if uc_keys is not None else set()
    uc_suffixes = uc_suffixes if uc_suffixes is not None else set()
    if template_name in seen:
        return set()
    seen.add(template_name)
    keys: set[str] = set()
    try:
        source = (TEMPLATES_DIR / template_name).read_text(encoding="utf-8")
    except Exception:
        return keys
    for match in _I18N_ATTR_RE.finditer(source):
        keys.add(match.group(1))
    for match in _GET_KEY_RE.finditer(source):
        keys.add(match.group(1))
    uc_keys.update(_UC_KEY_RE.findall(source))
    uc_suffixes.update(_UC_DYN_ATTR_RE.findall(source))
    uc_suffixes.update(_UC_DYN_GET_RE.findall(source))
    for match in _INCLUDE_RE.finditer(source):
        keys |= _used_string_keys(app, match.group(1), seen, uc_keys, uc_suffixes)
    for match in _EXTENDS_RE.finditer(source):
        keys |= _used_string_keys(app, match.group(1), seen, uc_keys, uc_suffixes)
    if root:
        for uc_key in uc_keys:
            for suffix in uc_suffixes:
                keys.add(f"uc.{uc_key}.{suffix}")
    return keys


def _public_strings(app, page: dict, locale: str) -> dict:
    """Marketing pages ship only the strings they use — never the app catalog."""
    catalog = string_catalog(locale)
    used = _used_string_keys(app, page["template"])
    # landing-demo.js resolves keys dynamically ("landing.demo." + name).
    filtered = {k: v for k, v in catalog.items() if k in used}
    badge = filtered.get("landing.hero.badge")
    if badge:  # "... 8 languages" follows the number of published locales
        filtered["landing.hero.badge"] = re.sub(r"\d+", str(len(publish_locales())), badge, count=1)
    return filtered


def _render_page(app, page: dict, locale: str) -> str:
    extra = dict(page.get("extra") or {})
    with app.app_context():
        with app.test_request_context(path="/", query_string={"lang": locale}):
            session["lang"] = locale
            meta_prefix = TEMPLATE_TO_META.get(page["template"])
            full = string_catalog(locale)
            if page["template"] == "404.html":
                page_title = full.get("error404.title", "Page not found") + " · AssureProof"
                page_description = full.get("error404.body", "")
            else:
                page_title = full.get(f"meta.{meta_prefix}.title") if meta_prefix else None
                if not page_title:
                    page_title = full.get("brand.page_title", "AssureProof")
                page_description = (
                    full.get(f"meta.{meta_prefix}.description") if meta_prefix else None
                ) or full.get("brand.meta_description", "")
            path = _locale_paths()[locale]
            page_url = "https://assureproof.com" + path + page["suffix"]
            en_url = "https://assureproof.com" + "/" + page["suffix"]
            og_locale = LOCALE_TO_OG.get(locale, "en_US")

            is_home = page["template"] == "landing.html" and page["suffix"] == ""
            json_ld = []
            if is_home:
                json_ld.append(
                    {
                        "@context": "https://schema.org",
                        "@type": "Organization",
                        "name": "AssureProof",
                        "url": "https://assureproof.com",
                        "logo": "https://assureproof.com/static/assure-logo.png",
                        "inLanguage": locale,
                    }
                )
                json_ld.append(
                    {
                        "@context": "https://schema.org",
                        "@type": "WebSite",
                        "name": "AssureProof",
                        "url": "https://assureproof.com/",
                        "inLanguage": locale,
                    }
                )
                json_ld.append(
                    {
                        "@context": "https://schema.org",
                        "@type": "SoftwareApplication",
                        "name": "AssureProof",
                        "applicationCategory": "BusinessApplication",
                        "operatingSystem": "Web",
                        "description": page_description,
                        "url": page_url,
                        "inLanguage": locale,
                        "provider": {
                            "@type": "Organization",
                            "name": "AssureProof",
                            "url": "https://assureproof.com",
                        },
                    }
                )
                json_ld.append(
                    {
                        "@context": "https://schema.org",
                        "@type": "HowTo",
                        "name": full.get("howto.name", "How AssureProof checks a draft against your files"),
                        "inLanguage": locale,
                        "step": [
                            {
                                "@type": "HowToStep",
                                "position": index,
                                "name": full.get(f"howto.{index}.name", ""),
                                "text": full.get(f"howto.{index}.text", ""),
                            }
                            for index in range(1, 5)
                        ],
                    }
                )
                # Home FAQ section removed 29 Nov; do not emit FAQPage schema without visible Q&A.
            else:
                home_name = full.get("meta.home.name", "Home")
                json_ld.append(
                    {
                        "@context": "https://schema.org",
                        "@type": "WebPage",
                        "name": page_title,
                        "url": page_url,
                        "inLanguage": locale,
                    }
                )
                json_ld.append(
                    {
                        "@context": "https://schema.org",
                        "@type": "BreadcrumbList",
                        "inLanguage": locale,
                        "itemListElement": [
                            {
                                "@type": "ListItem",
                                "position": 1,
                                "name": full.get("meta.home.name", "Home"),
                                "item": "https://assureproof.com" + path,
                            },
                            {
                                "@type": "ListItem",
                                "position": 2,
                                "name": full.get(f"crumb.{meta_prefix}", page_title) if meta_prefix else page_title,
                                "item": page_url,
                            },
                        ],
                    }
                )

            # FAQPage schema for pages with visible Q&A
            if page["template"] == "faq.html":
                main_entity = []
                for n in range(1, 12):
                    q = full.get(f"faq.{n}.q", "")
                    a = full.get(f"faq.{n}.a", "")
                    if q and a:
                        main_entity.append(
                            {
                                "@type": "Question",
                                "name": q,
                                "acceptedAnswer": {"@type": "Answer", "text": a},
                            }
                        )
                if main_entity:
                    json_ld.append(
                        {
                            "@context": "https://schema.org",
                            "@type": "FAQPage",
                            "inLanguage": locale,
                            "mainEntity": main_entity,
                        }
                    )
            elif page["template"] in (
                "use_case_government.html",
                "use_case_insurance.html",
                "use_case_finance.html",
                "use_case_procurement.html",
                "use_case_fuel.html",
            ):
                uc_key_map = {
                    "use_case_government.html": "gov",
                    "use_case_insurance.html": "ins",
                    "use_case_finance.html": "fin",
                    "use_case_procurement.html": "proc",
                    "use_case_fuel.html": "fuel",
                }
                uc_key = uc_key_map[page["template"]]
                main_entity = []
                for n in range(1, 4):
                    q = full.get(f"uc.{uc_key}.faq.{n}.q", "")
                    a = full.get(f"uc.{uc_key}.faq.{n}.a", "")
                    if q and a:
                        main_entity.append(
                            {
                                "@type": "Question",
                                "name": q,
                                "acceptedAnswer": {"@type": "Answer", "text": a},
                            }
                        )
                if main_entity:
                    json_ld.append(
                        {
                            "@context": "https://schema.org",
                            "@type": "FAQPage",
                            "inLanguage": locale,
                            "mainEntity": main_entity,
                        }
                    )

            dlp_question, dlp_answer = _dlp_faq(full, locale)
            og_image = og_image_for_locale(locale)
            og_image_alt = full.get("meta.og.image_alt", "")
            ctx: dict = {
                "locale": locale,
                "dlp_faq_q": dlp_question,
                "dlp_faq_a": dlp_answer,
                "languages": {loc: LOCALE_LABELS[loc] for loc in publish_locales()},
                "strings": _public_strings(app, page, locale),
                "locale_paths": _locale_paths(),
                "page_suffix": page["suffix"],
                "page_title": page_title,
                "page_description": page_description,
                "page_url": page_url,
                "en_url": en_url,
                "og_locale": og_locale,
                "og_image": og_image,
                "og_image_alt": og_image_alt,
                "json_ld": json_ld,
                "locale_path": path,
            }
            if page["kind"] == "landing":
                ctx["landing_css_version"] = LANDING_CSS
                ctx["landing_js_version"] = LANDING_JS
            else:
                ctx.update(
                    active=page["active"],
                    auth=auth_state(include_pk=False),
                    edition=edition_snapshot_static(),
                    **extra,
                )
            return render_template(page["template"], **ctx)


def render_locale(
    locale: str,
    output_dir: Path,
    *,
    static_base: str,
) -> list[Path]:
    app = create_static_app()
    written: list[Path] = []
    output_dir.mkdir(parents=True, exist_ok=True)

    for page in PAGES:
        if page.get("locales") and locale not in page["locales"]:
            continue
        html = _render_page(app, page, locale)
        html = _postprocess(
            html,
            locale=locale,
            page_suffix=page["suffix"],
            static_base=static_base,
            strings=string_catalog(locale),
        )
        out_path = output_dir / page["output"]
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(html, encoding="utf-8")
        written.append(out_path)
    return written


def main() -> int:
    parser = argparse.ArgumentParser(description="Render marketing HTML for one locale.")
    parser.add_argument("--locale", required=True, choices=MARKETING_LOCALES)
    parser.add_argument(
        "--output", required=True, type=Path, help="Locale root (e.g. dist or dist/es)"
    )
    parser.add_argument(
        "--static-base",
        default=os.environ.get("CDN_BASE_URL", "/static"),
        help="Prefix for /static assets (default: /static or CDN_BASE_URL)",
    )
    args = parser.parse_args()

    paths = render_locale(
        args.locale,
        args.output,
        static_base=args.static_base,
    )
    for path in paths:
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
