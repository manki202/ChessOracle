CHANGELOG 2.7.9
  * WINDOWS PACKAGING: pin chessvision 0.13.1 and collect its Python modules and ONNX board model so the
    installed app can initialize board recognition. Include GPL license and third-party notices.
  * SELFTEST: initialize the predictor and run one synthetic inference to catch missing model/package data.
  * GAME REVIEW: EP-based win probability, move classifications, weighted accuracy by player and game phase,
    tactical motifs, key-moment navigation, and a smooth interactive evaluation timeline.
  * ANIMATION: shared 60 fps easing/spring primitives, 280 ms badge pop, 180 ms self-drawing arrows,
    tabular eval numbers, and key-moment shortcuts with Ctrl+[ and Ctrl+].
  * NOT DONE: live-board/engine verification and testing the installer across clean Windows machines.
CHANGELOG 2.7.8
  * WINDOWS RELEASE: added a per-user installer with a required fair-play acknowledgment. The app searches
    for Stockfish and downloads the official Windows build when no engine is configured; a fresh download
    now activates immediately without requiring an app restart.
  * NOT DONE: live-board/engine verification and testing the installer across clean Windows machines.
CHANGELOG 2.7.7
  * STABILITY: added texture-aware filtering for phantom placements, a one-second stable-mate hold,
    and position-aware evaluation smoothing alongside paced unexplained reads and delayed stale-score dimming.
  * NOT DONE: live Chess.com/Lichess board, engine/overlay, and `[PHANTOM]`/`[GAP]`/mate-log verification.
CHANGELOG 2.7.6
  * STABILITY: added pixel-supported phantom-read filtering, paced unexplained reads, depth/dead-band
    evaluation filtering, and delayed stale-score dimming with a gentler eval-bar spring.
  * Manual real-board play, engine/overlay behavior, and live `[PHANTOM]`/`[GAP]` log verification: Not done
CHANGELOG 2.7.5
  * REBRAND: the app window, settings identity, data directory, log, diagnostics, and PGN labels
    are now ChessOracle. Existing ChessCoach settings are copied into the new settings identity.
    The `chesscoach` Python import namespace remains unchanged for source compatibility.
  * NOT DONE: historical records in the old data directory are not moved; GUI/board/engine behavior
    still requires real-world verification.
CHANGELOG 2.7.4
  * TRAINING MODE: cfg["training_mode"] (Advanced checkbox/Ctrl+Shift+T) hides hints on the user's
    turn until a move is played or Space reveals the lines; peeks and rolling score are persisted.
  * OPENING FEEDBACK: cfg["opening_feedback"] reports the first departure from a known opening.
  * SYZYGY / THREATS: optional cfg["syzygy_path"] probes <=7-man endings; cfg["show_threats"]
    identifies hanging pieces and immediate valuable captures without changing board geometry.
  * POST-GAME REVIEW: non-modal ReviewDialog with accuracy, label counts, critical moments,
    evaluation chart, annotated PGN export/copy and missing-ply analysis control.
  * NOT DONE: real board, engine, Windows overlay and Syzygy-table verification.
CHANGELOG 2.7.3
  * IMPLEMENTED: opening departure feedback, optional Syzygy probing, and threat detection helpers.
  * NOT DONE: live tablebase files and real-board threat/overlay verification.
CHANGELOG 2.7.2
  * IMPLEMENTED: post-game review dialog, critical-moment ranking, evaluation chart and annotated PGN.
  * NOT DONE: real-engine missing-ply analysis and GUI event-loop verification.
CHANGELOG 2.7.1
  * PER-SITE CALIBRATION PROFILES (chesscoach/profiles.py): cfg["site_profiles"] (default on) stores JSON
    SiteProfile records in QSettings["site_profiles"], quantises light/dark square colours for stable theme keys,
    silently learns gate/settle parameters after 8 confirmed moves, and applies matching profiles before re-learning.
  * CALIBRATION MENU: list, rename, delete and reset site profiles; matching profiles and newly created profiles
    produce a one-line toast. use_pieces=False bypasses the piece texture check while preserving global fallbacks.
  * CONFIG MIGRATION: cfg_ver 6 -> 7 adds the site_profiles toggle and keeps existing settings.
  * NOT DONE: post-game review dialog (2.7.2), opening feedback / Syzygy tablebases / threat overlay (2.7.3),
    training mode (2.7.4); live board, real engine and tablebase GUI verification needs a real board / engine.
