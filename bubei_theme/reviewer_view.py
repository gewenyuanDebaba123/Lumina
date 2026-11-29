# -*- coding: utf-8 -*-
"""
Immersive Study Screen (Reviewer) — Faithful to 不背单词's editorial layout,
left-aligned proportions, generous whitespace, velvety deep blurred wallpaper,
zero clunky button borders, and silky zero-reload Q/W/E -> Space/E animations.
"""

from __future__ import annotations

import html
import json
from typing import Any

from .state import get_current_wallpaper, load_user_state, lookup_rich_entry


def render_reviewer_head(addon_pkg: str) -> str:
    st = load_user_state()
    wp = get_current_wallpaper(st)
    wp_url = f"/_addons/{addon_pkg}/web/wallpapers/{wp['file']}"
    accent_label = "美 🔊" if st.get("accent", "uk") == "us" else "英 🔊"

    return f"""
<style id="bubei-reviewer-css">
:root {{
  --bb-ease: cubic-bezier(0.22, 1, 0.36, 1);
  --bb-teal: #2dd4bf;
  --bb-amber: #f59e0b;
  --bb-coral: #ef4444;
}}

*, *::before, *::after {{
  box-sizing: border-box;
}}

html, body, body.card, body.nightMode, body.night_mode {{
  margin: 0 !important;
  padding: 0 !important;
  width: 100% !important;
  height: 100% !important;
  overflow: hidden !important;
  background: #141821 !important;
  color: #ffffff !important;
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "PingFang SC",
               "Hiragino Sans GB", "Helvetica Neue", sans-serif !important;
  -webkit-font-smoothing: antialiased;
  -webkit-user-select: none;
}}

/* Permanent full-bleed velvety blurred photography backdrop (zero stretch, zero seams) */
#bbr-bg-img {{
  position: fixed;
  inset: 0;
  width: 100vw;
  height: 100vh;
  object-fit: cover;
  object-position: center center;
  filter: blur(66px) brightness(0.46) saturate(1.22);
  transform: scale(1.18);
  z-index: 0;
  pointer-events: none;
  transition: opacity 500ms var(--bb-ease);
}}
#bbr-bg-scrim {{
  position: fixed;
  inset: 0;
  z-index: 1;
  pointer-events: none;
  background:
    radial-gradient(ellipse 85% 70% at 35% 28%, rgba(255, 255, 255, 0.04) 0%, rgba(10, 12, 18, 0.34) 100%),
    linear-gradient(180deg, rgba(12, 15, 22, 0.24) 0%, rgba(12, 15, 22, 0.14) 50%, rgba(10, 13, 20, 0.56) 100%);
}}

#qa {{
  position: relative;
  z-index: 2;
  width: 100vw;
  height: 100vh;
  margin: 0 !important;
  padding: 0 !important;
  text-align: left !important;
}}

/* Full-screen stage */
.bbr-stage {{
  position: relative;
  width: 100vw;
  height: 100vh;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  opacity: 1;
  transform: translateY(0);
  transition: opacity 170ms var(--bb-ease), transform 190ms var(--bb-ease);
}}
.bbr-stage.entering {{
  animation: bbrCardEnter 260ms var(--bb-ease) both;
}}
.bbr-stage.leaving {{
  opacity: 0;
  transform: translateY(-8px);
}}

@keyframes bbrCardEnter {{
  from {{ opacity: 0; transform: translateY(10px); }}
  to   {{ opacity: 1; transform: translateY(0); }}
}}
@keyframes bbrRevealUp {{
  from {{ opacity: 0; transform: translateY(10px); }}
  to   {{ opacity: 1; transform: translateY(0); }}
}}
@keyframes bbrShimmer {{
  0%   {{ background-position: -200% 0; }}
  100% {{ background-position: 200% 0; }}
}}

/* Minimal floating top bar */
.bbr-top {{
  height: 54px;
  padding: 10px 22px 0 18px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-shrink: 0;
}}

.bbr-back-btn {{
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 6px 10px !important;
  margin: 0 !important;
  border-radius: 10px !important;
  border: none !important;
  background: transparent !important;
  box-shadow: none !important;
  color: rgba(255, 255, 255, 0.72) !important;
  font-size: 13px !important;
  font-weight: 500 !important;
  cursor: pointer;
  transition: color 160ms ease, background 160ms ease;
}}
.bbr-back-btn:hover {{
  color: #ffffff !important;
  background: rgba(255, 255, 255, 0.08) !important;
}}
.bbr-progress-txt {{
  font-variant-numeric: tabular-nums;
  letter-spacing: 0.02em;
}}

.bbr-tools {{
  display: flex;
  align-items: center;
  gap: 6px;
}}
.bbr-tool-btn {{
  display: inline-flex;
  align-items: center;
  gap: 5px;
  height: 30px;
  padding: 0 9px !important;
  margin: 0 !important;
  border-radius: 8px !important;
  border: none !important;
  background: transparent !important;
  box-shadow: none !important;
  color: rgba(255, 255, 255, 0.56) !important;
  font-size: 13px !important;
  font-weight: 500 !important;
  cursor: pointer;
  transition: color 160ms ease, background 160ms ease;
}}
.bbr-tool-btn:hover {{
  color: rgba(255, 255, 255, 0.94) !important;
  background: rgba(255, 255, 255, 0.08) !important;
}}
.bbr-tool-btn.active {{
  color: #fbbf24 !important;
}}
.bbr-tool-btn.spell-on {{
  color: #5eead4 !important;
  background: rgba(45, 212, 191, 0.14) !important;
}}

.bbr-kbd-tiny {{
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 17px;
  height: 17px;
  padding: 0 4px;
  border-radius: 4px;
  background: rgba(255, 255, 255, 0.09);
  color: rgba(255, 255, 255, 0.48);
  font-size: 10.5px;
  font-weight: 600;
}}

/* Left-aligned editorial column (exact proportions of 不背单词 study screenshots!) */
.bbr-main {{
  flex: 1;
  min-height: 0;
  width: min(680px, 84vw);
  margin: 0 auto;
  padding: clamp(24px, 5.2vh, 52px) 0 12px 0;
  display: flex;
  flex-direction: column;
}}
.bbr-main::-webkit-scrollbar {{ width: 0; height: 0; }}

.bbr-word-row {{
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}}
.bbr-word {{
  font-size: clamp(36px, 4.4vw, 48px);
  font-weight: 700;
  letter-spacing: -0.02em;
  line-height: 1.16;
  color: #ffffff;
  text-shadow: 0 2px 18px rgba(0, 0, 0, 0.22);
}}
.bbr-word .syl-dot {{
  color: rgba(255, 255, 255, 0.45);
  margin: 0 1px;
  font-weight: 400;
}}
.bbr-status-dot {{
  width: 18px;
  height: 18px;
  border-radius: 999px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 11px;
  font-weight: 800;
  color: #0f172a;
  transform: translateY(-10px);
  animation: bbrRevealUp 220ms var(--bb-ease) both;
}}
.bbr-status-dot.good {{ background: #22c55e; color: #fff; }}
.bbr-status-dot.hard {{ background: #f59e0b; color: #141821; }}
.bbr-status-dot.again {{ background: #ef4444; color: #fff; }}

/* Phonetic + UK audio row */
.bbr-phonetic-row {{
  margin-top: 10px;
  display: inline-flex;
  align-items: center;
  gap: 9px;
  cursor: pointer;
  width: fit-content;
  padding: 2px 6px 2px 0;
  border-radius: 8px;
  transition: opacity 160ms ease;
}}
.bbr-phonetic-row:hover {{
  opacity: 0.86;
}}
.bbr-uk-pill {{
  display: inline-flex;
  align-items: center;
  gap: 4px;
  height: 22px;
  padding: 0 8px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.14);
  color: rgba(255, 255, 255, 0.86);
  font-size: 11.5px;
  font-weight: 600;
  transition: background 180ms ease;
}}
.bbr-phonetic-row:hover .bbr-uk-pill {{
  background: rgba(255, 255, 255, 0.24);
}}
.bbr-ipa {{
  font-size: 15px;
  font-weight: 400;
  color: rgba(255, 255, 255, 0.66);
  letter-spacing: 0.01em;
}}

/* Step 1: Soft translucent frosted skeleton placeholder bars (matching Image 3!) */
.bbr-skeleton-wrap {{
  margin-top: 18px;
  display: flex;
  flex-direction: column;
  gap: 9px;
  transition: opacity 180ms ease, transform 200ms var(--bb-ease);
}}
.bbr-skeleton-bar {{
  height: 20px;
  border-radius: 6px;
  background: linear-gradient(90deg, rgba(255,255,255,0.16) 0%, rgba(255,255,255,0.06) 50%, rgba(255,255,255,0.16) 100%);
  background-size: 220% 100%;
  animation: bbrShimmer 3.2s ease-in-out infinite;
}}
.bbr-skeleton-bar.w1 {{ width: 176px; }}
.bbr-skeleton-bar.w2 {{ width: 108px; animation-delay: 0.3s; }}

/* Inline Spelling Input (activated via F key) */
.bbr-spell-wrap {{
  margin-top: 22px;
  animation: bbrRevealUp 220ms var(--bb-ease) both;
}}
.bbr-spell-input {{
  width: min(360px, 80vw);
  background: rgba(255, 255, 255, 0.08);
  border: none;
  border-bottom: 2px solid rgba(255, 255, 255, 0.28);
  border-radius: 8px 8px 2px 2px;
  padding: 10px 14px;
  color: #ffffff;
  font-size: 20px;
  font-weight: 600;
  letter-spacing: 0.04em;
  outline: none;
  transition: border-color 180ms ease, background 180ms ease;
}}
.bbr-spell-input:focus {{
  border-bottom-color: var(--bb-teal);
  background: rgba(255, 255, 255, 0.12);
}}
.bbr-spell-input.ok {{ border-bottom-color: #22c55e; color: #86efac; }}
.bbr-spell-input.err {{ border-bottom-color: #ef4444; color: #fca5a5; }}
.bbr-spell-hint {{
  margin-top: 6px;
  font-size: 12px;
  color: rgba(255, 255, 255, 0.48);
}}

/* Step 2: Revealed Answer Area (full-height lower knowledge container!) */
.bbr-answer-wrap {{
  flex: 1;
  min-height: 0;
  margin-top: 12px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}}
.bbr-answer-wrap.hidden, .hidden {{
  display: none !important;
}}

.bbr-meaning-line {{
  font-size: 16.5px;
  font-weight: 400;
  font-style: normal !important;
  color: rgba(236, 238, 241, 0.90);
  line-height: 1.55;
  animation: bbrRevealUp 220ms var(--bb-ease) both;
}}
.bbr-pos {{
  color: rgba(236, 238, 241, 0.78);
  font-style: normal !important;
  margin-right: 6px;
  font-weight: 400;
}}
.bbr-meaning-txt {{
  border-bottom: 1px dashed rgba(255, 255, 255, 0.15);
  padding-bottom: 2px;
}}

/* Frosted Example Sentence Card (exact Image 4 proportions) */
.bbr-example-card {{
  position: relative;
  background: rgba(255, 255, 255, 0.085);
  border: 1px solid rgba(255, 255, 255, 0.07);
  border-radius: 12px;
  padding: 16px 20px 18px 20px;
  backdrop-filter: blur(18px);
  -webkit-backdrop-filter: blur(18px);
  animation: bbrRevealUp 280ms var(--bb-ease) 40ms both;
}}
.bbr-ex-en {{
  font-size: 16px;
  line-height: 1.6;
  color: rgba(255, 255, 255, 0.90);
  padding-right: 46px;
}}
.bbr-ex-en strong {{
  color: #ffffff;
  font-weight: 700;
}}
.bbr-ex-cn {{
  margin-top: 6px;
  font-size: 14.5px;
  line-height: 1.55;
  color: rgba(255, 255, 255, 0.62);
  padding-right: 46px;
}}
.bbr-ex-audio {{
  position: absolute;
  right: 12px;
  bottom: 10px;
  display: inline-flex;
  align-items: center;
  gap: 5px;
  height: 24px;
  padding: 0 8px !important;
  margin: 0 !important;
  border-radius: 6px !important;
  border: none !important;
  background: rgba(255, 255, 255, 0.11) !important;
  color: rgba(255, 255, 255, 0.72) !important;
  font-size: 11px !important;
  font-weight: 600 !important;
  box-shadow: none !important;
  cursor: pointer;
  transition: background 160ms ease, color 160ms ease;
}}
.bbr-ex-audio:hover {{
  background: rgba(255, 255, 255, 0.22) !important;
  color: #ffffff !important;
}}

/* Full-Height Frosted Knowledge Card (词组搭配 | 派生 | 近义 | 笔记) */
.bbr-knowledge-card {{
  flex: 1;
  min-height: 200px;
  background: rgba(255, 255, 255, 0.075);
  border: 1px solid rgba(255, 255, 255, 0.05);
  border-radius: 10px;
  padding: 16px 18px 10px 18px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  backdrop-filter: blur(18px);
  -webkit-backdrop-filter: blur(18px);
  animation: bbrRevealUp 280ms var(--bb-ease) 60ms both;
}}

.bbr-k-body {{
  flex: 1;
  overflow-y: auto;
  scrollbar-gutter: stable;
  font-size: 15px;
  font-weight: 400;
  line-height: 1.85;
  color: rgba(236, 238, 241, 0.88);
}}
.bbr-col-row {{
  display: flex;
  align-items: baseline;
  gap: 12px;
  margin-bottom: 6px;
  cursor: pointer;
}}
.bbr-col-en {{
  color: #eceef1;
  border-bottom: 1px dashed rgba(255, 255, 255, 0.15);
  padding-bottom: 1px;
  transition: color 150ms ease;
}}
.bbr-col-row:hover .bbr-col-en {{ color: #5eead4; }}
.bbr-col-cn {{
  color: rgba(236, 238, 241, 0.72);
  font-size: 14.5px;
}}

.bbr-syn-wrap {{
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  padding-top: 4px;
}}
.bbr-syn-chip {{
  padding: 4px 10px;
  border-radius: 6px;
  background: rgba(255, 255, 255, 0.08);
  border: 1px solid rgba(255, 255, 255, 0.07);
  color: #eceef1;
  font-size: 14px;
  cursor: pointer;
  transition: background 150ms ease;
}}
.bbr-syn-chip:hover {{
  background: rgba(255, 255, 255, 0.16);
}}

.bbr-note-callout {{
  padding: 10px 14px;
  border-radius: 9px;
  background: rgba(245, 158, 11, 0.14);
  border-left: 3px solid #f59e0b;
  color: #fde68a;
  font-size: 13.5px;
  line-height: 1.6;
}}
.bbr-note-editor {{
  width: 100%;
  min-height: 76px;
  margin-top: 8px;
  padding: 10px 12px;
  border-radius: 9px;
  background: rgba(15, 20, 32, 0.55);
  border: 1px solid rgba(255, 255, 255, 0.16);
  color: #ffffff;
  font-size: 13.5px;
  font-family: inherit;
  outline: none;
  resize: vertical;
}}
.bbr-note-save {{
  margin-top: 8px !important;
  padding: 5px 14px !important;
  border-radius: 8px !important;
  border: none !important;
  background: rgba(45, 212, 191, 0.24) !important;
  color: #5eead4 !important;
  font-size: 12.5px !important;
  font-weight: 600 !important;
  cursor: pointer;
}}

.bbr-k-footer {{
  margin-top: 14px;
  padding-top: 10px;
  border-top: 1px solid rgba(255, 255, 255, 0.06);
  display: flex;
  align-items: center;
  justify-content: space-between;
}}
.bbr-k-tabs {{
  display: flex;
  align-items: center;
  gap: 6px;
}}
.bbr-k-tab {{
  padding: 4px 10px !important;
  margin: 0 !important;
  border-radius: 6px !important;
  border: none !important;
  background: transparent !important;
  box-shadow: none !important;
  color: rgba(236, 238, 241, 0.48) !important;
  font-size: 12px !important;
  font-weight: 400 !important;
  cursor: pointer;
  transition: background 140ms ease, color 140ms ease;
}}
.bbr-k-tab:hover {{
  color: rgba(255, 255, 255, 0.85) !important;
}}
.bbr-k-tab.active {{
  background: rgba(255, 255, 255, 0.15) !important;
  color: #f3f4f6 !important;
  font-weight: 400 !important;
}}

/* Calm bottom helper caption + borderless floating action bar (EXACT Image 3 & 4 look!) */
.bbr-bottom {{
  flex-shrink: 0;
  padding: 8px 24px 26px 24px;
  display: flex;
  flex-direction: column;
  align-items: center;
}}

.bbr-helper-caption {{
  text-align: center;
  font-size: 12px;
  line-height: 1.65;
  color: rgba(255, 255, 255, 0.40);
  margin-bottom: 24px;
  transition: opacity 180ms ease;
}}

.bbr-actions-q {{
  width: min(760px, 88vw);
  display: grid;
  grid-template-columns: 1fr 1fr 1fr;
  align-items: center;
}}

.bbr-actions-a {{
  width: min(640px, 84vw);
  display: flex;
  align-items: center;
  justify-content: space-between;
  animation: bbrRevealUp 220ms var(--bb-ease) both;
}}

/* Borderless silky BuBei action button with glowing color bar underneath */
.bbr-act {{
  position: relative;
  display: inline-flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 10px 20px !important;
  margin: 0 auto !important;
  border: none !important;
  border-radius: 12px !important;
  background: transparent !important;
  box-shadow: none !important;
  color: rgba(255, 255, 255, 0.88) !important;
  font-size: 15px !important;
  font-weight: 600 !important;
  cursor: pointer;
  transition: transform 200ms var(--bb-ease), background 200ms ease, color 180ms ease;
}}
.bbr-actions-a .bbr-act {{
  margin: 0 !important;
  padding: 10px 16px !important;
}}
.bbr-act:hover {{
  background: rgba(255, 255, 255, 0.07) !important;
  color: #ffffff !important;
}}
.bbr-act:active {{
  opacity: 0.85;
}}
.bbr-act-line {{
  display: inline-flex;
  align-items: center;
  gap: 7px;
}}
.bbr-act-bar {{
  width: 14px;
  height: 3px;
  border-radius: 999px;
  transition: width 220ms var(--bb-ease), box-shadow 220ms ease;
}}
.bbr-act:hover .bbr-act-bar {{
  width: 28px;
}}
.bbr-act.teal .bbr-act-bar {{ background: var(--bb-teal); box-shadow: 0 0 10px rgba(45, 212, 191, 0.55); }}
.bbr-act.amber .bbr-act-bar {{ background: var(--bb-amber); box-shadow: 0 0 10px rgba(245, 158, 11, 0.55); }}
.bbr-act.coral .bbr-act-bar {{ background: var(--bb-coral); box-shadow: 0 0 10px rgba(239, 68, 68, 0.55); }}

/* Mini toast inside reviewer */
#bbr-toast {{
  position: fixed;
  top: 20px;
  left: 50%;
  transform: translateX(-50%) translateY(-14px);
  z-index: 60;
  background: rgba(16, 20, 30, 0.88);
  border: 1px solid rgba(255, 255, 255, 0.12);
  color: #f8fafc;
  padding: 8px 18px;
  border-radius: 999px;
  font-size: 13px;
  backdrop-filter: blur(16px);
  opacity: 0;
  pointer-events: none;
  transition: all 240ms var(--bb-ease);
}}
#bbr-toast.show {{
  opacity: 1;
  transform: translateX(-50%) translateY(0);
}}
</style>

<script>
(function() {{
  // Mount persistent blurred full-bleed <img> backdrop once on Reviewer WebView
  function ensureBg() {{
    if (!document.body) return;
    if (!document.getElementById('bbr-bg-img')) {{
      const img = document.createElement('img');
      img.id = 'bbr-bg-img';
      img.src = '{wp_url}';
      document.body.prepend(img);
    }}
    if (!document.getElementById('bbr-bg-scrim')) {{
      const scrim = document.createElement('div');
      scrim.id = 'bbr-bg-scrim';
      document.body.prepend(scrim);
    }}
    if (!document.getElementById('bbr-toast')) {{
      const t = document.createElement('div');
      t.id = 'bbr-toast';
      document.body.appendChild(t);
    }}
  }}
  if (document.readyState === 'loading') {{
    document.addEventListener('DOMContentLoaded', ensureBg);
  }} else {{
    ensureBg();
  }}

  window._bbrToast = function(msg) {{
    ensureBg();
    const el = document.getElementById('bbr-toast');
    if (!el) return;
    el.textContent = msg;
    el.classList.add('show');
    clearTimeout(window._bbrToastT);
    window._bbrToastT = setTimeout(() => el.classList.remove('show'), 1900);
  }};

  // Single global keyboard listener delegating to active card controller
  if (!window._bbrKeyInstalled) {{
    window._bbrKeyInstalled = true;
    document.addEventListener('keydown', function(e) {{
      if (window._bbCardCtrl && typeof window._bbCardCtrl.onKey === 'function') {{
        window._bbCardCtrl.onKey(e);
      }}
    }});
  }}
}})();
</script>
"""


