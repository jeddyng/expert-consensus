# Global Economist Consensus Database

A self-updating static web archive consolidating senior economist policy polls across **8 panels**:

- **US, Europe, and Finance** — [Kent A. Clark Center Forum (IGM)](https://kentclarkcenter.org/) *(auto-updated monthly)*
- **FT-Booth Policy** — [FT–Booth US Macroeconomists Survey](https://kentclarkcenter.org/surveys/ft-booth-us-macroeconomists-survey/) *(curated structural/policy questions only; short-term GDP/rate forecasts excluded)*
- **AEA Policy Survey** — [Whaples (2009, *Econ Journal Watch*)](https://econjwatch.org/articles/the-policy-views-of-american-economic-association-members-the-results-of-a-new-survey) *(25 classic policy & household-economics questions from randomly sampled PhD AEA members)*
- **UK** — [CfM–NIESR Survey](https://www.cfmsurvey.org/surveys) *(2014–2026 Likert archive)*
- **Australia** — [ESA National Economic Panel](https://esacentral.org.au/polls) *(2015–2026 Likert, multi-choice, and open-ended archive)*
- **New Zealand** — [New Zealand Economics Experts Survey (NZEES)](https://www.nzae.org.nz/news/new-zealand-economics-experts-survey/) *(2022 official PDFs)*

Live site: https://jeddyng.github.io/igm-polls-consolidated/

## Features

- **683+ surveys, 1,329+ policy questions, 1,769+ expert quotes** across 8 economist panels
- **Supports Likert, multi-choice/graded, and open-ended panel polls** with stacked consensus bars, horizontal ranked choice bars, and expandable **"Show all"** expert response drawers
- **Consensus Insights view** using an 8-tier Delphi consensus framework
- **Direct permalinks (`#slug`)** and Web Archive links for every survey

## Architecture & Automation

- `scrapers/clark_center.py` — Strictly sequential, rate-limited Clark Center scraper (`3.0s` direct / `4.5s` proxy delay) with automatic `r.jina.ai` archive fallback and gradual full-quote backfill
- `scrapers/esa_au.py` — Standalone ESA Australia archive scraper (kept for manual runs; disabled in CI)
- `run_scrapers.py` — Modular orchestrator (`python run_scrapers.py --sources clark`)
- `build_site.py` — Generates `docs/index.html`
- `.github/workflows/updatepolls.yml` — Runs **once a month** (`1st of each month at 08:00 UTC`) on Clark Center only, gently enriching up to 10 older polls per run with full expert quotes, rebuilding `docs/index.html`, and pushing to GitHub Pages
