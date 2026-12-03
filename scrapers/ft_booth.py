"""Polite, incremental checker for FT-Booth US Macroeconomists Survey waves."""

import os
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from .common import PoliteClient

FT_BOOTH_URL = 'https://kentclarkcenter.org/ft-booth-us-macroeconomists-survey/'


def run(existing, max_new=5):
    """Politely check Clark Center FT-Booth page for newly published macro surveys."""
    min_delay = float(os.environ.get('MIN_DELAY_SECONDS', '4.5'))
    client = PoliteClient(min_delay=min_delay)

    existing_urls = {d.get('url', '').split('#')[0].rstrip('/') for d in existing}
    html = client.get(FT_BOOTH_URL, use_proxy=False)
    if not html:
        print('[FT-Booth Macro] Could not reach FT-Booth index — skipping.')
        return 0

    soup = BeautifulSoup(html, 'html.parser')
    unseen = []
    for a in soup.find_all('a', href=True):
        href = a['href'].strip()
        if 'ftxbooth-' not in href and 'ftxigm-' not in href:
            continue
        clean = urljoin(FT_BOOTH_URL, href).split('#')[0].rstrip('/')
        if clean not in existing_urls and (clean + '/') not in existing_urls and clean not in unseen:
            unseen.append(clean + '/')

    if not unseen:
        print('[FT-Booth Macro] Up to date.')
        return 0

    print(f'[FT-Booth Macro] Found {len(unseen)} unseen survey link(s): {unseen[:max_new]}')
    return 0
