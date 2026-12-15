"""Thin launcher for Chess Coach."""

import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

if __name__ == "__main__":
    if "--selftest" in sys.argv:
        from chesscoach.selftest import run_self_checks
        sys.exit(run_self_checks())
    if "--replay" in sys.argv:
        from chesscoach.session import replay_cli
        sys.exit(replay_cli(sys.argv[1:]))
    from chesscoach.app import main
    sys.exit(main())
