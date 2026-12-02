"""Command line: qa-bot <astro|next> <local|test|prod[,…]> [/path | all | any URL] [--flags] (same as node qa.mjs)."""
from __future__ import annotations

import sys


def main(argv=None) -> None:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding='utf-8', line_buffering=True)
        except Exception:
            pass
    from qa_bot.runner import run
    sys.exit(run(sys.argv[1:] if argv is None else argv))


if __name__ == '__main__':
    main()
