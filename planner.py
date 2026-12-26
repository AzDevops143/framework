"""Convenience launcher so you can run the framework without installing it first.

Examples:
    python planner.py status
    python planner.py today --hours 2
    python planner.py week 1
    python planner.py done W01-T1 --notes "Installed Python 3.13 + VS Code"
    python planner.py export --out MY_PROGRESS.md
"""

from __future__ import annotations

import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from aiml_planner.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