CHANGELOG 2.7.0
  * FAIR-PLAY LIVE MODE: cfg["live_game_mode"] (full | warn_only | off, default full; Advanced drawer combo).
    warn_only suppresses best-move arrows, candidate lines, PV rows and eval bar while keeping blunder/mistake
    warnings; off suppresses all hints and warnings.
  * RECORD & REPLAY (chesscoach/session.py): cfg["record_session"] (Ctrl+Shift+Y, Advanced checkbox) records read
    frames (capped at 600, downscaled <= 1 MB via FrameWriter QThread), events.jsonl, and meta.json under
    DATA_DIR/sessions/<timestamp>/. AnalyzerThread now reads via the FrameSource protocol (default MssFrameSource).
    `python Chess.py --replay <session_dir> [--no-engine] [--expect events.jsonl] [--live-predictor]` replays
    saved frames headlessly through _recognise_and_confirm -> _confirm -> _publish and exits non-zero on diffs.
  * DIAGNOSTICS BUNDLE: menu "Export diagnostics…" / Ctrl+Shift+E writes a home-scrubbed zip (last 2000 log lines,
    perf lines, config, tracker_state, engine_registry without binaries, versions, up to 10 recent frames, README)
    to DATA_DIR/diagnostics/.
  * ENGINE WATCHDOG: EngineWorker uses a sleep-until-timeout QThread (_EngineWatchdogThread) to kill stalled
    searches (> max(MAX_ANALYSIS_SECONDS * 3, 10) s with no info), call _restart(epoch, downgrade=False),
    re-submit the newest pending job once, and log "[ENGINE] watchdog restarted" (capped at 3 restarts/minute).
  * RESUME AFTER RESTART: debounced + on-quit persistence of GameLogger state in QSettings["game_state"]; first
    confirmed read restores matching or <= 3-ply reachable positions ("[OVERRIDE] game restored (n moves)").
  * CONFIG MIGRATION: cfg_ver 5 -> 6 (validates live_game_mode and record_session).
  * NOT DONE: per-site calibration profiles (2.7.1), post-game review dialog (2.7.2), opening feedback / Syzygy
    tablebases / threat overlay (2.7.3), training mode (2.7.4); live board/engine GUI verification needs a real
    board and engine.
CHANGELOG 2.6.12
  P1 ENGINE REGISTRY (§3): EngineSpec / EngineRegistry (JSON in QSettings["engine_registry"], seeded ONCE from the
    existing stockfish_path / maia_path - nothing is lost), verify() = UCI handshake (uciok, readyok when required;
    the child is always killed), sha256 stored and re-checked (warning only). Engines: Stockfish (shared
    download_stockfish(): .part -> os.replace, cancellable, progress), Maia 3 (existing installer pipeline),
    Komodo / any UCI engine (file picker). EngineDownloadDialog (progress, Cancel, 200-line log tail,
    download_finished). An engine becomes active ONLY after its handshake passes; cancel / failure keeps the
    previous engine. StockfishUpdater reads the path from the registry and keeps the verbatim "custom binary
    path" skip line. UI: the "···" engine menu gets Engine > (pick), Download engine…, Remove engine…,
    Verify install, Set as default….
  P2 OVERRIDES: force_orientation (auto | white_bottom | black_bottom; combo in Advanced; logged once),
    Set FEN (Ctrl+Shift+F / Advanced): a unique legal move from the current baseline is tracked as a move,
    otherwise the FEN becomes the baseline with source "manual".
  P3 UI: log filter (All / Gaps / Engine / Overrides / Mate) over a 2000-line buffer (file_log untouched),
    panel_width (320..560, Advanced), tooltips font, high-DPI attributes only before QApplication exists,
    accessible names on the new controls.
  P4 QoL: Advanced drawer (collapsed by default, cfg advanced_open): Speed<->Depth slider, orientation, panel width,
    timing log, Set FEN. Theme-detected toast (once per session) when the gate drops its piece check.
  P5 PERFORMANCE + NO BLANKING: (all toggles default on) perf_skip_identical (+ debug "[PERF] recognition skipped
    (identical frame)"), perf_downscale (recognition on a 512..720 px copy, full size as fallback, size logged
    once), engine_budget_scale (0.5..2.0 x the per-candidate budgets), perf_log ([PERF] recognition /
    orientation / engine first-info / final). Verified unchanged: Maia aux engine is reused across positions,
    LoadingDots and EvalBar timers stop when idle, estimate_orientation runs once per accepted read,
    find_transition_sequence already has time_cap_s=0.012.
    No blanking: shared _apply_stale_overlay(); MaterialBar keeps its last board during a scan (veil ~55 %, 180 ms
    fade back on the next confirmed board, never during the load animation); EvalBar keeps fill + score while
    frozen; losing the board no longer clears either bar.
  NOT DONE: Lc0 (needs a network file + GPU/CPU build choice: deferred), the "Mate / Result" status-pill states and
    Queued (n) in the pill, spacing constants SP_*, accessibleName on every pre-existing control, badge_icon(),
    a MaterialBar _dirty early-return in paintEvent (it would blank the bar on re-expose, which the no-blank rule
    forbids; the bar already repaints only from update()), before/after timing table (needs a real board).
