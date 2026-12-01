"""Polite, incremental scraper for Foreign Affairs 'Ask the Experts' scholar surveys."""

import os
import re
from datetime import datetime

from bs4 import BeautifulSoup

from .common import (
    PoliteClient,
    compute_consensus_from_counts,
    compute_weighted_from_pairs,
    normalize_vote,
)

FA_INDEX_URL = 'https://www.foreignaffairs.com/browse/ask-the-experts'
FA_LINK_RE = re.compile(r'https?://www\.foreignaffairs\.com/ask-the-experts/[A-Za-z0-9_/\-]+|/ask-the-experts/[A-Za-z0-9_/\-]+')
FORECAST_SKIP_SLUGS = {
    'global-economy-headed-toward-recession',
    'when-will-pandemic-end',
    'worst-covid-19-yet-come',
}


def _format_iso_date(raw):
    if not raw:
        return ''
    m = re.match(r'(\d{4})-(\d{2})-(\d{2})', raw.strip())
    if not m:
        return ''
    dt = datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    return f"{dt.strftime('%B')} {dt.day}, {dt.year}"


def extract_fa_urls(html):
    urls = []
    seen = set()
    for m in FA_LINK_RE.finditer(html):
        u = m.group(0).rstrip('"\' >')
        if u.startswith('/'):
            u = 'https://www.foreignaffairs.com' + u
        slug = u.rstrip('/').split('/')[-1]
        if slug in FORECAST_SKIP_SLUGS or slug == 'ask-the-experts':
            continue
        if u not in seen:
            seen.add(u)
            urls.append(u)
    return urls


def parse_fa_html(url, html):
    soup = BeautifulSoup(html, 'html.parser')

    canon = soup.find('link', rel='canonical')
    final_url = canon['href'].strip() if (canon and canon.get('href')) else url

    og_title = soup.find('meta', property='og:title')
    title = og_title['content'].strip() if (og_title and og_title.get('content')) else ''
    if not title and soup.find('h1'):
        title = soup.find('h1').get_text(' ', strip=True)
    title = re.sub(r'\s*\|\s*Foreign Affairs.*$', '', title, flags=re.I).strip()

    pub_meta = soup.find('meta', property='article:published_time')
    date_str = _format_iso_date(pub_meta['content']) if (pub_meta and pub_meta.get('content')) else ''
    if not date_str:
        m_url = re.search(r'/(\d{4}-\d{2}-\d{2})/', final_url)
        if m_url:
            date_str = _format_iso_date(m_url.group(1))

    statement = title
    for h3 in soup.find_all('h3'):
        if 'debate statement' in h3.get_text(' ', strip=True).lower():
            nxt = h3.find_next_sibling('h3')
            if nxt:
                statement = re.sub(r'\s+', ' ', nxt.get_text(' ', strip=True)).strip()
            break

    def _bar_count(label):
        m = re.search(rf'>{re.escape(label)}<br>\s*(\d+)\s*<', html, flags=re.I)
        return int(m.group(1)) if m else 0

    sd = _bar_count('Strongly Disagree')
    d = _bar_count('Disagree')
    u = _bar_count('Neutral')
    a = _bar_count('Agree')
    sa = _bar_count('Strongly Agree')

    quotes = []
    vote_conf_pairs = []
    fallback_counts = {'Strongly Agree': 0, 'Agree': 0, 'Uncertain': 0, 'Disagree': 0, 'Strongly Disagree': 0}

    for exp in soup.select('.expert'):
        h3 = exp.find('h3')
        author = re.sub(r'\s+', ' ', h3.get_text(' ', strip=True)).strip() if h3 else ''
        aff_el = exp.select_one('.c-text-secondary')
        affil = re.sub(r'\s+', ' ', aff_el.get_text(' ', strip=True)).strip() if aff_el else ''
        op_el = exp.find('div', id=re.compile(r'^expert-\d+-opinion$'))
        text = re.sub(r'\s+', ' ', op_el.get_text(' ', strip=True)).strip() if op_el else ''

        vote = None
        conf = None
        for h4 in exp.find_all('h4'):
            lbl = h4.get_text(' ', strip=True).lower()
            p = h4.find_next_sibling('p')
            if not p:
                continue
            val_txt = p.get_text(' ', strip=True)
            if 'position' in lbl:
                vote = normalize_vote(val_txt)
            elif 'confidence' in lbl and val_txt.isdigit():
                conf = int(val_txt)

        if vote:
            fallback_counts[vote] = fallback_counts.get(vote, 0) + 1
            if conf is not None:
                vote_conf_pairs.append((vote, conf))
        if author and vote and len(text) >= 20:
            q_entry = {'author': author, 'vote': vote, 'text': text}
            if affil:
                q_entry['affil'] = affil
            if conf is not None:
                q_entry['conf'] = conf
            quotes.append(q_entry)

    if (sa + a + u + d + sd) == 0:
        sa = fallback_counts['Strongly Agree']
        a = fallback_counts['Agree']
        u = fallback_counts['Uncertain']
        d = fallback_counts['Disagree']
        sd = fallback_counts['Strongly Disagree']

    if (sa + a + u + d + sd) == 0:
        return None

    consensus = compute_consensus_from_counts(sa=sa, a=a, u=u, d=d, sd=sd, no=0)
    q_item = {
        'label': 'Debate Statement',
        'text': statement,
        'consensus': consensus,
        'quotes': quotes,
    }
    weighted = compute_weighted_from_pairs(vote_conf_pairs)
    if weighted:
        q_item['weighted'] = weighted

    return {
        'discipline': 'Political Science & IR',
        'panel': 'Foreign Affairs',
        'source': 'Foreign Affairs Ask the Experts',
        'title': title or statement,
        'date': date_str or 'January 1, 2024',
        'url': final_url,
        'topics': ['International Relations', 'Foreign Policy'],
        'questions': [q_item],
    }


def run(existing, max_new=10):
    """Incrementally fetch unseen Foreign Affairs Ask the Experts polls."""
    min_delay = float(os.environ.get('MIN_DELAY_SECONDS', '4.0'))
    client = PoliteClient(min_delay=min_delay)

    existing_urls = {d.get('url', '').rstrip('/') for d in existing}
    existing_slugs = {u.split('/')[-1] for u in existing_urls if 'foreignaffairs.com' in u}

    index_html = client.get(FA_INDEX_URL, use_proxy=False)
    if not index_html:
        print('[Foreign Affairs] Could not load index page — skipping.')
        return 0

    candidate_urls = extract_fa_urls(index_html)
    new_urls = [
        u for u in candidate_urls
        if u.rstrip('/') not in existing_urls and u.rstrip('/').split('/')[-1] not in existing_slugs
    ]
    if max_new and len(new_urls) > max_new:
        new_urls = new_urls[:max_new]

    added = 0
    for url in new_urls:
        if client.aborted:
            break
        html = client.get(url, use_proxy=False)
        if not html:
            continue
        parsed = parse_fa_html(url, html)
        if parsed and parsed['url'].rstrip('/') not in existing_urls:
            existing.append(parsed)
            existing_urls.add(parsed['url'].rstrip('/'))
            added += 1
            print(f'  + [Foreign Affairs] {parsed["title"]} ({parsed["questions"][0]["consensus"]["total"]} experts)')

    print(f'[Foreign Affairs] Done: added={added}')
    return added
