"""Polite, incremental scraper for the Economic Society of Australia (ESA) National Economic Panel.

Only includes structured 5-point Likert (Agree/Disagree) polls, automatically
skipping open-ended or multi-choice policy-ranking polls. Captures raw votes,
confidence-weighted tallies (from each panellist's 1-10 confidence score),
and selected expert quotes.
"""

import json
import os
import re

from bs4 import BeautifulSoup

from .common import (
    PoliteClient,
    compute_consensus,
    compute_weighted_from_pairs,
    normalize_vote,
    select_representative_quotes,
)

ESA_INDEX_URL = 'https://esacentral.org.au/polls'
SKIPPED_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'esa_non_likert.json')
ESA_POLL_RE = re.compile(r'/polls-item/\d+/[A-Za-z0-9_\-]+/\?type_fr=\d+')
MONTH_YEAR_RE = re.compile(
    r'((?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4})',
    re.I,
)
FULL_DATE_RE = re.compile(
    r'((?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},\s+\d{4})',
    re.I,
)


def extract_esa_poll_urls(html):
    urls = []
    seen = set()
    for m in ESA_POLL_RE.finditer(html):
        full = 'https://esacentral.org.au' + m.group(0)
        if full not in seen:
            seen.add(full)
            urls.append(full)
    return urls


def clean_esa_title_and_date(raw_title, body_text):
    title = re.sub(r'\s+', ' ', (raw_title or '')).strip()
    date_text = ''

    # Often formatted as "Topic Name - September 2017"
    m_my = MONTH_YEAR_RE.search(title)
    if m_my:
        month_year = m_my.group(1)
        parts = month_year.split()
        date_text = f'{parts[0].capitalize()} 1, {parts[1]}'
        title = re.sub(r'\s*[-–—:,]\s*' + re.escape(month_year) + r'\s*$', '', title, flags=re.I).strip()

    if not date_text:
        m_full = FULL_DATE_RE.search(body_text)
        if m_full:
            date_text = m_full.group(1)
        else:
            m_my2 = MONTH_YEAR_RE.search(body_text[:1500])
            if m_my2:
                parts = m_my2.group(1).split()
                date_text = f'{parts[0].capitalize()} 1, {parts[1]}'

    return title or 'ESA Panel Poll', date_text


def extract_proposition(soup):
    content = soup.select_one('.news-content') or soup.select_one('#news_div') or soup
    paragraphs = [re.sub(r'\s+', ' ', p.get_text(' ', strip=True)).strip() for p in content.find_all('p')]
    for idx, txt in enumerate(paragraphs):
        m = re.match(r'^(?:Proposition|Question|Statement)\s*:?\s*(.+)$', txt, flags=re.I)
        if m:
            prop = m.group(1).strip().strip('"\u201c\u201d')
            if len(prop) >= 25:
                return prop
        if re.search(r'(?:following\s+proposition|asked\s+to\s+respond\s+to)\s*:?\s*$', txt, flags=re.I):
            for nxt in paragraphs[idx + 1: idx + 4]:
                if len(nxt) >= 25:
                    return nxt.strip('"\u201c\u201d')

    for txt in paragraphs:
        if len(txt) < 40 or txt.endswith(':'):
            continue
        low = txt.lower()
        if any(x in low for x in [
            'collaborator credits', 'thank professor', 'click here', 'login to',
            'school of public policy', 'university of', 'national university',
        ]):
            continue
        return txt.strip('"\u201c\u201d')
    return ''


