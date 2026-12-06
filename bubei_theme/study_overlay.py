# -*- coding: utf-8 -*-
"""
Full-Screen Immersive Study Engine UI (v5.3) — 100% Empirically Verified BuBeiDanCi Mechanics
- Full in-progress round persistence (Learn & Review): exiting at ANY point (even on Detail page)
  saves exact queue/streak/stage so re-entering NEVER restarts passed words!
- Exact Audio Flow: Question speaks word -> Detail page re-speaks word -> auto-plays example sentence
  (gapless sequential playback via audio.speak_sequence, with Settings toggle for auto example audio)
- Click Word to Toggle Syllables (default hidden: humid <-> hu·mid) + Speak on every click!
- Exact 4-Choice Wrong/Right Feedback Card (burgundy wrong + emerald right with frosted ✎+ N quick-note pill!)
- Silky Native State-Transition Animations (card entrance, detail staggered reveal, badge spring-pop,
  wrong micro-shake, tab fade, popover scale-in, post-round gate/spelling/小结) — ZERO hover-lift animations!
"""

from __future__ import annotations


def render_study_overlay_css() -> str:
    return """
<style id="bubei-study-overlay-css">
#bb-study-layer {
  position: fixed;
  inset: 0;
  z-index: 50;
  width: 100vw;
  height: 100vh;
  background: #141821;
  color: #eceef1;
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "PingFang SC",
               "Hiragino Sans GB", "Helvetica Neue", sans-serif !important;
  -webkit-font-smoothing: antialiased;
  opacity: 1;
  transform: translate3d(100%, 0, 0);
  border-left: 1px solid rgba(255, 255, 255, 0.08);
  pointer-events: none;
  transition: transform 320ms cubic-bezier(0.22, 1, 0.36, 1);
  will-change: transform;
  contain: layout style;
  backface-visibility: hidden;
  overflow: hidden;
}
#bb-study-layer[data-tone="light"] {
  border-left-color: rgba(0, 0, 0, 0.08);
}
#bb-study-layer.open {
  transform: translate3d(0, 0, 0);
  pointer-events: auto;
}
#bb-study-layer.hidden {
  display: block !important;
  visibility: hidden;
  pointer-events: none;
  transform: translate3d(100%, 0, 0);
}

/* Entire Home foreground slides left as 1 single GPU-promoted layer while wallpaper stays stationary */
#bubei-home .bb-home-fg {
  position: relative;
  z-index: 3;
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  transform: translate3d(0, 0, 0);
  transition: transform 320ms cubic-bezier(0.22, 1, 0.36, 1);
  will-change: transform;
  backface-visibility: hidden;
}
#bubei-home.bb-study-pushed .bb-home-fg {
  transform: translate3d(-30vw, 0, 0);
}

/* Velvety full-bleed blurred photography backdrop (native CoreImage pre-baked = 0ms blur per frame!) */
#bbs-bg-img {
  position: absolute;
  inset: 0;
  width: 100vw;
  height: 100vh;
  object-fit: cover;
  object-position: center center;
  filter: blur(84px) brightness(0.84) saturate(1.18);
  transform: scale(1.22);
  z-index: 0;
  pointer-events: none;
  -webkit-user-drag: none;
}
#bb-study-layer.bbs-prebaked #bbs-bg-img {
  filter: none !important;
  transform: scale(1.04) translateZ(0);
  display: block !important;
}
#bb-study-layer.bbs-prebaked #bbs-bg-canvas {
  display: none !important;
}
#bbs-bg-canvas {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  transform: scale(1.12);
  z-index: 0;
  pointer-events: none;
  display: none;
}
#bb-study-layer.bbs-canvas-ready #bbs-bg-canvas { display: block; }
#bb-study-layer.bbs-canvas-ready #bbs-bg-img { display: none; }
#bbs-bg-scrim {
  position: absolute;
  inset: 0;
  z-index: 1;
  pointer-events: none;
  background:
    radial-gradient(ellipse 88% 72% at 38% 30%, rgba(255, 255, 255, 0.04) 0%, rgba(12, 16, 24, 0.18) 100%),
    linear-gradient(180deg, rgba(12, 16, 24, 0.12) 0%, rgba(12, 16, 24, 0.08) 52%, rgba(10, 14, 22, 0.24) 100%);
}

/* ---- Restrained Native Animations (4-choice fade-in + wrong shake + upper example card rise!) ---- */
@keyframes bbsChoiceIn {
  from { opacity: 0; }
  to   { opacity: 1; }
}
@keyframes bbsWrongShake {
  0%, 100% { transform: translateX(0); }
  22%      { transform: translateX(-5px); }
  48%      { transform: translateX(4px); }
  74%      { transform: translateX(-2px); }
}
@keyframes bbsExRise {
  from { opacity: 0; transform: translateY(14px); }
  to   { opacity: 1; transform: translateY(0); }
}
@keyframes bbsGateFadeIn {
  from { opacity: 0; }
  to   { opacity: 1; }
}
@keyframes bbsStageFadeOut {
  from { opacity: 1; }
  to   { opacity: 0; }
}
.bbs-gate-screen {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}
.bbs-gate-screen.bbs-anim-screen {
  animation: bbsGateFadeIn 380ms cubic-bezier(0.22, 1, 0.36, 1) both;
}
.bbs-spell-screen {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}
.bbs-spell-screen.bbs-anim-screen {
  animation: bbsGateFadeIn 240ms cubic-bezier(0.22, 1, 0.36, 1) both;
}
.bbs-stage.bbs-stage-out {
  animation: bbsStageFadeOut 170ms cubic-bezier(0.22, 1, 0.36, 1) forwards;
  pointer-events: none;
}

.bbs-stage {
  position: relative;
  z-index: 2;
  width: 100vw;
  height: 100vh;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}

/* Minimal top bar */
.bbs-top {
  position: relative;
  height: 50px;
  padding: 10px 22px 0 18px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-shrink: 0;
}
.bbs-top-center {
  position: absolute;
  left: 50%;
  top: 56%;
  transform: translate(-50%, -50%);
  font-size: 14.5px;
  font-weight: 500;
  color: rgba(236, 238, 241, 0.88);
  display: flex;
  align-items: center;
  gap: 5px;
}
.bbs-back-btn {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 6px 10px !important;
  margin: 0 !important;
  border-radius: 8px !important;
  border: none !important;
  background: transparent !important;
  box-shadow: none !important;
  color: rgba(236, 238, 241, 0.72) !important;
  font-size: 13px !important;
  font-weight: 400 !important;
  cursor: pointer;
  transition: color 150ms ease, background 150ms ease;
}
.bbs-back-btn:hover {
  color: #ffffff !important;
  background: rgba(255, 255, 255, 0.08) !important;
}
.bbs-progress-txt {
  font-variant-numeric: tabular-nums;
  letter-spacing: 0.02em;
}
.bbs-tools {
  display: flex;
  align-items: center;
  gap: 6px;
}
.bbs-tool-btn {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  height: 28px;
  padding: 0 8px !important;
  margin: 0 !important;
  border-radius: 6px !important;
  border: none !important;
  background: transparent !important;
  box-shadow: none !important;
  color: rgba(236, 238, 241, 0.56) !important;
  font-size: 13px !important;
  font-weight: 400 !important;
  cursor: pointer;
  transition: color 150ms ease, background 150ms ease;
}
.bbs-tool-btn:hover {
  color: rgba(255, 255, 255, 0.92) !important;
  background: rgba(255, 255, 255, 0.08) !important;
}
.bbs-tool-btn.active { color: #f5a623 !important; }
.bbs-tool-btn.spell-on {
  color: #2dd4bf !important;
  background: rgba(45, 212, 191, 0.14) !important;
}
.bbs-kbd {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 17px;
  height: 17px;
  padding: 0 4px;
  border-radius: 4px;
  background: rgba(255, 255, 255, 0.09);
  color: rgba(236, 238, 241, 0.46);
  font-size: 10.5px;
  font-weight: 500;
}

/* Main left-aligned editorial column */
.bbs-main {
  flex: 1;
  min-height: 0;
  width: min(680px, 84vw);
  margin: 0 auto;
  padding: clamp(24px, 5.2vh, 52px) 0 12px 0;
  display: flex;
  flex-direction: column;
}

.bbs-word-row {
  position: relative;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  width: fit-content;
}
.bbs-word {
  font-size: clamp(calc(26px * var(--bb-fs, 1)), 2.8vw, calc(34px * var(--bb-fs, 1)));
  font-weight: 700;
  letter-spacing: -0.015em;
  line-height: 1.15;
  color: #eceef1;
  cursor: pointer;
  user-select: none;
  transition: opacity 140ms ease;
}
.bbs-word:hover { opacity: 0.90; }
.bbs-word .syl-dot {
  color: rgba(236, 238, 241, 0.44);
  margin: 0 2.5px;
  font-weight: 500;
}

/* Emerald scalloped checkmark seal */
@keyframes bbsSealPop {
  0%   { opacity: 0; transform: translateY(-9px) scale(0.32) rotate(-18deg); }
  55%  { opacity: 1; transform: translateY(-9px) scale(1.24) rotate(5deg); }
  80%  { opacity: 1; transform: translateY(-9px) scale(0.94) rotate(-2deg); }
  100% { opacity: 1; transform: translateY(-9px) scale(1) rotate(0deg); }
}
.bbs-seal-badge {
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 20px;
  transform: translateY(-6px);
  flex-shrink: 0;
}
.bbs-seal-badge.pop {
  animation: bbsSealPop 460ms cubic-bezier(0.22, 1.35, 0.36, 1) both;
}
.bbs-seal-badge.pop svg {
  filter: drop-shadow(0 2px 8px rgba(16, 185, 129, 0.42));
}

/* Learn Mode: 3 tiny stacked vertical dots */
@keyframes bbsDotPop {
  0%   { transform: scale(0.45); background: rgba(16, 185, 129, 0.35); box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.55); }
  55%  { transform: scale(1.65); background: #10b981; box-shadow: 0 0 0 5px rgba(16, 185, 129, 0); }
  100% { transform: scale(1);    background: #10b981; box-shadow: 0 0 0 0 rgba(16, 185, 129, 0); }
}
.bbs-three-dots {
  position: relative;
  display: inline-flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 3px;
  margin-left: 2px;
  transform: translateY(3px);
  flex-shrink: 0;
}
.bbs-dot {
  width: 4px;
  height: 4px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.22);
  transition: background 220ms ease, transform 220ms ease;
}
.bbs-dot.lit,
.bbs-dot.just-lit,
#bb-study-layer[data-tone="light"] .bbs-dot.lit,
#bb-study-layer[data-tone="light"] .bbs-dot.just-lit {
  background: #10b981;
}
.bbs-dot.just-lit {
  animation: bbsDotPop 440ms cubic-bezier(0.22, 1.4, 0.36, 1) both;
}

/* Dismissible white speech-bubble tooltip */
.bbs-dots-tip {
  position: absolute;
  bottom: calc(100% + 12px);
  left: 50%;
  transform: translateX(-50%);
  display: inline-flex;
  align-items: center;
  gap: 10px;
  white-space: nowrap;
  padding: 7px 12px 7px 14px;
  border-radius: 9px;
  background: #e5e7eb;
  color: #1f2937;
  font-size: 12.5px;
  font-weight: 400;
  box-shadow: 0 10px 26px rgba(0, 0, 0, 0.32);
  z-index: 20;
}
.bbs-dots-tip::after {
  content: "";
  position: absolute;
  top: 100%;
  left: 50%;
  transform: translateX(-50%);
  border: 6px solid transparent;
  border-top-color: #e5e7eb;
}
.bbs-dots-tip-x {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 18px;
  height: 18px;
  border: none !important;
  background: transparent !important;
  color: #4b5563 !important;
  font-size: 15px !important;
  line-height: 1;
  padding: 0 !important;
  margin: 0 !important;
  cursor: pointer;
}
.bbs-dots-tip-x:hover { color: #111827 !important; }

/* Phonetic + UK/US Audio Row */
.bbs-phonetic-row {
  margin-top: 8px;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  width: fit-content;
  padding: 2px 6px 2px 0;
  border-radius: 6px;
  transition: opacity 150ms ease;
}
.bbs-phonetic-row:hover { opacity: 0.84; }
.bbs-accent-pill {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  height: 20px;
  padding: 0 7px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.13);
  color: rgba(236, 238, 241, 0.80);
  font-size: 11px;
  font-weight: 500;
}
.bbs-ipa {
  font-size: calc(14.5px * var(--bb-fs, 1));
  font-weight: 400;
  color: rgba(236, 238, 241, 0.62);
}

.bbs-quiz-hint {
  margin-top: 10px;
  font-size: 12px;
  font-weight: 400;
  color: rgba(236, 238, 241, 0.42);
}

/* Recall Skeleton Bars */
.bbs-skeleton-wrap {
  margin-top: 18px;
  display: flex;
  flex-direction: column;
  gap: 9px;
}
.bbs-skeleton-bar {
  height: 19px;
  border-radius: 5px;
  background: linear-gradient(90deg, rgba(255,255,255,0.13) 0%, rgba(255,255,255,0.05) 100%);
}
.bbs-skeleton-bar.w1 { width: 170px; }
.bbs-skeleton-bar.w2 { width: 106px; }
.bbs-skeleton-bar.word-mask { width: 196px; height: 38px; border-radius: 8px; }
.bbs-skeleton-bar.ipa-mask { width: 110px; height: 17px; border-radius: 5px; }

/* Learn Pass 2: Context Example Card & Lightbulb Hint Button */
.bbs-ctx-card {
  margin-top: 22px;
  background: rgba(255, 255, 255, 0.115);
  border: none;
  border-radius: 7px;
  padding: 11px 13px;
}
.bbs-ctx-en {
  font-size: calc(17px * var(--bb-fs, 1));
  font-weight: 400;
  line-height: 1.48;
  color: rgba(244, 245, 248, 0.95);
}
.bbs-ctx-en strong { color: #ffffff; font-weight: 700; }
.bbs-ctx-cn {
  margin-top: 5px;
  font-size: calc(16px * var(--bb-fs, 1));
  line-height: 1.46;
  color: rgba(240, 242, 246, 0.86);
}
.bbs-hint-bulb-wrap {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  margin-bottom: 10px;
}
.bbs-hint-bulb-btn {
  width: 34px;
  height: 34px;
  border-radius: 999px !important;
  border: none !important;
  background: rgba(255, 255, 255, 0.13) !important;
  color: rgba(236, 238, 241, 0.86) !important;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 0 !important;
  margin: 0 !important;
  box-shadow: none !important;
  cursor: pointer;
  transition: background 150ms ease, color 150ms ease;
}
.bbs-hint-bulb-btn:hover {
  background: rgba(255, 255, 255, 0.22) !important;
  color: #ffffff !important;
}
.bbs-hint-bulb-lbl {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 12px;
  color: rgba(236, 238, 241, 0.44);
}

/* 4-Choice Quiz Stack (EXACT media_1795883169082_2f490a5d.png burgundy/emerald + ✎+ N pill!) */
.bbs-quiz-wrap {
  flex: 1;
  display: flex;
  flex-direction: column;
  justify-content: center;
  padding-bottom: 18px;
}
.bbs-choices {
  display: flex;
  flex-direction: column;
  gap: 11px;
}
.bbs-choice {
  position: relative;
  width: 100%;
  text-align: left;
  padding: 15px 84px 15px 20px !important;
  margin: 0 !important;
  border-radius: 8px !important;
  border: none !important;
  background: rgba(255, 255, 255, 0.085) !important;
  box-shadow: none !important;
  color: #eceef1 !important;
  cursor: pointer;
  user-select: none;
  -webkit-user-select: none;
  transition: background 180ms ease;
}
.bbs-choice.stagger-in {
  animation: bbsChoiceIn 200ms ease both;
}
.bbs-choice:hover:not(.locked) {
  background: rgba(255, 255, 255, 0.135) !important;
}
.bbs-choice.locked { cursor: default; }
.bbs-choice.locked.clickable-word { cursor: pointer; }
.bbs-choice.correct {
  background: rgba(26, 118, 92, 0.92) !important;
}
.bbs-choice.wrong {
  background: rgba(152, 40, 56, 0.92) !important;
}
.bbs-choice.wrong.shake {
  animation: bbsWrongShake 280ms cubic-bezier(0.36, 0.07, 0.19, 0.97) both;
}
.bbs-choice.dimmed {
  background: rgba(255, 255, 255, 0.065) !important;
}
.bbs-choice.dimmed .bbs-choice-head { color: rgba(236, 238, 241, 0.40); }
.bbs-choice.dimmed .bbs-choice-body { color: rgba(236, 238, 241, 0.45); }

.bbs-choice-head {
  font-size: calc(13px * var(--bb-fs, 1));
  font-weight: 400;
  color: rgba(236, 238, 241, 0.54);
  margin-bottom: 4px;
}
.bbs-choice.correct .bbs-choice-head,
.bbs-choice.wrong .bbs-choice-head {
  font-size: calc(16.5px * var(--bb-fs, 1));
  font-weight: 500;
  color: #f4f6f8;
  margin-bottom: 5px;
}
.bbs-choice-body {
  font-size: calc(15.5px * var(--bb-fs, 1));
  font-weight: 400;
  color: rgba(236, 238, 241, 0.90);
  line-height: 1.45;
}
.bbs-choice.correct .bbs-choice-body,
.bbs-choice.wrong .bbs-choice-body {
  font-size: calc(13.5px * var(--bb-fs, 1));
  color: rgba(240, 243, 246, 0.78);
}
.bbs-choice-num {
  position: absolute;
  right: 18px;
  top: 50%;
  transform: translateY(-50%);
  font-size: 12px;
  font-weight: 400;
  color: rgba(236, 238, 241, 0.34);
}
/* Frosted Quick-Note Pill inside the Green Correct Choice Card (EXACT media_1795883169082_2f490a5d.png!) */
.bbs-choice-note-pill {
  position: absolute;
  right: 16px;
  top: 50%;
  transform: translateY(-50%);
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 30px;
  padding: 0 11px !important;
  margin: 0 !important;
  border-radius: 999px !important;
  border: none !important;
  background: rgba(255, 255, 255, 0.15) !important;
  color: rgba(240, 246, 244, 0.88) !important;
  font-size: 12px !important;
  box-shadow: none !important;
  cursor: pointer;
  transition: background 150ms ease, color 150ms ease;
}
.bbs-choice-note-pill:hover {
  background: rgba(255, 255, 255, 0.25) !important;
  color: #ffffff !important;
}
.bbs-choice-note-pill .bbs-kbd {
  min-width: 15px;
  height: 15px;
  font-size: 9.5px;
  background: rgba(255, 255, 255, 0.14);
  color: rgba(240, 246, 244, 0.72);
}

/* Inline Spelling Input (Optional F key during study) */
.bbs-inline-spell { margin-top: 18px; }
.bbs-spell-input {
  width: min(360px, 80vw);
  background: rgba(255, 255, 255, 0.07);
  border: none;
  border-bottom: 1.5px solid rgba(255, 255, 255, 0.26);
  border-radius: 6px 6px 2px 2px;
  padding: 10px 14px;
  color: #eceef1;
  caret-color: #f5a623;
  font-size: 19px;
  font-weight: 500;
  letter-spacing: 0.03em;
  outline: none;
  transition: border-color 150ms ease, background 150ms ease;
}
.bbs-spell-input:focus { border-bottom-color: #f5a623; background: rgba(255, 255, 255, 0.11); }
.bbs-spell-input.ok { border-bottom-color: #10b981; color: #86efac; }
.bbs-spell-input.err { border-bottom-color: #ef4444; color: #fca5a5; }
.bbs-spell-hint { margin-top: 6px; font-size: 12px; color: rgba(236, 238, 241, 0.48); }

/* Detail / Revealed Answer View */
.bbs-answer-wrap {
  flex: 1;
  min-height: 0;
  margin-top: 10px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.bbs-defs {
  display: flex;
  flex-direction: column;
  gap: 3px;
  margin-bottom: 2px;
}
.bbs-def-line {
  font-size: calc(17.5px * var(--bb-fs, 1));
  font-weight: 400;
  font-style: normal !important;
  color: rgba(242, 244, 247, 0.94);
  line-height: 1.48;
}
.bbs-pos {
  font-style: normal !important;
  font-weight: 400;
  color: rgba(236, 238, 241, 0.82);
  margin-right: 6px;
}
.bbs-meaning-txt {
  display: inline;
  border-bottom: none;
  padding-bottom: 0;
}

/* Example Sentence Card — Authentic BuBei matte luminous rounded panel */
.bbs-example-card {
  position: relative;
  z-index: 2;
  flex-shrink: 0;
  background: rgba(255, 255, 255, 0.105);
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 10px;
  padding: 13px 16px 14px 16px;
}
.bbs-example-card.ex-rise {
  animation: bbsExRise 190ms cubic-bezier(0.16, 1, 0.3, 1) both;
}
.bbs-ex-en {
  position: relative;
  font-size: calc(16.5px * var(--bb-fs, 1));
  font-weight: 400;
  line-height: 1.5;
  color: rgba(244, 245, 248, 0.95);
  padding-right: 0;
}
.bbs-ex-mark {
  display: inline-block;
  font-size: 9px;
  opacity: 0.42;
  margin-right: 4px;
  vertical-align: 0.22em;
  user-select: none;
}
.bbs-ex-en strong { color: #ffffff; font-weight: 700; }
.bbs-ex-cn {
  margin-top: 5px;
  font-size: calc(15.5px * var(--bb-fs, 1));
  font-weight: 400;
  line-height: 1.48;
  color: rgba(240, 242, 246, 0.84);
  padding-right: 52px;
}
.bbs-ex-audio {
  position: absolute;
  right: 11px;
  bottom: 10px;
  display: inline-flex;
  align-items: center;
  gap: 4px;
  height: 22px;
  padding: 0 7px !important;
  margin: 0 !important;
  border-radius: 6px !important;
  border: none !important;
  background: rgba(255, 255, 255, 0.14) !important;
  color: rgba(240, 242, 246, 0.78) !important;
  font-size: 10.5px !important;
  font-weight: 500 !important;
  box-shadow: none !important;
  cursor: pointer;
  transition: background 150ms ease, color 150ms ease;
}
.bbs-ex-audio:hover { background: rgba(255, 255, 255, 0.24) !important; color: #ffffff !important; }

/* Tap-to-lookup English word tokens inside examples, context & collocations */
.bbs-tap-word {
  border-radius: 4px;
  padding: 0 1px;
  margin: 0 -1px;
  cursor: pointer;
  transition: background 120ms ease, color 120ms ease;
}
.bbs-tap-word:hover {
  background: rgba(255, 255, 255, 0.14);
}
.bbs-tap-word.active {
  background: rgba(235, 134, 88, 0.78) !important;
  color: #16181f !important;
  padding: 1px 3px;
  margin: 0 -2px;
}

/* Full-Height Lower Knowledge Card — Exact BuBei airy translucent panel */
.bbs-knowledge-card {
  position: relative;
  flex: 1;
  min-height: 210px;
  background: rgba(255, 255, 255, 0.105);
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 10px;
  padding: 14px 16px 10px 16px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}
.bbs-k-body {
  flex: 1;
  overflow-y: auto;
  scrollbar-gutter: stable;
  font-size: calc(16px * var(--bb-fs, 1));
  font-weight: 400;
  line-height: 1.5;
  color: rgba(242, 244, 247, 0.92);
}
.bbs-k-body::-webkit-scrollbar { width: 5px; }
.bbs-k-body::-webkit-scrollbar-thumb { background: rgba(255,255,255,0.12); border-radius: 999px; }

.bbs-col-row {
  display: flex;
  align-items: baseline;
  gap: 10px;
  margin-bottom: 12px;
  cursor: pointer;
}
.bbs-col-en {
  display: inline-block;
  font-size: calc(16.5px * var(--bb-fs, 1));
  line-height: 1.3;
  color: rgba(244, 245, 248, 0.95);
  border-bottom: none;
  padding-bottom: 0;
  transition: color 140ms ease;
}
.bbs-col-row:hover .bbs-col-en { color: #ffffff; }
.bbs-col-cn {
  color: rgba(240, 242, 246, 0.80);
  font-size: calc(15.5px * var(--bb-fs, 1));
  line-height: 1.3;
}
.bbs-deriv-row {
  margin-bottom: 9px;
  font-size: calc(16px * var(--bb-fs, 1));
  line-height: 1.48;
  color: rgba(242, 244, 247, 0.92);
}

/* Synonyms inline + dark-indigo popover */
.bbs-syn-head { font-size: calc(15px * var(--bb-fs, 1)); color: rgba(236, 238, 241, 0.56); margin-bottom: 6px; }
.bbs-syn-line { display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px; font-size: calc(17px * var(--bb-fs, 1)); line-height: 1.65; }
.bbs-syn-word {
  padding: 1px 5px; border-radius: 4px; color: rgba(236, 238, 241, 0.88);
  cursor: pointer; transition: background 140ms ease, color 140ms ease;
}
.bbs-syn-word:hover { background: rgba(255, 255, 255, 0.10); color: #ffffff; }
.bbs-syn-word.selected { background: rgba(148, 163, 218, 0.34); color: #ffffff; }
.bbs-syn-word.self { color: rgba(236, 238, 241, 0.44); cursor: default; }
.bbs-syn-word.self:hover { background: transparent; color: rgba(236, 238, 241, 0.44); }
.bbs-syn-sep { color: rgba(236, 238, 241, 0.34); margin: 0 2px; user-select: none; }

.bbs-syn-pop {
  position: fixed;
  z-index: 80;
  width: 286px;
  max-width: 84vw;
  background: #242938;
  border: 1px solid rgba(255, 255, 255, 0.10);
  border-radius: 10px;
  padding: 14px 16px 13px 16px;
  box-shadow: 0 16px 40px rgba(0, 0, 0, 0.48);
  color: #eceef1;
  text-align: left;
  animation: bbsExRise 140ms cubic-bezier(0.22, 1, 0.36, 1) both;
}
.bbs-syn-pop-top { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.bbs-syn-pop-word { font-size: 17px; font-weight: 700; color: #f08b55; cursor: pointer; }
.bbs-syn-pop-star {
  background: transparent !important; border: none !important; box-shadow: none !important;
  color: rgba(236, 238, 241, 0.62) !important; font-size: 16px !important;
  cursor: pointer; padding: 2px 4px !important; margin: 0 !important;
}
.bbs-syn-pop-star.on { color: #f5a623 !important; }
.bbs-syn-pop-phon {
  margin-top: 6px; display: inline-flex; align-items: center; gap: 6px;
  cursor: pointer; font-size: 12.5px; color: rgba(236, 238, 241, 0.68);
}
.bbs-syn-pop-defs {
  margin-top: 10px; font-size: 12.5px; line-height: 1.58; color: rgba(236, 238, 241, 0.88);
  display: flex; flex-direction: column; gap: 3px;
}
.bbs-syn-pop-extra {
  margin-top: 8px; padding-top: 8px; border-top: 1px solid rgba(255, 255, 255, 0.08);
  font-size: 12px; line-height: 1.5; color: rgba(236, 238, 241, 0.72);
}
.bbs-syn-pop-foot { margin-top: 12px; display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.bbs-syn-pop-link {
  background: transparent !important; border: none !important; padding: 0 !important; margin: 0 !important;
  box-shadow: none !important; color: rgba(236, 238, 241, 0.56) !important; font-size: 12px !important; cursor: pointer;
}
.bbs-syn-pop-link:hover { color: #ffffff !important; }

/* Overflow "..." menu popover in top bar */
.bbs-more-wrap { position: relative; display: inline-flex; align-items: center; }
.bbs-more-pop {
  position: absolute; top: calc(100% + 8px); right: 0; z-index: 75;
  min-width: 174px; padding: 6px; border-radius: 10px;
  background: rgba(30, 35, 48, 0.96); border: 1px solid rgba(255, 255, 255, 0.12);
  box-shadow: 0 14px 36px rgba(0, 0, 0, 0.42);
  display: flex; flex-direction: column; gap: 2px;
}
.bbs-more-pop.hidden { display: none !important; }
.bbs-more-item {
  display: flex; align-items: center; justify-content: space-between; gap: 10px;
  width: 100%; padding: 8px 10px !important; margin: 0 !important;
  border: none !important; border-radius: 7px !important;
  background: transparent !important; box-shadow: none !important;
  color: rgba(242, 244, 247, 0.90) !important; font-size: 12.5px !important; font-weight: 400 !important;
  cursor: pointer; text-align: left;
}
.bbs-more-item:hover { background: rgba(255, 255, 255, 0.09) !important; color: #ffffff !important; }
.bbs-more-dot { font-size: 11px; color: #2fe0b2; font-weight: 600; }

.bbs-note-callout {
  padding: 2px 0; border-radius: 0; background: transparent;
  border: none; color: rgba(242, 244, 247, 0.90); font-size: 16px; line-height: 1.56;
  white-space: pre-wrap;
}
.bbs-note-editor {
  width: 100%; min-height: 84px; margin-top: 8px; padding: 9px 11px; border-radius: 6px;
  background: rgba(15, 20, 32, 0.42); border: 1px solid rgba(255, 255, 255, 0.12);
  color: #eceef1; font-size: 15px; font-family: inherit; outline: none; resize: vertical;
}
.bbs-note-save {
  margin-top: 8px !important; padding: 5px 14px !important; border-radius: 6px !important;
  border: none !important; background: rgba(255, 255, 255, 0.16) !important;
  color: #f3f4f6 !important; font-size: 12.5px !important; font-weight: 500 !important; cursor: pointer;
}

/* Knowledge Card Footer Tabs (ZERO horizontal jumping — constant font-weight: 400!) */
.bbs-k-footer {
  margin-top: 8px; padding-top: 4px;
  display: flex; align-items: center; justify-content: space-between; flex-shrink: 0;
}
.bbs-k-tabs { display: flex; align-items: center; gap: 5px; }
.bbs-k-tools { display: inline-flex; align-items: center; gap: 6px; }
.bbs-k-tab {
  display: inline-flex; align-items: center; gap: 4px;
  padding: 3px 8px !important; margin: 0 !important; border-radius: 6px !important;
  border: none !important; background: transparent !important; box-shadow: none !important;
  color: rgba(236, 238, 241, 0.54) !important; font-size: 12px !important; font-weight: 400 !important;
  cursor: pointer; transition: background 140ms ease, color 140ms ease;
}
.bbs-k-tab:hover { color: rgba(255, 255, 255, 0.90) !important; }
.bbs-k-tab.active { background: rgba(255, 255, 255, 0.18) !important; color: #f3f4f6 !important; font-weight: 500 !important; }
.bbs-k-tool-pill {
  display: inline-flex; align-items: center; gap: 5px;
  height: 24px; padding: 0 8px !important; margin: 0 !important; border-radius: 6px !important;
  border: none !important; background: rgba(255, 255, 255, 0.10) !important; box-shadow: none !important;
  color: rgba(236, 238, 241, 0.72) !important; font-size: 11px !important; font-weight: 500 !important;
  cursor: pointer; transition: background 140ms ease, color 140ms ease;
}
.bbs-k-tool-pill:hover { background: rgba(255, 255, 255, 0.20) !important; color: #ffffff !important; }

/* Bottom Action Bar — Aligned with content column width matching BuBeiDanCi */
.bbs-bottom {
  flex-shrink: 0;
  width: 100%;
  padding: 0 12px 10px 12px;
  display: flex;
  flex-direction: column;
  align-items: center;
}
.bbs-helper-caption {
  text-align: center;
  font-size: 12px;
  line-height: 1.65;
  color: rgba(236, 238, 241, 0.40);
  margin-bottom: 12px;
  padding: 0 24px;
}
.bbs-actions-3 {
  width: 100%;
  display: grid;
  grid-template-columns: 1fr 1fr 1fr;
  gap: 6px;
  align-items: stretch;
}
.bbs-actions-2 {
  width: 100%;
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 6px;
  align-items: stretch;
}
.bbs-actions-1 {
  width: 100%;
  display: grid;
  grid-template-columns: 1fr;
  align-items: stretch;
}

.bbs-act {
  width: 100%;
  height: 50px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 5px;
  padding: 0 12px !important;
  margin: 0 !important;
  border: none !important;
  border-radius: 8px !important;
  background: transparent !important;
  box-shadow: none !important;
  color: rgba(236, 238, 241, 0.88) !important;
  font-size: 14.5px !important;
  font-weight: 500 !important;
  cursor: pointer;
  transition: background 90ms ease;
}
.bbs-act:active {
  background: rgba(255, 255, 255, 0.09) !important;
}
.bbs-act-line { display: inline-flex; align-items: center; gap: 6px; }
.bbs-act-bar { width: 14px; height: 2.5px; border-radius: 999px; transition: background 220ms cubic-bezier(0.22, 1, 0.36, 1); }
.bbs-act.teal .bbs-act-bar { background: #10b981; }
.bbs-act.amber .bbs-act-bar { background: #f59e0b; }
.bbs-act.coral .bbs-act-bar { background: #ef4444; }

/* ---- SCREEN 1: Post-Recognition Spelling Gate (BuBei Minimalist Wide-Pill Layout) ---- */
.bbs-gate-skip-wrap { position: relative; display: inline-flex; align-items: center; }
.bbs-gate-skip-btn {
  display: inline-flex; align-items: center; gap: 6px; height: 32px;
  padding: 0 13px !important; margin: 0 !important; border-radius: 999px !important;
  border: 1px solid rgba(255, 255, 255, 0.14) !important;
  background: rgba(255, 255, 255, 0.13) !important;
  color: rgba(236, 238, 241, 0.88) !important; font-size: 12.5px !important;
  font-weight: 400 !important; box-shadow: none !important; cursor: pointer;
  transition: background 150ms ease, color 150ms ease;
}
.bbs-gate-skip-btn:hover { background: rgba(255, 255, 255, 0.22) !important; color: #ffffff !important; }
.bbs-gate-skip-kbd {
  font-size: 11px; font-weight: 400; opacity: 0.62; letter-spacing: 0.01em;
}

.bbs-gate-center {
  flex: 1; display: flex; flex-direction: column; align-items: center;
  justify-content: center; padding: 0 24px 68px 24px; text-align: center;
}
.bbs-gold-seal-wrap {
  display: inline-flex;
  filter: drop-shadow(0 4px 12px rgba(239, 155, 24, 0.28));
}
.bbs-gate-title {
  margin-top: 14px; font-size: 19px; font-weight: 600;
  color: #f3f4f6; letter-spacing: 0.01em; line-height: 1.3;
}
.bbs-gate-sub {
  margin-top: 6px; font-size: 12.5px; font-weight: 400;
  color: rgba(236, 238, 241, 0.56); line-height: 1.4;
}
.bbs-gate-btns {
  margin-top: 32px; width: min(940px, 88vw);
  display: flex; align-items: center; justify-content: center; gap: 14px; flex-wrap: nowrap;
}
.bbs-gate-btns.single { width: min(460px, 84vw); }
.bbs-gate-pill {
  flex: 1; min-width: 0; height: 50px; padding: 0 24px !important; margin: 0 !important;
  border-radius: 999px !important;
  border: 1px solid rgba(255, 255, 255, 0.13) !important;
  background: rgba(255, 255, 255, 0.11) !important; color: #f3f4f6 !important;
  box-shadow: none !important; cursor: pointer; display: inline-flex;
  flex-direction: column; align-items: center; justify-content: center; gap: 2px;
  transition: background 150ms ease, border-color 150ms ease;
}
.bbs-gate-pill:hover {
  background: rgba(255, 255, 255, 0.18) !important;
  border-color: rgba(255, 255, 255, 0.22) !important;
}
.bbs-gate-pill-top {
  display: inline-flex; align-items: center; gap: 6px;
  font-size: 13.5px; font-weight: 600; color: #f58c56; line-height: 1.25;
}
.bbs-gate-kbd {
  display: inline-flex; align-items: center; justify-content: center;
  min-width: 15px; height: 15px; padding: 0 4px; border-radius: 3.5px;
  border: 1px solid rgba(255, 255, 255, 0.18);
  background: rgba(255, 255, 255, 0.05);
  color: rgba(236, 238, 241, 0.52);
  font-size: 9.5px; font-weight: 500; line-height: 1;
}
.bbs-gate-pill-cnt {
  font-size: 11px; font-weight: 400; color: rgba(236, 238, 241, 0.50); line-height: 1.2;
}

/* ---- SCREEN 2: Minimalist Spelling Screen ---- */
@keyframes bbsSpErrShake {
  0%   { transform: translateX(0); }
  20%  { transform: translateX(10px); }
  45%  { transform: translateX(-8px); }
  70%  { transform: translateX(5px); }
  100% { transform: translateX(0); }
}
@keyframes bbsSpAnswerFadeIn {
  from { opacity: 0; transform: translate3d(0, 3px, 0); }
  to   { opacity: 1; transform: translate3d(0, 0, 0); }
}
@keyframes bbsCaretBlink {
  0%, 49% { opacity: 1; }
  50%, 100% { opacity: 0; }
}
@keyframes bbsSpOutNext {
  from { transform: translate3d(0, 0, 0); }
  to   { transform: translate3d(-100vw, 0, 0); }
}
@keyframes bbsSpInNext {
  from { transform: translate3d(100vw, 0, 0); }
  to   { transform: translate3d(0, 0, 0); }
}
@keyframes bbsSpOutPrev {
  from { transform: translate3d(0, 0, 0); }
  to   { transform: translate3d(100vw, 0, 0); }
}
@keyframes bbsSpInPrev {
  from { transform: translate3d(-100vw, 0, 0); }
  to   { transform: translate3d(0, 0, 0); }
}

.bbs-sp-dots { display: inline-flex; align-items: center; gap: 6px; }
.bbs-sp-dot {
  width: 5px; height: 5px; border-radius: 999px;
  background: rgba(255, 255, 255, 0.22);
  transition: background 200ms ease, transform 220ms cubic-bezier(0.22, 1.35, 0.36, 1), box-shadow 220ms ease;
}
.bbs-sp-dot.done,
#bb-study-layer[data-tone="light"] .bbs-sp-dot.done {
  background: #2ea994;
}
.bbs-sp-dot.cur {
  transform: scale(1.48);
  box-shadow: 0 0 0 2px rgba(255, 255, 255, 0.20);
}
.bbs-sp-dot.cur:not(.done) { background: rgba(255, 255, 255, 0.62); }
#bb-study-layer[data-tone="light"] .bbs-sp-dot { background: rgba(24, 27, 35, 0.18); }
#bb-study-layer[data-tone="light"] .bbs-sp-dot.cur:not(.done) {
  background: rgba(24, 27, 35, 0.50);
  box-shadow: 0 0 0 2px rgba(24, 27, 35, 0.14);
}
#bb-study-layer[data-tone="light"] .bbs-sp-dot.cur.done {
  box-shadow: 0 0 0 2px rgba(46, 169, 148, 0.25);
}

.bbs-sp-canvas {
  flex: 1; width: 100%; position: relative; overflow: hidden;
  display: flex; flex-direction: column; align-items: center;
  justify-content: center; padding-bottom: 34px; text-align: center;
  touch-action: pan-y; user-select: none;
}
.bbs-sp-track {
  position: relative; width: 100%;
  display: grid; place-items: center;
}
.bbs-sp-word-stage {
  grid-area: 1 / 1;
  width: min(680px, 88vw);
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  will-change: transform;
}
.bbs-sp-word-stage.outgoing { pointer-events: none; }
.bbs-sp-word-stage.out-next { animation: bbsSpOutNext 360ms cubic-bezier(0.22, 1, 0.36, 1) forwards; }
.bbs-sp-word-stage.in-next  { animation: bbsSpInNext 360ms cubic-bezier(0.22, 1, 0.36, 1) forwards; }
.bbs-sp-word-stage.out-prev { animation: bbsSpOutPrev 360ms cubic-bezier(0.22, 1, 0.36, 1) forwards; }
.bbs-sp-word-stage.in-prev  { animation: bbsSpInPrev 360ms cubic-bezier(0.22, 1, 0.36, 1) forwards; }

.bbs-sp-bare-input {
  width: 100%; background: transparent; border: none; outline: none; text-align: center;
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "PingFang SC",
               "Hiragino Sans GB", "Helvetica Neue", sans-serif !important;
  color: #ffffff; caret-color: #f5a623;
  font-size: clamp(calc(26px * var(--bb-fs, 1)), 2.8vw, calc(34px * var(--bb-fs, 1)));
  font-weight: 700; letter-spacing: -0.015em; line-height: 1.15; padding: 4px 8px;
}
.bbs-sp-bare-input::placeholder { color: rgba(236, 238, 241, 0.14); font-weight: 400; }

.bbs-sp-word-display {
  display: inline-flex; align-items: center; justify-content: center; flex-wrap: wrap;
  min-height: 48px; padding: 4px 8px;
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "PingFang SC",
               "Hiragino Sans GB", "Helvetica Neue", sans-serif !important;
  font-size: clamp(calc(26px * var(--bb-fs, 1)), 2.8vw, calc(34px * var(--bb-fs, 1)));
  font-weight: 700; letter-spacing: -0.015em; line-height: 1.15; cursor: text;
}
.bbs-sp-word-display.err-shake {
  animation: bbsSpErrShake 420ms cubic-bezier(0.36, 0.07, 0.19, 0.97) both;
}
.bbs-sp-tok-ok { color: #2fe0b2; text-shadow: 0 1px 12px rgba(0, 0, 0, 0.22); }
.bbs-sp-tok-err { color: #ff5c6c; }
.bbs-sp-tok-extra { color: #ffad28; }
.bbs-sp-syl-dot,
.bbs-sp-word-display .syl-dot {
  display: inline-block; color: #2fe0b2; opacity: 0.82;
  margin: 0 -0.06em; padding: 0; letter-spacing: 0;
  font-size: 0.86em; line-height: 1; vertical-align: 0.02em;
}
.bbs-sp-word-display.has-err .bbs-sp-syl-dot { color: rgba(255, 92, 108, 0.78); }
.bbs-sp-caret {
  display: inline-block; width: 2px; height: 0.92em;
  background: #f5a623; vertical-align: -0.08em; margin-left: 2px;
  border-radius: 1px; animation: bbsCaretBlink 1.05s steps(1) infinite;
}

.bbs-sp-meaning-line {
  margin-top: 10px; font-size: 14.5px; font-weight: 500;
  color: rgba(255, 255, 255, 0.96); line-height: 1.55;
  text-shadow: 0 1px 10px rgba(0, 0, 0, 0.28);
  display: inline-flex; align-items: center; gap: 8px; cursor: pointer;
}
.bbs-sp-meaning-line:hover { color: #ffffff; }
#bb-study-layer[data-tone="light"] .bbs-sp-meaning-line {
  color: #111318; font-weight: 600; text-shadow: none;
}
#bb-study-layer[data-tone="light"] .bbs-sp-meaning-line:hover { color: #000000; }

.bbs-sp-answer-line {
  margin-top: 6px;
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "PingFang SC",
               "Hiragino Sans GB", "Helvetica Neue", sans-serif !important;
  font-size: clamp(calc(22px * var(--bb-fs, 1)), 2.4vw, calc(28px * var(--bb-fs, 1)));
  font-weight: 700; letter-spacing: -0.015em; line-height: 1.18;
  color: #2fe0b2; text-shadow: 0 1px 12px rgba(0, 0, 0, 0.22); cursor: pointer;
}
.bbs-sp-answer-line.fade-in {
  animation: bbsSpAnswerFadeIn 240ms ease-out both;
}
.bbs-sp-answer-line .syl-dot {
  display: inline-block; color: rgba(47, 224, 178, 0.82);
  margin: 0 -0.06em; padding: 0; letter-spacing: 0;
  font-size: 0.86em; line-height: 1; vertical-align: 0.02em;
}
#bb-study-layer[data-tone="light"] .bbs-sp-bare-input { color: #0d1016; font-weight: 700; }
#bb-study-layer[data-tone="light"] .bbs-sp-tok-ok { color: #047857; text-shadow: none; }
#bb-study-layer[data-tone="light"] .bbs-sp-tok-err { color: #dc2626; }
#bb-study-layer[data-tone="light"] .bbs-sp-tok-extra { color: #d97706; }
#bb-study-layer[data-tone="light"] .bbs-sp-syl-dot,
#bb-study-layer[data-tone="light"] .bbs-sp-word-display .syl-dot { color: #047857; }
#bb-study-layer[data-tone="light"] .bbs-sp-word-display.has-err .bbs-sp-syl-dot { color: rgba(220, 38, 38, 0.78); }
#bb-study-layer[data-tone="light"] .bbs-sp-answer-line { color: #047857; text-shadow: none; }
#bb-study-layer[data-tone="light"] .bbs-sp-answer-line .syl-dot { color: rgba(4, 120, 87, 0.78); }

.bbs-sp-bottom-pills {
  width: 100%; padding: 0 38px;
  display: flex; align-items: center; justify-content: space-between;
}
.bbs-sp-pill {
  height: 36px; padding: 0 16px !important; margin: 0 !important;
  border-radius: 999px !important; border: none !important;
  background: rgba(255, 255, 255, 0.14) !important; color: rgba(242, 244, 247, 0.90) !important;
  font-size: 13.5px !important; font-weight: 400 !important; box-shadow: none !important;
  display: inline-flex; align-items: center; gap: 7px; cursor: pointer;
  transition: background 150ms ease, color 150ms ease;
}
.bbs-sp-pill:hover { background: rgba(255, 255, 255, 0.22) !important; color: #ffffff !important; }
.bbs-sp-pill.ipa-mode {
  padding: 0 18px !important;
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", sans-serif;
  font-size: 14px !important; letter-spacing: 0.01em;
}
#bb-study-layer[data-tone="light"] .bbs-sp-pill {
  background: rgba(24, 27, 35, 0.10) !important; color: rgba(24, 27, 35, 0.86) !important;
}
#bb-study-layer[data-tone="light"] .bbs-sp-pill:hover {
  background: rgba(24, 27, 35, 0.16) !important; color: #111318 !important;
}

/* Fullscreen Minimalist Blur Note Screen */
.bbs-fn-wrap {
  width: 100%; height: 100%;
  display: flex; flex-direction: column; justify-content: space-between;
}
.bbs-fn-top {
  height: 74px; padding-top: 30px;
  display: flex; align-items: center; justify-content: center;
  font-size: 14px; font-weight: 500; color: rgba(236, 238, 241, 0.88);
  flex-shrink: 0;
}
.bbs-fn-center {
  flex: 1; display: flex; align-items: center; justify-content: center;
  padding: 16px 24px;
}
.bbs-fn-card {
  width: min(740px, 84vw);
  height: min(360px, 46vh);
  background: rgba(255, 255, 255, 0.085);
  border: 1px solid rgba(255, 255, 255, 0.11);
  border-radius: 14px;
  padding: 20px 22px 14px 22px;
  display: flex; flex-direction: column; justify-content: space-between;
}
.bbs-fn-ta {
  width: 100%; flex: 1; min-height: 0;
  background: transparent; border: none; outline: none; resize: none;
  color: rgba(244, 246, 249, 0.94);
  font-size: 15.5px; line-height: 1.65; font-family: inherit;
}
.bbs-fn-ta::placeholder { color: rgba(236, 238, 241, 0.36); }
.bbs-fn-card-foot {
  display: flex; align-items: center; justify-content: space-between;
  gap: 12px; padding-top: 10px;
}
.bbs-fn-chips { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; min-width: 0; }
.bbs-fn-chip {
  display: inline-flex; align-items: center;
  max-width: 420px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  padding: 4px 10px; border-radius: 7px;
  background: rgba(255, 255, 255, 0.14);
  color: rgba(242, 244, 247, 0.88);
  font-size: 12px; font-weight: 400;
}
.bbs-fn-cnt {
  font-size: 12px; color: rgba(236, 238, 241, 0.45);
  font-variant-numeric: tabular-nums; flex-shrink: 0;
}
.bbs-fn-bottom {
  padding: 0 38px 26px 38px;
  display: flex; align-items: center; justify-content: space-between;
  flex-shrink: 0;
}
#bb-study-layer[data-tone="light"] .bbs-fn-top { color: #181b22; }
#bb-study-layer[data-tone="light"] .bbs-fn-card {
  background: rgba(255, 255, 255, 0.46);
  border-color: rgba(24, 27, 35, 0.12);
}
#bb-study-layer[data-tone="light"] .bbs-fn-ta { color: #181b22; }
#bb-study-layer[data-tone="light"] .bbs-fn-ta::placeholder { color: rgba(24, 27, 35, 0.38); }
#bb-study-layer[data-tone="light"] .bbs-fn-chip {
  background: rgba(24, 27, 35, 0.09); color: rgba(24, 27, 35, 0.82);
}
#bb-study-layer[data-tone="light"] .bbs-fn-cnt { color: rgba(24, 27, 35, 0.45); }

/* Inline Modals (Quit-Spelling Confirm & Quick-Note from Wrong Choice ✎+ N!) */
.bbs-modal-backdrop {
  position: fixed; inset: 0; z-index: 90;
  background: rgba(10, 13, 20, 0.52);
  backdrop-filter: blur(8px); -webkit-backdrop-filter: blur(8px);
  display: flex; align-items: center; justify-content: center;
}
.bbs-modal-card {
  width: 340px; max-width: 86vw;
  background: rgba(34, 38, 52, 0.96);
  border: 1px solid rgba(255, 255, 255, 0.10);
  border-radius: 14px; padding: 20px 20px 18px 20px; text-align: center;
  box-shadow: 0 20px 50px rgba(0, 0, 0, 0.45);
}
.bbs-modal-title { font-size: 15.5px; font-weight: 600; color: #f3f4f6; }
.bbs-modal-sub { margin-top: 6px; font-size: 12.5px; color: rgba(236, 238, 241, 0.56); }
.bbs-modal-btns { margin-top: 16px; display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
.bbs-modal-btn {
  padding: 8px 12px !important; margin: 0 !important; border-radius: 8px !important;
  border: none !important; background: rgba(255, 255, 255, 0.10) !important;
  color: #eceef1 !important; font-size: 13px !important; font-weight: 500 !important;
  box-shadow: none !important; cursor: pointer;
}
.bbs-modal-btn:hover { background: rgba(255, 255, 255, 0.18) !important; }
.bbs-modal-btn.danger { background: rgba(239, 68, 68, 0.22) !important; color: #fca5a5 !important; }
.bbs-modal-btn.danger:hover { background: rgba(239, 68, 68, 0.34) !important; }
.bbs-modal-btn.primary { background: rgba(45, 212, 191, 0.24) !important; color: #5eead4 !important; }
.bbs-modal-btn.primary:hover { background: rgba(45, 212, 191, 0.36) !important; }

/* ---- SCREEN 3: Round Summary "小结" (Full-width BuBei list + eye toggle + minimal footer!) ---- */
.bbs-sum-container {
  flex: 1; min-height: 0; width: 100%;
  padding: 6px 38px 0 38px;
  display: flex; flex-direction: column;
}
.bbs-sum-tip {
  height: 30px; border-radius: 8px;
  background: rgba(255, 255, 255, 0.055);
  display: flex; align-items: center; justify-content: center; gap: 6px;
  font-size: 12px; color: rgba(245, 247, 250, 0.62);
  margin-bottom: 10px; flex-shrink: 0;
}
.bbs-sum-flush-list {
  flex: 1; min-height: 0; overflow-y: auto; scrollbar-gutter: stable;
  padding: 2px 0 12px 0;
  -webkit-mask-image: linear-gradient(to bottom, #000 0%, #000 94%, transparent 100%);
  mask-image: linear-gradient(to bottom, #000 0%, #000 94%, transparent 100%);
}
.bbs-sum-flush-list::-webkit-scrollbar { width: 5px; }
.bbs-sum-flush-list::-webkit-scrollbar-thumb { background: rgba(255,255,255,0.12); border-radius: 999px; }
.bbs-sum-item {
  border: none; border-radius: 8px;
  padding: 9px 14px; cursor: pointer; transition: background 130ms ease;
}
.bbs-sum-item:hover { background: rgba(255, 255, 255, 0.055); }
.bbs-sum-item-top { display: flex; align-items: center; justify-content: space-between; gap: 14px; }
.bbs-sum-item-word {
  font-size: 15.5px; font-weight: 500; color: #f5f7fa;
  display: inline-flex; align-items: center; gap: 8px;
}
.bbs-sum-item-right { display: inline-flex; align-items: center; gap: 10px; flex-shrink: 0; }
.bbs-sum-ivl { font-size: 12.5px; color: rgba(245, 247, 250, 0.58); font-weight: 400; }
.bbs-sum-ivl.done { color: #2ea994; font-weight: 500; }
.bbs-sum-item-exp {
  margin-top: 5px; font-size: 13.5px; color: rgba(245, 247, 250, 0.72); line-height: 1.5;
  display: flex; align-items: baseline; justify-content: space-between; gap: 12px;
}
.bbs-sum-foot {
  flex-shrink: 0; width: 100%; padding: 10px 12px 18px 12px;
  display: flex; flex-direction: column; align-items: center; gap: 10px;
}
.bbs-sum-count-line { font-size: 12.5px; color: rgba(245, 247, 250, 0.62); }
.bbs-sum-continue {
  display: inline-flex; flex-direction: column; align-items: center; justify-content: center; gap: 6px;
  width: 100%; min-height: 50px;
  padding: 12px 24px 10px 24px !important; margin: 0 !important;
  border: none !important; border-radius: 10px !important;
  background: transparent !important; box-shadow: none !important;
  color: #f5f7fa !important; font-size: 15.5px !important; font-weight: 500 !important;
  cursor: pointer; transition: background 140ms ease, transform 120ms ease;
}
.bbs-sum-continue:hover { background: rgba(255, 255, 255, 0.08) !important; }
.bbs-sum-continue:active { transform: scale(0.98); }
.bbs-sum-continue-bar {
  width: 14px; height: 2.5px; border-radius: 999px; background: #2ea994;
}

/* ---- Automatic Light-Tone Wallpaper Adaptive Theme (BuBei Luminous Soft Backdrop + Charcoal Ink) ---- */
#bb-study-layer[data-tone="light"] {
  background: #eceaf0;
  color: #111318;
}
#bb-study-layer[data-tone="light"] #bbs-bg-img {
  filter: blur(92px) brightness(1.00) saturate(1.20);
  transform: scale(1.24);
}
#bb-study-layer[data-tone="light"] #bbs-bg-scrim {
  background: radial-gradient(ellipse 90% 80% at 50% 45%, rgba(255, 255, 255, 0.04) 0%, rgba(18, 22, 32, 0.06) 100%);
}
#bb-study-layer[data-tone="light"] .bbs-top-center { color: rgba(17, 19, 24, 0.80); }
#bb-study-layer[data-tone="light"] .bbs-back-btn { color: rgba(17, 19, 24, 0.78) !important; }
#bb-study-layer[data-tone="light"] .bbs-back-btn:hover { color: #111318 !important; background: rgba(17, 19, 24, 0.06) !important; }
#bb-study-layer[data-tone="light"] .bbs-tool-btn { color: rgba(17, 19, 24, 0.70) !important; }
#bb-study-layer[data-tone="light"] .bbs-tool-btn:hover { color: #111318 !important; background: rgba(17, 19, 24, 0.06) !important; }
#bb-study-layer[data-tone="light"] .bbs-tool-btn.active { color: #d97706 !important; }
#bb-study-layer[data-tone="light"] .bbs-tool-btn.spell-on { color: #0f766e !important; background: rgba(15, 118, 110, 0.12) !important; }
#bb-study-layer[data-tone="light"] .bbs-kbd { background: rgba(17, 19, 24, 0.08); color: rgba(17, 19, 24, 0.58); }
#bb-study-layer[data-tone="light"] .bbs-word { color: #111318; }
#bb-study-layer[data-tone="light"] .bbs-word .syl-dot { color: rgba(17, 19, 24, 0.36); }
#bb-study-layer[data-tone="light"] .bbs-dot { background: rgba(17, 19, 24, 0.18); }
#bb-study-layer[data-tone="light"] .bbs-accent-pill { background: rgba(17, 19, 24, 0.09); color: rgba(17, 19, 24, 0.82); }
#bb-study-layer[data-tone="light"] .bbs-ipa { color: rgba(17, 19, 24, 0.72); }
#bb-study-layer[data-tone="light"] .bbs-quiz-hint,
#bb-study-layer[data-tone="light"] .bbs-hint-bulb-lbl,
#bb-study-layer[data-tone="light"] .bbs-helper-caption,
#bb-study-layer[data-tone="light"] .bbs-sum-count-line,
#bb-study-layer[data-tone="light"] .bbs-gate-sub,
#bb-study-layer[data-tone="light"] .bbs-gate-pill-cnt,
#bb-study-layer[data-tone="light"] .bbs-syn-head,
#bb-study-layer[data-tone="light"] .bbs-spell-hint { color: rgba(17, 19, 24, 0.58); }
#bb-study-layer[data-tone="light"] .bbs-sum-tip {
  background: rgba(17, 19, 24, 0.055);
  color: rgba(17, 19, 24, 0.62);
}
#bb-study-layer[data-tone="light"] .bbs-skeleton-bar {
  background: linear-gradient(90deg, rgba(255, 255, 255, 0.56) 0%, rgba(255, 255, 255, 0.08) 100%);
}
#bb-study-layer[data-tone="light"] .bbs-ctx-card,
#bb-study-layer[data-tone="light"] .bbs-example-card,
#bb-study-layer[data-tone="light"] .bbs-knowledge-card {
  background: rgba(255, 255, 255, 0.32);
  border: 1px solid rgba(255, 255, 255, 0.24);
}
#bb-study-layer[data-tone="light"] .bbs-ctx-en,
#bb-study-layer[data-tone="light"] .bbs-ex-en,
#bb-study-layer[data-tone="light"] .bbs-def-line,
#bb-study-layer[data-tone="light"] .bbs-col-en,
#bb-study-layer[data-tone="light"] .bbs-deriv-row,
#bb-study-layer[data-tone="light"] .bbs-k-body,
#bb-study-layer[data-tone="light"] .bbs-note-callout { color: #1a1d24; }
#bb-study-layer[data-tone="light"] .bbs-ctx-en strong,
#bb-study-layer[data-tone="light"] .bbs-ex-en strong { color: #0e1015; }
#bb-study-layer[data-tone="light"] .bbs-ctx-cn,
#bb-study-layer[data-tone="light"] .bbs-ex-cn,
#bb-study-layer[data-tone="light"] .bbs-pos,
#bb-study-layer[data-tone="light"] .bbs-col-cn,
#bb-study-layer[data-tone="light"] .bbs-sum-item-exp { color: rgba(24, 27, 35, 0.72); }
#bb-study-layer[data-tone="light"] .bbs-col-row:hover .bbs-col-en { color: #0e1015; }
#bb-study-layer[data-tone="light"] .bbs-tap-word:hover { background: rgba(24, 27, 35, 0.08); }
#bb-study-layer[data-tone="light"] .bbs-syn-pop {
  background: #ffffff;
  border: 1px solid rgba(17, 19, 24, 0.06);
  box-shadow: 0 12px 32px rgba(18, 22, 35, 0.14);
  color: #1f232c;
}
#bb-study-layer[data-tone="light"] .bbs-syn-pop-word { color: #e67e45; }
#bb-study-layer[data-tone="light"] .bbs-syn-pop-star { color: rgba(24, 27, 35, 0.45) !important; }
#bb-study-layer[data-tone="light"] .bbs-syn-pop-star.on { color: #e67e45 !important; }
#bb-study-layer[data-tone="light"] .bbs-syn-pop-phon { color: rgba(24, 27, 35, 0.64); }
#bb-study-layer[data-tone="light"] .bbs-syn-pop-defs { color: #2f343f; }
#bb-study-layer[data-tone="light"] .bbs-syn-pop-extra { border-top-color: rgba(24, 27, 35, 0.08); color: rgba(24, 27, 35, 0.70); }
#bb-study-layer[data-tone="light"] .bbs-syn-pop-link { color: rgba(24, 27, 35, 0.56) !important; }
#bb-study-layer[data-tone="light"] .bbs-syn-pop-link:hover { color: #111318 !important; }
#bb-study-layer[data-tone="light"] .bbs-more-pop {
  background: rgba(255, 255, 255, 0.96);
  border-color: rgba(17, 19, 24, 0.08);
  box-shadow: 0 12px 32px rgba(18, 22, 35, 0.16);
}
#bb-study-layer[data-tone="light"] .bbs-more-item { color: #1c2028 !important; }
#bb-study-layer[data-tone="light"] .bbs-more-item:hover { background: rgba(17, 19, 24, 0.06) !important; color: #0e1015 !important; }
#bb-study-layer[data-tone="light"] .bbs-more-dot { color: #059669; }
#bb-study-layer[data-tone="light"] .bbs-k-tool-pill {
  background: rgba(255, 255, 255, 0.48) !important;
  color: rgba(24, 27, 35, 0.72) !important;
}
#bb-study-layer[data-tone="light"] .bbs-k-tool-pill:hover {
  background: rgba(255, 255, 255, 0.72) !important;
  color: #111318 !important;
}
#bb-study-layer[data-tone="light"] .bbs-gate-skip-btn {
  background: rgba(255, 255, 255, 0.54) !important;
  border-color: rgba(255, 255, 255, 0.44) !important;
  color: rgba(24, 27, 35, 0.78) !important;
}
#bb-study-layer[data-tone="light"] .bbs-gate-skip-btn:hover {
  background: rgba(255, 255, 255, 0.76) !important;
  color: #111318 !important;
}
#bb-study-layer[data-tone="light"] .bbs-gate-pill {
  background: rgba(255, 255, 255, 0.42) !important;
  border-color: rgba(255, 255, 255, 0.34) !important;
  color: #1c1f26 !important;
}
#bb-study-layer[data-tone="light"] .bbs-gate-pill:hover {
  background: rgba(255, 255, 255, 0.64) !important;
  border-color: rgba(255, 255, 255, 0.50) !important;
}
#bb-study-layer[data-tone="light"] .bbs-gate-pill-top { color: #e86c3a; }
#bb-study-layer[data-tone="light"] .bbs-gate-kbd {
  border-color: rgba(24, 27, 35, 0.14);
  background: rgba(24, 27, 35, 0.03);
  color: rgba(24, 27, 35, 0.44);
}
#bb-study-layer[data-tone="light"] .bbs-ex-audio,
#bb-study-layer[data-tone="light"] .bbs-hint-bulb-btn,
#bb-study-layer[data-tone="light"] .bbs-sp-pill,
#bb-study-layer[data-tone="light"] .bbs-continue-pill,
#bb-study-layer[data-tone="light"] .bbs-note-save {
  background: rgba(255, 255, 255, 0.44) !important;
  color: #1c1f26 !important;
}
#bb-study-layer[data-tone="light"] .bbs-ex-audio:hover,
#bb-study-layer[data-tone="light"] .bbs-hint-bulb-btn:hover,
#bb-study-layer[data-tone="light"] .bbs-sp-pill:hover,
#bb-study-layer[data-tone="light"] .bbs-continue-pill:hover {
  background: rgba(255, 255, 255, 0.64) !important;
  color: #111318 !important;
}
#bb-study-layer[data-tone="light"] .bbs-k-tab { color: rgba(24, 27, 35, 0.54) !important; }
#bb-study-layer[data-tone="light"] .bbs-k-tab:hover { color: #111318 !important; }
#bb-study-layer[data-tone="light"] .bbs-k-tab.active {
  background: rgba(255, 255, 255, 0.58) !important;
  color: #111318 !important;
}
#bb-study-layer[data-tone="light"] .bbs-k-body::-webkit-scrollbar-thumb,
#bb-study-layer[data-tone="light"] .bbs-sum-flush-list::-webkit-scrollbar-thumb {
  background: rgba(24, 27, 35, 0.14);
}
#bb-study-layer[data-tone="light"] .bbs-syn-word { color: rgba(24, 27, 35, 0.86); }
#bb-study-layer[data-tone="light"] .bbs-syn-word:hover { background: rgba(24, 27, 35, 0.08); color: #111318; }
#bb-study-layer[data-tone="light"] .bbs-syn-word.selected { background: rgba(79, 98, 168, 0.20); color: #111318; }
#bb-study-layer[data-tone="light"] .bbs-syn-word.self { color: rgba(24, 27, 35, 0.40); }
#bb-study-layer[data-tone="light"] .bbs-syn-sep { color: rgba(24, 27, 35, 0.28); }
#bb-study-layer[data-tone="light"] .bbs-choice {
  background: rgba(255, 255, 255, 0.40) !important;
  color: #181b22 !important;
}
#bb-study-layer[data-tone="light"] .bbs-choice:hover:not(.locked) { background: rgba(255, 255, 255, 0.58) !important; }
#bb-study-layer[data-tone="light"] .bbs-choice-head { color: rgba(24, 27, 35, 0.54); }
#bb-study-layer[data-tone="light"] .bbs-choice-body { color: rgba(24, 27, 35, 0.88); }
#bb-study-layer[data-tone="light"] .bbs-choice-num { color: rgba(24, 27, 35, 0.36); }
#bb-study-layer[data-tone="light"] .bbs-choice.correct {
  background: rgba(16, 152, 108, 0.88) !important;
  box-shadow: inset 0 0 0 1px rgba(10, 118, 82, 0.35);
}
#bb-study-layer[data-tone="light"] .bbs-choice.correct .bbs-choice-head { color: #ffffff; }
#bb-study-layer[data-tone="light"] .bbs-choice.correct .bbs-choice-body { color: rgba(255, 255, 255, 0.92); }
#bb-study-layer[data-tone="light"] .bbs-choice.wrong {
  background: rgba(214, 58, 72, 0.88) !important;
  box-shadow: inset 0 0 0 1px rgba(168, 32, 46, 0.35);
}
#bb-study-layer[data-tone="light"] .bbs-choice.wrong .bbs-choice-head { color: #ffffff; }
#bb-study-layer[data-tone="light"] .bbs-choice.wrong .bbs-choice-body { color: rgba(255, 255, 255, 0.92); }
#bb-study-layer[data-tone="light"] .bbs-choice.dimmed { background: rgba(255, 255, 255, 0.26) !important; }
#bb-study-layer[data-tone="light"] .bbs-choice.dimmed .bbs-choice-head,
#bb-study-layer[data-tone="light"] .bbs-choice.dimmed .bbs-choice-body { color: rgba(24, 27, 35, 0.40); }
#bb-study-layer[data-tone="light"] .bbs-choice-note-pill {
  background: rgba(255, 255, 255, 0.24) !important;
  color: #ffffff !important;
}
#bb-study-layer[data-tone="light"] .bbs-choice-note-pill:hover {
  background: rgba(255, 255, 255, 0.34) !important;
}
#bb-study-layer[data-tone="light"] .bbs-choice-note-pill .bbs-kbd {
  background: rgba(255, 255, 255, 0.22);
  color: #ffffff;
}
#bb-study-layer[data-tone="light"] .bbs-act { color: #181b22 !important; }
#bb-study-layer[data-tone="light"] .bbs-act:active { background: rgba(24, 27, 35, 0.07) !important; }
#bb-study-layer[data-tone="light"] .bbs-gate-title { color: #1a1d24; font-weight: 600; }
#bb-study-layer[data-tone="light"] .bbs-sum-item-word { color: #111318; font-weight: 500; }
#bb-study-layer[data-tone="light"] .bbs-sp-bare-input::placeholder { color: rgba(24, 27, 35, 0.20); }
#bb-study-layer[data-tone="light"] .bbs-sp-fb-line { color: #b45309; }
#bb-study-layer[data-tone="light"] .bbs-sp-dot { background: rgba(24, 27, 35, 0.16); }
#bb-study-layer[data-tone="light"] .bbs-spell-input,
#bb-study-layer[data-tone="light"] .bbs-note-editor {
  background: rgba(255, 255, 255, 0.48);
  color: #181b22;
  border-color: rgba(24, 27, 35, 0.22);
}
#bb-study-layer[data-tone="light"] .bbs-sum-item:hover { background: rgba(17, 19, 24, 0.055); }
#bb-study-layer[data-tone="light"] .bbs-sum-item-exp { color: rgba(17, 19, 24, 0.72); }
#bb-study-layer[data-tone="light"] .bbs-sum-ivl { color: rgba(17, 19, 24, 0.60); }
#bb-study-layer[data-tone="light"] .bbs-sum-ivl.done { color: #0d8a74; }
#bb-study-layer[data-tone="light"] .bbs-sum-continue { color: #111318 !important; }
#bb-study-layer[data-tone="light"] .bbs-sum-continue:hover { background: rgba(17, 19, 24, 0.06) !important; }
</style>
"""


