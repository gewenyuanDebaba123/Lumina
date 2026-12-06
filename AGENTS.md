# Lumina — Project Memory & Multi-Agent Handoff (`AGENTS.md`)

> **Purpose**: Shared single source of truth for **Antigravity** and **DeepSeek Harness** (and any coding agent working sequentially on this repository). Read this file completely before making any edits so you understand every feature, invariant, and recent change.

---

## 1. Project Identity & Current State
- **App Name**: **Lumina** (`com.gewenyuan.lumina`) — a 100% standalone native macOS vocabulary-learning app inspired by 不背单词 (BuBeiDanCi).
- **Repository**: `https://github.com/gewenyuanDebaba123/Lumina` (branch `main`, latest verified release tag `v1.2.6` / Build `113`).
- **Workspace Path**: `/Users/chentable/Antigravity default workplace/Lumina`
- **Architecture**: **Pure native Swift (`AppKit` + `WKWebView` + `SQLite3` + `CoreImage` + `AVFoundation` + `Vision` + `PDFKit`)** wrapping a single-file HTML/CSS/JS SPA (`app/Resources/ui/index.html`) served over custom scheme `lumina://app/`.
- **CRITICAL**: Lumina is **100% independent of Anki and Python at runtime**. Do **NOT** reintroduce AnkiWeb login, Anki desktop dependencies, or Python runtime requirements into the macOS app.

---

## 2. File Map & Responsibilities

### Native macOS App (`macos_app/`)
- [`macos_app/Sources/App.swift`](macos_app/Sources/App.swift)
  - `WallpaperBlurCache`: Thread-safe `CoreImage` (`CIFormat.RGBAh` 16-bit half-float) + `CGContext` pre-blurred `512×320` lossless PNG backdrop cache (`lumina://app/blur/<file>`, `320×200` downscale + `sigma: 32.0` + velvet/soft-light tint) + `isLight` luma detector (`>= 156.0`). Eliminates live CSS `blur(84px)` and 8-bit JPEG banding/noise.
  - `LuminaSchemeHandler`: Serves `lumina://app/index.html`, `lumina://app/wallpapers/<file>`, `lumina://app/blur/<file>`, and `lumina://audio/<file>` from the same `lumina://app` origin (prevents canvas taint).
  - `LuminaAppDelegate`: Sets up `NSWindow` + **opaque** `WKWebView` (do NOT set `drawsBackground = false`), native macOS Edit menu (`⌘C/⌘V/⌘A/⌘Z`), `window.pycmd` bridge (`WKScriptMessageHandler` `"lumina"`), Dock badge counter, and cloud sync lifecycle hooks (`applicationDidFinishLaunching`, `applicationDidBecomeActive`, `applicationWillTerminate`).
- [`macos_app/Sources/Database.swift`](macos_app/Sources/Database.swift)
  - Local SQLite3 database (`~/Library/Application Support/Lumina/lumina.sqlite`, WAL mode).
  - Blank-start onboarding + lazy installer for 14 bundled gzipped wordbooks (`app/Resources/wordbooks/`).
  - FSRS-5 scheduling + 3-hour intra-day consolidation step, real study duration tracker (`study_time` table), check-ins, search history, `单词本` queries.
  - **2-Way Cloud Folder Sync** (default `~/Library/Mobile Documents/com~apple~CloudDocs/Lumina`, configurable to Google Drive Desktop / OneDrive / Dropbox):
    - `scheduleCloudPush()`: 2.5s debounced push on `syncQueue` (calls `pushToCloudSyncLocked()` directly inside `syncQueue` — **NEVER** call `syncQueue.sync` inside `syncQueue`!).
    - `pushToCloudSyncLocked()`: Creates atomic `sqlite3_backup` snapshot converted via `PRAGMA journal_mode=DELETE;` (`lumina-sync.sqlite` + `sync-meta.json`) so zero `-wal`/`-shm` files ever enter iCloud Drive.
    - `pullAndMergeFromCloudSync()`: Handles `.lumina-sync.sqlite.icloud` placeholders (triggers `startDownloadingUbiquitousItem` and polls up to 8s, never overwriting stubs), guards against empty 0-deck DBs overwriting cloud (`action: "empty_cloud"`), and performs row-level 2-way merge (decks, cards by FSRS `last_review_ts`/`reps`, `revlog` deduped by `(card_id, ts)`, `study_time` `MAX`, `checkins` union, `active_deck_id` + `wallpaper` restore on fresh devices).
