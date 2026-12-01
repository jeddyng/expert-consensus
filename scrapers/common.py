"""Shared utilities for polite HTTP fetching, consensus math, and quote selection."""

import json
import os
import re
import time
from collections import Counter

import requests

BASE_HEADERS = {
    'User-Agent': (
        'ExpertConsensusArchive/1.0 '
        '(+https://jeddyng.github.io/expert-consensus/; '
        'non-commercial student project indexing public academic surveys)'
    ),
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.9',
}

PROXY_PREFIX = 'https://r.jina.ai/'
PROXY_HEADERS = {
    **BASE_HEADERS,
    'X-Return-Format': 'html',
}

VOTE_CANONICAL = {
    'strongly agree': 'Strongly Agree',
    'agree': 'Agree',
    'uncertain': 'Uncertain',
    'neither agree nor disagree': 'Uncertain',
    'neutral': 'Uncertain',
    'disagree': 'Disagree',
    'strongly disagree': 'Strongly Disagree',
    'no opinion': 'No Opinion',
    "don't know": 'No Opinion',
    'did not answer': 'Did Not Answer',
}

VALID_VOTES = set(VOTE_CANONICAL.values())


def normalize_vote(raw):
    if not raw:
        return None
    cleaned = re.sub(r'\s+', ' ', raw).strip().lower()
    return VOTE_CANONICAL.get(cleaned)


def compute_consensus_from_counts(sa, a, u, d, sd, no=0, dna=0):
    """Compute unweighted counts, active-denominator percentages, and 8-tier majority label."""
    total = sa + a + u + d + sd + no + dna
    active = total - dna
    res = {
        'sa': sa, 'a': a, 'u': u, 'd': d, 'sd': sd, 'no': no, 'dna': dna, 'total': total,
    }
    if active > 0:
        for k in ['sa', 'a', 'u', 'd', 'sd', 'no']:
            res[f'p_{k}'] = round(100.0 * res[k] / active, 1)
    else:
        for k in ['sa', 'a', 'u', 'd', 'sd', 'no']:
            res[f'p_{k}'] = 0.0

    substantive = sa + a + u + d + sd
    if substantive > 0:
        ag = (sa + a) / substantive
        dg = (sd + d) / substantive
        unc = u / substantive
        if ag >= 0.70:
            res['maj'] = 'Strong Agree'
        elif dg >= 0.70:
            res['maj'] = 'Strong Disagree'
        elif ag >= 0.50:
            res['maj'] = 'Agree'
        elif dg >= 0.50:
            res['maj'] = 'Disagree'
        elif ag >= 0.40 and (ag - dg) >= 0.20:
            res['maj'] = 'Lean Agree'
        elif dg >= 0.40 and (dg - ag) >= 0.20:
            res['maj'] = 'Lean Disagree'
        elif unc >= 0.40 and u > (sa + a) and u > (sd + d):
            res['maj'] = 'Uncertain'
        else:
            res['maj'] = 'Mixed'
    else:
        res['maj'] = 'N/A'
    return res


def compute_consensus(votes):
    """Compute unweighted counts, active-denominator percentages, and majority label."""
    c = Counter(votes)
    return compute_consensus_from_counts(
        sa=c.get('Strongly Agree', 0),
        a=c.get('Agree', 0),
        u=c.get('Uncertain', 0),
        d=c.get('Disagree', 0),
        sd=c.get('Strongly Disagree', 0),
        no=c.get('No Opinion', 0),
        dna=c.get('Did Not Answer', 0),
    )


def compute_weighted_from_pairs(vote_conf_pairs):
    """Compute confidence-weighted percentages from [(vote, confidence_num), ...]."""
    totals = Counter()
    weight_sum = 0.0
    key_map = {
        'Strongly Agree': 'sa',
        'Agree': 'a',
        'Uncertain': 'u',
        'Disagree': 'd',
        'Strongly Disagree': 'sd',
        'No Opinion': 'no',
    }
    for vote, conf in vote_conf_pairs:
        k = key_map.get(vote)
        if not k or conf is None or conf <= 0:
            continue
        totals[k] += conf
        weight_sum += conf

    if weight_sum <= 0:
        return None
    return {
        f'p_{k}': round(100.0 * totals.get(k, 0.0) / weight_sum, 1)
        for k in ['sa', 'a', 'u', 'd', 'sd', 'no']
    }


def clean_quote_text(text):
    if not text:
        return ''
    t = re.sub(r'\s+', ' ', text).strip()
    t = re.sub(r'^(?:Comment|Explanation)\s*:\s*', '', t, flags=re.I)
    return t.strip()


