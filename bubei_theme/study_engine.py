# -*- coding: utf-8 -*-
"""
True BuBei-style Round Study Engine backed 100% by Anki's real V3 + FSRS scheduler.
- Separates Learn (New cards) vs Review (Due Learning/Review cards) cleanly into 10/15/20-word rounds
- Generates rich distractor pools for 4-choice quizzes (with real distractor English words revealed on wrong picks)
- Commits every graduated/reviewed word directly into Anki's FSRS database & revlog (full AnkiWeb sync!)
"""

from __future__ import annotations

import re
import time
from typing import Any

from . import audio
from .state import (
    ensure_fsrs_and_steps,
    get_active_deck_info,
    get_saved_round,
    get_study_stats,
    load_rich_dict,
    load_user_state,
    lookup_rich_entry,
    save_active_round,
)

# Built-in fallback distractor pool (used if a newly imported deck has < 10 cards)
FALLBACK_DISTRACTORS: list[dict[str, str]] = [
    {"word": "equity", "pos": "n.", "meaning": "公平；资产净值；股票"},
    {"word": "criterion", "pos": "n.", "meaning": "标准，准则，规范"},
    {"word": "impromptu", "pos": "adj.", "meaning": "即兴的，无准备的，即席的"},
    {"word": "resilient", "pos": "adj.", "meaning": "有韧性的；能迅速恢复的"},
    {"word": "mitigate", "pos": "vt.", "meaning": "缓和，减轻，使缓和"},
    {"word": "fluctuate", "pos": "vi.", "meaning": "波动，起伏，变动"},
    {"word": "coherent", "pos": "adj.", "meaning": "连贯的，条理清晰的"},
    {"word": "ambiguous", "pos": "adj.", "meaning": "模棱两可的，含糊不清的"},
    {"word": "scrutiny", "pos": "n.", "meaning": "仔细审查，详细检查"},
    {"word": "prevalent", "pos": "adj.", "meaning": "普遍的，盛行的，流行的"},
    {"word": "alleviate", "pos": "vt.", "meaning": "减轻，缓解（痛苦、困难等）"},
    {"word": "deteriorate", "pos": "vi.", "meaning": "恶化，变坏，退化"},
    {"word": "plausible", "pos": "adj.", "meaning": "貌似有理的，可信的"},
    {"word": "feasible", "pos": "adj.", "meaning": "可行的，切实可行的"},
    {"word": "abundant", "pos": "adj.", "meaning": "丰富的，充裕的，大量的"},
    {"word": "adjacent", "pos": "adj.", "meaning": "邻近的，毗连的"},
]


def _split_defs(pos: str, meaning: str, rich_defs: list[str] | None = None) -> list[dict[str, str]]:
    """Return structured list of {pos, text} lines for clean non-italic multi-line rendering."""
    out: list[dict[str, str]] = []
    if rich_defs:
        for line in rich_defs[:4]:
            s = (line or "").strip()
            if not s:
                continue
            m = re.match(r"^([a-zA-Z]{1,5}\.(?:\s*/\s*[a-zA-Z]{1,5}\.)?)\s*(.+)$", s)
            if m:
                out.append({"pos": m.group(1).strip(), "text": m.group(2).strip()})
            else:
                out.append({"pos": pos, "text": s})
        if out:
            return out

    raw = (meaning or "").strip()
    if not raw:
        return []
    # Check if meaning itself contains multiple inline POS segments like "n. 居民；v. 居住"
    segments = re.split(r"(?=\b(?:n|v|vt|vi|adj|adv|prep|conj|phr)\.\s*)", raw)
    segments = [seg.strip(" ;；") for seg in segments if seg.strip(" ;；")]
    if len(segments) > 1:
        for seg in segments[:4]:
            m = re.match(r"^([a-zA-Z]{1,5}\.)\s*(.+)$", seg)
            if m:
                out.append({"pos": m.group(1).strip(), "text": m.group(2).strip()})
            else:
                out.append({"pos": pos, "text": seg})
        return out

    m = re.match(r"^([a-zA-Z]{1,5}\.(?:\s*/\s*[a-zA-Z]{1,5}\.)?)\s*(.+)$", raw)
    if m:
        return [{"pos": m.group(1).strip(), "text": m.group(2).strip()}]
    return [{"pos": pos, "text": raw}]


