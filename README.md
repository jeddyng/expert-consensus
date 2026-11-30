# Global Economist Consensus Database

A self-updating static web archive consolidating senior economist policy polls across **6 panels**:

- **US, Europe, and Finance** — [Kent A. Clark Center Forum (IGM)](https://kentclarkcenter.org/) *(auto-updated monthly)*
- **UK** — [CfM–NIESR Survey](https://www.cfmsurvey.org/surveys) *(recent Likert archive)*
- **Australia** — [ESA National Economic Panel](https://esacentral.org.au/polls) *(2015–2021 Likert archive)*
- **New Zealand** — [New Zealand Economics Experts Survey (NZEES)](https://www.nzae.org.nz/news/new-zealand-economics-experts-survey/) *(2022 official PDFs)*

Live site: https://jeddyng.github.io/igm-polls-consolidated/

## Features

- **628+ surveys, 1,241+ policy questions** across 6 economist panels
- **Unweighted vs. Confidence-Weighted toggle** comparing raw tallies against confidence-weighted consensus
- **Selected Expert Quotes** showing concise agreeing and disagreeing/uncertain perspectives under each question
- **Compare Panels view** with a 6-panel summary table and 90+ side-by-side twin US vs. Europe surveys
- **Consensus Insights view** using an 8-tier Delphi consensus framework
- **Direct permalinks (`#slug`)** and Web Archive links for every survey

## Architecture & Automation

- `scrapers/clark_center.py` — Strictly sequential, rate-limited Clark Center scraper (`3.0s` direct / `4.5s` proxy delay) with automatic `r.jina.ai` archive fallback and gentle quote/confidence backfill
- `scrapers/esa_au.py` — Standalone ESA Australia Likert archive scraper (kept for manual runs; disabled in CI since newer ESA polls are non-Likert)
- `run_scrapers.py` — Modular orchestrator (`python run_scrapers.py --sources clark`)
- `build_site.py` — Generates `docs/index.html`
- `.github/workflows/updatepolls.yml` — Runs **once a month** (`1st of each month at 08:00 UTC`) on Clark Center only, gently enriching up to 5 older polls per run, rebuilding `docs/index.html`, and pushing to GitHub Pages