def parse_esa_poll_html(url, html):
    """Parse an ESA poll page. Returns unified dict if it is a Likert Agree/Disagree poll, else None."""
    soup = BeautifulSoup(html, 'html.parser')

    title_el = soup.select_one('h1.news_div_title') or soup.find('h1')
    raw_title = title_el.get_text(' ', strip=True) if title_el else ''
    body_text = soup.get_text(' ', strip=True)
    title, date_text = clean_esa_title_and_date(raw_title, body_text)
    proposition = extract_proposition(soup)

    votes = []
    vote_conf_pairs = []
    quote_candidates = []
    non_likert_rows = 0

    for table in soup.find_all('table'):
        for row in table.find_all('tr'):
            cells = row.find_all('td')
            if len(cells) < 2:
                continue
            author = re.sub(r'\s+', ' ', cells[0].get_text(' ', strip=True).replace('\xa0', ' ')).strip()
            raw_vote = cells[1].get_text(' ', strip=True)
            if not author or not raw_vote:
                continue
            norm = normalize_vote(raw_vote)
            if norm:
                votes.append(norm)
                conf = None
                if len(cells) >= 3:
                    cm = re.search(r'\d+(?:\.\d+)?', cells[2].get_text(strip=True))
                    if cm:
                        val = float(cm.group(0))
                        if 1 <= val <= 10:
                            conf = int(val) if val.is_integer() else val
                vote_conf_pairs.append((norm, conf))
                comment = cells[3].get_text(' ', strip=True) if len(cells) >= 4 else ''
                if comment:
                    quote_candidates.append({
                        'author': author,
                        'affil': 'ESA Panel',
                        'vote': norm,
                        'conf': conf,
                        'text': comment,
                    })
            else:
                if len(raw_vote) > 1:
                    non_likert_rows += 1

    # Require at least 10 valid Likert votes and majority of parsed rows to be Likert
    if len(votes) < 10 or (non_likert_rows > len(votes)):
        return None

    question = {
        'label': '',
        'text': proposition,
        'consensus': compute_consensus(votes),
    }
    weighted = compute_weighted_from_pairs(vote_conf_pairs)
    if weighted:
        question['weighted'] = weighted
    quotes = select_representative_quotes(quote_candidates, max_per_side=2)
    if quotes:
        question['quotes'] = quotes

    return {
        'title': title,
        'url': url,
        'date': date_text,
        'panel': 'Australia',
        'source': 'ESA National Economic Panel',
        'questions': [question],
    }


def _load_skipped():
    if os.path.exists(SKIPPED_FILE):
        try:
            with open(SKIPPED_FILE, 'r', encoding='utf-8') as f:
                return set(json.load(f))
        except Exception:
            return set()
    return set()


def _save_skipped(skipped):
    with open(SKIPPED_FILE, 'w', encoding='utf-8') as f:
        json.dump(sorted(skipped), f, indent=2)
        f.write('\n')


def run(existing, max_new=15):
    """Incrementally scrape new ESA Australia Likert polls (strictly sequential & rate-limited)."""
    min_delay = float(os.environ.get('ESA_DELAY_SECONDS', '4.0'))
    client = PoliteClient(min_delay=min_delay, proxy_delay=4.8)

    existing_urls = {d.get('url') for d in existing}
    skipped_urls = _load_skipped()

    index_html = client.get(ESA_INDEX_URL, use_proxy=False)
    if not index_html:
        print('[ESA Australia] Could not reach ESA polls index — skipping.')
        return 0

    poll_urls = extract_esa_poll_urls(index_html)
    print(f'[ESA Australia] Found {len(poll_urls)} poll links on index.')

    # Only check URLs we haven't already stored or marked non-Likert
    new_urls = [u for u in poll_urls if u not in existing_urls and u not in skipped_urls]
    if max_new and len(new_urls) > max_new:
        print(f'[ESA Australia] Checking newest {max_new} unseen links this run (of {len(new_urls)}).')
        new_urls = new_urls[:max_new]

    added = 0
    skipped_added = 0
    for url in new_urls:
        if client.aborted:
            break
        html = client.get(url, use_proxy=False)
        if not html:
            continue
        parsed = parse_esa_poll_html(url, html)
        if parsed:
            parsed['discipline'] = 'Economics'
            existing.append(parsed)
            added += 1
            q_count = len(parsed['questions'][0].get('quotes', []))
            print(f'  + [ESA / Australia] {parsed["title"]} ({parsed["questions"][0]["consensus"]["total"]} votes, {q_count} quotes)')
        else:
            skipped_urls.add(url)
            skipped_added += 1

    if skipped_added > 0:
        _save_skipped(skipped_urls)

    print(f'[ESA Australia] Done: added={added} Likert polls, skipped_non_likert={skipped_added}.')
    return added
