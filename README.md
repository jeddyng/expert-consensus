# Global Economist Consensus Database

A self-updating static web archive consolidating senior economist policy polls across the [Kent A. Clark Center Forum (IGM)](https://kentclarkcenter.org/) and the [Economic Society of Australia (ESA) National Economic Panel](https://esacentral.org.au/polls) into one searchable editorial database.

Live site: https://jeddyng.github.io/igm-polls-consolidated/

## Features

- **621+ surveys, 1,229+ policy questions** across 4 panels:
  - **US**, **Europe**, and **Finance** (Clark Center / IGM)
  - **Australia** (ESA National Economic Panel, 5-point Likert polls)
- **Unweighted vs. Confidence-Weighted toggle** to compare raw tallies against confidence-weighted consensus
- **Selected Expert Quotes** showing concise agreeing and disagreeing/uncertain perspectives directly under each question
- **Compare Panels view** pairing 90+ twin US vs. Europe surveys side-by-side ranked by disagreement gap, plus a panel-level summary table
- **Consensus Insights view** highlighting strongest agreement, strongest disagreement, most polarized, and most uncertain questions using an 8-tier Delphi consensus framework
- **Direct permalinks (`#slug`)** and Web Archive links for every survey

## Modular Rate-Limited Scrapers

Scrapers live under `scrapers/` and run strictly sequentially with polite delays (2.5–4.5s between requests), retry/backoff on `429`/`5xx`, and per-run caps so scheduled GitHub Actions stay lightweight:

- `scrapers/clark_center.py` — Clark Center (US, Europe, Finance) with automatic direct-first + `r.jina.ai` newest-first archive fallback and gentle gradual quote/confidence backfill (`ENRICH_LIMIT`)
- `scrapers/esa_au.py` — ESA National Economic Panel (Australia), caching non-Likert poll URLs in `scrapers/esa_non_likert.json` so routine runs only check the index page
- `run_scrapers.py` — Orchestrator running each source independently (`python run_scrapers.py --sources clark,esa`)
- `build_site.py` — Generates the standalone static site at `docs/index.html`

## Automation

`.github/workflows/updatepolls.yml` runs twice weekly (Monday and Thursday at `08:00 UTC`) to fetch new surveys, gently enrich up to 3 older Clark Center polls with expert quotes and confidence weights, rebuild `docs/index.html`, and push changes to GitHub Pages.
