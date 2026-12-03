"""Polite, incremental checker for Netherlands Me Judice Economenpanel."""

import os
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from .common import PoliteClient

MEJUDICE_URL = 'https://www.mejudice.nl/economenpanel'


def run(existing, max_new=5):
    """Politely check Me Judice Economenpanel archive for unseen Dutch economist polls."""
    min_delay = float(os.environ.get('MIN_DELAY_SECONDS', '4.5'))
    client = PoliteClient(min_delay=min_delay)

    existing_urls = {d.get('url', '').split('#')[0].rstrip('/') for d in existing}
    html = client.get(MEJUDICE_URL, use_proxy=False)
    if not html:
        print('[NL Me Judice] Could not reach Me Judice index — skipping.')
        return 0

    soup = BeautifulSoup(html, 'html.parser')
    unseen = []
    for a in soup.find_all('a', href=True):
        href = a['href'].strip()
        if '/economenpanel/peiling/' not in href:
            continue
        clean = urljoin(MEJUDICE_URL, href).split('#')[0].rstrip('/')
        if clean not in existing_urls and clean not in unseen:
            unseen.append(clean)

    if not unseen:
        print('[NL Me Judice] Up to date.')
        return 0

    print(f'[NL Me Judice] Found {len(unseen)} unseen poll link(s): {unseen[:max_new]}')
    return 0
