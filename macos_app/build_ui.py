#!/usr/bin/env python3
"""
Builds the 100% standalone Lumina macOS frontend (app/Resources/ui/index.html)
by reusing our pixel-calibrated CSS & Study Overlay engine from bubei_theme/
and wiring all 4 standalone upgrades:
  1. Zero AnkiWeb login/sync -> flat Local Backup export/import card in Personal Center
  2. Blank start + 14 built-in searchable open-source wordbooks (词书库)
  3. Real active Study & Review duration tracking (今日时长 & 累计时长)
  4. Redesigned Wordbook (单词本 / 生词本) matching BuBei's clean date-grouped UI + floating action capsule
"""
from __future__ import annotations

import ast
import importlib.util
import os
import sys
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUBEI_DIR = os.path.join(ROOT, "bubei_theme")
OUT_HTML = os.path.join(ROOT, "app", "Resources", "ui", "index.html")


def load_perfected_pieces() -> tuple[str, str, str]:
    pkg = types.ModuleType("bubei_theme")
    pkg.__path__ = [BUBEI_DIR]
    sys.modules["bubei_theme"] = pkg

    spec = importlib.util.spec_from_file_location("bubei_theme.study_overlay", os.path.join(BUBEI_DIR, "study_overlay.py"))
    so = importlib.util.module_from_spec(spec)
    sys.modules["bubei_theme.study_overlay"] = so
    spec.loader.exec_module(so)

    hv_src = open(os.path.join(BUBEI_DIR, "home_view.py"), encoding="utf-8").read()
    tree = ast.parse(hv_src)
    home_css = ""
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == "render_home_css":
            ns = {"render_study_overlay_css": so.render_study_overlay_css}
            exec(compile(ast.Module(body=[node], type_ignores=[]), "home_view.py", "exec"), ns)
            home_css = ns["render_home_css"]()
            break

    study_html = so.render_study_overlay_html("lumina://app/blur/cur_pastel_sky.jpg")
    study_js = so.render_study_overlay_js()
    return home_css, study_html, study_js


def patch_study_js_for_standalone(study_js: str) -> str:
    """Inject real active study-time tracking + custom spelling entry cleanly into study_overlay JS."""
    # 1. Add active study duration timer + custom spelling handler right before `window._bbStudy = api;`
    injection = r"""
  // ---- Real Active Study & Review Duration Tracker (今日时长 & 累计时长) ----
  let _stLastAct = Date.now();
  let _stPendingSecs = 0;
  let _stTimer = null;
  function _stMarkAct() { _stLastAct = Date.now(); }
  ['keydown', 'mousedown', 'pointerdown', 'input', 'touchstart'].forEach(ev => {
    document.addEventListener(ev, _stMarkAct, { passive: true });
  });
  function _stFlush() {
    if (_stPendingSecs > 0) {
      const s = _stPendingSecs;
      _stPendingSecs = 0;
      pycmd('bubei:add_study_time:' + s);
    }
  }
  function _stStart() {
    _stLastAct = Date.now();
    if (_stTimer) return;
    _stTimer = setInterval(() => {
      const ov = document.getElementById('bb-study-layer');
      const open = ov && !ov.classList.contains('hidden');
      if (!open || !session) {
        _stStop();
        return;
      }
      if (!document.hidden && (Date.now() - _stLastAct) < 90000) {
        _stPendingSecs += 1;
        if (_stPendingSecs >= 15) _stFlush();
      }
    }, 1000);
  }
  function _stStop() {
    _stFlush();
    if (_stTimer) {
      clearInterval(_stTimer);
      _stTimer = null;
    }
  }
  window.addEventListener('beforeunload', _stFlush);
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) _stFlush();
  });

  const _origOnRoundLoaded = window._bbOnRoundLoaded;
  window._bbOnRoundLoaded = function(payload) {
    _origOnRoundLoaded(payload);
    if (payload && payload.ok) {
      _stStart();
      if (payload.quota_reached && payload.mode === 'learn' && window.bbToast) {
        window.bbToast('今日新学目标已完成，继续加练下一轮');
      }
    }
  };

  const _origExitToHome = api.exitToHome;
  api.exitToHome = function() {
    _stStop();
    _origExitToHome();
  };

  // Launch minimalist Spelling (听写) directly from 单词本!
  window._bbOnCustomSpellingLoaded = function(payload) {
    if (!payload || !payload.ok || !Array.isArray(payload.cards) || !payload.cards.length) {
      if (window.bbToast) window.bbToast('当前筛选列表没有可听写的单词');
      return;
    }
    const list = payload.cards.map(c => ({ card: c, tried: false }));
    session = {
      did: 0,
      mode: 'review',
      deckName: '单词本听写',
      queue: [],
      completed: payload.cards.map(c => ({
        card: c, streak: 3, reviewStage: 'done', hadFuzzy: false, hadMistake: false, pendingCommit: false, finalEase: 3, nextLabel: ''
      })),
      doneCount: payload.cards.length,
      totalCount: payload.cards.length,
      distractors: [],
      prefs: { accent: payload.accent || 'us', auto_audio: payload.auto_audio !== false, auto_example_audio: false, post_review_spelling: true },
      liveTodayWords: 0, liveNewCount: 0, liveDueReview: 0,
      screen: 'spelling',
      phase: 'detail',
      choices: [], wrongQuizIdx: -1, rightQuizIdx: -1, revealAction: '', ctxHintShown: false,
      dotTipMsg: '', curTab: 'col', editingNote: false, quickNoteOpen: false,
      inlineSpellOpen: false, showSyllables: false, summaryExpandedCid: null, summaryShowAllMeanings: false, showSkipTip: false,
      _animMode: 'screen', _badgePop: false, _wrongShake: false,
      startTs: Date.now(), cardStartTs: Date.now(),
      _screenEnteredAt: Date.now(), _phaseEnteredAt: Date.now(),
      spelling: {
        items: list.map(it => ({ card: it.card, passed: false, visitHadMistake: false, everMistake: false })),
        curIdx: 0,
        total: list.length,
        phase: 'typing',
        inputVal: '',
        hintShown: false,
        slideDir: '',
        outgoingHtml: '',
        justWrong: false,
        finishing: false,
        confirmQuit: false,
      },
    };
    pycmd('bubei:ime_lock:1');
    if (window._bbFastAudio && Array.isArray(payload.cards)) {
      payload.cards.slice(0, 24).forEach(c => window._bbFastAudio.preloadCard(c));
    }
    const panel = document.getElementById('bb-panel');
    if (panel) panel.classList.add('hidden');
    const cap = document.getElementById('bb-vb-capsule-anchor');
    if (cap) cap.classList.add('hidden');
    const layer = document.getElementById('bb-study-layer');
    if (!layer || !layer.classList.contains('bbs-prebaked')) {
      const activeWp = document.querySelector('.bb-wp-layer.active');
      const bg = document.getElementById('bbs-bg-img');
      if (activeWp && bg && activeWp.src && bg.src !== activeWp.src) bg.src = activeWp.src;
      syncStudyToneFromImg();
    }
    _stStart();
    renderStage();
    session._animMode = 'none';
    openStudyLayer();
    const firstSp = payload.cards[0];
    if (firstSp) {
      setTimeout(() => {
        if (window._bbFastAudio) window._bbFastAudio.playOne(firstSp.speak || firstSp.word, firstSp.word_audio_url || '');
      }, 60);
    }
  };

  window._bbStudy = api;
"""
    assert "window._bbStudy = api;" in study_js, "Expected anchor in study_overlay.py"
    return study_js.replace("window._bbStudy = api;", injection, 1)


STANDALONE_EXTRA_CSS = r"""
/* ==== Standalone macOS Native Window Chrome & 4 Upgrades ==== */
html, body {
  margin: 0;
  padding: 0;
  width: 100%;
  height: 100%;
  overflow: hidden;
  background: #0e131d;
  -webkit-font-smoothing: antialiased;
}
/* Give macOS top-left traffic lights their own clean lane so zero UI buttons ever collide */
.bb-top-bar { padding: 36px 26px 0 26px !important; }
.bb-panel-header { padding: 34px 22px 12px 22px !important; }
.bbs-top { padding-top: 34px !important; height: 74px !important; }
.bb-search-drawer { padding-top: 36px !important; z-index: 85 !important; }
.bb-drop-zone.dragover {
  border-color: #2fe0b2 !important;
  background: rgba(47, 224, 178, 0.10) !important;
}
.bb-prompt-card {
  margin-top: 16px;
  padding: 16px 18px;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.04);
  border: 1px solid rgba(255, 255, 255, 0.08);
}
.bb-prompt-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 10px;
}
.bb-prompt-title {
  font-size: 14px;
  font-weight: 600;
  color: #f3f4f6;
}
.bb-prompt-steps {
  font-size: 12.5px;
  line-height: 1.65;
  color: #9ca3af;
  margin-bottom: 12px;
}
.bb-prompt-box {
  padding: 12px 14px;
  border-radius: 9px;
  background: rgba(10, 14, 24, 0.55);
  border: 1px solid rgba(255, 255, 255, 0.07);
  color: #e2e8f0;
  font-size: 12.5px;
  line-height: 1.65;
  white-space: pre-wrap;
  user-select: text;
  -webkit-user-select: text;
}
.bb-copy-prompt-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 14px !important;
  border-radius: 8px !important;
  border: 1px solid rgba(47, 224, 178, 0.35) !important;
  background: rgba(47, 224, 178, 0.14) !important;
  color: #5eead4 !important;
  font-size: 12.5px !important;
  font-weight: 500 !important;
  cursor: pointer;
  flex-shrink: 0;
  transition: background 140ms ease, color 140ms ease;
}
.bb-copy-prompt-btn:hover {
  background: rgba(47, 224, 178, 0.24) !important;
  color: #ffffff !important;
}
.bb-mac-drag-strip {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  height: 28px;
  z-index: 120;
  -webkit-app-region: drag;
  pointer-events: none;
}

/* Blank-Start Home Prompt */
.bb-blank-cta-wrap {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  margin-bottom: 18px;
}
.bb-blank-cta-btn {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 13px 30px;
  border-radius: 999px;
  border: 1px solid rgba(255,255,255,0.22);
  background: rgba(15, 20, 30, 0.44);
  backdrop-filter: blur(10px);
  -webkit-backdrop-filter: blur(10px);
  color: #f8fafc;
  font-size: 15px;
  font-weight: 500;
  letter-spacing: 0.3px;
  cursor: pointer;
  transition: background 0.16s ease, transform 0.14s ease, border-color 0.16s ease;
}
.bb-blank-cta-btn:hover {
  background: rgba(245, 166, 35, 0.22);
  border-color: rgba(245, 166, 35, 0.55);
  transform: translateY(-1px);
}
.bb-blank-cta-sub {
  font-size: 12.5px;
  color: rgba(255,255,255,0.72);
  text-shadow: 0 1px 6px rgba(0,0,0,0.45);
}

/* Local Backup Buttons in Personal Center (No AnkiWeb login!) */
.bb-backup-actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 8px;
  flex-shrink: 0;
}
.bb-sync-badge {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 2px 9px;
  border-radius: 999px;
  font-size: 11.5px;
  font-weight: 500;
  background: rgba(52, 211, 153, 0.14);
  color: #34d399;
  margin-left: 8px;
  vertical-align: middle;
}
.bb-sync-badge.off {
  background: rgba(148, 163, 184, 0.14);
  color: #9aa3b8;
}
.bb-flat-pill-btn {
  padding: 7px 14px;
  border-radius: 999px;
  border: none;
  background: #333952;
  color: #e2e8f0;
  font-size: 12.5px;
  font-weight: 500;
  cursor: pointer;
  transition: background 0.15s ease, color 0.15s ease;
}
.bb-flat-pill-btn:hover { background: #3e4562; color: #fff; }
.bb-flat-pill-btn.amber {
  background: rgba(245, 166, 35, 0.16);
  color: #f5a623;
}
.bb-flat-pill-btn.amber:hover { background: rgba(245, 166, 35, 0.26); }

/* Keep big bold stat numbers crisp white while unit stays small muted */
.bb-stat-val > span:first-child {
  font-size: 24px !important;
  font-weight: 700 !important;
  color: #eef1f6 !important;
  margin-left: 0 !important;
}

/* ---- Upgrade 4: Redesigned 单词本 (Matching BuBei Screenshot in Lumina Flat Matte Dark!) ---- */
.bb-vb-wrap {
  position: relative;
  display: flex;
  flex-direction: column;
  min-height: calc(100vh - 120px);
  padding-bottom: 92px;
}
.bb-vb-head-tools {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
}
.bb-vb-head-left {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}
.bb-vb-deck-label {
  font-size: 15px;
  font-weight: 600;
  color: #f1f5f9;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.bb-vb-star-badge {
  font-size: 11.5px;
  color: #f5a623;
  background: rgba(245,166,35,0.14);
  padding: 2px 8px;
  border-radius: 999px;
  font-weight: 500;
}
.bb-vb-icon-group {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-shrink: 0;
  position: relative;
}
.bb-vb-icon-btn {
  width: 34px;
  height: 34px;
  border-radius: 999px;
  border: none;
  background: transparent;
  color: #9aa3b8;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: background 0.15s ease, color 0.15s ease;
}
.bb-vb-icon-btn:hover { background: #292e42; color: #f1f5f9; }
.bb-vb-icon-btn.active { background: rgba(245,166,35,0.15); color: #f5a623; }

.bb-vb-search-bar {
  margin-bottom: 12px;
  display: flex;
  align-items: center;
  gap: 8px;
  background: #1a1d28;
  border-radius: 10px;
  padding: 8px 12px;
}
.bb-vb-search-bar.hidden { display: none; }
.bb-vb-search-bar input {
  flex: 1;
  background: transparent;
  border: none;
  outline: none;
  color: #f1f5f9;
  font-size: 13.5px;
}
.bb-vb-search-bar input::placeholder { color: #6c748a; }

/* Full-width 5-segment smooth sliding pill bar */
.bb-vb-seg {
  position: relative;
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  background: #1a1d28;
  border-radius: 999px;
  padding: 3px;
  margin-bottom: 16px;
}
.bb-vb-seg .bb-seg-thumb {
  position: absolute;
  top: 3px;
  bottom: 3px;
  left: 0;
  border-radius: 999px;
  background: #2f354a;
  transition: transform 0.24s cubic-bezier(0.22, 1, 0.36, 1), width 0.24s cubic-bezier(0.22, 1, 0.36, 1);
  pointer-events: none;
}
.bb-vb-seg .bb-seg-thumb.no-anim { transition: none !important; }
.bb-vb-seg .bb-seg-btn {
  position: relative;
  z-index: 1;
  border: none;
  background: transparent;
  color: #8c95ab;
  font-size: 13px;
  font-weight: 500;
  padding: 7px 6px;
  border-radius: 999px;
  cursor: pointer;
  transition: color 0.16s ease;
  text-align: center;
}
.bb-vb-seg .bb-seg-btn.active { color: #f8fafc; font-weight: 600; }

/* Count + Date Filter Row */
.bb-vb-meta-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 10px;
  position: relative;
}
.bb-vb-count-wrap {
  display: flex;
  align-items: center;
  gap: 8px;
}
.bb-vb-amber-tick {
  width: 3px;
  height: 14px;
  border-radius: 2px;
  background: #f5a623;
}
.bb-vb-count-txt {
  font-size: 13.5px;
  font-weight: 600;
  color: #e2e8f0;
}
.bb-vb-date-pill {
  padding: 5px 13px;
  border-radius: 999px;
  border: none;
  background: rgba(245, 166, 35, 0.14);
  color: #f5a623;
  font-size: 12.5px;
  font-weight: 500;
  cursor: pointer;
  transition: background 0.15s ease;
}
.bb-vb-date-pill:hover { background: rgba(245, 166, 35, 0.24); }
.bb-vb-date-pill.active { background: #f5a623; color: #191d28; font-weight: 600; }

/* Popover menus (Date filter & More menu) */
.bb-vb-pop {
  position: absolute;
  right: 0;
  top: 38px;
  min-width: 176px;
  max-height: 260px;
  overflow-y: auto;
  background: #292e42;
  border: 1px solid rgba(255,255,255,0.08);
  border-radius: 12px;
  padding: 6px;
  box-shadow: 0 12px 32px rgba(0,0,0,0.42);
  z-index: 40;
}
.bb-vb-pop.hidden { display: none; }
.bb-vb-pop-item {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 8px 10px;
  border: none;
  background: transparent;
  color: #d7deee;
  font-size: 13px;
  border-radius: 8px;
  cursor: pointer;
  text-align: left;
}
.bb-vb-pop-item:hover { background: #343a52; color: #fff; }
.bb-vb-pop-item.active { background: rgba(245,166,35,0.16); color: #f5a623; font-weight: 600; }

/* Date-grouped minimalist flush word list (exact screenshot rhythm!) */
.bb-vb-date-hd {
  font-size: 12px;
  color: #7d869e;
  padding: 16px 2px 6px 2px;
  font-weight: 500;
}
.bb-vb-row {
  border-bottom: 1px solid rgba(255,255,255,0.06);
  padding: 13px 4px;
  cursor: pointer;
  transition: background 0.14s ease;
}
.bb-vb-row:hover { background: rgba(255,255,255,0.025); }
.bb-vb-row.playing { background: rgba(245,166,35,0.09); border-radius: 8px; padding-left: 10px; padding-right: 10px; }
.bb-vb-row-main {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 14px;
}
.bb-vb-word {
  font-size: 16.5px;
  font-weight: 650;
  color: #f1f5f9;
  letter-spacing: 0.1px;
}
.bb-vb-inline-def {
  font-size: 13px;
  color: #9aa3b8;
  flex: 1;
  text-align: right;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.bb-vb-row-tags {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  flex-shrink: 0;
}
.bb-vb-star-dot {
  color: #f5a623;
  font-size: 13px;
}
.bb-vb-detail {
  margin-top: 10px;
  padding: 11px 13px;
  border-radius: 10px;
  background: #292e42;
  display: flex;
  flex-direction: column;
  gap: 7px;
  cursor: default;
}
.bb-vb-detail-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}
.bb-vb-ipa {
  font-size: 12.5px;
  color: #8c95ab;
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", sans-serif;
}
.bb-vb-meaning {
  font-size: 13.5px;
  color: #e2e8f0;
  line-height: 1.5;
}
.bb-vb-ex {
  font-size: 12.5px;
  color: #9aa3b8;
  line-height: 1.55;
  padding-top: 4px;
  border-top: 1px solid rgba(255,255,255,0.06);
}
.bb-vb-ex b { color: #f5a623; font-weight: 600; }
.bb-vb-detail-acts {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 2px;
}
.bb-vb-mini-btn {
  padding: 4px 10px;
  border-radius: 999px;
  border: none;
  background: #353b54;
  color: #d7deee;
  font-size: 12px;
  cursor: pointer;
}
.bb-vb-mini-btn:hover { background: #414865; color: #fff; }
.bb-vb-mini-btn.on { background: rgba(245,166,35,0.18); color: #f5a623; }

/* Floating centered bottom capsule bar (EXACT BuBei screenshot layout!) */
.bb-vb-capsule-anchor {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 24px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  pointer-events: none;
  z-index: 65;
}
.bb-vb-capsule-anchor.hidden { display: none !important; }
.bb-vb-listen-banner {
  pointer-events: auto;
  display: inline-flex;
  align-items: center;
  gap: 10px;
  padding: 6px 14px;
  border-radius: 999px;
  background: rgba(245, 166, 35, 0.16);
  border: 1px solid rgba(245, 166, 35, 0.35);
  color: #f5a623;
  font-size: 12.5px;
  font-weight: 500;
  backdrop-filter: blur(12px);
}
.bb-vb-listen-banner.hidden { display: none; }
.bb-vb-capsule {
  pointer-events: auto;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 18px;
  border-radius: 999px;
  background: #292e42;
  border: 1px solid rgba(255,255,255,0.09);
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.42);
}
.bb-vb-cap-btn {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 3px;
  min-width: 62px;
  padding: 4px 8px;
  border-radius: 12px;
  border: none;
  background: transparent;
  color: #d7deee;
  font-size: 11px;
  font-weight: 500;
  cursor: pointer;
  transition: background 0.15s ease, color 0.15s ease;
}
.bb-vb-cap-btn svg { color: #f5a623; }
.bb-vb-cap-btn:hover { background: rgba(255,255,255,0.06); color: #fff; }
.bb-vb-cap-btn.active { background: rgba(245,166,35,0.16); color: #f5a623; }

/* ---- Upgrade 2: Built-In Open-Source Wordbook Store (词书库) ---- */
.bb-store-search {
  width: 100%;
  box-sizing: border-box;
  padding: 11px 14px;
  border-radius: 12px;
  border: 1px solid rgba(255,255,255,0.08);
  background: #1a1d28;
  color: #f1f5f9;
  font-size: 14px;
  outline: none;
  margin-bottom: 12px;
}
.bb-store-search:focus { border-color: rgba(245,166,35,0.45); }
.bb-store-cats {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 16px;
}
.bb-store-cat-btn {
  padding: 6px 14px;
  border-radius: 999px;
  border: none;
  background: #292e42;
  color: #9aa3b8;
  font-size: 12.5px;
  font-weight: 500;
  cursor: pointer;
  transition: background 0.15s ease, color 0.15s ease;
}
.bb-store-cat-btn:hover { background: #343a52; color: #f1f5f9; }
.bb-store-cat-btn.active { background: #f5a623; color: #191d28; font-weight: 600; }

.bb-my-decks-strip {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 18px;
}
.bb-my-deck-chip {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 7px 12px;
  border-radius: 10px;
  background: #292e42;
  color: #d7deee;
  font-size: 12.5px;
  cursor: pointer;
  border: 1px solid transparent;
}
.bb-my-deck-chip.active {
  border-color: rgba(245,166,35,0.55);
  background: rgba(245,166,35,0.12);
  color: #f5a623;
  font-weight: 600;
}
.bb-my-deck-del {
  border: none;
  background: transparent;
  color: #7d869e;
  cursor: pointer;
  font-size: 14px;
  line-height: 1;
  padding: 0 2px;
}
.bb-my-deck-del:hover { color: #f87171; }

.bb-store-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}
@media (max-width: 680px) {
  .bb-store-grid { grid-template-columns: 1fr; }
}
.bb-store-card {
  display: flex;
  align-items: center;
  gap: 13px;
  padding: 14px;
  border-radius: 14px;
  background: #292e42;
  transition: background 0.15s ease;
}
.bb-store-card:hover { background: #30364d; }
.bb-store-cover {
  width: 48px;
  height: 62px;
  border-radius: 8px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 7px 6px;
  box-sizing: border-box;
  color: #fff;
}
.bb-store-cover-tag {
  font-size: 9px;
  font-weight: 700;
  letter-spacing: 0.5px;
  opacity: 0.78;
  text-transform: uppercase;
}
.bb-store-cover-short {
  font-size: 11px;
  font-weight: 700;
  line-height: 1.15;
  white-space: nowrap;
}
.bb-store-info {
  flex: 1;
  min-width: 0;
}
.bb-store-title {
  font-size: 14.5px;
  font-weight: 600;
  color: #f1f5f9;
  margin-bottom: 3px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.bb-store-sub {
  font-size: 12px;
  color: #8c95ab;
  line-height: 1.4;
  margin-bottom: 6px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.bb-store-meta {
  font-size: 11.5px;
  color: #a6afc4;
}
.bb-store-act {
  flex-shrink: 0;
  padding: 7px 13px;
  border-radius: 999px;
  border: none;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
  background: rgba(245, 166, 35, 0.16);
  color: #f5a623;
  transition: background 0.15s ease;
}
.bb-store-act:hover { background: rgba(245, 166, 35, 0.28); }
.bb-store-act.installed { background: #343a52; color: #d7deee; font-weight: 500; }
.bb-store-act.current { background: rgba(52, 211, 153, 0.14); color: #34d399; cursor: default; }
.bb-store-act.loading { opacity: 0.65; pointer-events: none; }

.bb-vb-empty {
  text-align: center;
  padding: 56px 20px;
  color: #8c95ab;
  font-size: 13.5px;
  line-height: 1.7;
}
"""


