#!/usr/bin/env python3
"""
Build the static Expert Consensus site from polls_data.json.
Outputs docs/index.html and minified docs/polls.json for GitHub Pages.

Consensus labels (maj) are recomputed at page-load time by JS using an 8-tier
system grounded in Delphi-method conventions (70% threshold for "Strong"
consensus; "Lean" tier captures directional plurality below 50%).
"""

import json
import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(SCRIPT_DIR, 'polls_data.json')
OUT_DIR = os.path.join(SCRIPT_DIR, 'docs')


def normalize_surveys(data):
    for s in data:
        for q in s.get('questions', []):
            q.pop('votes', None)
        if not s.get('topic'):
            s.pop('topic', None)
        if not s.get('panel'):
            s['panel'] = 'US'
        if not s.get('discipline'):
            s['discipline'] = 'Economics'
        if not s.get('source'):
            s['source'] = 'Clark Center' if 'kentclarkcenter.org' in s.get('url', '') else 'Partner Panel'
    return data


def main():
    with open(DATA_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)

    data = normalize_surveys(data)
    data_json = json.dumps(data, separators=(',', ':'), ensure_ascii=False)
    html = build_html()

    os.makedirs(OUT_DIR, exist_ok=True)
    json_path = os.path.join(OUT_DIR, 'polls.json')
    html_path = os.path.join(OUT_DIR, 'index.html')

    with open(json_path, 'w', encoding='utf-8') as f:
        f.write(data_json)
    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(html)

    print(f'Built {html_path} ({len(html)} bytes) and {json_path} ({len(data_json)} bytes, {len(data)} surveys)')


def build_html():
    return r'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Expert Consensus — Global Expert &amp; Policy Consensus Database</title>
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
  max-width: 1120px;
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
  max-width: 1120px;
  margin: 0 auto;
  padding: 1.5rem 1.5rem 4rem;
}

.page {
  display: none;
}

.page.active {
  display: block;
}

/* Opening header line */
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
  max-width: 66ch;
}

/* Workspace toolbar (search + cascading discipline/panel + consensus + sort) */
.toolbar {
  display: grid;
  grid-template-columns: minmax(200px, 1.45fr) minmax(165px, 1.15fr) minmax(165px, 1.15fr) minmax(135px, 0.9fr) minmax(115px, 0.75fr);
  gap: 0.65rem;
  align-items: center;
  margin-bottom: 0.9rem;
}

.insights-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.85rem;
  flex-wrap: wrap;
  padding-bottom: 1rem;
  margin-bottom: 1.25rem;
  border-bottom: 1px solid var(--border);
}

.insights-filters {
  display: flex;
  align-items: center;
  gap: 0.65rem;
  flex-wrap: wrap;
}

.insights-summary {
  font-size: var(--text-sm);
  color: var(--ink-muted);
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
  padding: 0 0.7rem;
  border: 1px solid var(--border-strong);
  border-radius: 6px;
  background: var(--surface);
  color: var(--ink);
  font-family: 'Inter', sans-serif;
  font-size: var(--text-sm);
  font-weight: 500;
  cursor: pointer;
  min-width: 0;
  width: 100%;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  transition: border-color 160ms var(--ease);
}