def _auto_syllabify_token(tok: str) -> str:
    """Lightweight English hyphenation/syllable splitter fallback when rich dict lacks '·'."""
    w = tok.strip()
    if len(w) <= 4 or not re.fullmatch(r"[A-Za-z]+", w):
        return w
    vowels = "aeiouyAEIOUY"
    # Find vowel clusters (ignoring silent trailing 'e' unless 'le')
    clusters: list[tuple[int, int]] = []
    i = 0
    n = len(w)
    while i < n:
        if w[i] in vowels:
            start = i
            while i < n and w[i] in vowels:
                i += 1
            clusters.append((start, i))
        else:
            i += 1
    if len(clusters) >= 2 and w.lower().endswith("e") and not w.lower().endswith("le"):
        if clusters[-1] == (n - 1, n):
            clusters.pop()
    if len(clusters) <= 1:
        return w
    cuts: list[int] = []
    for idx in range(len(clusters) - 1):
        c_end = clusters[idx][1]
        n_start = clusters[idx + 1][0]
        gap = n_start - c_end
        if gap <= 0:
            continue
        elif gap == 1:
            cut = c_end
        else:
            # Keep common consonant digraphs together
            pair = w[c_end : c_end + 2].lower()
            if gap == 2 and pair in ("ch", "sh", "th", "ph", "wh", "tr", "pr", "br", "cr", "dr", "fr", "gr", "pl", "bl", "cl", "fl", "gl", "sp", "st"):
                cut = c_end
            else:
                cut = c_end + 1
        if 2 <= cut <= n - 2:
            cuts.append(cut)
    if not cuts:
        return w
    parts = []
    prev = 0
    for c in cuts:
        parts.append(w[prev:c])
        prev = c
    parts.append(w[prev:])
    return "·".join(parts)


def _ensure_syllables(word: str, rich_syl: str) -> str:
    if rich_syl and "·" in rich_syl:
        return rich_syl
    # Split single English headword if applicable
    if re.fullmatch(r"[A-Za-z]{5,}", (word or "").strip()):
        return _auto_syllabify_token(word)
    return rich_syl or word


def _card_to_payload(
    col: Any,
    cid: int,
    addon_pkg: str = "",
    accent: str = "uk",
) -> dict[str, Any] | None:
    try:
        card = col.get_card(cid)
        note = card.note()
    except Exception:
        return None

    fields = note.fields
    word = fields[0].strip() if len(fields) > 0 else ""
    meaning = fields[1].strip() if len(fields) > 1 else ""
    user_note = fields[2].strip() if len(fields) > 2 else ""
    speak = fields[3].strip() if len(fields) > 3 and fields[3].strip() else word

    rich = lookup_rich_entry(word)
    syllables = _ensure_syllables(word, rich.get("syllables") or "")
    ipa = rich.get("ipa", "")
    pos = rich.get("pos", "")
    final_meaning = meaning or rich.get("meaning", "")
    defs = _split_defs(pos, final_meaning, rich.get("defs") or None)
    example_en = rich.get("example_en", "")

    return {
        "cid": int(card.id),
        "nid": int(note.id),
        "word": word,
        "syllables": syllables,
        "ipa": ipa,
        "pos": pos or (defs[0]["pos"] if defs else ""),
        "meaning": final_meaning,
        "defs": defs,
        "note": user_note,
        "speak": speak,
        "word_audio_url": audio.cache_url_if_exists(speak, addon_pkg, accent),
        "example_en": example_en,
        "ex_audio_url": audio.cache_url_if_exists(example_en, addon_pkg, accent),
        "example_cn": rich.get("example_cn", ""),
        "collocations": rich.get("collocations", []),
        "derivatives": rich.get("derivatives", []),
        "synonyms": rich.get("synonyms", []),
        "starred": note.has_tag("starred"),
        "card_type": int(card.type),
        "card_queue": int(card.queue),
        "card_ivl": int(card.ivl),
    }


