#!/usr/bin/env python3
"""
Build the static HTML site from polls_data.json.
Outputs to docs/index.html for GitHub Pages.

Consensus labels (maj) are recomputed at page-load time by JS using an 8-tier
system grounded in Delphi-method conventions (70% threshold for "Strong"
consensus; "Lean" tier captures directional plurality below 50%).
"""

import json
import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(SCRIPT_DIR, 'polls_data.json')
OUT_DIR = os.path.join(SCRIPT_DIR, 'docs')


def main():
    with open(DATA_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)

    # Normalize & trim unused fields before embedding
    for s in data:
        for q in s.get('questions', []):
            q.pop('votes', None)
        if not s.get('topic'):
            s.pop('topic', None)
        if not s.get('panel'):
            s['panel'] = 'US'
        if not s.get('source'):
            s['source'] = 'Clark Center' if 'kentclarkcenter.org' in s.get('url', '') else 'Partner Panel'

    data_json = json.dumps(data, separators=(',', ':'), ensure_ascii=False)
    html = build_html(data_json)

    os.makedirs(OUT_DIR, exist_ok=True)
    out_path = os.path.join(OUT_DIR, 'index.html')
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(html)
    print(f'Built {out_path} ({len(html)} bytes, {len(data)} surveys)')


def build_html(data_json):
    return (
        r'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Global Economist Consensus Database</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Source+Serif+4:opsz,wght@8..60,500;8..60,600;8..60,700&display=swap" rel="stylesheet">
<style>
:root {
  --bg: #f7f8fa;
  --surface: #ffffff;
  --surface-subtle: #f1f3f6;
  --ink: #111827;
  --ink-muted: #4b5563;
  --border: #e2e6ec;
  --border-strong: #c8d0db;
  --accent: #1d4e89;
  --accent-hover: #143a68;
  --accent-tint: #eef4fb;

  --sa: #14532d;
  --a: #2b7a4b;
  --u: #b47808;
  --d: #b91c1c;
  --sd: #7f1d1d;
  --no: #9ca3af;

  --text-lg: 1.1875rem;
  --text-base: 0.9375rem;
  --text-sm: 0.8125rem;

  --ease: cubic-bezier(0.22, 1, 0.36, 1);
}

*, *::before, *::after {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}

html {
  background: var(--bg);
  color: var(--ink);
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
  font-size: 16px;
  line-height: 1.55;
  -webkit-font-smoothing: antialiased;
}

body {
  min-height: 100vh;
  background: var(--bg);
  font-variant-numeric: tabular-nums;
}

a {
  color: var(--accent);
  text-decoration: none;
  transition: color 160ms var(--ease);
}

a:hover {
  color: var(--accent-hover);
  text-decoration: underline;
}

/* Single-line editorial masthead */
.masthead {
  position: sticky;
  top: 0;
  z-index: 100;
  background: rgba(255, 255, 255, 0.96);
  backdrop-filter: blur(8px);
  border-bottom: 1px solid var(--border);
}

.masthead-inner {
  max-width: 1080px;
  margin: 0 auto;
  padding: 0.85rem 1.5rem;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1.5rem;
}

.brand {
  font-family: 'Source Serif 4', Georgia, serif;
  font-size: 1.45rem;
  font-weight: 700;
  letter-spacing: -0.025em;
  color: var(--ink);
  white-space: nowrap;
  text-decoration: none;
}

.brand:hover {
  color: var(--ink);
  text-decoration: none;
}

.nav-links {
  display: flex;
  align-items: center;
  gap: 1.75rem;
}

.nav-link {
  background: none;
  border: none;
  padding: 0.35rem 0;
  font-family: 'Inter', sans-serif;
  font-size: var(--text-base);
  font-weight: 500;
  color: var(--ink-muted);
  cursor: pointer;
  position: relative;
  transition: color 160ms var(--ease);
  white-space: nowrap;
}

.nav-link:hover {
  color: var(--ink);
}

.nav-link.active {
  color: var(--ink);
  font-weight: 600;
}

.nav-link.active::after {
  content: '';
  position: absolute;
  left: 0;
  right: 0;
  bottom: -0.88rem;
  height: 2px;
  background: var(--accent);
}

.masthead-meta {
  font-size: var(--text-sm);
  color: var(--ink-muted);
  white-space: nowrap;
}

/* Main sheet layout */
.container {
  max-width: 1080px;
  margin: 0 auto;
  padding: 1.5rem 1.5rem 4rem;
}

.page {
  display: none;
}

.page.active {
  display: block;
}

/* Opening header line (compact, immediate content below) */
.page-head {
  padding-bottom: 1.25rem;
  border-bottom: 1px solid var(--border);
  margin-bottom: 1.25rem;
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 1rem;
  flex-wrap: wrap;
}

.page-head h1 {
  font-family: 'Source Serif 4', Georgia, serif;
  font-size: clamp(1.65rem, 2.8vw, 2.15rem);
  font-weight: 700;
  letter-spacing: -0.025em;
  line-height: 1.15;
  color: var(--ink);
}

.page-head p {
  font-size: var(--text-base);
  color: var(--ink-muted);
  max-width: 62ch;
}

/* Workspace toolbar (non-button controls: search, selects, checkbox) */
.toolbar {
  display: grid;
  grid-template-columns: minmax(260px, 2fr) repeat(3, minmax(140px, auto));
  gap: 0.75rem;
  align-items: center;
  margin-bottom: 0.9rem;
}

.search-wrap {
  position: relative;
}

.search-input {
  width: 100%;
  height: 40px;
  padding: 0 0.9rem;
  border: 1px solid var(--border-strong);
  border-radius: 6px;
  background: var(--surface);
  color: var(--ink);
  font-family: 'Inter', sans-serif;
  font-size: var(--text-base);
  transition: border-color 160ms var(--ease), box-shadow 160ms var(--ease);
}

.search-input::placeholder {
  color: #6b7280;
}

.search-input:focus {
  outline: none;
  border-color: var(--accent);
  box-shadow: 0 0 0 3px var(--accent-tint);
}

.ctrl-select {
  height: 40px;
  padding: 0 0.75rem;
  border: 1px solid var(--border-strong);
  border-radius: 6px;
  background: var(--surface);
  color: var(--ink);
  font-family: 'Inter', sans-serif;
  font-size: var(--text-sm);
  font-weight: 500;
  cursor: pointer;
  transition: border-color 160ms var(--ease);
}

.ctrl-select:focus {
  outline: none;
  border-color: var(--accent);
}

.toolbar-sub {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  flex-wrap: wrap;
  padding-bottom: 1rem;
  border-bottom: 1px solid var(--border);
  font-size: var(--text-sm);
  color: var(--ink-muted);
}

.toolbar-sub-right {
  display: flex;
  align-items: center;
  gap: 1.25rem;
  flex-wrap: wrap;
}

.check-label {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  cursor: pointer;
  color: var(--ink-muted);
  font-size: var(--text-sm);
  user-select: none;
}

.check-label input {
  width: 15px;
  height: 15px;
  accent-color: var(--accent);
  cursor: pointer;
}

.per-page-inline {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
}

.per-page-inline select {
  height: 30px;
  padding: 0 0.45rem;
  border: 1px solid var(--border-strong);
  border-radius: 5px;
  background: var(--surface);
  color: var(--ink);
  font-family: 'Inter', sans-serif;
  font-size: var(--text-sm);
  cursor: pointer;
}

/* Editorial poll list sheet */
.sheet {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 8px;
  margin-top: 1.25rem;
}

.poll-row {
  padding: 1.6rem 1.75rem;
  border-bottom: 1px solid var(--border);
  transition: background-color 180ms var(--ease);
}

.poll-row:last-child {
  border-bottom: none;
}

.poll-row.highlighted {
  background: var(--accent-tint);
}

.poll-header {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 1rem;
  flex-wrap: wrap;
  margin-bottom: 0.35rem;
}

.poll-title {
  font-family: 'Source Serif 4', Georgia, serif;
  font-size: var(--text-lg);
  font-weight: 600;
  line-height: 1.3;
  letter-spacing: -0.01em;
  color: var(--ink);
}

.poll-title a {
  color: var(--ink);
}

.poll-title a:hover {
  color: var(--accent);
  text-decoration: none;
}

.poll-meta {
  font-size: var(--text-sm);
  color: var(--ink-muted);
  line-height: 1.45;
}

.panel-name {
  font-weight: 600;
  color: var(--ink);
}

.poll-links {
  display: flex;
  align-items: center;
  gap: 1rem;
  flex-wrap: wrap;
  font-size: var(--text-sm);
  color: var(--ink-muted);
  margin-bottom: 1rem;
}

.poll-links a {
  color: var(--ink-muted);
}

.poll-links a:hover {
  color: var(--accent);
}

.copy-link-btn {
  background: none;
  border: none;
  padding: 0;
  font-family: 'Inter', sans-serif;
  font-size: var(--text-sm);
  color: var(--ink-muted);
  cursor: pointer;
  transition: color 160ms var(--ease);
}

.copy-link-btn:hover {
  color: var(--accent);
  text-decoration: underline;
}

.question-item {
  padding-top: 1.1rem;
  margin-top: 1.1rem;
  border-top: 1px solid var(--surface-subtle);
}

.question-item:first-of-type {
  padding-top: 0;
  margin-top: 0;
  border-top: none;
}

.q-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 0.75rem;
  flex-wrap: wrap;
  margin-bottom: 0.35rem;
  font-size: var(--text-sm);
}