CHANGELOG 2.6.11
  * GAP DIAGNOSIS: an unexplained read is repaired to the nearest legal position BEFORE the gap counter moves
    (and the counter drops by one instead of accumulating); otherwise the log shows the square-level diff and
    the nearest legal moves ("[GAP] diff squares: a7 (p) -> (empty)"). GAP_RESET_LIMIT 3 -> 5, and a read that
    would RESTART history must be seen twice in a row, identical (TurnTracker.update() itself is unchanged).
  * RESULT DECLARATION: Ctrl+W 1-0 / Ctrl+B 0-1 / Ctrl+D draw / Ctrl+M mark checkmate (pressing the same one again
    clears it; also in the engine "···" menu > Declare result). A mate must really be on the board, otherwise a
    toast explains. A checkmate is also declared automatically (auto_declare_mate). A declared result freezes the
    position (no engine job), shows +M / -M / 0.0 on the eval bar, writes [Result] to the PGN at once and survives a
    restart; it clears itself when the board moves on. (Ctrl+D used to toggle debug: now Ctrl+Shift+D.)
  * EVAL BAR ONLY MOVES ON A CONFIRMED MOVE (eval_bar_stale_until_confirmed): unconfirmed / gap reads freeze it
    (dimmed), the newest score is kept and applied once a move is confirmed.
  * Ctrl+R re-reads the board now (no settle, gate or cache); Ctrl+Shift+R resets the turn tracker; F1 lists the
    shortcuts; toasts for results / resets; the material bar plays a 900 ms load animation on the first read
    (material_load_anim, NO_ANIMATIONS=1 disables it).
CHANGELOG 2.6.10
  * FAST-PLAY SNAPSHOT QUEUE HARDENED (cfg["fast_queue"]; off = the plain single-frame settle path):
      - the collector (own mss grabber) queues a Snapshot (time, bgr, 32x32 settle frame, gate verdict) only when
        the movement gate confirms a piece move; a piece in hand (hard hold) never queues. Capped at
        SHOT_QUEUE_MAX; the oldest is dropped with a warning, and capture is slowed x1.5 per overflow (max x3)
        for SHOT_BACKOFF_SECS, then restored.
      - REPLAY ORDER GUARANTEE: snapshots are read oldest-first by the analyzer thread only (the single
        serialisation point); TurnTracker.update() runs once per accepted snapshot, in order. Snapshots older
        than the last accepted frame, or showing the same position, are skipped.
      - ENGINE HOLD: while snapshots are queued every replayed ply is published with no arrows / eval / engine
        job (any running analysis is cancelled); once the queue is empty and idle for SHOT_LAG the newest
        position is re-published once and only that gets an engine job.
      - the tracker baseline is persisted once the queue has drained (immediately on a gap).
      - signals snapshot_queued(int) / queue_drained(); debug log every SHOT_STATS_PERIOD s with
        queued / replayed / skipped / dropped counters.
      - --selftest: queue_order, queue_skip_identical, queue_hold_engine, gate_hand_no_queue, overflow_backoff.
