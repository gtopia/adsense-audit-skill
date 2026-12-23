# Changelog

All notable changes to this project are documented here.

## 1.0.0 (2026-12-23)

### Added
- 73-item `ADS-*` checklist across nine categories, sourced from a single markdown file (`references/adsense-requirements.md`) with official Google policy links.
- Zero-dependency Python rule engine (`scripts/audit_site.py`) with homepage normalization, robots/ads.txt/sitemap checks, trust-page and privacy-disclosure checks, content sampling, AI evidence bundle export (`--ai-bundle`), and re-audit diff (`--compare`).
- Core `SKILL.md` with run discipline, 7 operational moves, 5 mental models, heuristics, common misreadings, glossary, case index, tensions, and explicit boundaries.
- Reference set: methodology, casebook (8 cards), glossary, report template, usage prompts.
- Local fixtures (`examples/make_fixtures.py`, compliant site + thin site) and quality check script (`scripts/quality_check.py`).
- Bilingual documentation (`README.md`, `README_EN.md`), MIT `LICENSE`, `.gitignore`, `CONTRIBUTING.md`, `VERIFICATION.md`, and GitHub Actions CI.