.q-label {
  font-weight: 600;
  color: var(--ink-muted);
}

.verdict {
  font-weight: 600;
  font-size: var(--text-sm);
}

.verdict-strong-agree { color: var(--sa); }
.verdict-agree { color: var(--a); }
.verdict-lean-agree { color: var(--a); }
.verdict-lean-disagree { color: var(--d); }
.verdict-disagree { color: var(--d); }
.verdict-strong-disagree { color: var(--sd); }
.verdict-uncertain { color: var(--u); }
.verdict-mixed { color: var(--ink-muted); }
.verdict-na { color: var(--ink-muted); }
.verdict-categorical { color: var(--accent); }
.verdict-open { color: var(--ink-muted); }

.q-statement {
  font-size: var(--text-base);
  color: var(--ink);
  line-height: 1.55;
  max-width: 78ch;
  margin-bottom: 0.75rem;
  overflow-wrap: anywhere;
}

/* Stacked consensus bar */
.bar-track {
  display: flex;
  height: 24px;
  border-radius: 4px;
  overflow: hidden;
  background: var(--surface-subtle);
  margin-bottom: 0.45rem;
}

.bar-seg {
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: var(--text-sm);
  font-weight: 600;
  color: #ffffff;
  min-width: 0;
  white-space: nowrap;
  overflow: hidden;
}

