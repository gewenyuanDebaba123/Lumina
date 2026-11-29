# -*- coding: utf-8 -*-
"""
Home Screen v5.0 & Integrated Pull-Down Authoritative Search · Study Round Engine ·
Personal Center · Word Library · Free/AI Vision Importer · Wallpapers & Learning Preferences.
- ZERO floating hover-lift animations (no translateY/scale hover bounce anywhere)
- ZERO jumping horizontal tab/filter buttons (constant font-weight + scrollbar-gutter: stable)
- ZERO wallpaper drag-and-drop bugs (-webkit-user-drag: none + draggable=false + dragstart guard)
- Home Pull-Down Authoritative Bilingual Dictionary Search (EN exact match / CN -> EN words & phrases)
- FSRS auto-enabled (no toggle clutter), Round Size strictly 10/15/20, Post-Review Spelling toggle
"""

from __future__ import annotations

import html
import json
from typing import Any

from .state import (
    get_active_deck_info,
    get_current_wallpaper,
    get_daily_word,
    get_deck_vocabulary_list,
    get_displayed_wallpapers,
    get_study_stats,
    get_sync_info,
    load_user_state,
)
from .study_overlay import (
    render_study_overlay_css,
    render_study_overlay_html,
    render_study_overlay_js,
)


def render_home_css() -> str:
    return """
<style id="bubei-home-css">
:root {
  --bb-ease: cubic-bezier(0.22, 1, 0.36, 1);
  --bb-fs: 1;
  --bb-amber: #f5a623;
  --bb-amber-soft: #433b22;
  --bb-panel-bg: #212531;
  --bb-card-bg: #292e42;
  --bb-surface-2: #34394e;
  --bb-divider: #33384d;
  --bb-text: #eef1f6;
  --bb-text-2: #8c93a6;
  --bb-text-3: #6c7387;
}
#bubei-home[data-fs="sm"] { --bb-fs: 0.90; }
#bubei-home[data-fs="md"] { --bb-fs: 1; }
#bubei-home[data-fs="lg"] { --bb-fs: 1.12; }

*, *::before, *::after {
  box-sizing: border-box;
}

img {
  -webkit-user-drag: none;
  user-drag: none;
  pointer-events: none;
}

html, body {
  margin: 0 !important;
  padding: 0 !important;
  width: 100% !important;
  height: 100% !important;
  overflow: hidden !important;
  background: #0e131d !important;
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "PingFang SC",
               "Hiragino Sans GB", "Helvetica Neue", sans-serif !important;
  -webkit-font-smoothing: antialiased;
  -webkit-user-select: none;
}

table, #studiedToday, .callout {
  display: none !important;
}

#bubei-home {
  position: fixed;
  inset: 0;
  z-index: 9999;
  width: 100vw;
  height: 100vh;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  color: #ffffff;
  overflow: hidden;
  text-align: left;
}

/* True object-fit:cover non-stretching dual-layer UHD photography */
.bb-wp-layer {
  position: fixed;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: center center;
  z-index: 0;
  transition: opacity 640ms var(--bb-ease);
  will-change: opacity;
  pointer-events: none;
}
.bb-wp-layer.active { opacity: 1; }
.bb-wp-layer.inactive { opacity: 0; }

.bb-vignette {
  position: fixed;
  inset: 0;
  z-index: 1;
  pointer-events: none;
  background:
    linear-gradient(180deg, rgba(6, 9, 15, 0.16) 0%, rgba(6, 9, 15, 0.02) 26%, rgba(6, 9, 15, 0.06) 66%, rgba(6, 9, 15, 0.34) 100%);
}

@keyframes bbFadeIn {
  from { opacity: 0; }
  to   { opacity: 1; }
}
@keyframes bbCheckOut {
  0%   { opacity: 1; }
  100% { opacity: 0; }
}
@keyframes bbSpinOnce {
  from { transform: rotate(0deg); }
  to   { transform: rotate(360deg); }
}

/* Top bar: ONLY subtle circular avatar top-left (EXACT BuBei macOS Home!) */
.bb-top-bar {
  position: relative;
  z-index: 3;
  padding: 16px clamp(24px, 3.6vw, 48px) 0 clamp(24px, 3.6vw, 48px);
  display: flex;
  align-items: center;
  justify-content: flex-start;
  flex-shrink: 0;
}

.bb-avatar-btn {
  position: relative;
  width: 32px;
  height: 32px;
  border-radius: 999px !important;
  background: rgba(54, 54, 62, 0.36) !important;
  border: 1px solid rgba(255, 255, 255, 0.16) !important;
  color: rgba(255, 255, 255, 0.88) !important;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 0 !important;
  margin: 0 !important;
  cursor: pointer;
  backdrop-filter: blur(22px) saturate(180%);
  -webkit-backdrop-filter: blur(22px) saturate(180%);
  box-shadow: none !important;
  transition: background 160ms ease, color 160ms ease;
}
.bb-avatar-btn:hover {
  background: rgba(74, 74, 86, 0.50) !important;
  color: #ffffff !important;
}
.bb-avatar-dot {
  position: absolute;
  top: -1px;
  right: -1px;
  width: 8px;
  height: 8px;
  border-radius: 999px;
  background: #e69b28;
  border: 1.5px solid rgba(16, 20, 30, 0.85);
}

/* Center Stage: Daily Single Word positioned at ~26% from top + (if unchecked) Vibrant Check-in Square */
.bb-center-stage {
  position: relative;
  z-index: 3;
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: flex-start;
  padding: clamp(78px, 18.5vh, 210px) 28px 20px 28px;
  gap: 34px;
}

.bb-daily-wrap {
  text-align: center;
  cursor: pointer;
  transition: opacity 160ms ease;
}
.bb-daily-wrap:hover { opacity: 0.88; }
.bb-daily-word {
  font-size: clamp(28px, 2.6vw, 35px);
  font-weight: 600;
  letter-spacing: -0.01em;
  line-height: 1.18;
  color: rgba(255, 255, 255, 0.96);
  text-shadow: 0 2px 18px rgba(0, 0, 0, 0.30);
}
.bb-daily-gloss {
  margin-top: 7px;
  height: 20px;
  font-size: 13.5px;
  font-weight: 400;
  color: rgba(255, 255, 255, 0.84);
  text-shadow: 0 2px 12px rgba(0, 0, 0, 0.42);
  opacity: 0;
  transition: opacity 220ms ease;
  pointer-events: none;
}
.bb-daily-gloss.show { opacity: 1; }

/* Big Center Vibrant Acrylic Check-in Square (NO border clutter, NO hover lift!) */
.bb-center-checkin {
  width: 134px;
  height: 134px;
  border-radius: 20px !important;
  background: rgba(52, 52, 60, 0.30) !important;
  border: none !important;
  backdrop-filter: blur(28px) saturate(190%) brightness(1.08);
  -webkit-backdrop-filter: blur(28px) saturate(190%) brightness(1.08);
  box-shadow: none !important;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 9px;
  padding: 16px !important;
  margin: 0 !important;
  color: #ffffff !important;
  cursor: pointer;
  transition: background 180ms ease;
}
.bb-center-checkin:hover {
  background: rgba(68, 68, 78, 0.40) !important;
}
.bb-center-checkin.completing {
  animation: bbCheckOut 320ms ease forwards;
  pointer-events: none;
}
.bb-ci-icon-ring {
  width: 42px;
  height: 42px;
  border-radius: 13px;
  background: rgba(230, 155, 40, 0.22);
  color: #f5a623;
  display: flex;
  align-items: center;
  justify-content: center;
}
.bb-ci-sq-title { font-size: 14.5px; font-weight: 600; color: rgba(255, 255, 255, 0.94); }
.bb-ci-sq-sub { font-size: 11.5px; color: rgba(255, 255, 255, 0.62); }

/* Bottom Area: EXACT BuBei macOS Proportions — Vibrant Borderless Acrylic Learn/Review + 3 Minimal Edge Icons! */
.bb-bottom-area {
  position: relative;
  z-index: 3;
  width: 100%;
  padding: 0 clamp(28px, 4.2vw, 72px) 22px clamp(28px, 4.2vw, 72px);
  flex-shrink: 0;
}
.bb-action-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 13px;
  width: 100%;
}
.bb-action-card {
  position: relative;
  overflow: hidden;
  text-align: left;
  height: 54px;
  padding: 9px 18px 8px 18px !important;
  margin: 0 !important;
  border-radius: 8px !important;
  background: rgba(52, 52, 60, 0.30) !important;
  border: none !important;
  backdrop-filter: blur(26px) saturate(195%) brightness(1.08);
  -webkit-backdrop-filter: blur(26px) saturate(195%) brightness(1.08);
  box-shadow: none !important;
  cursor: pointer;
  display: flex;
  flex-direction: column;
  justify-content: center;
  transition: background 160ms ease;
}
.bb-action-card:hover {
  background: rgba(68, 68, 78, 0.38) !important;
}
.bb-action-head { display: flex; align-items: center; gap: 6px; line-height: 1.2; }
.bb-action-title { font-size: 14.5px; font-weight: 600; color: rgba(255, 255, 255, 0.92); letter-spacing: 0.005em; }
.bb-kbd {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 14px;
  height: 14px;
  padding: 0 3.5px;
  border-radius: 3px;
  background: rgba(255, 255, 255, 0.11);
  border: none;
  color: rgba(255, 255, 255, 0.50);
  font-size: 9.5px;
  font-weight: 500;
}
.bb-action-count {
  margin-top: 2px;
  font-size: 13.5px;
  font-weight: 500;
  color: #e69b28;
  line-height: 1.2;
  font-variant-numeric: tabular-nums;
}
.bb-action-eta {
  position: absolute;
  right: 16px;
  top: 50%;
  transform: translateY(-50%);
  font-size: 11.5px;
  font-weight: 400;
  color: rgba(255, 255, 255, 0.44);
  pointer-events: none;
}

/* Bottom 3 Borderless Minimal Outline Icons aligned flush with Learn/Review edges (EXACT BuBei macOS!) */
.bb-bottom-icons {
  margin-top: clamp(24px, 3.6vh, 44px);
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.bb-bottom-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  padding: 0 !important;
  margin: 0 !important;
  border: none !important;
  border-radius: 6px !important;
  background: transparent !important;
  box-shadow: none !important;
  color: rgba(255, 255, 255, 0.72) !important;
  cursor: pointer;
  transition: color 150ms ease;
}
.bb-bottom-icon:hover {
  color: #ffffff !important;
}

/* Pull-Down Minimal Search Overlay (EXACT BuBei macOS left-drag pull-down + blurred backdrop!) */
.bb-search-drawer {
  position: fixed;
  inset: 0;
  z-index: 40;
  background: rgba(22, 26, 36, 0.78);
  backdrop-filter: blur(52px) saturate(118%);
  -webkit-backdrop-filter: blur(52px) saturate(118%);
  display: flex;
  flex-direction: column;
  opacity: 0;
  transition: opacity 220ms var(--bb-ease), backdrop-filter 220ms var(--bb-ease), background 220ms var(--bb-ease);
}
.bb-search-drawer.dragging {
  transition: none !important;
}
.bb-search-drawer.open {
  opacity: 1;
}
.bb-search-drawer.hidden {
  display: none !important;
}
.bb-sd-top {
  width: 100%;
  padding: 12px 16px 8px 16px;
  display: flex;
  align-items: center;
  gap: 12px;
  flex-shrink: 0;
}
.bb-sd-input-box {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 0 12px;
  height: 34px;
  border-radius: 7px;
  background: rgba(255, 255, 255, 0.065);
  border: 1px solid rgba(255, 255, 255, 0.05);
}
.bb-sd-input-box:focus-within {
  background: rgba(255, 255, 255, 0.085);
  border-color: rgba(255, 255, 255, 0.10);
}
.bb-sd-input {
  flex: 1;
  background: transparent;
  border: none;
  outline: none;
  color: #eceef1;
  caret-color: #f5a623;
  font-size: 13px;
  font-family: inherit;
}
.bb-sd-input::placeholder { color: rgba(236, 238, 241, 0.36); }
.bb-sd-clear {
  width: 18px;
  height: 18px;
  border-radius: 999px !important;
  border: none !important;
  background: rgba(255, 255, 255, 0.14) !important;
  color: rgba(236, 238, 241, 0.78) !important;
  font-size: 12px !important;
  line-height: 1;
  padding: 0 !important;
  margin: 0 !important;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
}
.bb-sd-cancel {
  padding: 4px 6px !important;
  margin: 0 !important;
  border-radius: 6px !important;
  border: none !important;
  background: transparent !important;
  color: rgba(236, 238, 241, 0.72) !important;
  font-size: 13px !important;
  font-weight: 400 !important;
  box-shadow: none !important;
  cursor: pointer;
  flex-shrink: 0;
}
.bb-sd-cancel:hover { color: #ffffff !important; }

.bb-sd-body {
  flex: 1;
  width: 100%;
  overflow-y: auto;
  scrollbar-gutter: stable;
  padding: 4px 0 36px 0;
}
.bb-sd-body::-webkit-scrollbar { width: 5px; }
.bb-sd-body::-webkit-scrollbar-thumb { background: rgba(255,255,255,0.12); border-radius: 999px; }

.bb-sd-line {
  width: 100%;
  padding: 10px 18px;
  display: flex;
  flex-direction: column;
  cursor: pointer;
  transition: background 130ms ease;
}
.bb-sd-line:hover { background: rgba(255, 255, 255, 0.045); }
.bb-sd-line-main {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
}
.bb-sd-line-left {
  display: flex;
  align-items: baseline;
  gap: 12px;
  min-width: 0;
  flex: 1;
}
.bb-sd-word {
  font-size: calc(14.5px * var(--bb-fs, 1));
  font-weight: 500;
  color: #eceef1;
  flex-shrink: 0;
}
.bb-sd-word.exact {
  color: #f5a623;
  font-weight: 600;
}
.bb-sd-ipa {
  font-size: calc(12px * var(--bb-fs, 1));
  color: rgba(236, 238, 241, 0.42);
  flex-shrink: 0;
}
.bb-sd-def-inline {
  font-size: calc(13.5px * var(--bb-fs, 1));
  color: rgba(236, 238, 241, 0.56);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.bb-sd-line-right {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}
.bb-sd-star {
  background: transparent !important;
  border: none !important;
  box-shadow: none !important;
  color: rgba(236, 238, 241, 0.44) !important;
  font-size: 15px !important;
  padding: 2px 4px !important;
  margin: 0 !important;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}
.bb-sd-star:hover { color: rgba(236, 238, 241, 0.90) !important; }
.bb-sd-star.on { color: #f5a623 !important; }

/* Full-Page Search Word Detail View (EXACT BuBei macOS Collins/Examples Detail!) */
.bb-sdd-wrap {
  max-width: 540px;
  margin: 26px auto 104px auto;
  padding: 0 20px;
}
.bb-sdd-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
}
.bb-sdd-word {
  font-size: calc(25px * var(--bb-fs, 1));
  font-weight: 700;
  color: #f5a623;
  letter-spacing: -0.01em;
  cursor: pointer;
}
.bb-sdd-phon {
  margin-top: 8px;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
}
.bb-sdd-accent-pill {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  height: 20px;
  padding: 0 7px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.13);
  color: rgba(238, 241, 246, 0.84);
  font-size: 11px;
  font-weight: 500;
}
.bb-sdd-ipa {
  font-size: calc(13.5px * var(--bb-fs, 1));
  color: rgba(238, 241, 246, 0.58);
}
.bb-sdd-defs {
  margin-top: 12px;
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: calc(14.5px * var(--bb-fs, 1));
  line-height: 1.58;
  color: #dce1ec;
}
.bb-sdd-tabs {
  margin-top: 24px;
  display: flex;
  align-items: center;
  gap: 22px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}
.bb-sdd-tab {
  position: relative;
  padding: 0 0 10px 0 !important;
  margin: 0 !important;
  border: none !important;
  background: transparent !important;
  box-shadow: none !important;
  color: rgba(238, 241, 246, 0.52) !important;
  font-size: calc(13.5px * var(--bb-fs, 1)) !important;
  font-weight: 500 !important;
  cursor: pointer;
  transition: color 140ms ease;
}
.bb-sdd-tab:hover { color: rgba(238, 241, 246, 0.88) !important; }
.bb-sdd-tab.active { color: #eef1f6 !important; }
.bb-sdd-tab.active::after {
  content: "";
  position: absolute;
  left: 50%;
  bottom: -1px;
  transform: translateX(-50%);
  width: 18px;
  height: 2px;
  border-radius: 999px;
  background: #f5a623;
}
.bb-sdd-content {
  margin-top: 18px;
  font-size: calc(14.5px * var(--bb-fs, 1));
  line-height: 1.62;
  color: #dce1ec;
}
.bb-sdd-col-head {
  font-size: calc(15px * var(--bb-fs, 1));
  font-weight: 600;
  color: #f5a623;
  margin-bottom: 12px;
}
.bb-sdd-col-item {
  margin-bottom: 16px;
}
.bb-sdd-col-pos {
  font-size: calc(13px * var(--bb-fs, 1));
  font-weight: 600;
  font-style: italic;
  color: #eef1f6;
  margin-bottom: 4px;
}
.bb-sdd-col-pos span {
  font-style: normal;
  font-weight: 400;
  color: rgba(238, 241, 246, 0.52);
  margin-left: 6px;
}
.bb-sdd-col-tran {
  padding-left: 16px;
  font-size: calc(14px * var(--bb-fs, 1));
  color: #dce1ec;
}
.bb-sdd-col-tran strong { color: #ffffff; font-weight: 600; }
.bb-sdd-col-subex {
  margin-top: 6px;
  padding-left: 16px;
  font-size: calc(13.5px * var(--bb-fs, 1));
  color: rgba(220, 225, 236, 0.72);
  cursor: pointer;
}
.bb-sdd-col-subex:hover { color: #eef1f6; }
.bb-sdd-ex-item {
  margin-bottom: 14px;
  padding-bottom: 14px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
  cursor: pointer;
}
.bb-sdd-ex-item:last-child { border-bottom: none; }
.bb-sdd-ex-en { font-size: calc(15px * var(--bb-fs, 1)); color: #eef1f6; line-height: 1.5; }
.bb-sdd-ex-en strong { color: #f5a623; font-weight: 600; }
.bb-sdd-ex-cn { margin-top: 4px; font-size: calc(13.5px * var(--bb-fs, 1)); color: rgba(220, 225, 236, 0.68); }
.bb-sdd-colloc {
  display: flex;
  align-items: baseline;
  gap: 10px;
  margin-bottom: 10px;
  cursor: pointer;
}
.bb-sdd-colloc-en {
  display: inline-block;
  line-height: 1.18;
  padding-bottom: 1px;
  color: #eef1f6;
  border-bottom: 1px dashed rgba(255, 255, 255, 0.28);
}
.bb-sdd-colloc:hover .bb-sdd-colloc-en { color: #ffffff; border-bottom-color: rgba(255, 255, 255, 0.56); }
.bb-sdd-colloc-cn { color: rgba(220, 225, 236, 0.78); font-size: calc(14px * var(--bb-fs, 1)); }
.bb-sdd-syn-btn {
  display: inline-block;
  padding: 4px 10px !important;
  margin: 0 6px 8px 0 !important;
  border-radius: 6px !important;
  border: none !important;
  background: rgba(255, 255, 255, 0.08) !important;
  color: #eef1f6 !important;
  font-size: calc(14px * var(--bb-fs, 1)) !important;
  cursor: pointer;
}
.bb-sdd-syn-btn:hover { background: rgba(255, 255, 255, 0.16) !important; }
.bb-sdd-close {
  position: fixed;
  bottom: 22px;
  left: 50%;
  transform: translateX(-50%);
  z-index: 45;
  width: 36px;
  height: 36px;
  border-radius: 999px !important;
  border: 1px solid rgba(255, 255, 255, 0.08) !important;
  background: rgba(44, 50, 70, 0.94) !important;
  color: rgba(238, 241, 246, 0.88) !important;
  font-size: 18px !important;
  line-height: 1;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 0 !important;
  margin: 0 !important;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.42) !important;
  cursor: pointer;
  transition: background 140ms ease, color 140ms ease;
}
.bb-sdd-close-scrim {
  position: fixed;
  left: 0; right: 0; bottom: 0;
  height: 76px;
  z-index: 44;
  pointer-events: none;
  background: linear-gradient(180deg, rgba(22, 26, 36, 0) 0%, rgba(22, 26, 36, 0.82) 100%);
}
.bb-sdd-close:hover { background: #394059 !important; color: #ffffff !important; }
.bb-sd-clear-hist-wrap {
  margin-top: 22px;
  display: flex;
  justify-content: center;
}
.bb-sd-clear-hist {
  padding: 4px 14px !important;
  margin: 0 !important;
  border-radius: 999px !important;
  border: 1px solid rgba(255, 255, 255, 0.08) !important;
  background: rgba(255, 255, 255, 0.065) !important;
  color: rgba(236, 238, 241, 0.66) !important;
  font-size: 11.5px !important;
  font-weight: 400 !important;
  box-shadow: none !important;
  cursor: pointer;
}
.bb-sd-clear-hist:hover {
  background: rgba(255, 255, 255, 0.12) !important;
  color: #ffffff !important;
}
.bb-hl { color: #f5a623; }

/* Primary / Ghost Buttons (NO hover lift!) */
.bb-primary-amber-btn {
  width: 100%;
  padding: 10px 18px !important;
  margin: 0 !important;
  border-radius: 11px !important;
  border: none !important;
  background: #f59e0b !important;
  color: #141824 !important;
  font-size: 14px !important;
  font-weight: 600 !important;
  cursor: pointer;
  box-shadow: none !important;
  transition: background 150ms ease;
}
.bb-primary-amber-btn:hover { background: #fbbf24 !important; }
.bb-ghost-btn {
  width: 100%;
  padding: 9px 16px !important;
  margin: 0 !important;
  border-radius: 11px !important;
  border: 1px solid rgba(255, 255, 255, 0.12) !important;
  background: rgba(255, 255, 255, 0.05) !important;
  color: rgba(226, 232, 240, 0.78) !important;
  font-size: 13.5px !important;
  font-weight: 500 !important;
  cursor: pointer;
  box-shadow: none !important;
}
.bb-ghost-btn:hover { background: rgba(255, 255, 255, 0.11) !important; color: #fff !important; }

/* Toast */
#bb-toast {
  position: fixed;
  top: 24px;
  left: 50%;
  transform: translateX(-50%) translateY(-14px);
  z-index: 95;
  background: rgba(16, 21, 33, 0.94);
  border: 1px solid rgba(255, 255, 255, 0.14);
  color: #f8fafc;
  padding: 9px 20px;
  border-radius: 999px;
  font-size: 13px;
  font-weight: 400;
  backdrop-filter: blur(18px);
  -webkit-backdrop-filter: blur(18px);
  box-shadow: 0 12px 32px rgba(0, 0, 0, 0.36);
  opacity: 0;
  pointer-events: none;
  transition: opacity 220ms ease, transform 220ms var(--bb-ease);
}
#bb-toast.show { opacity: 1; transform: translateX(-50%) translateY(0); }

/* Dedicated Full-Screen Slide-Up Drawer — Pure Flat Matte BuBei Aesthetic (ZERO gradients / ZERO tech-blue!) */
.bb-panel {
  position: fixed;
  inset: 0;
  z-index: 30;
  background: var(--bb-panel-bg);
  color: var(--bb-text);
  display: flex;
  flex-direction: column;
  opacity: 0;
  transform: translateY(18px);
  transition: opacity 200ms var(--bb-ease), transform 220ms var(--bb-ease);
}
.bb-panel.open { opacity: 1; transform: translateY(0); }
.bb-panel.hidden, .hidden { display: none !important; }

.bb-panel-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 24px 12px 24px;
  flex-shrink: 0;
}
.bb-panel-close {
  width: 34px;
  height: 34px;
  border-radius: 8px !important;
  background: transparent !important;
  border: none !important;
  box-shadow: none !important;
  color: var(--bb-text-2) !important;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 0 !important;
  cursor: pointer;
  transition: background 140ms ease, color 140ms ease;
}
.bb-panel-close:hover { background: var(--bb-card-bg) !important; color: var(--bb-text) !important; }
.bb-panel-title {
  font-size: 15px;
  font-weight: 500;
  color: var(--bb-text);
  letter-spacing: 0.01em;
}

/* Smooth Sliding Segmented Control (EXACT BuBei top pill slider!) */
.bb-segmented {
  position: relative;
  display: inline-flex;
  align-items: center;
  background: #181b25;
  border-radius: 999px;
  padding: 3px;
}
.bb-segmented.compact {
  background: #1d212e;
  padding: 2.5px;
}
.bb-seg-thumb {
  position: absolute;
  top: 3px;
  bottom: 3px;
  left: 0;
  border-radius: 999px;
  background: #323850;
  transition: transform 240ms var(--bb-ease), width 240ms var(--bb-ease);
  pointer-events: none;
  z-index: 0;
}
.bb-segmented.compact .bb-seg-thumb {
  top: 2.5px;
  bottom: 2.5px;
  background: #3a415b;
}
.bb-seg-thumb.no-anim { transition: none !important; }
.bb-seg-btn {
  position: relative;
  z-index: 1;
  padding: 6px 22px !important;
  margin: 0 !important;
  border-radius: 999px !important;
  border: none !important;
  box-shadow: none !important;
  background: transparent !important;
  color: var(--bb-text-2) !important;
  font-size: 13.5px !important;
  font-weight: 500 !important;
  cursor: pointer;
  transition: color 180ms ease;
  white-space: nowrap;
}
.bb-segmented.compact .bb-seg-btn {
  padding: 5px 13px !important;
  font-size: 12.5px !important;
}
.bb-seg-btn.active {
  color: var(--bb-text) !important;
}

.bb-panel-body {
  flex: 1;
  overflow-y: scroll;
  scrollbar-gutter: stable;
  padding: 8px 24px 48px 24px;
}
.bb-panel-body::-webkit-scrollbar { width: 6px; }
.bb-panel-body::-webkit-scrollbar-thumb { background: #34394e; border-radius: 999px; }

.bb-pane {
  max-width: 580px;
  margin: 0 auto;
}

.bb-sec-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin: 22px 0 10px 0;
  padding: 0 2px;
}
.bb-sec-row:first-child { margin-top: 6px; }
.bb-sec-title {
  font-size: calc(14px * var(--bb-fs, 1));
  font-weight: 500;
  color: #d6dbe7;
}
.bb-amber-pill {
  background: var(--bb-amber-soft) !important;
  color: var(--bb-amber) !important;
  border: none !important;
  box-shadow: none !important;
  border-radius: 999px !important;
  padding: 4px 13px !important;
  margin: 0 !important;
  font-size: 12px !important;
  font-weight: 500 !important;
  cursor: pointer;
  transition: opacity 140ms ease;
}
.bb-amber-pill:hover { opacity: 0.88; }

.bb-card {
  background: var(--bb-card-bg);
  border-radius: 12px;
  padding: 18px 20px;
  border: none;
}

/* Personal Center — Clean Flat Account Card (NO gradient / NO neon cyan!) */
.bb-profile-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  background: var(--bb-card-bg);
  border: none;
  border-radius: 12px;
  padding: 15px 18px;
}
.bb-profile-left { display: flex; align-items: center; gap: 13px; min-width: 0; }
.bb-profile-ava {
  width: 40px; height: 40px; border-radius: 999px;
  background: #363d56;
  display: flex; align-items: center; justify-content: center;
  color: var(--bb-text); font-size: 15px; font-weight: 600; flex-shrink: 0;
}
.bb-profile-name { font-size: calc(14.5px * var(--bb-fs, 1)); font-weight: 500; color: var(--bb-text); }
.bb-profile-sub { margin-top: 3px; font-size: calc(12.5px * var(--bb-fs, 1)); color: var(--bb-text-2); display: flex; align-items: center; gap: 6px; }
.bb-sync-dot { width: 6px; height: 6px; border-radius: 999px; background: #6c7387; flex-shrink: 0; }
.bb-sync-dot.on { background: var(--bb-amber); }
.bb-sync-btn {
  flex-shrink: 0; padding: 6px 14px !important; margin: 0 !important;
  border-radius: 999px !important; border: none !important;
  background: var(--bb-surface-2) !important; color: var(--bb-text) !important;
  font-size: 12.5px !important; font-weight: 500 !important; box-shadow: none !important; cursor: pointer;
  transition: background 140ms ease;
}
.bb-sync-btn:hover { background: #414862 !important; }

/* Plan Card — Humble BuBei Layout with Collapsed Daily-Goal Adjuster */
.bb-plan-card {
  background: var(--bb-card-bg);
  border-radius: 12px;
  padding: 18px 20px 0 20px;
}
.bb-book-row { display: flex; align-items: center; gap: 15px; margin-bottom: 18px; }
.bb-book-cover {
  position: relative;
  width: 52px; height: 68px; border-radius: 6px; overflow: hidden;
  background: #1b5675;
  display: flex; flex-direction: column; justify-content: flex-start; gap: 2px;
  padding: 6px 6px; flex-shrink: 0;
}
.bb-book-cover::after {
  content: "";
  position: absolute;
  right: -8px;
  bottom: -6px;
  width: 34px;
  height: 44px;
  background: #141f38;
  transform: skewX(-16deg);
}
.bb-book-cover::before {
  content: "";
  position: absolute;
  left: 0;
  bottom: 0;
  width: 24px;
  height: 34px;
  background: #dde8ee;
  clip-path: polygon(0 0, 100% 0, 74% 100%, 0 100%);
}
.bb-book-cover-tag {
  position: relative; z-index: 1;
  font-size: 7.5px; font-weight: 600; letter-spacing: 0.04em; color: rgba(255,255,255,0.78);
}
.bb-book-cover-name {
  position: relative; z-index: 1;
  font-size: 11px; font-weight: 700; color: #ffffff; line-height: 1.1;
}
.bb-book-info { flex: 1; min-width: 0; }
.bb-book-name { font-size: calc(16px * var(--bb-fs, 1)); font-weight: 500; color: var(--bb-text); }
.bb-book-sub { margin-top: 6px; font-size: calc(12.5px * var(--bb-fs, 1)); color: var(--bb-text-2); }

.bb-progress-track { width: 100%; height: 5px; border-radius: 999px; background: var(--bb-surface-2); overflow: hidden; display: flex; }
.bb-progress-fill-mastered { height: 100%; background: var(--bb-amber); }
.bb-progress-fill-learning { height: 100%; background: #c9861c; }
.bb-progress-meta { display: flex; justify-content: space-between; margin-top: 8px; font-size: 12.5px; color: var(--bb-text-2); font-variant-numeric: tabular-nums; }
.bb-card-divider { height: 1px; background: var(--bb-divider); margin: 16px 0; }

.bb-plan-foot {
  display: flex; align-items: center; justify-content: space-between;
  margin-top: 16px; padding: 14px 0;
  border-top: 1px solid var(--bb-divider);
}
.bb-plan-foot-txt { font-size: calc(14px * var(--bb-fs, 1)); font-weight: 400; color: var(--bb-text); font-variant-numeric: tabular-nums; }
.bb-text-link {
  background: transparent !important; border: none !important; box-shadow: none !important;
  padding: 2px 4px !important; margin: 0 !important;
  color: var(--bb-amber) !important; font-size: 13.5px !important; font-weight: 500 !important; cursor: pointer;
}
.bb-text-link:hover { opacity: 0.82; }

.bb-daily-editor {
  padding: 0 0 16px 0;
}
.bb-custom-daily-wrap { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
.bb-custom-input-group { display: inline-flex; align-items: center; gap: 8px; }
.bb-num-input {
  width: 72px; padding: 6px 10px; border-radius: 8px; background: #1d212e;
  border: 1px solid #383e54; color: var(--bb-text);
  font-size: 13.5px; font-weight: 500; text-align: center; outline: none;
  font-variant-numeric: tabular-nums;
}
.bb-num-input:focus { border-color: var(--bb-amber); }
.bb-small-save {
  padding: 6px 14px !important; margin: 0 !important; border-radius: 8px !important;
  border: none !important; background: var(--bb-amber) !important; color: #1b1f2b !important;
  font-size: 12.5px !important; font-weight: 600 !important; box-shadow: none !important; cursor: pointer;
}
.bb-small-save:hover { opacity: 0.90; }

.bb-preset-row { display: grid; grid-template-columns: repeat(5, 1fr); gap: 8px; margin-top: 10px; }
.bb-preset-btn {
  padding: 6px 8px !important; margin: 0 !important; border-radius: 8px !important;
  background: #212536 !important;
  border: none !important;
  color: var(--bb-text-2) !important; font-size: 12.5px !important; font-weight: 500 !important;
  box-shadow: none !important; cursor: pointer;
  transition: background 140ms ease, color 140ms ease;
}
.bb-preset-btn:hover { background: var(--bb-surface-2) !important; color: var(--bb-text) !important; }
.bb-preset-btn.active {
  background: var(--bb-amber-soft) !important;
  color: var(--bb-amber) !important;
}

.bb-deck-switcher { padding: 10px 0 14px 0; border-top: 1px solid var(--bb-divider); }
.bb-deck-opt {
  display: flex; justify-content: space-between; padding: 9px 12px; border-radius: 8px;
  cursor: pointer; color: var(--bb-text); font-size: 13.5px; font-weight: 400;
}
.bb-deck-opt:hover { background: var(--bb-surface-2); }
.bb-deck-opt.active { background: var(--bb-amber-soft); color: var(--bb-amber); }

/* Stats Overview (2x2 BuBei grid) + Separate Check-in Calendar Card */
.bb-card-head {
  display: flex; align-items: center; justify-content: space-between;
  margin-bottom: 18px;
}
.bb-card-head-title { font-size: 14px; font-weight: 500; color: var(--bb-text); }
.bb-stats-grid { display: grid; grid-template-columns: 1fr 1fr; row-gap: 20px; column-gap: 28px; }
.bb-stat-label {
  display: inline-flex; align-items: center; gap: 7px;
  font-size: 12.5px; color: #b4bac8; margin-bottom: 6px;
}
.bb-stat-val {
  font-size: 24px; font-weight: 600; color: #ffffff;
  font-variant-numeric: tabular-nums; line-height: 1.2; padding-left: 20px;
}
.bb-stat-val span { font-size: 12px; font-weight: 400; color: var(--bb-text-3); margin-left: 3px; }

.bb-cal-card {
  background: var(--bb-card-bg);
  border-radius: 12px;
  padding: 16px 20px 18px 20px;
  margin-top: 12px;
}
.bb-cal-streak { font-size: 12.5px; color: var(--bb-text-2); font-weight: 400; }
.bb-cal-row { display: grid; grid-template-columns: repeat(7, 1fr); text-align: center; gap: 4px; }
.bb-cal-label { font-size: 11px; color: var(--bb-text-3); margin-bottom: 10px; letter-spacing: 0.02em; }
.bb-cal-label.today { color: var(--bb-amber); font-weight: 500; }
.bb-cal-circle {
  width: 28px; height: 28px; line-height: 28px; margin: 0 auto; border-radius: 999px;
  font-size: 12.5px; font-weight: 500; color: #d6dbe7;
  font-variant-numeric: tabular-nums;
}
.bb-cal-circle.checked { background: var(--bb-amber); color: #1d212e; font-weight: 600; }
.bb-cal-circle.today:not(.checked) { border: 1.5px solid var(--bb-amber); color: var(--bb-amber); cursor: pointer; }

/* Word Library (Flat matte surfaces — ZERO neon cyan/blue!) */
.bb-lib-toolbar { display: flex; flex-direction: column; gap: 12px; margin-bottom: 14px; }
.bb-search-input {
  width: 100%; padding: 10px 14px; border-radius: 10px; background: var(--bb-card-bg);
  border: 1px solid transparent; color: var(--bb-text); font-size: 13.5px; outline: none;
}
.bb-search-input:focus { border-color: #464e6a; }
.bb-filter-pills { display: flex; flex-wrap: wrap; gap: 7px; }
.bb-filter-pill {
  padding: 5px 12px !important; margin: 0 !important; border-radius: 999px !important;
  background: var(--bb-card-bg) !important; border: none !important;
  color: var(--bb-text-2) !important; font-size: 12.5px !important; font-weight: 500 !important;
  box-shadow: none !important; cursor: pointer;
  transition: background 140ms ease, color 140ms ease;
}
.bb-filter-pill.active {
  background: var(--bb-amber-soft) !important;
  color: var(--bb-amber) !important;
}
.bb-vocab-list { display: flex; flex-direction: column; gap: 8px; }
.bb-vocab-item {
  background: var(--bb-card-bg); border: none;
  border-radius: 10px; padding: 13px 16px; cursor: pointer;
  transition: background 140ms ease;
}
.bb-vocab-item:hover { background: #30364d; }
.bb-vocab-top { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.bb-vocab-left { display: flex; align-items: baseline; gap: 10px; flex-wrap: wrap; }
.bb-vocab-word { font-size: calc(15.5px * var(--bb-fs, 1)); font-weight: 500; color: var(--bb-text); }
.bb-vocab-ipa { font-size: calc(12.5px * var(--bb-fs, 1)); color: var(--bb-text-3); }
.bb-vocab-meaning { font-size: calc(13.5px * var(--bb-fs, 1)); color: #b9c0d0; margin-top: 4px; }
.bb-vocab-actions { display: flex; align-items: center; gap: 6px; flex-shrink: 0; }
.bb-tag-chip { font-size: 11px; padding: 2px 8px; border-radius: 999px; font-weight: 500; }
.bb-tag-chip.new { background: #32384e; color: #a7aec0; }
.bb-tag-chip.learning { background: var(--bb-amber-soft); color: var(--bb-amber); }
.bb-tag-chip.mastered { background: #263c38; color: #86cbb9; }
.bb-mini-btn {
  width: 28px; height: 28px; border-radius: 7px !important; background: #32384e !important;
  border: none !important; box-shadow: none !important; color: var(--bb-text-2) !important;
  display: inline-flex; align-items: center; justify-content: center; padding: 0 !important; margin: 0 !important; cursor: pointer;
}
.bb-mini-btn:hover { background: #3e4560 !important; color: var(--bb-text) !important; }
.bb-mini-btn.starred { color: var(--bb-amber) !important; }
.bb-vocab-detail {
  margin-top: 11px; padding-top: 11px; border-top: 1px solid var(--bb-divider);
  font-size: 13px; color: #c7cddb; line-height: 1.55;
}

/* Smart Vision Importer Tab — Flat Humble Surface */
.bb-drop-zone {
  border: 1.5px dashed #434a64;
  border-radius: 10px;
  padding: 22px 18px;
  text-align: center;
  background: #222737;
  cursor: pointer;
  transition: border-color 150ms ease, background 150ms ease;
}
.bb-drop-zone:hover {
  border-color: var(--bb-amber);
  background: #272c3f;
}
.bb-drop-title { font-size: 14.5px; font-weight: 500; color: var(--bb-text); margin-top: 8px; }
.bb-drop-sub { font-size: 12.5px; color: var(--bb-text-2); margin-top: 4px; }
.bb-file-chip {
  margin-top: 10px; display: inline-flex; align-items: center; gap: 8px;
  padding: 4px 12px; border-radius: 999px; background: var(--bb-amber-soft);
  color: var(--bb-amber); font-size: 12px; font-weight: 500;
}
.bb-textarea {
  width: 100%; min-height: 88px; margin-top: 12px; padding: 11px 13px;
  border-radius: 10px; background: #1e2230; border: 1px solid #34394e;
  color: var(--bb-text); font-size: 13.5px; font-family: inherit; outline: none; resize: vertical;
}
.bb-textarea:focus { border-color: var(--bb-amber); }
.bb-field-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-top: 12px; }
.bb-text-input, .bb-select {
  width: 100%; padding: 8px 12px; border-radius: 8px; background: #1e2230;
  border: 1px solid #34394e; color: var(--bb-text); font-size: 13px; outline: none;
}
.bb-text-input:focus, .bb-select:focus { border-color: var(--bb-amber); }
.bb-preview-list { margin-top: 12px; max-height: 290px; overflow-y: auto; display: flex; flex-direction: column; gap: 6px; }
.bb-preview-row {
  display: flex; align-items: center; justify-content: space-between; gap: 10px;
  padding: 9px 12px; border-radius: 8px; background: #222737; font-size: 13px;
}

/* Wallpapers & Prefs: STRICT 2x3 (6 cards) + BARE refresh arrow + frosted blur swap */
.bb-wp-refresh-arrow {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  color: var(--bb-text-2);
  cursor: pointer;
  user-select: none;
  background: transparent;
  border: none;
  padding: 2px;
  transition: color 150ms ease, opacity 180ms ease;
}
.bb-wp-refresh-arrow:hover:not(.cooldown) {
  color: var(--bb-text);
}
.bb-wp-refresh-arrow.cooldown {
  opacity: 0.34;
  cursor: default;
}
.bb-wp-refresh-arrow.spinning .bb-wp-arrow-svg {
  animation: bbSpinOnce 520ms var(--bb-ease);
}
.bb-wp-cd {
  font-size: 11.5px;
  font-variant-numeric: tabular-nums;
  color: var(--bb-text-3);
}
.bb-wp-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
}
.bb-wp-card {
  position: relative;
  border-radius: 9px;
  overflow: hidden;
  aspect-ratio: 16 / 10;
  border: 2px solid transparent;
  cursor: pointer;
  background: #1a1e2a;
  transition: border-color 180ms ease;
}
.bb-wp-card:hover { border-color: rgba(255,255,255,0.28); }
.bb-wp-card.active { border-color: var(--bb-amber); }
.bb-wp-card img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
  pointer-events: none;
  -webkit-user-drag: none;
  filter: blur(0px) brightness(1);
  opacity: 1;
  transform: scale(1);
  transition: filter 320ms var(--bb-ease), opacity 280ms ease, transform 340ms var(--bb-ease);
}
.bb-wp-card.blurring img {
  filter: blur(18px) brightness(0.72);
  opacity: 0.32;
  transform: scale(1.07);
}
.bb-wp-card-cap {
  position: absolute;
  inset: auto 0 0 0;
  padding: 18px 9px 7px 9px;
  pointer-events: none;
  background: linear-gradient(180deg, transparent, rgba(16, 19, 28, 0.84));
  transition: opacity 240ms ease;
}
.bb-wp-card.blurring .bb-wp-card-cap {
  opacity: 0;
}
.bb-wp-card-title { font-size: 12px; font-weight: 500; color: #fff; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.bb-wp-card-sub { font-size: 10.5px; color: rgba(238,241,246,0.68); margin-top: 1px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

.bb-menu-card { padding: 2px 16px; }
.bb-menu-row {
  width: 100%; display: flex; align-items: center; justify-content: space-between; gap: 16px;
  padding: 14px 2px !important; margin: 0 !important; background: transparent !important;
  border: none !important; border-bottom: 1px solid var(--bb-divider) !important;
  border-radius: 0 !important; box-shadow: none !important; color: var(--bb-text) !important;
  font-size: calc(14px * var(--bb-fs, 1)) !important; font-weight: 400 !important; text-align: left; cursor: pointer;
}
.bb-menu-row:last-child { border-bottom: none !important; }
.bb-menu-hint { font-size: calc(12px * var(--bb-fs, 1)); color: var(--bb-text-2); margin-top: 3px; }
.bb-fsrs-badge {
  display: inline-flex; align-items: center; gap: 4px;
  padding: 4px 10px; border-radius: 999px;
  background: #32384e; color: #c7cddb;
  font-size: 12px; font-weight: 500; flex-shrink: 0;
}

/* Silky Springy Toggle Switch Slider */
.bb-switch { position: relative; display: inline-block; width: 42px; height: 24px; flex-shrink: 0; }
.bb-switch input { opacity: 0; width: 0; height: 0; }
.bb-slider {
  position: absolute; inset: 0; border-radius: 999px; background: #3b4157;
  transition: background 220ms var(--bb-ease); cursor: pointer;
}
.bb-slider::before {
  content: ""; position: absolute; width: 18px; height: 18px; left: 3px; top: 3px;
  border-radius: 999px; background: #eef1f6;
  transition: transform 240ms cubic-bezier(0.34, 1.35, 0.64, 1), width 160ms ease;
}
.bb-switch:active .bb-slider::before { width: 21px; }
.bb-switch input:checked + .bb-slider { background: var(--bb-amber); }
.bb-switch input:checked + .bb-slider::before { transform: translateX(18px); }
.bb-switch:active input:checked + .bb-slider::before { transform: translateX(15px); }
</style>
""" + render_study_overlay_css()


