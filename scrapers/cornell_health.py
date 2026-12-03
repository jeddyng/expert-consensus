"""Polite, incremental checker for the Cornell Health Policy Insight Panel."""

import os
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from .common import PoliteClient

CORNELL_SURVEYS_URL = 'https://healthpolicycenter.cornell.edu/chpc/insight-panel/surveys/'


def run(existing, max_new=5):
    """Politely check Cornell Health Policy Insight Panel archive for unseen survey URLs."""
    min_delay = float(os.environ.get('MIN_DELAY_SECONDS', '4.5'))
    client = PoliteClient(min_delay=min_delay)

    existing_urls = {d.get('url', '').split('#')[0].rstrip('/') for d in existing}
    html = client.get(CORNELL_SURVEYS_URL, use_proxy=False)
    if not html:
        print('[Cornell Health] Could not reach CHPC Insight Panel surveys page — skipping.')
        return 0

    soup = BeautifulSoup(html, 'html.parser')
    unseen = []
    for card in soup.select('div.cards > div.card.type-surveys'):
        a = card.select_one('a[href*="/chpc/surveys/"]')
        if not a or not a.get('href'):
            continue
        clean = urljoin(CORNELL_SURVEYS_URL, a['href'].strip()).split('#')[0].rstrip('/')
        if clean.endswith('/feed') or clean == 'https://healthpolicycenter.cornell.edu/chpc/surveys':
            continue
        if clean not in existing_urls and (clean + '/') not in existing_urls and clean not in unseen:
            unseen.append(clean + '/')

    if not unseen:
        print('[Cornell Health] Up to date.')
        return 0

    print(f'[Cornell Health] Found {len(unseen)} unseen survey page(s): {unseen[:max_new]}')
    return 0