.bar-seg.sa { background: var(--sa); }
.bar-seg.a { background: var(--a); }
.bar-seg.u { background: var(--u); }
.bar-seg.d { background: var(--d); }
.bar-seg.sd { background: var(--sd); }
.bar-seg.no { background: var(--no); color: #111827; }

.bar-footer {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 0.75rem;
  flex-wrap: wrap;
  font-size: var(--text-sm);
  color: var(--ink-muted);
}

.bar-legend {
  display: flex;
  gap: 0.85rem;
  flex-wrap: wrap;
}

.legend-item {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
}

.legend-dot {
  width: 8px;
  height: 8px;
  border-radius: 2px;
  flex-shrink: 0;
}

.legend-dot.sa { background: var(--sa); }
.legend-dot.a { background: var(--a); }
.legend-dot.u { background: var(--u); }
.legend-dot.d { background: var(--d); }
.legend-dot.sd { background: var(--sd); }
.legend-dot.no { background: var(--no); }

/* Categorical / multi-choice horizontal ranked bars */
.cat-list {
  display: flex;
  flex-direction: column;
  gap: 0.55rem;
  margin-bottom: 0.5rem;
}

.cat-row {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.cat-row-head {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 0.75rem;
  font-size: var(--text-sm);
}

.cat-label {
  color: var(--ink);
  font-weight: 500;
  overflow-wrap: anywhere;
}

.cat-row.is-top .cat-label {
  font-weight: 600;
}

.cat-val {
  color: var(--ink-muted);
  white-space: nowrap;
  flex-shrink: 0;
}

.cat-track {
  height: 8px;
  border-radius: 4px;
  background: var(--surface-subtle);
  overflow: hidden;
}

.cat-fill {
  height: 100%;
  border-radius: 4px;
  background: #64748b;
}

.cat-row.is-top .cat-fill {
  background: var(--accent);
}

.open-meta {
  font-size: var(--text-sm);
  color: var(--ink-muted);
  margin-bottom: 0.25rem;
}

.history-strip {
  margin-top: 0.45rem;
  font-size: var(--text-sm);
  color: var(--ink-muted);
  line-height: 1.45;
}

.history-strip strong {
  color: var(--ink);
  font-weight: 600;
}

/* 1-5 mean rating scale bar (diverging from 3.00 neutral midpoint) */
.rating-wrap {
  margin-top: 0.25rem;
}

.rating-scale-labels {
  display: flex;
  justify-content: space-between;
  font-size: var(--text-sm);
  color: var(--ink-muted);
  margin-bottom: 0.3rem;
}

.rating-track {
  position: relative;
  height: 12px;
  border-radius: 6px;
  background: var(--surface-subtle);
  border: 1px solid var(--border);
  overflow: hidden;
}

.rating-mid {
  position: absolute;
  left: 50%;
  top: 0;
  bottom: 0;
  width: 2px;
  background: var(--border-strong);
  transform: translateX(-1px);
  z-index: 2;
}

.rating-fill {
  position: absolute;
  top: 0;
  bottom: 0;
  z-index: 1;
}

.rating-fill.is-agree {
  background: var(--a);
}

.rating-fill.is-disagree {
  background: var(--d);
}

.rating-fill.is-mixed {
  background: var(--u);
}

.rating-breakdown {
  margin-top: 0.45rem;
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 0.35rem 1rem;
  font-size: var(--text-sm);
  color: var(--ink-muted);
}

.rating-breakdown strong {
  color: var(--ink);
  font-weight: 600;
}

/* Expert quotes disclosure (hairline split, no card-in-card cages) */
.quotes-details {
  margin-top: 0.75rem;
}

.quotes-summary {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  font-size: var(--text-sm);
  font-weight: 500;
  color: var(--accent);
  cursor: pointer;
  list-style: none;
  user-select: none;
}

.quotes-summary::-webkit-details-marker {
  display: none;
}

.quotes-summary:hover {
  color: var(--accent-hover);
  text-decoration: underline;
}

.quotes-columns {
  margin-top: 0.7rem;
  padding-top: 0.75rem;
  border-top: 1px solid var(--border);
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 1.25rem;
}

.quote-col-head {
  font-size: var(--text-sm);
  font-weight: 600;
  color: var(--ink);
  margin-bottom: 0.5rem;
}

.quote-entry {
  padding-left: 0.85rem;
  border-left: 2px solid var(--border-strong);
  margin-bottom: 0.75rem;
}

.quote-entry:last-child {
  margin-bottom: 0;
}

.quote-entry.agree-side {
  border-left-color: var(--a);
}

.quote-entry.other-side {
  border-left-color: var(--d);
}

.quote-entry.uncertain-side {
  border-left-color: var(--u);
}

.quote-entry.neutral-side {
  border-left-color: var(--accent);
}

.quote-text {
  font-size: var(--text-base);
  color: var(--ink);
  line-height: 1.5;
  margin-bottom: 0.25rem;
  overflow-wrap: anywhere;
}

.quote-attr {
  font-size: var(--text-sm);
  color: var(--ink-muted);
}

.show-all-quotes-btn {
  margin-top: 0.65rem;
  background: none;
  border: none;
  padding: 0;
  font-family: 'Inter', sans-serif;
  font-size: var(--text-sm);
  font-weight: 500;
  color: var(--accent);
  cursor: pointer;
}

.show-all-quotes-btn:hover {
  color: var(--accent-hover);
  text-decoration: underline;
}

/* Primary action button */
.primary-btn {
  display: block;
  margin: 1.5rem auto 0;
  padding: 0.7rem 1.75rem;
  background: var(--accent);
  color: #ffffff;
  border: none;
  border-radius: 6px;
  font-family: 'Inter', sans-serif;
  font-size: var(--text-base);
  font-weight: 600;
  cursor: pointer;
  transition: background-color 160ms var(--ease);
}

.primary-btn:hover {
  background: var(--accent-hover);
}

/* Insights & Compare sections */
.section-block {
  margin-top: 2.25rem;
}

.section-block:first-child {
  margin-top: 0;
}

.section-heading {
  font-family: 'Source Serif 4', Georgia, serif;
  font-size: 1.45rem;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: var(--ink);
  margin-bottom: 0.3rem;
}

.section-desc {
  font-size: var(--text-base);
  color: var(--ink-muted);
  margin-bottom: 1rem;
  max-width: 65ch;
}

.metrics-strip {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 8px;
  overflow: hidden;
  margin-bottom: 1.25rem;
}

.metric-cell {
  padding: 1.1rem 1.25rem;
  border-right: 1px solid var(--border);
  border-bottom: 1px solid var(--border);
}

.metric-num {
  font-family: 'Source Serif 4', Georgia, serif;
  font-size: 1.75rem;
  font-weight: 700;
  line-height: 1.15;
  color: var(--ink);
}

.metric-lbl {
  font-size: var(--text-sm);
  color: var(--ink-muted);
  margin-top: 0.2rem;
}

.methodology {
  padding: 1rem 1.25rem;
  background: var(--surface-subtle);
  border-left: 3px solid var(--accent);
  border-radius: 0 6px 6px 0;
  font-size: var(--text-sm);
  color: var(--ink-muted);
  margin-bottom: 1.5rem;
}

.methodology strong {
  color: var(--ink);
}

.empty-state {
  padding: 2.5rem 1.5rem;
  text-align: center;
  color: var(--ink-muted);
  font-size: var(--text-base);
}

@media (max-width: 860px) {
  .toolbar {
    grid-template-columns: 1fr 1fr;
  }
  .search-wrap {
    grid-column: 1 / -1;
  }
  .masthead-meta {
    display: none;
  }
}

@media (max-width: 640px) {
  .masthead-inner {
    padding: 0.7rem 1rem 0.65rem;
    flex-direction: column;
    align-items: flex-start;
    gap: 0.45rem;
  }
  .brand {
    font-size: 1.2rem;
  }
  .nav-links {
    gap: 1.25rem;
    width: 100%;
  }
  .nav-link.active::after {
    bottom: -0.68rem;
  }
  .container {
    padding: 1rem 1rem 3rem;
  }
  .toolbar {
    grid-template-columns: 1fr;
  }
  .poll-row {
    padding: 1.2rem 1rem;
  }
}

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    transition: none !important;
    animation: none !important;
  }
}
</style>
</head>
<body>

<header class="masthead">
  <div class="masthead-inner">
    <a href="#top" class="brand" id="brand-home">Economist Consensus</a>
    <nav class="nav-links" aria-label="Primary">
      <button type="button" class="nav-link active" data-page="polls">Polls</button>
      <button type="button" class="nav-link" data-page="insights">Insights</button>
    </nav>
    <div class="masthead-meta" id="masthead-meta">Loading archive...</div>
  </div>
</header>

