"""Polite, incremental scraper for the Kent A. Clark Center Forum (IGM Polls).

Covers US, Europe, and Finance panels with:
- Automatic direct-first + r.jina.ai newest-first archive fallback (for GitHub Actions)
- Strictly sequential, rate-limited requests (no concurrent bursts)
- Confidence-weighted tallies, WordPress topic extraction, and selected expert quotes
- Optional gentle backfill (`enrich_limit`) to gradually add quotes/weights to older polls
"""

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

PANEL_CLASS_MAP = {
    'survey_group-us': 'US',
    'survey_group-europe': 'Europe',
    'survey_group-finance': 'Finance',
}
NON_SURVEY_SLUGS = {'page', 'feed'}
SURVEY_URL_RE = re.compile(r'https://kentclarkcenter\.org/surveys/([A-Za-z0-9_\-]+)/')
DATE_RE = re.compile(
    r'((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},\s+\d{4})'
)
WEIGHTED_PV_RE = re.compile(r'var\s+weightedPV\w+_(\d+)\s*=\s*(\[\[.*?\]\])\s*;', re.S)
PAIR_RE = re.compile(r"\['([^']+)'\s*,\s*([0-9.]+)\]")

TOPIC_SKIP = {'uncategorized', 'general', 'other'}


def extract_survey_urls(text):
    urls = set()
    for m in SURVEY_URL_RE.finditer(text):
        slug = m.group(1)
        if slug.lower() not in NON_SURVEY_SLUGS:
            urls.add(m.group(0))
    return urls


def detect_panel(soup):
    for a in soup.find_all('a', href=True):
        if '/survey_group/' in a['href']:
            text = a.get_text(strip=True)
            if text:
                return text

    for el in soup.find_all(class_=True):
        for cls in (el.get('class') or []):
            if cls.lower() in PANEL_CLASS_MAP:
                return PANEL_CLASS_MAP[cls.lower()]
    return 'US'


def extract_topics(soup):
    """Extract readable topic labels from WordPress category-* classes on the survey post."""
    topics = []
    seen = set()
    for el in soup.find_all(class_=True):
        classes = el.get('class') or []
        if 'type-survey' not in classes and 'post-single' not in classes:
            continue
        for cls in classes:
            if cls.startswith('category-'):
                slug = cls[len('category-'):].strip()
                if not slug or slug.lower() in TOPIC_SKIP:
                    continue
                label = ' '.join(
                    w.upper() if w.lower() in {'us', 'eu', 'uk', 'gdp', 'ai', 'fed', 'ecb'} else w.capitalize()
                    for w in slug.split('-')
                )
                if label not in seen:
                    seen.add(label)
                    topics.append(label)
        if topics:
            break
    return topics[:4]


def extract_weighted_js(html):
    """Parse embedded `var weightedPV<id>_<idx> = [[...]]` arrays from Clark Center HTML."""
    key_map = {
        'Strongly Agree': 'p_sa',
        'Agree': 'p_a',
        'Uncertain': 'p_u',
        'Disagree': 'p_d',
        'Strongly Disagree': 'p_sd',
        'No Opinion': 'p_no',
    }
    by_idx = {}
    for m in WEIGHTED_PV_RE.finditer(html):
        idx = int(m.group(1))
        arr_text = m.group(2)
        entry = {v: 0.0 for v in key_map.values()}
        found = False
        for pm in PAIR_RE.finditer(arr_text):
            label, val = pm.group(1), float(pm.group(2))
            if label in key_map:
                entry[key_map[label]] = round(val, 1)
                found = True
        if found:
            by_idx[idx] = entry
    return by_idx


def extract_table_data(table):
    """Extract votes, (vote, confidence) pairs, and quote candidates from a respondent table."""
    votes = []
    vote_conf_pairs = []
    quote_candidates = []

    rows = table.find_all('tr')
    last_respondent = None

    for row in rows:
        cells = row.find_all('td')
        if len(cells) >= 3:
            v = normalize_vote(cells[2].get_text(strip=True))
            if v:
                votes.append(v)
                author = cells[0].get_text(' ', strip=True)
                affil = cells[1].get_text(' ', strip=True)
                conf = None
                if len(cells) >= 4:
                    cm = re.search(r'\d+(?:\.\d+)?', cells[3].get_text(strip=True))
                    if cm:
                        conf = float(cm.group(0))
                        if conf.is_integer():
                            conf = int(conf)
                vote_conf_pairs.append((v, conf))
                last_respondent = {
                    'author': author,
                    'affil': affil,
                    'vote': v,
                    'conf': conf,
                }
                # Some tables include comment in a 5th/6th cell
                if len(cells) >= 5:
                    maybe_comment = cells[4].get_text(' ', strip=True)
                    if maybe_comment and 'bio/vote history' not in maybe_comment.lower() and len(maybe_comment) >= 28:
                        quote_candidates.append({**last_respondent, 'text': maybe_comment})
                        last_respondent = None
            else:
                last_respondent = None
        elif len(cells) == 1 and last_respondent is not None:
            comment_text = cells[0].get_text(' ', strip=True)
            if comment_text and 'bio/vote history' not in comment_text.lower():
                quote_candidates.append({**last_respondent, 'text': comment_text})
            last_respondent = None
        else:
            last_respondent = None

    return votes, vote_conf_pairs, quote_candidates


