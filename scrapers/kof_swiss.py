"""Polite, incremental checker for ETH Zurich KOF-NZZ Swiss Economists Surveys."""

import os
import re

from bs4 import BeautifulSoup

from .common import PoliteClient

KOF_INDEX_URL = 'https://kof.ethz.ch/en/surveys/experts-surveys/economists-surveys.html'


def run(existing, max_new=5):
    """Politely check KOF ETH Zurich index for unseen Swiss Economists Survey press releases."""
    min_delay = float(os.environ.get('MIN_DELAY_SECONDS', '4.0'))
    client = PoliteClient(min_delay=min_delay)

    existing_urls = {d.get('url', '').split('#')[0].rstrip('/') for d in existing}
    html = client.get(KOF_INDEX_URL, use_proxy=False)
    if not html:
        print('[KOF Switzerland] Could not reach KOF index — skipping.')
        return 0

    soup = BeautifulSoup(html, 'html.parser')
    unseen = []
    for a in soup.find_all('a', href=True):
        href = a['href'].strip()
        if '/news-and-events/' not in href or 'oekonomenumfrage' not in href.lower() and 'economists-survey' not in href.lower():
            continue
        full = href if href.startswith('http') else 'https://kof.ethz.ch' + href
        clean = full.split('#')[0].rstrip('/')
        if clean not in existing_urls and clean not in unseen:
            unseen.append(clean)

    if not unseen:
        print('[KOF Switzerland] Up to date.')
        return 0

    print(f'[KOF Switzerland] Found {len(unseen)} new survey release link(s): {unseen[:max_new]}')
    return 0