<main class="container" id="top">
  <!-- POLLS WORKSPACE -->
  <section class="page active" id="page-polls">
    <div class="page-head">
      <h1>Global economist consensus database</h1>
      <p>Searchable archive of Clark Center (US, Europe, Finance) and FT-Booth policy polls alongside UK, Germany, Switzerland, Australia, New Zealand, and AEA economist panels.</p>
    </div>

    <div class="toolbar">
      <div class="search-wrap">
        <input type="search" class="search-input" id="search" aria-label="Search polls" placeholder="Search topics, statements, or quotes">
      </div>
      <select class="ctrl-select" id="panel-select" aria-label="Filter by panel">
        <option value="all">All panels</option>
        <option value="US">US (Clark Center)</option>
        <option value="Europe">Europe (Clark Center)</option>
        <option value="Finance">Finance (Clark Center)</option>
        <option value="FT-Booth Macro">FT-Booth Policy (US Macro Panel)</option>
        <option value="AEA Survey">AEA Policy Surveys (1990-2021)</option>
        <option value="UK">UK (CfM-NIESR)</option>
        <option value="Germany">Germany (ifo-F.A.Z. Ökonomenpanel)</option>
        <option value="Switzerland">Switzerland (KOF-NZZ ETH Zurich)</option>
        <option value="Australia">Australia (ESA National Panel)</option>
        <option value="New Zealand">New Zealand (NZEES)</option>
      </select>
      <select class="ctrl-select" id="consensus-select" aria-label="Filter by consensus">
        <option value="all">Any format or consensus</option>
        <option value="agree">Agreement</option>
        <option value="disagree">Disagreement</option>
        <option value="mixed">Uncertain or mixed</option>
        <option value="nonlikert">Multi-choice or open-ended</option>
      </select>
      <select class="ctrl-select" id="sort-select" aria-label="Sort polls">
        <option value="newest">Newest first</option>
        <option value="oldest">Oldest first</option>
        <option value="random">Shuffle</option>
      </select>
    </div>

    <div class="toolbar-sub">
      <div id="result-count">Showing polls</div>
      <div class="toolbar-sub-right">
        <label class="check-label">
          <input type="checkbox" id="quotes-only">
          <span>With expert quotes</span>
        </label>
        <div class="per-page-inline">
          <label for="per-page">Show</label>
          <select id="per-page">
            <option value="15">15</option>
            <option value="30" selected>30</option>
            <option value="60">60</option>
            <option value="9999">All</option>
          </select>
        </div>
      </div>
    </div>

    <div class="sheet" id="grid"></div>
    <button type="button" class="primary-btn" id="load-more" style="display:none">Load more polls</button>
  </section>

  <!-- INSIGHTS -->
  <section class="page" id="page-insights">
    <div class="page-head">
      <h1>Consensus insights</h1>
      <p>Where senior economists agree most strongly, disagree most sharply, and remain divided.</p>
    </div>
    <div id="insights-content"></div>
  </section>
</main>

<script>
const DATA = '''
        + data_json
        + r''';

function slugify(d) {
  const base = (d.panel + '-' + d.title).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
  return base || 'poll';
}

