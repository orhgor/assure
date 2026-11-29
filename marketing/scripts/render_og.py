#!/usr/bin/env python3
"""Render locale-specific Open Graph images (1200x630 PNG).

Regenerate from the repo root:

    python3 marketing/scripts/render_og.py

Optional: CHROME_PATH=/usr/bin/google-chrome (or the Mac Chrome binary).
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import pathname2url

from PIL import Image

LOCALES = ("en", "tr", "de", "es", "fr", "ar", "ja", "zh")

HEADLINES = {
    "en": "Do the figures across your files contradict each other? Check.",
    "tr": "Dosyalardaki rakamlar birbiriyle çelişiyor mu? Kontrol edin.",
    "de": "Widersprechen sich Ihre Zahlen? Prüfen Sie es.",
    "es": "¿Se contradicen las cifras de sus archivos? Compruébelo.",
    "fr": "Les chiffres de vos fichiers se contredisent-ils ? Vérifiez.",
    "ar": "هل تتعارض الأرقام في ملفاتك مع بعضها؟ تحقق.",
    "ja": "ファイル内の数値は互いに矛盾していますか？ご確認ください。",
    "zh": "您的文件中的数字是否相互矛盾？请检查。",
}

LABELS = {
    "en": ("Invoice", "Contract cap"),
    "tr": ("Fatura", "Sözleşme tavanı"),
    "de": ("Rechnung", "Vertragshöchstgrenze"),
    "es": ("Factura", "Tope del contrato"),
    "fr": ("Facture", "Plafond du contrat"),
    "ar": ("فاتورة", "سقف العقد"),
    "ja": ("請求書", "契約上限"),
    "zh": ("发票", "合同上限"),
}

# Slightly smaller type on the longer Latin headlines so they stay 2–3 lines
# inside the 72px margins and remain readable at a 300px WhatsApp width.
HEADLINE_SIZE = {
    "en": "50px",
    "tr": "50px",
    "de": "54px",
    "es": "50px",
    "fr": "46px",
    "ar": "52px",
    "ja": "48px",
    "zh": "50px",
}
HEADLINE_TRACKING = {
    "en": "-0.03em",
    "tr": "-0.03em",
    "de": "-0.03em",
    "es": "-0.03em",
    "fr": "-0.03em",
    "ar": "0",
    "ja": "-0.04em",
    "zh": "0",
}

WIDTH, HEIGHT = 1200, 630
MAX_BYTES = 300_000


def repo_root() -> Path:
    here = Path(__file__).resolve()
    for candidate in (here.parent.parent.parent, Path.cwd()):
        if (candidate / "marketing" / "static").is_dir():
            return candidate
    raise SystemExit("Cannot find the repo root (marketing/static missing).")


def file_url(path: Path) -> str:
    return urljoin("file:", pathname2url(str(path.resolve())))


def find_chrome() -> str:
    env = os.environ.get("CHROME_PATH")
    candidates = [
        env,
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/usr/bin/google-chrome",
        "/usr/bin/google-chrome-stable",
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
    ]
    for path in candidates:
        if path and Path(path).is_file() and os.access(path, os.X_OK):
            return path
    raise SystemExit("Chrome not found. Set CHROME_PATH.")


def first_existing(paths: list[Path]) -> Path | None:
    for path in paths:
        if path.is_file():
            return path
    return None


def crop_logo(src: Path, dest: Path) -> None:
    im = Image.open(src).convert("RGB")
    px = im.load()
    minx, miny, maxx, maxy = im.width, im.height, 0, 0
    for y in range(im.height):
        for x in range(im.width):
            r, g, b = px[x, y][:3]
            if r > 24 or g > 24 or b > 24:
                minx = min(minx, x)
                miny = min(miny, y)
                maxx = max(maxx, x)
                maxy = max(maxy, y)
    pad = 20
    box = (
        max(0, minx - pad),
        max(0, miny - pad),
        min(im.width, maxx + 1 + pad),
        min(im.height, maxy + 1 + pad),
    )
    cropped = im.crop(box)
    # Blend residual dark padding into the OG background so the mark sits cleanly.
    bg = (10, 14, 20)
    out = Image.new("RGB", cropped.size, bg)
    out.paste(cropped)
    out.save(dest, "PNG")


def font_face(family: str, path: Path | None, fmt: str) -> str:
    if path is None:
        return ""
    return (
        f"@font-face {{ font-family: '{family}'; src: url('{file_url(path)}') "
        f"format('{fmt}'); font-weight: 100 900; font-style: normal; "
        f"font-display: block; }}\n"
    )


def render_locale(
    *,
    locale: str,
    template: str,
    out_png: Path,
    logo_url: str,
    font_css: str,
    chrome: str,
    work: Path,
) -> None:
    html = template
    html = html.replace("{{font_css}}", font_css)
    html = html.replace("{{lang}}", locale if locale != "zh" else "zh-Hans")
    html = html.replace("{{dir}}", "rtl" if locale == "ar" else "ltr")
    html = html.replace("{{logo_url}}", logo_url)
    headline = HEADLINES[locale]
    if locale == "fr":
        headline = headline.replace("contredisent-ils", "contredisent\u2011ils")
        headline = headline.replace(" ?", "\u00A0?")
    html = html.replace("{{headline}}", headline)
    html = html.replace("{{invoice_label}}", LABELS[locale][0])
    html = html.replace("{{cap_label}}", LABELS[locale][1])
    html = html.replace("{{headline_size}}", HEADLINE_SIZE[locale])
    html = html.replace("{{headline_tracking}}", HEADLINE_TRACKING[locale])

    html_path = work / f"og-{locale}.html"
    html_path.write_text(html, encoding="utf-8")

    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=chrome,
            args=["--disable-web-security", "--allow-file-access-from-files"],
        )
        page = browser.new_page(
            viewport={"width": WIDTH, "height": HEIGHT},
            device_scale_factor=1,
        )
        page.goto(html_path.resolve().as_uri(), wait_until="load")
        page.evaluate("document.fonts.ready")
        page.wait_for_timeout(200)
        page.screenshot(
            path=str(out_png),
            clip={"x": 0, "y": 0, "width": WIDTH, "height": HEIGHT},
            type="png",
        )
        browser.close()

    with Image.open(out_png) as im:
        if im.size != (WIDTH, HEIGHT):
            raise SystemExit(f"{out_png} is {im.size}, expected {(WIDTH, HEIGHT)}")
        if im.mode not in ("RGB", "RGBA"):
            im.convert("RGB").save(out_png, "PNG", optimize=True)
        else:
            im.convert("RGB").save(out_png, "PNG", optimize=True)
    size = out_png.stat().st_size
    if size >= MAX_BYTES:
        raise SystemExit(f"{out_png} is {size} bytes, over {MAX_BYTES}")
    print(f"  {out_png.name}: {size} bytes, {WIDTH}x{HEIGHT}")


def main() -> int:
    root = repo_root()
    static = root / "marketing" / "static"
    script_dir = Path(__file__).resolve().parent
    template_path = script_dir / "og-template.html"
    if not template_path.is_file():
        raise SystemExit(f"Missing template: {template_path}")
    template = template_path.read_text(encoding="utf-8")
    # Allow the script to inject @font-face even if the committed template
    # still has older placeholders; prefer an explicit {{font_css}} hook.
    if "{{font_css}}" not in template and "@font-face" in template:
        template = template.replace(
            "<style>", "<style>\n{{font_css}}", 1
        )

    logo_src = static / "assure-logo.png"
    if not logo_src.is_file():
        raise SystemExit(f"Missing logo: {logo_src}")

    fonts = static / "fonts"
    inter = first_existing(
        [
            fonts / "inter-latin-var.woff2",
            Path("/usr/share/fonts/truetype/sand-box/google/Inter/Inter-VariableFont_opsz,wght.ttf"),
        ]
    )
    arabic = first_existing(
        [
            fonts / "noto-sans-arabic-var.woff2",
            Path("/usr/share/fonts/truetype/sand-box/google/Noto Sans Arabic/NotoSansArabic-VariableFont_wdth,wght.ttf"),
        ]
    )
    mono = first_existing(
        [
            fonts / "jetbrains-mono-latin-var.woff2",
            Path("/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Regular.ttf"),
        ]
    )
    fmt = lambda p: "woff2" if p and p.suffix == ".woff2" else "truetype"
    font_css = (
        font_face("InterOG", inter, fmt(inter))
        + font_face("NotoArabicOG", arabic, fmt(arabic))
        + font_face("JetBrainsOG", mono, fmt(mono))
    )

    out_dir = static / "og"
    out_dir.mkdir(parents=True, exist_ok=True)
    chrome = find_chrome()

    with tempfile.TemporaryDirectory(prefix="og-render-") as tmp:
        work = Path(tmp)
        logo_crop = work / "logo-mark.png"
        crop_logo(logo_src, logo_crop)
        logo_url = file_url(logo_crop)
        for locale in LOCALES:
            dest = out_dir / f"og-{locale}-v2.png"
            render_locale(
                locale=locale,
                template=template,
                out_png=dest,
                logo_url=logo_url,
                font_css=font_css,
                chrome=chrome,
                work=work,
            )
    print("Wrote 8 OG images to", out_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
