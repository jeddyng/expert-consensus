#!/usr/bin/env python3
"""
Incremental scraper for IGM/Clark Center economist expert polls.
Only fetches new surveys not already in polls_data.json.

Works both locally (direct access to kentclarkcenter.org) and on GitHub Actions
(where direct requests return HTTP 403 from datacenter IPs, so it automatically
falls back to crawling newest-first archive pages and surveys via r.jina.ai
with rate-limit pacing).
"""

import json
import os
import re
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests
from bs4 import BeautifulSoup

BASE_HEADERS = {
    'User-Agent': (
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
        'AppleWebKit/537.36 (KHTML, like Gecko) '
        'Chrome/131.0.0.0 Safari/537.36'
    ),
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
}
PROXY_HEADERS = {
    **BASE_HEADERS,
    'X-Return-Format': 'html',
}
VALID_VOTES = {
    'Strongly Agree', 'Agree', 'Uncertain', 'Disagree',
    'Strongly Disagree', 'No Opinion', 'Did Not Answer',
}
PANEL_CLASS_MAP = {
    'survey_group-us': 'US',
    'survey_group-europe': 'Europe',
    'survey_group-finance': 'Finance',
}
NON_SURVEY_SLUGS = {'page', 'feed'}

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'polls_data.json')

# USE_PROXY:
#   "auto" (default) -> try direct first; fall back to r.jina.ai if blocked (403)
#   "1"              -> always use r.jina.ai
#   "0"              -> always fetch directly (no proxy)
USE_PROXY_MODE = os.environ.get('USE_PROXY', 'auto').strip().lower()
PROXY_PREFIX = 'https://r.jina.ai/'
PROXY_DELAY_SECONDS = float(os.environ.get('PROXY_DELAY_SECONDS', '3.5'))
MAX_ARCHIVE_PAGES = int(os.environ.get('MAX_ARCHIVE_PAGES', '5'))

SURVEY_URL_RE = re.compile(r'https://kentclarkcenter\.org/surveys/([A-Za-z0-9_\-]+)/')
DATE_RE = re.compile(
    r'((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},\s+\d{4})'
)


def extract_survey_urls(text):
    urls = set()
    for m in SURVEY_URL_RE.finditer(text):
        slug = m.group(1)
        if slug.lower() not in NON_SURVEY_SLUGS:
            urls.add(m.group(0))
    return urls


def fetch_html(url, use_proxy=False, max_retries=3):
    """Fetch a URL directly or via r.jina.ai with retry/backoff for 429 & 5xx."""
    target = (PROXY_PREFIX + url) if use_proxy else url
    headers = PROXY_HEADERS if use_proxy else BASE_HEADERS

    for attempt in range(1, max_retries + 1):
        try:
            r = requests.get(target, headers=headers, timeout=60)
            if r.status_code == 200:
                return r.text
            if r.status_code in (429, 500, 502, 503, 504) and attempt < max_retries:
                retry_after = r.headers.get('Retry-After')
                wait = int(retry_after) if (retry_after and retry_after.isdigit()) else 20 * attempt
                print(f'  HTTP {r.status_code} for {url}; retrying in {wait}s (attempt {attempt}/{max_retries})')
                time.sleep(wait)
                continue
            print(f'  HTTP {r.status_code} for {target}')
            return None
        except requests.RequestException as e:
            if attempt < max_retries:
                wait = 10 * attempt
                print(f'  Error fetching {url}: {e}; retrying in {wait}s')
                time.sleep(wait)
                continue
            print(f'  Error fetching {url}: {e}')
            return None
    return None


def try_direct_sitemap():
    """Attempt to fetch the full WordPress sitemap directly. Returns set of URLs or None."""
    try:
        r = requests.get(
            'https://kentclarkcenter.org/survey-sitemap.xml',
            headers=BASE_HEADERS, timeout=60,
        )
        if r.status_code != 200:
            print(f'Direct sitemap returned HTTP {r.status_code}')
            return None
        urls = extract_survey_urls(r.text)
        if len(urls) < 500:
            print(f'Direct sitemap truncated ({len(urls)} URLs); ignoring.')
            return None
        return urls
    except requests.RequestException as e:
        print(f'Direct sitemap failed: {e}')
        return None