function escapeHtml(s) {
  return String(s || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function computeMajFromPcts(p_sa, p_a, p_u, p_d, p_sd, p_no) {
  const substantive = (p_sa || 0) + (p_a || 0) + (p_u || 0) + (p_d || 0) + (p_sd || 0);
  if (substantive <= 0) return 'N/A';
  const ag = 100 * ((p_sa || 0) + (p_a || 0)) / substantive;
  const dg = 100 * ((p_sd || 0) + (p_d || 0)) / substantive;
  const u = 100 * (p_u || 0) / substantive;
  if (ag >= 70) return 'Strong Agree';
  if (dg >= 70) return 'Strong Disagree';
  if (ag >= 50) return 'Agree';
  if (dg >= 50) return 'Disagree';
  if (ag >= 40 && (ag - dg) >= 20) return 'Lean Agree';
  if (dg >= 40 && (dg - ag) >= 20) return 'Lean Disagree';
  if (u >= 40 && u > ag && u > dg) return 'Uncertain';
  return 'Mixed';
}

function computeMaj(c) {
  if (!c || !c.total) return 'N/A';
  const active = (c.total || 0) - (c.dna || 0) - (c.no || 0);
  if (active <= 0) return 'N/A';
  const ag = 100 * ((c.sa || 0) + (c.a || 0)) / active;
  const dg = 100 * ((c.sd || 0) + (c.d || 0)) / active;
  const u = 100 * (c.u || 0) / active;
  if (ag >= 70) return 'Strong Agree';
  if (dg >= 70) return 'Strong Disagree';
  if (ag >= 50) return 'Agree';
  if (dg >= 50) return 'Disagree';
  if (ag >= 40 && (ag - dg) >= 20) return 'Lean Agree';
  if (dg >= 40 && (dg - ag) >= 20) return 'Lean Disagree';
  if (u >= 40 && u > ag && u > dg) return 'Uncertain';
  return 'Mixed';
}

function parseDate(s) {
  if (!s) return new Date(2000, 0, 1);
  const d = new Date(s);
  return isNaN(d.getTime()) ? new Date(2000, 0, 1) : d;
}

const usedSlugs = new Set();
DATA.forEach(d => {
  let sl = slugify(d);
  let k = 2;
  while (usedSlugs.has(sl)) { sl = slugify(d) + '-' + k++; }
  usedSlugs.add(sl);
  d._slug = sl;
  d.questions.forEach(q => {
    if (q.consensus) q.consensus.maj = computeMaj(q.consensus);
  });
});

DATA.sort((a, b) => parseDate(b.date) - parseDate(a.date));

const totalQuestions = DATA.reduce((s, d) => s + d.questions.length, 0);
const distinctPanels = new Set(DATA.map(d => d.panel)).size;
document.getElementById('masthead-meta').textContent = `${DATA.length} surveys · ${totalQuestions} questions · ${distinctPanels} panels`;

// Navigation
let insightsBuilt = false;

function activatePage(pageId) {
  document.querySelectorAll('.nav-link').forEach(btn => btn.classList.toggle('active', btn.dataset.page === pageId));
  document.querySelectorAll('.page').forEach(p => p.classList.toggle('active', p.id === 'page-' + pageId));
  if (pageId === 'insights' && !insightsBuilt) buildInsights();
}

document.querySelectorAll('.nav-link').forEach(btn => {
  btn.addEventListener('click', () => activatePage(btn.dataset.page));
});

document.getElementById('brand-home').addEventListener('click', e => {
  e.preventDefault();
  activatePage('polls');
  window.scrollTo({ top: 0, behavior: 'smooth' });
});

const VERDICT_CLASS = {
  'Strong Agree': 'verdict-strong-agree',
  'Agree': 'verdict-agree',
  'Lean Agree': 'verdict-lean-agree',
  'Lean Disagree': 'verdict-lean-disagree',
  'Disagree': 'verdict-disagree',
  'Strong Disagree': 'verdict-strong-disagree',
  'Uncertain': 'verdict-uncertain',
  'Mixed': 'verdict-mixed',
  'N/A': 'verdict-na',
};

function majBucket(maj) {
  if (maj === 'Strong Agree' || maj === 'Agree' || maj === 'Lean Agree') return 'agree';
  if (maj === 'Strong Disagree' || maj === 'Disagree' || maj === 'Lean Disagree') return 'disagree';
  if (maj === 'Uncertain' || maj === 'Mixed') return 'mixed';
  return 'other';
}

function renderBar(stats, totalRespondents) {
  if (!stats) return '';
  const segs = [
    { k: 'sa', p: stats.p_sa || 0, l: 'Strongly agree' },
    { k: 'a', p: stats.p_a || 0, l: 'Agree' },
    { k: 'u', p: stats.p_u || 0, l: 'Uncertain' },
    { k: 'd', p: stats.p_d || 0, l: 'Disagree' },
    { k: 'sd', p: stats.p_sd || 0, l: 'Strongly disagree' },
    { k: 'no', p: stats.p_no || 0, l: 'No opinion' },
  ].filter(s => s.p > 0);

  const bar = segs.map(s =>
    `<div class="bar-seg ${s.k}" style="flex:${s.p}" title="${s.l}: ${s.p}%">${s.p >= 9 ? Math.round(s.p) + '%' : ''}</div>`
  ).join('');

  const legend = segs.map(s =>
    `<span class="legend-item"><span class="legend-dot ${s.k}"></span>${s.l} ${s.p}%</span>`
  ).join('');

  return `<div class="bar-track">${bar}</div>
    <div class="bar-footer"><div class="bar-legend">${legend}</div><span>${totalRespondents} respondents</span></div>`;
}

function renderCategorical(q) {
  const opts = (q.options || []).slice(0, 8);
  if (!opts.length) return '';
  const maxPct = Math.max(...opts.map(o => o.pct || 0), 1);
  const rows = opts.map((o, idx) => {
    const width = Math.max(2, Math.round((o.pct / maxPct) * 100));
    const valStr = o.count != null ? `${o.pct}% (${o.count})` : `${o.pct}%`;
    return `<div class="cat-row${idx === 0 ? ' is-top' : ''}">
      <div class="cat-row-head">
        <span class="cat-label">${escapeHtml(o.label)}</span>
        <span class="cat-val">${escapeHtml(valStr)}</span>
      </div>
      <div class="cat-track"><div class="cat-fill" style="width:${width}%"></div></div>
    </div>`;
  }).join('');
  const note = q.multiSelect
    ? `${q.total || 0} respondents · multiple selections allowed`
    : `${q.total || 0} respondents`;
  return `<div class="cat-list">${rows}</div><div class="bar-footer"><span></span><span>${note}</span></div>`;
}

function renderProviso(q) {
  const p = q.proviso;
  if (!p) return '';
  const segs = [
    { k: 'sa', p: p.p_a || 0, l: 'Agree' },
    { k: 'a', p: p.p_ap || 0, l: 'Agree with proviso' },
    { k: 'd', p: p.p_d || 0, l: 'Disagree' },
  ].filter(s => s.p > 0);

  const bar = segs.map(s =>
    `<div class="bar-seg ${s.k}" style="flex:${s.p}" title="${s.l}: ${s.p}%">${s.p >= 9 ? Math.round(s.p) + '%' : ''}</div>`
  ).join('');

  const legend = segs.map(s =>
    `<span class="legend-item"><span class="legend-dot ${s.k}"></span>${s.l} ${s.p}%</span>`
  ).join('');

  let histHtml = '';
  if (q.history && q.history.length > 1) {
    const pts = q.history.map(h => `${h.year}: ${h.ag}%`).join(' · ');
    histHtml = `<div class="history-strip"><strong>Historical agreement (incl. provisos):</strong> ${escapeHtml(pts)}</div>`;
  }

  return `<div class="bar-track">${bar}</div>
    <div class="bar-footer"><div class="bar-legend">${legend}</div><span>${(q.total || 0).toLocaleString()} respondents</span></div>
    ${histHtml}`;
}

function renderRating(q) {
  const r = q.rating;
  if (!r) return '';
  const min = r.min || 1;
  const max = r.max || 5;
  const mid = r.mid || 3;
  const posPct = Math.max(0, Math.min(100, ((r.mean - min) / (max - min)) * 100));
  const midPct = ((mid - min) / (max - min)) * 100;
  const left = Math.min(posPct, midPct);
  const width = Math.max(2, Math.abs(posPct - midPct));
  const fillCls = r.mean >= 3.35 ? 'is-agree' : (r.mean <= 2.65 ? 'is-disagree' : 'is-mixed');

  const parts = (r.breakdown || []).map(b => `${escapeHtml(b.group.split(' ')[0])} ${b.mean.toFixed(2)}`).join(' · ');
  return `<div class="rating-wrap">
    <div class="rating-scale-labels">
      <span>1.00 Strongly disagree</span>
      <span>3.00 Neutral</span>
      <span>5.00 Strongly agree</span>
    </div>
    <div class="rating-track" title="Mean score: ${r.mean.toFixed(2)} / 5.00">
      <div class="rating-mid"></div>
      <div class="rating-fill ${fillCls}" style="left:${left.toFixed(1)}%;width:${width.toFixed(1)}%"></div>
    </div>
    <div class="rating-breakdown">
      <span><strong>Mean ${r.mean.toFixed(2)} / 5.00</strong>${parts ? ' · By party: ' + parts : ''}</span>
      <span>${q.total || 0} respondents</span>
    </div>
  </div>`;
}

const openQuotes = new Set();
const expandedAllQuotes = new Set();

function renderQuotes(quotes, qKey, isNonLikert = false) {
  if (!quotes || !quotes.length) return '';
  const showAll = expandedAllQuotes.has(qKey);

  function renderQuoteCard(q, forceNeutral = false) {
    let sideClass = 'neutral-side';
    if (!forceNeutral) {
      sideClass = (q.vote === 'Strongly Agree' || q.vote === 'Agree')
        ? 'agree-side'
        : (q.vote === 'Uncertain' ? 'uncertain-side' : 'other-side');
    }
    const parts = [escapeHtml(q.author)];
    if (q.affil) parts.push(escapeHtml(q.affil));
    if (q.vote) parts.push(escapeHtml(q.vote));
    return `<div class="quote-entry ${sideClass}">
      <div class="quote-text">"${escapeHtml(q.text)}"</div>
      <div class="quote-attr">${parts.join(' · ')}</div>
    </div>`;
  }

  let cols = '';
  let hiddenCount = 0;

  if (isNonLikert) {
    const visible = showAll ? quotes : quotes.slice(0, 6);
    hiddenCount = quotes.length - visible.length;
    const mid = Math.ceil(visible.length / 2);
    const left = visible.slice(0, mid);
    const right = visible.slice(mid);
    cols = `<div>${left.map(q => renderQuoteCard(q, true)).join('')}</div>`
      + (right.length ? `<div>${right.map(q => renderQuoteCard(q, true)).join('')}</div>` : '');
  } else {
    const agreeAll = quotes.filter(q => q.vote === 'Strongly Agree' || q.vote === 'Agree');
    const otherAll = quotes.filter(q => q.vote !== 'Strongly Agree' && q.vote !== 'Agree');
    const agreeQuotes = showAll ? agreeAll : agreeAll.slice(0, 3);
    const otherQuotes = showAll ? otherAll : otherAll.slice(0, 3);
    hiddenCount = (agreeAll.length - agreeQuotes.length) + (otherAll.length - otherQuotes.length);
    if (agreeQuotes.length) {
      cols += `<div><div class="quote-col-head">Agreeing perspectives (${agreeAll.length})</div>${agreeQuotes.map(q => renderQuoteCard(q, false)).join('')}</div>`;
    }
    if (otherQuotes.length) {
      cols += `<div><div class="quote-col-head">Disagreeing or uncertain (${otherAll.length})</div>${otherQuotes.map(q => renderQuoteCard(q, false)).join('')}</div>`;
    }
  }

  const summaryLabel = isNonLikert ? `Expert responses (${quotes.length})` : `Expert quotes (${quotes.length})`;
  const toggleMore = hiddenCount > 0
    ? `<button type="button" class="show-all-quotes-btn" data-expand-quotes="${qKey}">Show all ${quotes.length} responses (+${hiddenCount} more)</button>`
    : (showAll && quotes.length > 6 ? `<button type="button" class="show-all-quotes-btn" data-collapse-quotes="${qKey}">Show fewer</button>` : '');

  const isOpen = openQuotes.has(qKey) ? ' open' : '';
  return `<details class="quotes-details" data-qkey="${qKey}"${isOpen}>
    <summary class="quotes-summary">${summaryLabel}</summary>
    <div class="quotes-columns">${cols}</div>
    ${toggleMore}
  </details>`;
}

function shuffle(arr) {
  const a = [...arr];
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

// State
let panelFilter = 'all';
let consensusFilter = 'all';
let searchTerm = '';
let sortMode = 'newest';
let quotesOnly = false;
let perPage = 30;
let showCount = 30;
let displayOrder = [...Array(DATA.length).keys()];

function applySort() {
  if (sortMode === 'newest') displayOrder.sort((a, b) => parseDate(DATA[b].date) - parseDate(DATA[a].date));
  else if (sortMode === 'oldest') displayOrder.sort((a, b) => parseDate(DATA[a].date) - parseDate(DATA[b].date));
  else if (sortMode === 'random') displayOrder = shuffle(displayOrder);
}
applySort();

function buildSearchMatchers(rawQuery) {
  const q = rawQuery.trim();
  if (!q) return [];
  const tokens = [];
  const phraseRx = /"([^"]+)"|(\S+)/g;
  let m;
  while ((m = phraseRx.exec(q)) !== null) {
    if (m[1]) tokens.push({ exact: true, val: m[1].trim().toLowerCase() });
    else if (m[2]) tokens.push({ exact: false, val: m[2].trim().toLowerCase() });
  }
  return tokens.filter(t => t.val.length > 0).map(t => {
    const esc = t.val.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    if (t.val === 'ai' || t.val === 'a.i.') return /\b(?:ai|a\.i\.)(?=\b|\s|$|[.,;:!?)'"])/i;
    if (t.val === 'us' || t.val === 'u.s.') return /\b(?:us|u\.s\.)(?=\b|\s|$|[.,;:!?)'"])/i;
    if (t.val === 'eu' || t.val === 'e.u.') return /\b(?:eu|e\.u\.)(?=\b|\s|$|[.,;:!?)'"])/i;
    if (t.val === 'uk' || t.val === 'u.k.') return /\b(?:uk|u\.k\.)(?=\b|\s|$|[.,;:!?)'"])/i;
    if (t.exact || t.val.length <= 4) {
      return new RegExp(`\\b${esc}\\b`, 'i');
    }
    return new RegExp(`\\b${esc}`, 'i');
  });
}

function getFiltered() {
  const matchers = buildSearchMatchers(searchTerm);
  const filtered = displayOrder.map(i => DATA[i]).filter(d => {
    if (panelFilter !== 'all' && d.panel !== panelFilter) return false;
    if (quotesOnly && !d.questions.some(q => q.quotes && q.quotes.length > 0)) return false;
    if (consensusFilter !== 'all') {
      if (consensusFilter === 'nonlikert') {
        const ok = d.questions.some(q => q.type === 'categorical' || q.type === 'open' || q.type === 'rating' || (q.options && q.options.length));
        if (!ok) return false;
      } else {
        const ok = d.questions.some(q => {
          const maj = q.consensus ? q.consensus.maj : (q.proviso ? q.proviso.maj : (q.rating ? q.rating.maj : null));
          return maj && majBucket(maj) === consensusFilter;
        });
        if (!ok) return false;
      }
    }
    if (matchers.length) {
      const primaryText = [
        d.title,
        d.panel,
        d.source || '',
        (d.topics || []).join(' '),
        ...d.questions.map(q => q.text || ''),
        ...d.questions.flatMap(q => (q.options || []).map(o => o.label)),
      ].join(' ');
      const quoteText = d.questions.flatMap(q => (q.quotes || []).map(qt => qt.author + ' ' + qt.text)).join(' ');
      const fullText = primaryText + ' ' + quoteText;
      if (!matchers.every(rx => rx.test(fullText))) return false;
      d._searchTier = matchers.every(rx => rx.test(primaryText)) ? 0 : 1;
    } else {
      d._searchTier = 0;
    }
    return true;
  });
  if (matchers.length) {
    filtered.sort((a, b) => a._searchTier - b._searchTier);
  }
  return filtered;
}

function renderPolls(highlightSlug = '') {
  const items = getFiltered();
  if (highlightSlug) {
    const idx = items.findIndex(d => d._slug === highlightSlug);
    if (idx >= showCount) showCount = idx + 1;
  }
  const showing = items.slice(0, showCount);
  const quotesCount = items.filter(d => d.questions.some(q => q.quotes && q.quotes.length)).length;
  document.getElementById('result-count').textContent =
    `Showing ${showing.length} of ${items.length} matching polls (${quotesCount} with expert quotes)`;

  const grid = document.getElementById('grid');
  if (!showing.length) {
    grid.innerHTML = '<div class="empty-state">No polls match the current filters. Try clearing your search or panel filter.</div>';
    document.getElementById('load-more').style.display = 'none';
    return;
  }

  grid.innerHTML = showing.map(d => {
    const wa = 'https://web.archive.org/web/' + encodeURIComponent(d.url);
    const topicsStr = (d.topics && d.topics.length) ? ' · ' + d.topics.slice(0, 2).join(', ') : '';
    const qsHtml = d.questions.map((q, qIdx) => {
      if (q.type === 'proviso' && q.proviso) {
        const verdict = q.proviso.maj || 'Mixed';
        const vCls = VERDICT_CLASS[verdict] || 'verdict-mixed';
        return `<div class="question-item">
          <div class="q-head">
            <span class="q-label">${escapeHtml(q.label || 'Proposition')}</span>
            <span class="verdict ${vCls}">${escapeHtml(verdict)}</span>
          </div>
          <div class="q-statement">${escapeHtml(q.text || 'Question text unavailable')}</div>
          ${renderProviso(q)}
          ${renderQuotes(q.quotes, `${d._slug}-${qIdx}`, false)}
        </div>`;
      }
      if (q.type === 'rating' && q.rating) {
        const verdict = `${q.rating.maj || 'Mixed'} (${q.rating.mean.toFixed(2)}/5)`;
        const vCls = VERDICT_CLASS[q.rating.maj] || 'verdict-mixed';
        return `<div class="question-item">
          <div class="q-head">
            <span class="q-label">${escapeHtml(q.label || 'Proposition')}</span>
            <span class="verdict ${vCls}">${escapeHtml(verdict)}</span>
          </div>
          <div class="q-statement">${escapeHtml(q.text || 'Question text unavailable')}</div>
          ${renderRating(q)}
          ${renderQuotes(q.quotes, `${d._slug}-${qIdx}`, true)}
        </div>`;
      }
      const isCat = q.type === 'categorical' || (q.options && q.options.length > 0);
      const isOpen = q.type === 'open' && !isCat && !q.consensus;
      if (isCat) {
        const topLbl = q.options && q.options[0] ? q.options[0].label : 'Multi-choice';
        const shortTop = topLbl.length > 42 ? topLbl.slice(0, 42) + '...' : topLbl;
        const verdictText = q.multiSelect ? `Multi-select · Top: ${shortTop}` : `Top choice: ${shortTop}`;
        return `<div class="question-item">
          <div class="q-head">
            <span class="q-label">${escapeHtml(q.label || 'Policy choice')}</span>
            <span class="verdict verdict-categorical">${escapeHtml(verdictText)}</span>
          </div>
          <div class="q-statement">${escapeHtml(q.text || 'Question text unavailable')}</div>
          ${renderCategorical(q)}
          ${renderQuotes(q.quotes, `${d._slug}-${qIdx}`, true)}
        </div>`;
      }
      if (isOpen) {
        return `<div class="question-item">
          <div class="q-head">
            <span class="q-label">${escapeHtml(q.label || 'Open-ended panel poll')}</span>
            <span class="verdict verdict-open">${q.total || (q.quotes ? q.quotes.length : 0)} panel responses</span>
          </div>
          <div class="q-statement">${escapeHtml(q.text || 'Question text unavailable')}</div>
          ${renderQuotes(q.quotes, `${d._slug}-${qIdx}`, true)}
        </div>`;
      }
      const stats = q.consensus;
      const verdict = stats ? stats.maj : 'N/A';
      const vCls = VERDICT_CLASS[verdict] || 'verdict-mixed';
      return `<div class="question-item">
        <div class="q-head">
          <span class="q-label">${escapeHtml(q.label || 'Statement')}</span>
          <span class="verdict ${vCls}">${escapeHtml(verdict)}</span>
        </div>
        <div class="q-statement">${escapeHtml(q.text || 'Question text unavailable')}</div>
        ${renderBar(stats, stats ? stats.total : 0)}
        ${renderQuotes(q.quotes, `${d._slug}-${qIdx}`, false)}
      </div>`;
    }).join('');

    return `<article class="poll-row${highlightSlug === d._slug ? ' highlighted' : ''}" id="${d._slug}">
      <div class="poll-header">
        <h2 class="poll-title"><a href="${d.url}" target="_blank" rel="noopener">${escapeHtml(d.title)}</a></h2>
        <div class="poll-meta"><span class="panel-name">${escapeHtml(d.panel)}</span> · ${escapeHtml(d.date || 'Date unavailable')}${escapeHtml(topicsStr)}</div>
      </div>
      <div class="poll-links">
        <a href="${d.url}" target="_blank" rel="noopener">Source (${escapeHtml(d.source || 'Panel')})</a>
        <a href="${wa}" target="_blank" rel="noopener">Web Archive</a>
        <button type="button" class="copy-link-btn" data-slug="${d._slug}">Copy link</button>
      </div>
      ${qsHtml}
    </article>`;
  }).join('');

  document.getElementById('load-more').style.display = showCount < items.length ? 'block' : 'none';
}

document.getElementById('grid').addEventListener('toggle', e => {
  const det = e.target;
  if (det && det.matches && det.matches('details.quotes-details') && det.dataset.qkey) {
    if (det.open) openQuotes.add(det.dataset.qkey);
    else openQuotes.delete(det.dataset.qkey);
  }
}, true);

document.getElementById('grid').addEventListener('click', e => {
  const expandBtn = e.target.closest('[data-expand-quotes]');
  if (expandBtn) {
    const key = expandBtn.dataset.expandQuotes;
    openQuotes.add(key);
    expandedAllQuotes.add(key);
    renderPolls();
    return;
  }
  const collapseBtn = e.target.closest('[data-collapse-quotes]');
  if (collapseBtn) {
    const key = collapseBtn.dataset.collapseQuotes;
    openQuotes.add(key);
    expandedAllQuotes.delete(key);
    renderPolls();
    return;
  }
  const btn = e.target.closest('.copy-link-btn');
  if (!btn) return;
  const slug = btn.dataset.slug;
  const link = `${location.origin}${location.pathname}#${slug}`;
  history.replaceState(null, '', '#' + slug);
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(link).then(() => {
      btn.textContent = 'Copied';
      setTimeout(() => { btn.textContent = 'Copy link'; }, 1400);
    }).catch(() => {});
  }
});

document.getElementById('search').addEventListener('input', e => {
  searchTerm = e.target.value; showCount = perPage; renderPolls();
});
document.getElementById('panel-select').addEventListener('change', e => {
  panelFilter = e.target.value; showCount = perPage; renderPolls();
});
document.getElementById('consensus-select').addEventListener('change', e => {
  consensusFilter = e.target.value; showCount = perPage; renderPolls();
});
document.getElementById('sort-select').addEventListener('change', e => {
  sortMode = e.target.value; applySort(); showCount = perPage; renderPolls();
});
document.getElementById('per-page').addEventListener('change', e => {
  perPage = parseInt(e.target.value, 10); showCount = perPage; renderPolls();
});
document.getElementById('quotes-only').addEventListener('change', e => {
  quotesOnly = e.target.checked; showCount = perPage; renderPolls();
});
document.getElementById('load-more').addEventListener('click', () => {
  showCount += perPage; renderPolls();
});

// Permalink deep-link support
const initialSlug = location.hash ? location.hash.slice(1) : '';
renderPolls(initialSlug);
if (initialSlug) {
  const target = document.getElementById(initialSlug);
  if (target) setTimeout(() => target.scrollIntoView({ behavior: 'smooth', block: 'start' }), 100);
}

// ==================== INSIGHTS ====================
function buildInsights() {
  insightsBuilt = true;
  const allQ = [];
  DATA.forEach(d => {
    d.questions.forEach(q => {
      if (!q.consensus) return;
      const c = q.consensus;
      const active = (c.total || 0) - (c.dna || 0) - (c.no || 0);
      if (active <= 0) return;
      const agPct = 100 * ((c.sa || 0) + (c.a || 0)) / active;
      const dgPct = 100 * ((c.sd || 0) + (c.d || 0)) / active;
      const uPct = 100 * (c.u || 0) / active;
      let confShift = 0;
      if (q.weighted) {
        const wSub = (q.weighted.p_sa || 0) + (q.weighted.p_a || 0) + (q.weighted.p_u || 0) + (q.weighted.p_d || 0) + (q.weighted.p_sd || 0);
        if (wSub > 0) {
          const wAg = 100 * ((q.weighted.p_sa || 0) + (q.weighted.p_a || 0)) / wSub;
          confShift = Math.abs(wAg - agPct);
        }
      }
      allQ.push({
        title: d.title, url: d.url, date: d.date, panel: d.panel, slug: d._slug,
        label: q.label, text: q.text, consensus: c, weighted: q.weighted,
        agPct, dgPct, uPct, confShift,
      });
    });
  });

  const counts = {};
  ['Strong Agree', 'Agree', 'Lean Agree', 'Lean Disagree', 'Disagree', 'Strong Disagree', 'Uncertain', 'Mixed', 'N/A'].forEach(k => { counts[k] = 0; });
  allQ.forEach(q => { counts[q.consensus.maj] = (counts[q.consensus.maj] || 0) + 1; });

  const totalAgree = counts['Strong Agree'] + counts['Agree'] + counts['Lean Agree'];
  const totalDisagree = counts['Strong Disagree'] + counts['Disagree'] + counts['Lean Disagree'];

  const topAgree = [...allQ].sort((a, b) => b.agPct - a.agPct);
  const topDisagree = [...allQ].sort((a, b) => b.dgPct - a.dgPct);
  const topPolarized = [...allQ].filter(q => q.agPct > 15 && q.dgPct > 15)
    .sort((a, b) => Math.abs(a.agPct - a.dgPct) - Math.abs(b.agPct - b.dgPct));
  const topUncertain = [...allQ].sort((a, b) => b.uPct - a.uPct);

  const sectionState = { agree: 10, disagree: 10, polarized: 10, uncertain: 10 };

  function renderInsightRow(q, summaryText, vCls) {
    return `<div class="poll-row">
      <div class="poll-header">
        <h3 class="poll-title"><a href="${q.url}" target="_blank" rel="noopener">${escapeHtml(q.title)}${q.label ? ': ' + escapeHtml(q.label) : ''}</a></h3>
        <div class="poll-meta">
          <span class="verdict ${vCls}">${escapeHtml(summaryText)}</span>
          <span>· ${escapeHtml(q.panel)} · ${escapeHtml(q.date || '')}</span>
        </div>
      </div>
      <div class="q-statement">${escapeHtml(q.text || '')}</div>
      ${renderBar(q.consensus, q.consensus.total)}
    </div>`;
  }

  function renderSection(id, items, labelFn, clsFn) {
    const el = document.getElementById('section-' + id);
    const btn = document.getElementById('btn-' + id);
    const showing = items.slice(0, sectionState[id]);
    el.innerHTML = showing.map(q => renderInsightRow(q, labelFn(q), clsFn(q))).join('');
    if (sectionState[id] < items.length) {
      btn.style.display = 'block';
      btn.textContent = `Load more (${showing.length} of ${items.length})`;
    } else {
      btn.style.display = 'none';
    }
  }

  document.getElementById('insights-content').innerHTML = `
    <div class="methodology">
      <strong>Methodology:</strong> Consensus tiers follow Delphi conventions (70% for strong consensus, 50% for standard majority, and 40% with a 20-point margin for lean). Percentages exclude "No opinion" and "Did not answer" so figures reflect economists who took a substantive position.
    </div>

    <div class="metrics-strip">
      <div class="metric-cell"><div class="metric-num" style="color:var(--a)">${totalAgree}</div><div class="metric-lbl">Agreement questions</div></div>
      <div class="metric-cell"><div class="metric-num" style="color:var(--d)">${totalDisagree}</div><div class="metric-lbl">Disagreement questions</div></div>
      <div class="metric-cell"><div class="metric-num" style="color:var(--u)">${counts['Uncertain']}</div><div class="metric-lbl">Uncertain questions</div></div>
      <div class="metric-cell"><div class="metric-num">${counts['Mixed']}</div><div class="metric-lbl">Mixed or divided</div></div>
    </div>

    <div class="section-block">
      <h2 class="section-heading">Strongest agreement</h2>
      <p class="section-desc">Policy statements where economists across panels reach the broadest consensus.</p>
      <div class="sheet" id="section-agree"></div>
      <button type="button" class="primary-btn" id="btn-agree">Load more</button>
    </div>

    <div class="section-block">
      <h2 class="section-heading">Strongest disagreement</h2>
      <p class="section-desc">Statements economists reject most decisively.</p>
      <div class="sheet" id="section-disagree"></div>
      <button type="button" class="primary-btn" id="btn-disagree">Load more</button>
    </div>

    <div class="section-block">
      <h2 class="section-heading">Most polarized</h2>
      <p class="section-desc">Questions with the narrowest split between substantial agreement and disagreement.</p>
      <div class="sheet" id="section-polarized"></div>
      <button type="button" class="primary-btn" id="btn-polarized">Load more</button>
    </div>

    <div class="section-block">
      <h2 class="section-heading">Most uncertain</h2>
      <p class="section-desc">Issues where senior economists most frequently answer uncertain.</p>
      <div class="sheet" id="section-uncertain"></div>
      <button type="button" class="primary-btn" id="btn-uncertain">Load more</button>
    </div>
  `;

  renderSection('agree', topAgree, q => `${Math.round(q.agPct)}% agree (${q.consensus.maj})`, () => 'verdict-strong-agree');
  renderSection('disagree', topDisagree, q => `${Math.round(q.dgPct)}% disagree (${q.consensus.maj})`, () => 'verdict-strong-disagree');
  renderSection('polarized', topPolarized, q => `${Math.round(q.agPct)}% agree / ${Math.round(q.dgPct)}% disagree`, () => 'verdict-mixed');
  renderSection('uncertain', topUncertain, q => `${Math.round(q.uPct)}% uncertain`, () => 'verdict-uncertain');

  document.getElementById('btn-agree').addEventListener('click', () => {
    sectionState.agree += 10;
    renderSection('agree', topAgree, q => `${Math.round(q.agPct)}% agree (${q.consensus.maj})`, () => 'verdict-strong-agree');
  });
  document.getElementById('btn-disagree').addEventListener('click', () => {
    sectionState.disagree += 10;
    renderSection('disagree', topDisagree, q => `${Math.round(q.dgPct)}% disagree (${q.consensus.maj})`, () => 'verdict-strong-disagree');
  });
  document.getElementById('btn-polarized').addEventListener('click', () => {
    sectionState.polarized += 10;
    renderSection('polarized', topPolarized, q => `${Math.round(q.agPct)}% agree / ${Math.round(q.dgPct)}% disagree`, () => 'verdict-mixed');
  });
  document.getElementById('btn-uncertain').addEventListener('click', () => {
    sectionState.uncertain += 10;
    renderSection('uncertain', topUncertain, q => `${Math.round(q.uPct)}% uncertain`, () => 'verdict-uncertain');
  });
}
</script>
</body>
</html>'''
    )


if __name__ == '__main__':
    main()