def _build_distractor_pool(col: Any, did: int) -> list[dict[str, str]]:
    pool: list[dict[str, str]] = []
    seen: set[str] = set()
    try:
        rows = col.db.all(
            """
            SELECT n.flds
            FROM cards c JOIN notes n ON c.nid = n.id
            WHERE c.did = ?
            LIMIT 400
            """,
            did,
        )
        for (flds,) in rows:
            parts = flds.split("\x1f")
            w = parts[0].strip() if len(parts) > 0 else ""
            m = parts[1].strip() if len(parts) > 1 else ""
            if not w or not m:
                continue
            k = w.lower()
            if k in seen:
                continue
            seen.add(k)
            rich = lookup_rich_entry(w)
            pos = rich.get("pos", "")
            # Strip duplicate leading pos if present in m
            pm = re.match(r"^([a-zA-Z]{1,5}\.)\s*(.+)$", m)
            if pm:
                pos = pm.group(1)
                m_clean = pm.group(2).strip()
            else:
                m_clean = m
            pool.append({"word": w, "pos": pos, "meaning": m_clean})
    except Exception:
        pass

    # Supplement with local rich dict & fallback bank so small decks always have rich distractors
    if len(pool) < 24:
        for _, r in load_rich_dict().items():
            w = (r.get("word") or "").strip()
            m = (r.get("meaning") or "").strip()
            if w and m and w.lower() not in seen:
                seen.add(w.lower())
                pool.append({"word": w, "pos": r.get("pos", ""), "meaning": m})
                if len(pool) >= 60:
                    break
    for fb in FALLBACK_DISTRACTORS:
        if fb["word"].lower() not in seen:
            seen.add(fb["word"].lower())
            pool.append(dict(fb))
    return pool