def discover_new_urls_via_archive(existing_urls):
    """Crawl newest-first /surveys/ archive pages via r.jina.ai until caught up."""
    discovered_new = set()
    for page in range(1, MAX_ARCHIVE_PAGES + 1):
        archive_url = (
            'https://kentclarkcenter.org/surveys/'
            if page == 1
            else f'https://kentclarkcenter.org/surveys/page/{page}/'
        )
        if page > 1:
            time.sleep(PROXY_DELAY_SECONDS)
        html = fetch_html(archive_url, use_proxy=True)
        if not html:
            if page == 1:
                raise SystemExit('Failed to fetch /surveys/ archive page 1 via proxy — aborting.')
            break

        page_urls = extract_survey_urls(html)
        print(f'Archive page {page} (proxy): {len(page_urls)} survey URLs found')
        if page == 1 and len(page_urls) < 3:
            raise SystemExit(
                f'Only {len(page_urls)} survey URLs on archive page 1 — aborting '
                f'(likely a blocked or broken proxy response).'
            )

        page_new = page_urls - existing_urls - discovered_new
        discovered_new.update(page_new)
        if not page_new and existing_urls:
            break

    return discovered_new


def discover_new_urls(existing_urls):
    """Return (new_urls_set, use_proxy_for_pages)."""
    if USE_PROXY_MODE != '1':
        sitemap_urls = try_direct_sitemap()
        if sitemap_urls is not None:
            print(f'Sitemap URLs (direct): {len(sitemap_urls)}')
            return (sitemap_urls - existing_urls), False
        if USE_PROXY_MODE == '0':
            raise SystemExit('Direct sitemap fetch failed and USE_PROXY=0 — aborting.')
        print('Falling back to r.jina.ai newest-first archive crawl...')

    new_urls = discover_new_urls_via_archive(existing_urls)
    return new_urls, True


def compute_consensus(votes):
    total = len(votes)
    c = Counter(votes)
    d = {
        k: c.get(v, 0)
        for k, v in [
            ('sa', 'Strongly Agree'), ('a', 'Agree'), ('u', 'Uncertain'),
            ('d', 'Disagree'), ('sd', 'Strongly Disagree'),
            ('no', 'No Opinion'), ('dna', 'Did Not Answer'),
        ]
    }
    d['total'] = total
    active = total - d['dna']
    if active > 0:
        for k in ['sa', 'a', 'u', 'd', 'sd', 'no']:
            d[f'p_{k}'] = round(100 * d[k] / active, 1)
        ag = d['sa'] + d['a']
        dg = d['sd'] + d['d']
        if ag / active > 0.5:
            d['maj'] = 'Agree'
        elif dg / active > 0.5:
            d['maj'] = 'Disagree'
        elif d['u'] / active > 0.4:
            d['maj'] = 'Uncertain'
        else:
            d['maj'] = 'Mixed'
    else:
        for k in ['sa', 'a', 'u', 'd', 'sd', 'no']:
            d[f'p_{k}'] = 0
        d['maj'] = 'N/A'
    return d


def extract_votes_from_table(table):
    votes = []
    for row in table.find_all('tr'):
        cells = row.find_all('td')
        if len(cells) >= 3:
            v = cells[2].get_text(strip=True)
            if v in VALID_VOTES:
                votes.append(v)
    return votes


def detect_panel(soup):
    # Legacy markup: <a href=".../survey_group/...">Panel Name</a>
    for a in soup.find_all('a', href=True):
        if '/survey_group/' in a['href']:
            text = a.get_text(strip=True)
            if text:
                return text

    # Current markup: WordPress post container carries survey_group-{us|europe|finance}
    for el in soup.find_all(class_=True):
        classes = el.get('class') or []
        for cls in classes:
            if cls.lower() in PANEL_CLASS_MAP:
                return PANEL_CLASS_MAP[cls.lower()]

    return 'US'


