#!/usr/bin/env python3
"""Modular, polite, strictly sequential orchestrator for Expert Consensus scrapers.

Runs each source independently with 3.5s-5.0s delays and immediate abort on 403/429
so a layout change or block on one site never affects updates from the others.
"""

import argparse
import os

from scrapers import brightlinewatch, clark_center, esa_au, foreign_affairs, kof_swiss, mesb_umd, trip_ir
from scrapers.common import load_polls_data, save_polls_data

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'polls_data.json')


def main(argv=None):
    parser = argparse.ArgumentParser(description='Run polite incremental expert consensus scrapers.')
    parser.add_argument(
        '--sources',
        default='clark,fa,blw,trip,mesb,kof',
        help='Comma-separated list of scrapers (clark,fa,blw,trip,mesb,kof,esa). Default: clark,fa,blw,trip,mesb,kof',
    )
    parser.add_argument(
        '--max-new',
        type=int,
        default=int(os.environ.get('MAX_NEW_PER_RUN', '12')),
        help='Max new URLs checked per source in a single run (default: 12). Use 0 for unlimited.',
    )
    parser.add_argument(
        '--enrich',
        type=int,
        default=int(os.environ.get('ENRICH_LIMIT', '5')),
        help='Number of older Clark Center surveys to gently backfill with quotes/weights per run (default: 5).',
    )
    args = parser.parse_args(argv)

    sources = [s.strip().lower() for s in args.sources.split(',') if s.strip()]
    data = load_polls_data(DATA_FILE)
    print(f'Loaded {len(data)} existing surveys from {DATA_FILE}')

    total_changes = 0
    errors = []

    runners = [
        ('clark', 'Clark Center', lambda: clark_center.run(data, max_new=args.max_new, enrich_limit=args.enrich)),
        ('fa', 'Foreign Affairs', lambda: foreign_affairs.run(data, max_new=args.max_new)),
        ('blw', 'Bright Line Watch', lambda: brightlinewatch.run(data, max_new=args.max_new)),
        ('trip', 'TRIP IR Panel', lambda: trip_ir.run(data, max_new=args.max_new)),
        ('mesb', 'Middle East Scholar Barometer', lambda: mesb_umd.run(data, max_new=args.max_new)),
        ('kof', 'KOF Switzerland', lambda: kof_swiss.run(data, max_new=args.max_new)),
        ('esa', 'ESA Australia', lambda: esa_au.run(data, max_new=args.max_new)),
    ]

    for key, label, fn in runners:
        if key not in sources:
            continue
        try:
            total_changes += fn()
        except Exception as e:
            print(f'[{label}] ERROR: {e}')
            errors.append((key, str(e)))

    if total_changes > 0:
        save_polls_data(DATA_FILE, data)
        print(f'Saved {len(data)} total surveys ({total_changes} additions/updates) to {DATA_FILE}')
    else:
        print('No data changes this run.')

    if errors and len(errors) == len(sources):
        raise SystemExit(f'All enabled scrapers failed: {errors}')


if __name__ == '__main__':
    main()