.insights-filters .ctrl-select {
  width: auto;
  min-width: 210px;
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
/* Horizontal 0-100% bar chart (publication style) */
.cat-chart {
  margin: 0.25rem 0 0.5rem;
}

.cat-list {
  display: flex;
  flex-direction: column;
  gap: 0.65rem;
}

.cat-row {
  display: flex;
  flex-direction: column;
  gap: 0.22rem;
}

.cat-label {
  font-size: var(--text-sm);
  color: var(--ink);
  font-weight: 500;
  line-height: 1.35;
  overflow-wrap: anywhere;
}

.cat-row.is-top .cat-label {
  font-weight: 600;
}

.cat-bar-line {
  display: flex;
  align-items: center;
  gap: 0.6rem;
}

.cat-track {
  position: relative;
  flex: 1;
  height: 20px;
  background-color: var(--surface-subtle);
  background-image: linear-gradient(to right, var(--border) 1px, transparent 1px);
  background-size: 25% 100%;
  border-left: 1.5px solid var(--border-strong);
  border-radius: 0 3px 3px 0;
  overflow: hidden;
}

.cat-fill {
  height: 100%;
  border-radius: 0 3px 3px 0;
  background: #64748b;
  transition: width 220ms var(--ease);
}

.cat-row.is-top .cat-fill {
  background: var(--accent);
}

.cat-val {
  min-width: 3.4rem;
  font-size: var(--text-sm);
  font-weight: 600;
  color: var(--ink);
  white-space: nowrap;
  flex-shrink: 0;
  text-align: right;
}

.cat-val .cat-count {
  font-weight: 400;
  color: var(--ink-muted);
}

.cat-axis {
  display: flex;
  justify-content: space-between;
  margin-top: 0.3rem;
  padding-right: 4rem;
  font-size: 0.72rem;
  color: var(--ink-muted);
}

/* Single-bar 2-bucket share (Agree/Support vs Neutral-or-disagree) */
.bar-seg.rest {
  background: #cbd5e1;
  color: #334155;
}

.legend-dot.rest {
  background: #cbd5e1;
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

/* Unipolar 0-to-max quantity/rating bar chart */
.rating-wrap {
  margin-top: 0.3rem;
}

.rating-scale-labels {
  display: flex;
  justify-content: space-between;
  font-size: var(--text-sm);
  color: var(--ink-muted);
  margin-bottom: 0.35rem;
  gap: 0.5rem;
}

.rating-bar-track {
  position: relative;
  height: 22px;
  background-color: var(--surface-subtle);
  background-image: linear-gradient(to right, var(--border) 1px, transparent 1px);
  background-size: 25% 100%;
  border-left: 1.5px solid var(--border-strong);
  border-radius: 0 4px 4px 0;
}

.rating-bar-fill {
  height: 100%;
  border-radius: 0 4px 4px 0;
  background: var(--accent);
  display: flex;
  align-items: center;
  justify-content: flex-end;
  padding-right: 0.45rem;
  color: #ffffff;
  font-size: 0.75rem;
  font-weight: 600;
  white-space: nowrap;
}

.rating-bar-callout {
  position: absolute;
  top: 50%;
  transform: translateY(-50%);
  padding-left: 0.45rem;
  font-size: 0.78rem;
  font-weight: 600;
  color: var(--ink);
  white-space: nowrap;
}

/* Bipolar Likert / spectrum dot-plot */
.rating-dot-stage {
  position: relative;
  height: 44px;
  margin: 0 8px;
  display: flex;
  align-items: flex-end;
  padding-bottom: 10px;
  overflow: visible;
}

.rating-rail {
  position: relative;
  width: 100%;
  height: 6px;
  border-radius: 3px;
  background: var(--surface-subtle);
  border: 1px solid var(--border);
  overflow: visible;
}

.rating-mid-tick {
  position: absolute;
  top: -7px;
  bottom: -7px;
  width: 1.5px;
  background: var(--border-strong);
  transform: translateX(-0.75px);
  z-index: 1;
}

.rating-span {
  position: absolute;
  top: 0;
  bottom: 0;
  border-radius: 3px;
  opacity: 0.42;
  z-index: 2;
}

.rating-span.is-agree { background: var(--a); }
.rating-span.is-disagree { background: var(--d); }
.rating-span.is-mixed { background: var(--u); }
.rating-span.is-neutral { background: var(--accent); }

.rating-dot {
  position: absolute;
  top: 50%;
  width: 14px;
  height: 14px;
  border-radius: 50%;
  transform: translate(-50%, -50%);
  border: 2.5px solid #ffffff;
  box-shadow: 0 0 0 1.5px rgba(17, 24, 39, 0.2);
  z-index: 4;
}

.rating-dot.is-agree { background: var(--a); box-shadow: 0 0 0 1.5px var(--a); }
.rating-dot.is-disagree { background: var(--d); box-shadow: 0 0 0 1.5px var(--d); }
.rating-dot.is-mixed { background: var(--u); box-shadow: 0 0 0 1.5px var(--u); }
.rating-dot.is-neutral { background: var(--accent); box-shadow: 0 0 0 1.5px var(--accent); }

.rating-dot-val {
  position: absolute;
  bottom: 26px;
  transform: translateX(-50%);
  font-size: 0.78rem;
  line-height: 1.1;
  font-weight: 700;
  color: var(--ink);
  background: transparent;
  padding: 0;
  white-space: nowrap;
  z-index: 5;
}

.rating-ticks {
  display: flex;
  justify-content: space-between;
  margin-top: 0.25rem;
  font-size: 0.72rem;
  color: var(--ink-muted);
}

.rating-dot-stage + .rating-ticks {
  margin-left: 8px;
  margin-right: 8px;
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

/* Expert quotes disclosure */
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

/* Insights sections */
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
  grid-template-columns: repeat(4, minmax(0, 1fr));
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

@media (max-width: 980px) {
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

@media (max-width: 760px) {
  .metrics-strip {
    grid-template-columns: repeat(2, minmax(0, 1fr));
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
  .insights-filters .ctrl-select {
    width: 100%;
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
    <a href="#top" class="brand" id="brand-home">Expert Consensus</a>
    <nav class="nav-links" aria-label="Primary">
      <button type="button" class="nav-link active" data-page="polls">Polls</button>
      <button type="button" class="nav-link" data-page="insights">Insights</button>
    </nav>
    <div class="masthead-meta" id="masthead-meta">Loading archive…</div>
  </div>
</header>

<main class="container" id="top">
  <!-- POLLS WORKSPACE -->
  <section class="page active" id="page-polls">
    <div class="page-head">
      <h1>Global expert &amp; policy consensus database</h1>
      <p>Searchable archive of vetted academic, clinical, engineering, judicial, and policymaker consensus surveys across economics, political science, public policy, law, sociology &amp; criminology, psychology, higher education, biology, medicine &amp; sleep, CS &amp; cybersecurity, and energy.</p>
    </div>

    <div class="toolbar">
      <div class="search-wrap">
        <input type="search" class="search-input" id="search" aria-label="Search polls" placeholder="Search topics, propositions, or sources">
      </div>
      <select class="ctrl-select" id="discipline-select" aria-label="Filter by discipline">
        <option value="all">All disciplines</option>
      </select>
      <select class="ctrl-select" id="panel-select" aria-label="Filter by panel">
        <option value="all">All panels</option>
      </select>
      <select class="ctrl-select" id="consensus-select" aria-label="Filter by consensus">
        <option value="all">Any format or consensus</option>
        <option value="agree">Agreement</option>
        <option value="disagree">Disagreement</option>
        <option value="mixed">Uncertain or mixed</option>
        <option value="nonlikert">Multi-choice or scale</option>
      </select>
      <select class="ctrl-select" id="sort-select" aria-label="Sort polls">
        <option value="newest">Newest first</option>
        <option value="oldest">Oldest first</option>
        <option value="random">Shuffle</option>
      </select>
    </div>

    <div class="toolbar-sub">
      <div id="result-count">Loading archive…</div>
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

    <div class="sheet" id="grid"><div class="empty-state">Loading expert consensus archive…</div></div>
    <button type="button" class="primary-btn" id="load-more" style="display:none">Load more polls</button>
  </section>

  <!-- INSIGHTS -->
  <section class="page" id="page-insights">
    <div class="page-head">
      <h1>Consensus insights</h1>
      <p>Where vetted scholars, scientists, and judges agree most strongly, disagree most sharply, and remain divided.</p>
    </div>
    <div class="insights-toolbar">
      <div class="insights-filters">
        <select class="ctrl-select" id="insights-discipline" aria-label="Filter insights by discipline">
          <option value="all">All disciplines</option>
        </select>
        <select class="ctrl-select" id="insights-panel" aria-label="Filter insights by panel">
          <option value="all">All panels</option>
        </select>
      </div>
      <div class="insights-summary" id="insights-filter-summary"></div>
    </div>
    <div id="insights-content"></div>
  </section>

  <footer style="margin-top:3rem;padding-top:1.25rem;border-top:1px solid var(--border);font-size:var(--text-sm);color:var(--ink-muted);display:flex;justify-content:space-between;flex-wrap:wrap;gap:0.75rem;">
    <span>An independent, non-commercial student project built because I like referring to vetted expert opinions. Not affiliated with any listed panel or institution; all data links back to its original authors and sources.</span>
    <a href="https://github.com/jeddyng/expert-consensus" target="_blank" rel="noopener">GitHub repository</a>
  </footer>
</main>

<script>
let DATA = [];
let dataLoaded = false;

const DISCIPLINE_ORDER = [
  'Economics',
  'Political Science & IR',
  'Public Policy & Governance',
  'Law & Legal Theory',
  'Sociology, Criminology & Anthropology',
  'Psychology & Behavioral Science',
  'Higher Education & Media',
  'Biology, Neuroscience & Bioethics',
  'Medicine, Health & Nutrition',
  'Mathematics & Computer Science',
  'Engineering, Energy & Climate Policy',
];

const PANEL_LABELS = {
  'US': 'US (Clark Center)',
  'Europe': 'Europe (Clark Center)',
  'Finance': 'Finance (Clark Center)',
  'FT-Booth Macro': 'FT-Booth Policy (US Macro)',
  'AEA Survey': 'AEA Policy Surveys (1990–2021)',
  'US Labor & Public Econ': 'US Labor & Public Econ (Fuchs et al.)',
  'Social Discounting Survey': 'Social Discounting (Drupp et al.)',
  'Cross-National Economists (1984 AER)': '5-Nation Economists (Frey et al. 1984 AER)',
  'Environmental & Resource Economists': 'Environmental & Resource Econ (UNL)',
  'UK': 'UK (CfM–NIESR)',
  'Germany': 'Germany (ifo–F.A.Z. Ökonomenpanel)',
  'Switzerland': 'Switzerland (KOF–NZZ ETH Zurich)',
  'Australia': 'Australia (ESA National Panel)',
  'New Zealand': 'New Zealand (NZEES)',
  'Czech Economists': 'Czechia (Šťastný CEA Survey)',
  'European Economic Panel (PEI & IfW Kiel)': 'EU Policy (European Economic Panel — PEI & IfW Kiel)',
  'Foreign Affairs': 'Foreign Affairs (Ask the Experts)',
  'Bright Line Watch': 'Bright Line Watch (US PoliSci)',
  'TRIP IR Panel': 'TRIP IR Scholars (William & Mary)',
  'Middle East Scholar Barometer': 'Middle East Scholar Barometer (UMD/POMEPS)',
  'CivicPulse Local Policymakers': 'US Local Policymakers (CivicPulse)',
  'US Police Officers (Pew)': 'US Police Officers (Pew Research)',
  'US Law Professors': 'US Law Professors (Martinez & Tobia)',
  'BLW Legal Panel': 'Law Professors & Judges (BLW)',
  'Global Law Professors': 'Global Law Professors (Martínez & Winter)',
  'ASA Sociologists': 'ASA Sociological Theorists (Horowitz et al. 2014)',
  'US University Sociologists': 'US University Sociologists (Horowitz et al. 2018)',
  'US Anthropologists': 'US Graduate Anthropologists (Horowitz et al. 2019)',
  'US Anthropologists (Race & Genetics)': 'US Anthropologists on Race (Wagner et al. 2017)',
  'Sociology of Religion Scholars': 'Sociology of Religion Scholars',
  'Leading Criminologists': 'Leading Criminologists (Radelet & Lacock)',
  'IUSSP Global Demographers': 'IUSSP Global Demographers (Van Dalen & Henkens)',
  'Eyewitness Psychology': 'Eyewitness Psychology (Kassin et al.)',
  'Teen Digital Tech Panel': 'Teen Digital Tech Delphi (Capraro et al.)',
  'Intelligence Research': 'Intelligence Research (Rindermann / Reeve)',
  'Personality Disorder Experts': 'Personality Disorder Experts (Morey & Hopwood)',
  'Memory Science vs. Clinicians': 'Memory Scientists vs. Clinicians (Patihis et al.)',
  'APA Psychologists (Parenting Policy)': 'APA Psychologists on Spanking (Miller-Perrin & Rush)',
  'Practicing Psychologists (DSM-5)': 'Psychologists on DSM-5 (Raskin et al.)',
  'US University Faculty (FIRE)': 'US University Faculty (FIRE National Surveys)',
  'US Faculty on AI (AAC&U / Elon)': 'US Faculty on GenAI (AAC&U / Elon)',
  'Global Journalists (WJS)': 'Global Journalists (Worlds of Journalism)',
  'Global Neuroscientists': 'Global Neuroscientists (PNAS / PLOS)',
  'US Bioethicists (VIBeS)': 'US Bioethicists (VIBeS Survey)',
  'Human Genetics & Gene Editing': 'Clinical Genetics & CRISPR Societies',
  'Invasion & Conservation Biology': 'Invasion & Conservation Biologists',
  'Life Science Biosecurity Editors': 'Life Science Journal Chief Editors (DURC)',
  'US Physicians (JAMA Cost Control)': 'US Physicians on Cost Control (Tilburt et al. JAMA)',
  'NEJM Catalyst Insights Council': 'NEJM Catalyst Insights Council (Clinicians & Leaders)',
  'Dietary Protein Workshop': 'Dietary Protein Needs Workshop (Kanter et al.)',
  'Sleep Medicine Experts': 'Sleep Medicine Experts (Robbins et al.)',
  'ADA Clinical Evaluators (ACE)': 'US Dentists (ADA Clinical Evaluators Panel)',
  'Dental Practitioners (SDF / Amalgam)': 'Dental Practitioners (SDF & Amalgam)',
  'AAAS Scientists': 'AAAS Scientists (Pew Research)',
  'Harvard HICRC Firearms': 'Firearm Researchers (Harvard HICRC)',
  'Theoretical CS & Math (SIGACT)': 'Theoretical CS & Math (Gasarch SIGACT)',
  'Research Mathematicians (EMS)': 'Research Mathematicians (EMS Worldwide)',
  'ML Researchers (NeurIPS/ICML)': 'ML Researchers (NeurIPS / ICML)',
  'Software Engineering Research': 'Software Engineering (Devanbu et al. ICSE)',
  'Cybersecurity Experts (Google/SOUPS)': 'Cybersecurity Experts (Ion, Reeder & Consolvo)',
  'IEEE Power & Energy Society': 'Power & Electrical Engineers (IEEE PES Global)',
  'Climate Policy Researchers': 'Climate Policy Instrument Scientists (Drews et al.)',
  'OECD Paris Agreement Experts': 'Climate Policy Experts & Officials (OECD)',
  'Autonomous Vehicle Specialists': 'Autonomous Vehicle Specialists (Driverless Futures)',
};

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

function computeProvisoMaj(p) {
  if (!p) return 'Mixed';
  if (p.maj) return p.maj;
  const ag = (p.p_a || 0) + (p.p_ap || 0);
  const dg = p.p_d || 0;
  if (ag >= 70) return 'Strong Agree';
  if (dg >= 70) return 'Strong Disagree';
  if (ag >= 50) return 'Agree';
  if (dg >= 50) return 'Disagree';
  if (ag >= 40 && (ag - dg) >= 20) return 'Lean Agree';
  if (dg >= 40 && (dg - ag) >= 20) return 'Lean Disagree';
  return 'Mixed';
}

function parseDate(s) {
  if (!s) return new Date(2000, 0, 1);
  const d = new Date(s);
  return isNaN(d.getTime()) ? new Date(2000, 0, 1) : d;
}

function fmtScore(val, max) {
  if (val == null || isNaN(val)) return '0';
  if (max >= 20) return Number.isInteger(val) ? String(val) : val.toFixed(1);
  return val.toFixed(2);
}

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
    <div class="bar-footer"><div class="bar-legend">${legend}</div><span>${(totalRespondents || 0).toLocaleString()} respondents</span></div>`;
}

function getSharePair(q) {
  const opts = q && q.options ? q.options : [];
  if (opts.length !== 2 || q.multiSelect) return null;
  const isRest = lbl => /^(?:neutral|undecided)\s+or\s+/i.test(lbl || '');
  const isPos = lbl => /^(?:agree|support)/i.test(lbl || '');
  const pos = opts.find(o => isPos(o.label));
  const rest = opts.find(o => isRest(o.label));
  if (pos && rest) return { pos, rest };
  return null;
}

function classifyRating(r) {
  const min = r.min != null ? r.min : 1;
  const max = r.max != null ? r.max : 5;
  const minLbl = (r.minLabel || '').toLowerCase();
  const maxLbl = (r.maxLabel || '').toLowerCase();
  const isPct = minLbl.includes('%') || maxLbl.includes('%');
  if (r.polarity === 'falseness' || /extremely false/i.test(maxLbl)) {
    return { kind: 'bipolar-falseness', isPct };
  }
  if (/unimportant|not at all important/i.test(minLbl)) {
    return { kind: 'unipolar', isPct };
  }
  const isBipolarAgree = (min === 1 && max === 5) ||
    /disagree|oppose|much less/i.test(minLbl) ||
    /agree|favor|much more|much greater/i.test(maxLbl);
  const isTwoPoleSpectrum = !isBipolarAgree && min === 0 && max === 100 &&
    /pure |structural |individual /i.test(minLbl);
  if (isBipolarAgree) return { kind: 'bipolar-agree', isPct };
  if (isTwoPoleSpectrum) return { kind: 'bipolar-spectrum', isPct };
  return { kind: 'unipolar', isPct };
}

function renderCategorical(q) {
  const pair = getSharePair(q);
  if (pair) {
    const posP = Math.max(0, Math.min(100, pair.pos.pct || 0));
    const restP = Math.max(0, +(100 - posP).toFixed(1));
    const segs = [
      { k: 'a', p: posP, l: pair.pos.label, c: pair.pos.count },
      { k: 'rest', p: restP, l: pair.rest.label, c: pair.rest.count },
    ].filter(s => s.p > 0);
    const bar = segs.map(s =>
      `<div class="bar-seg ${s.k}" style="flex:${s.p}" title="${escapeHtml(s.l)}: ${s.p}%">${s.p >= 9 ? Math.round(s.p) + '%' : ''}</div>`
    ).join('');
    const legend = segs.map(s =>
      `<span class="legend-item"><span class="legend-dot ${s.k}"></span>${escapeHtml(s.l)} ${s.p}%</span>`
    ).join('');
    return `<div class="bar-track">${bar}</div>
      <div class="bar-footer"><div class="bar-legend">${legend}</div><span>${(q.total || 0).toLocaleString()} respondents</span></div>`;
  }

  const opts = (q.options || []).slice(0, 10);
  if (!opts.length) return '';
  const rows = opts.map((o, idx) => {
    const width = Math.max(0.8, Math.min(100, o.pct || 0));
    const valHtml = o.count != null
      ? `${o.pct}% <span class="cat-count">(${o.count.toLocaleString()})</span>`
      : `${o.pct}%`;
    return `<div class="cat-row${idx === 0 ? ' is-top' : ''}">
      <div class="cat-label">${escapeHtml(o.label)}</div>
      <div class="cat-bar-line">
        <div class="cat-track" title="${escapeHtml(o.label)}: ${o.pct}%"><div class="cat-fill" style="width:${width}%"></div></div>
        <span class="cat-val">${valHtml}</span>
      </div>
    </div>`;
  }).join('');
  const note = q.multiSelect
    ? `${(q.total || 0).toLocaleString()} respondents · multiple selections allowed`
    : `${(q.total || 0).toLocaleString()} respondents`;
  return `<div class="cat-chart">
    <div class="cat-list">${rows}</div>
    <div class="cat-axis"><span>0%</span><span>25%</span><span>50%</span><span>75%</span><span>100%</span></div>
  </div>
  <div class="bar-footer"><span></span><span>${note}</span></div>`;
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
  const min = r.min != null ? r.min : 1;
  const max = r.max != null ? r.max : 5;
  const mid = r.mid != null ? r.mid : (min + max) / 2;
  const norm = Math.max(0, Math.min(1, (r.mean - min) / (max - min)));
  const posPct = norm * 100;
  const midPct = ((mid - min) / (max - min)) * 100;
  const meta = classifyRating(r);

  const minLbl = r.minLabel || `${fmtScore(min, max)} Strongly disagree`;
  const midLbl = r.midLabel || `${fmtScore(mid, max)} Neutral`;
  const maxLbl = r.maxLabel || `${fmtScore(max, max)} Strongly agree`;
  const unit = meta.isPct ? '%' : '';
  const meanShort = `${fmtScore(r.mean, max)}${unit}`;
  const meanStr = meta.isPct ? `${fmtScore(r.mean, max)}%` : `${fmtScore(r.mean, max)} / ${fmtScore(max, max)}`;
  const bLabel = r.breakdownLabel || 'By party';
  const parts = (r.breakdown || []).map(b => `${escapeHtml(b.group.split(' ')[0])} ${fmtScore(b.mean, max)}${unit}`).join(' · ');

  const tickCount = (min === 1 && max === 5) ? [1, 2, 3, 4, 5]
    : (min === 0 && max === 5) ? [0, 1, 2, 3, 4, 5]
    : (min === 0 && max === 10) ? [0, 2.5, 5, 7.5, 10]
    : [min, min + (max - min) * 0.25, mid, min + (max - min) * 0.75, max];
  const ticksHtml = `<div class="rating-ticks">${tickCount.map(t => `<span>${t}${unit}</span>`).join('')}</div>`;

  if (meta.kind === 'unipolar') {
    const insideLabel = posPct >= 18;
    return `<div class="rating-wrap">
      <div class="rating-scale-labels">
        <span>${escapeHtml(minLbl)}</span>
        <span>${escapeHtml(maxLbl)}</span>
      </div>
      <div class="rating-bar-track" title="Mean: ${escapeHtml(meanStr)}">
        <div class="rating-bar-fill" style="width:${posPct.toFixed(1)}%">${insideLabel ? escapeHtml(meanShort) : ''}</div>
        ${insideLabel ? '' : `<span class="rating-bar-callout" style="left:${posPct.toFixed(1)}%">${escapeHtml(meanShort)}</span>`}
      </div>
      ${ticksHtml}
      <div class="rating-breakdown">
        <span><strong>Mean ${escapeHtml(meanStr)}</strong>${parts ? ' · ' + escapeHtml(bLabel) + ': ' + parts : ''}</span>
        <span>${(q.total || 0).toLocaleString()} respondents</span>
      </div>
    </div>`;
  }

  const left = Math.min(posPct, midPct);
  const width = Math.max(0.8, Math.abs(posPct - midPct));
  const tone = meta.kind === 'bipolar-spectrum'
    ? 'is-neutral'
    : meta.kind === 'bipolar-falseness'
    ? (norm >= 0.57 ? 'is-disagree' : (norm <= 0.43 ? 'is-agree' : 'is-mixed'))
    : (norm >= 0.57 ? 'is-agree' : (norm <= 0.43 ? 'is-disagree' : 'is-mixed'));

  return `<div class="rating-wrap">
    <div class="rating-scale-labels">
      <span>${escapeHtml(minLbl)}</span>
      <span>${escapeHtml(midLbl)}</span>
      <span>${escapeHtml(maxLbl)}</span>
    </div>
    <div class="rating-dot-stage" title="Mean score: ${escapeHtml(meanStr)}">
      <span class="rating-dot-val" style="left:${posPct.toFixed(1)}%">${escapeHtml(meanShort)}</span>
      <div class="rating-rail">
        <div class="rating-mid-tick" style="left:${midPct.toFixed(1)}%"></div>
        <div class="rating-span ${tone}" style="left:${left.toFixed(1)}%;width:${width.toFixed(1)}%"></div>
        <div class="rating-dot ${tone}" style="left:${posPct.toFixed(1)}%"></div>
      </div>
    </div>
    ${ticksHtml}
    <div class="rating-breakdown">
      <span><strong>Mean ${escapeHtml(meanStr)}</strong>${parts ? ' · ' + escapeHtml(bLabel) + ': ' + parts : ''}</span>
      <span>${(q.total || 0).toLocaleString()} respondents</span>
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

// Polls workspace state
let disciplineFilter = 'all';
let panelFilter = 'all';
let consensusFilter = 'all';
let searchTerm = '';
let sortMode = 'newest';
let quotesOnly = false;
let perPage = 30;
let showCount = 30;
let displayOrder = [];

// Insights workspace state
let insightsDiscipline = 'all';
let insightsPanel = 'all';
let insightsBuilt = false;

function populateDisciplineSelect(selectEl, currentVal) {
  const counts = {};
  DATA.forEach(d => {
    const disc = d.discipline || 'Economics';
    counts[disc] = (counts[disc] || 0) + 1;
  });
  const ordered = [
    ...DISCIPLINE_ORDER.filter(k => counts[k]),
    ...Object.keys(counts).filter(k => !DISCIPLINE_ORDER.includes(k)).sort(),
  ];
  selectEl.innerHTML = `<option value="all">All disciplines (${DATA.length})</option>`
    + ordered.map(k => `<option value="${escapeHtml(k)}">${escapeHtml(k)} (${counts[k]})</option>`).join('');
  selectEl.value = (currentVal !== 'all' && counts[currentVal]) ? currentVal : 'all';
  return selectEl.value;
}

function populatePanelSelect(selectEl, selectedDiscipline, currentVal) {
  const subset = selectedDiscipline === 'all'
    ? DATA
    : DATA.filter(d => (d.discipline || 'Economics') === selectedDiscipline);
  const counts = {};
  subset.forEach(d => { counts[d.panel] = (counts[d.panel] || 0) + 1; });
  const panels = Object.keys(counts).sort((a, b) => counts[b] - counts[a] || a.localeCompare(b));
  selectEl.innerHTML = `<option value="all">All panels (${subset.length})</option>`
    + panels.map(p => {
      const lbl = PANEL_LABELS[p] || p;
      return `<option value="${escapeHtml(p)}">${escapeHtml(lbl)} (${counts[p]})</option>`;
    }).join('');
  selectEl.value = (currentVal !== 'all' && counts[currentVal]) ? currentVal : 'all';
  return selectEl.value;
}

function applySort() {
  if (sortMode === 'newest') displayOrder.sort((a, b) => parseDate(DATA[b].date) - parseDate(DATA[a].date));
  else if (sortMode === 'oldest') displayOrder.sort((a, b) => parseDate(DATA[a].date) - parseDate(DATA[b].date));
  else if (sortMode === 'random') displayOrder = shuffle(displayOrder);
}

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
    if (/^p(?:!=|=\?|≠|=)np$/i.test(t.val)) return /\bp\s*(?:!=|=\?|≠|=|vs\.?)\s*np\b/i;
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
  return displayOrder.map(i => DATA[i]).filter(d => {
    const disc = d.discipline || 'Economics';
    if (disciplineFilter !== 'all' && disc !== disciplineFilter) return false;
    if (panelFilter !== 'all' && d.panel !== panelFilter) return false;
    if (quotesOnly && !d.questions.some(q => q.quotes && q.quotes.length > 0)) return false;
    if (consensusFilter !== 'all') {
      if (consensusFilter === 'nonlikert') {
        const ok = d.questions.some(q => q.type === 'categorical' || q.type === 'open' || q.type === 'rating' || (q.options && q.options.length));
        if (!ok) return false;
      } else {
        const ok = d.questions.some(q => {
          const maj = q.consensus ? q.consensus.maj : (q.proviso ? computeProvisoMaj(q.proviso) : (q.rating ? q.rating.maj : null));
          return maj && majBucket(maj) === consensusFilter;
        });
        if (!ok) return false;
      }
    }
    if (matchers.length) {
      const searchableText = [
        d.title,
        disc,
        d.panel,
        d.source || '',
        (d.topics || []).join(' '),
        ...d.questions.map(q => (q.label || '') + ' ' + (q.text || '')),
        ...d.questions.flatMap(q => (q.options || []).map(o => o.label)),
      ].join(' ');
      if (!matchers.every(rx => rx.test(searchableText))) return false;
    }
    return true;
  });
}

function renderPolls(highlightSlug = '') {
  if (!dataLoaded) return;
  const items = getFiltered();
  if (highlightSlug) {
    const idx = items.findIndex(d => d._slug === highlightSlug);
    if (idx >= showCount) showCount = idx + 1;
  }
  const showing = items.slice(0, showCount);
  const quotesCount = items.filter(d => d.questions.some(q => q.quotes && q.quotes.length)).length;
  document.getElementById('result-count').textContent =
    `Showing ${showing.length} of ${items.length} matching surveys (${quotesCount} with expert quotes)`;

  const grid = document.getElementById('grid');
  if (!showing.length) {
    grid.innerHTML = '<div class="empty-state">No surveys match the current filters. Try clearing your search or discipline/panel filter.</div>';
    document.getElementById('load-more').style.display = 'none';
    return;
  }

  grid.innerHTML = showing.map(d => {
    const wa = 'https://web.archive.org/web/' + encodeURIComponent(d.url);
    const disc = d.discipline || 'Economics';
    const topicsStr = (d.topics && d.topics.length) ? ' · ' + d.topics.slice(0, 2).join(', ') : '';
    const qsHtml = d.questions.map((q, qIdx) => {
      if (q.type === 'proviso' && q.proviso) {
        const verdict = computeProvisoMaj(q.proviso);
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
        const rMax = q.rating.max != null ? q.rating.max : 5;
        const rMeta = classifyRating(q.rating);
        const scoreDisp = rMeta.isPct
          ? `${fmtScore(q.rating.mean, rMax)}%`
          : `${fmtScore(q.rating.mean, rMax)}/${fmtScore(rMax, rMax)}`;
        const verdict = rMeta.kind === 'bipolar-agree'
          ? `${q.rating.maj || 'Mixed'} (${scoreDisp})`
          : rMeta.kind === 'bipolar-falseness'
          ? `${q.rating.maj || 'Disagree'} (${scoreDisp} false)`
          : `Mean ${scoreDisp}`;
        const vCls = (rMeta.kind === 'bipolar-agree' || rMeta.kind === 'bipolar-falseness')
          ? (VERDICT_CLASS[q.rating.maj] || 'verdict-mixed')
          : 'verdict-categorical';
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
        const pair = getSharePair(q);
        let verdictText;
        let vCls = 'verdict-categorical';
        if (pair) {
          const verb = /^support/i.test(pair.pos.label) ? 'supportive' : 'agree';
          verdictText = `${pair.pos.pct}% ${verb}`;
          vCls = pair.pos.pct >= 70 ? 'verdict-strong-agree' : (pair.pos.pct >= 50 ? 'verdict-agree' : 'verdict-na');
        } else {
          const topLbl = q.options && q.options[0] ? q.options[0].label : 'Multi-choice';
          const shortTop = topLbl.length > 42 ? topLbl.slice(0, 42) + '...' : topLbl;
          verdictText = q.multiSelect ? `Multi-select · Top: ${shortTop}` : `Top choice: ${shortTop}`;
        }
        return `<div class="question-item">
          <div class="q-head">
            <span class="q-label">${escapeHtml(q.label || 'Policy choice')}</span>
            <span class="verdict ${vCls}">${escapeHtml(verdictText)}</span>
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
        <div class="poll-meta"><span class="panel-name">${escapeHtml(d.panel)}</span> · ${escapeHtml(disc)} · ${escapeHtml(d.date || 'Date unavailable')}${escapeHtml(topicsStr)}</div>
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

// Navigation
function activatePage(pageId) {
  document.querySelectorAll('.nav-link').forEach(btn => btn.classList.toggle('active', btn.dataset.page === pageId));
  document.querySelectorAll('.page').forEach(p => p.classList.toggle('active', p.id === 'page-' + pageId));
  if (pageId === 'insights' && dataLoaded && !insightsBuilt) buildInsights();
}

document.querySelectorAll('.nav-link').forEach(btn => {
  btn.addEventListener('click', () => activatePage(btn.dataset.page));
});

document.getElementById('brand-home').addEventListener('click', e => {
  e.preventDefault();
  activatePage('polls');
  window.scrollTo({ top: 0, behavior: 'smooth' });
});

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
document.getElementById('discipline-select').addEventListener('change', e => {
  disciplineFilter = e.target.value;
  panelFilter = populatePanelSelect(document.getElementById('panel-select'), disciplineFilter, panelFilter);
  showCount = perPage;
  renderPolls();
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

// ==================== INSIGHTS (WITH LIVE DISCIPLINE & PANEL FILTERS) ====================
function buildInsights() {
  if (!dataLoaded) return;
  insightsBuilt = true;

  const matchingSurveys = DATA.filter(d => {
    const disc = d.discipline || 'Economics';
    if (insightsDiscipline !== 'all' && disc !== insightsDiscipline) return false;
    if (insightsPanel !== 'all' && d.panel !== insightsPanel) return false;
    return true;
  });

  const allQ = [];
  matchingSurveys.forEach(d => {
    const disc = d.discipline || 'Economics';
    d.questions.forEach(q => {
      if (q.consensus) {
        const c = q.consensus;
        const active = (c.total || 0) - (c.dna || 0) - (c.no || 0);
        if (active <= 0) return;
        const agPct = 100 * ((c.sa || 0) + (c.a || 0)) / active;
        const dgPct = 100 * ((c.sd || 0) + (c.d || 0)) / active;
        const uPct = 100 * (c.u || 0) / active;
        allQ.push({
          kind: 'consensus', qRef: q,
          title: d.title, url: d.url, date: d.date, panel: d.panel, discipline: disc, slug: d._slug,
          label: q.label, text: q.text, maj: c.maj,
          agPct, dgPct, uPct, hasUncertainty: true,
        });
      } else if (q.type === 'proviso' && q.proviso) {
        const p = q.proviso;
        const agPct = (p.p_a || 0) + (p.p_ap || 0);
        const dgPct = p.p_d || 0;
        if (agPct + dgPct <= 0) return;
        allQ.push({
          kind: 'proviso', qRef: q,
          title: d.title, url: d.url, date: d.date, panel: d.panel, discipline: disc, slug: d._slug,
          label: q.label, text: q.text, maj: computeProvisoMaj(p),
          agPct, dgPct, uPct: 0, hasUncertainty: false,
        });
      } else if (q.type === 'rating' && q.rating) {
        const r = q.rating;
        const rKind = classifyRating(r).kind;
        if (rKind !== 'bipolar-agree' && rKind !== 'bipolar-falseness') return;
        const min = r.min != null ? r.min : 1;
        const max = r.max != null ? r.max : 5;
        const normPct = Math.max(0, Math.min(100, 100 * (r.mean - min) / (max - min)));
        const isFalseness = rKind === 'bipolar-falseness';
        allQ.push({
          kind: 'rating', rKind, qRef: q,
          title: d.title, url: d.url, date: d.date, panel: d.panel, discipline: disc, slug: d._slug,
          label: q.label, text: q.text, maj: r.maj || 'Mixed',
          agPct: isFalseness ? (100 - normPct) : normPct,
          dgPct: isFalseness ? normPct : (100 - normPct),
          uPct: 0, hasUncertainty: false,
        });
      }
    });
  });

  document.getElementById('insights-filter-summary').textContent =
    `Analyzing ${allQ.length.toLocaleString()} directional propositions across ${matchingSurveys.length.toLocaleString()} surveys`;

  const counts = {};
  ['Strong Agree', 'Agree', 'Lean Agree', 'Lean Disagree', 'Disagree', 'Strong Disagree', 'Uncertain', 'Mixed', 'N/A'].forEach(k => { counts[k] = 0; });
  allQ.forEach(q => { counts[q.maj] = (counts[q.maj] || 0) + 1; });

  const totalAgree = counts['Strong Agree'] + counts['Agree'] + counts['Lean Agree'];
  const totalDisagree = counts['Strong Disagree'] + counts['Disagree'] + counts['Lean Disagree'];

  const topAgree = [...allQ].sort((a, b) => b.agPct - a.agPct);
  const topDisagree = [...allQ].sort((a, b) => b.dgPct - a.dgPct);
  const topPolarized = [...allQ].filter(q => q.agPct > 15 && q.dgPct > 15)
    .sort((a, b) => Math.abs(a.agPct - a.dgPct) - Math.abs(b.agPct - b.dgPct));
  const topUncertain = [...allQ].filter(q => q.hasUncertainty && q.uPct > 0)
    .sort((a, b) => b.uPct - a.uPct);

  const sectionState = { agree: 10, disagree: 10, polarized: 10, uncertain: 10 };

  function renderInsightViz(item) {
    if (item.kind === 'proviso') return renderProviso(item.qRef);
    if (item.kind === 'rating') return renderRating(item.qRef);
    return renderBar(item.qRef.consensus, item.qRef.consensus.total);
  }

  function renderInsightRow(q, summaryText, vCls) {
    return `<div class="poll-row">
      <div class="poll-header">
        <h3 class="poll-title"><a href="${q.url}" target="_blank" rel="noopener">${escapeHtml(q.title)}${q.label ? ': ' + escapeHtml(q.label) : ''}</a></h3>
        <div class="poll-meta">
          <span class="verdict ${vCls}">${escapeHtml(summaryText)}</span>
          <span>· <span class="panel-name">${escapeHtml(q.panel)}</span> · ${escapeHtml(q.discipline)} · ${escapeHtml(q.date || '')}</span>
        </div>
      </div>
      <div class="q-statement">${escapeHtml(q.text || '')}</div>
      ${renderInsightViz(q)}
    </div>`;
  }

  function renderSection(id, items, labelFn, clsFn) {
    const el = document.getElementById('section-' + id);
    const btn = document.getElementById('btn-' + id);
    if (!items.length) {
      el.innerHTML = '<div class="empty-state">No propositions in this category for the selected filter.</div>';
      btn.style.display = 'none';
      return;
    }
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
      <strong>Methodology:</strong> Consensus tiers follow Delphi conventions (70% for strong consensus, 50% for standard majority, and 40% with a 20-point margin for lean). Percentages exclude "No opinion" and "Did not answer" so figures reflect experts who took a substantive position; 3-point proviso surveys combine unconditional and with-proviso agreement, and mean rating scales normalize scores across their scale range.
    </div>

    <div class="metrics-strip">
      <div class="metric-cell"><div class="metric-num" style="color:var(--a)">${totalAgree}</div><div class="metric-lbl">Agreement questions</div></div>
      <div class="metric-cell"><div class="metric-num" style="color:var(--d)">${totalDisagree}</div><div class="metric-lbl">Disagreement questions</div></div>
      <div class="metric-cell"><div class="metric-num" style="color:var(--u)">${counts['Uncertain']}</div><div class="metric-lbl">Uncertain questions</div></div>
      <div class="metric-cell"><div class="metric-num">${counts['Mixed']}</div><div class="metric-lbl">Mixed or divided</div></div>
    </div>

    <div class="section-block">
      <h2 class="section-heading">Strongest agreement</h2>
      <p class="section-desc">Propositions where vetted experts reach the broadest positive consensus.</p>
      <div class="sheet" id="section-agree"></div>
      <button type="button" class="primary-btn" id="btn-agree">Load more</button>
    </div>

    <div class="section-block">
      <h2 class="section-heading">Strongest disagreement</h2>
      <p class="section-desc">Propositions experts reject most decisively.</p>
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
      <p class="section-desc">Questions where experts most frequently answer uncertain, inconclusive, or neutral.</p>
      <div class="sheet" id="section-uncertain"></div>
      <button type="button" class="primary-btn" id="btn-uncertain">Load more</button>
    </div>
  `;

  const agreeLbl = q => q.kind === 'rating'
    ? `Mean ${fmtScore(q.qRef.rating.mean, q.qRef.rating.max || 5)}/${fmtScore(q.qRef.rating.max || 5, q.qRef.rating.max || 5)}${q.rKind === 'bipolar-falseness' ? ' false' : ''} (${q.maj})`
    : `${Math.round(q.agPct)}% agree (${q.maj})`;
  const disagreeLbl = q => q.kind === 'rating'
    ? `Mean ${fmtScore(q.qRef.rating.mean, q.qRef.rating.max || 5)}/${fmtScore(q.qRef.rating.max || 5, q.qRef.rating.max || 5)}${q.rKind === 'bipolar-falseness' ? ' false' : ''} (${q.maj})`
    : `${Math.round(q.dgPct)}% disagree (${q.maj})`;
  const polLbl = q => q.kind === 'rating'
    ? `Mean ${fmtScore(q.qRef.rating.mean, q.qRef.rating.max || 5)}/${fmtScore(q.qRef.rating.max || 5, q.qRef.rating.max || 5)} (Near midpoint)`
    : `${Math.round(q.agPct)}% agree / ${Math.round(q.dgPct)}% disagree`;

  renderSection('agree', topAgree, agreeLbl, () => 'verdict-strong-agree');
  renderSection('disagree', topDisagree, disagreeLbl, () => 'verdict-strong-disagree');
  renderSection('polarized', topPolarized, polLbl, () => 'verdict-mixed');
  renderSection('uncertain', topUncertain, q => `${Math.round(q.uPct)}% uncertain`, () => 'verdict-uncertain');

  document.getElementById('btn-agree').addEventListener('click', () => {
    sectionState.agree += 10;
    renderSection('agree', topAgree, agreeLbl, () => 'verdict-strong-agree');
  });
  document.getElementById('btn-disagree').addEventListener('click', () => {
    sectionState.disagree += 10;
    renderSection('disagree', topDisagree, disagreeLbl, () => 'verdict-strong-disagree');
  });
  document.getElementById('btn-polarized').addEventListener('click', () => {
    sectionState.polarized += 10;
    renderSection('polarized', topPolarized, polLbl, () => 'verdict-mixed');
  });
  document.getElementById('btn-uncertain').addEventListener('click', () => {
    sectionState.uncertain += 10;
    renderSection('uncertain', topUncertain, q => `${Math.round(q.uPct)}% uncertain`, () => 'verdict-uncertain');
  });
}

document.getElementById('insights-discipline').addEventListener('change', e => {
  insightsDiscipline = e.target.value;
  insightsPanel = populatePanelSelect(document.getElementById('insights-panel'), insightsDiscipline, insightsPanel);
  buildInsights();
});
document.getElementById('insights-panel').addEventListener('change', e => {
  insightsPanel = e.target.value;
  buildInsights();
});

// ==================== BOOTSTRAP EXTERNAL polls.json ====================
fetch('polls.json')
  .then(res => {
    if (!res.ok) throw new Error('HTTP ' + res.status);
    return res.json();
  })
  .then(loaded => {
    DATA = loaded;
    const usedSlugs = new Set();
    DATA.forEach(d => {
      if (!d.discipline) d.discipline = 'Economics';
      let sl = slugify(d);
      let k = 2;
      while (usedSlugs.has(sl)) { sl = slugify(d) + '-' + k++; }
      usedSlugs.add(sl);
      d._slug = sl;
      d.questions.forEach(q => {
        if (q.consensus) q.consensus.maj = computeMaj(q.consensus);
        if (q.proviso) q.proviso.maj = computeProvisoMaj(q.proviso);
      });
    });

    DATA.sort((a, b) => parseDate(b.date) - parseDate(a.date));
    displayOrder = [...Array(DATA.length).keys()];
    applySort();
    dataLoaded = true;

    const totalQuestions = DATA.reduce((s, d) => s + d.questions.length, 0);
    const distinctPanels = new Set(DATA.map(d => d.panel)).size;
    const distinctDisciplines = new Set(DATA.map(d => d.discipline || 'Economics')).size;
    document.getElementById('masthead-meta').textContent =
      `${DATA.length.toLocaleString()} surveys · ${totalQuestions.toLocaleString()} questions · ${distinctPanels} panels · ${distinctDisciplines} disciplines`;

    disciplineFilter = populateDisciplineSelect(document.getElementById('discipline-select'), disciplineFilter);
    panelFilter = populatePanelSelect(document.getElementById('panel-select'), disciplineFilter, panelFilter);
    insightsDiscipline = populateDisciplineSelect(document.getElementById('insights-discipline'), insightsDiscipline);
    insightsPanel = populatePanelSelect(document.getElementById('insights-panel'), insightsDiscipline, insightsPanel);

    const initialSlug = location.hash ? location.hash.slice(1) : '';
    renderPolls(initialSlug);
    if (initialSlug) {
      const target = document.getElementById(initialSlug);
      if (target) setTimeout(() => target.scrollIntoView({ behavior: 'smooth', block: 'start' }), 100);
    }
    if (document.getElementById('page-insights').classList.contains('active')) {
      buildInsights();
    }
  })
  .catch(err => {
    console.error('Failed to load polls.json:', err);
    document.getElementById('masthead-meta').textContent = 'Offline';
    document.getElementById('result-count').textContent = 'Unable to load polls.json';
    document.getElementById('grid').innerHTML =
      '<div class="empty-state">Could not load <code>polls.json</code>. If opening locally from disk, serve the <code>docs/</code> folder over HTTP (for example, <code>npx serve docs</code> or <code>python -m http.server -d docs</code>).</div>';
  });
</script>
</body>
</html>'''


if __name__ == '__main__':
    main()
