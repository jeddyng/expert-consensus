"""Polite, incremental checker for Bright Line Watch replication CSV releases."""

import csv
import io
import os
import re
from datetime import datetime

from bs4 import BeautifulSoup

from .common import PoliteClient, compute_consensus_from_counts

BLW_DATA_URL = 'https://brightlinewatch.org/survey-data-and-replication-material/'
WAVE_CSV_RE = re.compile(r'w(?:ave[-_]?)?(\d+)[^/]*expert[^/]*\.csv', re.I)


def _rating_maj(mean_val):
    if mean_val >= 70:
        return 'Strong Agree'
    if mean_val >= 58:
        return 'Agree'
    if mean_val >= 53:
        return 'Lean Agree'
    if mean_val <= 30:
        return 'Strong Disagree'
    if mean_val <= 42:
        return 'Disagree'
    if mean_val <= 47:
        return 'Lean Disagree'
    return 'Mixed'


def run(existing, max_new=3):
    """Check Bright Line Watch data index for newly published expert survey waves (> Wave 30)."""
    min_delay = float(os.environ.get('MIN_DELAY_SECONDS', '4.0'))
    client = PoliteClient(min_delay=min_delay)

    known_waves = set()
    for d in existing:
        m = re.search(r'#wave(\d+)', d.get('url', ''))
        if m:
            known_waves.add(int(m.group(1)))
    max_known_wave = max(known_waves) if known_waves else 30

    html = client.get(BLW_DATA_URL, use_proxy=False)
    if not html:
        print('[Bright Line Watch] Could not reach replication index — skipping.')
        return 0

    soup = BeautifulSoup(html, 'html.parser')
    wave_links = {}
    for a in soup.find_all('a', href=True):
        href = a['href'].strip()
        m = WAVE_CSV_RE.search(href)
        if not m:
            continue
        wave_num = int(m.group(1))
        if wave_num > max_known_wave and wave_num not in wave_links:
            wave_links[wave_num] = href

    if not wave_links:
        print(f'[Bright Line Watch] Up to date (latest indexed wave: {max_known_wave}).')
        return 0

    added = 0
    for wave_num in sorted(wave_links.keys())[: (max_new or 3)]:
        if client.aborted:
            break
        csv_url = wave_links[wave_num]
        csv_text = client.get(csv_url, use_proxy=False)
        if not csv_text:
            continue

        reader = list(csv.reader(io.StringIO(csv_text)))
        if len(reader) < 5:
            continue
        hdr = reader[0]
        rows = [r for r in reader[1:] if len(r) == len(hdr)]

        questions = []
        # Extract standard PERF_1..3 checks on executive power if present
        perf_defs = [
            ('PERF_1', 'Congressional Constraint on Executive Power', 'The U.S. meets the democratic standard that the legislature effectively limits executive power.'),
            ('PERF_2', 'Lower Federal Courts\' Constraint on Executive Power', 'The U.S. meets the democratic standard that lower federal courts effectively limit executive power.'),
            ('PERF_3', 'Supreme Court Constraint on Executive Power', 'The U.S. meets the democratic standard that the Supreme Court effectively limits executive power.'),
        ]
        for col, label, stmt in perf_defs:
            if col not in hdr:
                continue
            idx = hdr.index(col)
            sd = d = a = sa = no = 0
            for r in rows:
                v = r[idx].strip()
                if v == '1':
                    sd += 1
                elif v == '2':
                    d += 1
                elif v == '3':
                    a += 1
                elif v == '4':
                    sa += 1
                elif v == '5':
                    no += 1
            if (sa + a + d + sd) >= 20:
                questions.append({
                    'label': label,
                    'text': stmt,
                    'consensus': compute_consensus_from_counts(sa=sa, a=a, u=0, d=d, sd=sd, no=no),
                })

        for r_col in ('rusa_now', 'rating_USA', 'rusa_now_1'):
            if r_col in hdr:
                idx = hdr.index(r_col)
                vals = []
                for r in rows:
                    try:
                        val = float(r[idx].strip())
                        if 0 <= val <= 100:
                            vals.append(val)
                    except ValueError:
                        pass
                if len(vals) >= 20:
                    mean_v = round(sum(vals) / len(vals), 1)
                    questions.append({
                        'label': 'U.S. Democratic Performance Rating (0–100)',
                        'text': 'Overall expert rating of how well democracy is currently functioning in the United States (0–100 scale).',
                        'type': 'rating',
                        'total': len(vals),
                        'rating': {
                            'mean': mean_v, 'min': 0, 'mid': 50, 'max': 100,
                            'minLabel': '0 Complete dictatorship', 'midLabel': '50 Midpoint', 'maxLabel': '100 Democratic ideal',
                            'maj': _rating_maj(mean_v),
                        },
                    })
                    break

        if questions:
            now = datetime.utcnow()
            existing.append({
                'discipline': 'Political Science & IR',
                'panel': 'Bright Line Watch',
                'source': f'Bright Line Watch Wave {wave_num} Expert Survey',
                'title': f'Bright Line Watch Wave {wave_num}: Executive Constraints and Democratic Performance',
                'date': f"{now.strftime('%B')} 1, {now.year}",
                'url': f'https://brightlinewatch.org/survey-data-and-replication-material/#wave{wave_num}',
                'topics': ['American Democracy', 'Checks and Balances'],
                'questions': questions,
            })
            added += 1
            print(f'  + [Bright Line Watch] Wave {wave_num} ({len(questions)} questions)')

    print(f'[Bright Line Watch] Done: added={added}')
    return added
