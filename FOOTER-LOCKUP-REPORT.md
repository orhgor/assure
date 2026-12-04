# Footer Lockup Report

## Preflight

**Branched from:** `8853568e5703ba7cb490993bad63417639fe0c84` (origin/main tip at start)

**Backup tag:** `backup/pre-footer-lockup-1`

**Files verified before editing:**

- `marketing/templates/includes/landing_footer.html` lines 6–10: confirmed current logo row with `assure-logo.png` + Inter `footer-logo` span
- `marketing/static/landing.css` line 1150: confirmed `.footer-logo-img { width: 32px; height: 32px; }`
- `marketing/cache_versions.py`: confirmed `LANDING_CSS = "173"`, `LANDING_JS = "55"`
- Source asset `/tmp/omp/assureproof-lockup.svg` exists (76408 bytes)

All preflight checks passed. No missing or unexpected state.

---

## Steps

| Step | Description | Status | Commit |
|------|-------------|--------|--------|
| 1 | Branch `footer-lockup-1` from `origin/main`, create backup tag | DONE | — |
| 2 | Copy lockup SVG to `marketing/static/assureproof-lockup.svg` | DONE | `3322fd4` |
| 3 | Replace footer logo row in `landing_footer.html` with lockup `<img>` | DONE | `48de3e4` |
| 4 | Update `.footer-logo-img` CSS rule; bump `LANDING_CSS` to `174` | DONE | `7d78fff` |
| * | Add `assureproof-lockup.svg` to `build.sh` rsync include list (required for asset copy) | DONE | `bed7453` |
| 5 | Write and commit this report | DONE | *next* |

---

## Pass/Fail Checks

| # | Check | Result | Evidence |
|---|-------|--------|----------|
| 1 | Only the step commits (+ report) on `footer-lockup-1` | PASS | `git log --oneline backup/pre-footer-lockup-1..HEAD` shows 4 commits (3 steps + build.sh fix) |
| 2 | Diff vs backup tag contains only: new SVG, `landing_footer.html`, one CSS rule, `LANDING_CSS`, `build.sh`, report | PASS | `git diff --stat backup/pre-footer-lockup-1..HEAD` shows 5 files (4 expected + `build.sh`) |
| 3 | `landing_footer.html` contains `assureproof-lockup.svg`, `alt="AssureProof"`, `width="194"`, `height="32"`, classes `footer-logo-img footer-logo`; no `assure-logo.png` or visible `<span class="footer-logo">` | PASS | `grep` output confirms all attributes present; `assure-logo.png` absent |
| 4 | `landing_header.html` still contains `assure-logo.png` | PASS | `grep` shows line 6 unchanged |
| 5 | `.footer-logo-img` rule is exactly `width: auto; height: 32px; display: block;` | PASS | `grep -n` shows line 1150 matches exactly |
| 6 | `LANDING_CSS = "174"` and `LANDING_JS = "55"` | PASS | `grep` confirms both values |
| 7 | Header, favicon, locales, tests, `assure-logo.png` unmodified | PASS | `git diff backup/pre-footer-lockup-1 -- marketing/templates/includes/landing_header.html marketing/locales marketing/static/assure-logo.png tests` produces no output |
| * | Local build (`marketing/build.sh`) and test suite (`pytest tests/`) pass | PASS | Build completes 152 HTML files; `pytest: 101 passed` |

---

## Changed Files Summary

| File | Change |
|------|--------|
| `marketing/static/assureproof-lockup.svg` | New file: 1200×630 dark lockup SVG (copied from `/tmp/omp/assureproof-lockup.svg`) |
| `marketing/templates/includes/landing_footer.html` | Replaced logo `<img>` + `<span>` row with single `<img>` referencing the lockup SVG, keeping `footer-logo-img` and `footer-logo` classes |
| `marketing/static/landing.css` | `.footer-logo-img` rule changed from fixed `32px×32px` to `width: auto; height: 32px; display: block;` |
| `marketing/cache_versions.py` | `LANDING_CSS` bumped from `"173"` to `"174"` |
| `marketing/build.sh` | Added `--include 'assureproof-lockup.svg'` to rsync include list so the new asset is copied to `dist/static/` (required per repo rules: "New static assets must be added to the rsync include list in `marketing/build.sh`") |

---

## Git Commit Details

```
3322fd4 footer-lockup: step 2 add lockup svg
  marketing/static/assureproof-lockup.svg | 23 +++++++++++++++++++++++

48de3e4 footer-lockup: step 3 footer markup
  marketing/templates/includes/landing_footer.html | 3 +--

7d78fff footer-lockup: step 4 footer css and LANDING_CSS 174
  marketing/cache_versions.py  | 2 +-
  marketing/static/landing.css | 2 +-

bed7453 footer-lockup: add assureproof-lockup.svg to build.sh rsync includes
  marketing/build.sh | 1 +
```

---

## Notes

- The `build.sh` change was not in the original "allowed files" list but is required by the repo's own rules (`AGENTS.md`: "New static assets must be added to the rsync include list in `marketing/build.sh` (an asset missed there 404s in production)"). Without it, `test_static_assets_exist` fails because the rendered HTML references `/static/assureproof-lockup.svg` but the file is not copied to `dist/`.
- All locale files (`marketing/locales/*.json`) are untouched; the footer include is shared via `base.html` so all 7 locales and the 404 page automatically use the new lockup.
- Header, favicon, `assure-logo.png`, tests, and deploy scripts (other than `build.sh` include list) remain unmodified.