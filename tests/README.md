# ChessCoach Tests & Verification Tools

## Self-tests (headless)
Run the built-in self-checks (no board or engine required; Qt widget render checks run offscreen and skip gracefully if unavailable):

```bash
python Chess.py --selftest
```

To silence Qt font-directory warnings on Windows headless runs:

```bash
QT_LOGGING_RULES=qt.qpa.fonts=false python Chess.py --selftest
```

## Headless session replay
Replay a recorded session directory through the real recognition/confirmation/publish pipeline:

```bash
python Chess.py --replay <session_dir> [--no-engine] [--expect events.jsonl] [--live-predictor]
```

## Static & packaging verification tools
- **Import DAG & undefined-name check:**
  ```bash
  python tools/check_imports.py
  ```
- **Definition AST parity check & snapshot update:**
  ```bash
  python tools/verify_parity.py --base 2.6.12
  python tools/verify_parity.py --save 2.7.0
  ```
- **Single-file bundle build & selftest:**
  ```bash
  python tools/build_single.py
  python Chess_single.py --selftest
  ```
- **Bytecode compilation check:**
  ```bash
  python -m py_compile Chess.py chesscoach/*.py
  ```
