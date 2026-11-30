#!/usr/bin/env python3
"""Modular, rate-limited orchestrator for Global Economist Consensus scrapers.

Runs each source independently so a failure or layout change on one site never
breaks updates from the others.
"""

import argparse
import os

from scrapers import clark_center, esa_au
from scrapers.common import load_polls_data, save_polls_data

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'polls_data.json')


def main(argv=None):
    parser = argparse.ArgumentParser(description='Run incremental economist poll scrapers.')
    parser.add_argument(
        '--sources',
        default='clark,esa',
        help='Comma-separated list of scrapers to run (clark,esa). Default: clark,esa',
    )
    parser.add_argument(
        '--max-new',
        type=int,
        default=int(os.environ.get('MAX_NEW_PER_RUN', '15')),
        help='Max new URLs checked per source in a single run (default: 15). Use 0 for unlimited.',
    )
    parser.add_argument(
        '--enrich',
        type=int,
        default=int(os.environ.get('ENRICH_LIMIT', '3')),
        help='Number of older Clark Center surveys to gently backfill with quotes/weights per run (default: 3).',
    )
    args = parser.parse_args(argv)

    sources = [s.strip().lower() for s in args.sources.split(',') if s.strip()]
    data = load_polls_data(DATA_FILE)
    print(f'Loaded {len(data)} existing surveys from {DATA_FILE}')

    total_changes = 0
    errors = []

    if 'clark' in sources:
        try:
            total_changes += clark_center.run(data, max_new=args.max_new, enrich_limit=args.enrich)
        except Exception as e:
            print(f'[Clark Center] ERROR: {e}')
            errors.append(('clark', str(e)))

    if 'esa' in sources:
        try:
            total_changes += esa_au.run(data, max_new=args.max_new)
        except Exception as e:
            print(f'[ESA Australia] ERROR: {e}')
            errors.append(('esa', str(e)))

    if total_changes > 0:
        save_polls_data(DATA_FILE, data)
        print(f'Saved {len(data)} total surveys ({total_changes} additions/updates) to {DATA_FILE}')
    else:
        print('No data changes this run.')

    if errors and len(errors) == len(sources):
        raise SystemExit(f'All enabled scrapers failed: {errors}')


if __name__ == '__main__':
    main()
