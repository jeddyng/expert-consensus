"""Polite, incremental checker for William & Mary TRIP IR Scholar Snap Polls."""

import os
import re

from bs4 import BeautifulSoup

from .common import PoliteClient

TRIP_URL = 'https://trip.wm.edu/research/snap-polls'
SNAP_NUM_RE = re.compile(r'Snap[-_\s]+Poll[-_\s]+(\d+)', re.I)


def run(existing, max_new=5):
    """Check TRIP Snap Polls page politely for newly published Snap Poll reports (> 24)."""
    min_delay = float(os.environ.get('MIN_DELAY_SECONDS', '4.0'))
    client = PoliteClient(min_delay=min_delay)

    known_nums = set()
    for d in existing:
        m = re.search(r'#poll-(\d+)', d.get('url', ''))
        if m:
            known_nums.add(int(m.group(1)))
    max_known = max(known_nums) if known_nums else 24

    html = client.get(TRIP_URL, use_proxy=False)
    if not html:
        print('[TRIP IR] Could not reach TRIP Snap Polls index — skipping.')
        return 0

    soup = BeautifulSoup(html, 'html.parser')
    found_new = []
    for a in soup.find_all('a', href=True):
        m = SNAP_NUM_RE.search(a['href']) or SNAP_NUM_RE.search(a.get_text(' ', strip=True))
        if m:
            num = int(m.group(1))
            if num > max_known:
                found_new.append((num, a['href']))

    if not found_new:
        print(f'[TRIP IR] Up to date (latest Snap Poll in archive: #{max_known}).')
        return 0

    print(f'[TRIP IR] Detected new Snap Poll PDF report(s) for manual curation: {found_new[:max_new]}')
    return 0