CHANGELOG 2.6.9
  * ENGINE BAR HUGS ITS CONTENT: the PV box and its card no longer stretch to fill the window - fixed height
    for exactly three rows (the extra empty area is gone).
  * MOVE QUALITY REWORKED: a played move that is among the engine's candidate lines is judged against the
    best line of the SAME search (no more cross-search noise); a deeper evaluation is never replaced by a
    shallower one; moves within 0.4 win-% of the best count as Best. New labels: Brilliant (!!, a near-best
    piece sacrifice found by a swap-exchange check, mover not already winning big and not worse after),
    Great (!, the only clearly-best move: next candidate >= 15 win-% worse), Book (known opening line).
    Excellent / Good / Inaccuracy / Mistake / Blunder keep their win-% thresholds. Badge icons added.
CHANGELOG 2.6.8
  * MY TURN IS A REAL OVERRIDE: the button is enabled whenever a board is tracked (not only when the turn is
    "unclear"). Pressing it declares "it is my move" for the current position and beats clock detection,
    orientation guesses, "Opponent to move" and show_opponent until the next move is seen. Press again
    (button reads "Auto") to return to automatic turn detection. Ctrl+T does the same.
  * EVAL BAR NUMBERS (chess.com style): leader "+1.3" at its end, the side behind "-1.3" at the other end
    (dimmer), "M3" for forced mates. The bar is also fed on the opponent's move (an eval-only search of
    the true side-to-move position), so it no longer freezes while no arrows are shown.
  * NO MORE IDLE SCANNING: the orange "scanning" state / sweep is only used for a real recognition (not
    while merely waiting for the board to settle, and not for doubtful forced reads); repeated forced
    reads that find nothing new back off (up to 4x longer); an unreadable frame is not re-scanned until
    it changes (FAIL_BACKOFF 3 s). Detection, geometry, engine and settle thresholds are unchanged.
CHANGELOG 2.6.7
  * MOVEMENT GATE (new stage in front of the recogniser; cfg["move_gate"], default on). A changed board
    is only turned into a FEN / sent to the engine once a piece move is CONFIRMED:
      1. cursor check  - primary button held with the pointer on the board = piece in hand: wait (no timeout)
      2. hover check   - pointer still moving over the changed squares: wait until it rests
      3. piece check   - a piece must have LEFT a square and ARRIVED on / replaced another (before-vs-after
                         texture per square, so board themes do not matter). Lifted-not-dropped pieces,
                         selection highlights, move hints and arrows are not moves. >= 6 squares = jump.
    Doubtful changes are re-checked and let through after GATE_MAX_HOLD (1.2 s); if the piece check had to
    be overridden 3x and the read then WAS a legal move it switches itself off (cursor checks stay).
    Windows: pointer/button via user32 (CursorProbe); elsewhere only the piece check applies.
  * The fast-play snapshot collector uses the same gate: a snapshot is queued only for a CONFIRMED move
    (never for a piece in hand), then read in order exactly as before.
  * EvalBar: damped Spring (keeps momentum across retargets, bigger swing = snappier, hint of overshoot),
    sub-pixel smooth split, rolling number, pulse on big swings, number dimmed while a new position is
    analysed (mark_stale), rounded ends + centre tick. Timer runs only while something moves.
  Untouched: board detection, geometry, scan intervals, TurnTracker, Stockfish setup / search.