- [`macos_app/Sources/FSRS.swift`](macos_app/Sources/FSRS.swift) — FSRS-5 memory model & interval formatter.
- [`macos_app/Sources/EdgeTTS.swift`](macos_app/Sources/EdgeTTS.swift) — Native Swift Microsoft Edge Copilot V2 TTS (`Sec-MS-GEC v2`) + Youdao audio + `AVAudioPlayer` + local `audio_cache/`.
- [`macos_app/Sources/DictAndImporter.swift`](macos_app/Sources/DictAndImporter.swift) — Youdao + Collins dictionary lookup, pull-down EN/CN search, and clean structured `.txt`/`.csv`/`.json`/paste wordlist importer with synonym-pair splitting sanitizer (no built-in OCR/VLM).
- [`macos_app/build_ui.py`](macos_app/build_ui.py) — **Build generator** that combines `bubei_theme/home_view.py` CSS + `bubei_theme/study_overlay.py` HTML/JS + standalone upgrades into `app/Resources/ui/index.html`.
- [`macos_app/build_dmg.sh`](macos_app/build_dmg.sh) — Builds `index.html`, compiles `swiftc -O` (linking `AppKit`, `WebKit`, `CoreImage`, `AVFoundation`, `Vision`, `PDFKit`, `CryptoKit`, `UniformTypeIdentifiers`, `sqlite3`, `z`), ad-hoc signs `build/Lumina.app`, and packages `build/Lumina-macOS.dmg`.

### Shared UI Sources (`bubei_theme/`)
- [`bubei_theme/study_overlay.py`](bubei_theme/study_overlay.py) — Full-screen study/review/quiz/detail/spelling/summary engine:
  - GPU-pure horizontal push transition (`#bubei-home .bb-home-fg` slides `-30vw`, `#bb-study-layer` slides `100% -> 0`, stationary wallpaper, double-`rAF` launch, `transitionend` teardown, `180ms` deferred initial audio).
  - Pre-baked backdrop (`#bb-study-layer.bbs-prebaked`) + adaptive light/dark tone (`[data-tone="light"]`).
  - High-contrast 4-choice feedback cards (`rgba(16, 152, 108, 0.88)` / `rgba(214, 58, 72, 0.88)` + `#ffffff` text on light backdrop; `0.92` emerald/crimson on dark).
  - 3-dot learning streak indicator + spring animations (`bbsDotPop` on `.bbs-dot.just-lit`, `bbsSealPop` on `.bbs-seal-badge.pop`, with `#bb-study-layer[data-tone="light"] .bbs-dot.lit` specificity fixed).
  - Post-round completion screen keeps last word's audio playing and animates seal/title/buttons bottom-to-top.
- [`bubei_theme/home_view.py`](bubei_theme/home_view.py) — Home screen CSS/HTML (`.bb-home-fg` single GPU wrapper, lightweight `10px–12px` frosted glass cards, static GPU-promoted `.bb-wp-layer` / `.bb-vignette`).
- **Note on `app/Resources/ui/index.html`**: This file is **generated** by `macos_app/build_ui.py`. Always edit `build_ui.py`, `study_overlay.py`, or `home_view.py`, then run `python3 macos_app/build_ui.py` (or `bash macos_app/build_dmg.sh`).

