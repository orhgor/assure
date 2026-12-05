#!/usr/bin/env bash
# Build static marketing site from Flask templates → dist/
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DIST_DIR="${DIST_DIR:-$ROOT/dist}"
PYTHON="${PYTHON:-$ROOT/.venv/bin/python}"
CDN_BASE_URL="${CDN_BASE_URL:-/static}"

cd "$ROOT"

if [ ! -x "$PYTHON" ]; then
  PYTHON=python3
fi

rm -rf "$DIST_DIR"
mkdir -p "$DIST_DIR/static"

echo "→ Copying static assets…"
rsync -a \
  --include 'landing.css' \
  --include 'landing-pilot.js' \
  --include 'landing-i18n.js' \
  --include 'site-init.js' \
  --include 'gtag-init.js' \
  --include 'gtm-init.js' \
  --include 'favicon.svg' \
  --include 'favicon.ico' \
  --include 'assure-logo.png' \
  --include 'assureproof-lockup.svg' \
  --include 'og-image.png' \
  --include 'og/' \
  --include 'og/*' \
  --include 'aws-startups.svg' \
  --include 's3-icon.svg' \
  --include 'onprem-icon.svg' \
  --include 'fonts/' \
  --include 'fonts/*' \
  --exclude '*' \
  "$ROOT/marketing/static/" "$DIST_DIR/static/"

if [ ! -f "$ROOT/marketing/static/favicon.ico" ]; then
  "$PYTHON" "$ROOT/marketing/make_favicon.py" || echo "warn: favicon.ico generation failed"
fi

# Published locales, including ar. Override with PUBLISH_LOCALES if a build should omit one.
PUBLISH_LOCALES="${PUBLISH_LOCALES:-en es zh fr de ja tr ar}"
export PUBLISH_LOCALES

for LOCALE in $PUBLISH_LOCALES; do
  if [ "$LOCALE" = "en" ]; then
    OUT="$DIST_DIR"
  else
    OUT="$DIST_DIR/$LOCALE"
  fi
  echo "→ Rendering locale: $LOCALE → $OUT"
  "$PYTHON" "$ROOT/marketing/render.py" \
    --locale "$LOCALE" \
    --output "$OUT" \
    --static-base "$CDN_BASE_URL"
done

if [ -f "$ROOT/marketing/_headers" ]; then
  cp "$ROOT/marketing/_headers" "$DIST_DIR/_headers"
fi
if [ -f "$ROOT/marketing/_redirects" ]; then
  cp "$ROOT/marketing/_redirects" "$DIST_DIR/_redirects"
fi
mkdir -p "$DIST_DIR/.well-known"
if [ -f "$ROOT/marketing/security.txt" ]; then
  cp "$ROOT/marketing/security.txt" "$DIST_DIR/.well-known/security.txt"
fi

if [ -f "$ROOT/marketing/robots.txt" ]; then
  cp "$ROOT/marketing/robots.txt" "$DIST_DIR/robots.txt"
fi
"$PYTHON" - <<PY
from pathlib import Path
root = Path("$DIST_DIR")
locs = []
for path in sorted(root.rglob("index.html")):
    rel = path.relative_to(root).as_posix()
    if rel == "index.html":
        url = "https://assureproof.com/"
    else:
        url = "https://assureproof.com/" + rel[: -len("index.html")]
    locs.append(url)
lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
for url in locs:
    tail = url.removeprefix("https://assureproof.com/")
    home = tail == "" or (tail.count("/") == 1 and len(tail.strip("/")) == 2)
    freq = "weekly" if home else "monthly"
    priority = "1.0" if home else "0.6"
    lines.append("  <url>")
    lines.append(f"    <loc>{url}</loc>")
    lines.append(f"    <lastmod>{__import__('datetime').date.today().isoformat()}</lastmod>")
    lines.append(f"    <changefreq>{freq}</changefreq>")
    lines.append(f"    <priority>{priority}</priority>")
    lines.append("  </url>")
lines.append("</urlset>")
(root / "sitemap.xml").write_text("\\n".join(lines) + "\\n", encoding="utf-8")
print(f"→ Sitemap: {len(locs)} URLs")
PY
# /llms.txt is GENERATED: prose from marketing/llms.txt, deployment facts and
# key pages from the shared en.json catalog so /trust/, /architecture/ and
# llms.txt can never drift apart.
"$PYTHON" - <<PY
import json
import re
from pathlib import Path

root = Path("$DIST_DIR")
src = Path("$ROOT/marketing/llms.txt").read_text(encoding="utf-8")
en = json.loads(Path("$ROOT/marketing/locales/en.json").read_text(encoding="utf-8"))

prose = src.split("## Key pages")[0].rstrip()
facts_keys = (
    "security.pillar1.desc",
    "security.pillar2.desc",
    "security.pillar3.desc",
    "security.pillar4.desc",
    "security.diagram.model",
    "security.diagram.store",
    "arch.pipe.5.text",
    "arch.lim.files",
)
pages = (
    ("Home", "/"),
    ("Solutions", "/solutions/"),
    ("Architecture", "/architecture/"),
    ("Use cases", "/use-cases/"),
    ("Government use case", "/use-cases/government/"),
    ("Insurance use case", "/use-cases/insurance/"),
    ("Finance use case", "/use-cases/finance/"),
    ("Procurement use case", "/use-cases/procurement/"),
    ("Bonus and rebate reconciliation", "/use-cases/bonus-reconciliation/"),
    ("About", "/about/"),
    ("Evidence and method", "/evidence/"),
    ("Trust center", "/trust/"),
    ("Questions", "/faq/"),
    ("Pricing", "/pricing/"),
    ("Proof of concept", "/poc/"),
    ("Contact", "/contact-us/"),
    ("Privacy", "/privacy/"),
    ("Terms", "/terms/"),
)
out = [prose, "", "## Deployment facts", ""]
for key in facts_keys:
    out.append(f"- {en[key]}")
out += ["", "## Key pages", ""]
for name, path in pages:
    out.append(f"- {name}: https://assureproof.com{path}")
out.append("")
(root / "llms.txt").write_text("\n".join(out), encoding="utf-8")
print("-> llms.txt generated from marketing/llms.txt + en.json")
PY

# Google Search Console ownership verification file (domain root).
if [ -f "$ROOT/marketing/googledd970fc4996a6661.html" ]; then
  cp "$ROOT/marketing/googledd970fc4996a6661.html" "$DIST_DIR/googledd970fc4996a6661.html"
fi

# /404 and /404/ both resolve. The Worker 404-page still reads 404.html.
python3 - <<PY
from pathlib import Path
root = Path("$DIST_DIR")
for page in root.rglob("404.html"):
    target = page.parent / "404" / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(page.read_text(encoding="utf-8"), encoding="utf-8")
PY

if [ -f "$ROOT/marketing/static/favicon.svg" ]; then
  cp "$ROOT/marketing/static/favicon.svg" "$DIST_DIR/favicon.svg"
fi
if [ -f "$ROOT/marketing/static/favicon.ico" ]; then
  cp "$ROOT/marketing/static/favicon.ico" "$DIST_DIR/favicon.ico"
fi

echo "✅ Static marketing site built in $DIST_DIR"
HTML_COUNT="$(find "$DIST_DIR" -name 'index.html' | wc -l | tr -d ' ')"
echo "   HTML index files: $HTML_COUNT"
