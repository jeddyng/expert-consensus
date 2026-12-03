"""Polite, incremental checker for UK Centre for Macroeconomics (CFM) Panel Surveys."""

import os
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from .common import PoliteClient

CFM_INDEX_URL = 'https://www.cfmsurvey.org/surveys'


def run(existing, max_new=5):
    """Politely check CFM index for newly published UK economist panel surveys."""
    min_delay = float(os.environ.get('MIN_DELAY_SECONDS', '4.5'))
    client = PoliteClient(min_delay=min_delay)

    existing_urls = {d.get('url', '').split('#')[0].rstrip('/') for d in existing}
    html = client.get(CFM_INDEX_URL, use_proxy=False)
    if not html:
        print('[UK CFM] Could not reach CFM surveys index — skipping.')
        return 0

    soup = BeautifulSoup(html, 'html.parser')
    unseen = []
    for a in soup.find_all('a', href=True):
        href = a['href'].strip()
        if '/listsurveys/' not in href:
            continue
        clean = urljoin(CFM_INDEX_URL, href).split('#')[0].rstrip('/')
        if clean.endswith('/listsurveys'):
            continue
        if clean not in existing_urls and clean not in unseen:
            unseen.append(clean)

    if not unseen:
        print('[UK CFM] Up to date.')
        return 0

    print(f'[UK CFM] Found {len(unseen)} unseen survey link(s): {unseen[:max_new]}')
    return 0
