#!/usr/bin/env python3
"""Single entry point of the EUV design system.

    python3 run_all.py            # verify the project, evaluate the design point, write STATUS.md
    python3 run_all.py --help     # the individual commands

Everything is run from the project root; nothing has to be installed.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from euvds.project import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