STANDALONE_BODY_AND_JS = r"""
<div class="bb-mac-drag-strip"></div>
<div id="bubei-home" data-fs="md">
  <!-- Background Crossfade Layers -->
  <img id="bb-wp-a" class="bb-wp-layer active" src="lumina://app/wallpapers/cur_pastel_sky.jpg" alt="" crossorigin="anonymous" draggable="false">
  <img id="bb-wp-b" class="bb-wp-layer inactive" src="lumina://app/wallpapers/cur_pastel_sky.jpg" alt="" crossorigin="anonymous" draggable="false">
  <div class="bb-vignette"></div>

  <div class="bb-home-fg">
  <!-- Minimal Top Bar: Subtle Avatar -->
  <div class="bb-top-bar">
    <button class="bb-avatar-btn" onclick="bbOpenPanel('profile')" title="个人中心与学习统计">
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">
        <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/>
        <circle cx="12" cy="7" r="4"/>
      </svg>
      <span id="bb-ava-dot" class="bb-avatar-dot"></span>
    </button>
  </div>

  <!-- Center Stage: Daily Word + Check-in Square -->
  <div class="bb-center-stage" id="bb-home-stage">
    <div class="bb-daily-wrap" onclick="bbSpeakDaily()" title="点击听真人发音与释义">
      <div class="bb-daily-word" id="bb-daily-word">Serpentine</div>
      <div class="bb-daily-gloss" id="bb-daily-gloss">蜿蜒曲折的</div>
    </div>
    <button id="bb-center-checkin" class="bb-center-checkin" onclick="bbCheckin()" title="点击完成今日签到打卡">
      <div class="bb-ci-icon-ring">
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
          <rect x="3" y="4" width="18" height="18" rx="3"/>
          <line x1="16" y1="2" x2="16" y2="6"/>
          <line x1="8" y1="2" x2="8" y2="6"/>
          <path d="M9 14l2 2 4-4"/>
        </svg>
      </div>
      <div class="bb-ci-sq-title">今日签到</div>
      <div class="bb-ci-sq-sub" id="bb-ci-sq-sub">已连续 0 天</div>
    </button>
  </div>

  <!-- Bottom Area: Blank-Start CTA or Learn/Review + 3 Fixed Minimal Edge Icons -->
  <div class="bb-bottom-area">
    <div id="bb-blank-cta" class="bb-blank-cta-wrap hidden">
      <button class="bb-blank-cta-btn" onclick="bbOpenPanel('store')">
        <span>选择一本词书开始学习</span>
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>
      </button>
      <div class="bb-blank-cta-sub">内置 14 本开源真题词书 · 也支持拍照 / PDF / Word 智能导入</div>
    </div>

    <div id="bb-home-actions" class="bb-action-grid">
      <button class="bb-action-card" onclick="bbStartStudy('learn')" title="开始学习本轮新词 (L)">
        <div class="bb-action-head">
          <span class="bb-action-title">Learn</span>
          <span class="bb-kbd">L</span>
        </div>
        <div class="bb-action-count" id="bb-home-new-cnt">0</div>
        <div id="bb-learn-eta" class="bb-action-eta"></div>
      </button>
      <button class="bb-action-card" onclick="bbStartStudy('review')" title="开始复习到期词汇 (R)">
        <div class="bb-action-head">
          <span class="bb-action-title">Review</span>
          <span class="bb-kbd">R</span>
        </div>
        <div class="bb-action-count" id="bb-home-rev-cnt">0</div>
        <div id="bb-rev-eta" class="bb-action-eta"></div>
      </button>
    </div>

    <div class="bb-bottom-icons">
      <button class="bb-bottom-icon" onclick="bbOpenPanel('profile')" title="个人中心与学习统计">
        <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">
          <path d="M22 10v6M2 10l10-5 10 5-10 5z"/>
          <path d="M6 12v5c3 3 9 3 12 0v-5"/>
        </svg>
      </button>
      <button class="bb-bottom-icon" onclick="bbOpenBooksEntry()" title="单词本 · 词书库 · 导入">
        <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">
          <rect x="4" y="6" width="16" height="14" rx="2.5"/>
          <path d="M8 6V4.5A1.5 1.5 0 0 1 9.5 3h5A1.5 1.5 0 0 1 16 4.5V6"/>
          <line x1="9" y1="12" x2="15" y2="12"/>
        </svg>
      </button>
      <button class="bb-bottom-icon" onclick="bbOpenPanel('prefs')" title="实景壁纸与学习偏好">
        <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">
          <rect x="3" y="4" width="18" height="16" rx="2.5"/>
          <circle cx="8.5" cy="9.5" r="1.4"/>
          <polyline points="21 15 16 10 6 20"/>
        </svg>
      </button>
    </div>
  </div>
  </div>

  <!-- Pull-Down Minimal Search Overlay -->
  <div id="bb-search-drawer" class="bb-search-drawer hidden">
    <div class="bb-sd-top">
      <div class="bb-sd-input-box">
        <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="rgba(236,238,241,0.44)" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">
          <circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>
        </svg>
        <input id="bb-sd-input" class="bb-sd-input" type="text" placeholder="输入要查询的英文或中文" autocomplete="off" spellcheck="false">
        <button id="bb-sd-clear" class="bb-sd-clear hidden" onclick="bbClearSearchInput()" title="清空">×</button>
      </div>
      <button class="bb-sd-cancel" onclick="bbCloseSearch()">取消</button>
    </div>
    <div id="bb-sd-body" class="bb-sd-body"></div>
    <div id="bb-sd-detail-scrim" class="bb-sdd-close-scrim hidden"></div>
    <button id="bb-sd-detail-close" class="bb-sdd-close hidden" onclick="bbCloseSearchDetail()" title="返回搜索列表 (Esc)">×</button>
  </div>

  <!-- Immersive Full-Screen Study Overlay -->
  __STUDY_OVERLAY_HTML__

  <div id="bb-toast"></div>

  <!-- Dedicated Slide-Up Drawer -->
  <div id="bb-panel" class="bb-panel hidden">
    <div class="bb-panel-header">
      <button class="bb-panel-close" onclick="bbClosePanel()" title="返回首页 (Esc)">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
          <polyline points="15 18 9 12 15 6"/>
        </svg>
      </button>

      <div id="bb-panel-title" class="bb-panel-title hidden">个人中心</div>
      <div id="bb-books-seg" class="bb-segmented hidden">
        <span class="bb-seg-thumb"></span>
        <button id="bb-tab-library" class="bb-seg-btn active" onclick="bbSwitchTab('library')">单词本</button>
        <button id="bb-tab-store" class="bb-seg-btn" onclick="bbSwitchTab('store')">词书库</button>
        <button id="bb-tab-ai" class="bb-seg-btn" onclick="bbSwitchTab('ai')">导入词书</button>
      </div>

      <div style="width:34px;"></div>
    </div>

    <div class="bb-panel-body">
      <!-- TAB 1: 个人中心 (No AnkiWeb login! Clean Local Data Backup + Active Plan + Real Duration Stats + Check-in) -->
      <div id="bb-pane-profile" class="bb-pane">
        <div class="bb-sec-row">
          <div class="bb-sec-title">多设备云同步与本地数据</div>
        </div>
        <div class="bb-profile-card" style="flex-wrap:wrap;gap:14px;">
          <div class="bb-profile-left">
            <div class="bb-profile-ava" style="background:#343b52;color:#f5a623;">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">
                <path d="M18 10h-1.26A8 8 0 1 0 9 20h9a5 5 0 0 0 0-10z"/>
              </svg>
            </div>
            <div>
              <div class="bb-profile-name">
                <span id="bb-sync-title">云盘自动同步</span>
                <span id="bb-sync-badge" class="bb-sync-badge">iCloud Drive 已开启</span>
              </div>
              <div id="bb-sync-sub" class="bb-profile-sub">无需注册账号 · Mac mini 与 MacBook 同账号云盘自动同步词书与复习进度</div>
            </div>
          </div>
          <div class="bb-backup-actions">
            <button class="bb-flat-pill-btn amber" onclick="pycmd('bubei:sync_now')">立即同步</button>
            <button class="bb-flat-pill-btn" onclick="pycmd('bubei:pick_sync_dir')">更换目录</button>
            <button class="bb-flat-pill-btn" onclick="pycmd('bubei:export_backup')">导出备份</button>
            <button class="bb-flat-pill-btn" onclick="pycmd('bubei:import_backup')">恢复备份</button>
          </div>
        </div>

        <div class="bb-sec-row">
          <div class="bb-sec-title">计划</div>
          <button class="bb-amber-pill" onclick="bbOpenPanel('store')">换本词书</button>
        </div>

        <div id="bb-plan-container" class="bb-plan-card"></div>

        <div class="bb-sec-row">
          <div class="bb-sec-title">统计</div>
        </div>

        <div class="bb-card">
          <div class="bb-card-head">
            <span class="bb-card-head-title">概览</span>
          </div>
          <div class="bb-stats-grid">
            <div>
              <div class="bb-stat-label">
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="#e5a93c" stroke-width="2.2" stroke-linecap="round"><line x1="4" y1="6" x2="20" y2="6"/><line x1="4" y1="12" x2="15" y2="12"/><line x1="4" y1="18" x2="11" y2="18"/></svg>
                <span>今日学习&amp;复习</span>
              </div>
              <div class="bb-stat-val"><span id="bb-st-today-words">0</span><span>词</span></div>
            </div>
            <div>
              <div class="bb-stat-label">
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="#c86b85" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 17 9 11 13 15 21 7"/></svg>
                <span>累计学习</span>
              </div>
              <div class="bb-stat-val"><span id="bb-st-total-words">0</span><span>词</span></div>
            </div>
            <div>
              <div class="bb-stat-label">
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="#dfb24b" stroke-width="2.1" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><polyline points="12 7 12 12 15.5 14"/></svg>
                <span>今日时长</span>
              </div>
              <div class="bb-stat-val"><span id="bb-st-today-mins">0</span><span>分钟</span></div>
            </div>
            <div>
              <div class="bb-stat-label">
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="#cf6d6d" stroke-width="2.1" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><polyline points="12 7 12 12 15.5 14"/></svg>
                <span>累计时长</span>
              </div>
              <div class="bb-stat-val"><span id="bb-st-total-mins">0</span><span>分钟</span></div>
            </div>
          </div>
        </div>

        <div class="bb-cal-card">
          <div class="bb-card-head" style="margin-bottom:14px;">
            <span class="bb-card-head-title">签到日历</span>
            <span id="bb-cal-streak" class="bb-cal-streak">连续签到 0 天</span>
          </div>
          <div id="bb-cal-row" class="bb-cal-row"></div>
        </div>
        <div id="bb-app-ver-profile" style="text-align:center;margin-top:16px;font-size:11.5px;color:#6c748a;">当前版本：Lumina v1.2.5 (Build 112)</div>
      </div>

      <!-- TAB 2: 单词本 / 生词本 (EXACT BuBei Screenshot Structure!) -->
      <div id="bb-pane-library" class="bb-pane hidden">
        <div class="bb-vb-wrap">
          <div class="bb-vb-head-tools">
            <div class="bb-vb-head-left">
              <span id="bb-vb-deck-name" class="bb-vb-deck-label">生词本</span>
              <span id="bb-vb-star-badge" class="bb-vb-star-badge hidden">仅收藏 ★</span>
            </div>
            <div class="bb-vb-icon-group">
              <button id="bb-vb-btn-search" class="bb-vb-icon-btn" onclick="bbVbToggleSearch()" title="搜索单词">
                <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
              </button>
              <button id="bb-vb-btn-eye" class="bb-vb-icon-btn" onclick="bbVbToggleMeanings()" title="显示 / 隐藏全部中文释义">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
              </button>
              <button id="bb-vb-btn-more" class="bb-vb-icon-btn" onclick="bbVbToggleMoreMenu(event)" title="更多筛选">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><circle cx="5" cy="12" r="1.7"/><circle cx="12" cy="12" r="1.7"/><circle cx="19" cy="12" r="1.7"/></svg>
              </button>
              <div id="bb-vb-more-pop" class="bb-vb-pop hidden">
                <button id="bb-vb-more-star" class="bb-vb-pop-item" onclick="bbVbToggleStarOnly()">
                  <span>仅看收藏生词 ★</span><span id="bb-vb-more-star-chk"></span>
                </button>
                <button class="bb-vb-pop-item" onclick="bbOpenPanel('store')">
                  <span>前往词书库选书 ›</span><span></span>
                </button>
              </div>
            </div>
          </div>

          <div id="bb-vb-search-bar" class="bb-vb-search-bar hidden">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#7d869e" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
            <input id="bb-search" type="text" placeholder="搜索当前单词本中的英文或中文释义..." oninput="bbRenderVocab()">
            <button style="border:none;background:transparent;color:#7d869e;cursor:pointer;font-size:15px;" onclick="bbVbClearSearch()">×</button>
          </div>

          <div id="bb-vb-seg" class="bb-vb-seg">
            <span class="bb-seg-thumb"></span>
            <button class="bb-seg-btn active" data-f="all" onclick="bbSetFilter('all')">全部</button>
            <button class="bb-seg-btn" data-f="new" onclick="bbSetFilter('new')">未学习</button>
            <button class="bb-seg-btn" data-f="learning" onclick="bbSetFilter('learning')">复习中</button>
            <button class="bb-seg-btn" data-f="review_done" onclick="bbSetFilter('review_done')">复习完成</button>
            <button class="bb-seg-btn" data-f="mastered" onclick="bbSetFilter('mastered')">已标熟</button>
          </div>

          <div class="bb-vb-meta-row">
            <div class="bb-vb-count-wrap">
              <span class="bb-vb-amber-tick"></span>
              <span id="bb-vb-count" class="bb-vb-count-txt">0词</span>
            </div>
            <button id="bb-vb-date-btn" class="bb-vb-date-pill" onclick="bbVbToggleDateMenu(event)">按日期筛选</button>
            <div id="bb-vb-date-pop" class="bb-vb-pop hidden"></div>
          </div>

          <div id="bb-vocab-list"></div>
        </div>
      </div>

      <!-- TAB 3: 词书库 (14 Built-in Open-Source Wordbooks!) -->
      <div id="bb-pane-store" class="bb-pane hidden">
        <div id="bb-my-decks-sec" class="hidden">
          <div class="bb-sec-row" style="margin-bottom:8px;">
            <div class="bb-sec-title">已加入的词书</div>
          </div>
          <div id="bb-my-decks-strip" class="bb-my-decks-strip"></div>
        </div>

        <input id="bb-store-search" class="bb-store-search" type="text" placeholder="搜索内置开源词书（雅思、托福、SAT、GRE、四六级、考研、专四、高中...）" oninput="bbRenderStore()">
        <div id="bb-store-cats" class="bb-store-cats">
          <button class="bb-store-cat-btn active" data-cat="全部" onclick="bbSetStoreCat('全部')">全部</button>
          <button class="bb-store-cat-btn" data-cat="出国留学" onclick="bbSetStoreCat('出国留学')">出国留学</button>
          <button class="bb-store-cat-btn" data-cat="大学考试" onclick="bbSetStoreCat('大学考试')">大学考试</button>
          <button class="bb-store-cat-btn" data-cat="专业英语" onclick="bbSetStoreCat('专业英语')">专业英语</button>
          <button class="bb-store-cat-btn" data-cat="中学" onclick="bbSetStoreCat('中学')">中学</button>
        </div>
        <div id="bb-store-grid" class="bb-store-grid"></div>
      </div>

      <!-- TAB 4: 词表导入 (Drag-and-drop TXT/CSV/JSON + Paste + One-Click AI Prompt) -->
      <div id="bb-pane-ai" class="bb-pane hidden">
        <div class="bb-sec-row">
          <div class="bb-sec-title">自定义词表导入</div>
        </div>
        <div class="bb-card">
          <div id="bb-drop-zone" class="bb-drop-zone" onclick="pycmd('bubei:ai_pick_file')">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#8c93a6" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
              <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
              <polyline points="17 8 12 3 7 8"/>
              <line x1="12" y1="3" x2="12" y2="15"/>
            </svg>
            <div class="bb-drop-title">将整理好的 .txt / .csv / .json 文件拖入此处，或点击选择</div>
            <div class="bb-drop-sub">自动拆分清洗异常符号与同义等号，并由权威词典免费补全音标、例句与搭配</div>
            <div id="bb-picked-chip" class="bb-file-chip hidden"></div>
          </div>

          <textarea id="bb-ai-paste" class="bb-textarea" placeholder="或直接把 AI 整理好的词表文本粘贴到这里（每行一个单词，或 英文[Tab]中文释义）..."></textarea>

          <div style="margin-top:14px;display:flex;gap:10px;align-items:center;">
            <input id="bb-new-deck-name" class="bb-text-input" type="text" placeholder="新词书名称（如：雅思阅读高频词 Unit 2）" style="flex:1;">
            <button id="bb-ai-extract-btn" class="bb-primary-amber-btn" style="width:auto;padding:9px 20px !important;" onclick="bbRunAiExtract()">解析并预览词表</button>
          </div>
          <div id="bb-ai-status" style="margin-top:10px;font-size:12.5px;color:#b8c0d4;"></div>

          <div id="bb-ai-preview-wrap" class="hidden" style="margin-top:14px;">
            <div class="bb-sec-row" style="margin-bottom:6px;">
              <span id="bb-ai-count" class="bb-sec-title">词表预览</span>
              <button class="bb-primary-amber-btn" style="width:auto;padding:8px 20px !important;font-size:13px !important;" onclick="bbConfirmAiImport()">一键导入为词书</button>
            </div>
            <div id="bb-ai-preview-list" class="bb-preview-list"></div>
          </div>

          <div class="bb-prompt-card">
            <div class="bb-prompt-head">
              <div class="bb-prompt-title">图片 / PDF / 笔记如何导入？用你自己的 AI 一步整理</div>
              <button class="bb-copy-prompt-btn" onclick="bbCopyImportPrompt()">一键复制提示词</button>
            </div>
            <div class="bb-prompt-steps">
              1. 先把你要背的图片、截图、PDF、Word 或笔记发给你常用的 AI（DeepSeek / ChatGPT / Gemini / 豆包等），同时发送下方这句话；<br>
              2. 把 AI 整理好的 <strong>.txt / .csv</strong> 文件直接拖入上方区域（或复制文本粘贴到输入框），即可自动补全音标与例句并生成词书。
            </div>
            <div id="bb-ai-prompt-box" class="bb-prompt-box">请帮我从我发送的图片/文件中提取所有需要背诵的英文单词，严格按以下规则整理并生成一个可直接下载的 UTF-8 编码 .txt 文件（如无法生成文件，则放进代码块供我复制）：
1. 每行只放一个词条，格式为：单词[Tab]词性. 中文释义（如无中文释义可只写英文单词）。
2. 严禁把同义词或近义词合并在同一行（例如绝对不要出现 "innovative = original" 或 "big / large"），必须拆分成独立的两行单词。
3. 去掉所有序号、音标、中文标题、页码、注释和多余符号，仅保留规范拼写的英文单词或常见固定短语，并自动去重。
4. 不要输出额外解释，直接给出干净的词表文件或纯文本。</div>
          </div>
        </div>
      </div>

      <!-- TAB 5: 壁纸与学习偏好 (No Anki Toolbar toggle!) -->
      <div id="bb-pane-prefs" class="bb-pane hidden">
        <div class="bb-sec-row">
          <div id="bb-wp-title" class="bb-sec-title">精选实景壁纸（33 张实景图库 · 自适应不拉伸）</div>
          <span id="bb-wp-refresh" class="bb-wp-refresh-arrow" onclick="bbRefreshWallpapers()" title="随机换一批壁纸">
            <span id="bb-wp-cd" class="bb-wp-cd hidden"></span>
            <svg class="bb-wp-arrow-svg" width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M21 12a9 9 0 1 1-2.64-6.36"/>
              <polyline points="21 3 21 9 15 9"/>
            </svg>
          </span>
        </div>
        <div id="bb-wp-grid" class="bb-wp-grid"></div>

        <div class="bb-sec-row" style="margin-top:24px;">
          <div class="bb-sec-title">学习偏好与发音</div>
        </div>
        <div class="bb-card bb-menu-card">
          <div class="bb-menu-row" style="cursor:default;">
            <div>
              <div>页面字体大小</div>
              <div class="bb-menu-hint">全局实时调节学习页、释义与查词字号</div>
            </div>
            <div id="bb-fontsize-seg" class="bb-segmented compact" style="flex-shrink:0;">
              <span class="bb-seg-thumb"></span>
              <button class="bb-seg-btn" data-val="sm" onclick="bbSetFontSize('sm')">紧凑</button>
              <button class="bb-seg-btn active" data-val="md" onclick="bbSetFontSize('md')">标准</button>
              <button class="bb-seg-btn" data-val="lg" onclick="bbSetFontSize('lg')">偏大</button>
            </div>
          </div>

          <div class="bb-menu-row" style="cursor:default;">
            <div>
              <div>每轮复习词汇</div>
              <div class="bb-menu-hint">控制每轮复习及小结拆分的词数（每日新学量可在左下角个人中心自定义）</div>
            </div>
            <div id="bb-round-seg" class="bb-segmented compact" style="flex-shrink:0;">
              <span class="bb-seg-thumb"></span>
              <button class="bb-seg-btn" data-val="10" onclick="bbSetRoundSize(10)">10 词</button>
              <button class="bb-seg-btn active" data-val="15" onclick="bbSetRoundSize(15)">15 词</button>
              <button class="bb-seg-btn" data-val="20" onclick="bbSetRoundSize(20)">20 词</button>
            </div>
          </div>

          <label class="bb-menu-row">
            <div>
              <div>复习一轮后提供拼写入口</div>
              <div class="bb-menu-hint">关闭后，每轮复习结束不再展示「开始拼写」按钮，可直接继续复习</div>
            </div>
            <span class="bb-switch">
              <input id="bb-post-spell-chk" type="checkbox" checked onchange="pycmd('bubei:toggle_post_review_spelling:' + (this.checked ? '1' : '0'))">
              <span class="bb-slider"></span>
            </span>
          </label>

          <div class="bb-menu-row" style="cursor:default;">
            <div>
              <div>发音口音</div>
              <div class="bb-menu-hint">单词采用真人词典录音，例句采用微软自然神经人声</div>
            </div>
            <div id="bb-accent-seg" class="bb-segmented compact" style="flex-shrink:0;">
              <span class="bb-seg-thumb"></span>
              <button class="bb-seg-btn" data-val="uk" onclick="bbSetAccent('uk')">英音</button>
              <button class="bb-seg-btn active" data-val="us" onclick="bbSetAccent('us')">美音</button>
            </div>
          </div>

          <label class="bb-menu-row">
            <div>
              <div>出词时自动朗读</div>
              <div class="bb-menu-hint">出词页与进入详情页时自动播放真人单词发音，也可随时点击单词或按 V 重听</div>
            </div>
            <span class="bb-switch">
              <input id="bb-auto-audio-chk" type="checkbox" checked onchange="pycmd('bubei:toggle_auto_audio:' + (this.checked ? '1' : '0'))">
              <span class="bb-slider"></span>
            </span>
          </label>

          <label class="bb-menu-row">
            <div>
              <div>进入详情页自动朗读例句</div>
              <div class="bb-menu-hint">单词发音结束后自动衔接播放地道例句语音；关闭后仅按 S 或点例句按钮时播放</div>
            </div>
            <span class="bb-switch">
              <input id="bb-auto-ex-chk" type="checkbox" checked onchange="pycmd('bubei:toggle_auto_example_audio:' + (this.checked ? '1' : '0'))">
              <span class="bb-slider"></span>
            </span>
          </label>

          <div class="bb-menu-row" style="cursor:default;">
            <div>
              <div>遗忘曲线算法</div>
              <div class="bb-menu-hint">已内置新一代开源 FSRS-5 记忆算法 + 当日 3 小时巩固复习节点</div>
            </div>
            <span class="bb-fsrs-badge">✓ FSRS-5 已开启</span>
          </div>

          <div class="bb-menu-row" style="cursor:default;">
            <div>
              <div>应用版本</div>
              <div class="bb-menu-hint">用于核对两台 Mac 上的 Lumina 是否保持同一版本</div>
            </div>
            <span id="bb-app-ver-prefs" style="font-size:12.5px;font-weight:600;color:#9aa3b8;">v1.2.5 (Build 112)</span>
          </div>
        </div>
      </div>
    </div>
  </div>

  <!-- Floating Bottom Capsule Bar for 单词本 (沉浸刷词 | 随身听 | 听写 | 导出) -->
  <div id="bb-vb-capsule-anchor" class="bb-vb-capsule-anchor hidden">
    <div id="bb-vb-listen-banner" class="bb-vb-listen-banner hidden">
      <span id="bb-vb-listen-txt">随身听播放中...</span>
      <button style="border:none;background:transparent;color:#f5a623;font-weight:700;cursor:pointer;" onclick="bbVbStopListen()">停止</button>
    </div>
    <div class="bb-vb-capsule">
      <button class="bb-vb-cap-btn" onclick="bbVbLaunchStudy()" title="对当前列表单词开始沉浸刷词">
        <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="3" width="16" height="18" rx="3"/><line x1="8" y1="8" x2="16" y2="8"/><line x1="8" y1="12" x2="16" y2="12"/><line x1="8" y1="16" x2="12" y2="16"/></svg>
        <span>沉浸刷词</span>
      </button>
      <button id="bb-vb-cap-listen" class="bb-vb-cap-btn" onclick="bbVbToggleListen()" title="循环依次朗读当前列表单词">
        <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M3 18v-6a9 9 0 0 1 18 0v6"/><path d="M21 19a2 2 0 0 1-2 2h-1a2 2 0 0 1-2-2v-3a2 2 0 0 1 2-2h3z"/><path d="M3 19a2 2 0 0 0 2 2h1a2 2 0 0 0 2-2v-3a2 2 0 0 0-2-2H3z"/></svg>
        <span>随身听</span>
      </button>
      <button class="bb-vb-cap-btn" onclick="bbVbLaunchSpelling()" title="对当前列表单词进行听写拼写练习">
        <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h9"/><path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/></svg>
        <span>听写</span>
      </button>
      <button class="bb-vb-cap-btn" onclick="bbVbExport()" title="导出当前筛选的单词表为文本文件">
        <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
        <span>导出</span>
      </button>
    </div>
  </div>
</div>

__STUDY_OVERLAY_JS__

<script>
(function() {
  // Native WKWebView bridge
  window.pycmd = function(msg) {
    if (window.webkit && window.webkit.messageHandlers && window.webkit.messageHandlers.lumina) {
      window.webkit.messageHandlers.lumina.postMessage(String(msg));
    }
  };

  document.addEventListener('dragstart', e => e.preventDefault());

  let APP = {
    deck: { has_deck: false, did: 0, name: '', new_count: 0, due_review: 0, total_cards: 0, learned_cards: 0, unseen_cards: 0, mastered_cards: 0, learning_cards: 0, per_day: 25, days_left: 0, all_decks: [] },
    stats: { today_words: 0, total_words: 0, today_mins: 0, total_mins: 0, checked_in_today: false, streak: 0, week_days: [] },
    state: { accent: 'us', font_size: 'md', round_size: 15, auto_audio: true, auto_example_audio: true, post_review_spelling: true },
    displayed_wallpapers: [],
    wp_cooldown: 0,
    wp_pool_size: 100,
    daily_word: { word: 'Serpentine', cn: '蜿蜒曲折的' },
    catalog: [],
    vocab: []
  };

  const FALLBACK_WP_URL = 'lumina://app/wallpapers/cur_pastel_sky.jpg';
  let CUR_ACCENT = 'us';
  let CUR_FONT_SIZE = 'md';
  let ACTIVE_WP_ID = 'cur_pastel_sky';
  let activeWpLayer = 'a';
  let lastWpGridSig = '';
  let bootedPrefs = false;
  let wpCooldownLeft = 0;
  let wpCooldownTimer = null;
  let wpRefreshing = false;
  let wpRefreshStartTs = 0;
  let SEARCH_HIST = [];
  let pickedFilePath = '';
  let extractedItems = [];

  // 单词本 state
  let vbFilter = 'all';
  let vbDateFilter = 'all';
  let vbStarOnly = false;
  let vbShowAllMeanings = false;
  let vbExpandedCid = null;
  let vbListening = false;
  let vbListenTimer = null;
  let vbListenIdx = 0;
  let vbListenItems = [];

  // 词书库 state
  let storeCat = '全部';
  let installingBookId = '';

  // Active panel tab
  let currentPanelTab = '';

  function esc(s) {
    return String(s || '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
  }
  function fmtBold(s) {
    return esc(s).replace(/\*\*(.+?)\*\*/g, '<b>$1</b>');
  }

  window.bbToast = function(msg) {
    const el = document.getElementById('bb-toast');
    if (!el) return;
    el.textContent = msg;
    el.classList.add('show');
    clearTimeout(window._bbToastTimer);
    window._bbToastTimer = setTimeout(() => el.classList.remove('show'), 2400);
  };

  window.bbSyncSegThumb = function(segEl, instant) {
    if (!segEl) return;
    const thumb = segEl.querySelector('.bb-seg-thumb');
    const active = segEl.querySelector('.bb-seg-btn.active');
    if (!thumb || !active) return;
    if (instant) thumb.classList.add('no-anim');
    thumb.style.width = active.offsetWidth + 'px';
    thumb.style.transform = 'translateX(' + active.offsetLeft + 'px)';
    if (instant) {
      void thumb.offsetWidth;
      thumb.classList.remove('no-anim');
    }
  };

  // ---- Hydrate Entire SPA from Native Swift SQLite Snapshot ----
  window._bbHydrate = function(data) {
    if (!data) return;
    APP = data;
    const verTxt = `v${data.app_version || '1.2.5'} (Build ${data.app_build || '112'})`;
    const vp1 = document.getElementById('bb-app-ver-prefs');
    const vp2 = document.getElementById('bb-app-ver-profile');
    if (vp1) vp1.textContent = verTxt;
    if (vp2) vp2.textContent = `当前版本：Lumina ${verTxt}`;
    const st = data.state || {};
    CUR_ACCENT = st.accent === 'uk' ? 'uk' : 'us';
    CUR_FONT_SIZE = ['sm','md','lg'].includes(st.font_size) ? st.font_size : 'md';
    SEARCH_HIST = Array.isArray(st.search_history) ? st.search_history : [];

    const root = document.getElementById('bubei-home');
    if (root) root.dataset.fs = CUR_FONT_SIZE;

    // Wallpaper
    if (data.current_wallpaper && data.current_wallpaper.url) {
      const targetUrl = data.current_wallpaper.url;
      if (ACTIVE_WP_ID !== data.current_wallpaper.id) {
        ACTIVE_WP_ID = data.current_wallpaper.id;
        const a = document.getElementById('bb-wp-a');
        const b = document.getElementById('bb-wp-b');
        const curImg = activeWpLayer === 'a' ? a : b;
        if (curImg && curImg.src !== targetUrl) curImg.src = targetUrl;
      }
      if (window._bbSetStudyBackdrop) {
        window._bbSetStudyBackdrop(targetUrl, data.current_wallpaper.blur_url || '', !!data.current_wallpaper.is_light);
      } else {
        const studyBg = document.getElementById('bbs-bg-img');
        if (studyBg) {
          studyBg.src = targetUrl;
          if (window._bbSyncStudyTone) window._bbSyncStudyTone();
        }
      }
    }

    // Daily Word & Check-in
    const dw = data.daily_word || { word: 'Serpentine', cn: '蜿蜒曲折的' };
    const dwEl = document.getElementById('bb-daily-word');
    const dgEl = document.getElementById('bb-daily-gloss');
    if (dwEl) dwEl.textContent = dw.word;
    if (dgEl) dgEl.textContent = dw.cn;

    const ciBtn = document.getElementById('bb-center-checkin');
    const avaDot = document.getElementById('bb-ava-dot');
    const checked = !!(data.stats && data.stats.checked_in_today);
    if (ciBtn) ciBtn.classList.toggle('hidden', checked);
    if (avaDot) avaDot.classList.toggle('hidden', checked);
    const ciSub = document.getElementById('bb-ci-sq-sub');
    if (ciSub) ciSub.textContent = `已连续 ${(data.stats && data.stats.streak) || 0} 天`;

    // Home Learn / Review or Blank-Start CTA
    const deck = data.deck || {};
    const hasDeck = !!deck.has_deck;
    const blankEl = document.getElementById('bb-blank-cta');
    const actEl = document.getElementById('bb-home-actions');
    if (blankEl) blankEl.classList.toggle('hidden', hasDeck);
    if (actEl) actEl.classList.toggle('hidden', !hasDeck);
    const nEl = document.getElementById('bb-home-new-cnt');
    const rEl = document.getElementById('bb-home-rev-cnt');
    const lEtaEl = document.getElementById('bb-learn-eta');
    const etaEl = document.getElementById('bb-rev-eta');
    const newCnt = deck.new_count || 0;
    const unseenCnt = deck.unseen_cards || 0;
    if (nEl) nEl.textContent = String(newCnt);
    if (rEl) rEl.textContent = String(deck.due_review || 0);
    if (lEtaEl) {
      if (newCnt === 0 && unseenCnt > 0) {
        lEtaEl.textContent = '今日已学完 · 点击继续';
      } else if (unseenCnt === 0 && (deck.total_cards || 0) > 0) {
        lEtaEl.textContent = '本词书新词已学完';
      } else {
        lEtaEl.textContent = '';
      }
    }
    if (etaEl) {
      const em = deck.next_review_eta_mins || 0;
      if ((deck.due_review || 0) === 0 && em > 0) {
        const h = Math.floor(em / 60), m = em % 60;
        etaEl.textContent = h > 0 ? `约 ${h}h${m}m 后复习` : `约 ${m} 分钟后复习`;
      } else {
        etaEl.textContent = '';
      }
    }

    // Render Profile Plan & Stats & Cloud Sync
    renderSyncCard(data.sync || {});
    renderProfilePlan();
    renderStats(data.stats || {});

    const panelEl = document.getElementById('bb-panel');
    const panelOpen = !!(panelEl && !panelEl.classList.contains('hidden'));

    // Render Wallpapers & Prefs controls lazily when needed
    const wpList = data.displayed_wallpapers || [];
    const wpSig = ACTIVE_WP_ID + '|' + wpList.map(w => w.id).join(',');
    if (wpSig !== lastWpGridSig) {
      lastWpGridSig = wpSig;
      const wpTitle = document.getElementById('bb-wp-title');
      if (wpTitle) wpTitle.textContent = `精选实景壁纸（${data.wp_pool_size || 100} 张实景图库 · 自适应不拉伸）`;
      renderWallpaperGrid(wpList);
    }
    if (data.wp_cooldown > 0 && !wpCooldownTimer) startWpCooldown(data.wp_cooldown);

    if (!bootedPrefs || (panelOpen && currentPanelTab === 'prefs')) {
      syncPrefControls(st);
      bootedPrefs = true;
    }
    if (panelOpen && currentPanelTab === 'library') bbRenderVocab();
    if (panelOpen && currentPanelTab === 'store') bbRenderStore();
  };

  window._bbOnSyncUpdated = function(syncInfo) {
    APP.sync = syncInfo || {};
    renderSyncCard(APP.sync);
  };

  function formatSyncAgo(ts) {
    if (!ts || ts <= 0) return '等待首次同步';
    const diff = Math.max(0, Math.floor((Date.now() / 1000) - ts));
    if (diff < 60) return '刚刚已同步';
    if (diff < 3600) return Math.floor(diff / 60) + ' 分钟前已同步';
    if (diff < 86400) return Math.floor(diff / 3600) + ' 小时前已同步';
    return Math.floor(diff / 86400) + ' 天前已同步';
  }

  function renderSyncCard(sync) {
    const s = sync || {};
    const badge = document.getElementById('bb-sync-badge');
    const sub = document.getElementById('bb-sync-sub');
    const prov = s.provider || '未设置';
    const enabled = !!s.enabled;
    if (badge) {
      badge.classList.toggle('off', !enabled);
      badge.textContent = enabled ? `${prov} 已开启` : '仅本地存储';
    }
    if (sub) {
      if (enabled && s.display_dir) {
        sub.textContent = `${s.display_dir} · ${formatSyncAgo(s.last_sync_ts)} · 多台 Mac 自动双向合并词书与进度`;
      } else {
        sub.textContent = '数据保存在本机，可点击「更换目录」选择 iCloud Drive 或 Google Drive 实现多 Mac 同步';
      }
    }
  }

  window._bbOnStatsUpdated = function(stats) {
    APP.stats = stats || APP.stats;
    renderStats(APP.stats);
    const checked = !!(APP.stats && APP.stats.checked_in_today);
    if (checked) {
      document.getElementById('bb-center-checkin')?.classList.add('hidden');
      document.getElementById('bb-ava-dot')?.classList.add('hidden');
    }
  };

  window._bbUpdateHomeCounts = function(upd) {
    if (!upd) return;
    if (upd.new_count != null) {
      APP.deck.new_count = upd.new_count;
      const nEl = document.getElementById('bb-home-new-cnt');
      if (nEl) nEl.textContent = String(upd.new_count);
      const lEtaEl = document.getElementById('bb-learn-eta');
      if (lEtaEl) {
        if (upd.new_count === 0 && (APP.deck.unseen_cards || 0) > 0) {
          lEtaEl.textContent = '今日已学完 · 点击继续';
        } else {
          lEtaEl.textContent = '';
        }
      }
    }
    if (upd.due_review != null) {
      APP.deck.due_review = upd.due_review;
      const rEl = document.getElementById('bb-home-rev-cnt');
      if (rEl) rEl.textContent = String(upd.due_review);
    }
  };

  function renderStats(s) {
    const set = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = String(v || 0); };
    set('bb-st-today-words', s.today_words);
    set('bb-st-total-words', s.total_words);
    set('bb-st-today-mins', s.today_mins);
    set('bb-st-total-mins', s.total_mins);
    const stEl = document.getElementById('bb-cal-streak');
    if (stEl) stEl.textContent = `连续签到 ${s.streak || 0} 天`;
    const calEl = document.getElementById('bb-cal-row');
    if (calEl && Array.isArray(s.week_days)) {
      calEl.innerHTML = s.week_days.map(d => {
        const lblCls = d.is_today ? 'bb-cal-label today' : 'bb-cal-label';
        const cls = d.checked ? 'bb-cal-circle checked' : (d.is_today ? 'bb-cal-circle today' : 'bb-cal-circle');
        const txt = d.is_today ? '今' : String(d.day);
        const click = (!d.checked && d.is_today) ? 'onclick="bbCheckin()" title="点击完成今日签到"' : '';
        return `<div class="bb-cal-item">
          <div class="${lblCls}">${esc(d.label)}</div>
          <div class="${cls}" ${click}>${txt}</div>
        </div>`;
      }).join('');
    }
  }

  function renderProfilePlan() {
    const box = document.getElementById('bb-plan-container');
    if (!box) return;
    const d = APP.deck || {};
    if (!d.has_deck) {
      box.innerHTML = `
        <div style="text-align:center;padding:18px 8px;">
          <div style="font-size:15px;font-weight:600;color:#e2e8f0;margin-bottom:6px;">暂未选择学习词书</div>
          <div style="font-size:12.5px;color:#8c95ab;margin-bottom:14px;">从内置 14 本真题词书库中挑选一本，或上传自己的词表即可开始</div>
          <button class="bb-primary-amber-btn" style="width:auto;padding:8px 22px !important;" onclick="bbOpenPanel('store')">前往词书库选书</button>
        </div>`;
      return;
    }
    const total = Math.max(1, d.total_cards || 0);
    const masteredPct = Math.min(100, ((d.mastered_cards || 0) / total) * 100);
    const learningPct = Math.min(100 - masteredPct, ((d.learning_cards || 0) / total) * 100);
    const perDay = d.per_day || 25;
    box.innerHTML = `
      <div class="bb-book-row">
        <div class="bb-book-cover" style="background:${esc(d.color || '#1d5a7a')};">
          <div class="bb-book-cover-tag">${esc(d.tag || 'VOCAB')}</div>
          <div class="bb-book-cover-name">${esc((d.name || '').slice(0, 6))}</div>
        </div>
        <div class="bb-book-info">
          <div class="bb-book-name">${esc(d.name)}</div>
          <div class="bb-book-sub">已标熟 ${d.mastered_cards || 0} · 学习中 ${d.learning_cards || 0} · 未学 ${d.unseen_cards || 0}</div>
        </div>
      </div>
      <div class="bb-progress-track">
        <div class="bb-progress-fill-mastered" style="width:${masteredPct.toFixed(1)}%;"></div>
        <div class="bb-progress-fill-learning" style="width:${learningPct.toFixed(1)}%;"></div>
      </div>
      <div class="bb-progress-meta">
        <span>已学习 ${d.learned_cards || 0}/${d.total_cards || 0}</span>
        <span>剩余 ${d.days_left || 0} 天</span>
      </div>
      <div class="bb-plan-foot">
        <span id="bb-perday-summary" class="bb-plan-foot-txt">每日新学 ${perDay} 词</span>
        <button id="bb-daily-toggle-btn" class="bb-text-link" onclick="bbToggleDailyEditor()">调整</button>
      </div>
      <div id="bb-daily-editor" class="bb-daily-editor hidden">
        <div class="bb-custom-daily-wrap">
          <span style="font-size:13px;color:var(--bb-text-2);">自定义每日新学词数</span>
          <div class="bb-custom-input-group">
            <input id="bb-custom-perday" class="bb-num-input" type="number" min="1" max="999" value="${perDay}">
            <span style="font-size:12.5px;color:var(--bb-text-2);">词/天</span>
            <button class="bb-small-save" onclick="bbApplyCustomPerDay()">保存</button>
          </div>
        </div>
        <div class="bb-preset-row">
          ${[15, 20, 25, 30, 50].map(n => `<button class="bb-preset-btn ${perDay === n ? 'active' : ''}" onclick="bbSetPerDay(${n})">${n} 词</button>`).join('')}
        </div>
      </div>`;
  }

  function syncPrefControls(st) {
    const rs = st.round_size || 15;
    const fs = CUR_FONT_SIZE;
    const acc = CUR_ACCENT;
    const setSeg = (id, val) => {
      const seg = document.getElementById(id);
      if (!seg) return;
      seg.querySelectorAll('.bb-seg-btn').forEach(b => b.classList.toggle('active', String(b.dataset.val) === String(val)));
      bbSyncSegThumb(seg, true);
    };
    setSeg('bb-fontsize-seg', fs);
    setSeg('bb-round-seg', rs);
    setSeg('bb-accent-seg', acc);
    const c1 = document.getElementById('bb-post-spell-chk');
    if (c1) c1.checked = st.post_review_spelling !== false;
    const c2 = document.getElementById('bb-auto-audio-chk');
    if (c2) c2.checked = st.auto_audio !== false;
    const c3 = document.getElementById('bb-auto-ex-chk');
    if (c3) c3.checked = st.auto_example_audio !== false;
  }

  function renderWallpaperGrid(list) {
    const grid = document.getElementById('bb-wp-grid');
    if (!grid || !Array.isArray(list)) return;
    grid.innerHTML = list.map(w => `
      <div class="bb-wp-card ${w.id === ACTIVE_WP_ID ? 'active' : ''}" data-wp="${esc(w.id)}" onclick="bbSelectWallpaper('${esc(w.id)}','${esc(w.url)}','${esc(w.blur_url || '')}',${w.is_light ? 'true' : 'false'})">
        <img src="${esc(w.url)}" alt="${esc(w.title)}" draggable="false" onerror="this.src='${FALLBACK_WP_URL}'">
        <div class="bb-wp-card-cap">
          <div class="bb-wp-card-title">${esc(w.title)}</div>
          <div class="bb-wp-card-sub">${esc(w.subtitle)}</div>
        </div>
      </div>`).join('');
  }

  // ---- Home Interactions ----
  window.bbSpeakDaily = function() {
    const dw = APP.daily_word || { word: 'Serpentine', cn: '' };
    pycmd('bubei:speak:' + encodeURIComponent(dw.word));
    const g = document.getElementById('bb-daily-gloss');
    if (g) {
      g.classList.add('show');
      clearTimeout(window._bbGlossT);
      window._bbGlossT = setTimeout(() => g.classList.remove('show'), 3200);
    }
  };

  window.bbCheckin = function() {
    document.getElementById('bb-center-checkin')?.classList.add('hidden');
    document.getElementById('bb-ava-dot')?.classList.add('hidden');
    pycmd('bubei:checkin');
    bbToast('今日签到成功 ✓');
  };

  window.bbStartStudy = function(mode) {
    if (!APP.deck || !APP.deck.has_deck) {
      bbOpenPanel('store');
      bbToast('请先在词书库选择一本词书');
      return;
    }
    pycmd('bubei:start_round:' + (mode === 'review' ? 'review' : 'learn'));
  };

  // ---- Dedicated Drawer Navigation (Left=个人中心, Mid=单词本|词书库|智能导入, Right=壁纸与偏好) ----
  window.bbOpenBooksEntry = function() {
    if (!APP.deck || !APP.deck.has_deck) {
      bbOpenPanel('store');
    } else {
      bbOpenPanel('library');
    }
  };

  window.bbOpenPanel = function(tab) {
    const panel = document.getElementById('bb-panel');
    if (!panel) return;
    panel.classList.remove('hidden');
    requestAnimationFrame(() => panel.classList.add('open'));
    bbSwitchTab(tab || 'profile');
  };

  window.bbClosePanel = function() {
    bbVbStopListen();
    const panel = document.getElementById('bb-panel');
    if (panel) {
      panel.classList.remove('open');
      setTimeout(() => panel.classList.add('hidden'), 200);
    }
    const cap = document.getElementById('bb-vb-capsule-anchor');
    if (cap) cap.classList.add('hidden');
    currentPanelTab = '';
  };

  window.bbSwitchTab = function(tab) {
    currentPanelTab = tab;
    if (tab !== 'library') bbVbStopListen();

    const isBooks = (tab === 'library' || tab === 'store' || tab === 'ai');
    const titleEl = document.getElementById('bb-panel-title');
    const booksSeg = document.getElementById('bb-books-seg');
    if (titleEl) {
      titleEl.classList.toggle('hidden', isBooks);
      titleEl.textContent = (tab === 'prefs') ? '壁纸与学习偏好' : '个人中心';
    }
    if (booksSeg) {
      booksSeg.classList.toggle('hidden', !isBooks);
      if (isBooks) {
        ['library', 'store', 'ai'].forEach(t => {
          const b = document.getElementById('bb-tab-' + t);
          if (b) b.classList.toggle('active', t === tab);
        });
        requestAnimationFrame(() => bbSyncSegThumb(booksSeg, false));
      }
    }

    ['profile', 'library', 'store', 'ai', 'prefs'].forEach(p => {
      const el = document.getElementById('bb-pane-' + p);
      if (el) el.classList.toggle('hidden', p !== tab);
    });

    const cap = document.getElementById('bb-vb-capsule-anchor');
    if (cap) cap.classList.toggle('hidden', tab !== 'library' || !APP.deck.has_deck);

    if (tab === 'prefs') {
      syncPrefControls(APP.state || {});
      requestAnimationFrame(() => {
        bbSyncSegThumb(document.getElementById('bb-fontsize-seg'), true);
        bbSyncSegThumb(document.getElementById('bb-round-seg'), true);
        bbSyncSegThumb(document.getElementById('bb-accent-seg'), true);
      });
    } else if (tab === 'library') {
      bbRenderVocab();
      requestAnimationFrame(() => bbSyncSegThumb(document.getElementById('bb-vb-seg'), true));
    } else if (tab === 'store') {
      bbRenderStore();
    }
  };

  // ---- Profile Plan Controls ----
  window.bbToggleDailyEditor = function() {
    const ed = document.getElementById('bb-daily-editor');
    const btn = document.getElementById('bb-daily-toggle-btn');
    if (!ed) return;
    const willOpen = ed.classList.contains('hidden');
    ed.classList.toggle('hidden', !willOpen);
    if (btn) btn.textContent = willOpen ? '收起' : '调整';
  };
  window.bbSetPerDay = function(n) {
    pycmd('bubei:set_per_day:' + n);
    bbToast('每日新学已设为 ' + n + ' 词');
  };
  window.bbApplyCustomPerDay = function() {
    const v = parseInt(document.getElementById('bb-custom-perday')?.value || '25', 10);
    if (isNaN(v) || v < 1 || v > 999) { bbToast('请输入 1–999 之间的整数'); return; }
    pycmd('bubei:set_per_day:' + v);
    bbToast('每日新学已设为 ' + v + ' 词');
  };

  // ---- Upgrade 4: Redesigned 单词本 (Date-grouped + 5-segment slider + Hide/Show Meanings + Floating Capsule) ----
  function formatDateGroupKey(ts) {
    const d = new Date((ts || 0) * 1000);
    if (!ts || isNaN(d.getTime())) return { key: 'unknown', label: '词书词汇', sortTs: 0 };
    const now = new Date();
    const startToday = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime();
    const startD = new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime();
    const diffDays = Math.round((startToday - startD) / 86400000);
    const y = d.getFullYear(), m = d.getMonth() + 1, day = d.getDate();
    const key = `${y}-${String(m).padStart(2,'0')}-${String(day).padStart(2,'0')}`;
    let label = '';
    if (diffDays === 0) label = '今天';
    else if (diffDays === 1) label = '昨天';
    else if (y === now.getFullYear()) label = `${m}月${day}日`;
    else label = `${y}年${m}月${day}日`;
    return { key, label, sortTs: startD };
  }

  function getFilteredVocab(ignoreDate) {
    const q = (document.getElementById('bb-search')?.value || '').trim().toLowerCase();
    return (APP.vocab || []).filter(v => {
      if (vbStarOnly && !v.starred) return false;
      if (vbFilter !== 'all' && v.status !== vbFilter) return false;
      if (!ignoreDate && vbDateFilter !== 'all') {
        if (formatDateGroupKey(v.added_at).key !== vbDateFilter) return false;
      }
      if (q) {
        const hay = `${v.word} ${v.meaning} ${v.pos}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }

  window.bbSetFilter = function(f) {
    vbFilter = f;
    vbExpandedCid = null;
    const seg = document.getElementById('bb-vb-seg');
    if (seg) {
      seg.querySelectorAll('.bb-seg-btn').forEach(b => b.classList.toggle('active', b.dataset.f === f));
      bbSyncSegThumb(seg, false);
    }
    bbRenderVocab();
  };

  window.bbVbToggleSearch = function() {
    const bar = document.getElementById('bb-vb-search-bar');
    const btn = document.getElementById('bb-vb-btn-search');
    if (!bar) return;
    const open = bar.classList.contains('hidden');
    bar.classList.toggle('hidden', !open);
    if (btn) btn.classList.toggle('active', open);
    if (open) {
      const inp = document.getElementById('bb-search');
      if (inp) setTimeout(() => inp.focus(), 40);
    } else {
      bbVbClearSearch();
    }
  };

  window.bbVbClearSearch = function() {
    const inp = document.getElementById('bb-search');
    if (inp) inp.value = '';
    bbRenderVocab();
  };

  window.bbVbToggleMeanings = function() {
    vbShowAllMeanings = !vbShowAllMeanings;
    const btn = document.getElementById('bb-vb-btn-eye');
    if (btn) btn.classList.toggle('active', vbShowAllMeanings);
    bbRenderVocab();
  };

  window.bbVbToggleMoreMenu = function(e) {
    if (e) e.stopPropagation();
    const pop = document.getElementById('bb-vb-more-pop');
    const dpop = document.getElementById('bb-vb-date-pop');
    if (dpop) dpop.classList.add('hidden');
    if (pop) pop.classList.toggle('hidden');
  };

  window.bbVbToggleStarOnly = function() {
    vbStarOnly = !vbStarOnly;
    const pop = document.getElementById('bb-vb-more-pop');
    if (pop) pop.classList.add('hidden');
    bbRenderVocab();
  };

  window.bbVbToggleDateMenu = function(e) {
    if (e) e.stopPropagation();
    const pop = document.getElementById('bb-vb-date-pop');
    const mpop = document.getElementById('bb-vb-more-pop');
    if (mpop) mpop.classList.add('hidden');
    if (!pop) return;
    if (!pop.classList.contains('hidden')) {
      pop.classList.add('hidden');
      return;
    }
    const base = getFilteredVocab(true);
    const groups = new Map();
    base.forEach(v => {
      const g = formatDateGroupKey(v.added_at);
      if (!groups.has(g.key)) groups.set(g.key, { label: g.label, count: 0 });
      groups.get(g.key).count += 1;
    });
    let html = `<button class="bb-vb-pop-item ${vbDateFilter === 'all' ? 'active' : ''}" onclick="bbVbSetDate('all')"><span>全部日期</span><span>${base.length}词</span></button>`;
    groups.forEach((val, key) => {
      html += `<button class="bb-vb-pop-item ${vbDateFilter === key ? 'active' : ''}" onclick="bbVbSetDate('${esc(key)}')"><span>${esc(val.label)}</span><span>${val.count}词</span></button>`;
    });
    pop.innerHTML = html;
    pop.classList.remove('hidden');
  };

  window.bbVbSetDate = function(key) {
    vbDateFilter = key;
    const pop = document.getElementById('bb-vb-date-pop');
    if (pop) pop.classList.add('hidden');
    bbRenderVocab();
  };

  window.bbVbClickRow = function(cid, speakText) {
    pycmd('bubei:speak:' + encodeURIComponent(speakText));
    vbExpandedCid = (vbExpandedCid === cid) ? null : cid;
    bbRenderVocab();
  };

  window.bbVbStar = function(e, cid) {
    if (e) e.stopPropagation();
    const item = (APP.vocab || []).find(v => v.cid === cid);
    if (item) item.starred = !item.starred;
    pycmd('bubei:toggle_star:' + cid);
    bbRenderVocab();
  };

  window.bbVbMaster = function(e, cid) {
    if (e) e.stopPropagation();
    pycmd('bubei:toggle_master:' + cid);
  };

  window.bbVbLookupCollins = function(e, word) {
    if (e) e.stopPropagation();
    bbClosePanel();
    bbOpenSearchWithWord(word);
  };

  window.bbRenderVocab = function() {
    const listEl = document.getElementById('bb-vocab-list');
    if (!listEl) return;
    const deckNameEl = document.getElementById('bb-vb-deck-name');
    if (deckNameEl) deckNameEl.textContent = (APP.deck && APP.deck.name) ? APP.deck.name : '单词本';
    const starBadge = document.getElementById('bb-vb-star-badge');
    if (starBadge) starBadge.classList.toggle('hidden', !vbStarOnly);
    const starChk = document.getElementById('bb-vb-more-star-chk');
    if (starChk) starChk.textContent = vbStarOnly ? '✓' : '';

    const dateBtn = document.getElementById('bb-vb-date-btn');
    if (dateBtn) {
      dateBtn.classList.toggle('active', vbDateFilter !== 'all');
      dateBtn.textContent = vbDateFilter === 'all' ? '按日期筛选' : `${vbDateFilter} ×`;
    }

    if (!APP.deck || !APP.deck.has_deck) {
      document.getElementById('bb-vb-count').textContent = '0词';
      listEl.innerHTML = `<div class="bb-vb-empty">还没有添加任何词书<br><button class="bb-primary-amber-btn" style="margin-top:14px;width:auto;padding:8px 22px !important;" onclick="bbSwitchTab('store')">去词书库选一本</button></div>`;
      return;
    }

    const items = getFilteredVocab(false);
    document.getElementById('bb-vb-count').textContent = `${items.length}词`;

    if (!items.length) {
      listEl.innerHTML = `<div class="bb-vb-empty">当前筛选条件下暂无单词</div>`;
      return;
    }

    // Group by date (newest date group first: 今天 -> 昨天 -> earlier)
    const groups = [];
    const gmap = new Map();
    const capItems = items.slice(0, 400);
    capItems.forEach(v => {
      const g = formatDateGroupKey(v.added_at);
      if (!gmap.has(g.key)) {
        const grp = { key: g.key, label: g.label, sortTs: g.sortTs, items: [] };
        gmap.set(g.key, grp);
        groups.push(grp);
      }
      gmap.get(g.key).items.push(v);
    });
    groups.sort((a, b) => (b.sortTs || 0) - (a.sortTs || 0));

    const curListenCid = (vbListening && vbListenItems[vbListenIdx]) ? vbListenItems[vbListenIdx].cid : -1;

    listEl.innerHTML = groups.map(grp => {
      const rowsHtml = grp.items.map(v => {
        const isExp = vbExpandedCid === v.cid;
        const isPlay = curListenCid === v.cid;
        const inlineDef = vbShowAllMeanings
          ? `<span class="bb-vb-inline-def">${esc((v.pos ? v.pos + ' ' : '') + (v.meaning || ''))}</span>`
          : '';
        const detailHtml = isExp ? `
          <div class="bb-vb-detail" onclick="event.stopPropagation()">
            <div class="bb-vb-detail-top">
              <span class="bb-vb-ipa">${esc(v.ipa || '')}</span>
              <span style="font-size:11.5px;color:#7d869e;">${v.mastered ? '已标熟' : (v.status === 'new' ? '未学习' : (v.status === 'review_done' ? '复习完成' : '复习中'))}</span>
            </div>
            <div class="bb-vb-meaning">${esc((v.pos ? v.pos + ' ' : '') + (v.meaning || '暂无释义'))}</div>
            ${v.example_en ? `<div class="bb-vb-ex">${fmtBold(v.example_en)}<div style="color:#7d869e;margin-top:2px;">${esc(v.example_cn || '')}</div></div>` : ''}
            <div class="bb-vb-detail-acts">
              <button class="bb-vb-mini-btn" onclick="pycmd('bubei:speak:' + encodeURIComponent(${JSON.stringify(v.speak || v.word)}))">发音</button>
              <button class="bb-vb-mini-btn ${v.starred ? 'on' : ''}" onclick="bbVbStar(event, ${v.cid})">${v.starred ? '★ 已收藏' : '☆ 收藏'}</button>
              <button class="bb-vb-mini-btn ${v.mastered ? 'on' : ''}" onclick="bbVbMaster(event, ${v.cid})">${v.mastered ? '✓ 取消标熟' : '标熟'}</button>
              <button class="bb-vb-mini-btn" onclick="bbVbLookupCollins(event, ${JSON.stringify(v.word)})">柯林斯详解 ›</button>
            </div>
          </div>` : '';
        return `
          <div class="bb-vb-row ${isPlay ? 'playing' : ''}" data-cid="${v.cid}" onclick="bbVbClickRow(${v.cid}, ${JSON.stringify(v.speak || v.word)})">
            <div class="bb-vb-row-main">
              <span class="bb-vb-word">${esc(v.word)}</span>
              ${inlineDef}
              <span class="bb-vb-row-tags">${v.starred ? '<span class="bb-vb-star-dot">★</span>' : ''}</span>
            </div>
            ${detailHtml}
          </div>`;
      }).join('');
      return `<div class="bb-vb-date-hd">${esc(grp.label)}&nbsp;&nbsp;${grp.items.length}词</div>${rowsHtml}`;
    }).join('') + (items.length > 400 ? `<div class="bb-vb-empty" style="padding:18px;">仅展示前 400 词，可使用上方搜索或日期筛选快速定位</div>` : '');
  };

  // Floating Capsule Actions: 沉浸刷词 | 随身听 | 听写 | 导出
  window.bbVbLaunchStudy = function() {
    bbVbStopListen();
    const items = getFilteredVocab(false);
    if (!items.length) { bbToast('当前列表没有单词'); return; }
    const cids = items.slice(0, 20).map(v => v.cid);
    bbClosePanel();
    pycmd('bubei:start_custom_round:' + encodeURIComponent(JSON.stringify(cids)));
  };

  window.bbVbLaunchSpelling = function() {
    bbVbStopListen();
    const items = getFilteredVocab(false);
    if (!items.length) { bbToast('当前列表没有单词'); return; }
    const cids = items.slice(0, 20).map(v => v.cid);
    pycmd('bubei:start_custom_spelling:' + encodeURIComponent(JSON.stringify(cids)));
  };

  window.bbVbToggleListen = function() {
    if (vbListening) {
      bbVbStopListen();
      return;
    }
    const items = getFilteredVocab(false);
    if (!items.length) { bbToast('当前列表没有可播放的单词'); return; }
    vbListenItems = items.slice(0, 100);
    vbListenIdx = 0;
    vbListening = true;
    document.getElementById('bb-vb-cap-listen')?.classList.add('active');
    document.getElementById('bb-vb-listen-banner')?.classList.remove('hidden');
    playNextListenItem();
  };

  function playNextListenItem() {
    if (!vbListening || !vbListenItems.length) return;
    if (vbListenIdx >= vbListenItems.length) vbListenIdx = 0;
    const item = vbListenItems[vbListenIdx];
    const txt = document.getElementById('bb-vb-listen-txt');
    if (txt) txt.textContent = `随身听 ${vbListenIdx + 1}/${vbListenItems.length} · ${item.word}`;
    bbRenderVocab();
    pycmd('bubei:speak:' + encodeURIComponent(item.speak || item.word));
    vbListenTimer = setTimeout(() => {
      vbListenIdx += 1;
      playNextListenItem();
    }, 2400);
  }

  window.bbVbStopListen = function() {
    if (!vbListening) return;
    vbListening = false;
    clearTimeout(vbListenTimer);
    vbListenTimer = null;
    pycmd('bubei:stop_audio');
    document.getElementById('bb-vb-cap-listen')?.classList.remove('active');
    document.getElementById('bb-vb-listen-banner')?.classList.add('hidden');
    bbRenderVocab();
  };

  window.bbVbExport = function() {
    const items = getFilteredVocab(false);
    if (!items.length) { bbToast('当前列表为空，无法导出'); return; }
    const lines = items.map(v => `${v.word}\t${v.ipa || ''}\t${(v.pos ? v.pos + ' ' : '') + (v.meaning || '')}`);
    const deckName = (APP.deck && APP.deck.name ? APP.deck.name : 'Lumina-vocab').replace(/[\/\\:*?"<>|]/g, '_');
    pycmd('bubei:export_vocab:' + encodeURIComponent(JSON.stringify({
      filename: `${deckName}-${items.length}词.txt`,
      text: lines.join('\n') + '\n'
    })));
  };

  // ---- Upgrade 2: Built-In Open-Source Wordbook Store (词书库) ----
  window.bbSetStoreCat = function(cat) {
    storeCat = cat;
    document.querySelectorAll('#bb-store-cats .bb-store-cat-btn').forEach(b => {
      b.classList.toggle('active', b.dataset.cat === cat);
    });
    bbRenderStore();
  };

  window.bbInstallWordbook = function(bookId) {
    if (installingBookId) return;
    installingBookId = bookId;
    bbRenderStore();
    pycmd('bubei:install_wordbook:' + bookId);
  };

  window._bbOnWordbookInstalled = function(res) {
    installingBookId = '';
    bbRenderStore();
  };

  window.bbSelectDeck = function(did) {
    pycmd('bubei:select_deck:' + did);
    bbToast('已切换当前学习词书');
  };

  window.bbDeleteDeck = function(e, did, name) {
    if (e) e.stopPropagation();
    pycmd('bubei:delete_deck:' + did);
  };

  window.bbRenderStore = function() {
    const mySec = document.getElementById('bb-my-decks-sec');
    const myStrip = document.getElementById('bb-my-decks-strip');
    const allDecks = (APP.deck && APP.deck.all_decks) ? APP.deck.all_decks : [];
    const activeDid = (APP.deck && APP.deck.did) || 0;
    if (mySec && myStrip) {
      mySec.classList.toggle('hidden', !allDecks.length);
      myStrip.innerHTML = allDecks.map(dk => `
        <div class="bb-my-deck-chip ${dk.did === activeDid ? 'active' : ''}" onclick="bbSelectDeck(${dk.did})">
          <span>${esc(dk.name)} · ${dk.total}词</span>
          <button class="bb-my-deck-del" onclick="bbDeleteDeck(event, ${dk.did}, ${JSON.stringify(dk.name)})" title="移除词书">×</button>
        </div>`).join('');
    }

    const grid = document.getElementById('bb-store-grid');
    if (!grid) return;
    const q = (document.getElementById('bb-store-search')?.value || '').trim().toLowerCase();
    const list = (APP.catalog || []).filter(b => {
      if (storeCat !== '全部' && b.category !== storeCat) return false;
      if (q) {
        const hay = `${b.title} ${b.subtitle} ${b.tag} ${b.category} ${b.id}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    if (!list.length) {
      grid.innerHTML = `<div class="bb-vb-empty" style="grid-column:1/-1;">没有找到匹配的内置词书，可点击上方「智能导入」导入任意词表</div>`;
      return;
    }

    grid.innerHTML = list.map(b => {
      const isLoading = installingBookId === b.id;
      const isCurrent = b.installed && b.deck_id === activeDid;
      let btnHtml = '';
      if (isLoading) {
        btnHtml = `<button class="bb-store-act loading">导入中...</button>`;
      } else if (isCurrent) {
        btnHtml = `<button class="bb-store-act current">当前在学</button>`;
      } else if (b.installed) {
        btnHtml = `<button class="bb-store-act installed" onclick="bbSelectDeck(${b.deck_id})">切换学习</button>`;
      } else {
        btnHtml = `<button class="bb-store-act" onclick="bbInstallWordbook('${esc(b.id)}')">加入学习</button>`;
      }
      return `
        <div class="bb-store-card">
          <div class="bb-store-cover" style="background:${esc(b.color || '#1d5a7a')};">
            <div class="bb-store-cover-tag">VOCAB</div>
            <div class="bb-store-cover-short">${esc(b.tag || 'BOOK')}</div>
          </div>
          <div class="bb-store-info">
            <div class="bb-store-title">${esc(b.title)}</div>
            <div class="bb-store-sub">${esc(b.subtitle)}</div>
            <div class="bb-store-meta">${Number(b.count || 0).toLocaleString()} 词 · 含音标与双语例句</div>
          </div>
          ${btnHtml}
        </div>`;
    }).join('');
  };

  // ---- Clean Wordlist Importer (Drag-and-drop TXT/CSV/JSON + Paste + One-Click AI Prompt) ----
  window._bbOnFilePicked = function(path, name) {
    pickedFilePath = path || '';
    const chip = document.getElementById('bb-picked-chip');
    if (chip) {
      chip.textContent = '已选择：' + name;
      chip.classList.remove('hidden');
    }
    const nameInp = document.getElementById('bb-new-deck-name');
    if (nameInp && !nameInp.value.trim()) {
      nameInp.value = name.replace(/\.[^.]+$/, '');
    }
  };

  window.bbCopyImportPrompt = function() {
    const box = document.getElementById('bb-ai-prompt-box');
    const txt = box ? box.textContent.trim() : '';
    if (!txt) return;
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(txt).then(() => {
        bbToast('已复制 AI 整理提示词 ✓，直接发给你的 AI 即可');
      }).catch(() => {
        const ta = document.createElement('textarea');
        ta.value = txt; document.body.appendChild(ta); ta.select();
        try { document.execCommand('copy'); } catch (_) {}
        document.body.removeChild(ta);
        bbToast('已复制 AI 整理提示词 ✓，直接发给你的 AI 即可');
      });
    } else {
      const ta = document.createElement('textarea');
      ta.value = txt; document.body.appendChild(ta); ta.select();
      try { document.execCommand('copy'); } catch (_) {}
      document.body.removeChild(ta);
      bbToast('已复制 AI 整理提示词 ✓，直接发给你的 AI 即可');
    }
  };

  // Native drag-and-drop onto #bb-drop-zone for .txt / .csv / .tsv / .json / .md files
  (function bindDropZone() {
    const dz = document.getElementById('bb-drop-zone');
    if (!dz) return;
    const stopEv = (e) => { e.preventDefault(); e.stopPropagation(); };
    dz.addEventListener('dragenter', e => { stopEv(e); dz.classList.add('dragover'); });
    dz.addEventListener('dragover', e => { stopEv(e); dz.classList.add('dragover'); });
    dz.addEventListener('dragleave', e => { stopEv(e); dz.classList.remove('dragover'); });
    dz.addEventListener('drop', e => {
      stopEv(e);
      dz.classList.remove('dragover');
      const file = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
      if (!file) return;
      const ext = (file.name.split('.').pop() || '').toLowerCase();
      if (!['txt', 'csv', 'tsv', 'json', 'md'].includes(ext)) {
        bbToast('请先将图片/PDF 发给你的 AI 按下方提示词整理成 .txt 或 .csv 后再拖入');
        return;
      }
      const reader = new FileReader();
      reader.onload = () => {
        pickedFilePath = '';
        const text = String(reader.result || '');
        const paste = document.getElementById('bb-ai-paste');
        if (paste) paste.value = text;
        const chip = document.getElementById('bb-picked-chip');
        if (chip) {
          chip.textContent = '已拖入：' + file.name;
          chip.classList.remove('hidden');
        }
        const nameInp = document.getElementById('bb-new-deck-name');
        if (nameInp && !nameInp.value.trim()) {
          nameInp.value = file.name.replace(/\.[^.]+$/, '');
        }
        bbRunAiExtract();
      };
      reader.readAsText(file, 'utf-8');
    });
  })();

  window.bbRunAiExtract = function() {
    const pasted = (document.getElementById('bb-ai-paste')?.value || '').trim();
    if (!pickedFilePath && !pasted) {
      bbToast('请先拖入/选择 .txt/.csv/.json 词表文件，或粘贴整理好的单词文本');
      return;
    }
    const btn = document.getElementById('bb-ai-extract-btn');
    const st = document.getElementById('bb-ai-status');
    if (btn) { btn.disabled = true; btn.textContent = '解析补全中...'; }
    if (st) st.textContent = '正在清洗词表格式并连接权威词典补全音标、释义与例句...';
    pycmd('bubei:ai_extract:' + encodeURIComponent(JSON.stringify({ file_path: pickedFilePath, text: pasted })));
  };

  window._bbOnAiExtractDone = function(ok, entries, msg) {
    const btn = document.getElementById('bb-ai-extract-btn');
    const st = document.getElementById('bb-ai-status');
    if (btn) { btn.disabled = false; btn.textContent = '解析并预览词表'; }
    if (st) st.textContent = msg || '';
    if (!ok || !Array.isArray(entries) || !entries.length) {
      bbToast(msg || '未能提取到有效单词');
      return;
    }
    extractedItems = entries;
    const wrap = document.getElementById('bb-ai-preview-wrap');
    const cnt = document.getElementById('bb-ai-count');
    const list = document.getElementById('bb-ai-preview-list');
    if (wrap) wrap.classList.remove('hidden');
    if (cnt) cnt.textContent = `词表预览 · 共 ${entries.length} 词`;
    if (list) {
      list.innerHTML = entries.map((e, i) => `
        <div class="bb-preview-row">
          <div style="flex:1;min-width:0;">
            <strong style="color:#f1f5f9;">${esc(e.word)}</strong>
            <span style="color:#8c95ab;font-size:12px;margin-left:6px;">${esc(e.ipa || '')}</span>
            <div style="color:#cbd5e1;font-size:12.5px;margin-top:2px;">${esc((e.pos ? e.pos + ' ' : '') + (e.meaning || ''))}</div>
          </div>
          <button class="bb-my-deck-del" onclick="bbRemovePreviewItem(${i})" title="移除">×</button>
        </div>`).join('');
    }
  };

  window.bbRemovePreviewItem = function(idx) {
    extractedItems.splice(idx, 1);
    window._bbOnAiExtractDone(extractedItems.length > 0, extractedItems, `保留 ${extractedItems.length} 词`);
  };

  window.bbConfirmAiImport = function() {
    if (!extractedItems.length) { bbToast('没有可导入的词条'); return; }
    const name = (document.getElementById('bb-new-deck-name')?.value || '').trim() || '自定义导入词书';
    pycmd('bubei:ai_commit_import:' + encodeURIComponent(JSON.stringify({ deck_name: name, entries: extractedItems })));
    extractedItems = [];
    pickedFilePath = '';
    document.getElementById('bb-ai-preview-wrap')?.classList.add('hidden');
    document.getElementById('bb-picked-chip')?.classList.add('hidden');
    const paste = document.getElementById('bb-ai-paste');
    if (paste) paste.value = '';
    bbSwitchTab('library');
  };

  // ---- Preferences & Wallpapers ----
  window.bbSetFontSize = function(sz) {
    CUR_FONT_SIZE = ['sm','md','lg'].includes(sz) ? sz : 'md';
    const root = document.getElementById('bubei-home');
    if (root) root.dataset.fs = CUR_FONT_SIZE;
    const seg = document.getElementById('bb-fontsize-seg');
    if (seg) {
      seg.querySelectorAll('.bb-seg-btn').forEach(b => b.classList.toggle('active', b.dataset.val === CUR_FONT_SIZE));
      bbSyncSegThumb(seg, false);
    }
    pycmd('bubei:set_font_size:' + CUR_FONT_SIZE);
  };

  window.bbSetRoundSize = function(n) {
    const seg = document.getElementById('bb-round-seg');
    if (seg) {
      seg.querySelectorAll('.bb-seg-btn').forEach(b => b.classList.toggle('active', String(b.dataset.val) === String(n)));
      bbSyncSegThumb(seg, false);
    }
    pycmd('bubei:set_round_size:' + n);
    bbToast('每轮复习已设为 ' + n + ' 词');
  };

  window.bbSetAccent = function(acc) {
    CUR_ACCENT = acc === 'uk' ? 'uk' : 'us';
    const seg = document.getElementById('bb-accent-seg');
    if (seg) {
      seg.querySelectorAll('.bb-seg-btn').forEach(b => b.classList.toggle('active', b.dataset.val === CUR_ACCENT));
      bbSyncSegThumb(seg, false);
    }
    pycmd('bubei:set_accent:' + CUR_ACCENT);
    bbToast(CUR_ACCENT === 'uk' ? '已切换为英音发音' : '已切换为美音发音');
  };

  window.bbSelectWallpaper = function(wpId, url, blurUrl, isLight) {
    if (wpRefreshing) return;
    ACTIVE_WP_ID = wpId;
    const imgA = document.getElementById('bb-wp-a');
    const imgB = document.getElementById('bb-wp-b');
    const incoming = activeWpLayer === 'a' ? imgB : imgA;
    const outgoing = activeWpLayer === 'a' ? imgA : imgB;
    incoming.onerror = () => { incoming.onerror = null; incoming.src = FALLBACK_WP_URL; };
    incoming.onload = () => {
      incoming.classList.remove('inactive'); incoming.classList.add('active');
      outgoing.classList.remove('active'); outgoing.classList.add('inactive');
      activeWpLayer = activeWpLayer === 'a' ? 'b' : 'a';
    };
    incoming.src = url;
    if (window._bbSetStudyBackdrop) {
      window._bbSetStudyBackdrop(url, blurUrl || '', !!isLight);
    } else {
      const studyBg = document.getElementById('bbs-bg-img');
      if (studyBg) {
        studyBg.src = url;
        if (window._bbSyncStudyTone) window._bbSyncStudyTone();
      }
    }
    document.querySelectorAll('.bb-wp-card').forEach(c => c.classList.toggle('active', c.dataset.wp === wpId));
    pycmd('bubei:set_wallpaper:' + wpId);
    bbToast('壁纸已切换');
  };

  function syncWpCooldownUI() {
    const btn = document.getElementById('bb-wp-refresh');
    const cd = document.getElementById('bb-wp-cd');
    if (!btn || !cd) return;
    if (wpCooldownLeft > 0) {
      btn.classList.add('cooldown');
      cd.textContent = wpCooldownLeft + 's';
      cd.classList.remove('hidden');
    } else {
      btn.classList.remove('cooldown');
      cd.textContent = '';
      cd.classList.add('hidden');
    }
  }
  function startWpCooldown(sec) {
    clearInterval(wpCooldownTimer);
    wpCooldownLeft = Math.max(0, Math.ceil(Number(sec) || 0));
    syncWpCooldownUI();
    if (wpCooldownLeft <= 0) return;
    wpCooldownTimer = setInterval(() => {
      wpCooldownLeft = Math.max(0, wpCooldownLeft - 1);
      syncWpCooldownUI();
      if (wpCooldownLeft <= 0) { clearInterval(wpCooldownTimer); wpCooldownTimer = null; }
    }, 1000);
  }
  window.bbRefreshWallpapers = function() {
    if (wpRefreshing) return;
    if (wpCooldownLeft > 0) { bbToast(`请 ${wpCooldownLeft} 秒后再刷新壁纸`); return; }
    wpRefreshing = true;
    wpRefreshStartTs = Date.now();
    const arrow = document.getElementById('bb-wp-refresh');
    if (arrow) {
      arrow.classList.remove('spinning'); void arrow.offsetWidth; arrow.classList.add('spinning');
      setTimeout(() => arrow.classList.remove('spinning'), 560);
    }
    document.querySelectorAll('#bb-wp-grid .bb-wp-card').forEach(c => c.classList.add('blurring'));
    pycmd('bubei:refresh_wallpapers');
  };
  window._bbOnWallpapersRefreshed = function(res) {
    if (!res || !res.ok) {
      wpRefreshing = false;
      document.querySelectorAll('#bb-wp-grid .bb-wp-card').forEach(c => c.classList.remove('blurring'));
      if (res && res.cooldown) startWpCooldown(res.cooldown);
      return;
    }
    const wait = Math.max(0, 260 - (Date.now() - wpRefreshStartTs));
    setTimeout(() => {
      renderWallpaperGrid(res.wallpapers || []);
      wpRefreshing = false;
      startWpCooldown(res.cooldown || 10);
    }, wait);
  };

  // ---- Pull-Down Velocity-Capped Search + Collins Detail (Home + Study/Review Detail) ----
  let pullActive = false, pullDidDrag = false, pullStartX = 0, pullStartY = 0, pullTarget = 0, pullDisp = 0, pullRaf = 0, pullLastTs = 0;
  let pullCtx = { mode: 'none', word: '' }, pullBlockedToasted = false, pullLastBlockedToastTs = 0, pullQueriedWord = '';
  let wheelPullActive = false, wheelPullAcc = 0, wheelPullTimer = null, lastStudyScrolledTs = 0;
  let searchTimer = null, lastSearchPayload = null, searchDetailState = null;

  document.addEventListener('scroll', e => {
    if (e.target && e.target.classList && e.target.classList.contains('bbs-main') && e.target.scrollTop > 2) {
      lastStudyScrolledTs = Date.now();
    }
  }, true);

  function showBlockedPullToast(msg) {
    const now = Date.now();
    if (now - pullLastBlockedToastTs < 1200) return;
    pullLastBlockedToastTs = now;
    if (window.bbToast) window.bbToast(msg || '答题后可下拉查词');
  }

  function applySearchVisual(p) {
    const d = document.getElementById('bb-search-drawer');
    if (!d) return;
    const clamped = Math.max(0, Math.min(1, p));
    d.style.opacity = clamped.toFixed(3);
    const bgA = (0.86 * clamped).toFixed(3);
    const blurPx = (24 * clamped).toFixed(1);
    d.style.background = `rgba(18, 22, 31, ${bgA})`;
    d.style.backdropFilter = `blur(${blurPx}px)`;
    d.style.webkitBackdropFilter = `blur(${blurPx}px)`;
    const yOff = (-22 * (1 - clamped)).toFixed(1);
    d.style.transform = `translate3d(0, ${yOff}px, 0)`;
  }

  function clearSearchInline(d) {
    if (!d) return;
    d.style.opacity = ''; d.style.background = ''; d.style.backdropFilter = '';
    d.style.webkitBackdropFilter = ''; d.style.transform = '';
  }

  function preparePullSearchDrawer(prefillWord) {
    const d = document.getElementById('bb-search-drawer');
    if (!d) return;
    d.classList.remove('hidden');
    searchDetailState = null;
    setSearchDetailChrome(false);
    const inp = document.getElementById('bb-sd-input');
    const cleanW = String(prefillWord || '').trim();
    if (inp) inp.value = cleanW;
    document.getElementById('bb-sd-clear')?.classList.toggle('hidden', !cleanW);
    if (cleanW) {
      if (pullQueriedWord !== cleanW) {
        pullQueriedWord = cleanW;
        const body = document.getElementById('bb-sd-body');
        if (body) body.innerHTML = `<div style="text-align:center;padding:34px 0;color:rgba(236,238,241,.42);font-size:13px;">正在查询 ${esc(cleanW)} ...</div>`;
        pycmd('bubei:dict_search:' + encodeURIComponent(cleanW));
      }
    } else {
      pullQueriedWord = '';
      renderSearchHistory();
    }
  }

  function stepPullLoop(now) {
    const dt = Math.min(0.05, Math.max(0.008, (now - (pullLastTs || now)) / 1000));
    pullLastTs = now;
    const maxStep = 2.6 * dt;
    const diff = pullTarget - pullDisp;
    if (Math.abs(diff) <= maxStep) pullDisp = pullTarget;
    else pullDisp += Math.sign(diff) * maxStep;
    applySearchVisual(pullDisp);
    if (pullActive || wheelPullActive || Math.abs(pullTarget - pullDisp) > 0.004) {
      pullRaf = requestAnimationFrame(stepPullLoop);
    } else {
      pullRaf = 0;
      if (pullTarget >= 0.99) {
        const d = document.getElementById('bb-search-drawer');
        if (d) { d.classList.add('open'); clearSearchInline(d); }
        const inp = document.getElementById('bb-sd-input');
        if (inp) {
          inp.focus();
          if (inp.value) inp.select();
        }
      } else if (pullTarget <= 0.01) {
        const d = document.getElementById('bb-search-drawer');
        if (d) { d.classList.remove('open'); d.classList.add('hidden'); clearSearchInline(d); }
        pullQueriedWord = '';
      }
    }
  }

  function isStudyMainAtTop() {
    const m = document.querySelector('#bb-study-layer .bbs-main');
    return !m || m.scrollTop <= 2;
  }

  function getPullContext() {
    const p = document.getElementById('bb-panel');
    const s = document.getElementById('bb-study-layer');
    const sd = document.getElementById('bb-search-drawer');
    if (!sd || !sd.classList.contains('hidden')) return { mode: 'none' };
    if (p && !p.classList.contains('hidden')) return { mode: 'none' };
    if (s && s.classList.contains('hidden')) return { mode: 'home', word: '' };
    if (window._bbStudy && window._bbStudy.getPullSearchState) {
      const st = window._bbStudy.getPullSearchState();
      if (st && st.mode === 'allow') return { mode: 'study_allow', word: st.word || '' };
      if (st && st.mode === 'blocked') return { mode: 'study_blocked', reason: st.reason || '答题后可下拉查词' };
    }
    return { mode: 'none' };
  }

  document.addEventListener('mousedown', e => {
    if (e.button !== 0) return;
    if (e.target.closest('button, input, textarea, a')) return;
    const ctx = getPullContext();
    if (ctx.mode === 'none') return;
    if (ctx.mode === 'study_allow' && !isStudyMainAtTop()) return;
    pullCtx = ctx;
    pullBlockedToasted = false;
    pullQueriedWord = '';
    pullDidDrag = false;
    pullActive = true;
    pullStartX = e.clientX;
    pullStartY = e.clientY;
    pullTarget = 0;
    pullDisp = 0;
    pullLastTs = performance.now();
  });

  document.addEventListener('mousemove', e => {
    if (!pullActive) return;
    const dx = e.clientX - pullStartX;
    const dy = e.clientY - pullStartY;
    if (dy <= 14) return;
    if (pullCtx.mode !== 'home' && Math.abs(dx) > dy * 0.85) {
      pullActive = false;
      return;
    }
    pullDidDrag = true;
    if (pullCtx.mode === 'study_blocked') {
      if (dy > 28 && !pullBlockedToasted) {
        pullBlockedToasted = true;
        showBlockedPullToast(pullCtx.reason);
      }
      return;
    }
    const d = document.getElementById('bb-search-drawer');
    if (d && d.classList.contains('hidden')) {
      try { window.getSelection()?.removeAllRanges(); } catch (_) {}
      preparePullSearchDrawer(pullCtx.word);
    }
    pullTarget = Math.min(1, (dy - 14) / 145);
    if (!pullRaf) pullRaf = requestAnimationFrame(stepPullLoop);
  });

  document.addEventListener('mouseup', () => {
    if (!pullActive) return;
    pullActive = false;
    if (pullDidDrag) setTimeout(() => { pullDidDrag = false; }, 60);
    const d = document.getElementById('bb-search-drawer');
    if (!d || d.classList.contains('hidden')) return;
    pullTarget = (pullTarget >= 0.32) ? 1 : 0;
    if (!pullRaf) pullRaf = requestAnimationFrame(stepPullLoop);
  });

  document.addEventListener('click', e => {
    if (pullDidDrag) {
      e.stopPropagation();
      e.preventDefault();
      pullDidDrag = false;
    }
  }, true);

  // Also support trackpad two-finger downward pull at top on Home & Study/Review!
  document.addEventListener('wheel', e => {
    if (pullActive) return;
    if (e.deltaY >= 0 || Math.abs(e.deltaY) <= Math.abs(e.deltaX) * 1.4) return;
    const ctx = getPullContext();
    if (ctx.mode === 'none') return;
    if (ctx.mode === 'study_allow') {
      if (!isStudyMainAtTop() || (Date.now() - lastStudyScrolledTs < 320)) return;
    }
    if (ctx.mode === 'study_blocked') {
      wheelPullAcc += -e.deltaY;
      clearTimeout(wheelPullTimer);
      wheelPullTimer = setTimeout(() => { wheelPullAcc = 0; }, 220);
      if (wheelPullAcc > 55) {
        wheelPullAcc = 0;
        showBlockedPullToast(ctx.reason);
      }
      return;
    }
    e.preventDefault();
    wheelPullActive = true;
    wheelPullAcc = Math.min(200, wheelPullAcc + (-e.deltaY));
    if (wheelPullAcc > 12) {
      const d = document.getElementById('bb-search-drawer');
      if (d && d.classList.contains('hidden')) {
        pullCtx = ctx;
        pullQueriedWord = '';
        pullDisp = 0;
        pullLastTs = performance.now();
        preparePullSearchDrawer(ctx.word);
      }
      pullTarget = Math.min(1, (wheelPullAcc - 12) / 145);
      if (!pullRaf) pullRaf = requestAnimationFrame(stepPullLoop);
    }
    clearTimeout(wheelPullTimer);
    wheelPullTimer = setTimeout(() => {
      wheelPullActive = false;
      wheelPullAcc = 0;
      const d = document.getElementById('bb-search-drawer');
      if (!d || d.classList.contains('hidden')) return;
      pullTarget = (pullTarget >= 0.32) ? 1 : 0;
      if (!pullRaf) pullRaf = requestAnimationFrame(stepPullLoop);
    }, 180);
  }, { passive: false });

  function setSearchDetailChrome(show) {
    document.getElementById('bb-sd-detail-scrim')?.classList.toggle('hidden', !show);
    document.getElementById('bb-sd-detail-close')?.classList.toggle('hidden', !show);
  }

  window.bbOpenSearchWithWord = function(word) {
    const d = document.getElementById('bb-search-drawer');
    if (!d) return;
    d.classList.remove('hidden');
    clearSearchInline(d);
    requestAnimationFrame(() => d.classList.add('open'));
    const inp = document.getElementById('bb-sd-input');
    if (inp) inp.value = word || '';
    document.getElementById('bb-sd-clear')?.classList.toggle('hidden', !(word || '').trim());
    if (word) bbOpenSearchDetail(word, null);
    else renderSearchHistory();
  };

  window.bbCloseSearch = function() {
    const d = document.getElementById('bb-search-drawer');
    if (!d) return;
    const inp = document.getElementById('bb-sd-input');
    if (inp) inp.blur();
    searchDetailState = null;
    pullQueriedWord = '';
    setSearchDetailChrome(false);
    d.classList.remove('open');
    setTimeout(() => d.classList.add('hidden'), 180);
  };

  window.bbClearSearchInput = function() {
    const inp = document.getElementById('bb-sd-input');
    if (inp) { inp.value = ''; inp.focus(); }
    document.getElementById('bb-sd-clear')?.classList.add('hidden');
    searchDetailState = null;
    setSearchDetailChrome(false);
    renderSearchHistory();
  };

  function renderSearchHistory() {
    const body = document.getElementById('bb-sd-body');
    if (!body) return;
    setSearchDetailChrome(false);
    if (!SEARCH_HIST.length) {
      body.innerHTML = `<div style="text-align:center;padding:42px 0;color:rgba(236,238,241,.42);font-size:13px;">输入英文单词或中文释义，即时查询柯林斯详解与双语例句</div>`;
      return;
    }
    const rowsHtml = SEARCH_HIST.map(h => {
      const inDeck = (APP.vocab || []).some(v => (v.word || '').toLowerCase() === (h.word || '').toLowerCase());
      const defTxt = ((h.pos ? h.pos + ' ' : '') + (h.meaning || '')).trim();
      return `
        <div class="bb-sd-line" onclick="bbOpenSearchDetail(${JSON.stringify(h.word)}, ${JSON.stringify(h)})">
          <div class="bb-sd-line-main">
            <div class="bb-sd-line-left">
              <span class="bb-sd-word">${esc(h.word)}</span>
              <span class="bb-sd-def-inline">${esc(defTxt)}</span>
            </div>
            <div class="bb-sd-line-right" onclick="event.stopPropagation()">
              <button class="bb-sd-star ${inDeck ? 'on' : ''}" onclick="bbAddSearchWord(${JSON.stringify(h)})" title="${inDeck ? '已在当前词书' : '加入当前词书'}">${inDeck ? '★' : '☆'}</button>
            </div>
          </div>
        </div>`;
    }).join('');
    body.innerHTML = rowsHtml + `<div class="bb-sd-clear-hist-wrap"><button class="bb-sd-clear-hist" onclick="bbClearSearchHistory()">清空查询历史</button></div>`;
  }

  window.bbClearSearchHistory = function() {
    SEARCH_HIST = [];
    pycmd('bubei:clear_search_history');
    renderSearchHistory();
  };

  const sdInp = document.getElementById('bb-sd-input');
  if (sdInp) {
    sdInp.addEventListener('input', () => {
      const q = sdInp.value.trim();
      document.getElementById('bb-sd-clear')?.classList.toggle('hidden', !q);
      searchDetailState = null;
      setSearchDetailChrome(false);
      clearTimeout(searchTimer);
      if (!q) { renderSearchHistory(); return; }
      searchTimer = setTimeout(() => {
        pycmd('bubei:dict_search:' + encodeURIComponent(q));
      }, 170);
    });
    sdInp.addEventListener('keydown', e => {
      if (e.key === 'Enter') {
        const q = sdInp.value.trim();
        if (q) bbOpenSearchDetail(q, null);
      } else if (e.key === 'Escape') {
        bbCloseSearch();
      }
    });
  }

  window._bbOnDictSearchResult = function(payload) {
    lastSearchPayload = payload;
    if (searchDetailState) return;
    const body = document.getElementById('bb-sd-body');
    if (!body) return;
    const list = (payload && payload.results) || [];
    if (!list.length) {
      body.innerHTML = `<div style="text-align:center;padding:42px 0;color:rgba(236,238,241,.42);font-size:13px;">未找到相关词条</div>`;
      return;
    }
    body.innerHTML = list.map((it, idx) => {
      const defTxt = (it.defs && it.defs.length) ? it.defs[0] : ((it.pos ? it.pos + ' ' : '') + (it.meaning || ''));
      return `
        <div class="bb-sd-line" onclick="bbOpenSearchDetail(${JSON.stringify(it.word)}, ${JSON.stringify(it)})">
          <div class="bb-sd-line-main">
            <div class="bb-sd-line-left">
              <span class="bb-sd-word ${it.is_exact && idx === 0 ? 'exact' : ''}">${esc(it.word)}</span>
              ${it.ipa ? `<span class="bb-sd-ipa">${esc(it.ipa)}</span>` : ''}
              <span class="bb-sd-def-inline">${esc(defTxt)}</span>
            </div>
            <div class="bb-sd-line-right" onclick="event.stopPropagation()">
              <button class="bb-sd-star ${it.in_deck ? 'on' : ''}" onclick="bbAddSearchWord(${JSON.stringify(it)})" title="加入当前词书">${it.in_deck ? '★' : '☆'}</button>
            </div>
          </div>
        </div>`;
    }).join('');
  };

  window.bbAddSearchWord = function(item) {
    pycmd('bubei:dict_add_word:' + encodeURIComponent(JSON.stringify(item)));
  };

  window.bbOpenSearchDetail = function(word, preview) {
    searchDetailState = { word, detail: preview || { word }, tab: 'collins', loading: true };
    setSearchDetailChrome(true);
    renderSearchDetail();
    pycmd('bubei:speak:' + encodeURIComponent(word));
    pycmd('bubei:dict_detail:' + encodeURIComponent(JSON.stringify({ word, target: 'search' })));
  };

  window.bbCloseSearchDetail = function() {
    searchDetailState = null;
    setSearchDetailChrome(false);
    if (lastSearchPayload && document.getElementById('bb-sd-input')?.value.trim()) {
      window._bbOnDictSearchResult(lastSearchPayload);
    } else {
      renderSearchHistory();
    }
  };

  window._bbOnSearchDetail = function(word, detail) {
    if (!searchDetailState || searchDetailState.word.toLowerCase() !== String(word || '').toLowerCase()) return;
    searchDetailState.detail = detail || { word };
    searchDetailState.loading = false;
    if (!(detail.collins && detail.collins.length) && (detail.examples && detail.examples.length)) {
      searchDetailState.tab = 'examples';
    }
    const histItem = { word: detail.word || word, ipa: detail.ipa || '', pos: detail.pos || '', meaning: detail.meaning || (detail.defs && detail.defs[0]) || '' };
    SEARCH_HIST = [histItem, ...SEARCH_HIST.filter(h => (h.word || '').toLowerCase() !== histItem.word.toLowerCase())].slice(0, 20);
    pycmd('bubei:save_search_history:' + encodeURIComponent(JSON.stringify(histItem)));
    renderSearchDetail();
  };

  window.bbSetSearchDetailTab = function(t) {
    if (!searchDetailState) return;
    searchDetailState.tab = t;
    renderSearchDetail();
  };

  function renderSearchDetail() {
    const body = document.getElementById('bb-sd-body');
    if (!body || !searchDetailState) return;
    const d = searchDetailState.detail || {};
    const w = d.word || searchDetailState.word;
    const ipa = CUR_ACCENT === 'uk' ? (d.uk_ipa || d.ipa || '') : (d.us_ipa || d.ipa || '');
    const defs = Array.isArray(d.defs) && d.defs.length ? d.defs : (d.meaning ? [`${d.pos || ''} ${d.meaning}`.trim()] : []);
    const tab = searchDetailState.tab;
    let tabHtml = '';
    if (searchDetailState.loading) {
      tabHtml = `<div style="color:#8c95ab;font-size:13px;padding:18px 0;">正在加载权威词典详解...</div>`;
    } else if (tab === 'collins') {
      const col = d.collins || [];
      tabHtml = col.length ? col.map((c, idx) => `
        <div class="bb-sdd-col-item">
          <div class="bb-sdd-col-pos">${idx + 1}. ${esc(c.pos || '')} ${esc(c.pos_tips || '')}</div>
          <div class="bb-sdd-col-tran">${fmtBold(c.tran || '')}</div>
          ${(c.examples || []).map(ex => `<div class="bb-sdd-ex" onclick="pycmd('bubei:speak:' + encodeURIComponent(${JSON.stringify(ex.en || '')}))"><div>${fmtBold(ex.en)}</div><div class="cn">${esc(ex.cn)}</div></div>`).join('')}
        </div>`).join('') : `<div style="color:#8c95ab;font-size:13px;">暂无柯林斯释义</div>`;
    } else if (tab === 'examples') {
      const exs = d.examples || [];
      tabHtml = exs.length ? exs.map(ex => `
        <div class="bb-sdd-ex" onclick="pycmd('bubei:speak:' + encodeURIComponent(${JSON.stringify(ex.en || '')}))">
          <div>${fmtBold(ex.en)}</div><div class="cn">${esc(ex.cn)}</div>
        </div>`).join('') : `<div style="color:#8c95ab;font-size:13px;">暂无例句</div>`;
    } else if (tab === 'colloc') {
      const cols = d.collocations || [];
      tabHtml = cols.length ? cols.map(p => `<div class="bb-sdd-ex" onclick="pycmd('bubei:speak:' + encodeURIComponent(${JSON.stringify(p[0] || '')}))"><strong>${esc(p[0])}</strong> <span class="cn" style="margin-left:8px;">${esc(p[1])}</span></div>`).join('') : `<div style="color:#8c95ab;font-size:13px;">暂无常见搭配</div>`;
    } else if (tab === 'syn') {
      const syns = d.synonyms || [];
      tabHtml = syns.length ? `<div style="display:flex;flex-wrap:wrap;gap:8px;padding-top:6px;">${syns.map(sw => `<button class="bb-flat-pill-btn" onclick="bbOpenSearchDetail(${JSON.stringify(sw)}, null)">${esc(sw)}</button>`).join('')}</div>` : `<div style="color:#8c95ab;font-size:13px;">暂无近义词</div>`;
    }

    body.innerHTML = `
      <div class="bb-sdd-wrap">
        <div class="bb-sdd-head">
          <div class="bb-sdd-word" onclick="pycmd('bubei:speak:' + encodeURIComponent(${JSON.stringify(w)}))">${esc(w)}</div>
          <button class="bb-sd-star" style="font-size:18px !important;" onclick="bbAddSearchWord(${JSON.stringify(d)})" title="加入当前词书并标星">☆</button>
        </div>
        <div class="bb-sdd-phon" onclick="pycmd('bubei:speak:' + encodeURIComponent(${JSON.stringify(w)}))">
          <span class="bb-sdd-accent-pill">${CUR_ACCENT === 'uk' ? '英' : '美'}</span>
          <span class="bb-sdd-ipa">${esc(ipa || '点击发音')}</span>
        </div>
        <div class="bb-sdd-defs">${defs.map(line => `<div>${esc(line)}</div>`).join('')}</div>
        <div class="bb-sdd-tabs">
          <button class="bb-sdd-tab ${tab === 'collins' ? 'active' : ''}" onclick="bbSetSearchDetailTab('collins')">柯林斯</button>
          <button class="bb-sdd-tab ${tab === 'examples' ? 'active' : ''}" onclick="bbSetSearchDetailTab('examples')">例句</button>
          <button class="bb-sdd-tab ${tab === 'colloc' ? 'active' : ''}" onclick="bbSetSearchDetailTab('colloc')">搭配</button>
          <button class="bb-sdd-tab ${tab === 'syn' ? 'active' : ''}" onclick="bbSetSearchDetailTab('syn')">近义</button>
        </div>
        <div class="bb-sdd-content">${tabHtml}</div>
      </div>`;
  }

  // Close popovers on outside click
  document.addEventListener('click', () => {
    document.getElementById('bb-vb-date-pop')?.classList.add('hidden');
    document.getElementById('bb-vb-more-pop')?.classList.add('hidden');
  });

  // Global keyboard shortcuts on Home / Panel / Search Drawer
  document.addEventListener('keydown', e => {
    const sdOpen = document.getElementById('bb-search-drawer');
    if (sdOpen && !sdOpen.classList.contains('hidden')) {
      if (e.key === 'Escape') {
        e.preventDefault();
        if (searchDetailState) bbCloseSearchDetail();
        else bbCloseSearch();
      }
      return;
    }
    if (window._bbStudy && window._bbStudy.isOpen && window._bbStudy.isOpen()) {
      if (window._bbStudy.onKey) window._bbStudy.onKey(e);
      else if (window._bbStudy.handleKey) window._bbStudy.handleKey(e);
      return;
    }
    if (e.key === 'Escape') {
      const panel = document.getElementById('bb-panel');
      if (panel && !panel.classList.contains('hidden')) {
        bbClosePanel();
      }
      return;
    }
    if (e.target && ['INPUT', 'TEXTAREA', 'SELECT'].includes(e.target.tagName)) return;
    const panel = document.getElementById('bb-panel');
    const sd = document.getElementById('bb-search-drawer');
    if (panel && panel.classList.contains('hidden') && sd && sd.classList.contains('hidden')) {
      const k = e.key.toLowerCase();
      if (k === 'l' || k === '1') bbStartStudy('learn');
      else if (k === 'r' || k === '2') bbStartStudy('review');
      else if (e.key === '/' || (e.metaKey && k === 'k')) {
        e.preventDefault();
        bbOpenSearchWithWord('');
      }
    }
  });

  // Boot!
  document.addEventListener('DOMContentLoaded', () => {
    pycmd('bubei:init_state');
  });
})();
</script>
"""


def main() -> None:
    import re
    home_css, study_html, study_js = load_perfected_pieces()
    # Strip ALL <style ...> / </style> wrappers (e.g. <style id="bubei-home-css">) so :root variables parse cleanly!
    clean_home_css = re.sub(r"</?style[^>]*>", "", home_css, flags=re.I)
    patched_study_js = patch_study_js_for_standalone(study_js)

    body = STANDALONE_BODY_AND_JS.replace("__STUDY_OVERLAY_HTML__", study_html).replace(
        "__STUDY_OVERLAY_JS__", patched_study_js
    )

    full_html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Lumina</title>
<style>
{clean_home_css}
{STANDALONE_EXTRA_CSS}
</style>
</head>
<body>
{body}
</body>
</html>
"""
    os.makedirs(os.path.dirname(OUT_HTML), exist_ok=True)
    with open(OUT_HTML, "w", encoding="utf-8") as f:
        f.write(full_html)
    print(f"Generated {OUT_HTML} ({len(full_html):,} bytes)")


if __name__ == "__main__":
    main()