def fetch_round_payload(mw: Any, mode: str, addon_pkg: str = "") -> dict[str, Any]:
    """
    Build a complete Learn or Review round of 10 / 15 / 20 cards from Anki's live FSRS collection.
    """
    ensure_fsrs_and_steps(mw)
    col = getattr(mw, "col", None)
    st = load_user_state()
    deck = get_active_deck_info(mw)
    accent = st.get("accent", "uk")
    round_size = int(st.get("round_size", 15))
    if round_size not in (10, 15, 20):
        round_size = 15

    if not col:
        return {"ok": False, "error": "词库未就绪"}

    did = deck["did"]
    try:
        col.decks.select(did)
    except Exception:
        pass

    distractors = _build_distractor_pool(col, did)
    stats = get_study_stats(mw, st)
    prefs_dict = {
        "accent": st.get("accent", "uk"),
        "auto_audio": bool(st.get("auto_audio", True)),
        "auto_example_audio": bool(st.get("auto_example_audio", True)),
        "post_review_spelling": bool(st.get("post_review_spelling", True)),
        "spelling_skip_count": int(st.get("spelling_skip_count", 0)),
        "spelling_nudge_shown": bool(st.get("spelling_nudge_shown", False)),
        "learn_dots_tip_dismissed": bool(st.get("learn_dots_tip_dismissed", False)),
    }

    # 1. Check for a persisted in-progress round FIRST so exiting & re-entering NEVER restarts finished/seen words!
    saved = get_saved_round(did, mode)
    if saved:
        resumed_queue: list[dict[str, Any]] = []
        for entry in saved.get("queue") or []:
            try:
                cid = int(entry.get("cid", 0))
                card_obj = col.get_card(cid)
                if int(card_obj.did) != int(did) or int(card_obj.queue) == -1:
                    continue
                cp = _card_to_payload(col, cid, addon_pkg=addon_pkg, accent=accent)
                if not cp:
                    continue
                resumed_queue.append(
                    {
                        "card": cp,
                        "streak": int(entry.get("streak", 0)),
                        "reviewStage": str(entry.get("reviewStage") or "initial"),
                        "hadFuzzy": bool(entry.get("hadFuzzy", False)),
                        "hadMistake": bool(entry.get("hadMistake", False)),
                        "nextLabel": str(entry.get("nextLabel") or ""),
                    }
                )
            except Exception:
                continue

        if resumed_queue:
            resumed_completed: list[dict[str, Any]] = []
            for entry in saved.get("completed") or []:
                try:
                    cid = int(entry.get("cid", 0))
                    cp = _card_to_payload(col, cid, addon_pkg=addon_pkg, accent=accent)
                    if not cp:
                        continue
                    resumed_completed.append(
                        {
                            "card": cp,
                            "streak": int(entry.get("streak", 3)),
                            "reviewStage": str(entry.get("reviewStage") or "initial"),
                            "hadFuzzy": bool(entry.get("hadFuzzy", False)),
                            "hadMistake": bool(entry.get("hadMistake", False)),
                            "finalEase": int(entry.get("finalEase", 3)),
                            "nextLabel": str(entry.get("nextLabel") or ""),
                        }
                    )
                except Exception:
                    continue

            missing_audio = [
                x["card"]
                for x in resumed_queue
                if not x["card"].get("word_audio_url")
                or (x["card"].get("example_en") and not x["card"].get("ex_audio_url"))
            ]
            if missing_audio:
                audio.precache_entries_async(missing_audio, accent=accent)

            done_cnt = len(resumed_completed)
            total_cnt = done_cnt + len(resumed_queue)
            return {
                "ok": True,
                "resumed": True,
                "did": did,
                "mode": mode,
                "deck_name": deck["name"],
                "round_size": round_size,
                "cards": [],
                "resumed_queue": resumed_queue,
                "resumed_completed": resumed_completed,
                "done_count": done_cnt,
                "total_count": total_cnt,
                "distractors": distractors,
                "today_words": int(stats.get("today_words", 0)),
                "new_count": int(deck.get("new_count", 0)),
                "due_review": int(deck.get("due_review", 0)),
                "prefs": prefs_dict,
            }
        else:
            save_active_round(did, mode, None)

    cids: list[int] = []
    if mode == "learn":
        avail_new = int(deck["new_count"])
        limit = min(round_size, avail_new)
        if limit > 0:
            cids = [
                int(r[0])
                for r in col.db.all(
                    "SELECT id FROM cards WHERE did = ? AND type = 0 AND queue = 0 ORDER BY due ASC, id ASC LIMIT ?",
                    did,
                    limit,
                )
            ]
    else:
        # Review mode: pull ONLY truly due learning + due review cards!
        now_sec = int(time.time())
        try:
            collapse = int(col.get_config("collapseTime", 1200) or 1200)
        except Exception:
            collapse = 1200
        today_idx = int(getattr(col.sched, "today", 0) or 0)

        lrn_now = [
            int(r[0])
            for r in col.db.all(
                "SELECT id FROM cards WHERE did = ? AND queue = 1 AND due <= ? ORDER BY due ASC LIMIT ?",
                did,
                now_sec + collapse,
                round_size,
            )
        ]
        cids.extend(lrn_now)
        if len(cids) < round_size:
            rem = round_size - len(cids)
            day_lrn = [
                int(r[0])
                for r in col.db.all(
                    "SELECT id FROM cards WHERE did = ? AND queue = 3 AND due <= ? ORDER BY due ASC LIMIT ?",
                    did,
                    today_idx,
                    rem,
                )
            ]
            cids.extend(day_lrn)
        if len(cids) < round_size:
            rem = round_size - len(cids)
            rev_due = [
                int(r[0])
                for r in col.db.all(
                    "SELECT id FROM cards WHERE did = ? AND queue = 2 AND due <= ? ORDER BY due ASC LIMIT ?",
                    did,
                    today_idx,
                    rem,
                )
            ]
            cids.extend(rev_due)

    if not cids:
        if mode == "learn":
            return {
                "ok": False,
                "reason": "no_new",
                "message": "今日新词任务已全部学完！可在「个人中心」调高每日新学上限",
            }
        eta = deck.get("next_review_eta_mins", 0)
        if eta > 0:
            hrs, mins = divmod(eta, 60)
            eta_txt = f"{hrs} 小时 {mins} 分钟" if hrs else f"{mins} 分钟"
            return {
                "ok": False,
                "reason": "waiting_intraday",
                "message": f"当前暂无到期复习词，今天刚学的词将在约 {eta_txt} 后到达最佳遗忘曲线复习点",
            }
        return {
            "ok": False,
            "reason": "no_review",
            "message": "今日暂无待复习词，先点左侧 Learn 学一轮新词吧",
        }

    cards = []
    for cid in cids:
        cp = _card_to_payload(col, cid, addon_pkg=addon_pkg, accent=accent)
        if cp:
            cards.append(cp)

    missing_audio = [
        c
        for c in cards
        if not c.get("word_audio_url")
        or (c.get("example_en") and not c.get("ex_audio_url"))
    ]
    if missing_audio:
        audio.precache_entries_async(missing_audio, accent=accent)

    return {
        "ok": True,
        "resumed": False,
        "did": did,
        "mode": mode,
        "deck_name": deck["name"],
        "round_size": round_size,
        "cards": cards,
        "distractors": distractors,
        "today_words": int(stats.get("today_words", 0)),
        "new_count": int(deck.get("new_count", 0)),
        "due_review": int(deck.get("due_review", 0)),
        "prefs": prefs_dict,
    }