def render_study_overlay_html(wp_url: str) -> str:
    return f"""
<div id="bb-study-layer" class="hidden">
  <img id="bbs-bg-img" src="{wp_url}" alt="" crossorigin="anonymous" draggable="false">
  <canvas id="bbs-bg-canvas" width="192" height="120" aria-hidden="true"></canvas>
  <div id="bbs-bg-scrim"></div>
  <div id="bbs-stage" class="bbs-stage"></div>
  <div id="bbs-syn-pop" class="bbs-syn-pop hidden"></div>
</div>
"""


def render_study_overlay_js() -> str:
    return r"""
<script>
(function() {
  const SCALLOP_SEAL_SVG = `
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none">
      <path d="M12 1.8l2.1 1.4 2.5-.3 1.2 2.2 2.3 1.1-.1 2.5 1.5 2-1.2 2.2.4 2.5-2.1 1.3-.9 2.3-2.5.1-1.9 1.6-2.3-1.1-2.3 1.1-1.9-1.6-2.5-.1-.9-2.3-2.1-1.3.4-2.5-1.2-2.2 1.5-2-.1-2.5 2.3-1.1 1.2-2.2 2.5.3L12 1.8z" fill="#10b981"/>
      <path d="M8.5 12.3l2.3 2.3 4.8-5.1" stroke="#ffffff" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>`;

  const GOLD_SEAL_SVG = `
    <svg width="46" height="46" viewBox="0 0 48 48" fill="none">
      <defs>
        <linearGradient id="bbsGoldSealGrad" x1="10" y1="6" x2="38" y2="42" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stop-color="#ffe169"/>
          <stop offset="52%" stop-color="#f8b62c"/>
          <stop offset="100%" stop-color="#ef9918"/>
        </linearGradient>
      </defs>
      <path d="M24 3.4c2.1 0 3.7 1.9 5.7 2.4 2 .5 4.4-.2 6.1 1 1.7 1.3 1.9 3.8 3.2 5.4 1.3 1.6 3.7 2.4 4.3 4.4.6 2-.6 4.2-.6 6.3 0 2.1 1.2 4.3.6 6.3-.6 2-3 2.8-4.3 4.4-1.3 1.6-1.5 4.1-3.2 5.4-1.7 1.2-4.1.5-6.1 1-2 .5-3.6 2.4-5.7 2.4s-3.7-1.9-5.7-2.4c-2-.5-4.4.2-6.1-1-1.7-1.3-1.9-3.8-3.2-5.4-1.3-1.6-3.7-2.4-4.3-4.4-.6-2 .6-4.2.6-6.3 0-2.1-1.2-4.3-.6-6.3.6-2 3-2.8 4.3-4.4 1.3-1.6 1.5-4.1 3.2-5.4 1.7-1.2 4.1-.5 6.1-1 2-.5 3.6-2.4 5.7-2.4Z" fill="url(#bbsGoldSealGrad)"/>
      <circle cx="24" cy="24" r="14.5" fill="rgba(255,255,255,0.14)"/>
      <path d="M17.4 24.4l4.5 4.5 9.1-9.6" stroke="#ffffff" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>`;

  const NOTE_PEN_SVG = `
    <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">
      <path d="M12 20h9"/>
      <path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4Z"/>
    </svg>`;

  const AUDIO_WAVE_SVG = `
    <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="opacity:.82;flex-shrink:0;">
      <path d="M6 10v4"/>
      <path d="M10.5 8.5a5 5 0 0 1 0 7"/>
      <path d="M14.5 5.5a9.5 9.5 0 0 1 0 13"/>
    </svg>`;

  const BULB_SVG = `
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
      <path d="M9 18h6"/>
      <path d="M10 22h4"/>
      <path d="M15.09 14c.18-.98.65-1.74 1.41-2.5A4.65 4.65 0 0 0 18 8 6 6 0 0 0 6 8c0 1 .23 2.23 1.5 3.5A4.61 4.61 0 0 1 8.91 14"/>
    </svg>`;

  const EYE_OPEN_SVG = `
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">
      <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/>
      <circle cx="12" cy="12" r="3"/>
    </svg>`;

  const EYE_OFF_SVG = `
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">
      <path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94"/>
      <path d="M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19"/>
      <line x1="1" y1="1" x2="23" y2="23"/>
    </svg>`;

  const EX_SUBTITLE_SVG = `
    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="opacity:.82;flex-shrink:0;">
      <rect x="2.5" y="4.5" width="19" height="15" rx="3"/>
      <line x1="7" y1="12" x2="12" y2="12"/>
      <line x1="15" y1="12" x2="17" y2="12"/>
      <line x1="7" y1="15.5" x2="9.5" y2="15.5"/>
      <line x1="12.5" y1="15.5" x2="17" y2="15.5"/>
    </svg>`;

  const UNDO_SVG = `
    <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">
      <path d="M9 14L4 9l5-5"/>
      <path d="M4 9h10.5a5.5 5.5 0 0 1 0 11H11"/>
    </svg>`;

  const DICT_BOOK_SVG = `
    <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">
      <rect x="3" y="4" width="18" height="16" rx="2.5"/>
      <line x1="8" y1="9" x2="16" y2="9"/>
      <line x1="8" y1="13" x2="13" y2="13"/>
    </svg>`;

  const MORE_DOTS_SVG = `
    <svg width="15" height="15" viewBox="0 0 24 24" fill="currentColor">
      <circle cx="5.5" cy="12" r="1.7"/>
      <circle cx="12" cy="12" r="1.7"/>
      <circle cx="18.5" cy="12" r="1.7"/>
    </svg>`;

  function esc(s) {
    return String(s || '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }
  function fmtBold(s) {
    return esc(s).replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
  }
  function fmtClickableEn(raw, allowBold) {
    const str = String(raw || '');
    const wrapWords = (seg) => esc(seg).replace(/[A-Za-z]+(?:['’-][A-Za-z]+)*/g, (m) => {
      const clean = m.replace(/’/g, "'");
      return `<span class="bbs-tap-word" data-w="${esc(clean)}" onclick="window._bbStudy.openWordPop(event, this.dataset.w, this)">${m}</span>`;
    });
    if (!allowBold) return wrapWords(str);
    const parts = str.split(/(\*\*[^*]+\*\*)/g);
    return parts.map(part => {
      if (part.startsWith('**') && part.endsWith('**') && part.length > 4) {
        return `<strong>${wrapWords(part.slice(2, -2))}</strong>`;
      }
      return wrapWords(part);
    }).join('');
  }
  function fmtSyl(s) {
    return esc(s || '').replace(/·/g, '<span class="syl-dot">·</span>');
  }
  function normalizeAlpha(s) {
    return String(s || '').replace(/[^a-zA-Z]/g, '').toLowerCase();
  }
  function matchesSpelling(input, targetWord) {
    const u = normalizeAlpha(input);
    if (!u) return false;
    const raw = String(targetWord || '');
    if (u === normalizeAlpha(raw)) return true;
    const parts = raw.split(/[=\/]/).map(p => normalizeAlpha(p)).filter(Boolean);
    return parts.some(p => p === u);
  }
  function shuffle(arr) {
    const a = arr.slice();
    for (let i = a.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [a[i], a[j]] = [a[j], a[i]];
    }
    return a;
  }

  let session = null;
  let pendingSynWord = '';
  let rightQuizTimer = null;
  let closeLayerTimer = null;
  let closeEndHandler = null;
  let openRaf1 = 0;
  let openRaf2 = 0;
  let audioDeferTimer = null;
  let spellEnterTimer = null;
  let spellFinishTimer = null;
  let bakedBackdropSrc = '';

  function markScreenEnter() {
    if (!session) return;
    const now = Date.now();
    session._screenEnteredAt = now;
    session._phaseEnteredAt = now;
  }
  function markPhaseEnter() {
    if (!session) return;
    session._phaseEnteredAt = Date.now();
  }
  function isScreenCooling(ms) {
    if (!session) return false;
    return (Date.now() - (session._screenEnteredAt || 0)) < ms;
  }
  function isPhaseCooling(ms) {
    if (!session) return false;
    const last = Math.max(session._screenEnteredAt || 0, session._phaseEnteredAt || 0);
    return (Date.now() - last) < ms;
  }

  function cancelPendingOpenClose() {
    clearTimeout(closeLayerTimer);
    closeLayerTimer = null;
    if (openRaf1) { cancelAnimationFrame(openRaf1); openRaf1 = 0; }
    if (openRaf2) { cancelAnimationFrame(openRaf2); openRaf2 = 0; }
    if (closeEndHandler) {
      const layer = document.getElementById('bb-study-layer');
      if (layer) layer.removeEventListener('transitionend', closeEndHandler);
      closeEndHandler = null;
    }
  }

  function openStudyLayer() {
    cancelPendingOpenClose();
    const layer = document.getElementById('bb-study-layer');
    const home = document.getElementById('bubei-home');
    if (!layer) return;
    const alreadyOpen = !layer.classList.contains('hidden') && layer.classList.contains('open');
    if (alreadyOpen) {
      if (home) home.classList.add('bb-study-pushed');
      return;
    }
    layer.classList.remove('hidden');
    layer.classList.remove('open');
    openRaf1 = requestAnimationFrame(() => {
      openRaf1 = 0;
      openRaf2 = requestAnimationFrame(() => {
        openRaf2 = 0;
        layer.classList.add('open');
        if (home) home.classList.add('bb-study-pushed');
      });
    });
  }

  function hideSynPop() {
    const pop = document.getElementById('bbs-syn-pop');
    if (pop) pop.classList.add('hidden');
    document.querySelectorAll('.bbs-syn-word.selected').forEach(el => el.classList.remove('selected'));
    document.querySelectorAll('.bbs-tap-word.active').forEach(el => el.classList.remove('active'));
    pendingSynWord = '';
  }

  let synPopJustDismissed = false;
  document.addEventListener('mousedown', function(e) {
    const more = document.getElementById('bbs-more-pop');
    if (more && !more.classList.contains('hidden') && !more.contains(e.target) && !e.target.closest('.bbs-more-wrap')) {
      more.classList.add('hidden');
    }
    const pop = document.getElementById('bbs-syn-pop');
    if (!pop || pop.classList.contains('hidden')) return;
    if (!pop.contains(e.target) && !e.target.closest('.bbs-syn-word') && !e.target.closest('.bbs-tap-word')) {
      synPopJustDismissed = true;
      hideSynPop();
      setTimeout(() => { synPopJustDismissed = false; }, 300);
    }
  });

  // ---- Ultra-Low-Latency (<3ms) Pre-Decoded Web Audio API Engine + Leading-Silence Auto-Trim ----
  const FastAudio = (function() {
    let ctx = null;
    let curSrc = null;
    let seqTimer = null;
    let playToken = 0;
    let pyFallbackActive = false;
    const bufCache = new Map(); // url -> { buffer, trimStart, playDur }
    const inFlight = new Map(); // url -> Promise<entry|null>
    const urlByKey = new Map(); // normalized text -> local /_addons/.../audio_cache/<sha1>.mp3

    function normKey(s) {
      return String(s || '').replace(/\*\*/g, '').replace(/\s+/g, ' ').trim().toLowerCase();
    }

    function ensureCtx() {
      if (ctx) {
        if (ctx.state === 'suspended') {
          try { ctx.resume(); } catch (_) {}
        }
        return ctx;
      }
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;
      try {
        ctx = new AC({ latencyHint: 'interactive' });
        if (ctx.state === 'suspended') {
          try { ctx.resume(); } catch (_) {}
        }
      } catch (_) {
        ctx = null;
      }
      return ctx;
    }

    // Warm AudioContext on first user interaction so click-to-sound is strictly synchronous (<3ms)
    const warmOnce = () => { ensureCtx(); };
    document.addEventListener('pointerdown', warmOnce, { passive: true });
    document.addEventListener('keydown', warmOnce, { passive: true });

    function analyzeBuffer(buffer) {
      try {
        const ch = buffer.getChannelData(0);
        const sr = buffer.sampleRate || 22050;
        const n = ch.length;
        let first = 0;
        for (let i = 0; i < n; i++) {
          if (Math.abs(ch[i]) > 0.010) { first = i; break; }
        }
        let last = n - 1;
        for (let i = n - 1; i > first; i--) {
          if (Math.abs(ch[i]) > 0.009) { last = i; break; }
        }
        const rawLead = first / sr;
        const maxTrim = Math.min(0.75, buffer.duration * 0.45);
        // Back off 10ms before first audible sample so sharp consonants (s/t/p) never clip!
        const trimStart = Math.max(0, Math.min(maxTrim, rawLead - 0.010));
        // Keep generous 140ms tail cushion so final consonants never cut short!
        const trimEnd = Math.min(buffer.duration, (last / sr) + 0.14);
        const playDur = Math.max(0.08, trimEnd - trimStart);
        return { buffer, trimStart, playDur };
      } catch (_) {
        return { buffer, trimStart: 0, playDur: buffer.duration };
      }
    }

    function preloadUrl(url) {
      if (!url) return Promise.resolve(null);
      if (bufCache.has(url)) return Promise.resolve(bufCache.get(url));
      if (inFlight.has(url)) return inFlight.get(url);
      const ac = ensureCtx();
      if (!ac || typeof fetch !== 'function') return Promise.resolve(null);
      const p = fetch(url)
        .then(r => (r.ok ? r.arrayBuffer() : null))
        .then(ab => (ab ? ac.decodeAudioData(ab.slice(0)) : null))
        .then(buf => {
          inFlight.delete(url);
          if (!buf) return null;
          const entry = analyzeBuffer(buf);
          if (bufCache.size >= 140) {
            const oldest = bufCache.keys().next().value;
            if (oldest) bufCache.delete(oldest);
          }
          bufCache.set(url, entry);
          return entry;
        })
        .catch(() => {
          inFlight.delete(url);
          return null;
        });
      inFlight.set(url, p);
      return p;
    }

    function register(text, url) {
      const k = normKey(text);
      if (k && url) urlByKey.set(k, url);
    }

    function preloadCard(card) {
      if (!card) return;
      if (card.word_audio_url) {
        register(card.speak || card.word, card.word_audio_url);
        preloadUrl(card.word_audio_url);
      }
      if (card.ex_audio_url && card.example_en) {
        register(card.example_en, card.ex_audio_url);
        preloadUrl(card.ex_audio_url);
      }
    }

    function stop() {
      playToken += 1;
      clearTimeout(seqTimer);
      seqTimer = null;
      if (curSrc) {
        try { curSrc.onended = null; curSrc.stop(); } catch (_) {}
        curSrc = null;
      }
      if (pyFallbackActive) {
        pyFallbackActive = false;
        pycmd('bubei:stop_audio');
      }
    }

    function startDecoded(entry, myToken, onDone) {
      if (myToken !== playToken) return false;
      const ac = ensureCtx();
      // CRITICAL: Never silently start Web Audio while AudioContext is suspended (causes muted 4-choice quiz!).
      // Fall through immediately to native pre-trimmed AVAudioPlayer instead!
      if (!ac || ac.state !== 'running' || !entry || !entry.buffer) return false;
      try {
        const src = ac.createBufferSource();
        src.buffer = entry.buffer;
        src.connect(ac.destination);
        curSrc = src;
        if (onDone) {
          src.onended = () => {
            if (curSrc === src) curSrc = null;
            if (myToken === playToken) onDone();
          };
        } else {
          src.onended = () => {
            if (curSrc === src) curSrc = null;
          };
        }
        src.start(0, entry.trimStart, entry.playDur);
        return true;
      } catch (_) {
        return false;
      }
    }

    function playOne(text, explicitUrl) {
      const clean = String(text || '').replace(/\*\*/g, '').trim();
      if (!clean && !explicitUrl) return;
      stop();
      const myToken = playToken;
      const url = explicitUrl || urlByKey.get(normKey(clean)) || '';

      if (url && bufCache.has(url)) {
        if (startDecoded(bufCache.get(url), myToken, null)) return;
      }
      // Don't block waiting for async fetch+decode on first play: warm Web Audio in background
      // and fire native pre-trimmed AVAudioPlayer immediately (<3ms)!
      if (url && ensureCtx() && typeof fetch === 'function') {
        preloadUrl(url);
      }
      pyFallbackActive = true;
      pycmd('bubei:speak:' + encodeURIComponent(clean));
    }

    function playSeq(items) {
      const valid = (items || []).filter(x => x && (x.text || x.url));
      if (!valid.length) return;
      if (valid.length === 1) {
        playOne(valid[0].text, valid[0].url);
        return;
      }
      stop();
      const myToken = playToken;

      // Pre-warm all items in sequence in parallel
      const resolved = valid.map(it => {
        const clean = String(it.text || '').replace(/\*\*/g, '').trim();
        const url = it.url || urlByKey.get(normKey(clean)) || '';
        if (url) preloadUrl(url);
        return { text: clean, url };
      });

      const canWebAudio = !!ensureCtx() && typeof fetch === 'function';
      if (!canWebAudio || resolved.some(r => !r.url) || !bufCache.has(resolved[0].url)) {
        pyFallbackActive = true;
        pycmd('bubei:speak_seq:' + encodeURIComponent(JSON.stringify(resolved.map(r => r.text).filter(Boolean))));
        return;
      }

      function step(i) {
        if (myToken !== playToken || i >= resolved.length) return;
        const r = resolved[i];
        const nextCb = (i + 1 < resolved.length)
          ? () => {
              seqTimer = setTimeout(() => step(i + 1), 90);
            }
          : null;
        if (bufCache.has(r.url)) {
          if (startDecoded(bufCache.get(r.url), myToken, nextCb)) return;
        }
        pyFallbackActive = true;
        pycmd('bubei:speak_seq:' + encodeURIComponent(JSON.stringify(resolved.slice(i).map(x => x.text).filter(Boolean))));
      }
      step(0);
    }

    return { register, preloadUrl, preloadCard, playOne, playSeq, stop };
  })();

  window._bbFastAudio = FastAudio;

  function speak(txt, url) {
    FastAudio.playOne(txt, url);
  }

  function stopAudio() {
    FastAudio.stop();
  }

  function preloadUpcomingCards() {
    if (!session || !session.queue) return;
    const lim = Math.min(8, session.queue.length);
    for (let i = 0; i < lim; i++) {
      FastAudio.preloadCard(session.queue[i].card);
    }
  }
  function preloadSpellingCards() {
    if (!session || !session.spelling || !session.spelling.items) return;
    const lim = Math.min(24, session.spelling.items.length);
    for (let i = 0; i < lim; i++) {
      FastAudio.preloadCard(session.spelling.items[i].card);
    }
  }

  // Detail page audio sequence: re-speaks English word, then auto-plays example sentence (if enabled in Settings)!
  function playDetailAudio(card) {
    if (!session || !card) return;
    const seq = [];
    if (session.prefs.auto_audio) {
      const w = card.speak || card.word;
      if (w) seq.push({ text: w, url: card.word_audio_url || '' });
    }
    if (session.prefs.auto_example_audio && card.example_en) {
      seq.push({ text: card.example_en, url: card.ex_audio_url || '' });
    }
    if (seq.length) {
      FastAudio.playSeq(seq);
    }
  }

  // Persist exact in-progress queue & completed list so exiting & re-entering NEVER restarts passed words!
  function persistRoundProgress() {
    if (!session || !session.did) return;
    if (!session.queue.length) {
      pycmd('bubei:clear_round_state:' + session.did + ':' + session.mode);
      return;
    }
    const snap = {
      did: session.did,
      mode: session.mode,
      doneCount: session.doneCount,
      totalCount: session.totalCount,
      queue: session.queue.map(it => ({
        cid: it.card.cid,
        streak: it.streak || 0,
        reviewStage: it.reviewStage || 'initial',
        hadFuzzy: !!it.hadFuzzy,
        hadMistake: !!it.hadMistake,
        nextLabel: it.nextLabel || '',
      })),
      completed: session.completed.map(it => ({
        cid: it.card.cid,
        streak: it.streak || 3,
        reviewStage: it.reviewStage || 'initial',
        hadFuzzy: !!it.hadFuzzy,
        hadMistake: !!it.hadMistake,
        finalEase: it.finalEase || 3,
        nextLabel: it.nextLabel || '',
      })),
    };
    pycmd('bubei:save_round_state:' + encodeURIComponent(JSON.stringify(snap)));
  }

  // Score candidate distractors by visual/prefix/suffix/POS similarity (like 不背单词's spectator -> spectacle!)
  function distractorScore(targetWord, targetPos, cand) {
    const a = (targetWord || '').split(/[=\/]/)[0].trim().toLowerCase();
    const b = (cand.word || '').split(/[=\/]/)[0].trim().toLowerCase();
    let score = Math.random() * 2.4;
    if (targetPos && cand.pos && targetPos === cand.pos) score += 4.0;
    if (a.length >= 3 && b.length >= 3 && a.slice(0, 3) === b.slice(0, 3)) score += 7.0;
    else if (a.length >= 2 && b.length >= 2 && a.slice(0, 2) === b.slice(0, 2)) score += 4.5;
    else if (a[0] && b[0] && a[0] === b[0]) score += 1.8;
    if (a.length >= 3 && b.length >= 3 && a.slice(-3) === b.slice(-3)) score += 4.5;
    else if (a.length >= 2 && b.length >= 2 && a.slice(-2) === b.slice(-2)) score += 2.2;
    if (Math.abs(a.length - b.length) <= 2) score += 1.6;
    return score;
  }

  function buildChoices(card) {
    const targetWord = (card.word || '').trim();
    const targetKey = targetWord.toLowerCase();
    const firstDef = (card.defs && card.defs.length)
      ? card.defs[0]
      : { pos: card.pos || '', text: card.meaning || '' };
    const correctOpt = {
      isCorrect: true,
      word: targetWord,
      pos: firstDef.pos || card.pos || '',
      meaning: firstDef.text || card.meaning || '',
    };

    const pool = (session.distractors || []).filter(d => {
      if (!d || !d.word || !d.meaning) return false;
      const dk = d.word.trim().toLowerCase();
      if (dk === targetKey) return false;
      if (d.meaning.trim() === correctOpt.meaning.trim()) return false;
      return true;
    });

    const ranked = pool
      .map(cand => ({ cand, sc: distractorScore(targetWord, correctOpt.pos, cand) }))
      .sort((x, y) => y.sc - x.sc);

    const picked = [];
    const usedMeanings = new Set([correctOpt.meaning.trim()]);
    for (const { cand } of ranked) {
      const m = (cand.meaning || '').trim();
      if (!m || usedMeanings.has(m)) continue;
      usedMeanings.add(m);
      picked.push({
        isCorrect: false,
        word: cand.word,
        pos: cand.pos || '',
        meaning: m,
      });
      if (picked.length >= 3) break;
    }
    return shuffle([correctOpt].concat(picked));
  }

  function currentItem() {
    if (!session || !session.queue.length) return null;
    return session.queue[0];
  }

  function requeueItem(item, minOffset, maxOffset) {
    if (!session) return;
    const q = session.queue;
    if (q[0] === item) q.shift();
    if (!q.length) {
      q.push(item);
      return;
    }
    const offset = Math.min(q.length, minOffset + Math.floor(Math.random() * (maxOffset - minOffset + 1)));
    q.splice(Math.max(1, offset), 0, item);
  }

  function commitGraduatedItem(item, finalEase) {
    if (session.queue[0] === item) session.queue.shift();
    const elapsed = Math.max(1500, Date.now() - (session.cardStartTs || Date.now()));
    item.finalEase = finalEase;
    item.pendingCommit = false;
    if (!session.completed.some(x => x.card.cid === item.card.cid)) {
      session.completed.push(item);
    }
    pycmd('bubei:commit_round_card:' + encodeURIComponent(JSON.stringify({
      cid: item.card.cid,
      ease: finalEase,
      elapsed_ms: elapsed,
    })));
  }

  function isQuizRevealPhase(p) {
    return p === 'quiz_right' || p === 'quiz_wrong' || p === 'quiz_giveup';
  }

  // Finalizes the current item after its decision (used both on 下一词 AND if user exits early from Detail/QuizReveal!)
  function finalizeDetailOrWrongItem(it) {
    if (!session || !it) return;
    if (session.phase === 'quiz_wrong' || session.phase === 'quiz_giveup') {
      // User already failed/gave up this 4-choice and exited -> re-queue later so it won't immediately repeat at #1!
      if (session.mode === 'learn') {
        it.streak = 0;
        requeueItem(it, 2, 3);
      } else {
        it.reviewStage = 'quiz';
        requeueItem(it, 2, 3);
      }
      persistRoundProgress();
      return;
    }

    if (session.mode === 'learn') {
      if (it.pendingCommit && it.streak >= 3) {
        const ease = it.hadMistake ? 2 : 3;
        commitGraduatedItem(it, ease);
      } else {
        const minOff = it.streak === 0 ? 2 : (it.streak === 1 ? 3 : 4);
        const maxOff = it.streak === 0 ? 3 : (it.streak === 1 ? 5 : 6);
        requeueItem(it, minOff, maxOff);
      }
      persistRoundProgress();
      return;
    }

    // Review Mode exact empirically verified return routing:
    const act = session.revealAction;
    if (it.pendingCommit) {
      const ease = it.hadMistake ? 1 : (it.hadFuzzy ? 2 : 3);
      commitGraduatedItem(it, ease);
    } else if (it.reviewStage === 'initial') {
      if (act === 'fuzzy') {
        it.reviewStage = 'quiz';
        requeueItem(it, 2, 4);
      } else {
        it.reviewStage = 'forgot_recall';
        requeueItem(it, 2, 4);
      }
    } else if (it.reviewStage === 'forgot_recall') {
      if (act === 'know') {
        it.reviewStage = 'quiz';
        requeueItem(it, 2, 4);
      } else {
        it.reviewStage = 'forgot_recall';
        requeueItem(it, 2, 3);
      }
    } else if (it.reviewStage === 'quiz') {
      if (act === 'quiz_ok') {
        it.reviewStage = 'cn_to_en';
        requeueItem(it, 2, 4);
      } else {
        it.reviewStage = 'quiz';
        requeueItem(it, 2, 3);
      }
    } else if (it.reviewStage === 'cn_to_en') {
      if (act === 'fuzzy') {
        it.reviewStage = 'cn_to_en';
        requeueItem(it, 2, 4);
      } else {
        it.reviewStage = 'quiz';
        requeueItem(it, 2, 3);
      }
    }
    persistRoundProgress();
  }

  function applyQuizRevealInPlace(wrongIdx) {
    if (!session || !session.choices) return;
    session.choices.forEach((opt, idx) => {
      const el = document.getElementById('bbs-choice-' + idx);
      if (!el) return;
      el.classList.remove('stagger-in');
      el.style.animationDelay = '';
      el.classList.add('locked');

      const numEl = el.querySelector('.bbs-choice-num');
      if (numEl) numEl.remove();

      const isWrongCard = (wrongIdx >= 0 && idx === wrongIdx && !opt.isCorrect);
      if (opt.isCorrect || isWrongCard) {
        el.classList.add(opt.isCorrect ? 'correct' : 'wrong', 'clickable-word');
        if (isWrongCard) el.classList.add('shake');

        let headEl = el.querySelector('.bbs-choice-head');
        if (!headEl) {
          headEl = document.createElement('div');
          headEl.className = 'bbs-choice-head';
          el.prepend(headEl);
        }
        headEl.textContent = opt.word || '';

        const bodyEl = el.querySelector('.bbs-choice-body');
        if (bodyEl) {
          bodyEl.textContent = (opt.pos ? opt.pos + ' ' : '') + (opt.meaning || '');
        }

        if (opt.isCorrect && !el.querySelector('.bbs-choice-note-pill')) {
          const pill = document.createElement('button');
          pill.className = 'bbs-choice-note-pill';
          pill.title = '记下易混词笔记 (N)';
          pill.innerHTML = NOTE_PEN_SVG + '<span class="bbs-kbd">N</span>';
          pill.onclick = function(ev) {
            ev.stopPropagation();
            window._bbStudy.openQuickNote();
          };
          el.appendChild(pill);
        }
      } else {
        el.classList.add('dimmed');
      }
    });
  }

  function updateQuizBottomBtnToContinue() {
    const btn = document.getElementById('bbs-quiz-bottom-btn');
    if (!btn) return;
    btn.classList.remove('coral');
    btn.classList.add('teal');
    btn.setAttribute('onclick', 'window._bbStudy.continueAfterQuizHold()');
    btn.onclick = function() { window._bbStudy.continueAfterQuizHold(); };
    const lbl = document.getElementById('bbs-quiz-bottom-lbl');
    if (lbl) {
      lbl.textContent = '继续';
    }
  }

  function pinQuizReveal() {
    if (!session || !isQuizRevealPhase(session.phase) || session.quizHold) return;
    session.quizHold = true;
    session._quizPinTs = Date.now();
    markPhaseEnter();
    clearTimeout(rightQuizTimer);
    updateQuizBottomBtnToContinue();
  }

  function enterDetailPhase(it, badgeAnim) {
    clearTimeout(rightQuizTimer);
    session.phase = 'detail';
    markPhaseEnter();
    session.quickNoteOpen = false;
    session._animMode = 'to_detail';
    session._badgePop = !!badgeAnim;
    renderStage();
    session._animMode = 'none';
    session._badgePop = false;
    playDetailAudio(it.card);
  }

  function startCurrentCard(deferPreload) {
    clearTimeout(rightQuizTimer);
    hideSynPop();
    const item = currentItem();
    if (!item) {
      enterPostRound();
      return;
    }
    session.screen = 'card';
    session.cardStartTs = Date.now();
    markPhaseEnter();
    session.editingNote = false;
    session.quickNoteOpen = false;
    session.inlineSpellOpen = false;
    session.showSyllables = false; // Default: clean un-dotted word! Click word to toggle syllables + speak!
    session.curTab = item.card.note ? 'note' : 'col';
    session.wrongQuizIdx = -1;
    session.rightQuizIdx = -1;
    session.quizHold = false;
    session._quizPinTs = 0;
    session.revealAction = '';
    session.ctxHintShown = false;
    session.dotTipMsg = '';
    item.pendingCommit = false;

    let shouldAutoAudio = !!session.prefs.auto_audio;

    if (session.mode === 'learn') {
      if (item.streak === 0) {
        session.phase = 'quiz';
        session.choices = buildChoices(item.card);
      } else if (item.streak === 1) {
        session.phase = 'learn_ctx';
        session.choices = [];
      } else {
        session.phase = 'learn_final';
        session.choices = [];
      }
    } else {
      if (item.reviewStage === 'quiz') {
        session.phase = 'quiz';
        session.choices = buildChoices(item.card);
      } else if (item.reviewStage === 'cn_to_en') {
        session.phase = 'cn_to_en';
        session.choices = [];
        shouldAutoAudio = false;
      } else {
        session.phase = 'recall';
        session.choices = [];
      }
    }

    session._animMode = 'card_in';
    renderStage();
    session._animMode = 'none';
    clearTimeout(audioDeferTimer);
    preloadUpcomingCards();
    if (deferPreload) {
      if (shouldAutoAudio) {
        audioDeferTimer = setTimeout(() => {
          if (session && currentItem() === item) {
            speak(item.card.speak || item.card.word, item.card.word_audio_url);
          }
        }, 40);
      } else {
        stopAudio();
      }
    } else {
      if (shouldAutoAudio) {
        speak(item.card.speak || item.card.word, item.card.word_audio_url);
      } else {
        stopAudio();
      }
    }
  }

  function enterPostRound() {
    clearTimeout(rightQuizTimer);
    hideSynPop();
    // Do NOT interrupt the last word's pronunciation when popping up the completion screen
    if (session && session.did) {
      pycmd('bubei:clear_round_state:' + session.did + ':' + session.mode);
    }
    session.endTs = Date.now();
    const isLearn = session.mode === 'learn';
    const allowGate = isLearn ? true : !!session.prefs.post_review_spelling;
    if (allowGate) {
      session.screen = 'gate';
      session.showSkipTip = (
        !isLearn &&
        session.prefs.spelling_skip_count >= 2 &&
        !session.prefs.spelling_nudge_shown
      );
      if (session.showSkipTip) {
        session.prefs.spelling_nudge_shown = true;
        pycmd('bubei:mark_spelling_nudge_shown');
      }
    } else {
      session.screen = 'summary';
    }
    markScreenEnter();
    session._animMode = 'screen';
    syncStudyToneFromImg();
    renderStage();
    session._animMode = 'none';
  }

  function renderThreeDots(item, tipMsg, popIdx) {
    const s = item.streak || 0;
    const dTop = s >= 3 ? (popIdx === 3 ? 'just-lit' : 'lit') : '';
    const dMid = s >= 2 ? (popIdx === 2 ? 'just-lit' : 'lit') : '';
    const dBot = s >= 1 ? (popIdx === 1 ? 'just-lit' : 'lit') : '';
    const tipHtml = tipMsg ? `
      <div id="bbs-dots-tip" class="bbs-dots-tip">
        <span>${esc(tipMsg)}</span>
        <button class="bbs-dots-tip-x" onclick="window._bbStudy.dismissDotsTip(event)" title="不再提示">×</button>
      </div>` : '';
    return `
      <span class="bbs-three-dots" title="连续答对 ${s}/3 次完成本词学习">
        ${tipHtml}
        <span class="bbs-dot ${dTop}"></span>
        <span class="bbs-dot ${dMid}"></span>
        <span class="bbs-dot ${dBot}"></span>
      </span>`;
  }

  function renderSealBadge(tipMsg, doPop) {
    const tipHtml = tipMsg ? `
      <div id="bbs-dots-tip" class="bbs-dots-tip">
        <span>${esc(tipMsg)}</span>
        <button class="bbs-dots-tip-x" onclick="window._bbStudy.dismissDotsTip(event)" title="不再提示">×</button>
      </div>` : '';
    return `<span class="bbs-seal-badge ${doPop ? 'pop' : ''}" title="已掌握本轮">${tipHtml}${SCALLOP_SEAL_SVG}</span>`;
  }

  function renderTopBar(progressText, card, opts) {
    opts = opts || {};
    const starOn = card && card.starred;
    let rightHtml = '<div></div>';
    if (opts.rightHtml !== undefined) {
      rightHtml = opts.rightHtml;
    } else if (card) {
      const hasPrev = !!(session && session.visitedHistory && session.visitedHistory.length > 0 && !session.revisitItem);
      const autoOn = !!(session && session.prefs && session.prefs.auto_audio !== false);
      const exOn = !!(session && session.prefs && session.prefs.auto_example_audio);
      rightHtml = `
        <div class="bbs-tools">
          <button id="bbs-undo-btn" class="bbs-tool-btn" style="${hasPrev ? '' : 'opacity:.38;'}" onclick="window._bbStudy.revisitPrevCard()" title="回顾上一词 (⌥ Space)">
            ${UNDO_SVG}<span class="bbs-kbd">⌥ Space</span>
          </button>
          <button id="bbs-star-btn" class="bbs-tool-btn ${starOn ? 'active' : ''}" onclick="window._bbStudy.toggleStar()" title="收藏到生词本 (C)">
            <span>${starOn ? '★' : '☆'}</span><span class="bbs-kbd">C</span>
          </button>
          <button id="bbs-spell-btn" class="bbs-tool-btn ${session.inlineSpellOpen ? 'spell-on' : ''}" onclick="window._bbStudy.toggleInlineSpell()" title="拼写测试 (F)">
            <span style="font-size:12px;text-decoration:underline;text-underline-offset:3px;">abc</span><span class="bbs-kbd">F</span>
          </button>
          <button class="bbs-tool-btn" onclick="window._bbStudy.markMastered()" title="标熟，后续不再出现 (Del)">
            <span>熟</span><span class="bbs-kbd">Del</span>
          </button>
          <div class="bbs-more-wrap">
            <button id="bbs-more-btn" class="bbs-tool-btn" onclick="window._bbStudy.toggleMoreMenu(event)" title="更多设置">
              ${MORE_DOTS_SVG}
            </button>
            <div id="bbs-more-pop" class="bbs-more-pop hidden" onclick="event.stopPropagation()">
              <button class="bbs-more-item" onclick="window._bbStudy.quickTogglePref('auto_audio')">
                <span>自动发音</span><span class="bbs-more-dot">${autoOn ? '开' : '关'}</span>
              </button>
              <button class="bbs-more-item" onclick="window._bbStudy.quickTogglePref('auto_example_audio')">
                <span>例句自动发音</span><span class="bbs-more-dot">${exOn ? '开' : '关'}</span>
              </button>
              <button class="bbs-more-item" onclick="window._bbStudy.openCurrentWordDict()">
                <span>柯林斯详解 (D)</span><span style="opacity:.5;">›</span>
              </button>
              <button class="bbs-more-item" onclick="window._bbStudy.goPrefsFromTip()">
                <span>学习偏好与壁纸</span><span style="opacity:.5;">›</span>
              </button>
            </div>
          </div>
        </div>`;
    }

    const centerHtml = opts.centerHtml ? `<div class="bbs-top-center">${opts.centerHtml}</div>` : '';
    const backAction = opts.backAction || 'window._bbStudy.exitToHome()';
    const leftHtml = opts.hideBack ? '<div></div>' : `
        <button class="bbs-back-btn" onclick="${backAction}" title="返回首页（自动保存当前进度）">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">
            <polyline points="15 18 9 12 15 6"/>
          </svg>
          <span class="bbs-progress-txt">${esc(progressText)}</span>
        </button>`;

    return `
      <div class="bbs-top">
        ${leftHtml}
        ${centerHtml}
        ${rightHtml}
      </div>`;
  }

  function renderWordHeader(item, isDetail) {
    const c = item.card;
    const accentHtml = (session.prefs.accent === 'us' ? '美' : '英') + AUDIO_WAVE_SVG;
    // Default: un-dotted word! Click word once to reveal syllable dots + speak; click again to hide + speak!
    const wordHtml = session.showSyllables ? fmtSyl(c.syllables || c.word) : esc(c.word);

    let badgeHtml = '';
    if (session.mode === 'learn') {
      const tip = (isDetail && !session.prefs.learn_dots_tip_dismissed && session.dotTipMsg) ? session.dotTipMsg : '';
      if (isDetail && item.streak >= 3 && item.pendingCommit) {
        badgeHtml = renderSealBadge(tip, session._badgePop);
      } else {
        badgeHtml = renderThreeDots(item, tip, session._badgePop ? item.streak : 0);
      }
    } else {
      if (isDetail && item.pendingCommit) {
        badgeHtml = renderSealBadge('', session._badgePop);
      }
    }

    return `
      <div class="bbs-word-row">
        <div id="bbs-word-text" class="bbs-word" onclick="window._bbStudy.toggleSyllables()" title="点击切换音节拆分并朗读发音">${wordHtml}</div>
        ${badgeHtml}
      </div>
      <div class="bbs-phonetic-row" onclick="window._bbStudy.speakWord()" title="点击或按 V 听真人发音">
        <span class="bbs-accent-pill">${accentHtml}</span>
        <span class="bbs-ipa">${esc(c.ipa)}</span>
      </div>`;
  }

  function renderKnowledgeBody(card) {
    const t = session.curTab;
    if (t === 'col') {
      if (card.collocations && card.collocations.length) {
        return card.collocations.map(pair => `
          <div class="bbs-col-row" data-sp="${esc(pair[0])}" onclick="window._bbStudy.speakText(this.dataset.sp)">
            <span class="bbs-col-en">${fmtClickableEn(pair[0], false)}</span>
            <span class="bbs-col-cn">${esc(pair[1])}</span>
          </div>`).join('');
      }
      return '<div style="color:rgba(236,238,241,.42);font-size:15px;">暂无固定词组搭配，按 K 切换近义词或笔记</div>';
    }
    if (t === 'deriv') {
      if (card.derivatives && card.derivatives.length) {
        return card.derivatives.map(d => `<div class="bbs-deriv-row">${fmtClickableEn(d, false)}</div>`).join('');
      }
      return '<div style="color:rgba(236,238,241,.42);font-size:15px;">该词暂无常见派生词</div>';
    }
    if (t === 'syn') {
      if (card.synonyms && card.synonyms.length) {
        const headDef = (card.defs && card.defs.length)
          ? `${card.defs[0].pos ? card.defs[0].pos + ' ' : ''}${card.defs[0].text.split(/[；;，,]/)[0]}`
          : (card.meaning || '');
        const list = card.synonyms.slice();
        const selfW = (card.word || '').split('=')[0].trim();
        if (selfW && !list.some(w => w.toLowerCase() === selfW.toLowerCase())) {
          list.push(selfW);
        }
        const itemsHtml = list.map((w, idx) => {
          const isSelf = w.toLowerCase() === selfW.toLowerCase();
          const sep = idx < list.length - 1 ? '<span class="bbs-syn-sep">/</span>' : '';
          if (isSelf) return `<span class="bbs-syn-word self">${esc(w)}</span>${sep}`;
          return `<span class="bbs-syn-word" data-syn="${esc(w)}" onclick="window._bbStudy.openSynPop(event, this.dataset.syn, this)">${esc(w)}</span>${sep}`;
        }).join('');
        return `
          ${headDef ? `<div class="bbs-syn-head">${esc(headDef)}</div>` : ''}
          <div class="bbs-syn-line">${itemsHtml}</div>`;
      }
      return '<div style="color:rgba(236,238,241,.42);font-size:15px;">暂无近义替换词</div>';
    }
    if (t === 'note') {
      if (session.editingNote) {
        return `
          <div style="font-size:12.5px;color:rgba(236,238,241,.54);">编辑笔记（自动同步到本地词库）</div>
          <textarea id="bbs-note-ta" class="bbs-note-editor" placeholder="写下你的记忆方法、易混词或例句备注...">${esc(card.note)}</textarea>
          <div><button class="bbs-note-save" onclick="window._bbStudy.saveNote()">保存笔记</button></div>`;
      }
      if (card.note) {
        return `<div class="bbs-note-callout">${esc(card.note)}</div>`;
      }
      return '<div style="color:rgba(236,238,241,.42);font-size:15px;">还没有笔记，按 N 添加个人记忆备注</div>';
    }
    return '';
  }

  function renderStage() {
    const stage = document.getElementById('bbs-stage');
    if (!stage || !session) return;

    if (session.screen === 'gate') {
      renderGateScreen(stage);
      return;
    }
    if (session.screen === 'spelling') {
      renderSpellingScreen(stage);
      return;
    }
    if (session.screen === 'summary') {
      renderSummaryScreen(stage);
      return;
    }
    if (session.screen === 'card' && (session.editingNote || session.quickNoteOpen)) {
      renderFullscreenNoteScreen(stage);
      return;
    }

    const item = session.revisitItem || currentItem();
    if (!item) {
      enterPostRound();
      return;
    }
    const isRevisit = !!session.revisitItem;
    const c = item.card;
    const progressTxt = `${session.doneCount}/${session.totalCount}`;
    const topHtml = renderTopBar(progressTxt, c);
    const animCardCls = '';

    const inlineSpellHtml = session.inlineSpellOpen ? `
      <div class="bbs-inline-spell">
        <input id="bbs-inline-spell-in" class="bbs-spell-input" type="text" autocomplete="off" spellcheck="false" placeholder="输入拼写后按 Enter 校验（忽略大小写/符号/数字）">
        <div id="bbs-inline-spell-hint" class="bbs-spell-hint">按 Enter 校验 · 再次按 F 关闭</div>
      </div>` : '';

    // -------- PHASE A: 4-CHOICE QUIZ (Smooth in-place animation + reading pause + double-click pin!) --------
    if (session.phase === 'quiz' || isQuizRevealPhase(session.phase)) {
      const locked = isQuizRevealPhase(session.phase);
      const isWrongView = session.phase === 'quiz_wrong';
      const choicesHtml = session.choices.map((opt, idx) => {
        let cls = 'bbs-choice';
        let styleAttr = '';
        if (session._animMode === 'card_in') {
          cls += ' stagger-in';
          styleAttr = `style="animation-delay:${idx * 26}ms;"`;
        }
        if (locked) cls += ' locked';
        if (locked && opt.isCorrect) cls += ' correct clickable-word';
        if (isWrongView && idx === session.wrongQuizIdx && !opt.isCorrect) {
          cls += ' wrong clickable-word';
        }
        if (locked && !opt.isCorrect && !(isWrongView && idx === session.wrongQuizIdx)) {
          cls += ' dimmed';
        }

        let headTxt = opt.pos || '';
        let bodyTxt = opt.meaning || '';
        let rightBadge = locked ? '' : `<span class="bbs-choice-num">${idx + 1}</span>`;
        const clickAttr = `onclick="window._bbStudy.onChoiceClick(${idx})"`;

        if (locked && opt.isCorrect) {
          headTxt = opt.word;
          bodyTxt = (opt.pos ? opt.pos + ' ' : '') + opt.meaning;
          rightBadge = `
            <button class="bbs-choice-note-pill" onclick="event.stopPropagation(); window._bbStudy.openQuickNote()" title="记下易混词笔记 (N)">
              ${NOTE_PEN_SVG}<span class="bbs-kbd">N</span>
            </button>`;
        } else if (isWrongView && idx === session.wrongQuizIdx && !opt.isCorrect) {
          headTxt = opt.word;
          bodyTxt = (opt.pos ? opt.pos + ' ' : '') + opt.meaning;
        }

        return `
          <div id="bbs-choice-${idx}" class="${cls}" ${styleAttr} ${clickAttr}>
            ${headTxt ? `<div class="bbs-choice-head">${esc(headTxt)}</div>` : ''}
            <div class="bbs-choice-body">${esc(bodyTxt)}</div>
            ${rightBadge}
          </div>`;
      }).join('');

      const bottomHtml = (locked && session.quizHold) ? `
        <div class="bbs-bottom">
          <div class="bbs-actions-1">
            <button id="bbs-quiz-bottom-btn" class="bbs-act teal" onclick="window._bbStudy.continueAfterQuizHold()">
              <span class="bbs-act-line"><span id="bbs-quiz-bottom-lbl">继续</span><span class="bbs-kbd">Space</span></span>
              <span class="bbs-act-bar"></span>
            </button>
          </div>
        </div>` : `
        <div class="bbs-bottom">
          <div class="bbs-actions-1">
            <button id="bbs-quiz-bottom-btn" class="bbs-act coral" onclick="window._bbStudy.giveUpQuiz()">
              <span class="bbs-act-line"><span id="bbs-quiz-bottom-lbl">看答案</span><span class="bbs-kbd">Space</span></span>
              <span class="bbs-act-bar"></span>
            </button>
          </div>
        </div>`;

      const quickNoteModal = session.quickNoteOpen ? `
        <div class="bbs-modal-backdrop" onclick="window._bbStudy.closeQuickNote()">
          <div class="bbs-modal-card" style="width:400px;text-align:left;" onclick="event.stopPropagation()">
            <div class="bbs-modal-title">为「${esc(c.word)}」添加易混词笔记</div>
            <div class="bbs-modal-sub">${session.wrongQuizIdx >= 0 && session.choices[session.wrongQuizIdx] ? `刚刚混淆了：${esc(session.choices[session.wrongQuizIdx].word)}（${esc(session.choices[session.wrongQuizIdx].meaning)}）` : '写下助记点，自动同步至词库'}</div>
            <textarea id="bbs-qnote-ta" class="bbs-note-editor" style="margin-top:12px;min-height:92px;" placeholder="例如：spectator 观众 vs spectacle 眼镜/奇观...">${esc(c.note)}</textarea>
            <div class="bbs-modal-btns">
              <button class="bbs-modal-btn" onclick="window._bbStudy.closeQuickNote()">取消</button>
              <button class="bbs-modal-btn primary" onclick="window._bbStudy.saveQuickNote()">保存笔记</button>
            </div>
          </div>
        </div>` : '';

      stage.innerHTML = `
        ${topHtml}
        <div class="bbs-main ${animCardCls}">
          ${renderWordHeader(item, false)}
          <div class="bbs-quiz-hint">先回想词义再选择，想不起来「看答案」</div>
          ${inlineSpellHtml}
          <div class="bbs-quiz-wrap">
            <div class="bbs-choices">${choicesHtml}</div>
          </div>
        </div>
        ${bottomHtml}
        ${quickNoteModal}`;
      if (session.quickNoteOpen) setTimeout(() => document.getElementById('bbs-qnote-ta')?.focus(), 20);
      else if (session.inlineSpellOpen) setTimeout(() => document.getElementById('bbs-inline-spell-in')?.focus(), 20);
      return;
    }

    // -------- PHASE B: LEARN PASS 2 — CONTEXT EXAMPLE RECALL + 💡 提示一下 [T] --------
    if (session.phase === 'learn_ctx') {
      const hasEx = !!c.example_en;
      const hintFallback = (c.collocations && c.collocations.length)
        ? `搭配提示：${c.collocations[0][0]}（${c.collocations[0][1]}）`
        : `${c.pos ? c.pos + ' ' : ''}${(c.meaning || '').slice(0, 6)}…`;
      const ctxCardHtml = hasEx ? `
        <div class="bbs-ctx-card">
          <div class="bbs-ctx-en"><span class="bbs-ex-mark">◂</span>${fmtClickableEn(c.example_en, true)}</div>
          ${session.ctxHintShown && c.example_cn ? `<div class="bbs-ctx-cn">${esc(c.example_cn)}</div>` : ''}
        </div>` : (session.ctxHintShown ? `
        <div class="bbs-ctx-card">
          <div class="bbs-ctx-cn" style="margin-top:0;">${esc(hintFallback)}</div>
        </div>` : '');

      const hintBtnHtml = !session.ctxHintShown ? `
        <div class="bbs-hint-bulb-wrap">
          <button class="bbs-hint-bulb-btn" onclick="window._bbStudy.revealCtxHint()" title="提示一下 (T)">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">
              <path d="M9 18h6"/><path d="M10 22h4"/>
              <path d="M12 2a7 7 0 0 0-4 12.7V16a1 1 0 0 0 1 1h6a1 1 0 0 0 1-1v-1.3A7 7 0 0 0 12 2z"/>
            </svg>
          </button>
          <span class="bbs-hint-bulb-lbl"><span>提示一下</span><span class="bbs-kbd">T</span></span>
        </div>` : '';

      stage.innerHTML = `
        ${topHtml}
        <div class="bbs-main ${animCardCls}">
          ${renderWordHeader(item, false)}
          <div class="bbs-skeleton-wrap">
            <div class="bbs-skeleton-bar w1"></div>
            <div class="bbs-skeleton-bar w2"></div>
          </div>
          ${ctxCardHtml}
          ${inlineSpellHtml}
        </div>
        <div class="bbs-bottom">
          ${hintBtnHtml}
          <div class="bbs-actions-2">
            <button class="bbs-act teal" onclick="window._bbStudy.chooseLearnBinary('know')">
              <span class="bbs-act-line"><span>认识</span><span class="bbs-kbd">Q</span></span>
              <span class="bbs-act-bar"></span>
            </button>
            <button class="bbs-act coral" onclick="window._bbStudy.chooseLearnBinary('dontknow')">
              <span class="bbs-act-line"><span>不认识</span><span class="bbs-kbd">E</span></span>
              <span class="bbs-act-bar"></span>
            </button>
          </div>
        </div>`;
      if (session.inlineSpellOpen) setTimeout(() => document.getElementById('bbs-inline-spell-in')?.focus(), 20);
      return;
    }

    // -------- PHASE C: LEARN PASS 3 — NO-HINT FINAL RECALL --------
    if (session.phase === 'learn_final') {
      stage.innerHTML = `
        ${topHtml}
        <div class="bbs-main ${animCardCls}">
          ${renderWordHeader(item, false)}
          <div class="bbs-skeleton-wrap">
            <div class="bbs-skeleton-bar w1"></div>
            <div class="bbs-skeleton-bar w2"></div>
          </div>
          ${inlineSpellHtml}
        </div>
        <div class="bbs-bottom">
          <div class="bbs-helper-caption">本词最后一关😉：请在无提示的情况下回想释义</div>
          <div class="bbs-actions-2">
            <button class="bbs-act teal" onclick="window._bbStudy.chooseLearnBinary('know')">
              <span class="bbs-act-line"><span>认识</span><span class="bbs-kbd">Q</span></span>
              <span class="bbs-act-bar"></span>
            </button>
            <button class="bbs-act coral" onclick="window._bbStudy.chooseLearnBinary('dontknow')">
              <span class="bbs-act-line"><span>不认识</span><span class="bbs-kbd">E</span></span>
              <span class="bbs-act-bar"></span>
            </button>
          </div>
        </div>`;
      if (session.inlineSpellOpen) setTimeout(() => document.getElementById('bbs-inline-spell-in')?.focus(), 20);
      return;
    }

    // -------- PHASE D: REVIEW ENGLISH -> CHINESE RECALL --------
    if (session.phase === 'recall') {
      const thirdLbl = item.reviewStage === 'initial' ? '忘记了' : '不认识';
      stage.innerHTML = `
        ${topHtml}
        <div class="bbs-main ${animCardCls}">
          ${renderWordHeader(item, false)}
          <div class="bbs-skeleton-wrap">
            <div class="bbs-skeleton-bar w1"></div>
            <div class="bbs-skeleton-bar w2"></div>
          </div>
          ${inlineSpellHtml}
        </div>
        <div class="bbs-bottom">
          <div class="bbs-helper-caption">
            瞬间想起词义，选「认识」<br>
            思考后想起词义，选「模糊」
          </div>
          <div class="bbs-actions-3">
            <button class="bbs-act teal" onclick="window._bbStudy.chooseReviewRecall('know')">
              <span class="bbs-act-line"><span>认识</span><span class="bbs-kbd">Q</span></span>
              <span class="bbs-act-bar"></span>
            </button>
            <button class="bbs-act amber" onclick="window._bbStudy.chooseReviewRecall('fuzzy')">
              <span class="bbs-act-line"><span>模糊</span><span class="bbs-kbd">W</span></span>
              <span class="bbs-act-bar"></span>
            </button>
            <button class="bbs-act coral" onclick="window._bbStudy.chooseReviewRecall('forgot')">
              <span class="bbs-act-line"><span>${thirdLbl}</span><span class="bbs-kbd">E</span></span>
              <span class="bbs-act-bar"></span>
            </button>
          </div>
        </div>`;
      if (session.inlineSpellOpen) setTimeout(() => document.getElementById('bbs-inline-spell-in')?.focus(), 20);
      return;
    }

    // -------- PHASE E: REVIEW FINAL RETURN — 看中文想英文 --------
    if (session.phase === 'cn_to_en') {
      const defsHtml = (c.defs && c.defs.length ? c.defs : [{ pos: c.pos || '', text: c.meaning || '' }])
        .map(d => `<div class="bbs-def-line">${d.pos ? `<span class="bbs-pos">${esc(d.pos)}</span>` : ''}<span>${esc(d.text)}</span></div>`)
        .join('');

      stage.innerHTML = `
        ${topHtml}
        <div class="bbs-main ${animCardCls}">
          <div class="bbs-skeleton-wrap" style="margin-top:4px;gap:10px;">
            <div class="bbs-skeleton-bar word-mask"></div>
            <div class="bbs-skeleton-bar ipa-mask"></div>
          </div>
          <div class="bbs-defs" style="margin-top:20px;">${defsHtml}</div>
          ${inlineSpellHtml}
        </div>
        <div class="bbs-bottom">
          <div class="bbs-helper-caption">
            瞬间想起单词，选「认识」<br>
            思考后想起单词，选「模糊」
          </div>
          <div class="bbs-actions-3">
            <button class="bbs-act teal" onclick="window._bbStudy.chooseCnToEn('know')">
              <span class="bbs-act-line"><span>认识</span><span class="bbs-kbd">Q</span></span>
              <span class="bbs-act-bar"></span>
            </button>
            <button class="bbs-act amber" onclick="window._bbStudy.chooseCnToEn('fuzzy')">
              <span class="bbs-act-line"><span>模糊</span><span class="bbs-kbd">W</span></span>
              <span class="bbs-act-bar"></span>
            </button>
            <button class="bbs-act coral" onclick="window._bbStudy.chooseCnToEn('forgot')">
              <span class="bbs-act-line"><span>不认识</span><span class="bbs-kbd">E</span></span>
              <span class="bbs-act-bar"></span>
            </button>
          </div>
        </div>`;
      if (session.inlineSpellOpen) setTimeout(() => document.getElementById('bbs-inline-spell-in')?.focus(), 20);
      return;
    }

    // -------- PHASE F: WORD DETAIL PAGE (Everything settles directly; ONLY upper example box rises briefly!) --------
    const exRiseCls = session._animMode === 'to_detail' ? 'ex-rise' : '';
    const defsHtml = (c.defs && c.defs.length ? c.defs : [{ pos: c.pos || '', text: c.meaning || '' }])
      .map(d => `<div class="bbs-def-line">${d.pos ? `<span class="bbs-pos">${esc(d.pos)}</span>` : ''}<span class="bbs-meaning-txt">${esc(d.text)}</span></div>`)
      .join('');

    const exHtml = c.example_en ? `
      <div class="bbs-example-card ${exRiseCls}">
        <div class="bbs-ex-en"><span class="bbs-ex-mark">◂</span>${fmtClickableEn(c.example_en, true)}</div>
        <div class="bbs-ex-cn">${esc(c.example_cn)}</div>
        <button class="bbs-ex-audio" onclick="window._bbStudy.speakExample()" title="朗读例句 (S)">${EX_SUBTITLE_SVG}<span>S</span></button>
      </div>` : '';

    const isLastGraduation = (!isRevisit && item.pendingCommit && session.queue.length === 1);
    const nextLbl = isRevisit ? '返回当前词' : (isLastGraduation ? '继续' : '下一词');
    const showForgotRecovery = (!isRevisit && (session.revealAction === 'know' || session.revealAction === 'fuzzy'));

    const bottomHtml = showForgotRecovery ? `
      <div class="bbs-bottom">
        <div class="bbs-actions-2">
          <button class="bbs-act teal" onclick="window._bbStudy.nextFromDetail()">
            <span class="bbs-act-line"><span>${nextLbl}</span><span class="bbs-kbd">Space</span></span>
            <span class="bbs-act-bar"></span>
          </button>
          <button class="bbs-act coral" onclick="window._bbStudy.markMisremembered()">
            <span class="bbs-act-line"><span>记错了</span><span class="bbs-kbd">E</span></span>
            <span class="bbs-act-bar"></span>
          </button>
        </div>
      </div>` : `
      <div class="bbs-bottom">
        <div class="bbs-actions-1">
          <button class="bbs-act teal" onclick="window._bbStudy.nextFromDetail()">
            <span class="bbs-act-line"><span>${nextLbl}</span><span class="bbs-kbd">Space</span></span>
            <span class="bbs-act-bar"></span>
          </button>
        </div>
      </div>`;

    const tabBtns = [
      ['col', '词组搭配'],
      ['deriv', '派生'],
      ['syn', '近义'],
      ['note', '笔记'],
    ].map(([id, lbl]) => `<button class="bbs-k-tab ${session.curTab === id ? 'active' : ''}" onclick="window._bbStudy.setTab('${id}')">${lbl}</button>`).join('');

    stage.innerHTML = `
      ${topHtml}
      <div class="bbs-main">
        ${renderWordHeader(item, true)}
        ${inlineSpellHtml}
        <div class="bbs-answer-wrap">
          <div class="bbs-defs">${defsHtml}</div>
          ${exHtml}
          <div class="bbs-knowledge-card">
            <div id="bbs-k-body" class="bbs-k-body">${renderKnowledgeBody(c)}</div>
            <div class="bbs-k-footer">
              <div class="bbs-k-tabs">
                ${tabBtns}
                <span class="bbs-kbd" style="margin-left:3px;">J</span>
                <span class="bbs-kbd">K</span>
              </div>
              <div class="bbs-k-tools">
                <button class="bbs-k-tool-pill" onclick="window._bbStudy.openNoteEdit()" title="编辑笔记 (N)">${NOTE_PEN_SVG}<span>N</span></button>
                <button class="bbs-k-tool-pill" onclick="window._bbStudy.openCurrentWordDict()" title="柯林斯详细释义 (D)">${DICT_BOOK_SVG}<span>D</span></button>
              </div>
            </div>
          </div>
        </div>
      </div>
      ${bottomHtml}`;

    if (session.editingNote) {
      setTimeout(() => document.getElementById('bbs-note-ta')?.focus(), 20);
    } else if (session.inlineSpellOpen) {
      setTimeout(() => document.getElementById('bbs-inline-spell-in')?.focus(), 20);
    }
  }

  function renderFullscreenNoteScreen(stage) {
    const it = currentItem();
    if (!it) return;
    const c = it.card;
    const defTxt = (c.pos ? c.pos + ' ' : '') + (c.meaning || '');
    const curNote = String(c.note || '');
    stage.innerHTML = `
      <div class="bbs-fn-wrap">
        <div class="bbs-fn-top">${esc(c.word)} 的笔记</div>
        <div class="bbs-fn-center">
          <div class="bbs-fn-card">
            <textarea id="bbs-fn-ta" class="bbs-fn-ta" maxlength="1000" placeholder="写下你的笔记..." oninput="window._bbStudy.onFullscreenNoteInput(this)">${esc(curNote)}</textarea>
            <div class="bbs-fn-card-foot">
              <div class="bbs-fn-chips">
                <span class="bbs-fn-chip">${esc(c.word)}</span>
                ${defTxt ? `<span class="bbs-fn-chip">${esc(defTxt)}</span>` : ''}
              </div>
              <span id="bbs-fn-cnt" class="bbs-fn-cnt">${curNote.length}/1000</span>
            </div>
          </div>
        </div>
        <div class="bbs-fn-bottom">
          <button class="bbs-sp-pill" onclick="window._bbStudy.cancelFullscreenNote()" title="取消 (Esc)">
            <span>×</span><span class="bbs-kbd">Esc</span>
          </button>
          <button class="bbs-sp-pill" onclick="window._bbStudy.saveFullscreenNote()" title="保存笔记 (⌥S)">
            <span>✓</span><span class="bbs-kbd">⌥ S</span>
          </button>
        </div>
      </div>`;
    setTimeout(() => {
      const ta = document.getElementById('bbs-fn-ta');
      if (ta) {
        ta.focus();
        ta.setSelectionRange(ta.value.length, ta.value.length);
      }
    }, 20);
  }

  // ---- SCREEN 1: Post-Recognition Spelling Gate (BuBei Minimalist Fade-In Screen) ----
  function renderGateScreen(stage) {
    const isLearn = session.mode === 'learn';
    const allCount = session.completed.length;
    const mistakeList = session.completed.filter(it => it.hadMistake || it.hadFuzzy);
    const mistakeCount = mistakeList.length;

    const rightHtml = `
      <div class="bbs-gate-skip-wrap">
        <button class="bbs-gate-skip-btn" onclick="window._bbStudy.skipGateToSummary()" title="跳过拼写，直接查看本轮小结 (Esc)">
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">
            <line x1="5" y1="12" x2="19" y2="12"/>
            <polyline points="13 6 19 12 13 18"/>
          </svg>
          <span class="bbs-gate-skip-kbd">Esc</span>
        </button>
      </div>`;

    const wrongBtnHtml = mistakeCount > 0 ? `
      <button class="bbs-gate-pill" onclick="window._bbStudy.startSpelling('mistakes')">
        <span class="bbs-gate-pill-top"><span>拼错词</span><span class="bbs-gate-kbd">⌥↵</span></span>
        <span class="bbs-gate-pill-cnt">${mistakeCount} 词</span>
      </button>` : '';

    stage.innerHTML = `
      <div class="bbs-gate-screen ${session._animMode === 'screen' ? 'bbs-anim-screen' : ''}">
        ${renderTopBar('', null, { rightHtml, hideBack: true })}
        <div class="bbs-gate-center">
          <div class="bbs-gold-seal-wrap">${GOLD_SEAL_SVG}</div>
          <div class="bbs-gate-title">${isLearn ? '本组新词学习完成' : '本组单词辨识完成'}</div>
          <div class="bbs-gate-sub">继续拼写，加强记忆</div>
          <div class="bbs-gate-btns ${mistakeCount > 0 ? '' : 'single'}">
            <button class="bbs-gate-pill" onclick="window._bbStudy.startSpelling('all')">
              <span class="bbs-gate-pill-top"><span>拼全部</span><span class="bbs-gate-kbd">↵</span></span>
              <span class="bbs-gate-pill-cnt">${allCount} 词</span>
            </button>
            ${wrongBtnHtml}
          </div>
        </div>
        <div></div>
      </div>`;
  }

  // ---- SCREEN 2: Minimalist Spelling Screen ----
  function buildSpellingDiffHtml(userRaw, targetWord, syllablesStr) {
    const u = normalizeAlpha(userRaw);
    const t = normalizeAlpha(targetWord);
    const rawSyls = String(syllablesStr || targetWord || '').split('·').map(s => normalizeAlpha(s)).filter(Boolean);
    const syls = rawSyls.length ? rawSyls : [t];
    const sylIndex = [];
    syls.forEach((chunk, sIdx) => {
      for (let k = 0; k < chunk.length; k++) sylIndex.push(sIdx);
    });
    while (sylIndex.length < t.length) sylIndex.push(Math.max(0, syls.length - 1));

    if (!u) return '<span class="bbs-sp-caret"></span>';

    const m = u.length, n = t.length;
    const dp = Array.from({ length: m + 1 }, () => new Array(n + 1).fill(0));
    for (let i = 0; i <= m; i++) dp[i][0] = i;
    for (let j = 0; j <= n; j++) dp[0][j] = j;
    for (let i = 1; i <= m; i++) {
      for (let j = 1; j <= n; j++) {
        if (u[i - 1] === t[j - 1]) {
          dp[i][j] = dp[i - 1][j - 1];
        } else {
          dp[i][j] = 1 + Math.min(dp[i - 1][j - 1], dp[i - 1][j], dp[i][j - 1]);
        }
      }
    }

    const ops = [];
    let i = m, j = n;
    while (i > 0 || j > 0) {
      if (i > 0 && j > 0 && u[i - 1] === t[j - 1] && dp[i][j] === dp[i - 1][j - 1]) {
        ops.push({ type: 'match', ui: i - 1, tj: j - 1 });
        i--; j--;
      } else if (i > 0 && j > 0 && dp[i][j] === dp[i - 1][j - 1] + 1) {
        ops.push({ type: 'sub', ui: i - 1, tj: j - 1 });
        i--; j--;
      } else if (j > 0 && dp[i][j] === dp[i][j - 1] + 1) {
        ops.push({ type: 'miss', tj: j - 1 });
        j--;
      } else {
        ops.push({ type: 'extra', ui: i - 1, tj: Math.max(0, j - 1) });
        i--;
      }
    }
    ops.reverse();

    const sylHasErr = new Array(syls.length).fill(false);
    for (const op of ops) {
      if (op.type === 'sub' || op.type === 'miss') {
        sylHasErr[sylIndex[op.tj]] = true;
      }
    }

    let html = '';
    let prevSyl = -1;
    let hasErrToken = false;
    for (const op of ops) {
      if (op.type === 'miss') continue;
      const ch = esc(u[op.ui]);
      const sIdx = sylIndex[op.tj];
      if (op.type !== 'extra' && prevSyl !== -1 && sIdx !== prevSyl) {
        html += `<span class="bbs-sp-syl-dot">·</span>`;
      }
      if (op.type === 'extra') {
        html += `<span class="bbs-sp-tok-extra">${ch}</span>`;
      } else if (sylHasErr[sIdx]) {
        hasErrToken = true;
        html += `<span class="bbs-sp-tok-err">${ch}</span>`;
        prevSyl = sIdx;
      } else {
        html += `<span class="bbs-sp-tok-ok">${ch}</span>`;
        prevSyl = sIdx;
      }
    }
    html += '<span class="bbs-sp-caret"></span>';
    return { html, hasErrToken };
  }

  let spDragStartX = null;
  let spDragStartY = null;
  let spWheelLockTs = 0;

  function renderSpellingScreen(stage) {
    const sp = session.spelling;
    if (!sp || !sp.items || !sp.items.length) {
      pycmd('bubei:ime_lock:0');
      session.screen = 'summary';
      markScreenEnter();
      session._animMode = 'screen';
      renderStage();
      session._animMode = 'none';
      return;
    }

    const doneCount = sp.items.filter(x => x.passed).length;
    if (doneCount >= sp.total && !sp.finishing) {
      pycmd('bubei:ime_lock:0');
      session.spelling = null;
      session.screen = 'summary';
      markScreenEnter();
      session._animMode = 'screen';
      renderStage();
      session._animMode = 'none';
      return;
    }

    if (sp.curIdx < 0 || sp.curIdx >= sp.total) sp.curIdx = 0;
    const cur = sp.items[sp.curIdx];
    const c = cur.card;
    const progressTxt = `${doneCount}/${sp.total}`;
    const dotsHtml = `<div class="bbs-sp-dots">${sp.items.map((it, idx) => {
      const cls = [it.passed ? 'done' : '', idx === sp.curIdx ? 'cur' : ''].filter(Boolean).join(' ');
      return `<span class="bbs-sp-dot ${cls}"></span>`;
    }).join('')}</div>`;

    const starRightHtml = `
      <div class="bbs-tools">
        <button class="bbs-tool-btn ${c.starred ? 'active' : ''}" onclick="window._bbStudy.toggleSpellStar()" title="收藏 (C)">
          <span>${c.starred ? '★' : '☆'}</span>
        </button>
      </div>`;

    const defLine = (c.pos ? c.pos + ' ' : '') + (c.meaning || '');
    const ipaText = (session.prefs && session.prefs.accent === 'uk') ? (c.uk_ipa || c.ipa || c.us_ipa || '') : (c.us_ipa || c.ipa || c.uk_ipa || '');
    const middlePillHtml = sp.hintShown && ipaText
      ? `<button class="bbs-sp-pill ipa-mode" onclick="window._bbStudy.spellHint()" title="重听发音 (⌥T)"><span>${esc(ipaText)}</span></button>`
      : `<button class="bbs-sp-pill" onclick="window._bbStudy.spellHint()" title="音标提示 (⌥T)">${BULB_SVG}<span class="bbs-kbd">⌥ T</span></button>`;

    const rightPillHtml = sp.phase === 'correct'
      ? `<button class="bbs-sp-pill" onclick="window._bbStudy.confirmOrNextSpelling()" title="下一个 (↵)"><span>→</span><span class="bbs-kbd">↵</span></button>`
      : `<button class="bbs-sp-pill" onclick="window._bbStudy.confirmOrNextSpelling()" title="提交校验 (↵)"><span>✓</span><span class="bbs-kbd">↵</span></button>`;

    let wordAreaHtml = '';
    let subAreaHtml = '';
    if (sp.phase === 'typing') {
      wordAreaHtml = `<input id="bbs-sp-input" class="bbs-sp-bare-input" type="text" autocomplete="off" spellcheck="false" value="${esc(sp.inputVal || '')}" placeholder="" oninput="window._bbStudy.onSpellingInput(this)">`;
      subAreaHtml = `
        <div class="bbs-sp-meaning-line" onclick="window._bbStudy.speakText(${JSON.stringify(c.speak || c.word)})" title="点击重听发音">
          <span>${esc(defLine)}</span>
          <span style="display:inline-flex;align-items:center;opacity:.55;">${AUDIO_WAVE_SVG}</span>
        </div>`;
    } else if (sp.phase === 'correct') {
      const sylWord = fmtSyl(c.syllables || c.word);
      wordAreaHtml = `
        <div class="bbs-sp-word-display" onclick="window._bbStudy.focusSpellingEdit()">
          <span class="bbs-sp-tok-ok">${sylWord}</span><span class="bbs-sp-caret"></span>
        </div>`;
      subAreaHtml = `
        <div class="bbs-sp-meaning-line" onclick="window._bbStudy.speakText(${JSON.stringify(c.speak || c.word)})" title="点击重听发音">
          <span>${esc(defLine)}</span>
        </div>`;
    } else {
      const diff = buildSpellingDiffHtml(sp.inputVal, c.word, c.syllables || c.word);
      const diffHtml = typeof diff === 'string' ? diff : diff.html;
      const errCls = (typeof diff === 'object' && diff.hasErrToken) ? 'has-err' : '';
      const shakeCls = sp.justWrong ? 'err-shake' : '';
      const fadeCls = sp.justWrong ? 'fade-in' : '';
      wordAreaHtml = `
        <div class="bbs-sp-word-display ${shakeCls} ${errCls}" onclick="window._bbStudy.clearWrongSpelling()">
          ${diffHtml}
        </div>`;
      subAreaHtml = `
        <div class="bbs-sp-answer-line ${fadeCls}" onclick="window._bbStudy.speakText(${JSON.stringify(c.speak || c.word)})" title="点击重听发音">
          ${fmtSyl(c.syllables || c.word)}
        </div>`;
    }

    const hasFullSlide = (sp.slideDir === 'next' || sp.slideDir === 'prev');
    const inCls = sp.slideDir === 'next' ? 'in-next' : (sp.slideDir === 'prev' ? 'in-prev' : '');
    const outCls = sp.slideDir === 'next' ? 'out-next' : (sp.slideDir === 'prev' ? 'out-prev' : '');
    const outgoingStageHtml = (hasFullSlide && sp.outgoingHtml)
      ? `<div id="bbs-sp-outgoing-stage" class="bbs-sp-word-stage outgoing ${outCls}">${sp.outgoingHtml}</div>`
      : '';
    const confirmHtml = sp.confirmQuit ? `
      <div class="bbs-modal-backdrop" onclick="window._bbStudy.cancelQuitSpelling()">
        <div class="bbs-modal-card" onclick="event.stopPropagation()">
          <div class="bbs-modal-title">确定放弃拼写测试吗？</div>
          <div class="bbs-modal-sub">已完成本轮识别，放弃拼写将直接进入本轮词表小结</div>
          <div class="bbs-modal-btns">
            <button class="bbs-modal-btn" onclick="window._bbStudy.cancelQuitSpelling()">继续拼写</button>
            <button class="bbs-modal-btn danger" onclick="window._bbStudy.confirmQuitSpelling()">放弃拼写</button>
          </div>
        </div>
      </div>` : '';

    stage.innerHTML = `
      <div class="bbs-spell-screen ${session._animMode === 'screen' ? 'bbs-anim-screen' : ''}">
        ${renderTopBar(progressTxt, null, {
          centerHtml: dotsHtml,
          rightHtml: starRightHtml,
          backAction: 'window._bbStudy.requestQuitSpelling()',
        })}
        <div id="bbs-sp-canvas" class="bbs-sp-canvas">
          <div class="bbs-sp-track">
            ${outgoingStageHtml}
            <div id="bbs-sp-active-stage" class="bbs-sp-word-stage ${inCls}">
              ${wordAreaHtml}
              ${subAreaHtml}
            </div>
          </div>
        </div>
        <div class="bbs-bottom" style="padding-bottom:28px;">
          <div class="bbs-sp-bottom-pills">
            <button class="bbs-sp-pill" onclick="window._bbStudy.requestQuitSpelling()" title="放弃拼写 (Esc)">
              <span>×</span><span class="bbs-kbd">Esc</span>
            </button>
            ${middlePillHtml}
            ${rightPillHtml}
          </div>
        </div>
        ${confirmHtml}
      </div>`;

    sp.slideDir = '';
    sp.outgoingHtml = '';
    sp.justWrong = false;
    const outEl = document.getElementById('bbs-sp-outgoing-stage');
    if (outEl) {
      const rmOut = () => { if (outEl.parentNode) outEl.parentNode.removeChild(outEl); };
      outEl.addEventListener('animationend', rmOut, { once: true });
      setTimeout(rmOut, 400);
    }
    const canvas = document.getElementById('bbs-sp-canvas');
    if (canvas) {
      canvas.onpointerdown = (ev) => {
        spDragStartX = ev.clientX;
        spDragStartY = ev.clientY;
      };
      canvas.onpointerup = (ev) => {
        if (spDragStartX === null) return;
        const dx = ev.clientX - spDragStartX;
        const dy = ev.clientY - (spDragStartY || 0);
        spDragStartX = null;
        spDragStartY = null;
        if (Math.abs(dx) > 60 && Math.abs(dx) > Math.abs(dy) * 1.3) {
          api.stepSpellingWord(dx < 0 ? 1 : -1);
        }
      };
      canvas.onwheel = (ev) => {
        if (Math.abs(ev.deltaX) > Math.abs(ev.deltaY) && Math.abs(ev.deltaX) > 28) {
          ev.preventDefault();
          const now = Date.now();
          if (now - spWheelLockTs < 380) return;
          spWheelLockTs = now;
          api.stepSpellingWord(ev.deltaX > 0 ? 1 : -1);
        }
      };
    }

    if (!sp.confirmQuit && sp.phase === 'typing') {
      setTimeout(() => {
        const inp = document.getElementById('bbs-sp-input');
        if (inp) {
          try { inp.focus({ preventScroll: true }); } catch (_) { inp.focus(); }
          inp.setSelectionRange(inp.value.length, inp.value.length);
        }
      }, 20);
    }
  }

  // ---- SCREEN 3: Round Summary "小结" (Full-width BuBei list + Eye Toggle + Minimal Footer!) ----
  function normalizeSummaryInterval(raw, isLearn) {
    const s = String(raw || '').replace(/\s+/g, '');
    if (!s) return isLearn ? '3小时后复习' : '复习完成';
    if (s === '复习完成' || s === '已标熟') return s;
    if (/^\d+(小时|天|个月|分钟)后$/.test(s)) return s + '复习';
    if (/^\d+(小时|天|个月|分钟)后复习$/.test(s)) return s;
    return s;
  }

  function intervalSortWeight(txt, it) {
    if (txt === '复习完成' || txt === '已标熟') return 999999;
    const mHour = txt.match(/^(\d+)小时/);
    if (mHour) return (it && it.hadMistake ? 0 : 10) + parseInt(mHour[1], 10);
    const mDay = txt.match(/^(\d+)天/);
    if (mDay) return 1000 + parseInt(mDay[1], 10) * 24;
    const mMon = txt.match(/^(\d+)个月/);
    if (mMon) return 1000 + parseInt(mMon[1], 10) * 720;
    return (it && (it.hadMistake || it.hadFuzzy)) ? 50 : 50000;
  }

  function renderSummaryScreen(stage) {
    const isLearn = session.mode === 'learn';
    const showAll = !!session.summaryShowAllMeanings;
    const sorted = session.completed.slice().sort((a, b) => {
      const ta = normalizeSummaryInterval(a.nextLabel, isLearn);
      const tb = normalizeSummaryInterval(b.nextLabel, isLearn);
      const wa = intervalSortWeight(ta, a);
      const wb = intervalSortWeight(tb, b);
      if (wa !== wb) return wa - wb;
      const sa = (a.hadMistake ? 2 : (a.hadFuzzy ? 1 : 0));
      const sb = (b.hadMistake ? 2 : (b.hadFuzzy ? 1 : 0));
      return sb - sa;
    });

    const rightHtml = `
      <div class="bbs-tools">
        <button class="bbs-tool-btn" onclick="window._bbStudy.startSpelling('all')" title="进入拼写练习 (F)">
          <span style="font-size:12.5px;text-decoration:underline;text-underline-offset:3px;">abc</span><span class="bbs-kbd">F</span>
        </button>
        <button class="bbs-tool-btn ${showAll ? 'active' : ''}" onclick="window._bbStudy.toggleSummaryAllMeanings()" title="${showAll ? '隐藏全部释义 (E)' : '显示全部释义 (E)'}">
          ${showAll ? EYE_OFF_SVG : EYE_OPEN_SVG}
        </button>
      </div>`;

    const rowsHtml = sorted.map(it => {
      const c = it.card;
      const isExp = session.summaryExpandedCid === c.cid;
      const ivlTxt = normalizeSummaryInterval(it.nextLabel, isLearn);
      const isDoneIvl = (ivlTxt === '复习完成' || ivlTxt === '已标熟');
      const ipaTxt = (session.prefs && session.prefs.accent === 'uk') ? (c.uk_ipa || c.ipa || '') : (c.us_ipa || c.ipa || '');
      const expHtml = (showAll || isExp) ? `
        <div class="bbs-sum-item-exp" onclick="event.stopPropagation()">
          <div>${isExp && ipaTxt ? `<span style="opacity:.62;margin-right:8px;">${esc(ipaTxt)}</span>` : ''}${c.pos ? `<span style="opacity:.75;margin-right:6px;">${esc(c.pos)}</span>` : ''}${esc(c.meaning)}</div>
          <button class="bbs-tool-btn ${c.starred ? 'active' : ''}" onclick="window._bbStudy.toggleSummaryStar(${c.cid})" title="收藏">
            <span>${c.starred ? '★' : '☆'}</span>
          </button>
        </div>` : '';
      return `
        <div class="bbs-sum-item" onclick="window._bbStudy.toggleSummaryRow(${c.cid})">
          <div class="bbs-sum-item-top">
            <span class="bbs-sum-item-word">
              <span>${esc(c.word)}</span>
              ${c.starred ? '<span style="color:#f5a623;font-size:12px;">★</span>' : ''}
            </span>
            <span class="bbs-sum-item-right">
              <span class="bbs-sum-ivl ${isDoneIvl ? 'done' : ''}">${esc(ivlTxt)}</span>
            </span>
          </div>
          ${expHtml}
        </div>`;
    }).join('');

    const rem = isLearn ? session.liveNewCount : session.liveDueReview;
    const todayCnt = Math.max(session.liveTodayWords || 0, session.completed.length);
    const footCaption = isLearn
      ? `今日已学 ${todayCnt} 词，还剩 ${rem} 词`
      : `今日已复习 ${todayCnt} 词，还剩 ${rem} 词`;
    const continueLbl = rem > 0 ? '继续' : '返回首页';

    stage.innerHTML = `
      ${renderTopBar('', null, { centerHtml: '<span>小结</span>', rightHtml })}
      <div class="bbs-sum-container ${session._animMode === 'screen' ? 'bbs-anim-screen' : ''}">
        <div class="bbs-sum-tip">${BULB_SVG}<span>点击可查看释义或收藏</span></div>
        <div class="bbs-sum-flush-list">${rowsHtml}</div>
      </div>
      <div class="bbs-sum-foot">
        <div class="bbs-sum-count-line">${esc(footCaption)}</div>
        <button class="bbs-sum-continue" onclick="window._bbStudy.continueOrHome()">
          <span class="bbs-act-line"><span>${continueLbl}</span><span class="bbs-kbd">↵</span></span>
          <span class="bbs-sum-continue-bar"></span>
        </button>
      </div>`;
  }

  // Called by Python with live authoritative synonym detail
  window._bbOnSynDetail = function(word, detail) {
    if (!pendingSynWord || pendingSynWord.toLowerCase() !== String(word || '').toLowerCase()) return;
    const pop = document.getElementById('bbs-syn-pop');
    if (!pop || pop.classList.contains('hidden')) return;
    renderSynPopContent(pop, word, detail, false);
  };

  function renderSynPopContent(pop, word, detail, expanded) {
    const ipa = (detail && detail.ipa) || '';
    const defs = (detail && detail.defs && detail.defs.length)
      ? detail.defs
      : (detail && detail.meaning ? [detail.meaning] : ['正在查询权威释义...']);
    const accentHtml = ((session && session.prefs.accent === 'us') ? '美' : '英') + AUDIO_WAVE_SVG;
    const defsHtml = defs.slice(0, expanded ? 5 : 4).map(line => `<div>${esc(line)}</div>`).join('');

    pop.dataset.detail = JSON.stringify(detail || { word });
    pop.innerHTML = `
      <div class="bbs-syn-pop-top">
        <span class="bbs-syn-pop-word" onclick="window._bbStudy.speakText(${JSON.stringify(word)})" title="点击发音">${esc(word)}</span>
        <button class="bbs-syn-pop-star" onclick="window._bbStudy.addSynWord(${JSON.stringify(word)})" title="加入当前词书并收藏">☆</button>
      </div>
      <div class="bbs-syn-pop-phon" onclick="window._bbStudy.speakText(${JSON.stringify(word)})" title="点击发音">
        <span class="bbs-accent-pill" style="height:18px;font-size:10.5px;">${accentHtml}</span>
        <span>${esc(ipa)}</span>
      </div>
      <div class="bbs-syn-pop-defs">${defsHtml}</div>
      <div class="bbs-syn-pop-foot">
        <button class="bbs-syn-pop-link" onclick="window._bbStudy.openWordFullDetail(${JSON.stringify(word)})">查看详细释义 ›</button>
      </div>`;
  }

  window._bbOnRoundLoaded = function(payload) {
    if (!payload || !payload.ok) {
      if (window.bbToast) window.bbToast((payload && (payload.message || payload.error)) || '暂无可学单词');
      return;
    }

    let queueItems = [];
    let completedItems = [];
    let doneCount = 0;
    let totalCount = 0;

    if (payload.resumed && Array.isArray(payload.resumed_queue) && payload.resumed_queue.length) {
      queueItems = payload.resumed_queue.map(entry => ({
        card: entry.card,
        streak: Number(entry.streak || 0),
        reviewStage: entry.reviewStage || 'initial',
        hadFuzzy: !!entry.hadFuzzy,
        hadMistake: !!entry.hadMistake,
        pendingCommit: false,
        finalEase: 3,
        nextLabel: entry.nextLabel || '',
      }));
      completedItems = (payload.resumed_completed || []).map(entry => ({
        card: entry.card,
        streak: Number(entry.streak || 3),
        reviewStage: entry.reviewStage || 'initial',
        hadFuzzy: !!entry.hadFuzzy,
        hadMistake: !!entry.hadMistake,
        pendingCommit: false,
        finalEase: Number(entry.finalEase || 3),
        nextLabel: entry.nextLabel || '',
      }));
      doneCount = Number(payload.done_count || completedItems.length);
      totalCount = Number(payload.total_count || (doneCount + queueItems.length));
    } else {
      queueItems = (payload.cards || []).map(card => ({
        card,
        streak: 0,
        reviewStage: 'initial',
        hadFuzzy: false,
        hadMistake: false,
        pendingCommit: false,
        finalEase: 3,
        nextLabel: '',
      }));
      doneCount = 0;
      totalCount = queueItems.length;
    }

    session = {
      did: Number(payload.did || 0),
      mode: payload.mode,
      deckName: payload.deck_name,
      queue: queueItems,
      completed: completedItems,
      doneCount,
      totalCount,
      distractors: payload.distractors || [],
      prefs: payload.prefs || {},
      liveTodayWords: Number(payload.today_words || 0),
      liveNewCount: Number(payload.new_count || 0),
      liveDueReview: Number(payload.due_review || 0),
      screen: 'card',
      phase: 'recall',
      choices: [],
      wrongQuizIdx: -1,
      rightQuizIdx: -1,
      revealAction: '',
      ctxHintShown: false,
      dotTipMsg: '',
      curTab: 'col',
      editingNote: false,
      quickNoteOpen: false,
      inlineSpellOpen: false,
      showSyllables: false,
      summaryExpandedCid: null,
      summaryShowAllMeanings: false,
      showSkipTip: false,
      _animMode: 'none',
      _badgePop: false,
      _wrongShake: false,
      startTs: Date.now(),
      cardStartTs: Date.now(),
      _screenEnteredAt: Date.now(),
      _phaseEnteredAt: Date.now(),
      visitedHistory: [],
      revisitItem: null,
      _savedPhase: '',
      spelling: null,
    };

    // Register all round audio URLs for O(1) instant <3ms Web Audio playback
    queueItems.concat(completedItems).forEach(it => {
      if (it.card) {
        if (it.card.word_audio_url) FastAudio.register(it.card.speak || it.card.word, it.card.word_audio_url);
        if (it.card.ex_audio_url && it.card.example_en) FastAudio.register(it.card.example_en, it.card.ex_audio_url);
      }
    });

    const layer = document.getElementById('bb-study-layer');
    if (!layer || !layer.classList.contains('bbs-prebaked')) {
      const activeWp = document.querySelector('.bb-wp-layer.active');
      const bg = document.getElementById('bbs-bg-img');
      if (activeWp && bg && activeWp.src && bg.src !== activeWp.src) {
        bg.src = activeWp.src;
      }
      syncStudyToneFromImg();
    }

    // Render first card BEFORE starting horizontal push so Frame 1 incurs zero DOM layout cost!
    startCurrentCard(true);
    openStudyLayer();
  };

  window._bbSetStudyBackdrop = function(rawUrl, blurUrl, isLight) {
    const layer = document.getElementById('bb-study-layer');
    const bg = document.getElementById('bbs-bg-img');
    if (!layer || !bg) return;
    if (blurUrl) {
      layer.classList.add('bbs-prebaked');
      layer.classList.remove('bbs-canvas-ready');
      layer.dataset.tone = isLight ? 'light' : 'dark';
      if (bg.src !== blurUrl) bg.src = blurUrl;
      bakedBackdropSrc = blurUrl;
    } else {
      layer.classList.remove('bbs-prebaked');
      if (rawUrl && bg.src !== rawUrl) bg.src = rawUrl;
      syncStudyToneFromImg();
    }
  };

  function syncStudyToneFromImg(force) {
    const img = document.getElementById('bbs-bg-img');
    const layer = document.getElementById('bb-study-layer');
    if (!img || !layer) return;
    if (layer.classList.contains('bbs-prebaked') && !force) return;
    if (!img.complete || !img.naturalWidth) return;
    if (!force && img.src && img.src === bakedBackdropSrc && layer.classList.contains('bbs-canvas-ready')) return;
    try {
      const w = 48, h = 30;
      const cv = document.createElement('canvas');
      cv.width = w; cv.height = h;
      const ctx = cv.getContext('2d', { willReadFrequently: true });
      if (!ctx) return;
      ctx.imageSmoothingEnabled = true;
      ctx.imageSmoothingQuality = 'high';
      const sx = Math.floor(img.naturalWidth * 0.08);
      const sy = Math.floor(img.naturalHeight * 0.08);
      const sw = Math.max(1, Math.floor(img.naturalWidth * 0.84));
      const sh = Math.max(1, Math.floor(img.naturalHeight * 0.84));
      ctx.drawImage(img, sx, sy, sw, sh, 0, 0, w, h);

      let isLight = (layer.dataset.tone === 'light');
      try {
        const d = ctx.getImageData(0, 0, w, h).data;
        let sumY = 0;
        const n = w * h;
        for (let i = 0; i < d.length; i += 4) {
          sumY += 0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2];
        }
        isLight = (sumY / n) >= 132;
        layer.dataset.tone = isLight ? 'light' : 'dark';
      } catch (_) {}

      // Two-pass bilinear + soft multi-tap pyramid so canvas blur is silky on ALL macOS WebKit versions!
      const tiny = document.createElement('canvas');
      tiny.width = 12; tiny.height = 8;
      const tctx = tiny.getContext('2d');
      if (tctx) {
        tctx.imageSmoothingEnabled = true;
        tctx.imageSmoothingQuality = 'high';
        tctx.drawImage(cv, 0, 0, 12, 8);
      }

      const out = document.getElementById('bbs-bg-canvas');
      if (out) {
        const octx = out.getContext('2d');
        if (octx) {
          octx.imageSmoothingEnabled = true;
          octx.imageSmoothingQuality = 'high';
          octx.clearRect(0, 0, out.width, out.height);
          try {
            octx.filter = isLight ? 'blur(9px) brightness(1.04) saturate(1.16)' : 'blur(8px) brightness(0.84) saturate(1.18)';
          } catch (_) {}
          const src = tiny || cv;
          // Draw slightly overscanned so edges never vignette dark
          octx.globalAlpha = 1.0;
          octx.drawImage(src, -18, -12, out.width + 36, out.height + 24);
          // Soft 4-corner radial averaging passes (eliminates any gridiness even without CSS filter!)
          octx.globalAlpha = 0.28;
          octx.drawImage(cv, -24, -14, out.width + 48, out.height + 28);
          octx.drawImage(src, -10, -18, out.width + 20, out.height + 36);
          octx.globalAlpha = 1.0;
          try { octx.filter = 'none'; } catch (_) {}
          if (!isLight) {
            octx.fillStyle = 'rgba(10, 14, 22, 0.14)';
            octx.fillRect(0, 0, out.width, out.height);
          }
          layer.classList.add('bbs-canvas-ready');
          bakedBackdropSrc = img.src;
        }
      }
    } catch (_) {}
  }

  (function bindStudyToneImg() {
    const img = document.getElementById('bbs-bg-img');
    if (img) {
      img.addEventListener('load', syncStudyToneFromImg);
      if (img.complete && img.naturalWidth > 0) syncStudyToneFromImg();
    }
    window._bbSyncStudyTone = syncStudyToneFromImg;
  })();

  window._bbOnCardCommitted = function(res) {
    if (!res || !res.ok) return;
    if (typeof window._bbUpdateHomeCounts === 'function') {
      window._bbUpdateHomeCounts(res);
    }
    if (session) {
      if (typeof res.today_words === 'number') session.liveTodayWords = res.today_words;
      if (typeof res.new_count === 'number') session.liveNewCount = res.new_count;
      if (typeof res.due_review === 'number') session.liveDueReview = res.due_review;
      if (res.cid && res.next_label) {
        const found = session.completed.find(x => x.card.cid === res.cid);
        if (found) found.nextLabel = res.next_label;
      }
      if (session.screen === 'summary') renderStage();
    }
  };

  const api = {
    isOpen() {
      const layer = document.getElementById('bb-study-layer');
      return !!(session && layer && !layer.classList.contains('hidden'));
    },
    speakWord() {
      const it = (session && session.revisitItem) || currentItem();
      if (it) speak(it.card.speak || it.card.word, it.card.word_audio_url);
    },
    speakExample() {
      const it = (session && session.revisitItem) || currentItem();
      if (it && it.card.example_en) speak(it.card.example_en, it.card.ex_audio_url);
    },
    speakText(txt) { speak(txt); },

    // Default un-dotted: click word -> expand syllables & speak; click again -> collapse WITHOUT speaking!
    toggleSyllables() {
      if (!session) return;
      const it = session.revisitItem || currentItem();
      if (!it) return;
      session.showSyllables = !session.showSyllables;
      const wEl = document.getElementById('bbs-word-text');
      if (wEl) {
        wEl.innerHTML = session.showSyllables
          ? fmtSyl(it.card.syllables || it.card.word)
          : esc(it.card.word);
      }
      if (session.showSyllables) {
        speak(it.card.speak || it.card.word, it.card.word_audio_url);
      }
    },

    dismissDotsTip(ev) {
      if (ev) ev.stopPropagation();
      document.getElementById('bbs-dots-tip')?.remove();
      if (session) {
        session.prefs.learn_dots_tip_dismissed = true;
        session.dotTipMsg = '';
      }
      pycmd('bubei:dismiss_learn_dots_tip');
    },
    dismissSkipTip(ev) {
      if (ev) ev.stopPropagation();
      if (session) session.showSkipTip = false;
      document.getElementById('bbs-skip-tip')?.remove();
    },
    goPrefsFromTip() {
      api.exitToHome();
      setTimeout(() => window.bbOpenPanel && window.bbOpenPanel('prefs'), 360);
    },
    setTab(t) {
      if (!session) return;
      hideSynPop();
      session.curTab = t;
      session.editingNote = false;
      session._animMode = 'tab';
      renderStage();
      session._animMode = 'none';
    },
    stepTab(delta) {
      if (!session || session.phase !== 'detail') return;
      const order = ['col', 'deriv', 'syn', 'note'];
      const idx = order.indexOf(session.curTab);
      session.curTab = order[(idx + delta + order.length) % order.length];
      session.editingNote = false;
      hideSynPop();
      session._animMode = 'tab';
      renderStage();
      session._animMode = 'none';
    },
    openNoteEdit() {
      if (!session) return;
      pycmd('bubei:ime_lock:0');
      session.curTab = 'note';
      session.editingNote = true;
      renderStage();
    },
    onFullscreenNoteInput(ta) {
      const cnt = document.getElementById('bbs-fn-cnt');
      if (cnt && ta) cnt.textContent = `${(ta.value || '').length}/1000`;
    },
    cancelFullscreenNote() {
      if (!session) return;
      session.editingNote = false;
      session.quickNoteOpen = false;
      renderStage();
    },
    saveFullscreenNote() {
      const it = currentItem();
      const ta = document.getElementById('bbs-fn-ta') || document.getElementById('bbs-note-ta') || document.getElementById('bbs-qnote-ta');
      if (!it || !ta) return;
      it.card.note = ta.value.trim();
      session.editingNote = false;
      session.quickNoteOpen = false;
      session.curTab = 'note';
      pycmd('bubei:save_note:' + it.card.nid + ':' + encodeURIComponent(it.card.note));
      renderStage();
      if (window.bbToast) window.bbToast('笔记已保存');
    },
    saveNote() {
      api.saveFullscreenNote();
    },
    openQuickNote() {
      if (!session || !isQuizRevealPhase(session.phase)) return;
      clearTimeout(rightQuizTimer);
      pycmd('bubei:ime_lock:0');
      session.quizHold = true;
      session._quizPinTs = Date.now();
      session.quickNoteOpen = true;
      renderStage();
    },
    closeQuickNote() {
      api.cancelFullscreenNote();
    },
    saveQuickNote() {
      api.saveFullscreenNote();
    },
    toggleStar() {
      const it = currentItem();
      if (!it) return;
      it.card.starred = !it.card.starred;
      pycmd('bubei:toggle_star:' + it.card.nid);
      renderStage();
      if (window.bbToast) window.bbToast(it.card.starred ? '已收藏到生词本 ★' : '已取消收藏');
    },
    toggleInlineSpell() {
      if (!session || session.screen !== 'card') return;
      session.inlineSpellOpen = !session.inlineSpellOpen;
      pycmd('bubei:ime_lock:' + (session.inlineSpellOpen ? '1' : '0'));
      renderStage();
    },
    markMastered() {
      const it = currentItem();
      if (!it || !session) return;
      if (session.queue[0] === it) session.queue.shift();
      if (!it.pendingCommit) session.doneCount += 1;
      it.pendingCommit = false;
      it.nextLabel = '已标熟';
      session.completed.push(it);
      pycmd('bubei:master_round_card:' + it.card.cid);
      persistRoundProgress();
      if (window.bbToast) window.bbToast('已标熟，后续不再安排复习');
      startCurrentCard();
    },

    // ---- Learn Pass 2 Hint Button ----
    revealCtxHint() {
      if (!session || session.phase !== 'learn_ctx') return;
      session.ctxHintShown = true;
      renderStage();
    },

    // ---- 4-Choice Quiz Handlers (In-place CSS transition + reading pause + double-click pin!) ----
    onChoiceClick(idx) {
      if (!session) return;
      const it = currentItem();
      const opt = session.choices && session.choices[idx];
      if (!it || !opt) return;

      // 1) First click: trigger smooth in-place card animation + comfortable reading pause!
      if (session.phase === 'quiz') {
        session.quizHold = false;
        session._quizPinTs = 0;
        if (opt.isCorrect) {
          if (session.mode === 'learn') {
            it.streak = 1;
            session.dotTipMsg = '答对 1 次，连续答对 3 次完成本词学习';
          }
          session.revealAction = 'quiz_ok';
          session.rightQuizIdx = idx;
          session.wrongQuizIdx = -1;
          session.phase = 'quiz_right';
          applyQuizRevealInPlace(-1);
          clearTimeout(rightQuizTimer);
          rightQuizTimer = setTimeout(() => {
            if (session && session.phase === 'quiz_right' && !session.quizHold && !session.quickNoteOpen) {
              enterDetailPhase(it, session.mode === 'learn');
            }
          }, 950);
        } else {
          if (session.mode === 'learn') it.streak = 0;
          it.hadMistake = true;
          session.revealAction = 'quiz_wrong';
          session.wrongQuizIdx = idx;
          session.phase = 'quiz_wrong';
          applyQuizRevealInPlace(idx);
          clearTimeout(rightQuizTimer);
          rightQuizTimer = setTimeout(() => {
            if (session && session.phase === 'quiz_wrong' && !session.quizHold && !session.quickNoteOpen) {
              enterDetailPhase(it, false);
            }
          }, 1200);
        }
        return;
      }

      // 2) Second click during animation/pause (= double-click!): pin page WITHOUT interrupting animation,
      //    swap bottom 「看答案」 -> 「继续」 so ONLY 「继续」 enters next page!
      if (isQuizRevealPhase(session.phase)) {
        if (!session.quizHold) {
          pinQuizReveal();
          return;
        }
        // 3) Already pinned: clicking revealed word cards pronounces them immediately (never advances!)
        if (Date.now() - (session._quizPinTs || 0) < 120) return;
        const isRevealedCard = opt.isCorrect || (session.phase === 'quiz_wrong' && idx === session.wrongQuizIdx);
        if (isRevealedCard && opt.word) {
          speak(opt.word);
        }
      }
    },
    pickChoice(idx) {
      api.onChoiceClick(idx);
    },
    continueAfterQuizHold() {
      if (!session || !isQuizRevealPhase(session.phase) || !session.quizHold) return;
      const it = currentItem();
      if (!it) return;
      const badgeAnim = (session.phase === 'quiz_right' && session.mode === 'learn');
      enterDetailPhase(it, badgeAnim);
    },
    continueAfterWrongQuiz() {
      api.continueAfterQuizHold();
    },
    giveUpQuiz() {
      if (!session || session.phase !== 'quiz') return;
      const it = currentItem();
      if (!it) return;
      if (session.mode === 'learn') it.streak = 0;
      it.hadMistake = true;
      session.revealAction = 'show_ans';
      session.wrongQuizIdx = -1;
      session.quizHold = false;
      session._quizPinTs = 0;
      session.phase = 'quiz_giveup';
      applyQuizRevealInPlace(-1);
      clearTimeout(rightQuizTimer);
      rightQuizTimer = setTimeout(() => {
        if (session && session.phase === 'quiz_giveup' && !session.quizHold && !session.quickNoteOpen) {
          enterDetailPhase(it, false);
        }
      }, 950);
    },

    // ---- Learn Pass 2 & Pass 3 Binary Handlers ----
    chooseLearnBinary(kind) {
      if (!session || (session.phase !== 'learn_ctx' && session.phase !== 'learn_final')) return;
      const it = currentItem();
      if (!it) return;
      let pop = false;
      if (kind === 'know') {
        it.streak = Math.min(3, (it.streak || 0) + 1);
        session.revealAction = 'know';
        pop = true;
        if (it.streak >= 3) {
          session.doneCount += 1;
          it.pendingCommit = true;
          session.dotTipMsg = '本词学习完成，已进入复习队列';
        } else {
          session.dotTipMsg = '连续答对 2 次，再答对 1 次就学完本词啦';
        }
      } else {
        it.streak = 0;
        it.hadMistake = true;
        it.pendingCommit = false;
        session.revealAction = 'forgot';
        session.dotTipMsg = '答对次数已清零，还需连续答对 3 次';
      }
      enterDetailPhase(it, pop);
    },

    // ---- Review English -> Chinese Recall ----
    chooseReviewRecall(kind) {
      if (!session || session.phase !== 'recall') return;
      const it = currentItem();
      if (!it) return;
      session.revealAction = kind;
      let pop = false;
      if (it.reviewStage === 'initial') {
        if (kind === 'know') {
          session.doneCount += 1;
          it.pendingCommit = true;
          pop = true;
        } else if (kind === 'fuzzy') {
          it.hadFuzzy = true;
        } else {
          it.hadMistake = true;
        }
      } else {
        if (kind === 'fuzzy') it.hadFuzzy = true;
        else if (kind === 'forgot') it.hadMistake = true;
      }
      enterDetailPhase(it, pop);
    },

    // ---- Review Final Return: 看中文想英文 ----
    chooseCnToEn(kind) {
      if (!session || session.phase !== 'cn_to_en') return;
      const it = currentItem();
      if (!it) return;
      session.revealAction = kind;
      let pop = false;
      if (kind === 'know') {
        session.doneCount += 1;
        it.pendingCommit = true;
        pop = true;
      } else if (kind === 'fuzzy') {
        it.hadFuzzy = true;
      } else {
        it.hadMistake = true;
      }
      enterDetailPhase(it, pop);
    },

    // ---- Detail Page: In-Place "记错了 [E]" ----
    markMisremembered() {
      if (!session || session.phase !== 'detail') return;
      const it = currentItem();
      if (!it) return;

      if (it.pendingCommit) {
        session.doneCount = Math.max(0, session.doneCount - 1);
        it.pendingCommit = false;
      }
      it.hadMistake = true;
      session.revealAction = 'misremembered';

      if (session.mode === 'learn') {
        it.streak = 0;
        session.dotTipMsg = '答对次数已清零，还需连续答对 3 次';
        if (window.bbToast) window.bbToast('答对次数已清零，还需连续答对 3 次');
      } else {
        if (it.reviewStage === 'initial') {
          if (window.bbToast) window.bbToast('已改为「忘记了」');
        } else {
          if (window.bbToast) window.bbToast('已改为「不认识」');
        }
      }
      renderStage();
    },

    nextFromDetail() {
      if (!session || session.phase !== 'detail') return;
      hideSynPop();
      if (session.revisitItem) {
        session.revisitItem = null;
        session.phase = session._savedPhase || 'recall';
        session._savedPhase = '';
        session.showSyllables = false;
        markPhaseEnter();
        renderStage();
        return;
      }
      const it = currentItem();
      if (!it) return;
      if (!session.visitedHistory) session.visitedHistory = [];
      session.visitedHistory.push({ card: it.card, streak: it.streak, reviewStage: it.reviewStage, pendingCommit: it.pendingCommit });
      if (session.visitedHistory.length > 30) session.visitedHistory.shift();
      finalizeDetailOrWrongItem(it);
      startCurrentCard();
    },
    revisitPrevCard() {
      if (!session || session.screen !== 'card') return;
      if (session.revisitItem) {
        api.nextFromDetail();
        return;
      }
      if (!session.visitedHistory || !session.visitedHistory.length) {
        if (window.bbToast) window.bbToast('已是本轮第一个词');
        return;
      }
      hideSynPop();
      clearTimeout(rightQuizTimer);
      session._savedPhase = session.phase;
      session.revisitItem = session.visitedHistory[session.visitedHistory.length - 1];
      session.phase = 'detail';
      session.showSyllables = false;
      markPhaseEnter();
      renderStage();
      if (session.revisitItem && session.revisitItem.card) {
        speak(session.revisitItem.card.speak || session.revisitItem.card.word, session.revisitItem.card.word_audio_url);
      }
    },
    toggleMoreMenu(ev) {
      if (ev) ev.stopPropagation();
      const pop = document.getElementById('bbs-more-pop');
      if (pop) pop.classList.toggle('hidden');
    },
    quickTogglePref(key) {
      if (!session || !session.prefs) return;
      if (key === 'auto_audio') {
        const nextVal = !(session.prefs.auto_audio !== false);
        session.prefs.auto_audio = nextVal;
        pycmd('bubei:toggle_auto_audio:' + (nextVal ? '1' : '0'));
        if (window.bbToast) window.bbToast(nextVal ? '已开启自动发音' : '已关闭自动发音');
      } else if (key === 'auto_example_audio') {
        const nextVal = !session.prefs.auto_example_audio;
        session.prefs.auto_example_audio = nextVal;
        pycmd('bubei:toggle_auto_example_audio:' + (nextVal ? '1' : '0'));
        if (window.bbToast) window.bbToast(nextVal ? '已开启例句自动发音' : '已关闭例句自动发音');
      }
      renderStage();
    },
    openCurrentWordDict() {
      if (!session) return;
      const it = session.revisitItem || currentItem();
      if (!it || !it.card) return;
      const w = String(it.card.word || '').split('=')[0].trim();
      hideSynPop();
      document.getElementById('bbs-more-pop')?.classList.add('hidden');
      if (w && window.bbOpenSearchWithWord) window.bbOpenSearchWithWord(w);
    },
    openWordFullDetail(word) {
      hideSynPop();
      if (word && window.bbOpenSearchWithWord) {
        window.bbOpenSearchWithWord(word);
      }
    },

    // ---- Universal Word Lookup Popover (Click any word in example / collocation / synonym!) ----
    openWordPop(ev, word, el) {
      if (ev) ev.stopPropagation();
      const pop = document.getElementById('bbs-syn-pop');
      if (!pop || !el || !word) return;
      document.querySelectorAll('.bbs-syn-word.selected').forEach(x => x.classList.remove('selected'));
      document.querySelectorAll('.bbs-tap-word.active').forEach(x => x.classList.remove('active'));
      if (el.classList.contains('bbs-tap-word')) el.classList.add('active');
      else el.classList.add('selected');
      pendingSynWord = word;

      const layerEl = document.getElementById('bb-study-layer');
      const lRect = layerEl ? layerEl.getBoundingClientRect() : { left: 0, top: 0 };
      const rect = el.getBoundingClientRect();
      const popW = 286;
      const viewW = layerEl ? layerEl.clientWidth : window.innerWidth;
      const viewH = layerEl ? layerEl.clientHeight : window.innerHeight;
      let left = (rect.left - lRect.left) - 14;
      if (left + popW > viewW - 16) left = viewW - popW - 16;
      if (left < 16) left = 16;
      let top = (rect.bottom - lRect.top) + 8;
      if (top + 210 > viewH - 16) top = Math.max(16, (rect.top - lRect.top) - 196);
      pop.style.left = left + 'px';
      pop.style.top = top + 'px';
      pop.classList.remove('hidden');

      renderSynPopContent(pop, word, null, false);
      speak(word);
      pycmd('bubei:dict_detail:' + encodeURIComponent(JSON.stringify({ word, target: 'syn' })));
    },
    openSynPop(ev, word, el) {
      api.openWordPop(ev, word, el);
    },
    expandSynPop() {
      const pop = document.getElementById('bbs-syn-pop');
      if (!pop) return;
      try {
        const d = JSON.parse(pop.dataset.detail || '{}');
        renderSynPopContent(pop, d.word || pendingSynWord, d, true);
      } catch (_) {}
    },
    addSynWord(word) {
      const pop = document.getElementById('bbs-syn-pop');
      let d = { word };
      try { d = JSON.parse((pop && pop.dataset.detail) || '{}'); } catch (_) {}
      pycmd('bubei:dict_add_word:' + encodeURIComponent(JSON.stringify(d)));
      const star = pop && pop.querySelector('.bbs-syn-pop-star');
      if (star) { star.textContent = '★'; star.classList.add('on'); }
    },

    // ---- Post-Round Gate, Minimalist Spelling & 小结 ----
    skipGateToSummary() {
      if (!session) return;
      if (session.mode === 'review' && session.prefs.post_review_spelling) {
        pycmd('bubei:record_spelling_skip');
        session.prefs.spelling_skip_count = (session.prefs.spelling_skip_count || 0) + 1;
      }
      session.screen = 'summary';
      markScreenEnter();
      session._animMode = 'screen';
      renderStage();
      session._animMode = 'none';
    },
    startSpelling(scope) {
      if (!session || spellEnterTimer) return;
      const source = (scope === 'mistakes')
        ? session.completed.filter(it => it.hadMistake || it.hadFuzzy)
        : session.completed;
      const list = (source.length ? source : session.completed).map(it => ({ card: it.card }));
      if (!list.length) {
        pycmd('bubei:ime_lock:0');
        session.screen = 'summary';
        markScreenEnter();
        renderStage();
        return;
      }
      stopAudio();
      clearTimeout(spellFinishTimer);
      spellFinishTimer = null;
      const enterNow = () => {
        spellEnterTimer = null;
        if (!session) return;
        const stageEl = document.getElementById('bbs-stage');
        if (stageEl) stageEl.classList.remove('bbs-stage-out');
        session.screen = 'spelling';
        markScreenEnter();
        session.spelling = {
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
        };
        pycmd('bubei:ime_lock:1');
        preloadSpellingCards();
        session._animMode = 'screen';
        renderStage();
        session._animMode = 'none';
        const firstCard = list[0] && list[0].card;
        if (firstCard) {
          speak(firstCard.speak || firstCard.word, firstCard.word_audio_url);
        }
      };

      const stageEl = document.getElementById('bbs-stage');
      if (stageEl && (session.screen === 'gate' || session.screen === 'summary')) {
        stageEl.classList.remove('bbs-stage-out');
        void stageEl.offsetWidth;
        stageEl.classList.add('bbs-stage-out');
        spellEnterTimer = setTimeout(enterNow, 170);
      } else {
        enterNow();
      }
    },
    toggleSpellStar() {
      if (!session || !session.spelling || !session.spelling.items.length) return;
      const c = session.spelling.items[session.spelling.curIdx].card;
      c.starred = !c.starred;
      pycmd('bubei:toggle_star:' + c.nid);
      renderStage();
    },
    spellHint() {
      if (!session || !session.spelling || !session.spelling.items.length) return;
      const sp = session.spelling;
      const cur = sp.items[sp.curIdx];
      sp.hintShown = true;
      speak(cur.card.speak || cur.card.word, cur.card.word_audio_url);
      renderStage();
    },
    requestQuitSpelling() {
      if (!session || !session.spelling) return;
      session.spelling.confirmQuit = true;
      markPhaseEnter();
      renderStage();
    },
    cancelQuitSpelling() {
      if (!session || !session.spelling) return;
      session.spelling.confirmQuit = false;
      markPhaseEnter();
      renderStage();
    },
    confirmQuitSpelling() {
      if (!session) return;
      clearTimeout(spellEnterTimer);
      spellEnterTimer = null;
      clearTimeout(spellFinishTimer);
      spellFinishTimer = null;
      const stageEl = document.getElementById('bbs-stage');
      if (stageEl) stageEl.classList.remove('bbs-stage-out');
      pycmd('bubei:ime_lock:0');
      session.spelling = null;
      session.screen = 'summary';
      markScreenEnter();
      session._animMode = 'screen';
      renderStage();
      session._animMode = 'none';
    },
    onSpellingInput(inp) {
      if (!session || !session.spelling) return;
      session.spelling.inputVal = inp ? inp.value : '';
    },
    clearWrongSpelling(initialChar) {
      if (!session || !session.spelling || session.spelling.finishing) return;
      const sp = session.spelling;
      const cur = sp.items[sp.curIdx];
      if (!cur) return;
      cur.passed = false;
      sp.phase = 'typing';
      sp.justWrong = false;
      sp.inputVal = initialChar || '';
      markPhaseEnter();
      renderStage();
    },
    focusSpellingEdit() {
      if (!session || !session.spelling || session.spelling.finishing) return;
      const sp = session.spelling;
      const cur = sp.items[sp.curIdx];
      if (!cur) return;
      cur.passed = false;
      sp.phase = 'typing';
      sp.justWrong = false;
      markPhaseEnter();
      renderStage();
    },
    stepSpellingWord(delta) {
      if (!session || !session.spelling || session.spelling.finishing) return;
      const sp = session.spelling;
      const pending = [];
      for (let k = 0; k < sp.total; k++) {
        if (!sp.items[k].passed) pending.push(k);
      }
      if (!pending.length) {
        api.confirmQuitSpelling();
        return;
      }
      // Do NOT call stopAudio() here — let the previous spelling word finish speaking in full!
      if (pending.length === 1) {
        const onlyIdx = pending[0];
        const cur = sp.items[onlyIdx];
        sp.curIdx = onlyIdx;
        cur.visitHadMistake = false;
        sp.phase = 'typing';
        sp.inputVal = '';
        sp.hintShown = false;
        sp.slideDir = '';
        sp.outgoingHtml = '';
        sp.justWrong = false;
        markPhaseEnter();
        renderStage();
        return;
      }
      // Snapshot current word stage so it truly glides across the full viewport while next glides in
      let outHtml = '';
      const activeStage = document.getElementById('bbs-sp-active-stage');
      if (activeStage) {
        const clone = activeStage.cloneNode(true);
        const cloneInp = clone.querySelector('#bbs-sp-input');
        if (cloneInp) {
          const fake = document.createElement('div');
          fake.className = 'bbs-sp-bare-input';
          fake.textContent = cloneInp.value || '';
          cloneInp.replaceWith(fake);
        }
        clone.querySelectorAll('.err-shake, .fade-in').forEach(el => {
          el.classList.remove('err-shake', 'fade-in');
        });
        clone.querySelectorAll('[id]').forEach(el => el.removeAttribute('id'));
        outHtml = clone.innerHTML;
      }
      let nextIdx = sp.curIdx;
      for (let step = 1; step <= sp.total; step++) {
        const cand = (sp.curIdx + delta * step + sp.total * 2) % sp.total;
        if (!sp.items[cand].passed) {
          nextIdx = cand;
          break;
        }
      }
      sp.curIdx = nextIdx;
      const nxt = sp.items[nextIdx];
      nxt.visitHadMistake = false;
      sp.phase = 'typing';
      sp.inputVal = '';
      sp.hintShown = false;
      sp.outgoingHtml = outHtml;
      sp.slideDir = delta >= 0 ? 'next' : 'prev';
      sp.justWrong = false;
      markPhaseEnter();
      renderStage();
      // Auto-pronounce the new spelling word ONLY (never the example sentence)
      speak(nxt.card.speak || nxt.card.word, nxt.card.word_audio_url);
    },
    confirmOrNextSpelling() {
      if (!session || !session.spelling) return;
      const sp = session.spelling;
      if (sp.finishing) return;
      if (sp.phase === 'typing') {
        api.checkSpellingSubmit();
      } else if (sp.phase === 'correct') {
        const doneCount = sp.items.filter(x => x.passed).length;
        if (doneCount >= sp.total) {
          clearTimeout(spellFinishTimer);
          spellFinishTimer = null;
          pycmd('bubei:ime_lock:0');
          const firstRight = sp.items.filter(x => !x.everMistake).length;
          session.spelling = null;
          session.screen = 'summary';
          markScreenEnter();
          session._animMode = 'screen';
          if (window.bbToast) window.bbToast(`拼写完成 · 一次拼对 ${firstRight}/${sp.total} 词`);
          renderStage();
          session._animMode = 'none';
        } else {
          api.stepSpellingWord(1);
        }
      } else if (sp.phase === 'wrong') {
        api.clearWrongSpelling('');
      }
    },
    checkSpellingSubmit() {
      if (!session || !session.spelling || !session.spelling.items.length) return;
      const sp = session.spelling;
      if (sp.finishing) return;
      const inp = document.getElementById('bbs-sp-input');
      const val = inp ? inp.value : sp.inputVal;
      sp.inputVal = val;
      const cur = sp.items[sp.curIdx];
      // Speak ONLY on Enter/Submit (regardless of right or wrong)
      speak(cur.card.speak || cur.card.word, cur.card.word_audio_url);
      markPhaseEnter();
      if (matchesSpelling(val, cur.card.word)) {
        if (!cur.visitHadMistake) {
          cur.passed = true;
        }
        sp.phase = 'correct';
        sp.justWrong = false;
        const doneCount = sp.items.filter(x => x.passed).length;
        if (doneCount >= sp.total) {
          sp.finishing = true;
          renderStage();
          clearTimeout(spellFinishTimer);
          spellFinishTimer = setTimeout(() => {
            spellFinishTimer = null;
            if (!session || session.screen !== 'spelling' || session.spelling !== sp) return;
            pycmd('bubei:ime_lock:0');
            const firstRight = sp.items.filter(x => !x.everMistake).length;
            session.spelling = null;
            session.screen = 'summary';
            markScreenEnter();
            session._animMode = 'screen';
            if (window.bbToast) window.bbToast(`拼写完成 · 一次拼对 ${firstRight}/${sp.total} 词`);
            renderStage();
            session._animMode = 'none';
          }, 650);
          return;
        }
        renderStage();
      } else {
        cur.visitHadMistake = true;
        cur.everMistake = true;
        cur.passed = false;
        sp.phase = 'wrong';
        sp.justWrong = true;
        renderStage();
      }
    },
    toggleSummaryAllMeanings() {
      if (!session) return;
      session.summaryShowAllMeanings = !session.summaryShowAllMeanings;
      renderStage();
    },
    toggleSummaryRow(cid) {
      if (!session) return;
      const found = session.completed.find(x => x.card.cid === cid);
      if (found) speak(found.card.speak || found.card.word);
      session.summaryExpandedCid = (session.summaryExpandedCid === cid) ? null : cid;
      renderStage();
    },
    toggleSummaryStar(cid) {
      if (!session) return;
      const found = session.completed.find(x => x.card.cid === cid);
      if (!found) return;
      found.card.starred = !found.card.starred;
      pycmd('bubei:toggle_star:' + found.card.nid);
      renderStage();
    },
    continueOrHome() {
      if (!session) return;
      if (session.screen === 'summary' && isScreenCooling(650)) return;
      const isLearn = session.mode === 'learn';
      const rem = isLearn ? session.liveNewCount : session.liveDueReview;
      if (rem > 0) {
        pycmd('bubei:start_round:' + session.mode);
      } else {
        api.exitToHome();
      }
    },
    getPullSearchState() {
      if (!api.isOpen() || !session) return { mode: 'none' };
      if (session.screen !== 'card' || session.editingNote || session.quickNoteOpen || session.inlineSpellOpen) {
        return { mode: 'none' };
      }
      const it = currentItem();
      if (!it || !it.card) return { mode: 'none' };
      if (session.phase === 'detail') {
        const w = String(it.card.word || '').split('=')[0].trim();
        return { mode: 'allow', word: w };
      }
      return { mode: 'blocked', reason: '答题后可下拉查词' };
    },
    exitToHome() {
      pycmd('bubei:ime_lock:0');
      clearTimeout(rightQuizTimer);
      clearTimeout(audioDeferTimer);
      clearTimeout(spellEnterTimer);
      clearTimeout(spellFinishTimer);
      spellEnterTimer = null;
      spellFinishTimer = null;
      audioDeferTimer = null;
      const stageEl = document.getElementById('bbs-stage');
      if (stageEl) stageEl.classList.remove('bbs-stage-out');
      cancelPendingOpenClose();
      hideSynPop();
      stopAudio();
      // If user already passed/decided the current word (on detail/quiz_wrong/quiz_right) and exits early,
      // finalize & persist it right now so re-entering NEVER starts over on that word!
      if (session && session.screen === 'card') {
        const it = currentItem();
        if (it && (session.phase === 'detail' || isQuizRevealPhase(session.phase))) {
          finalizeDetailOrWrongItem(it);
        } else {
          persistRoundProgress();
        }
      }
      const layer = document.getElementById('bb-study-layer');
      const home = document.getElementById('bubei-home');
      if (home) home.classList.remove('bb-study-pushed');
      session = null;
      if (layer) {
        layer.classList.remove('open');
        const finishClose = () => {
          cancelPendingOpenClose();
          layer.classList.add('hidden');
          pycmd('bubei:refresh_home');
        };
        closeEndHandler = (ev) => {
          if (ev && ev.target === layer && ev.propertyName === 'transform') {
            finishClose();
          }
        };
        layer.addEventListener('transitionend', closeEndHandler);
        closeLayerTimer = setTimeout(finishClose, 380);
      } else {
        pycmd('bubei:refresh_home');
      }
    },

    handleKey(e) {
      return api.onKey(e);
    },
    onKey(e) {
      if (!api.isOpen()) return false;
      const tag = (document.activeElement && document.activeElement.tagName) || '';

      if (session.screen === 'card' && (session.editingNote || session.quickNoteOpen)) {
        if (e.key === 'Escape') { e.preventDefault(); api.cancelFullscreenNote(); return true; }
        if (e.altKey && e.code === 'KeyS') { e.preventDefault(); api.saveFullscreenNote(); return true; }
        return true;
      }

      if (tag === 'TEXTAREA') {
        if (e.key === 'Escape') {
          e.preventDefault();
          api.cancelFullscreenNote();
        }
        return true;
      }

      // Gate screen shortcuts (with cooldown to prevent accidental double-Enter)
      if (session.screen === 'gate') {
        if (e.repeat) { e.preventDefault(); return true; }
        if (e.key === 'Escape') { e.preventDefault(); api.skipGateToSummary(); return true; }
        if (isScreenCooling(800)) {
          if (e.key === 'Enter' || e.key === ' ') e.preventDefault();
          return true;
        }
        if (e.altKey && e.code === 'Enter') { e.preventDefault(); api.startSpelling('mistakes'); return true; }
        if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); api.startSpelling('all'); return true; }
        return true;
      }

      // Minimalist Spelling shortcuts (instant Enter progression; finishing transition locked)
      if (session.screen === 'spelling') {
        const sp = session.spelling;
        if (sp && sp.finishing) {
          if (e.key === 'Escape') { e.preventDefault(); api.confirmQuitSpelling(); }
          else if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); }
          return true;
        }
        if (sp && sp.confirmQuit) {
          if (e.repeat) { e.preventDefault(); return true; }
          if (e.key === 'Escape') { e.preventDefault(); api.cancelQuitSpelling(); }
          else if (e.key === 'Enter') { e.preventDefault(); api.confirmQuitSpelling(); }
          return true;
        }
        if (e.altKey && e.code === 'KeyT') { e.preventDefault(); if (!e.repeat) api.spellHint(); return true; }
        if (e.key === 'Escape') { e.preventDefault(); if (!e.repeat) api.requestQuitSpelling(); return true; }
        if (e.key === 'Enter') {
          e.preventDefault();
          if (e.repeat) return true;
          api.confirmOrNextSpelling();
          return true;
        }

        if (sp && sp.phase === 'wrong') {
          if (e.key === ' ' || e.key === 'Backspace') {
            e.preventDefault();
            if (e.repeat) return true;
            api.clearWrongSpelling('');
            return true;
          }
          if (!e.metaKey && !e.ctrlKey && !e.altKey && /^[a-zA-Z]$/.test(e.key)) {
            e.preventDefault();
            api.clearWrongSpelling(e.key);
            return true;
          }
          if (e.key === 'ArrowLeft') { e.preventDefault(); if (!e.repeat) api.stepSpellingWord(-1); return true; }
          if (e.key === 'ArrowRight') { e.preventDefault(); if (!e.repeat) api.stepSpellingWord(1); return true; }
          return true;
        }

        if (sp && sp.phase === 'correct') {
          if (e.key === ' ') {
            e.preventDefault();
            if (e.repeat) return true;
            api.clearWrongSpelling('');
            return true;
          }
          if (e.key === 'Backspace') {
            e.preventDefault();
            sp.items[sp.curIdx].passed = false;
            sp.phase = 'typing';
            sp.inputVal = sp.inputVal.slice(0, -1);
            markPhaseEnter();
            renderStage();
            return true;
          }
          if (!e.metaKey && !e.ctrlKey && !e.altKey && /^[a-zA-Z]$/.test(e.key)) {
            e.preventDefault();
            api.clearWrongSpelling(e.key);
            return true;
          }
          if (e.key === 'ArrowLeft') { e.preventDefault(); if (!e.repeat) api.stepSpellingWord(-1); return true; }
          if (e.key === 'ArrowRight') { e.preventDefault(); if (!e.repeat) api.stepSpellingWord(1); return true; }
          return true;
        }

        if (e.key === 'ArrowLeft' && (!sp || !sp.inputVal || e.altKey)) {
          e.preventDefault(); if (!e.repeat) api.stepSpellingWord(-1); return true;
        }
        if (e.key === 'ArrowRight' && (!sp || !sp.inputVal || e.altKey)) {
          e.preventDefault(); if (!e.repeat) api.stepSpellingWord(1); return true;
        }
        return true;
      }

      // Summary "小结" shortcuts (850ms anti-misclick cooldown after entering summary!)
      if (session.screen === 'summary') {
        if (e.repeat) { e.preventDefault(); return true; }
        if (e.key === 'Escape') { e.preventDefault(); api.exitToHome(); return true; }
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          if (isScreenCooling(850)) return true;
          api.continueOrHome();
          return true;
        }
        if (e.key.toLowerCase() === 'f') {
          e.preventDefault();
          if (isScreenCooling(500)) return true;
          api.startSpelling('all');
          return true;
        }
        if (e.key.toLowerCase() === 'e') { e.preventDefault(); api.toggleSummaryAllMeanings(); return true; }
        return true;
      }

      if (tag === 'INPUT') {
        if (document.activeElement.id === 'bbs-inline-spell-in') {
          if (e.key === 'Enter') {
            e.preventDefault();
            const inp = document.activeElement;
            const hint = document.getElementById('bbs-inline-spell-hint');
            const it = currentItem();
            if (it && matchesSpelling(inp.value, it.card.word)) {
              inp.classList.remove('err'); inp.classList.add('ok');
              if (hint) hint.textContent = '拼写正确 ✓（已自动忽略大小写、符号与数字）';
              inp.blur();
            } else if (it) {
              inp.classList.remove('ok'); inp.classList.add('err');
              if (hint) hint.textContent = '拼写有误，正确答案：' + it.card.word;
            }
          } else if (e.key === 'Escape') {
            e.preventDefault();
            api.toggleInlineSpell();
          }
          return true;
        }
        return true;
      }

      if (e.altKey && e.code === 'Space') {
        e.preventDefault();
        if (!e.repeat) api.revisitPrevCard();
        return true;
      }
      if (e.metaKey || e.ctrlKey || e.altKey) return false;
      if (e.repeat) { e.preventDefault(); return true; }
      const k = e.key.toLowerCase();

      if (e.key === 'Escape') {
        e.preventDefault();
        const more = document.getElementById('bbs-more-pop');
        if (more && !more.classList.contains('hidden')) {
          more.classList.add('hidden');
          return true;
        }
        const pop = document.getElementById('bbs-syn-pop');
        if (pop && !pop.classList.contains('hidden')) {
          hideSynPop();
          return true;
        }
        if (session.revisitItem) {
          api.nextFromDetail();
          return true;
        }
        api.exitToHome();
        return true;
      }

      // Global study card shortcuts
      if (k === 'v' && session.phase !== 'cn_to_en') { e.preventDefault(); api.speakWord(); return true; }
      if (k === 'c') { e.preventDefault(); api.toggleStar(); return true; }
      if (k === 'f') { e.preventDefault(); api.toggleInlineSpell(); return true; }
      if (k === 'd' && (session.phase === 'detail' || isQuizRevealPhase(session.phase))) { e.preventDefault(); api.openCurrentWordDict(); return true; }
      if (e.key === 'Delete' || e.key === 'Backspace') { e.preventDefault(); if (!isPhaseCooling(380)) api.markMastered(); return true; }

      if (session.phase === 'quiz') {
        if (k === '1' || k === '2' || k === '3' || k === '4') {
          e.preventDefault();
          if (isPhaseCooling(380)) return true;
          api.onChoiceClick(parseInt(k, 10) - 1);
        } else if (e.key === ' ' || e.key === 'Enter') {
          e.preventDefault();
          if (isPhaseCooling(380)) return true;
          api.giveUpQuiz();
        }
        return true;
      }
      if (isQuizRevealPhase(session.phase)) {
        if (session.quizHold && (e.key === ' ' || e.key === 'Enter')) {
          e.preventDefault();
          if (isPhaseCooling(360)) return true;
          api.continueAfterQuizHold();
        } else if (!session.quizHold && (k === '1' || k === '2' || k === '3' || k === '4')) {
          e.preventDefault();
          api.onChoiceClick(parseInt(k, 10) - 1);
        } else if (k === 'n') {
          e.preventDefault();
          api.openQuickNote();
        }
        return true;
      }
      if (session.phase === 'learn_ctx') {
        if (k === 'q' || k === '3') { e.preventDefault(); if (!isPhaseCooling(380)) api.chooseLearnBinary('know'); }
        else if (k === 'e' || k === '1') { e.preventDefault(); if (!isPhaseCooling(380)) api.chooseLearnBinary('dontknow'); }
        else if (k === 't') { e.preventDefault(); api.revealCtxHint(); }
        return true;
      }
      if (session.phase === 'learn_final') {
        if (k === 'q' || k === '3') { e.preventDefault(); if (!isPhaseCooling(380)) api.chooseLearnBinary('know'); }
        else if (k === 'e' || k === '1') { e.preventDefault(); if (!isPhaseCooling(380)) api.chooseLearnBinary('dontknow'); }
        return true;
      }
      if (session.phase === 'recall') {
        if (k === 'q' || k === '3') { e.preventDefault(); if (!isPhaseCooling(380)) api.chooseReviewRecall('know'); }
        else if (k === 'w' || k === '2') { e.preventDefault(); if (!isPhaseCooling(380)) api.chooseReviewRecall('fuzzy'); }
        else if (k === 'e' || k === '1') { e.preventDefault(); if (!isPhaseCooling(380)) api.chooseReviewRecall('forgot'); }
        return true;
      }
      if (session.phase === 'cn_to_en') {
        if (k === 'q' || k === '3') { e.preventDefault(); if (!isPhaseCooling(380)) api.chooseCnToEn('know'); }
        else if (k === 'w' || k === '2') { e.preventDefault(); if (!isPhaseCooling(380)) api.chooseCnToEn('fuzzy'); }
        else if (k === 'e' || k === '1') { e.preventDefault(); if (!isPhaseCooling(380)) api.chooseCnToEn('forgot'); }
        return true;
      }
      if (session.phase === 'detail') {
        if (e.key === ' ' || e.key === 'Enter') {
          e.preventDefault();
          if (isPhaseCooling(420)) return true;
          api.nextFromDetail();
        }
        else if (k === 'e' && (session.revealAction === 'know' || session.revealAction === 'fuzzy')) {
          e.preventDefault();
          if (!isPhaseCooling(320)) api.markMisremembered();
        }
        else if (k === 's') { e.preventDefault(); api.speakExample(); }
        else if (k === 'j') { e.preventDefault(); api.stepTab(-1); }
        else if (k === 'k') { e.preventDefault(); api.stepTab(1); }
        else if (k === 'n') { e.preventDefault(); api.openNoteEdit(); }
        return true;
      }
      return true;
    },
  };

  // Study & Review click handler:
  // 1) Clicking any English word token (.bbs-tap-word) opens floating lookup card!
  // 2) Clicking blank area outside interactive controls immediately pronounces current word!
  document.addEventListener('click', function(e) {
    if (!api.isOpen() || !session) return;
    if (session.screen !== 'card') return;
    if (session.editingNote || session.quickNoteOpen || session.inlineSpellOpen) return;
    const sd = document.getElementById('bb-search-drawer');
    if (sd && !sd.classList.contains('hidden')) return;
    const stage = document.getElementById('bbs-stage');
    if (!stage || !stage.contains(e.target)) return;

    const tapWord = e.target.closest('.bbs-tap-word');
    if (tapWord && tapWord.dataset.w) {
      try {
        const sel = window.getSelection();
        if (sel && sel.toString().trim().length > 0) return;
      } catch (_) {}
      e.stopPropagation();
      api.openWordPop(e, tapWord.dataset.w, tapWord);
      return;
    }

    if (session.phase === 'cn_to_en') return;
    if (synPopJustDismissed) { synPopJustDismissed = false; return; }
    try {
      const sel = window.getSelection();
      if (sel && sel.toString().trim().length > 0) return;
    } catch (_) {}
    if (e.target.closest(
      'button, a, input, textarea, select, [onclick], ' +
      '.bbs-tap-word, .bbs-choice, .bbs-word, .bbs-phonetic-row, .bbs-col-row, .bbs-syn-word, ' +
      '.bbs-syn-pop, .bbs-more-wrap, .bbs-more-pop, .bbs-k-tab, .bbs-k-tool-pill, .bbs-modal-card, .bbs-dots-tip, .bbs-inline-spell'
    )) {
      return;
    }
    api.speakWord();
  });

  window._bbStudy = api;
})();
</script>
"""