def select_representative_quotes(candidates, max_per_side=50, max_chars=450):
    """Return substantive quotes sorted by readability & confidence, balanced across sides."""
    agree_votes = {'Strongly Agree', 'Agree'}
    other_votes = {'Disagree', 'Strongly Disagree', 'Uncertain'}

    def score(item):
        t = item['text']
        length = len(t)
        len_bonus = 20 if 55 <= length <= 220 else (10 if 35 <= length <= 320 else 0)
        conf_bonus = (item.get('conf') or 0) * 2
        strong_bonus = 3 if 'Strongly' in item.get('vote', '') else 0
        return len_bonus + conf_bonus + strong_bonus

    cleaned = []
    seen_authors = set()
    for c in candidates:
        txt = clean_quote_text(c.get('text', ''))
        if len(txt) < 28:
            continue
        if re.fullmatch(r'(?:none|n/?a|no comment|see above|same as above)\.?', txt, flags=re.I):
            continue
        author = re.sub(r'\s+', ' ', (c.get('author') or '')).strip()
        if not author or author in seen_authors:
            continue
        seen_authors.add(author)
        if len(txt) > max_chars:
            cut = txt[:max_chars].rsplit(' ', 1)[0].rstrip(',;:')
            txt = cut + '...'
        cleaned.append({
            'author': author,
            'affil': re.sub(r'\s+', ' ', (c.get('affil') or '')).strip(),
            'vote': c.get('vote', ''),
            'conf': c.get('conf'),
            'text': txt,
        })

    agree_pool = sorted([c for c in cleaned if c['vote'] in agree_votes], key=score, reverse=True)
    other_pool = sorted([c for c in cleaned if c['vote'] in other_votes], key=score, reverse=True)

    disagree_pool = [c for c in other_pool if 'Disagree' in c['vote']]
    uncertain_pool = [c for c in other_pool if c['vote'] == 'Uncertain']

    chosen = []
    chosen.extend(agree_pool[:max_per_side])
    if disagree_pool:
        chosen.extend(disagree_pool[:max_per_side])
        if len(disagree_pool) < max_per_side and uncertain_pool:
            chosen.extend(uncertain_pool[: max_per_side - len(disagree_pool)])
    else:
        chosen.extend(uncertain_pool[:max_per_side])

    result = []
    for item in chosen:
        entry = {'author': item['author'], 'vote': item['vote'], 'text': item['text']}
        if item['affil']:
            entry['affil'] = item['affil']
        if item['conf'] is not None:
            entry['conf'] = item['conf']
        result.append(entry)
    return result


class PoliteClient:
    """Strictly sequential, rate-limited HTTP client (3.5s-5.0s delay) that stops immediately on 403/429."""

    def __init__(self, min_delay=4.0, proxy_delay=4.8, timeout=60):
        self.session = requests.Session()
        self.min_delay = max(3.5, float(min_delay))
        self.proxy_delay = max(4.0, float(proxy_delay))
        self.timeout = timeout
        self._last_request_ts = 0.0
        self.aborted = False

    def _pace(self, use_proxy):
        delay = self.proxy_delay if use_proxy else self.min_delay
        elapsed = time.monotonic() - self._last_request_ts
        if self._last_request_ts > 0 and elapsed < delay:
            time.sleep(delay - elapsed)
        self._last_request_ts = time.monotonic()

    def get(self, url, use_proxy=False, max_retries=2):
        if self.aborted:
            return None
        target = (PROXY_PREFIX + url) if use_proxy else url
        headers = PROXY_HEADERS if use_proxy else BASE_HEADERS

        for attempt in range(1, max_retries + 1):
            self._pace(use_proxy)
            try:
                r = self.session.get(target, headers=headers, timeout=self.timeout)
                if r.status_code == 200:
                    return r.text
                if r.status_code in (403, 429):
                    print(f'  HTTP {r.status_code} for {target} — stopping source politely without retrying.')
                    self.aborted = True
                    return None
                if r.status_code in (500, 502, 503, 504) and attempt < max_retries:
                    wait = 15 * attempt
                    print(f'  HTTP {r.status_code} for {url}; sleeping {wait}s (attempt {attempt}/{max_retries})')
                    time.sleep(wait)
                    continue
                print(f'  HTTP {r.status_code} for {target}')
                return None
            except requests.RequestException as e:
                if attempt < max_retries:
                    wait = 10 * attempt
                    print(f'  Request error for {url}: {e}; retrying in {wait}s')
                    time.sleep(wait)
                    continue
                print(f'  Request error for {url}: {e}')
                return None
        return None


def load_polls_data(path):
    if os.path.exists(path):
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []


def save_polls_data(path, data):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write('\n')
