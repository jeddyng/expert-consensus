"""Polite, incremental scraper for the KEFiM Greek Economists Panel."""

import os
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from .common import (
    PoliteClient,
    compute_consensus_from_counts,
    compute_weighted_from_pairs,
    select_representative_quotes,
)

KEFIM_HUB_URL = 'https://kefim.org/elliniko-panel-oikonomologon/'
EROTISI_RE = re.compile(r'erotisi-(\d+)', re.I)

VOTE_INT_MAP = {
    '5': 'Strongly Agree',
    '4': 'Agree',
    '3': 'Uncertain',
    '2': 'Disagree',
    '1': 'Strongly Disagree',
}


def _extract_date(soup):
    meta = soup.find('meta', attrs={'property': 'article:published_time'})
    if meta and meta.get('content'):
        return meta['content'][:10]
    t = soup.find('time')
    if t and t.get('datetime'):
        return t['datetime'][:10]
    if t:
        m = re.search(r'(\d{2})/(\d{2})/(\d{4})', t.get_text(' ', strip=True))
        if m:
            return f'{m.group(3)}-{m.group(2)}-{m.group(1)}'
    return ''


def _extract_question_text(soup):
    tbl = soup.find('table')
    if not tbl:
        return ''
    paras = []
    for p in tbl.find_all_previous('p'):
        txt = re.sub(r'\s+', ' ', p.get_text(' ', strip=True)).strip()
        if not txt or txt.startswith('(Ψήφος:'):
            continue
        if 'Αυτές είναι οι απαντήσεις τους' in txt:
            continue
        paras.append(txt)
        if len(paras) >= 2:
            break
    if paras:
        paras.reverse()
        return ' '.join(paras)
    return ''


def parse_kefim_page(html, url):
    soup = BeautifulSoup(html, 'html.parser')
    h1 = soup.find('h1')
    title = re.sub(r'\s+', ' ', h1.get_text(' ', strip=True)).strip() if h1 else url
    date_str = _extract_date(soup)
    q_text = _extract_question_text(soup) or title

    tbl = soup.find('table')
    if not tbl:
        return None

    sa = a = u = d = sd = 0
    weighted_pairs = []
    quote_candidates = []

    for tr in tbl.find_all('tr'):
        tds = tr.find_all('td')
        if len(tds) < 3:
            continue
        author = re.sub(r'\s+', ' ', tds[0].get_text(' ', strip=True)).strip()
        affil = re.sub(r'\s+', ' ', tds[1].get_text(' ', strip=True)).strip()
        vote_raw = re.sub(r'\s+', ' ', tds[2].get_text(' ', strip=True)).strip()
        vote_label = VOTE_INT_MAP.get(vote_raw)
        if not vote_label:
            continue

        if vote_raw == '5':
            sa += 1
        elif vote_raw == '4':
            a += 1
        elif vote_raw == '3':
            u += 1
        elif vote_raw == '2':
            d += 1
        elif vote_raw == '1':
            sd += 1

        conf = None
        if len(tds) >= 4:
            conf_raw = re.sub(r'[^\d]', '', tds[3].get_text(' ', strip=True))
            if conf_raw:
                conf = int(conf_raw)
                weighted_pairs.append((vote_label, conf))

        comment = ''
        if len(tds) >= 5:
            comment = re.sub(r'\s+', ' ', tds[4].get_text(' ', strip=True)).strip()
        if comment and author:
            quote_candidates.append({
                'author': author,
                'affil': affil,
                'vote': vote_label,
                'conf': conf,
                'text': comment,
            })

    if (sa + a + u + d + sd) == 0:
        return None

    consensus = compute_consensus_from_counts(sa=sa, a=a, u=u, d=d, sd=sd)
    weighted = compute_weighted_from_pairs(weighted_pairs) if weighted_pairs else None
    quotes = select_representative_quotes(quote_candidates)

    q_obj = {
        'label': f'KEFiM Question ({consensus["total"]} Greek Economists)',
        'text': q_text,
        'consensus': consensus,
        'quotes': quotes,
    }
    if weighted:
        q_obj['weighted'] = weighted

    m_num = EROTISI_RE.search(url)
    q_tag = f'Question #{m_num.group(1)}' if m_num else 'KEFiM Poll'
    return {
        'title': title,
        'url': url,
        'date': date_str or '2026-01-01',
        'panel': 'Greece (KEFiM)',
        'discipline': 'Economics',
        'cohort': 'Greek academic & policy economists (KEFiM Panel)',
        'source': f'KEFiM Greek Economists Panel ({q_tag}, N = {consensus["total"]})',
        'sourceType': 'academic',
        'topics': ['Greece', 'Economic Policy'],
        'questions': [q_obj],
    }


def run(existing, max_new=6):
    """Politely check KEFiM hub page for newly published Greek Economists Panel waves (> #77)."""
    min_delay = float(os.environ.get('MIN_DELAY_SECONDS', '4.5'))
    client = PoliteClient(min_delay=min_delay)

    existing_urls = {d.get('url', '').split('#')[0].rstrip('/') for d in existing}
    known_nums = []
    for u in existing_urls:
        m = EROTISI_RE.search(u)
        if m:
            known_nums.append(int(m.group(1)))
    max_known = max(known_nums) if known_nums else 77

    html = client.get(KEFIM_HUB_URL, use_proxy=False)
    if not html:
        print('[Greece KEFiM] Could not reach KEFiM index — skipping.')
        return 0

    soup = BeautifulSoup(html, 'html.parser')
    candidates = []
    seen = set()
    for a in soup.find_all('a', href=True):
        href = urljoin(KEFIM_HUB_URL, a['href'].strip()).split('#')[0].rstrip('/')
        if not href.startswith('https://kefim.org/elliniko-panel-oikonomologon-erotisi-'):
            continue
        clean = href + '/'
        if clean in seen or href in existing_urls or clean in existing_urls:
            continue
        m = EROTISI_RE.search(href)
        if not m or int(m.group(1)) <= max_known:
            continue
        seen.add(clean)
        candidates.append((int(m.group(1)), clean))

    if not candidates:
        print(f'[Greece KEFiM] Up to date (latest indexed wave: #{max_known}).')
        return 0

    added = 0
    for _, url in sorted(candidates)[: (max_new or 6)]:
        if client.aborted:
            break
        page_html = client.get(url, use_proxy=False)
        if not page_html:
            continue
        entry = parse_kefim_page(page_html, url)
        if entry:
            existing.append(entry)
            added += 1
            print(f'  [Greece KEFiM] Added {entry["title"]}')
    return added
