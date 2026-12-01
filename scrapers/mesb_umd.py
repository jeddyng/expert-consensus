"""Polite, incremental checker for the UMD / GWU POMEPS Middle East Scholar Barometer."""

import os
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from .common import PoliteClient

MESB_URL = 'https://criticalissues.umd.edu/middle-east-scholar-barometer'
PDF_RE = re.compile(r'MESB|Scholar[%\s_-]*Barometer', re.I)


def run(existing, max_new=5):
    """Check UMD Critical Issues Poll MESB index politely for newly released wave questionnaires."""
    min_delay = float(os.environ.get('MIN_DELAY_SECONDS', '4.0'))
    client = PoliteClient(min_delay=min_delay)

    known_urls = {d.get('url', '').split('#')[0] for d in existing if d.get('panel') == 'Middle East Scholar Barometer'}

    html = client.get(MESB_URL, use_proxy=False)
    if not html:
        print('[MESB] Could not reach UMD Middle East Scholar Barometer page — skipping.')
        return 0

    soup = BeautifulSoup(html, 'html.parser')
    found_new = []
    for a in soup.find_all('a', href=True):
        href = a['href']
        if '.pdf' in href.lower() and (PDF_RE.search(href) or PDF_RE.search(a.get_text(' ', strip=True))):
            full_url = urljoin(MESB_URL, href)
            if full_url not in known_urls:
                found_new.append(full_url)

    # Known earlier pre-2023 waves are intentionally omitted unless curated; log any 2025+ questionnaires
    recent_new = [u for u in found_new if re.search(r'202[6-9]|203\d|Spring[%\s_-]*2025|Fall[%\s_-]*2025', u, re.I)]
    if not recent_new:
        print(f'[MESB] Up to date ({len(known_urls)} waves indexed through Winter 2025).')
        return 0

    print(f'[MESB] Detected new Middle East Scholar Barometer PDF questionnaire(s): {recent_new[:max_new]}')
    return 0