CHANGELOG 2.6.6
  * Every move of every engine line is a hover target (PvLabel: rich text, one anchor per move,
    Qt does the hit-testing). Hovering a move draws a BLACK arrow for exactly that move; the knight
    L-shape is derived from the board at that ply. Off the text the row falls back to its first move.
    Signals now carry (uci, is_knight): MoveRow.hovered, MoveList.move_hovered, ControlPanel.hover_move,
    HoverArrowOverlay.set_hover_arrow(uci, knight=None). Arrow geometry code is unchanged.
  * Plain chess.com-style rows again: the coloured rank bars of 2.6.5 are gone (text colour uniform).
  * Progressive analysis: EngineWorker now also emits line 1, then lines 1+2, as soon as each is
    searched (AnalysisResult.partial=True); the final result (all lines) is emitted/cached exactly as
    before. Search order, time budgets and root-move exclusion are untouched. A quick move therefore
    still shows the lines that finished, and line 3 appears whenever the engine had time for it.

CHANGELOG 2.6.5  (UI polish only - detection, tracking, engine and overlay code untouched)
  * Engine lines of the previous position are cleared the moment a NEW position is confirmed
    (no stale PV rows, no hover arrow for a line that belongs to the old position).
    Re-analysis of the same position keeps its rows.
  * "Waiting for analysis..." placeholder removed: idle rows are simply empty.
  * Hover highlight only on rows that hold a line.
  * MoveRow skips redundant setStyleSheet() calls (styles cached per state).
  * One activity indicator: the title-bar LoadingDots. They are invisible when idle and fade in only
    while the engine / vision model is working. The old 100 px bar spinner (16 ms timer) is no longer
    placed in the panel; ControlPanel.spinner is an alias of the dots so every call site still works.
  * New ClassBadge replaces the plain text chip: vector icon (star / ! / check / ?! / ? / ??) + label,
    painted with QPainter (crisp at any DPI) with a ~200 ms icon pop when a new move is classified.
    No timer runs while idle.
  * Higher-contrast muted / faint text colours; shorter status line after analysis ("White to move").