### Bundled Assets (`app/Resources/`)
- `app/Resources/wordbooks/` — `catalog.json` + 14 `.json.gz` open-source exam wordbooks (`42,368` total words, including `ielts_146`, `ielts_core`, `toefl_core`, `sat_core`, `gre_core`, `gmat_core`, `cet4_core`, `cet6_core`, `kaoyan_core`, `tem4_core`, `tem8_core`, `bec_core`, `gaozhong_core`, `chuzhong_core`).
- Wallpapers (`100` UHD `.jpg` + `wallpapers.json`) are bundled at build time by `build_dmg.sh` from `bubei_theme/` (or the Anki2 addon wallpaper folder if present).

---

## 3. Recently Completed Milestones (Up to `v1.2.6` Build `113`)
1. Converted Lumina into 100% standalone native macOS Swift app with 14 bundled wordbooks, real study timer, and date-grouped `单词本` + bottom capsule bar.
2. Added conflict-free 2-way iCloud Drive / Cloud Folder sync + hardened `.icloud` stub waiting, empty-DB overwrite guard, and fixed `scheduleCloudPush()` `syncQueue` deadlock.
3. Eliminated horizontal push frame drops via native `CoreImage` `WallpaperBlurCache`, opaque `WKWebView`, single `.bb-home-fg` GPU wrapper, double-`rAF` + `transitionend`, and lazy drawer hydration.
4. Boosted 4-choice correct/wrong card contrast (`9f77107`) and fixed 3-dot progress visibility + `bbsDotPop` / `bbsSealPop` animations (`0730998`).
5. **v1.1.0 Overhaul**: Fixed `onKey` vs `handleKey` study shortcut dispatch + `e.code` for `⌥T`/`⌥S`; rebuilt fullscreen minimalist blur note editor (`N` / `✎+ N`); rebuilt minimalist Spelling Mode (Levenshtein + syllable diff green/red/orange, right-left-right error shake with caret, Enter-always-speaks, two-step Enter confirm, wrap-around mouse drag & trackpad swipe, enlarged current dot, `💡 ⌥T` -> IPA pill); added Carbon `InputMethodLock` forcing ABC during spelling; added version display in Settings & Personal Center.
6. **v1.1.1 Summary & Contrast Alignment**: Tuned `WallpaperBlurCache` and light-mode scrim/ink contrast (`#111318` light / `#f5f7fa` dark); redesigned `小结` screen to full-width borderless layout matching BuBeiDanCi, replaced emoji tip with translucent SVG pill, added top-right eye button (`E`) to toggle all meanings, normalized & sorted interval labels (`3小时后复习` / `X天后复习` neutral gray, `复习完成` teal), and replaced boxed footer button with minimal `继续 ↵` + teal indicator bar.
7. **v1.1.2 Backdrop & Spelling Contrast Overhaul**: Upgraded `WallpaperBlurCache` to `320×200` -> `CIFormat.RGBAh` 16-bit half-float `sigma: 32.0` -> `512×320` lossless PNG (`image/png`) with `isLight >= 156.0` eliminating gray dead-zone banding/noise; removed legacy CSS overrides on `.bbs-sp-meaning-line` / `.bbs-sp-bare-input`; boosted spelling typography (`font-weight: 700`) and dark/light emerald/red/orange contrast (`#2fe0b2`/`#047857`, `#ff5c6c`/`#dc2626`, `#ffad28`/`#d97706`); compacted `.bbs-word` (`<= 34px`).
8. **v1.1.3 Spelling Motion/Audio Polish, Anti-Misclick Cooldowns & Study Pull-Down Search**: Rebuilt spelling word switch as true full-viewport (`100vw`) dual-stage outgoing+incoming glide; removed syllable expand animation and tightened syllable dot gaps (`-0.06em`); removed auto-pronunciation on entering/stepping spelling words (speaks only on Enter/submit or manual click); switched spelling display to taller `DIN Alternate` stack; slowed error shake by ~30% (`420ms`) with faster gentle fade-in (`240ms`) for bottom answer line; added global `e.repeat` filter and screen/phase navigation cooldowns (`850ms` summary, `800ms` gate, `360–420ms` spelling/study/review) to prevent accidental Enter double-triggering; added Study/Review pull-down search (blocks before detail with `答题后可下拉查词` toast; on detail page pre-fills current word live during pull-down motion).
9. **v1.1.4 Spelling Font Sizing, Instant Enter Flow & Last-Word Auto-Summary Delay**: Reverted spelling font-family back to system default and scaled spelling sizes down overall (`26–34px` main word, `22–28px` answer line, `14.5px` meaning); removed per-word Enter/Space cooldown inside spelling so rapid Enter submission/advance responds instantly; aligned last-word completion with BuBeiDanCi (1st Enter shows green syllables + all dots green + speaks, then auto-transitions to `summary` after `650ms` delay while keeping `850ms` summary anti-misclick cooldown).
10. **v1.1.5 Instant Zero-Silence Audio Start, Summary Button Hitbox & Blank-Click Speak**: Fixed cross-host audio fetch by serving cached MP3s on same-origin `lumina://app/audio/<file>`; upgraded Swift `AudioEngine` with `AVAudioFile` leading-silence auto-trim (`computeLeadingSilence`), in-memory pre-prepared `AVAudioPlayer` pool (`preparedPlayers`), and concurrent word-first `precacheAsync`; eliminated async Web Audio fallback stalls and shrank initial card audio defer (`180ms -> 40ms`) + preloaded spelling cards; enlarged `.bbs-sum-continue` hitbox (`min-width: 220px; min-height: 48px`); added Study/Review blank-area click-to-pronounce excluding interactive controls and `cn_to_en`.
11. **v1.2.0 BuBeiDanCi UI Alignment, Click-to-Lookup Card, Real Warm/Night Wallpaper Library & Audio Fixes**: Curated 33 real-photography wallpapers (20 warm luminous pastel/sakura/sunset light-tone + 13 vibrant aurora/milky-way/city dark-tone, zero AI images, purged 89 dull/gray photos) with explicit `tone` tags & automatic migration away from retired gray wallpapers; fixed muted 4-choice quiz by checking `AudioContext.state === 'running'` in `FastAudio.startDecoded()`; preserved full spelling word audio tail (removed `stopAudio()` in `stepSpellingWord`, extended tail cushion to `140ms`); changed `toggleSyllables()` so expanding speaks and collapsing is silent; added click-to-lookup word tokens (`.bbs-tap-word` coral pill + white floating lookup card + `查看详细释义 ›`) across examples, context & collocations; aligned Study/Review detail page to BuBeiDanCi (`↩ ⌥ Space` revisit previous word, `···` overflow menu, borderless meanings, `10px` luminous frosted cards, `[📖 D]` Collins button, column-aligned bottom actions).
12. **v1.2.1 Clean Drag-and-Drop Wordlist Importer + One-Click AI Prompt (Removed Built-in OCR/VLM)**: Removed `Vision` OCR, `PDFKit`, `.docx` unzip, and external AI API key config (`ai_save_cfg`); hardened `DictAndImporter.parseLinesLocally` to parse `.txt`/`.csv`/`.json` and automatically split malformed synonym entries like `innovative = original` into separate clean words; rebuilt Import tab (`导入词书`) with HTML5 drag-and-drop file dropzone and a built-in one-click copyable AI prompt guide.
13. **v1.2.2 Unified Spelling Typography & BuBei-Exact Fade-In Completion Gate**: Unified spelling screen input/display/answer font family, weight, tracking, and responsive `--bb-fs` sizing 100% with `.bbs-word` (`SF Pro Text` / system sans); redesigned post-recognition completion gate screen (`renderGateScreen`) to match BuBei's ultra-clean layout (empty top-left, frosted top-right `→ Esc` capsule pill, glossy golden rosette badge with white checkmark, centered title/subtitle, dual wide full-capsule glass pills with coral-orange `拼全部`/`拼错词` + subtle mini shortcut badges, and calm full-screen `bbsGateFadeIn` fade-in animation).
14. **v1.2.3 Full-Width Equal Bottom Action Hitboxes**: Restored `.bbs-actions-3` (`1fr 1fr 1fr`), `.bbs-actions-2` (`1fr 1fr`), `.bbs-actions-1` (`1fr`) and summary `.bbs-sum-continue` (`width: 100%`) so bottom controls fill the full bottom bar width cleanly without tiny narrow hitboxes.
15. **v1.2.4 Quota Bug Fix, Malformed Word Auto-Repair, Fade-Out/Fade-In Spelling Transition & Word-Only Spelling Audio**: Fixed `getDeckSummaryLocked()` counting all today's `revlog` reviews against daily new-word quota instead of `HAVING MIN(ts) >= todayStart`; allowed clicking `Learn` to keep studying remaining unseen words even after daily quota is reached; cleaned `innovative = original` / `accordingly = thus` in `ielts_146.json.gz` and added `repairMalformedCardsLocked()` + importer primary-word dictionary fallback; updated Preferences label to `每轮复习词汇`; added smooth `bbsStageFadeOut` -> `.bbs-spell-screen.bbs-anim-screen` transition without moving backdrop and auto-plays full word-only pronunciation (no example audio) on entering/stepping spelling cards.
16. **v1.2.5 Instant 4-Choice Render**: Removed `bbsChoiceIn` / `.bbs-choice.stagger-in` fade-in animation from 4-choice options so cards render instantaneously.
17. **v1.2.6 Spelling Audio & Playback Reliability**: Removed auto-play on spelling card appearance (`startSpelling`, `stepSpellingWord`, `_bbOnCustomSpellingLoaded`) so word audio plays ONLY on `Enter` submit (`checkSpellingSubmit`). Routed `FastAudio.playOne`/`playSeq` directly through native `AudioEngine.shared` (`pycmd('bubei:speak...')`), removed the `40ms` `audioDeferTimer` race in `startCurrentCard`, and hardened `EdgeTTS.swift` (`startAVPlayer` fresh-player retry, corrupt `.mp3` cache cleanup, and `AVSpeechSynthesizer` fallback).