def render_reviewer_card_html(mw: Any, card: Any, addon_pkg: str) -> str:
    """Build the complete, self-contained BuBei Study View HTML for the current card."""
    note = card.note()
    fields = note.fields
    word = fields[0].strip() if len(fields) > 0 else ""
    meaning = fields[1].strip() if len(fields) > 1 else ""
    user_note = fields[2].strip() if len(fields) > 2 else ""
    speak = fields[3].strip() if len(fields) > 3 and fields[3].strip() else word

    rich = lookup_rich_entry(word)
    syllables = rich.get("syllables") or word
    ipa = rich.get("ipa", "")
    pos = rich.get("pos", "")
    final_meaning = meaning or rich.get("meaning", "")
    example_en = rich.get("example_en", "")
    example_cn = rich.get("example_cn", "")
    collocations = rich.get("collocations", [])
    derivatives = rich.get("derivatives", [])
    synonyms = rich.get("synonyms", [])

    starred = note.has_tag("starred")

    # Compute session progress ("X / Y")
    done_today = 0
    remaining = 0
    try:
        col = mw.col
        if col:
            cutoff = col.sched.day_cutoff
            today_ms = int((cutoff - 86400) * 1000)
            done_today = int(col.db.scalar("SELECT count(DISTINCT cid) FROM revlog WHERE id >= ?", today_ms) or 0)
            counts = col.sched.counts()
            remaining = int(counts[0] + counts[1] + counts[2])
    except Exception:
        pass
    total_session = max(done_today + remaining, 1)

    st = load_user_state()
    wp = get_current_wallpaper(st)
    wp_url = f"/_addons/{addon_pkg}/web/wallpapers/{wp['file']}"
    accent_label = "美 🔊" if st.get("accent", "uk") == "us" else "英 🔊"

    payload = {
        "cid": int(card.id),
        "nid": int(note.id),
        "word": word,
        "syllables": syllables,
        "ipa": ipa,
        "pos": pos,
        "meaning": final_meaning,
        "note": user_note,
        "speak": speak,
        "example_en": example_en,
        "example_cn": example_cn,
        "collocations": collocations,
        "derivatives": derivatives,
        "synonyms": synonyms,
        "starred": starred,
        "wp_url": wp_url,
    }
    payload_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")

    # Format word with syllable dots for reveal
    syl_html = html.escape(syllables).replace("·", '<span class="syl-dot">·</span>')

    return f"""
<div id="bbr-stage" class="bbr-stage entering">
  <!-- Minimal Top Bar -->
  <div class="bbr-top">
    <button class="bbr-back-btn" onclick="pycmd('bubei:home')" title="返回首页 (Esc)">
      <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
        <polyline points="15 18 9 12 15 6"/>
      </svg>
      <span class="bbr-progress-txt">{done_today}/{total_session}</span>
    </button>

    <div class="bbr-tools">
      <button class="bbr-tool-btn" onclick="pycmd('bubei:undo')" title="撤销上一个词 (⌘Z)">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <polyline points="9 14 4 9 9 4"/>
          <path d="M20 20v-7a4 4 0 0 0-4-4H4"/>
        </svg>
      </button>

      <button id="bbr-star-btn" class="bbr-tool-btn {'active' if starred else ''}" onclick="window._bbCardCtrl.toggleStar()" title="收藏到生词本 (C)">
        <span id="bbr-star-icon">{'★' if starred else '☆'}</span>
        <span class="bbr-kbd-tiny">C</span>
      </button>

      <button id="bbr-spell-btn" class="bbr-tool-btn" onclick="window._bbCardCtrl.toggleSpell()" title="拼写测试模式 (F)">
        <span style="font-size:12.5px;font-weight:600;text-decoration:underline;text-underline-offset:3px;">abc</span>
        <span class="bbr-kbd-tiny">F</span>
      </button>

      <button class="bbr-tool-btn" onclick="window._bbCardCtrl.markMastered()" title="标为熟词，不再出现 (Del)">
        <span>熟</span>
        <span class="bbr-kbd-tiny">Del</span>
      </button>
    </div>
  </div>

  <!-- Left-Aligned Editorial Content Column -->
  <div class="bbr-main">
    <div class="bbr-word-row">
      <div id="bbr-word" class="bbr-word">{html.escape(word)}</div>
      <span id="bbr-status-dot" class="bbr-status-dot hidden"></span>
    </div>

    <div class="bbr-phonetic-row" onclick="window._bbCardCtrl.speakWord()" title="点击或按 V 播放真人发音">
      <span class="bbr-uk-pill">{accent_label}</span>
      <span class="bbr-ipa">{html.escape(ipa)}</span>
    </div>

    <!-- Step 1: Blurred translucent skeleton placeholders -->
    <div id="bbr-skeleton" class="bbr-skeleton-wrap">
      <div class="bbr-skeleton-bar w1"></div>
      <div class="bbr-skeleton-bar w2"></div>
    </div>

    <!-- Optional inline spelling input -->
    <div id="bbr-spell-wrap" class="bbr-spell-wrap hidden">
      <input id="bbr-spell-input" class="bbr-spell-input" type="text" autocomplete="off" spellcheck="false" placeholder="输入拼写后按 Enter 校验...">
      <div id="bbr-spell-hint" class="bbr-spell-hint">按 Enter 校验拼写 · 再次按 F 退出拼写</div>
    </div>

    <!-- Step 2: Revealed Answer Content (zero-reload morph!) -->
    <div id="bbr-answer" class="bbr-answer-wrap hidden">
      <div class="bbr-meaning-line">
        {f'<span class="bbr-pos">{html.escape(pos)}</span>' if pos else ''}
        <span class="bbr-meaning-txt">{html.escape(final_meaning)}</span>
      </div>

      <div id="bbr-example-card" class="bbr-example-card">
        <div id="bbr-ex-en" class="bbr-ex-en"></div>
        <div id="bbr-ex-cn" class="bbr-ex-cn"></div>
        <button class="bbr-ex-audio" onclick="window._bbCardCtrl.speakExample()" title="朗读例句 (S)">🔊 S</button>
      </div>

      <div class="bbr-knowledge-card">
        <div id="bbr-k-body" class="bbr-k-body"></div>
        <div class="bbr-k-footer">
          <div class="bbr-k-tabs">
            <button class="bbr-k-tab active" data-t="col" onclick="window._bbCardCtrl.setTab('col')">词组搭配</button>
            <button class="bbr-k-tab" data-t="deriv" onclick="window._bbCardCtrl.setTab('deriv')">派生</button>
            <button class="bbr-k-tab" data-t="syn" onclick="window._bbCardCtrl.setTab('syn')">近义</button>
            <button class="bbr-k-tab" data-t="note" onclick="window._bbCardCtrl.setTab('note')">笔记</button>
            <span class="bbr-kbd-tiny" style="margin-left:6px;">J / K</span>
          </div>
          <button class="bbr-k-tab" onclick="window._bbCardCtrl.openNoteEdit()" title="编辑此词笔记 (N)">✎ N</button>
        </div>
      </div>
    </div>
  </div>

  <!-- Borderless Floating Bottom Action Area -->
  <div class="bbr-bottom">
    <div id="bbr-helper" class="bbr-helper-caption">
      瞬间想起词义，选「认识」<br>
      思考后想起词义，选「模糊」
    </div>

    <!-- Step 1 Actions: 认识 Q | 模糊 W | 忘记了 E -->
    <div id="bbr-actions-q" class="bbr-actions-q">
      <button class="bbr-act teal" onclick="window._bbCardCtrl.reveal(3)">
        <span class="bbr-act-line"><span>认识</span><span class="bbr-kbd-tiny">Q</span></span>
        <span class="bbr-act-bar"></span>
      </button>

      <button class="bbr-act amber" onclick="window._bbCardCtrl.reveal(2)">
        <span class="bbr-act-line"><span>模糊</span><span class="bbr-kbd-tiny">W</span></span>
        <span class="bbr-act-bar"></span>
      </button>

      <button class="bbr-act coral" onclick="window._bbCardCtrl.reveal(1)">
        <span class="bbr-act-line"><span>忘记了</span><span class="bbr-kbd-tiny">E</span></span>
        <span class="bbr-act-bar"></span>
      </button>
    </div>

    <!-- Step 2 Actions: 下一词 Space | 记错了 E -->
    <div id="bbr-actions-a" class="bbr-actions-a hidden">
      <button class="bbr-act teal" onclick="window._bbCardCtrl.commitNext()">
        <span class="bbr-act-line"><span>下一词</span><span class="bbr-kbd-tiny">Space</span></span>
        <span class="bbr-act-bar"></span>
      </button>

      <button class="bbr-act coral" onclick="window._bbCardCtrl.commitWrong()">
        <span class="bbr-act-line"><span>记错了</span><span class="bbr-kbd-tiny">E</span></span>
        <span class="bbr-act-bar"></span>
      </button>
    </div>
  </div>
</div>

<script>
(function() {{
  const DATA = {payload_json};
  const SYL_HTML = {json.dumps(syl_html, ensure_ascii=False)};
  const TABS = ['col', 'deriv', 'syn', 'note'];

  // Keep background photo synced when wallpaper changes
  const bgImg = document.getElementById('bbr-bg-img');
  if (bgImg && bgImg.src.indexOf(DATA.wp_url) === -1) {{
    bgImg.src = DATA.wp_url;
  }}

  let phase = 'question';   // 'question' | 'answer'
  let chosenEase = 3;       // 3=Good(认识), 2=Hard(模糊), 1=Again(忘记了)
  let curTab = DATA.note ? 'note' : 'col';
  let editingNote = false;
  let spellMode = false;
  let starred = !!DATA.starred;
  let committing = false;

  function esc(s) {{
    return String(s || '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
  }}
  function fmtBold(s) {{
    return esc(s).replace(/\\*\\*(.+?)\\*\\*/g, '<strong>$1</strong>');
  }}

  // Populate example sentence card
  const exCard = document.getElementById('bbr-example-card');
  const exEnEl = document.getElementById('bbr-ex-en');
  const exCnEl = document.getElementById('bbr-ex-cn');
  if (DATA.example_en) {{
    exEnEl.innerHTML = fmtBold(DATA.example_en);
    exCnEl.textContent = DATA.example_cn || '';
  }} else if (exCard) {{
    exCard.classList.add('hidden');
  }}

  function renderKnowledge() {{
    const body = document.getElementById('bbr-k-body');
    if (!body) return;
    document.querySelectorAll('.bbr-k-tab[data-t]').forEach(b => {{
      b.classList.toggle('active', b.dataset.t === curTab);
    }});

    if (curTab === 'col') {{
      if (DATA.collocations && DATA.collocations.length) {{
        body.innerHTML = DATA.collocations.map(c => {{
          return `<div class="bbr-col-row" data-speak="${{esc(c[0])}}" onclick="pycmd('bubei:speak:' + this.dataset.speak)"><span class="bbr-col-en">${{esc(c[0])}}</span><span class="bbr-col-cn">${{esc(c[1])}}</span></div>`;
        }}).join('');
      }} else {{
        body.innerHTML = '<div style="color:rgba(255,255,255,.42);font-size:13.5px;">暂无固定词组搭配，按 K 查看近义词或笔记</div>';
      }}
    }} else if (curTab === 'deriv') {{
      if (DATA.derivatives && DATA.derivatives.length) {{
        body.innerHTML = DATA.derivatives.map(d => `<div style="margin-bottom:6px;color:rgba(255,255,255,.86);">${{esc(d)}}</div>`).join('');
      }} else {{
        body.innerHTML = '<div style="color:rgba(255,255,255,.42);font-size:13.5px;">该词暂无常见派生词</div>';
      }}
    }} else if (curTab === 'syn') {{
      if (DATA.synonyms && DATA.synonyms.length) {{
        body.innerHTML = '<div class="bbr-syn-wrap">' + DATA.synonyms.map(w => {{
          return `<span class="bbr-syn-chip" data-speak="${{esc(w)}}" onclick="pycmd('bubei:speak:' + this.dataset.speak)">${{esc(w)}}</span>`;
        }}).join('') + '</div>';
      }} else {{
        body.innerHTML = '<div style="color:rgba(255,255,255,.42);font-size:13.5px;">暂无近义替换词</div>';
      }}
    }} else if (curTab === 'note') {{
      if (editingNote) {{
        body.innerHTML = `
          <div style="font-size:12px;color:rgba(255,255,255,.55);">编辑个人/老师备注（保存到本地词库）</div>
          <textarea id="bbr-note-ta" class="bbr-note-editor" placeholder="写下你的记忆方法、易混词或例句备注...">${{esc(DATA.note)}}</textarea>
          <div>
            <button class="bbr-note-save" onclick="window._bbCardCtrl.saveNote()">保存笔记</button>
          </div>
        `;
        setTimeout(() => document.getElementById('bbr-note-ta')?.focus(), 20);
      }} else if (DATA.note) {{
        body.innerHTML = `<div class="bbr-note-callout">${{esc(DATA.note)}}</div>`;
      }} else {{
        body.innerHTML = '<div style="color:rgba(255,255,255,.44);font-size:13.5px;">还没有笔记，点击右下角 ✎ N 添加个人记忆备注</div>';
      }}
    }}
  }}

  function speakClean(txt) {{
    if (!txt) return;
    pycmd('bubei:speak:' + txt.replace(/\\*\\*/g, ''));
  }}

  const ctrl = {{
    speakWord() {{
      speakClean(DATA.speak || DATA.word);
    }},
    speakExample() {{
      if (DATA.example_en) speakClean(DATA.example_en);
    }},
    setTab(t) {{
      curTab = t;
      editingNote = false;
      renderKnowledge();
    }},
    stepTab(delta) {{
      const idx = TABS.indexOf(curTab);
      const next = (idx + delta + TABS.length) % TABS.length;
      curTab = TABS[next];
      editingNote = false;
      renderKnowledge();
    }},
    openNoteEdit() {{
      if (phase === 'question') ctrl.reveal(3);
      curTab = 'note';
      editingNote = true;
      renderKnowledge();
    }},
    saveNote() {{
      const ta = document.getElementById('bbr-note-ta');
      if (!ta) return;
      DATA.note = ta.value.trim();
      editingNote = false;
      pycmd('bubei:save_note:' + DATA.nid + ':' + encodeURIComponent(DATA.note));
      renderKnowledge();
      window._bbrToast('笔记已保存');
    }},
    toggleStar() {{
      starred = !starred;
      const btn = document.getElementById('bbr-star-btn');
      const ic = document.getElementById('bbr-star-icon');
      if (btn) btn.classList.toggle('active', starred);
      if (ic) ic.textContent = starred ? '★' : '☆';
      pycmd('bubei:toggle_star:' + DATA.nid);
      window._bbrToast(starred ? '已收藏到生词本 ★' : '已取消收藏');
    }},
    toggleSpell() {{
      spellMode = !spellMode;
      const btn = document.getElementById('bbr-spell-btn');
      const wrap = document.getElementById('bbr-spell-wrap');
      const inp = document.getElementById('bbr-spell-input');
      if (btn) btn.classList.toggle('spell-on', spellMode);
      if (wrap) wrap.classList.toggle('hidden', !spellMode);
      if (spellMode && inp) {{
        inp.value = '';
        inp.classList.remove('ok', 'err');
        setTimeout(() => inp.focus(), 20);
      }}
    }},
    markMastered() {{
      if (committing) return;
      committing = true;
      const st = document.getElementById('bbr-stage');
      if (st) st.classList.add('leaving');
      window._bbrToast('已标熟，后续不再安排复习');
      setTimeout(() => pycmd('bubei:master:' + DATA.cid), 160);
    }},
    reveal(ease) {{
      if (phase === 'answer') return;
      phase = 'answer';
      chosenEase = ease;

      // Morph word to syllable dots + subtle status badge
      const wEl = document.getElementById('bbr-word');
      if (wEl) wEl.innerHTML = SYL_HTML;

      const dot = document.getElementById('bbr-status-dot');
      if (dot) {{
        dot.classList.remove('hidden', 'good', 'hard', 'again');
        if (ease === 3) {{ dot.classList.add('good'); dot.textContent = '✓'; }}
        else if (ease === 2) {{ dot.classList.add('hard'); dot.textContent = '·'; }}
        else {{ dot.classList.add('again'); dot.textContent = '×'; }}
      }}

      // Hide skeleton & helper, smoothly reveal meaning + example + knowledge card
      document.getElementById('bbr-skeleton')?.classList.add('hidden');
      document.getElementById('bbr-helper')?.classList.add('hidden');
      document.getElementById('bbr-actions-q')?.classList.add('hidden');
      document.getElementById('bbr-answer')?.classList.remove('hidden');
      document.getElementById('bbr-actions-a')?.classList.remove('hidden');

      renderKnowledge();
    }},
    commit(ease) {{
      if (committing) return;
      committing = true;
      const st = document.getElementById('bbr-stage');
      if (st) st.classList.add('leaving');
      setTimeout(() => pycmd('bubei:commit:' + ease), 150);
    }},
    commitNext() {{
      ctrl.commit(chosenEase);
    }},
    commitWrong() {{
      ctrl.commit(1);
    }},
    onKey(e) {{
      const tag = (document.activeElement && document.activeElement.tagName) || '';
      if (tag === 'TEXTAREA') {{
        if (e.key === 'Escape') {{ editingNote = false; renderKnowledge(); }}
        return;
      }}
      if (tag === 'INPUT') {{
        if (e.key === 'Enter') {{
          e.preventDefault();
          const inp = document.getElementById('bbr-spell-input');
          const hint = document.getElementById('bbr-spell-hint');
          const val = (inp.value || '').trim().toLowerCase();
          const target = DATA.word.split('=')[0].trim().toLowerCase();
          if (val === target) {{
            inp.classList.remove('err'); inp.classList.add('ok');
            if (hint) hint.textContent = '拼写完全正确 ✓ 按 Space 进入下一词';
            ctrl.reveal(3);
            inp.blur();
          }} else {{
            inp.classList.remove('ok'); inp.classList.add('err');
            if (hint) hint.textContent = '拼写有误，正确答案：' + DATA.word;
            ctrl.reveal(1);
            inp.blur();
          }}
        }} else if (e.key === 'Escape') {{
          ctrl.toggleSpell();
        }}
        return;
      }}

      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'z') {{
        e.preventDefault();
        pycmd('bubei:undo');
        return;
      }}
      if (e.metaKey || e.ctrlKey || e.altKey) return;

      const k = e.key.toLowerCase();
      if (e.key === 'Escape') {{ e.preventDefault(); pycmd('bubei:home'); return; }}
      if (k === 'v') {{ e.preventDefault(); ctrl.speakWord(); return; }}
      if (k === 'c') {{ e.preventDefault(); ctrl.toggleStar(); return; }}
      if (k === 'f') {{ e.preventDefault(); ctrl.toggleSpell(); return; }}
      if (e.key === 'Delete' || e.key === 'Backspace') {{ e.preventDefault(); ctrl.markMastered(); return; }}

      if (phase === 'question') {{
        if (k === 'q' || k === '3') {{ e.preventDefault(); ctrl.reveal(3); }}
        else if (k === 'w' || k === '2') {{ e.preventDefault(); ctrl.reveal(2); }}
        else if (k === 'e' || k === '1') {{ e.preventDefault(); ctrl.reveal(1); }}
        else if (e.key === ' ' || e.key === 'Enter') {{ e.preventDefault(); ctrl.reveal(3); }}
      }} else {{
        if (e.key === ' ' || e.key === 'Enter') {{ e.preventDefault(); ctrl.commitNext(); }}
        else if (k === 'e') {{ e.preventDefault(); ctrl.commitWrong(); }}
        else if (k === 's') {{ e.preventDefault(); ctrl.speakExample(); }}
        else if (k === 'j') {{ e.preventDefault(); ctrl.stepTab(-1); }}
        else if (k === 'k') {{ e.preventDefault(); ctrl.stepTab(1); }}
        else if (k === 'n') {{ e.preventDefault(); ctrl.openNoteEdit(); }}
      }}
    }}
  }};

  window._bbCardCtrl = ctrl;
}})();
</script>
"""