def parse_survey(url, use_proxy=False):
    """Parse a single survey page. Returns dict or None."""
    html = fetch_html(url, use_proxy=use_proxy)
    if not html:
        return None
    soup = BeautifulSoup(html, 'html.parser')

    h1 = soup.find('h1')
    title = h1.get_text(strip=True) if h1 else 'Unknown'

    # Date: require a full "Month DD, YYYY" match, not just a leading
    # month-like token (which used to grab the page title by mistake).
    date_text = ''
    for t in (soup.find('main') or soup).stripped_strings:
        m = DATE_RE.search(t)
        if m:
            date_text = m.group(1).strip()
            break

    panel = detect_panel(soup)

    # Question texts (multi-question polls)
    qtexts = {}
    for h3 in soup.find_all('h3'):
        m = re.match(r'Question\s+([A-Z]):', h3.get_text(strip=True))
        if m:
            h4 = h3.find_next('h4')
            if h4:
                qtexts[m.group(1)] = h4.get_text(strip=True)

    # Single-question fallback
    if not qtexts:
        for h4 in soup.find_all('h4'):
            t = h4.get_text(strip=True)
            if len(t) > 30 and not any(
                x in t.lower() for x in ['participant', 'recent', 'clark center']
            ):
                qtexts['solo'] = t
                break

    # Find vote tables
    vote_tables = []
    for table in soup.find_all('table'):
        header_row = table.find('tr')
        if header_row:
            headers = [c.get_text(strip=True) for c in header_row.find_all(['th', 'td'])]
            if 'Vote' in headers or 'Confidence' in headers:
                vote_tables.append(table)

    questions = []

    # Strategy 1: match "Question X Participant Responses" headers to tables
    for h3 in soup.find_all('h3'):
        txt = h3.get_text(strip=True)
        m = re.match(r'(Question\s+[A-Z])\s+Participant Responses', txt)
        if not m and txt == 'Participant Responses':
            m_label = ''
        elif m:
            m_label = m.group(1)
        else:
            continue
        table = h3.find_next('table')
        if not table:
            continue
        votes = extract_votes_from_table(table)
        if votes:
            letter_match = re.match(r'Question\s+([A-Z])', m_label)
            qtext = ''
            if letter_match:
                qtext = qtexts.get(letter_match.group(1), '')
            elif 'solo' in qtexts:
                qtext = qtexts['solo']
            questions.append({
                'label': m_label,
                'text': qtext,
                'consensus': compute_consensus(votes),
            })

    # Strategy 2: fallback — match tables to question letters by position
    if not questions and vote_tables:
        if 'solo' not in qtexts and qtexts:
            letters = sorted(qtexts.keys())
            for i, letter in enumerate(letters):
                if i < len(vote_tables):
                    votes = extract_votes_from_table(vote_tables[i])
                    if votes:
                        questions.append({
                            'label': f'Question {letter}',
                            'text': qtexts[letter],
                            'consensus': compute_consensus(votes),
                        })
        elif vote_tables:
            votes = extract_votes_from_table(vote_tables[0])
            if votes:
                questions.append({
                    'label': '',
                    'text': qtexts.get('solo', ''),
                    'consensus': compute_consensus(votes),
                })

    if not questions:
        return None

    return {
        'title': title,
        'url': url,
        'date': date_text,
        'panel': panel,
        'questions': questions,
    }


def main():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE) as f:
            existing = json.load(f)
    else:
        existing = []

    existing_urls = {d['url'] for d in existing}
    print(f'Existing surveys: {len(existing)}')
    print(f'Proxy mode: {USE_PROXY_MODE}')

    new_urls, use_proxy = discover_new_urls(existing_urls)
    if not new_urls:
        print('No new surveys found. Data is up to date.')
        return

    print(f'New surveys to scrape: {len(new_urls)} (via {"r.jina.ai proxy" if use_proxy else "direct"})')

    results = []
    failed = []
    if use_proxy:
        # Pace sequentially to stay under r.jina.ai's 20 req/min rate limit
        for i, url in enumerate(sorted(new_urls)):
            if i > 0:
                time.sleep(PROXY_DELAY_SECONDS)
            r = parse_survey(url, use_proxy=True)
            if r:
                results.append(r)
                print(f'  ✓ [{r["panel"]}] {r["title"]}')
            else:
                failed.append(url)
                print(f'  ✗ Failed: {url}')
    else:
        with ThreadPoolExecutor(max_workers=8) as ex:
            futs = {ex.submit(parse_survey, u, False): u for u in new_urls}
            for f in as_completed(futs):
                r = f.result()
                if r:
                    results.append(r)
                    print(f'  ✓ [{r["panel"]}] {r["title"]}')
                else:
                    failed.append(futs[f])
                    print(f'  ✗ Failed: {futs[f]}')

    if not results:
        raise SystemExit(f'Failed to parse all {len(new_urls)} new surveys — aborting.')

    existing.extend(results)
    print(f'Total surveys after merge: {len(existing)} (added {len(results)}, failed {len(failed)})')

    with open(DATA_FILE, 'w') as f:
        json.dump(existing, f, indent=2)
    print(f'Saved to {DATA_FILE}')


if __name__ == '__main__':
    main()