---

## 4. Strict Guardrails (Do Not Violate)
1. **Never edit generated `app/Resources/ui/index.html` by hand** without updating `macos_app/build_ui.py` / `bubei_theme/*.py`, otherwise the next build overwrites your edit.
2. **Never set `drawsBackground = false` on `WKWebView`** or re-enable live full-screen CSS `filter: blur(84px)` when `.bbs-prebaked` is active.
3. **Never call `syncQueue.sync` inside a block running on `syncQueue`**, and never leave `-wal`/`-shm` files in the cloud sync directory.
4. **Never suggest bypassing macOS Gatekeeper** (never recommend `xattr -cr`); always instruct users to allow via *System Settings → Privacy & Security → Open Anyway*.
5. **Never commit** `build/`, `lumina.sqlite`, `user_state.json`, `audio_cache/`, or any personal data/tokens.
6. **Always update this `AGENTS.md`** (Section 3 / Section 2 if files change) whenever you complete a meaningful feature or fix, so the next agent session has exact continuity.

---

## 5. Build & Verification Commands
- **Rebuild `.app` and `.dmg`**:
  ```bash
  bash macos_app/build_dmg.sh
  ```
- **Regenerate UI only**:
  ```bash
  python3 macos_app/build_ui.py
  ```
- **Verify JS syntax** of generated `app/Resources/ui/index.html` and run Swift/headless Chrome checks before committing.
