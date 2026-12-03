"""Polite, incremental checker for Finland Ekonomistikone Economist Panel."""

import os
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from .common import PoliteClient

EKO_INDEX_URL = 'https://www.ekonomistikone.fi/'


def run(existing, max_new=5):
    """Politely check Ekonomistikone homepage for newly reactivated Finnish economist polls."""
    min_delay = float(os.environ.get('MIN_DELAY_SECONDS', '4.5'))
    client = PoliteClient(min_delay=min_delay)

    existing_urls = {d.get('url', '').split('#')[0].rstrip('/') for d in existing}
    html = client.get(EKO_INDEX_URL, use_proxy=False)
    if not html:
        print('[Finland Ekonomistikone] Could not reach index — skipping.')
        return 0

    soup = BeautifulSoup(html, 'html.parser')
    unseen = []
    for art in soup.select('article.category-artikkelit'):
        if 'category-media' in (art.get('class') or []):
            continue
        a = art.select_one('h2 a[href]')
        if not a:
            continue
        clean = urljoin(EKO_INDEX_URL, a['href'].strip()).split('#')[0].rstrip('/')
        if clean not in existing_urls and (clean + '/') not in existing_urls and clean not in unseen:
            unseen.append(clean + '/')

    if not unseen:
        print('[Finland Ekonomistikone] Up to date.')
        return 0

    print(f'[Finland Ekonomistikone] Found {len(unseen)} unseen poll link(s): {unseen[:max_new]}')
    return 0
