# ChessOracle

ChessOracle is a Windows-friendly desktop chess-analysis overlay built with Python, PyQt5, python-chess, OpenCV, and mss. It watches a chessboard visible on your screen, keeps a legal move history, and can display registered UCI engine analysis alongside the board. It also includes game recording/replay, post-game review, calibration profiles, optional Syzygy tablebases, and training features.

## How it works

1. **Select the board:** Start ChessOracle and select a screen region containing a chessboard. The vision code detects the board inside that region and estimates its orientation and square geometry.
2. **Read and confirm positions:** ChessOracle captures screen frames and recognizes piece positions. A movement gate filters out cursor movement, selection highlights, and pieces being held. The tracker then checks reads against legal chess moves; uncertain changes are treated as gaps rather than silently accepted as moves.
3. **Analyze positions:** Once a position and side to move are sufficiently known, the selected UCI engine analyzes it. Candidate lines and evaluation are shown in the side panel, and arrows can be drawn on the board. Engines are downloaded or registered in the app and are not included in this repository.
4. **Review and practice:** Optional game logging tracks played moves and classifications. Review can summarize a finished game and export annotated PGN; training mode can hide hints until you play or reveal them. Optional recording saves frames and events for later headless replay.
5. **Configure fair-play behavior:** `live_game_mode` supports `full`, `warn_only`, and `off`. During live games against people, use `warn_only` or `off`; engine hints in those games violate Chess.com and Lichess rules. ChessOracle is intended for analysis, practice against bots, post-game review, and training.

The Python source package currently uses the `chesscoach` import directory for compatibility. The application name, window title, settings organization, and user-facing branding are **ChessOracle**.

## Install

Python 3.11 or later is required. Install the runtime dependencies with:

```powershell
pip install -r requirements.txt
```

The requirements include `chessvision`, which provides the board-piece recognition model.

## Run

```powershell
python Chess.py
```

Run the headless self-checks:

```powershell
python Chess.py --selftest
```

Replay a previously recorded session:

```powershell
python Chess.py --replay <session_dir>
```

## Engines and optional data

ChessOracle supports UCI engines, including Stockfish and Maia. Download or register an engine through the in-app engine menu; engine binaries and Maia network files are not shipped here. The board-recognition model from `chessvision` is included with the Windows build. Syzygy tablebase files are optional and must be provided separately through the app settings.

On Windows, the installer displays a fair-play acknowledgment before setup. On first launch, ChessOracle searches for an existing Stockfish engine and downloads the official Windows build if none is configured. Maia is optional and can be installed from the app. Neither engine binaries nor model files are bundled in the installer.

## Releasing

1. Run `python Chess.py --selftest` and confirm `ALL OK`.
2. Copy the project into a clean release directory, exclude generated/binary/private files, and scan for credentials and personal paths.
3. Stage explicit project paths, commit with the release version, push `main`, and push the matching version tag.
4. Ensure Inno Setup 6 is installed (`winget install --id JRSoftware.InnoSetup --exact --scope user` if needed). Run `powershell -ExecutionPolicy Bypass -File tools\build_windows_release.ps1` to build the one-folder app, run its self-test, and compile a per-user Windows installer. By default, release files go in a new sibling folder named `ChessOracle-Release-v<APP_VERSION>`.
5. Attach `ChessOracle-v<APP_VERSION>-Setup.exe` to the GitHub release for the matching tag and use that version's CHANGELOG entry as the release notes. Unsigned PyInstaller builds may be flagged by antivirus software.

ChessOracle is licensed under GPL-3.0-only. When distributing the Windows installer, make the matching source available with it; the bundled `chessvision` source is available from its upstream v0.13.1 tag (see `THIRD_PARTY_NOTICES.txt`).
