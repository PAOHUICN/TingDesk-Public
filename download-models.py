#!/usr/bin/env python3
"""Prepare TingDesk assets before installing any third-party packages."""

import sys

if __name__ == "__main__":
    if sys.version_info < (3, 12):
        raise SystemExit("Please install Python 3.12 or later.")
    from tingdesk.download import main

    sys.exit(main())