def render_home_html(
    mw: Any,
    addon_pkg: str,
    just_finished: bool = False,
) -> str:
    user_state = load_user_state()
    wp = get_current_wallpaper(user_state)
    wp_url = f"/_addons/{addon_pkg}/web/wallpapers/{wp['file']}"
    fallback_wp_url = f"/_addons/{addon_pkg}/web/wallpapers/cantabria.jpg"
    displayed_wps, wp_cd_rem, wp_pool_size = get_displayed_wallpapers(addon_pkg, user_state)

    deck = get_active_deck_info(mw)
    stats = get_study_stats(mw, user_state)
    sync_info = get_sync_info(mw)
    vocab_list = get_deck_vocabulary_list(mw, deck["did"])
    daily_word, daily_gloss = get_daily_word()

    deck_name = html.escape(deck["name"])
    new_cnt = deck["new_count"]
    rev_cnt = deck["due_review"]
    eta_mins = deck.get("next_review_eta_mins", 0)
    total_cards = deck["total_cards"]
    learned_cards = deck["learned_cards"]
    mastered_cards = deck["mastered_cards"]
    learning_cards = deck["learning_cards"]
    per_day = deck["per_day"]
    days_left = deck["days_left"]

    round_size = int(user_state.get("round_size", 15))
    post_review_spelling = bool(user_state.get("post_review_spelling", True))
    post_sp_checked = "checked" if post_review_spelling else ""
    auto_audio_checked = "checked" if user_state.get("auto_audio", True) else ""
    auto_ex_audio_checked = "checked" if user_state.get("auto_example_audio", True) else ""
    native_tb_checked = "checked" if user_state.get("show_native_toolbar", False) else ""
    cur_accent = user_state.get("accent", "uk")
    cur_font_size = user_state.get("font_size", "md")
    if cur_font_size not in ("sm", "md", "lg"):
        cur_font_size = "md"

    mastered_pct = (mastered_cards / total_cards * 100.0) if total_cards > 0 else 0.0
    learning_pct = (learning_cards / total_cards * 100.0) if total_cards > 0 else 0.0
    cover_short = "IELTS" if ("ielts" in deck["name"].lower() or "雅思" in deck["name"]) else deck["name"][:8]

    checked_today = stats["checked_in_today"]
    streak = stats["streak"]

    if rev_cnt == 0 and eta_mins > 0:
        hrs, mins = divmod(eta_mins, 60)
        rev_eta_txt = f"约 {hrs}h{mins}m 后复习" if hrs else f"约 {mins} 分钟后复习"
    else:
        rev_eta_txt = ""

    # Center Big Check-in Square HTML (ONLY rendered when user hasn't checked in today!)
    center_checkin_html = ""
    if not checked_today:
        center_checkin_html = f"""
        <button id="bb-center-checkin" class="bb-center-checkin" onclick="bbDoCheckin()" title="点击完成今日签到打卡">
          <div class="bb-ci-icon-ring">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
              <rect x="3" y="4" width="18" height="18" rx="3"/>
              <line x1="16" y1="2" x2="16" y2="6"/>
              <line x1="8" y1="2" x2="8" y2="6"/>
              <path d="M9 14l2 2 4-4"/>
            </svg>
          </div>
          <div class="bb-ci-sq-title">今日签到</div>
          <div class="bb-ci-sq-sub">已连续 {streak} 天</div>
        </button>
        """

    # Personal Center Cloud Sync text
    if sync_info["signed_in"]:
        ava_letter = (sync_info["username"][0] if sync_info["username"] else "A").upper()
        prof_name = html.escape(sync_info["username"] or "AnkiWeb 云端账号")
        prof_sub = '<span class="bb-sync-dot on"></span><span>已连接 AnkiWeb 云端 · 多台电脑与手机自动同步进度</span>'
        sync_btn_txt = "立即云端同步"
    else:
        ava_letter = "A"
        prof_name = "本地学习账号"
        prof_sub = '<span class="bb-sync-dot"></span><span>登录 AnkiWeb 云同步，可在多台电脑间无缝同步词库与进度</span>'
        sync_btn_txt = "登录云同步"

    # Calendar HTML (EXACT BuBei: today's weekday label in amber + 今 inside circle!)
    cal_parts = []
    for item in stats["week_days"]:
        lbl_cls = "bb-cal-label today" if item["is_today"] else "bb-cal-label"
        cls = "bb-cal-circle"
        onclick = ""
        if item["checked"]:
            cls += " checked"
            txt = "今" if item["is_today"] else str(item["day"])
        elif item["is_today"]:
            cls += " today"
            txt = "今"
            onclick = 'onclick="bbDoCheckin()" title="点击完成今日签到"'
        else:
            txt = str(item["day"])
        cal_parts.append(
            f'<div class="bb-cal-item"><div class="{lbl_cls}">{item["label"]}</div><div class="{cls}" {onclick}>{txt}</div></div>'
        )
    cal_html = "".join(cal_parts)

    # 7-day chart HTML
    chart_parts = []
    max_7d = max(1, stats["max_7d"])
    for c in stats["chart_7d"]:
        h_px = int(round((c["count"] / max_7d) * 52)) if c["count"] > 0 else 4
        bar_cls = "bb-bar-rect" + (" today" if c["is_today"] and c["count"] > 0 else (" has" if c["count"] > 0 else ""))
        chart_parts.append(
            f'<div class="bb-bar-col"><div class="bb-bar-num">{c["count"] if c["count"] > 0 else ""}</div>'
            f'<div class="{bar_cls}" style="height:{max(4, h_px)}px;"></div>'
            f'<div class="bb-bar-lbl">{"今日" if c["is_today"] else c["label"]}</div></div>'
        )
    chart_html = "".join(chart_parts)

    # Wallpaper gallery HTML — strictly 2x3 = 6 cards from the 100-item catalog (draggable="false" + onerror fallback!)
    wp_cards = []
    for w in displayed_wps:
        wurl = w["url"]
        act = "active" if w["id"] == wp["id"] else ""
        wp_cards.append(
            f"""
            <div class="bb-wp-card {act}" data-wp="{w['id']}" data-url="{wurl}" onclick="bbSelectWallpaper(this.dataset.wp, this.dataset.url)">
              <img src="{wurl}" alt="{html.escape(w['title'])}" loading="eager" draggable="false" onerror="this.onerror=null;this.src='{fallback_wp_url}';">
              <div class="bb-wp-card-cap">
                <div class="bb-wp-card-title">{html.escape(w['title'])}</div>
                <div class="bb-wp-card-sub">{html.escape(w['subtitle'])}</div>
              </div>
            </div>
            """
        )
    wp_gallery_html = "".join(wp_cards)

    # Deck switcher HTML
    deck_opts_html = "".join(
        f'<div class="bb-deck-opt {"active" if d["did"] == deck["did"] else ""}" onclick="pycmd(\'bubei:select_deck:{d["did"]}\')">'
        f'<span>{html.escape(d["name"])}</span><span style="opacity:.62;font-size:12px;">{d["total"]} 词</span></div>'
        for d in deck["all_decks"]
    )

    ai_provider = html.escape(user_state.get("ai_provider", "gemini"))
    ai_api_key = html.escape(user_state.get("ai_api_key", ""))
    ai_base_url = html.escape(user_state.get("ai_base_url", "https://api.openai.com/v1"))
    ai_model = html.escape(user_state.get("ai_model", "gemini-2.5-flash"))

    vocab_json = json.dumps(vocab_list, ensure_ascii=False).replace("</", "<\\/")
    search_history_json = json.dumps(user_state.get("search_history") or [], ensure_ascii=False).replace("</", "<\\/")

    return f"""
<div id="bubei-home" data-fs="{cur_font_size}">
  <img id="bb-wp-a" class="bb-wp-layer active" src="{wp_url}" alt="" draggable="false">
  <img id="bb-wp-b" class="bb-wp-layer inactive" src="{wp_url}" alt="" draggable="false">
  <div class="bb-vignette"></div>

  <!-- Minimal Top Bar: ONLY left subtle circular avatar (EXACT BuBei macOS Home!) -->
  <div class="bb-top-bar">
    <button class="bb-avatar-btn" onclick="bbOpenPanel('profile')" title="个人中心 · 云同步与学习计划">
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">
        <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/>
        <circle cx="12" cy="7" r="4"/>
      </svg>
      {'' if checked_today else '<span id="bb-ava-dot" class="bb-avatar-dot"></span>'}
    </button>
  </div>

  <!-- Center Stage: ONLY One Daily Word (~26% from top) + (if unchecked) Vibrant Check-in Square -->
  <div class="bb-center-stage">
    <div class="bb-daily-wrap" onclick="bbTapDailyWord()" title="点击听真人发音与释义">
      <div class="bb-daily-word">{html.escape(daily_word)}</div>
      <div id="bb-daily-gloss" class="bb-daily-gloss">{html.escape(daily_gloss)}</div>
    </div>

    {center_checkin_html}
  </div>

  <!-- Bottom Area: EXACT BuBei Proportions — Vibrant Borderless Learn/Review + 3 Minimal Edge Icons! -->
  <div class="bb-bottom-area">
    <div class="bb-action-grid">
      <button class="bb-action-card" onclick="bbStartLearn()">
        <div class="bb-action-head">
          <span class="bb-action-title">Learn</span>
          <span class="bb-kbd">L</span>
        </div>
        <div id="bb-new-cnt" class="bb-action-count">{new_cnt}</div>
      </button>

      <button class="bb-action-card" onclick="bbStartReview()">
        <div class="bb-action-head">
          <span class="bb-action-title">Review</span>
          <span class="bb-kbd">R</span>
        </div>
        <div id="bb-rev-cnt" class="bb-action-count">{rev_cnt}</div>
        <div id="bb-rev-eta" class="bb-action-eta">{html.escape(rev_eta_txt)}</div>
      </button>
    </div>

    <div class="bb-bottom-icons">
      <button class="bb-bottom-icon" onclick="bbOpenPanel('profile')" title="个人中心">
        <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">
          <path d="M22 10v6M2 10l10-5 10 5-10 5z"/>
          <path d="M6 12v5c3 3 9 3 12 0v-5"/>
        </svg>
      </button>

      <button class="bb-bottom-icon" onclick="bbOpenPanel('library')" title="词书与导入">
        <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">
          <rect x="4" y="6" width="16" height="14" rx="2.5"/>
          <path d="M8 6V4.5A1.5 1.5 0 0 1 9.5 3h5A1.5 1.5 0 0 1 16 4.5V6"/>
          <line x1="9" y1="12" x2="15" y2="12"/>
        </svg>
      </button>

      <button class="bb-bottom-icon" onclick="bbOpenPanel('prefs')" title="壁纸与偏好">
        <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">
          <rect x="3" y="4" width="18" height="16" rx="2.5"/>
          <circle cx="8.5" cy="9.5" r="1.4"/>
          <polyline points="21 15 16 10 6 20"/>
        </svg>
      </button>
    </div>
  </div>

  <!-- Pull-Down Minimal Search Overlay (EXACT BuBei macOS look!) -->
  <div id="bb-search-drawer" class="bb-search-drawer hidden">
    <div class="bb-sd-top">
      <div class="bb-sd-input-box">
        <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="rgba(236,238,241,0.44)" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">
          <circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>
        </svg>
        <input id="bb-sd-input" class="bb-sd-input" type="text" autocomplete="off" spellcheck="false"
               placeholder="输入要查询的英文或中文" oninput="bbOnSearchInput()">
        <button id="bb-sd-clear" class="bb-sd-clear hidden" onclick="bbClearSearchInput()" title="清空">×</button>
      </div>
      <button class="bb-sd-cancel" onclick="bbCloseSearch()">取消</button>
    </div>
    <div id="bb-sd-body" class="bb-sd-body"></div>
    <div id="bb-sd-detail-scrim" class="bb-sdd-close-scrim hidden"></div>
    <button id="bb-sd-detail-close" class="bb-sdd-close hidden" onclick="bbCloseSearchDetail()" title="返回搜索列表 (Esc)">×</button>
  </div>

  <!-- Immersive Full-Screen Study Overlay (Learn / Review / 4-Choice / Detail / Summary / Spelling) -->
  {render_study_overlay_html(wp_url)}

  <div id="bb-toast"></div>

  <!-- Dedicated Slide-Up Drawer (strictly bound per bottom entry: 左=个人中心 / 中=词书与导入 / 右=壁纸与偏好) -->
  <div id="bb-panel" class="bb-panel hidden">
    <div class="bb-panel-header">
      <button class="bb-panel-close" onclick="bbClosePanel()" title="返回首页 (Esc)">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
          <polyline points="6 9 12 15 18 9"/>
        </svg>
      </button>

      <div id="bb-panel-title" class="bb-panel-title hidden">个人中心</div>
      <div id="bb-books-seg" class="bb-segmented hidden">
        <span class="bb-seg-thumb"></span>
        <button id="bb-tab-library" class="bb-seg-btn active" onclick="bbSwitchTab('library')">词书</button>
        <button id="bb-tab-ai" class="bb-seg-btn" onclick="bbSwitchTab('ai')">智能导入</button>
      </div>

      <div style="width:34px;"></div>
    </div>

    <div class="bb-panel-body">
      <!-- TAB 1: 个人中心 (Pure flat humble BuBei layout!) -->
      <div id="bb-pane-profile" class="bb-pane">
        <div class="bb-sec-row">
          <div class="bb-sec-title">账号</div>
        </div>
        <div class="bb-profile-card">
          <div class="bb-profile-left">
            <div class="bb-profile-ava">{ava_letter}</div>
            <div>
              <div class="bb-profile-name">{prof_name}</div>
              <div class="bb-profile-sub">{prof_sub}</div>
            </div>
          </div>
          <button class="bb-sync-btn" onclick="pycmd('bubei:sync')">{sync_btn_txt}</button>
        </div>

        <div class="bb-sec-row">
          <div class="bb-sec-title">计划</div>
          <button class="bb-amber-pill" onclick="bbToggleDeckSwitcher()">换本词书</button>
        </div>

        <div class="bb-plan-card">
          <div class="bb-book-row">
            <div class="bb-book-cover">
              <div class="bb-book-cover-tag">VOCAB</div>
              <div class="bb-book-cover-name">{html.escape(cover_short)}</div>
            </div>
            <div class="bb-book-info">
              <div class="bb-book-name">{deck_name}</div>
              <div class="bb-book-sub">已掌握 {mastered_cards} · 学习中 {learning_cards} · 未学 {deck['unseen_cards']}</div>
            </div>
          </div>

          <div class="bb-progress-track">
            <div class="bb-progress-fill-mastered" style="width:{mastered_pct:.1f}%;"></div>
            <div class="bb-progress-fill-learning" style="width:{learning_pct:.1f}%;"></div>
          </div>
          <div class="bb-progress-meta">
            <span>已学习 {learned_cards}/{total_cards}</span>
            <span>剩余 {days_left} 天</span>
          </div>

          <div class="bb-plan-foot">
            <span id="bb-perday-summary" class="bb-plan-foot-txt">每日新学 {per_day} 词</span>
            <button id="bb-daily-toggle-btn" class="bb-text-link" onclick="bbToggleDailyEditor()">调整</button>
          </div>

          <div id="bb-daily-editor" class="bb-daily-editor hidden">
            <div class="bb-custom-daily-wrap">
              <span style="font-size:13px;color:var(--bb-text-2);">自定义每日新学词数</span>
              <div class="bb-custom-input-group">
                <input id="bb-custom-perday" class="bb-num-input" type="number" min="1" max="999" value="{per_day}">
                <span style="font-size:12.5px;color:var(--bb-text-2);">词/天</span>
                <button class="bb-small-save" onclick="bbApplyCustomPerDay()">保存</button>
              </div>
            </div>
            <div class="bb-preset-row">
              <button class="bb-preset-btn {'active' if per_day == 15 else ''}" onclick="bbSetPerDay(15)">15 词</button>
              <button class="bb-preset-btn {'active' if per_day == 20 else ''}" onclick="bbSetPerDay(20)">20 词</button>
              <button class="bb-preset-btn {'active' if per_day == 30 else ''}" onclick="bbSetPerDay(30)">30 词</button>
              <button class="bb-preset-btn {'active' if per_day == 50 else ''}" onclick="bbSetPerDay(50)">50 词</button>
              <button class="bb-preset-btn {'active' if per_day >= total_cards and total_cards > 0 else ''}" onclick="bbSetPerDay({max(total_cards, 150)})">全部</button>
            </div>
          </div>

          <div id="bb-deck-switcher" class="bb-deck-switcher hidden">
            {deck_opts_html}
          </div>
        </div>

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
              <div class="bb-stat-val">{stats['today_words']}<span>词</span></div>
            </div>
            <div>
              <div class="bb-stat-label">
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="#c86b85" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 17 9 11 13 15 21 7"/></svg>
                <span>累计学习</span>
              </div>
              <div class="bb-stat-val">{stats['total_words']}<span>词</span></div>
            </div>
            <div>
              <div class="bb-stat-label">
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="#dfb24b" stroke-width="2.1" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><polyline points="12 7 12 12 15.5 14"/></svg>
                <span>今日时长</span>
              </div>
              <div class="bb-stat-val">{stats['today_mins']}<span>分钟</span></div>
            </div>
            <div>
              <div class="bb-stat-label">
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="#cf6d6d" stroke-width="2.1" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><polyline points="12 7 12 12 15.5 14"/></svg>
                <span>累计时长</span>
              </div>
              <div class="bb-stat-val">{stats['total_mins']}<span>分钟</span></div>
            </div>
          </div>
        </div>

        <div class="bb-cal-card">
          <div class="bb-card-head" style="margin-bottom:14px;">
            <span class="bb-card-head-title">签到日历</span>
            <span id="bb-cal-streak" class="bb-cal-streak">连续签到 {streak} 天</span>
          </div>
          <div class="bb-cal-row">{cal_html}</div>
        </div>
      </div>

      <!-- TAB 2: 词库 -->
      <div id="bb-pane-library" class="bb-pane hidden">
        <div class="bb-lib-toolbar">
          <input id="bb-search" class="bb-search-input" type="text" placeholder="筛选当前词书内的英文单词或中文释义..." oninput="bbRenderVocab()">
          <div class="bb-filter-pills">
            <button class="bb-filter-pill active" data-f="all" onclick="bbSetFilter('all')">全部 ({total_cards})</button>
            <button class="bb-filter-pill" data-f="new" onclick="bbSetFilter('new')">未学 ({deck['unseen_cards']})</button>
            <button class="bb-filter-pill" data-f="learning" onclick="bbSetFilter('learning')">学习中 ({learning_cards})</button>
            <button class="bb-filter-pill" data-f="mastered" onclick="bbSetFilter('mastered')">已掌握 ({mastered_cards})</button>
            <button class="bb-filter-pill" data-f="starred" onclick="bbSetFilter('starred')">★ 收藏生词</button>
          </div>
        </div>
        <div id="bb-vocab-list" class="bb-vocab-list"></div>
      </div>

      <!-- TAB 3: 智能导入 (免费内置 Apple OCR + 权威词典补全 / 可选云端 Vision API) -->
      <div id="bb-pane-ai" class="bb-pane hidden">
        <div class="bb-sec-row">
          <div class="bb-sec-title">上传图片或文件 · 免费自动补全并一键导入词书</div>
          <button class="bb-amber-pill" onclick="bbToggleAiCfg()">高级识图接口（可选）</button>
        </div>

        <div id="bb-ai-cfg" class="bb-card hidden" style="margin-bottom:14px;">
          <div style="font-size:12.5px;color:rgba(226,232,240,.68);line-height:1.65;">
            <strong>不填任何 API Key 也可完全免费使用</strong>：默认使用 macOS 原生 Apple Vision 识图 OCR + 权威词典接口免费补全英式音标、例句、搭配与近义词。<br>
            如需识别复杂手写体或特殊排版，也可按需填写 Google AI Studio（Gemini 免费额度）或 OpenAI 兼容接口。
          </div>
          <div class="bb-field-grid">
            <select id="bb-ai-provider" class="bb-select" onchange="bbOnProviderChange()">
              <option value="gemini" {'selected' if ai_provider != 'openai' else ''}>Google Gemini Vision（有免费额度）</option>
              <option value="openai" {'selected' if ai_provider == 'openai' else ''}>OpenAI 兼容接口 (GPT-4o / Qwen-VL)</option>
            </select>
            <input id="bb-ai-model" class="bb-text-input" type="text" value="{ai_model}" placeholder="模型名如 gemini-2.5-flash / gpt-4o-mini">
            <input id="bb-ai-key" class="bb-text-input" type="password" value="{ai_api_key}" placeholder="API Key（留空即使用完全免费模式）">
            <input id="bb-ai-url" class="bb-text-input" type="text" value="{ai_base_url}" placeholder="OpenAI 兼容 Base URL（Gemini 无需填写）">
          </div>
          <div style="margin-top:12px;display:flex;justify-content:flex-end;">
            <button class="bb-small-save" onclick="bbSaveAiCfg()">保存配置</button>
          </div>
        </div>

        <div class="bb-card">
          <div class="bb-drop-zone" onclick="pycmd('bubei:ai_pick_file')">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#8c93a6" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
              <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
              <polyline points="17 8 12 3 7 8"/>
              <line x1="12" y1="3" x2="12" y2="15"/>
            </svg>
            <div class="bb-drop-title">点击选择图片 / Word / PDF / CSV / TXT</div>
            <div class="bb-drop-sub">免费模式自动压缩识图 + 连接权威词库补全音标与例句 · 支持 .png .jpg .heic .docx .pdf .csv .txt</div>
            <div id="bb-picked-chip" class="bb-file-chip hidden"></div>
          </div>

          <textarea id="bb-ai-paste" class="bb-textarea" placeholder="或者直接把老师发的一段单词表粘贴到这里..."></textarea>

          <div style="margin-top:14px;display:flex;gap:10px;align-items:center;">
            <input id="bb-new-deck-name" class="bb-text-input" type="text" placeholder="新词书名称（如：雅思阅读高频词 Unit 2）" style="flex:1;">
            <button id="bb-ai-extract-btn" class="bb-primary-amber-btn" style="width:auto;padding:9px 20px !important;" onclick="bbRunAiExtract()">智能识别词表</button>
          </div>
          <div id="bb-ai-status" style="margin-top:10px;font-size:12.5px;color:#b8c0d4;"></div>

          <div id="bb-ai-preview-wrap" class="hidden" style="margin-top:14px;">
            <div class="bb-sec-row" style="margin-bottom:6px;">
              <span id="bb-ai-count" class="bb-sec-title">识别预览</span>
              <button class="bb-primary-amber-btn" style="width:auto;padding:8px 20px !important;font-size:13px !important;" onclick="bbConfirmAiImport()">一键导入为词书</button>
            </div>
            <div id="bb-ai-preview-list" class="bb-preview-list"></div>
          </div>
        </div>
      </div>

      <!-- TAB 4: 壁纸与学习偏好 -->
      <div id="bb-pane-prefs" class="bb-pane hidden">
        <div class="bb-sec-row">
          <div class="bb-sec-title">精选实景壁纸（{wp_pool_size} 张权威实景图库 · 自适应不拉伸）</div>
          <span id="bb-wp-refresh" class="bb-wp-refresh-arrow {'cooldown' if wp_cd_rem > 0 else ''}" onclick="bbRefreshWallpapers()" title="随机换一批壁纸">
            <span id="bb-wp-cd" class="bb-wp-cd {'' if wp_cd_rem > 0 else 'hidden'}">{f'{wp_cd_rem}s' if wp_cd_rem > 0 else ''}</span>
            <svg class="bb-wp-arrow-svg" width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M21 12a9 9 0 1 1-2.64-6.36"/>
              <polyline points="21 3 21 9 15 9"/>
            </svg>
          </span>
        </div>
        <div id="bb-wp-grid" class="bb-wp-grid">{wp_gallery_html}</div>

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
              <button class="bb-seg-btn {'active' if cur_font_size == 'sm' else ''}" data-val="sm" onclick="bbSetFontSize('sm')">紧凑</button>
              <button class="bb-seg-btn {'active' if cur_font_size == 'md' else ''}" data-val="md" onclick="bbSetFontSize('md')">标准</button>
              <button class="bb-seg-btn {'active' if cur_font_size == 'lg' else ''}" data-val="lg" onclick="bbSetFontSize('lg')">偏大</button>
            </div>
          </div>

          <div class="bb-menu-row" style="cursor:default;">
            <div>
              <div>每轮学习 / 复习词数</div>
              <div class="bb-menu-hint">每完成一轮后进入小结与拼写巩固</div>
            </div>
            <div id="bb-round-seg" class="bb-segmented compact" style="flex-shrink:0;">
              <span class="bb-seg-thumb"></span>
              <button class="bb-seg-btn {'active' if round_size == 10 else ''}" data-val="10" onclick="bbSetRoundSize(10)">10 词</button>
              <button class="bb-seg-btn {'active' if round_size == 15 else ''}" data-val="15" onclick="bbSetRoundSize(15)">15 词</button>
              <button class="bb-seg-btn {'active' if round_size == 20 else ''}" data-val="20" onclick="bbSetRoundSize(20)">20 词</button>
            </div>
          </div>

          <label class="bb-menu-row">
            <div>
              <div>复习一轮后提供拼写入口</div>
              <div class="bb-menu-hint">关闭后，每轮复习结束不再展示「开始拼写」按钮，可直接继续复习</div>
            </div>
            <span class="bb-switch">
              <input id="bb-post-spell-chk" type="checkbox" {post_sp_checked} onchange="pycmd('bubei:toggle_post_review_spelling:' + (this.checked ? '1' : '0'))">
              <span class="bb-slider"></span>
            </span>
          </label>

          <div class="bb-menu-row" style="cursor:default;">
            <div>
              <div>发音口音</div>
              <div class="bb-menu-hint">单词采用真人词典录音，例句采用神经自然人声</div>
            </div>
            <div id="bb-accent-seg" class="bb-segmented compact" style="flex-shrink:0;">
              <span class="bb-seg-thumb"></span>
              <button class="bb-seg-btn {'active' if cur_accent == 'uk' else ''}" data-val="uk" onclick="bbSetAccent('uk')">英音</button>
              <button class="bb-seg-btn {'active' if cur_accent == 'us' else ''}" data-val="us" onclick="bbSetAccent('us')">美音</button>
            </div>
          </div>

          <label class="bb-menu-row">
            <div>
              <div>出词时自动朗读</div>
              <div class="bb-menu-hint">出词页与进入详情页时自动播放真人单词发音，也可随时点击单词或按 V 重听</div>
            </div>
            <span class="bb-switch">
              <input type="checkbox" {auto_audio_checked} onchange="pycmd('bubei:toggle_auto_audio:' + (this.checked ? '1' : '0'))">
              <span class="bb-slider"></span>
            </span>
          </label>

          <label class="bb-menu-row">
            <div>
              <div>进入详情页自动朗读例句</div>
              <div class="bb-menu-hint">单词发音结束后自动衔接播放地道例句语音；关闭后仅按 S 或点例句按钮时播放</div>
            </div>
            <span class="bb-switch">
              <input type="checkbox" {auto_ex_audio_checked} onchange="pycmd('bubei:toggle_auto_example_audio:' + (this.checked ? '1' : '0'))">
              <span class="bb-slider"></span>
            </span>
          </label>

          <div class="bb-menu-row" style="cursor:default;">
            <div>
              <div>遗忘曲线算法</div>
              <div class="bb-menu-hint">已自动为你启用新一代 FSRS 记忆曲线 + 当日 3 小时巩固复习节点</div>
            </div>
            <span class="bb-fsrs-badge">✓ FSRS 已自动开启</span>
          </div>

          <label class="bb-menu-row">
            <div>
              <div>开发者模式：显示 Anki 原生顶部栏</div>
              <div class="bb-menu-hint">平时关闭保持全屏纯粹，仅在调试或高级维护时打开</div>
            </div>
            <span class="bb-switch">
              <input type="checkbox" {native_tb_checked} onchange="pycmd('bubei:toggle_toolbar:' + (this.checked ? '1' : '0'))">
              <span class="bb-slider"></span>
            </span>
          </label>
        </div>
      </div>
    </div>
  </div>
</div>

{render_study_overlay_js()}

<script>
(function() {{
  // Prevent ANY accidental HTML5 drag (like dragging a wallpaper <img>) from triggering Anki's file drop importer!
  document.addEventListener('dragstart', function(e) {{ e.preventDefault(); }});

  let CUR_ACCENT = {json.dumps(cur_accent)};
  let CUR_FONT_SIZE = {json.dumps(cur_font_size)};
  let NEW_CNT = {new_cnt};
  let REV_CNT = {rev_cnt};
  const DAILY_WORD = {json.dumps(daily_word)};
  const FALLBACK_WP_URL = {json.dumps(fallback_wp_url)};
  let ACTIVE_WP_ID = {json.dumps(wp["id"])};
  let wpCooldownLeft = {wp_cd_rem};
  let wpCooldownTimer = null;
  let wpRefreshing = false;
  let wpRefreshStartTs = 0;
  let CHECKED_TODAY = {'true' if checked_today else 'false'};
  let STREAK = {streak};
  const VOCAB = {vocab_json};
  let SEARCH_HIST = {search_history_json};
  let curFilter = 'all';
  let expandedCid = null;
  let activeWpLayer = 'a';
  let pickedFilePath = '';
  let extractedItems = [];
  let searchTimer = null;
  let lastSearchPayload = null;
  let expandedSearchWord = '';

  function esc(s) {{
    return String(s || '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
  }}
  function fmtBold(s) {{
    return esc(s).replace(/\\*\\*(.+?)\\*\\*/g, '<strong style="color:#fff;">$1</strong>');
  }}

  window.bbToast = function(msg) {{
    const el = document.getElementById('bb-toast');
    if (!el) return;
    el.textContent = msg;
    el.classList.add('show');
    clearTimeout(window._bbToastTimer);
    window._bbToastTimer = setTimeout(() => el.classList.remove('show'), 2400);
  }};

  window._bbUpdateHomeCounts = function(res) {{
    if (!res) return;
    if (typeof res.new_count === 'number') {{
      NEW_CNT = res.new_count;
      const el = document.getElementById('bb-new-cnt');
      if (el) el.textContent = String(NEW_CNT);
    }}
    if (typeof res.due_review === 'number') {{
      REV_CNT = res.due_review;
      const el = document.getElementById('bb-rev-cnt');
      if (el) el.textContent = String(REV_CNT);
    }}
    const etaEl = document.getElementById('bb-rev-eta');
    if (etaEl) {{
      if (REV_CNT === 0 && res.next_review_eta_mins > 0) {{
        const h = Math.floor(res.next_review_eta_mins / 60);
        const m = res.next_review_eta_mins % 60;
        etaEl.textContent = h > 0 ? `约 ${{h}}h${{m}}m 后复习` : `约 ${{m}} 分钟后复习`;
      }} else {{
        etaEl.textContent = '';
      }}
    }}
  }};

  window.bbTapDailyWord = function() {{
    pycmd('bubei:speak:' + DAILY_WORD);
    const g = document.getElementById('bb-daily-gloss');
    if (!g) return;
    g.classList.add('show');
    clearTimeout(window._bbGlossT);
    window._bbGlossT = setTimeout(() => g.classList.remove('show'), 2600);
  }};

  window.bbStartLearn = function() {{
    pycmd('bubei:start_round:learn');
  }};

  window.bbStartReview = function() {{
    pycmd('bubei:start_round:review');
  }};

  // ---- Pull-Down Minimal Search (Left Mouse Drag Progressive Blur + Full-Page Word Detail!) ----
  let searchDetailState = null; // word detail object or null
  const SDD_WAVE_SVG = `<svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="opacity:.82;flex-shrink:0;"><path d="M6 10v4"/><path d="M10.5 8.5a5 5 0 0 1 0 7"/><path d="M14.5 5.5a9.5 9.5 0 0 1 0 13"/></svg>`;

  function setSearchDetailChrome(show) {{
    document.getElementById('bb-sd-detail-close')?.classList.toggle('hidden', !show);
    document.getElementById('bb-sd-detail-scrim')?.classList.toggle('hidden', !show);
  }}

  function renderSearchHistory() {{
    const body = document.getElementById('bb-sd-body');
    setSearchDetailChrome(false);
    if (!body) return;
    if (!SEARCH_HIST || !SEARCH_HIST.length) {{
      body.innerHTML = '';
      return;
    }}
    const rowsHtml = SEARCH_HIST.map(h => {{
      const inDeck = VOCAB.some(v => v.word.toLowerCase() === (h.word || '').toLowerCase());
      const defTxt = ((h.pos ? h.pos + ' ' : '') + (h.meaning || '')).trim();
      return `
        <div class="bb-sd-line" onclick="bbOpenSearchDetail(${{JSON.stringify(h.word)}})">
          <div class="bb-sd-line-main">
            <div class="bb-sd-line-left">
              <span class="bb-sd-word">${{esc(h.word)}}</span>
              <span class="bb-sd-def-inline">${{esc(defTxt)}}</span>
            </div>
            <div class="bb-sd-line-right" onclick="event.stopPropagation()">
              <button class="bb-sd-star ${{inDeck ? 'on' : ''}}" onclick="bbAddSearchedWord(${{JSON.stringify(h.word)}}, this)" title="${{inDeck ? '已在当前词书' : '收藏并加入当前词书'}}">${{inDeck ? '★' : '☆'}}</button>
            </div>
          </div>
        </div>`;
    }}).join('');
    body.innerHTML = rowsHtml + `
      <div class="bb-sd-clear-hist-wrap">
        <button class="bb-sd-clear-hist" onclick="bbClearSearchHistory()">清空查询历史</button>
      </div>`;
  }}

  window.bbQuickSearchWord = function(word) {{
    bbOpenSearchDetail(word);
  }};

  window.bbClearSearchInput = function() {{
    searchDetailState = null;
    const inp = document.getElementById('bb-sd-input');
    if (inp) {{
      inp.value = '';
      inp.focus();
    }}
    bbOnSearchInput();
  }};

  window.bbClearSearchHistory = function() {{
    SEARCH_HIST = [];
    pycmd('bubei:clear_search_history');
    renderSearchHistory();
  }};

  function pushSearchHistory(item) {{
    if (!item || !item.word) return;
    const w = String(item.word).trim();
    if (!w) return;
    SEARCH_HIST = SEARCH_HIST.filter(h => (h.word || '').toLowerCase() !== w.toLowerCase());
    SEARCH_HIST.unshift({{
      word: w,
      ipa: item.ipa || '',
      pos: item.pos || '',
      meaning: item.meaning || ((item.defs && item.defs[0]) || ''),
    }});
    if (SEARCH_HIST.length > 20) SEARCH_HIST = SEARCH_HIST.slice(0, 20);
    pycmd('bubei:save_search_history:' + encodeURIComponent(JSON.stringify(SEARCH_HIST[0])));
  }}

  // Smooth velocity-capped rAF pull-down search engine (silky on BOTH slow drags AND fast swipes!)
  let pullActive = false;
  let pullStartY = 0;
  let pullDeltaY = 0;
  let pullTarget = 0;
  let pullVisual = 0;
  let pullSettling = ''; // '' | 'open' | 'close'
  let pullRafId = 0;
  let pullLastTs = 0;

  function applySearchVisual(p) {{
    const d = document.getElementById('bb-search-drawer');
    if (!d) return;
    // Ease-out curve on visual progress for soft Apple-like blur bloom
    const eased = 1 - Math.pow(1 - p, 1.35);
    d.style.opacity = eased.toFixed(3);
    const blurPx = (eased * 52).toFixed(1);
    d.style.backdropFilter = `blur(${{blurPx}}px) saturate(118%)`;
    d.style.webkitBackdropFilter = `blur(${{blurPx}}px) saturate(118%)`;
    d.style.background = `rgba(22, 26, 36, ${{(eased * 0.78).toFixed(3)}})`;
    const topEl = d.querySelector('.bb-sd-top');
    if (topEl) {{
      topEl.style.transform = `translateY(${{((1 - eased) * -10).toFixed(1)}}px)`;
    }}
  }}

  function clearSearchInline(d) {{
    d.style.opacity = '';
    d.style.backdropFilter = '';
    d.style.webkitBackdropFilter = '';
    d.style.background = '';
    const topEl = d.querySelector('.bb-sd-top');
    if (topEl) topEl.style.transform = '';
  }}

  function ensurePullLoop() {{
    if (pullRafId) return;
    pullLastTs = performance.now();
    pullRafId = requestAnimationFrame(stepPullLoop);
  }}

  function stepPullLoop(now) {{
    pullRafId = 0;
    const d = document.getElementById('bb-search-drawer');
    if (!d) return;
    const dt = Math.min(0.05, Math.max(0.001, (now - pullLastTs) / 1000));
    pullLastTs = now;

    const diff = pullTarget - pullVisual;
    // Hard velocity cap: fast mouse swipes still bloom smoothly (~300ms) instead of snapping!
    const maxSpeed = diff >= 0 ? 4.2 : 4.8;
    const smoothStep = diff * (1 - Math.exp(-16 * dt));
    const capped = Math.sign(smoothStep) * Math.min(Math.abs(smoothStep), maxSpeed * dt);
    pullVisual = Math.max(0, Math.min(1, pullVisual + capped));

    applySearchVisual(pullVisual);

    if (pullSettling === 'open' && pullVisual >= 0.992) {{
      pullVisual = 1;
      pullSettling = '';
      d.classList.remove('dragging');
      d.classList.add('open');
      clearSearchInline(d);
      return;
    }}
    if (pullSettling === 'close' && pullVisual <= 0.008) {{
      pullVisual = 0;
      pullSettling = '';
      d.classList.remove('dragging', 'open');
      d.classList.add('hidden');
      clearSearchInline(d);
      return;
    }}

    if (pullActive || pullSettling || Math.abs(pullTarget - pullVisual) > 0.003) {{
      pullRafId = requestAnimationFrame(stepPullLoop);
    }}
  }}

  window.bbOpenSearch = function() {{
    const d = document.getElementById('bb-search-drawer');
    if (!d) return;
    pullActive = false;
    pullDeltaY = 0;
    const wasHidden = d.classList.contains('hidden');
    if (wasHidden) {{
      pullVisual = 0;
      d.classList.remove('hidden', 'open');
      const inp = document.getElementById('bb-sd-input');
      if (inp && !inp.value.trim()) renderSearchHistory();
    }}
    d.classList.add('dragging');
    pullTarget = 1;
    pullSettling = 'open';
    applySearchVisual(pullVisual);
    ensurePullLoop();
    const inp = document.getElementById('bb-sd-input');
    setTimeout(() => inp && inp.focus(), 60);
  }};

  window.bbCloseSearch = function() {{
    const d = document.getElementById('bb-search-drawer');
    if (!d || d.classList.contains('hidden')) return;
    searchDetailState = null;
    setSearchDetailChrome(false);
    pullActive = false;
    pullDeltaY = 0;
    if (d.classList.contains('open')) {{
      pullVisual = 1;
    }}
    d.classList.remove('open');
    d.classList.add('dragging');
    pullTarget = 0;
    pullSettling = 'close';
    applySearchVisual(pullVisual);
    ensurePullLoop();
  }};

  window.bbOnSearchInput = function() {{
    clearTimeout(searchTimer);
    searchDetailState = null;
    setSearchDetailChrome(false);
    const inp = document.getElementById('bb-sd-input');
    const q = (inp?.value || '').trim();
    const clr = document.getElementById('bb-sd-clear');
    if (clr) clr.classList.toggle('hidden', !q);
    if (!q) {{
      expandedSearchWord = '';
      lastSearchPayload = null;
      renderSearchHistory();
      return;
    }}
    searchTimer = setTimeout(() => {{
      pycmd('bubei:dict_search:' + encodeURIComponent(q));
    }}, 200);
  }};

  function hlCn(text, q) {{
    if (!q) return esc(text);
    const safeT = esc(text);
    const safeQ = esc(q);
    return safeT.split(safeQ).join(`<span class="bb-hl">${{safeQ}}</span>`);
  }}

  window._bbOnDictSearchResult = function(payload) {{
    const curQ = (document.getElementById('bb-sd-input')?.value || '').trim();
    if (!payload || payload.query !== curQ) return;
    lastSearchPayload = payload;
    if (!searchDetailState) {{
      renderSearchResults(payload);
    }}
  }};

  function pickDefaultDetailTab(d) {{
    if (d && d.collins && d.collins.length) return 'collins';
    if (d && ((d.examples && d.examples.length) || d.example_en)) return 'examples';
    if (d && d.collocations && d.collocations.length) return 'collocations';
    if (d && d.derivatives && d.derivatives.length) return 'derivatives';
    if (d && d.synonyms && d.synonyms.length) return 'synonyms';
    return 'collins';
  }}

  function renderSearchDetailPage() {{
    const body = document.getElementById('bb-sd-body');
    if (!body || !searchDetailState) return;
    setSearchDetailChrome(true);

    const d = searchDetailState.detail || {{ word: searchDetailState.word }};
    const w = d.word || searchDetailState.word || '';
    const inDeck = VOCAB.some(v => v.word.toLowerCase() === w.toLowerCase()) || !!d.in_deck;
    const accentLbl = CUR_ACCENT === 'us' ? '美' : '英';
    const ipaTxt = (CUR_ACCENT === 'us' ? (d.us_ipa || d.ipa) : (d.uk_ipa || d.ipa)) || '';
    const defs = (d.defs && d.defs.length)
      ? d.defs
      : (d.meaning ? [((d.pos ? d.pos + ' ' : '') + d.meaning).trim()] : []);

    const examples = (d.examples && d.examples.length)
      ? d.examples
      : (d.example_en ? [{{ en: d.example_en, cn: d.example_cn || '' }}] : []);
    const collins = d.collins || [];
    const colls = d.collocations || [];
    const derivs = d.derivatives || [];
    const syns = d.synonyms || [];

    const tabs = [
      ['collins', '柯林斯'],
      ['examples', '例句'],
      ['collocations', '搭配'],
      ['derivatives', '派生'],
      ['synonyms', '近义'],
    ];
    const curT = searchDetailState.tab || pickDefaultDetailTab(d);
    const tabsHtml = tabs.map(([id, lbl]) => `
      <button class="bb-sdd-tab ${{curT === id ? 'active' : ''}}" onclick="bbSetSearchDetailTab('${{id}}')">${{lbl}}</button>
    `).join('');

    let tabBody = '';
    if (searchDetailState.loading && !collins.length && !examples.length && !colls.length) {{
      tabBody = '<div style="color:rgba(238,241,246,.42);font-size:13px;padding:12px 0;">正在加载权威词典详释...</div>';
    }} else if (curT === 'collins') {{
      if (collins.length) {{
        tabBody = `<div class="bb-sdd-col-head">${{esc(w)}}</div>` + collins.map((ce, i) => `
          <div class="bb-sdd-col-item">
            <div class="bb-sdd-col-pos">${{i + 1}}. ${{esc((ce.pos || '').toUpperCase())}}${{ce.pos_tips ? `<span>${{esc(ce.pos_tips)}}</span>` : ''}}</div>
            <div class="bb-sdd-col-tran">${{fmtBold(ce.tran || '')}}</div>
            ${{(ce.examples || []).map(ex => `
              <div class="bb-sdd-col-subex" data-sp="${{esc(ex.en)}}" onclick="pycmd('bubei:speak:' + this.dataset.sp)">
                <div>${{fmtBold(ex.en)}}</div>
                ${{ex.cn ? `<div style="opacity:.74;margin-top:2px;">${{esc(ex.cn)}}</div>` : ''}}
              </div>`).join('')}}
          </div>`).join('');
      }} else if (defs.length) {{
        tabBody = `<div class="bb-sdd-col-head">${{esc(w)}}</div>` + defs.map((line, i) => `
          <div class="bb-sdd-col-item"><div class="bb-sdd-col-tran" style="padding-left:0;">${{i + 1}}. ${{esc(line)}}</div></div>`).join('');
      }} else {{
        tabBody = '<div style="color:rgba(238,241,246,.42);font-size:13px;">暂无柯林斯释义</div>';
      }}
    }} else if (curT === 'examples') {{
      if (examples.length) {{
        tabBody = examples.map(ex => `
          <div class="bb-sdd-ex-item" data-sp="${{esc(ex.en)}}" onclick="pycmd('bubei:speak:' + this.dataset.sp)" title="点击朗读例句">
            <div class="bb-sdd-ex-en">${{fmtBold(ex.en)}}</div>
            ${{ex.cn ? `<div class="bb-sdd-ex-cn">${{esc(ex.cn)}}</div>` : ''}}
          </div>`).join('');
      }} else {{
        tabBody = '<div style="color:rgba(238,241,246,.42);font-size:13px;">暂无双语例句</div>';
      }}
    }} else if (curT === 'collocations') {{
      if (colls.length) {{
        tabBody = colls.map(pair => `
          <div class="bb-sdd-colloc" data-sp="${{esc(pair[0])}}" onclick="pycmd('bubei:speak:' + this.dataset.sp)">
            <span class="bb-sdd-colloc-en">${{esc(pair[0])}}</span>
            <span class="bb-sdd-colloc-cn">${{esc(pair[1])}}</span>
          </div>`).join('');
      }} else {{
        tabBody = '<div style="color:rgba(238,241,246,.42);font-size:13px;">暂无常见词组搭配</div>';
      }}
    }} else if (curT === 'derivatives') {{
      if (derivs.length) {{
        tabBody = derivs.map(item => `<div style="margin-bottom:8px;">${{esc(item)}}</div>`).join('');
      }} else {{
        tabBody = '<div style="color:rgba(238,241,246,.42);font-size:13px;">暂无派生词</div>';
      }}
    }} else if (curT === 'synonyms') {{
      if (syns.length) {{
        tabBody = '<div>' + syns.map(sw => `
          <button class="bb-sdd-syn-btn" onclick="bbOpenSearchDetail(${{JSON.stringify(sw)}})">${{esc(sw)}}</button>`).join('') + '</div>';
      }} else {{
        tabBody = '<div style="color:rgba(238,241,246,.42);font-size:13px;">暂无近义词</div>';
      }}
    }}

    body.innerHTML = `
      <div class="bb-sdd-wrap">
        <div class="bb-sdd-head">
          <div class="bb-sdd-word" onclick="pycmd('bubei:speak:' + ${{JSON.stringify(w)}})" title="点击朗读发音">${{esc(w)}}</div>
          <button class="bb-sd-star ${{inDeck ? 'on' : ''}}" style="font-size:18px !important;" onclick="bbAddSearchedWord(${{JSON.stringify(w)}}, this)" title="${{inDeck ? '已在当前词书' : '收藏并加入当前词书'}}">${{inDeck ? '★' : '☆'}}</button>
        </div>
        <div class="bb-sdd-phon" onclick="pycmd('bubei:speak:' + ${{JSON.stringify(w)}})" title="点击朗读发音">
          <span class="bb-sdd-accent-pill">${{accentLbl}}${{SDD_WAVE_SVG}}</span>
          ${{ipaTxt ? `<span class="bb-sdd-ipa">${{esc(ipaTxt)}}</span>` : ''}}
        </div>
        ${{defs.length ? `<div class="bb-sdd-defs">${{defs.map(line => `<div>${{esc(line)}}</div>`).join('')}}</div>` : ''}}
        <div class="bb-sdd-tabs">${{tabsHtml}}</div>
        <div class="bb-sdd-content">${{tabBody}}</div>
      </div>`;
  }}

  window.bbSetSearchDetailTab = function(tab) {{
    if (!searchDetailState) return;
    searchDetailState.tab = tab;
    renderSearchDetailPage();
  }};

  window.bbOpenSearchDetail = function(word) {{
    const clean = String(word || '').trim();
    if (!clean) return;
    let seed = null;
    if (lastSearchPayload && lastSearchPayload.results) {{
      seed = lastSearchPayload.results.find(r => (r.word || '').toLowerCase() === clean.toLowerCase());
    }}
    if (!seed) {{
      seed = (SEARCH_HIST || []).find(h => (h.word || '').toLowerCase() === clean.toLowerCase());
    }}
    if (!seed) {{
      seed = (VOCAB || []).find(v => (v.word || '').toLowerCase() === clean.toLowerCase());
    }}
    const baseDetail = seed ? Object.assign({{}}, seed) : {{ word: clean }};
    if (seed) pushSearchHistory(seed);
    searchDetailState = {{
      word: clean,
      detail: baseDetail,
      loading: true,
      tab: pickDefaultDetailTab(baseDetail),
    }};
    pycmd('bubei:speak:' + clean);
    renderSearchDetailPage();
    const body = document.getElementById('bb-sd-body');
    if (body) body.scrollTop = 0;
    pycmd('bubei:dict_detail:' + encodeURIComponent(JSON.stringify({{ word: clean, target: 'search' }})));
  }};

  window.bbCloseSearchDetail = function() {{
    if (!searchDetailState) return;
    searchDetailState = null;
    setSearchDetailChrome(false);
    const q = (document.getElementById('bb-sd-input')?.value || '').trim();
    if (q && lastSearchPayload) {{
      renderSearchResults(lastSearchPayload);
    }} else {{
      renderSearchHistory();
    }}
  }};

  window._bbOnSearchDetail = function(word, detail) {{
    if (!detail) return;
    const lw = String(word || '').toLowerCase();
    if (lastSearchPayload && lastSearchPayload.results) {{
      const item = lastSearchPayload.results.find(r => r.word.toLowerCase() === lw);
      if (item) Object.assign(item, detail);
    }}
    if (detail.word && (detail.meaning || (detail.defs && detail.defs.length))) {{
      pushSearchHistory(detail);
    }}
    if (searchDetailState && searchDetailState.word.toLowerCase() === lw) {{
      const prevTab = searchDetailState.tab;
      searchDetailState.detail = Object.assign({{}}, searchDetailState.detail, detail);
      searchDetailState.loading = false;
      if (!prevTab || (prevTab === 'collins' && !(detail.collins && detail.collins.length) && !(detail.defs && detail.defs.length))) {{
        searchDetailState.tab = pickDefaultDetailTab(searchDetailState.detail);
      }}
      renderSearchDetailPage();
    }}
  }};

  function renderSearchResults(payload) {{
    const body = document.getElementById('bb-sd-body');
    setSearchDetailChrome(false);
    if (!body) return;
    const list = payload.results || [];
    if (!list.length) {{
      body.innerHTML = '<div style="text-align:center;padding:42px 0;color:rgba(236,238,241,.42);font-size:13px;">未找到匹配词条</div>';
      return;
    }}

    const isCn = payload.mode === 'cn';
    body.innerHTML = list.map((item, idx) => {{
      const isExact = !!item.is_exact && idx === 0 && !isCn;
      const defTxt = (item.defs && item.defs.length) ? item.defs[0] : ((item.pos ? item.pos + ' ' : '') + (item.meaning || ''));
      return `
        <div class="bb-sd-line" onclick="bbOpenSearchDetail(${{JSON.stringify(item.word)}})">
          <div class="bb-sd-line-main">
            <div class="bb-sd-line-left">
              <span class="bb-sd-word ${{isExact ? 'exact' : ''}}">${{esc(item.word)}}</span>
              ${{item.ipa ? `<span class="bb-sd-ipa">${{esc(item.ipa)}}</span>` : ''}}
              <span class="bb-sd-def-inline">${{isCn ? hlCn(defTxt, payload.query) : esc(defTxt)}}</span>
            </div>
            <div class="bb-sd-line-right" onclick="event.stopPropagation()">
              <button class="bb-sd-star" onclick="pycmd('bubei:speak:' + ${{JSON.stringify(item.word)}})" title="发音"><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/></svg></button>
              <button class="bb-sd-star ${{item.in_deck ? 'on' : ''}}" onclick="bbAddSearchedWord(${{JSON.stringify(item.word)}}, this)" title="${{item.in_deck ? '已在当前词书' : '收藏并加入当前词书'}}">${{item.in_deck ? '★' : '☆'}}</button>
            </div>
          </div>
        </div>`;
    }}).join('');
  }}

  window.bbToggleSearchRow = function(word) {{
    bbOpenSearchDetail(word);
  }};

  window.bbAddSearchedWord = function(word, btnEl) {{
    let item = null;
    if (lastSearchPayload) {{
      item = (lastSearchPayload.results || []).find(r => r.word.toLowerCase() === word.toLowerCase());
    }}
    if (!item) {{
      item = (SEARCH_HIST || []).find(h => (h.word || '').toLowerCase() === word.toLowerCase()) || {{ word }};
    }}
    pushSearchHistory(item);
    pycmd('bubei:dict_add_word:' + encodeURIComponent(JSON.stringify(item)));
    if (item) item.in_deck = true;
    if (btnEl) {{ btnEl.textContent = '★'; btnEl.classList.add('on'); }}
  }};

  // Authentic BuBei macOS Left-Mouse-Drag Downward Pull-Down Gesture (velocity-capped smooth blur!)
  function canPullDownHome() {{
    if (window._bbStudy && window._bbStudy.isOpen()) return false;
    const panel = document.getElementById('bb-panel');
    const drawer = document.getElementById('bb-search-drawer');
    if (panel && !panel.classList.contains('hidden')) return false;
    if (drawer && (drawer.classList.contains('open') || pullSettling === 'open')) return false;
    return true;
  }}

  document.addEventListener('mousedown', function(e) {{
    if (e.button !== 0) return;
    if (!canPullDownHome()) return;
    if (e.target.closest('button, input, textarea, select, a, .bb-action-card, .bb-center-checkin, .bb-avatar-btn, .bb-bottom-icon, .bb-daily-wrap')) return;
    pullActive = true;
    pullSettling = '';
    pullStartY = e.clientY;
    pullDeltaY = 0;
  }});

  document.addEventListener('mousemove', function(e) {{
    if (!pullActive) return;
    pullDeltaY = e.clientY - pullStartY;
    const d = document.getElementById('bb-search-drawer');
    if (!d) return;
    if (pullDeltaY > 6) {{
      pullTarget = Math.min(1, (pullDeltaY - 6) / 145);
      if (d.classList.contains('hidden')) {{
        pullVisual = 0;
        d.classList.remove('hidden');
        const inp = document.getElementById('bb-sd-input');
        if (inp && !inp.value.trim()) renderSearchHistory();
        applySearchVisual(0);
      }}
      d.classList.add('dragging');
      ensurePullLoop();
    }} else if (!d.classList.contains('hidden') && !d.classList.contains('open')) {{
      pullTarget = 0;
      ensurePullLoop();
    }}
  }});

  function finishPullDown() {{
    if (!pullActive) return;
    pullActive = false;
    const d = document.getElementById('bb-search-drawer');
    if (!d) return;
    if (pullDeltaY >= 44) {{
      bbOpenSearch();
    }} else if (!d.classList.contains('hidden') && !d.classList.contains('open')) {{
      pullTarget = 0;
      pullSettling = 'close';
      d.classList.add('dragging');
      ensurePullLoop();
    }}
    pullDeltaY = 0;
  }}

  document.addEventListener('mouseup', finishPullDown);
  window.addEventListener('blur', finishPullDown);

  // Also support trackpad two-finger pull-down (wheel up on Home)
  let wheelAcc = 0;
  let wheelResetT = null;
  document.addEventListener('wheel', function(e) {{
    if (!canPullDownHome()) return;
    const drawer = document.getElementById('bb-search-drawer');
    if (drawer && !drawer.classList.contains('hidden')) return;
    if (e.deltaY < -6) {{
      wheelAcc += -e.deltaY;
      clearTimeout(wheelResetT);
      wheelResetT = setTimeout(() => {{ wheelAcc = 0; }}, 220);
      if (wheelAcc > 42) {{
        wheelAcc = 0;
        bbOpenSearch();
      }}
    }}
  }}, {{ passive: true }});

  window.bbDoCheckin = function() {{
    if (CHECKED_TODAY) {{
      bbToast('今日已完成签到，已连续打卡 ' + STREAK + ' 天');
      return;
    }}
    CHECKED_TODAY = true;
    STREAK = Math.max(1, STREAK + 1);
    pycmd('bubei:checkin');

    const sq = document.getElementById('bb-center-checkin');
    if (sq) {{
      sq.classList.add('completing');
      setTimeout(() => sq.remove(), 340);
    }}
    document.getElementById('bb-ava-dot')?.remove();
    const stLbl = document.getElementById('bb-cal-streak');
    if (stLbl) stLbl.textContent = '连续签到 ' + STREAK + ' 天';
    document.querySelectorAll('.bb-cal-circle.today').forEach(el => {{
      el.classList.add('checked');
      el.textContent = '今';
    }});
    bbToast('今日签到成功 · 已连续打卡 ' + STREAK + ' 天');
  }};

  window.bbSyncSegThumb = function(segEl, instant) {{
    if (!segEl) return;
    const thumb = segEl.querySelector('.bb-seg-thumb');
    const active = segEl.querySelector('.bb-seg-btn.active');
    if (!thumb || !active) return;
    if (instant) thumb.classList.add('no-anim');
    thumb.style.width = active.offsetWidth + 'px';
    thumb.style.transform = 'translateX(' + active.offsetLeft + 'px)';
    if (instant) {{
      void thumb.offsetWidth;
      thumb.classList.remove('no-anim');
    }}
  }};

  window.bbToggleDailyEditor = function() {{
    const ed = document.getElementById('bb-daily-editor');
    const btn = document.getElementById('bb-daily-toggle-btn');
    if (!ed) return;
    const willOpen = ed.classList.contains('hidden');
    ed.classList.toggle('hidden', !willOpen);
    if (btn) btn.textContent = willOpen ? '收起' : '调整';
  }};

  window.bbSetPerDay = function(n) {{
    const inp = document.getElementById('bb-custom-perday');
    if (inp) inp.value = n;
    const sum = document.getElementById('bb-perday-summary');
    if (sum) sum.textContent = '每日新学 ' + n + ' 词';
    pycmd('bubei:set_per_day:' + n);
  }};

  window.bbApplyCustomPerDay = function() {{
    const inp = document.getElementById('bb-custom-perday');
    const v = parseInt(inp?.value || '20', 10);
    if (isNaN(v) || v < 1 || v > 999) {{
      bbToast('请输入 1 到 999 之间的整数');
      return;
    }}
    const sum = document.getElementById('bb-perday-summary');
    if (sum) sum.textContent = '每日新学 ' + v + ' 词';
    pycmd('bubei:set_per_day:' + v);
    bbToast('已将每日新学词汇设为 ' + v + ' 词');
  }};

  window.bbSetRoundSize = function(n) {{
    const seg = document.getElementById('bb-round-seg');
    if (seg) {{
      seg.querySelectorAll('.bb-seg-btn').forEach(b => b.classList.toggle('active', String(b.dataset.val) === String(n)));
      bbSyncSegThumb(seg, false);
    }}
    pycmd('bubei:set_round_size:' + n);
    bbToast('每轮学习 / 复习词数已设为 ' + n + ' 词');
  }};

  window.bbSetFontSize = function(sz) {{
    if (sz !== 'sm' && sz !== 'md' && sz !== 'lg') sz = 'md';
    CUR_FONT_SIZE = sz;
    const root = document.getElementById('bubei-home');
    if (root) root.dataset.fs = sz;
    const seg = document.getElementById('bb-fontsize-seg');
    if (seg) {{
      seg.querySelectorAll('.bb-seg-btn').forEach(b => b.classList.toggle('active', b.dataset.val === sz));
      bbSyncSegThumb(seg, false);
    }}
    pycmd('bubei:set_font_size:' + sz);
  }};

  window.bbSetAccent = function(acc) {{
    CUR_ACCENT = acc === 'us' ? 'us' : 'uk';
    const seg = document.getElementById('bb-accent-seg');
    if (seg) {{
      seg.querySelectorAll('.bb-seg-btn').forEach(b => b.classList.toggle('active', b.dataset.val === CUR_ACCENT));
      bbSyncSegThumb(seg, false);
    }}
    pycmd('bubei:set_accent:' + CUR_ACCENT);
    bbToast(CUR_ACCENT === 'uk' ? '已切换为英音发音' : '已切换为美音发音');
  }};

  window.bbSelectWallpaper = function(wpId, url) {{
    if (wpRefreshing) return;
    ACTIVE_WP_ID = wpId;
    const imgA = document.getElementById('bb-wp-a');
    const imgB = document.getElementById('bb-wp-b');
    const incoming = activeWpLayer === 'a' ? imgB : imgA;
    const outgoing = activeWpLayer === 'a' ? imgA : imgB;
    incoming.onerror = function() {{
      incoming.onerror = null;
      incoming.src = FALLBACK_WP_URL;
    }};
    incoming.onload = function() {{
      incoming.classList.remove('inactive');
      incoming.classList.add('active');
      outgoing.classList.remove('active');
      outgoing.classList.add('inactive');
      activeWpLayer = activeWpLayer === 'a' ? 'b' : 'a';
    }};
    incoming.src = url;
    const studyBg = document.getElementById('bbs-bg-img');
    if (studyBg) studyBg.src = url;
    document.querySelectorAll('.bb-wp-card').forEach(c => {{
      c.classList.toggle('active', c.dataset.wp === wpId);
    }});
    pycmd('bubei:set_wallpaper:' + wpId);
    bbToast('壁纸已切换');
  }};

  function syncWpCooldownUI() {{
    const btn = document.getElementById('bb-wp-refresh');
    const cd = document.getElementById('bb-wp-cd');
    if (!btn || !cd) return;
    if (wpCooldownLeft > 0) {{
      btn.classList.add('cooldown');
      cd.textContent = wpCooldownLeft + 's';
      cd.classList.remove('hidden');
      btn.title = `请 ${{wpCooldownLeft}} 秒后再刷新壁纸`;
    }} else {{
      btn.classList.remove('cooldown');
      cd.textContent = '';
      cd.classList.add('hidden');
      btn.title = '随机换一批壁纸';
    }}
  }}

  function startWpCooldown(sec) {{
    clearInterval(wpCooldownTimer);
    wpCooldownLeft = Math.max(0, Math.ceil(Number(sec) || 0));
    syncWpCooldownUI();
    if (wpCooldownLeft <= 0) return;
    wpCooldownTimer = setInterval(() => {{
      wpCooldownLeft = Math.max(0, wpCooldownLeft - 1);
      syncWpCooldownUI();
      if (wpCooldownLeft <= 0) {{
        clearInterval(wpCooldownTimer);
        wpCooldownTimer = null;
      }}
    }}, 1000);
  }}

  if (wpCooldownLeft > 0) {{
    startWpCooldown(wpCooldownLeft);
  }}

  function preloadImageSafe(url) {{
    return new Promise(resolve => {{
      let settled = false;
      const done = finalUrl => {{
        if (settled) return;
        settled = true;
        resolve(finalUrl);
      }};
      const t = setTimeout(() => done(url), 1800);
      const im = new Image();
      im.onload = () => {{ clearTimeout(t); done(url); }};
      im.onerror = () => {{ clearTimeout(t); done(FALLBACK_WP_URL); }};
      im.src = url;
    }});
  }}

  window.bbRefreshWallpapers = function() {{
    if (wpRefreshing) return;
    if (wpCooldownLeft > 0) {{
      bbToast(`请 ${{wpCooldownLeft}} 秒后再刷新壁纸`);
      return;
    }}
    wpRefreshing = true;
    wpRefreshStartTs = Date.now();
    const arrow = document.getElementById('bb-wp-refresh');
    if (arrow) {{
      arrow.classList.remove('spinning');
      void arrow.offsetWidth;
      arrow.classList.add('spinning');
      setTimeout(() => arrow.classList.remove('spinning'), 560);
    }}
    document.querySelectorAll('#bb-wp-grid .bb-wp-card').forEach(c => c.classList.add('blurring'));
    // Safety unlock in case bridge ever fails to respond
    clearTimeout(window._bbWpRefreshGuard);
    window._bbWpRefreshGuard = setTimeout(() => {{
      if (wpRefreshing) {{
        wpRefreshing = false;
        document.querySelectorAll('#bb-wp-grid .bb-wp-card').forEach(c => c.classList.remove('blurring'));
      }}
    }}, 4000);
    pycmd('bubei:refresh_wallpapers');
  }};

  window._bbOnWallpapersRefreshed = function(res) {{
    clearTimeout(window._bbWpRefreshGuard);
    if (!res || !res.ok) {{
      wpRefreshing = false;
      document.querySelectorAll('#bb-wp-grid .bb-wp-card').forEach(c => c.classList.remove('blurring'));
      if (res && res.wait) {{
        startWpCooldown(res.wait);
        bbToast(`请 ${{res.wait}} 秒后再刷新壁纸`);
      }}
      return;
    }}
    if (res.active_id) ACTIVE_WP_ID = res.active_id;
    startWpCooldown(res.cooldown || 10);

    const list = res.wallpapers || [];
    const elapsed = Date.now() - wpRefreshStartTs;
    const minHold = Math.max(0, 260 - elapsed);

    Promise.all([
      Promise.all(list.map(w => preloadImageSafe(w.url))),
      new Promise(r => setTimeout(r, minHold)),
    ]).then(([resolvedUrls]) => {{
      const grid = document.getElementById('bb-wp-grid');
      if (grid && list.length) {{
        grid.innerHTML = list.map((w, idx) => {{
          const u = resolvedUrls[idx] || w.url || FALLBACK_WP_URL;
          const act = w.id === ACTIVE_WP_ID ? 'active' : '';
          return `
            <div class="bb-wp-card blurring ${{act}}" data-wp="${{esc(w.id)}}" data-url="${{esc(u)}}" onclick="bbSelectWallpaper(this.dataset.wp, this.dataset.url)">
              <img src="${{esc(u)}}" alt="${{esc(w.title)}}" loading="eager" draggable="false" onerror="this.onerror=null;this.src='${{FALLBACK_WP_URL}}';">
              <div class="bb-wp-card-cap">
                <div class="bb-wp-card-title">${{esc(w.title)}}</div>
                <div class="bb-wp-card-sub">${{esc(w.subtitle)}}</div>
              </div>
            </div>`;
        }}).join('');
        // Force layout reflow then smoothly unblur all 6 new photos in unison!
        void grid.offsetWidth;
        requestAnimationFrame(() => {{
          grid.querySelectorAll('.bb-wp-card').forEach(c => c.classList.remove('blurring'));
          wpRefreshing = false;
        }});
      }} else {{
        wpRefreshing = false;
      }}
    }});
  }};

  window.bbOpenPanel = function(tab) {{
    const p = document.getElementById('bb-panel');
    if (!p) return;
    const target = tab || 'profile';
    const titleEl = document.getElementById('bb-panel-title');
    const booksSeg = document.getElementById('bb-books-seg');
    const isBooks = (target === 'library' || target === 'ai');
    if (booksSeg) booksSeg.classList.toggle('hidden', !isBooks);
    if (titleEl) {{
      titleEl.classList.toggle('hidden', isBooks);
      if (!isBooks) {{
        titleEl.textContent = (target === 'prefs') ? '壁纸与偏好' : '个人中心';
      }}
    }}
    const body = p.querySelector('.bb-panel-body');
    if (body) body.scrollTop = 0;
    p.classList.remove('hidden');
    bbSwitchTab(target, true);
    requestAnimationFrame(() => {{
      p.classList.add('open');
      if (isBooks) bbSyncSegThumb(booksSeg, true);
      if (target === 'prefs') {{
        bbSyncSegThumb(document.getElementById('bb-fontsize-seg'), true);
        bbSyncSegThumb(document.getElementById('bb-round-seg'), true);
        bbSyncSegThumb(document.getElementById('bb-accent-seg'), true);
      }}
    }});
  }};

  window.bbClosePanel = function() {{
    const p = document.getElementById('bb-panel');
    if (!p) return;
    p.classList.remove('open');
    setTimeout(() => p.classList.add('hidden'), 220);
  }};

  window.bbSwitchTab = function(tab, instant) {{
    ['profile', 'library', 'ai', 'prefs'].forEach(t => {{
      document.getElementById('bb-pane-' + t)?.classList.toggle('hidden', t !== tab);
    }});
    ['library', 'ai'].forEach(t => {{
      document.getElementById('bb-tab-' + t)?.classList.toggle('active', t === tab);
    }});
    if (tab === 'library' || tab === 'ai') {{
      bbSyncSegThumb(document.getElementById('bb-books-seg'), !!instant);
    }}
    if (tab === 'library') bbRenderVocab();
  }};

  window.bbToggleDeckSwitcher = function() {{
    document.getElementById('bb-deck-switcher')?.classList.toggle('hidden');
  }};
  window.bbToggleAiCfg = function() {{
    document.getElementById('bb-ai-cfg')?.classList.toggle('hidden');
  }};
  window.bbOnProviderChange = function() {{
    const p = document.getElementById('bb-ai-provider')?.value;
    const m = document.getElementById('bb-ai-model');
    const u = document.getElementById('bb-ai-url');
    if (p === 'gemini') {{
      if (m) m.value = 'gemini-2.5-flash';
    }} else {{
      if (m) m.value = 'gpt-4o-mini';
      if (u) u.value = 'https://api.openai.com/v1';
    }}
  }};

  window.bbSaveAiCfg = function() {{
    const cfg = {{
      provider: document.getElementById('bb-ai-provider')?.value || 'gemini',
      model: (document.getElementById('bb-ai-model')?.value || '').trim(),
      api_key: (document.getElementById('bb-ai-key')?.value || '').trim(),
      base_url: (document.getElementById('bb-ai-url')?.value || '').trim(),
    }};
    pycmd('bubei:ai_save_cfg:' + encodeURIComponent(JSON.stringify(cfg)));
    bbToast('导入接口配置已保存');
    document.getElementById('bb-ai-cfg')?.classList.add('hidden');
  }};

  window._bbOnFilePicked = function(path, basename) {{
    pickedFilePath = path || '';
    const chip = document.getElementById('bb-picked-chip');
    if (chip && basename) {{
      chip.textContent = '已选择：' + basename;
      chip.classList.remove('hidden');
    }}
    const nameInp = document.getElementById('bb-new-deck-name');
    if (nameInp && !nameInp.value.trim() && basename) {{
      nameInp.value = basename.replace(/\\.[^.]+$/, '');
    }}
  }};

  window.bbRunAiExtract = function() {{
    const pasted = (document.getElementById('bb-ai-paste')?.value || '').trim();
    if (!pickedFilePath && !pasted) {{
      bbToast('请先选择图片/文件，或在下方粘贴单词文本');
      return;
    }}
    const btn = document.getElementById('bb-ai-extract-btn');
    const st = document.getElementById('bb-ai-status');
    if (btn) {{ btn.disabled = true; btn.textContent = '识别补全中...'; }}
    if (st) st.textContent = '正在压缩识别并连接权威词典补全音标与例句，请稍候...';
    const payload = {{ file_path: pickedFilePath, pasted_text: pasted }};
    pycmd('bubei:ai_extract:' + encodeURIComponent(JSON.stringify(payload)));
  }};

  window._bbOnAiExtractDone = function(ok, items, msg) {{
    const btn = document.getElementById('bb-ai-extract-btn');
    const st = document.getElementById('bb-ai-status');
    if (btn) {{ btn.disabled = false; btn.textContent = '智能识别词表'; }}
    if (!ok) {{
      if (st) st.textContent = '识别失败：' + msg;
      bbToast('识别失败，请检查文件或接口配置');
      return;
    }}
    extractedItems = items || [];
    if (st) st.textContent = msg;
    bbRenderAiPreview();
  }};

  window.bbRemoveAiItem = function(idx) {{
    extractedItems.splice(idx, 1);
    bbRenderAiPreview();
  }};

  function bbRenderAiPreview() {{
    const wrap = document.getElementById('bb-ai-preview-wrap');
    const cnt = document.getElementById('bb-ai-count');
    const list = document.getElementById('bb-ai-preview-list');
    if (!wrap || !list) return;
    if (!extractedItems.length) {{
      wrap.classList.add('hidden');
      return;
    }}
    wrap.classList.remove('hidden');
    if (cnt) cnt.textContent = '已提取 ' + extractedItems.length + ' 个词条（可直接一键导入）';
    list.innerHTML = extractedItems.map((it, i) => `
      <div class="bb-preview-row">
        <div>
          <strong style="color:#fff;">${{esc(it.word)}}</strong>
          ${{it.ipa ? `<span style="color:rgba(226,232,240,.5);margin-left:6px;font-size:12px;">${{esc(it.ipa)}}</span>` : ''}}
          <span style="color:rgba(226,232,240,.78);margin-left:10px;">${{esc(it.meaning)}}</span>
        </div>
        <button class="bb-mini-btn" onclick="bbRemoveAiItem(${{i}})" title="移除">×</button>
      </div>
    `).join('');
  }}

  window.bbConfirmAiImport = function() {{
    if (!extractedItems.length) return;
    const deckName = (document.getElementById('bb-new-deck-name')?.value || '').trim() || 'AI 导入词书';
    const payload = {{ deck_name: deckName, entries: extractedItems }};
    pycmd('bubei:ai_commit_import:' + encodeURIComponent(JSON.stringify(payload)));
  }};

  // Word Library helpers
  window.bbSetFilter = function(f) {{
    curFilter = f;
    document.querySelectorAll('.bb-filter-pill').forEach(b => b.classList.toggle('active', b.dataset.f === f));
    bbRenderVocab();
  }};
  window.bbToggleExpand = function(cid) {{
    expandedCid = (expandedCid === cid) ? null : cid;
    bbRenderVocab();
  }};
  window.bbSpeakCid = function(ev, cid) {{
    ev.stopPropagation();
    const item = VOCAB.find(v => v.cid === cid);
    if (item) pycmd('bubei:speak:' + (item.speak || item.word));
  }};
  window.bbToggleStar = function(ev, nid) {{
    ev.stopPropagation();
    const item = VOCAB.find(v => v.nid === nid);
    if (item) {{
      item.starred = !item.starred;
      pycmd('bubei:toggle_star:' + nid);
      bbRenderVocab();
      bbToast(item.starred ? '已加入收藏生词' : '已取消收藏');
    }}
  }};

  window.bbRenderVocab = function() {{
    const listEl = document.getElementById('bb-vocab-list');
    if (!listEl) return;
    const q = (document.getElementById('bb-search')?.value || '').trim().toLowerCase();
    const filtered = VOCAB.filter(v => {{
      if (curFilter === 'starred' && !v.starred) return false;
      if (curFilter !== 'all' && curFilter !== 'starred' && v.status !== curFilter) return false;
      if (!q) return true;
      return v.word.toLowerCase().includes(q) || v.meaning.toLowerCase().includes(q);
    }});
    if (!filtered.length) {{
      listEl.innerHTML = '<div style="text-align:center;padding:42px 0;color:rgba(226,232,240,.45);font-size:14px;">没有找到匹配的单词</div>';
      return;
    }}
    const statusLabel = {{ new: '未学', learning: '学习中', mastered: '已掌握' }};
    listEl.innerHTML = filtered.map(v => {{
      const isExp = expandedCid === v.cid;
      const detail = isExp ? `
        <div class="bb-vocab-detail">
          ${{v.example_en ? `<div>${{fmtBold(v.example_en)}}</div><div style="color:rgba(226,232,240,.56);margin-top:2px;">${{esc(v.example_cn)}}</div>` : ''}}
          ${{v.collocations && v.collocations.length ? `<div style="margin-top:8px;color:rgba(226,232,240,.66);font-size:12.5px;">搭配：${{v.collocations.map(c => esc(c[0]) + ' ' + esc(c[1])).join(' · ')}}</div>` : ''}}
          ${{v.note ? `<div style="margin-top:8px;padding:7px 10px;border-radius:7px;background:#212536;color:#c7cddb;font-size:12.5px;">${{esc(v.note)}}</div>` : ''}}
        </div>
      ` : '';
      return `
        <div class="bb-vocab-item" onclick="bbToggleExpand(${{v.cid}})">
          <div class="bb-vocab-top">
            <div class="bb-vocab-left">
              <span class="bb-vocab-word">${{esc(v.word)}}</span>
              <span class="bb-vocab-ipa">${{esc(v.ipa)}}</span>
            </div>
            <div class="bb-vocab-actions">
              <span class="bb-tag-chip ${{v.status}}">${{statusLabel[v.status] || ''}}</span>
              <button class="bb-mini-btn" onclick="bbSpeakCid(event, ${{v.cid}})" title="真人发音"><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/></svg></button>
              <button class="bb-mini-btn ${{v.starred ? 'starred' : ''}}" onclick="bbToggleStar(event, ${{v.nid}})" title="收藏">${{v.starred ? '★' : '☆'}}</button>
            </div>
          </div>
          <div class="bb-vocab-meaning">${{v.pos ? '<span style="opacity:.62;margin-right:6px;">' + esc(v.pos) + '</span>' : ''}}${{esc(v.meaning)}}</div>
          ${{detail}}
        </div>
      `;
    }}).join('');
  }};

  if (!window._bbHomeKeys) {{
    window._bbHomeKeys = true;
    document.addEventListener('keydown', function(e) {{
      // Route keys to Study Overlay first when open
      if (window._bbStudy && window._bbStudy.isOpen()) {{
        if (window._bbStudy.onKey(e)) return;
      }}

      // Cmd+K opens Pull-Down Dictionary Search from Home
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {{
        e.preventDefault();
        bbOpenSearch();
        return;
      }}
      if (e.metaKey || e.ctrlKey || e.altKey) return;

      const drawer = document.getElementById('bb-search-drawer');
      const searchOpen = drawer && !drawer.classList.contains('hidden');
      if (searchOpen) {{
        if (e.key === 'Escape') {{
          e.preventDefault();
          if (searchDetailState) bbCloseSearchDetail();
          else bbCloseSearch();
        }}
        return;
      }}

      const tag = (document.activeElement && document.activeElement.tagName) || '';
      if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') {{
        if (e.key === 'Escape') document.activeElement.blur();
        return;
      }}
      const panel = document.getElementById('bb-panel');
      const isOpen = panel && !panel.classList.contains('hidden');
      if (e.key === 'Escape') {{
        if (isOpen) {{ e.preventDefault(); bbClosePanel(); }}
        return;
      }}
      if (isOpen) return;
      const k = e.key.toLowerCase();
      if (k === 'l') {{ e.preventDefault(); bbStartLearn(); }}
      else if (k === 'r') {{ e.preventDefault(); bbStartReview(); }}
      else if (e.key === '/') {{ e.preventDefault(); bbOpenSearch(); }}
    }});
  }}
}})();
</script>
"""
