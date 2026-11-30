#!/usr/bin/env python3
"""Backwards-compatible entrypoint delegating to run_scrapers.py."""

from run_scrapers import main

if __name__ == '__main__':
    main()