CHANGELOG 2.6.4
  * MoveList / Engine Bar rebuilt from standard Qt widgets: the QPainter paintEvent drawing
    (and all of its text-layout math) is gone. Each PV line is now a MoveRow(QWidget) holding a
    QHBoxLayout (0 layout margins, 8 px spacing) with a fixed 45 px score QLabel and an elided
    moves QLabel, both styled with QSS. MoveList is a QVBoxLayout of exactly three MoveRows
    (PV1 carries a subtle highlight border) plus a bottom QSpacerItem.
  * Score box: White better -> #FFFFFF / #000000, Black better -> #403D39 / #FFFFFF.
  * New san_to_unicode(san, white): Nf3 -> "♘f3" (White, outlined) / "♞c6" (Black, filled),
    promotions included. PV text is "1. e4 e5 2. ♘f3 ♞c6" and is ElideRight-ed when too long.
  * Hover wiring: MoveRow.enterEvent -> background #3C3A37 + hovered(first_uci); leaveEvent ->
    hovered(""). MoveList.move_hovered -> ControlPanel.hover_move(str) ->
    overlay.set_hover_arrow(str). The blue arrow (#38BDF8, 70 % opacity) is drawn after the engine
    arrows through arrow_geometry(), so knights get their L-shape.
  * Panel order: action buttons (New / Check Position / Flip / My turn / Stop) and all option rows
    now sit at the top; the compact Engine Bar is in the middle; opening / material / FEN below.
    The blue hover arrow is also cleared when the pointer leaves the panel or a row is hidden.
  * Fast-play snapshot queue: a ShotCollector thread watches the detected board on its own
    screen grabber and queues one snapshot each time the board changes and holds still (a move).
    When the reader lags (>=2 snapshots, or one older than 0.2 s) it reads them oldest-first
    through the normal recognise -> validate -> TurnTracker -> log path, so quick moves are
    tracked and logged in order; engine jobs are held until the queue drains, then only the
    newest position is analysed. Frames older than the last accepted one, or pixel-identical to it,
    are skipped. Setting: cfg['fast_queue'] (default on).
  * Noisy-read repair: a read made illegal by something drawn on the page (e.g. chess.com's own
    engine arrow) is matched to the nearest legal position (confirmed baseline, or the start,
    plus up to two plies) when it is within 6 squares and clearly closer than the runner-up.
  * Compact panel; ACC card and engine log restyled (Segoe UI / Cascadia Mono, chips, thin scrollbar).
  * Engine header now reads "depth=18 | Stockfish 16"; the Engine Bar stretches in the panel.
  * Removed the old san_to_figurine / build_pv_row helpers and the painted MoveList.
  * Rows restyled to match chess.com's Analysis tab: flat 28 px rows, 45x20 score chip, semibold
    12 px notation with a thin space after each figurine ("♘ f3"), no PV1 border; opening label
    reads "Starting Position" on the initial position.
  * No changes to AnalyzerThread, EngineWorker, TurnTracker, ArrowOverlay or ScanOverlay
    (the hover arrow still lives in the HoverArrowOverlay subclass, as in 2.6.2).

CHANGELOG 2.6.2
  * ControlPanel re-laid out to follow chess.com's Analysis tab, top to bottom:
    "Analysis" title bar (animated LoadingDots, top-right) -> engine header text
    ("depth=18 · Stockfish 16") with a horizontal "···" engine menu -> the Engine Bar
    (the rewritten MoveList, ~60% of the panel height) -> opening / material / FEN
    info section -> action buttons -> option rows and the engine-log drawer.
  * MoveList rewritten: exactly three QPainter-drawn PV rows. Each row has a score box
    (white box / black text when White is better, black box / white text when Black is
    better) followed by the full PV with Unicode figurines (Nf3 -> "♘ f3") in a
    Segoe UI text font plus Segoe UI Symbol for the glyphs. No images are used.
  * MoveList.move_hovered(str) -> HoverArrowOverlay.set_hover_move(): hovering a row draws a
    temporary blue (#38BDF8) arrow for that line's first move; leaving the row removes it.
    HoverArrowOverlay subclasses ArrowOverlay, so ArrowOverlay itself is unchanged.
  * MaterialBar shows "White +d" (green) / "Black -d" (dark green) plus piece counts;
    the new PositionInfo widget adds the opening name and the current FEN.
  * The 2.6.1 evaluation badge was removed (the score boxes replace it).
  * No changes to AnalyzerThread, EngineWorker, TurnTracker, ArrowOverlay or ScanOverlay.

CHANGELOG 2.6.1
  * UI polish: chess.com dark-mode palette (#262421 / #312E2B / #769656 / #81B64C / #4A783E).
  * New LoadingDots widget in the title bar; pulses in sequence while EngineWorker is busy,
    static and dim when idle (wired to EngineWorker.busy_changed).
  * New Engine card: large centered evaluation badge (White's view) plus a "⋮" menu
    (Switch engine / Engine Settings... / Check for Engine Update / Maia install).
    The old engine combo box and the separate Maia button were removed in favour of the menu.
  * New MaterialBar: material balance computed from the FEN piece placement
    (White lead = #769656, Black lead = #4A783E). MoveList restyled to match.
  * No changes to AnalyzerThread, EngineWorker, TurnTracker, ArrowOverlay or ScanOverlay.

CHANGELOG 2.7.6
  * Overlay relocation uses 3-hit geometry hysteresis to prevent gradual lateral drift.
  * Engine returns best move first, then separately searches alternatives 2 and 3
    with previous root moves excluded and short time budgets for responsiveness.

CHANGELOG 2.7.4
  * Flip toggles player color only; board orientation and overlay perspective stay detected.
  * Maia installer calls the documented maia3-cache CLI from the active Python Scripts path.
  * Maia install verifies UCI readiness after model caching, not before downloading weights.

CHANGELOG 2.6.0
  * Geometry: keep the detector's physical capture rectangle authoritative; the previous
    logical->physical round-trip rounded the board twice and could shift/resize it by pixels.
  * Startup intro: one-time grid/frame settling animation and a short blur/darken reveal
    after the first successful board detection. No repeated intro on later re-detections.
  * Capture watch cadence reduced from 60 ms to 90 ms to lower capture/CPU pressure;
    recognition still starts promptly after a settled change.
  * Live Stockfish/Maia 3 selector; Maia runtime installation is cancellable and runs in
    the background, validates the import, then auto-activates Maia after success.
  * Maia's Stockfish evaluation-bar engine is persistent (no per-position process churn);
    analysis cache keys now include engine mode and job purpose to prevent cross-engine reuse.
  * Fixed initial scan overlay binding and clarified that selector is primary-screen only.

CHANGELOG 2.5.0
  * Overlay placement is snapped to the physical capture pixel grid; jitter-sized board
    detections retain the prior physical rect instead of accumulating refinement drift.
  * Settled-position recognition reuses a validated FEN snapshot for up to 8 seconds,
    invalidated on rejected reads or accepted geometry changes.
  * Hover blur is opt-in and disabled by default to avoid obscuring gameplay.
  * Added Maia UCI engine mode, a Stockfish-backed Maia evaluation bar, and a background
    Stockfish universal-binary updater (custom engine paths are respected).

CHANGELOG 2.4.2
  * Speed: the board is watched every POLL_WATCH (cheap pixel diff only); recognition starts
    SETTLE_SECONDS (0.15 s) after the board stops moving; a read that is exactly ONE legal move
    from the confirmed position is accepted immediately (no 3-read debounce); a settled frame
    identical to the last accepted one is not re-recognised.
  * Board rect is snapped to the real board edges (snap_board_edges) -> overlay / capture
    are no longer a few px small / shifted.
  * Scan frame sits slightly OUTSIDE the board (ScanOverlay.PAD) so the success pop can grow.
  * Eval bar restyled like chess.com: 28 px, #403D39 / white, label at the winning end.
  New constants  : POLL_WATCH, EVAL_BAR_GAP

CHANGELOG 2.4.1
  * Scanner colour: smooth cross-fades, orange breathing while scanning, a green "success pop"
    (frame grows ~1.5 % and glows on a smooth bell curve) once per CONFIRMED position,
    steady red while there is no board.  "confirmed"/"failed" are no longer overwritten by
    idle/scanning during their hold (this was the flicker).
  * Settle gate cannot starve recognition: SETTLE_MAX_WAIT; own sweep ignored when the
    overlays are not excluded from capture; debounce re-reads do not re-trigger the sweep.
  * Evaluation bar is thicker (EVAL_BAR_WIDTH 20 -> 36) with larger labels.

CHANGELOG 2.4.0
  1. Overlay pinning: every overlay / widget is placed with rect_for_overlay(geom), i.e. the
     captured PHYSICAL rect converted to logical px with the dpr the geometry was built with
     (was: geom.logical).  BoardGeometry.logical is unchanged (other code reads it).
  2. Settle gate: recognition only runs after the captured board has been pixel-stable for
     SETTLE_SECONDS and never while it is moving (settle_pixels / squares_moved).
  3. Colour-coded scanner: ScanOverlay state machine - blue idle, orange scanning,
     green confirmed, red failed - driven entirely by AnalyzerThread (bind_scan_overlay).
  New constants  : SETTLE_SECONDS, SETTLE_PIXEL_THR, SETTLE_NAP,
                   ScanOverlay.STATES, ScanOverlay.STATE_HOLD
  New helpers    : rect_for_overlay, settle_pixels, squares_moved

CHANGELOG 2.2.0
  1. Persistent, gap-tolerant turn tracking: TrackerStore (QSettings key "tracker_state"),
     TurnTracker keeps its last good baseline across transient misreads (GAP_RESET_LIMIT),
     sticky fallback in AnalyzerThread._publish() instead of "Turn unclear".
  2. Evaluation bar (EvalBar window pinned beside the detected board), fed by the existing
     "arrows" analysis (AnalysisResult.cp_white) - no second engine job.
  3. Graceful engine downgrade (ENGINE_TIERS) when Stockfish dies (RAM / crash), automatic
     step-back up after SUCCESS_RESTORE_AFTER good analyses, depth cap on the minimal tier.
  New config key : show_eval_bar (default True)
  New constants  : EVAL_BAR_WIDTH, GAP_RESET_LIMIT, ENGINE_TIERS, MINIMAL_DEPTH_CAP,
                   SUCCESS_RESTORE_AFTER