def clean_statement_text(el, title=''):
    """Extract clean proposition text without glued HTML links or raw URLs."""
    text = el.get_text(' ', strip=True)
    text = re.sub(r'\s*\(\s*see link:\s*https?://[^\)]+\)', '', text, flags=re.I)
    text = re.sub(r'\s*\([^)]*:\s*https?://[^\)]+\)', '', text, flags=re.I)
    text = re.sub(r'\s*\(https?://[^\)]+\)', '', text, flags=re.I)
    text = re.sub(r'\s*(?:Details|Background|Link)[^.\n]*:\s*https?://\S+\.?', '', text, flags=re.I)
    text = re.sub(r'(?:\s*:\s*https?://\S+)+', '.', text)
    text = re.sub(r'https?://\S+', ' ', text)
    if title:
        t_esc = re.escape(title.strip())
        text = re.sub(rf'^{t_esc}\s*', '', text, flags=re.I)
    text = re.sub(r'([.!?][’”\'\)]?)([A-Z])', r'\1 \2', text)
    text = re.sub(r'\.\s*\.', '.', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text


def parse_survey_html(url, html):
    """Parse a Clark Center survey HTML document into unified schema dict or None."""
    soup = BeautifulSoup(html, 'html.parser')

    h1 = soup.find('h1')
    title = h1.get_text(' ', strip=True) if h1 else 'Unknown'

    date_text = ''
    for t in (soup.find('main') or soup).stripped_strings:
        m = DATE_RE.search(t)
        if m:
            date_text = m.group(1).strip()
            break

    panel = detect_panel(soup)
    topics = extract_topics(soup)
    weighted_js = extract_weighted_js(html)

    qtexts = {}
    for h3 in soup.find_all('h3'):
        m = re.match(r'Question\s+([A-Z]):', h3.get_text(strip=True))
        if m:
            h4 = h3.find_next('h4')
            if h4:
                qtexts[m.group(1)] = clean_statement_text(h4, title)

    if not qtexts:
        for h4 in soup.find_all('h4'):
            t = clean_statement_text(h4, title)
            if len(t) > 30 and not any(
                x in t.lower() for x in ['participant', 'recent', 'clark center']
            ):
                qtexts['solo'] = t
                break

    if not qtexts:
        main_el = soup.find('main') or soup
        for tag in main_el.find_all(['p', 'blockquote']):
            t = clean_statement_text(tag, title)
            if len(t) > 45 and not any(
                x in t.lower() for x in ['participant', 'clark center', 'view europe results', 'view us results', 'cookie']
            ):
                qtexts['solo'] = t
                break

    vote_tables = []
    for table in soup.find_all('table'):
        header_row = table.find('tr')
        if header_row:
            headers = [c.get_text(strip=True) for c in header_row.find_all(['th', 'td'])]
            if 'Vote' in headers or 'Confidence' in headers:
                vote_tables.append(table)

    questions = []

    def build_question(label, text, table, q_idx):
        votes, pairs, quote_cands = extract_table_data(table)
        if not votes:
            return None
        q = {
            'label': label,
            'text': text,
            'consensus': compute_consensus(votes),
        }
        quotes = select_representative_quotes(quote_cands, max_per_side=50)
        if quotes:
            q['quotes'] = quotes
        return q

    # Strategy 1: match "Question X Participant Responses" headers to tables
    q_idx = 0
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
        letter_match = re.match(r'Question\s+([A-Z])', m_label)
        qtext = qtexts.get(letter_match.group(1), '') if letter_match else qtexts.get('solo', '')
        q = build_question(m_label, qtext, table, q_idx)
        if q:
            questions.append(q)
            q_idx += 1

    # Strategy 2: fallback — match tables to question letters by position
    if not questions and vote_tables:
        if 'solo' not in qtexts and qtexts:
            for i, letter in enumerate(sorted(qtexts.keys())):
                if i < len(vote_tables):
                    q = build_question(f'Question {letter}', qtexts[letter], vote_tables[i], i)
                    if q:
                        questions.append(q)
        else:
            q = build_question('', qtexts.get('solo', ''), vote_tables[0], 0)
            if q:
                questions.append(q)

    if not questions:
        return None

    record = {
        'title': title,
        'url': url,
        'date': date_text,
        'panel': panel,
        'source': 'Clark Center',
        'questions': questions,
    }
    if topics:
        record['topics'] = topics
    return record


def discover_new_urls(client, existing_urls, proxy_mode='auto', max_archive_pages=4):
    """Return (list_of_new_urls, use_proxy_bool)."""
    if proxy_mode != '1':
        xml = client.get('https://kentclarkcenter.org/survey-sitemap.xml', use_proxy=False, max_retries=2)
        if xml:
            urls = extract_survey_urls(xml)
            if len(urls) >= 500:
                print(f'[Clark Center] Sitemap URLs (direct): {len(urls)}')
                return sorted(urls - existing_urls), False
        if proxy_mode == '0':
            raise RuntimeError('Direct sitemap failed and USE_PROXY=0')
        print('[Clark Center] Direct sitemap unavailable; falling back to r.jina.ai archive crawl.')

    discovered_new = set()
    for page in range(1, max_archive_pages + 1):
        archive_url = (
            'https://kentclarkcenter.org/surveys/'
            if page == 1
            else f'https://kentclarkcenter.org/surveys/page/{page}/'
        )
        html = client.get(archive_url, use_proxy=True)
        if not html:
            if page == 1:
                raise RuntimeError('Failed to fetch Clark Center archive page 1 via proxy')
            break
        page_urls = extract_survey_urls(html)
        print(f'[Clark Center] Archive page {page} (proxy): {len(page_urls)} survey URLs')
        if page == 1 and len(page_urls) < 3:
            raise RuntimeError(f'Archive page 1 returned only {len(page_urls)} URLs')

        page_new = page_urls - existing_urls - discovered_new
        discovered_new.update(page_new)
        if not page_new and existing_urls:
            break

    return sorted(discovered_new), True


def run(existing, max_new=15, enrich_limit=3):
    """Incrementally scrape new Clark Center surveys and gently enrich older ones."""
    proxy_mode = os.environ.get('USE_PROXY', 'auto').strip().lower()
    min_delay = float(os.environ.get('CLARK_DELAY_SECONDS', '4.0'))
    proxy_delay = float(os.environ.get('PROXY_DELAY_SECONDS', '4.8'))
    client = PoliteClient(min_delay=min_delay, proxy_delay=proxy_delay)

    by_url = {d['url']: idx for idx, d in enumerate(existing) if 'url' in d}
    existing_clark_urls = {u for u in by_url if 'kentclarkcenter.org' in u}

    new_urls, use_proxy = discover_new_urls(client, existing_clark_urls, proxy_mode=proxy_mode)
    if max_new and len(new_urls) > max_new:
        print(f'[Clark Center] Capping new scrapes to {max_new} of {len(new_urls)} to stay rate-limit friendly.')
        new_urls = new_urls[-max_new:]

    added = 0
    for url in new_urls:
        if client.aborted:
            break
        html = client.get(url, use_proxy=use_proxy)
        if not html:
            continue
        parsed = parse_survey_html(url, html)
        if parsed:
            parsed['discipline'] = 'Economics'
            existing.append(parsed)
            by_url[url] = len(existing) - 1
            added += 1
            print(f'  + [Clark Center / {parsed["panel"]}] {parsed["title"]}')

    # Gently backfill quotes + confidence weights + topics on most recent un-enriched Clark Center polls
    enriched = 0
    if enrich_limit and enrich_limit > 0 and not client.aborted:
        candidates = [
            idx for idx, d in enumerate(existing)
            if 'kentclarkcenter.org' in d.get('url', '')
            and not any(q.get('quotes') for q in d.get('questions', []))
        ]
        # Prefer newest entries first (tail of list / recent dates)
        for idx in reversed(candidates[-enrich_limit:]):
            if client.aborted:
                break
            url = existing[idx]['url']
            html = client.get(url, use_proxy=use_proxy)
            if not html:
                continue
            parsed = parse_survey_html(url, html)
            if parsed:
                parsed['discipline'] = 'Economics'
                existing[idx] = parsed
                enriched += 1
                q_count = sum(len(q.get('quotes', [])) for q in parsed['questions'])
                print(f'  ~ [Enriched / {parsed["panel"]}] {parsed["title"]} ({q_count} quotes)')

    print(f'[Clark Center] Done: added={added}, enriched={enriched}')
    return added + enriched
