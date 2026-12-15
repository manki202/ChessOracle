# ChessCoach

ChessCoach is a PyQt5 chess analysis overlay for Python 3.10+. It detects a board on screen, tracks moves, runs a registered chess engine, records/replays sessions, provides post-game review, tablebase support, and training tools.

## Install

```powershell
pip install PyQt5 python-chess numpy opencv-python mss
```

Optional Pillow support is included by the package requirements:

```powershell
pip install -r requirements.txt
```

## Run

```powershell
python Chess.py
```

Run the headless self-tests:

```powershell
python Chess.py --selftest
```

Replay a recorded session:

```powershell
python Chess.py --replay <session_dir>
```

## Engines

Engines are downloaded or registered inside the app. ChessCoach does not ship engine binaries or neural-network model files.

## Fair-play notice

Engine hints during live games against people violate Chess.com and Lichess rules and may lead to an account restriction. Use ChessCoach for analysis, practice against bots, post-game review, and training. The app provides `live_game_mode` settings for full hints, warning-only behavior, or no hints.

## Releasing

1. Run `python Chess.py --selftest` and confirm `ALL OK`.
2. Copy the project into a clean release folder and scan it for prohibited files and personal paths.
3. Commit the explicit project paths, create tag `v2.7.4`, and push `main` plus the tag.
4. Build the Windows one-folder package with PyInstaller.
5. Smoke-test the built executable and zip the release folder.
6. Create a GitHub release for `v2.7.4`, attach the zip, and paste the matching CHANGELOG entry as release notes.