def _describe_card_next_due(col: Any, card: Any) -> str:
    """Return a calm human-readable next review schedule string from the newly saved card state."""
    try:
        now_sec = int(time.time())
        if card.queue == 1:
            diff_min = max(1, int(round((int(card.due) - now_sec) / 60.0)))
            if diff_min >= 60:
                h = round(diff_min / 60.0, 1)
                h_str = str(int(h)) if h == int(h) else str(h)
                return f"{h_str}小时后复习"
            return f"{diff_min}分钟后复习"
        if card.queue in (2, 3):
            ivl = int(card.ivl)
            if ivl <= 0:
                return "明天复习"
            if ivl == 1:
                return "1天后复习"
            return f"{ivl}天后复习"
    except Exception:
        pass
    return "复习完成"


def commit_card_to_anki(mw: Any, cid: int, ease: int, elapsed_ms: int = 4000) -> dict[str, Any]:
    """
    Commit a finished Learn/Review card directly to Anki's real V3 + FSRS scheduler!
    ease: 1=Again (忘记了/记错了), 2=Hard (模糊), 3=Good (认识/学完), 4=Easy
    """
    col = getattr(mw, "col", None)
    if not col:
        return {"ok": False, "error": "no_col"}

    ease = max(1, min(4, int(ease)))
    try:
        card = col.get_card(int(cid))
        # Seed card timer with realistic elapsed review time (capped at 60s)
        sec = max(1.0, min(60.0, float(elapsed_ms or 4000) / 1000.0))
        try:
            card.start_timer()
            card.timer_started = time.time() - sec
        except Exception:
            pass

        # Use Anki's official V3 + FSRS scheduler API (updates cards + revlog + FSRS memory state!)
        col.sched.answerCard(card, ease)
        card = col.get_card(int(cid))
        next_label = _describe_card_next_due(col, card)
        deck_info = get_active_deck_info(mw)
        stats = get_study_stats(mw, load_user_state())
        return {
            "ok": True,
            "cid": int(cid),
            "ease": ease,
            "next_label": next_label,
            "today_words": int(stats.get("today_words", 0)),
            "new_count": deck_info["new_count"],
            "due_review": deck_info["due_review"],
            "intraday_pending": deck_info["intraday_pending"],
            "next_review_eta_mins": deck_info["next_review_eta_mins"],
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}
