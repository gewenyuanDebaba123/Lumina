# -*- coding: utf-8 -*-
"""
Persistent state, curated Bing Spotlight wallpapers, daily poetic word,
rich IELTS dictionary loader/merger, cloud sync status, explicit check-in tracking,
FSRS auto-enablement with 3-hour intra-day consolidation steps, and live Anki collection queries.
"""

from __future__ import annotations

import datetime
import json
import math
import random
import time
from pathlib import Path
from typing import Any

ADDON_DIR = Path(__file__).resolve().parent
STATE_FILE = ADDON_DIR / "user_state.json"
RICH_DICT_FILE = ADDON_DIR / "data" / "ielts_rich.json"
WALLPAPER_CATALOG_FILE = ADDON_DIR / "data" / "wallpapers.json"
WALLPAPER_DIR = ADDON_DIR / "web" / "wallpapers"

ALLOWED_ROUND_SIZES = (10, 15, 20)
ALLOWED_FONT_SIZES = ("sm", "md", "lg")
WP_GRID_COUNT = 6
WP_REFRESH_COOLDOWN_SEC = 10.0

DEFAULT_WALLPAPERS: list[dict[str, str]] = [
    {
        "id": "cantabria",
        "file": "cantabria.jpg",
        "title": "Cantabria Coast",
        "subtitle": "西班牙坎塔布里亚 · 海岸隐修院与暮浪",
        "credit": "Getty Images · Bing Spotlight UHD",
    },
    {
        "id": "glacier",
        "file": "glacier.jpg",
        "title": "Trail of Cedars",
        "subtitle": "美国冰川国家公园 · 静谧雪松林",
        "credit": "Getty Images · Bing Spotlight UHD",
    },
    {
        "id": "bryce",
        "file": "bryce.jpg",
        "title": "Bryce Snowfall",
        "subtitle": "美国布莱斯峡谷国家公园 · 初雪薄雾",
        "credit": "Alamy · Bing Spotlight UHD",
    },
    {
        "id": "powell",
        "file": "powell.jpg",
        "title": "Face Canyon",
        "subtitle": "美国鲍威尔湖 · 落日峡谷余晖",
        "credit": "Minden Pictures · Bing Spotlight UHD",
    },
    {
        "id": "norway",
        "file": "norway.jpg",
        "title": "Troms Fjord",
        "subtitle": "挪威特罗姆斯峡湾 · 暮色满月与座头鲸",
        "credit": "Minden Pictures · Bing Spotlight UHD",
    },
]


def _load_wallpapers_catalog() -> list[dict[str, str]]:
    """Load the 100-item curated landscape catalog, keeping only verified files on disk."""
    items: list[dict[str, str]] = []
    seen_ids: set[str] = set()
    try:
        if WALLPAPER_CATALOG_FILE.exists():
            raw = json.loads(WALLPAPER_CATALOG_FILE.read_text(encoding="utf-8"))
            if isinstance(raw, list):
                for entry in raw:
                    if not isinstance(entry, dict):
                        continue
                    wid = str(entry.get("id") or "").strip()
                    fname = str(entry.get("file") or "").strip()
                    if not wid or not fname or wid in seen_ids:
                        continue
                    if (WALLPAPER_DIR / fname).exists():
                        seen_ids.add(wid)
                        items.append(
                            {
                                "id": wid,
                                "file": fname,
                                "title": str(entry.get("title") or wid).strip(),
                                "subtitle": str(entry.get("subtitle") or "").strip(),
                                "credit": str(entry.get("credit") or "").strip(),
                            }
                        )
    except Exception:
        pass
    if not items:
        return [dict(w) for w in DEFAULT_WALLPAPERS]
    return items


WALLPAPERS: list[dict[str, str]] = _load_wallpapers_catalog()
_WALLPAPER_BY_ID: dict[str, dict[str, str]] = {w["id"]: w for w in WALLPAPERS}

# Evocative daily Home screen words (changes automatically every day, just like 不背单词!)
DAILY_WORDS: list[tuple[str, str]] = [
    ("Solstice", "至日；冬夏之交的静谧时刻"),
    ("Serendipity", "不期而遇的美好"),
    ("Snowscape", "苍茫雪景"),
    ("Halcyon", "宁静而美好的岁月"),
    ("Luminous", "微光闪烁的；明澈的"),
    ("Ephemeral", "转瞬即逝的"),
    ("Resilience", "韧性；复原之力"),
    ("Wanderlust", "漫游世界的渴望"),
    ("Tranquil", "静谧安宁的"),
    ("Horizon", "地平线；眼界"),
    ("Equinox", "春分与秋分；昼夜平分之时"),
    ("Verdant", "苍翠葱郁的"),
    ("Zephyr", "和煦的西风"),
    ("Solitude", "清醒而丰盈的独处"),
    ("Cascade", "飞瀑；倾泻而下"),
    ("Eloquent", "雄辩而富有感染力的"),
    ("Ethereal", "空灵轻盈的"),
    ("Aurora", "极光；曙光"),
    ("Mellifluous", "宛转悦耳的"),
    ("Vellichor", "旧书店里时光沉淀的气息"),
    ("Sonder", "觉察众生皆有各自悲欢的顿悟"),
    ("Petrichor", "雨落干土时的清新泥香"),
    ("Apricity", "冬日暖阳的温润"),
    ("Numinous", "令人敬畏而神圣的"),
    ("Quiescent", "沉静蛰伏的"),
    ("Labyrinth", "曲折迷宫"),
    ("Aureate", "镀金般灿烂的"),
    ("Crepuscular", "黄昏薄暮的"),
    ("Ineffable", "难以言喻的美妙"),
    ("Liminal", "临界与过渡之境"),
    ("Nocturne", "夜曲；夜景画"),
    ("Opaline", "如蛋白石般流光溢彩的"),
    ("Pellucid", "清澈透明的"),
    ("Reverie", "白日梦；沉醉的遐思"),
    ("Sylvan", "幽林深处的"),
    ("Talisman", "护身符；信念寄托"),
    ("Umbra", "本影；深邃的暗影"),
    ("Vespertine", "傍晚盛放的"),
    ("Wistful", "淡淡眷恋与怅惘的"),
    ("Zenith", "天顶；鼎盛之巅"),
    ("Alpenglow", "日落映照雪峰的玫瑰余晖"),
    ("Brumal", "深冬寒冽的"),
    ("Celestial", "苍穹星辰的"),
    ("Driftwood", "随波远行的浮木"),
    ("Evensong", "暮色晚祷之声"),
]

_rich_cache: dict[str, dict[str, Any]] | None = None


def get_daily_word() -> tuple[str, str]:
    idx = datetime.date.today().toordinal() % len(DAILY_WORDS)
    return DAILY_WORDS[idx]


def load_rich_dict() -> dict[str, dict[str, Any]]:
    global _rich_cache
    if _rich_cache is not None:
        return _rich_cache
    try:
        if RICH_DICT_FILE.exists():
            with open(RICH_DICT_FILE, "r", encoding="utf-8") as f:
                _rich_cache = json.load(f)
                return _rich_cache
    except Exception:
        pass
    _rich_cache = {}
    return _rich_cache


def merge_rich_entries(entries: list[dict[str, Any]]) -> None:
    """Persist enriched metadata for newly imported or added words into ielts_rich.json."""
    global _rich_cache
    d = dict(load_rich_dict())
    for e in entries:
        w = (e.get("word") or "").strip()
        if not w:
            continue
        k = w.lower()
        d[k] = {
            "word": w,
            "syllables": (e.get("syllables") or w).strip(),
            "ipa": (e.get("ipa") or "").strip(),
            "pos": (e.get("pos") or "").strip(),
            "meaning": (e.get("meaning") or "").strip(),
            "defs": e.get("defs") or [],
            "note": (e.get("note") or "").strip(),
            "speak": (e.get("speak") or w).strip(),
            "example_en": (e.get("example_en") or "").strip(),
            "example_cn": (e.get("example_cn") or "").strip(),
            "collocations": e.get("collocations") or [],
            "derivatives": e.get("derivatives") or [],
            "synonyms": e.get("synonyms") or [],
        }
    _rich_cache = d
    try:
        RICH_DICT_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(RICH_DICT_FILE, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def lookup_rich_entry(word: str) -> dict[str, Any]:
    d = load_rich_dict()
    key = (word or "").strip().lower()
    if key in d:
        return d[key]
    # Also check primary token before "=" if compound entry like "accordingly = thus"
    if "=" in key:
        head = key.split("=", 1)[0].strip()
        if head in d:
            return d[head]
    return {
        "word": word,
        "syllables": word,
        "ipa": "",
        "pos": "",
        "meaning": "",
        "defs": [],
        "note": "",
        "speak": word,
        "example_en": "",
        "example_cn": "",
        "collocations": [],
        "derivatives": [],
        "synonyms": [],
    }


def load_user_state() -> dict[str, Any]:
    defaults: dict[str, Any] = {
        "wallpaper": "cantabria",
        "wp_deck_order": [],
        "wp_deck_cursor": 0,
        "wp_displayed_ids": [],
        "wp_last_refresh_ts": 0.0,
        "accent": "uk",
        "font_size": "md",
        "auto_audio": True,
        "auto_example_audio": True,
        "show_native_toolbar": False,
        "round_size": 15,
        "post_review_spelling": True,
        "spelling_skip_count": 0,
        "spelling_nudge_shown": False,
        "learn_dots_tip_dismissed": False,
        "fsrs_steps_initialized": False,
        "search_history": [],
        "checkins": [],
        "active_rounds": {},
        "ai_provider": "gemini",
        "ai_api_key": "",
        "ai_base_url": "https://api.openai.com/v1",
        "ai_model": "gemini-2.5-flash",
    }
    try:
        if STATE_FILE.exists():
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            if isinstance(loaded, dict):
                defaults.update(loaded)
    except Exception:
        pass
    # Strictly clamp round_size to 10 / 15 / 20 and font_size to sm / md / lg
    if defaults.get("round_size") not in ALLOWED_ROUND_SIZES:
        defaults["round_size"] = 15
    if defaults.get("font_size") not in ALLOWED_FONT_SIZES:
        defaults["font_size"] = "md"
    return defaults


def save_user_state(state: dict[str, Any]) -> None:
    try:
        if state.get("round_size") not in ALLOWED_ROUND_SIZES:
            state["round_size"] = 15
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def get_saved_round(did: int, mode: str) -> dict[str, Any] | None:
    st = load_user_state()
    rounds = st.get("active_rounds")
    if not isinstance(rounds, dict):
        return None
    entry = rounds.get(f"{int(did)}:{mode}")
    if isinstance(entry, dict) and entry.get("queue"):
        return entry
    return None


def save_active_round(did: int, mode: str, snapshot: dict[str, Any] | None) -> None:
    """Persist or clear an in-progress Learn/Review round so exiting & re-entering resumes seamlessly."""
    st = load_user_state()
    rounds = dict(st.get("active_rounds") or {})
    key = f"{int(did)}:{mode}"
    if snapshot and isinstance(snapshot.get("queue"), list) and len(snapshot["queue"]) > 0:
        rounds[key] = {
            "did": int(did),
            "mode": mode,
            "doneCount": int(snapshot.get("doneCount", 0)),
            "totalCount": int(snapshot.get("totalCount", len(snapshot["queue"]))),
            "queue": snapshot["queue"],
            "completed": snapshot.get("completed") or [],
            "updated_at": int(time.time()),
        }
    else:
        rounds.pop(key, None)
    st["active_rounds"] = rounds
    save_user_state(st)


def ensure_fsrs_and_steps(mw: Any) -> None:
    """
    Silently enable FSRS (next-gen forgetting curve) by default and initialize
    a same-day 3-hour intra-day consolidation step ([180] mins) + 30-min lapse step ([30])
    so words learned today genuinely return a few hours later in Review, then graduate to FSRS.
    """
    col = getattr(mw, "col", None)
    if not col:
        return
    try:
        if not col.get_config("fsrs", False):
            col.set_config("fsrs", True)
    except Exception:
        pass

    st = load_user_state()
    if not st.get("fsrs_steps_initialized", False):
        try:
            for conf in col.decks.all_config():
                changed = False
                new_cfg = conf.get("new") or {}
                delays = [float(x) for x in (new_cfg.get("delays") or [])]
                if delays in ([1.0, 10.0], [10.0], [1.0]):
                    # Because our Learn round already drills 3 consecutive passes in-session,
                    # a single 3-hour (180 min) intra-day consolidation step brings words back
                    # cleanly a few hours later today, before FSRS schedules multi-day reviews.
                    new_cfg["delays"] = [180.0]
                    conf["new"] = new_cfg
                    changed = True
                lapse_cfg = conf.get("lapse") or {}
                ldelays = [float(x) for x in (lapse_cfg.get("delays") or [])]
                if ldelays in ([10.0], []):
                    lapse_cfg["delays"] = [30.0]
                    conf["lapse"] = lapse_cfg
                    changed = True
                if changed:
                    col.decks.update_config(conf)
            st["fsrs_steps_initialized"] = True
            save_user_state(st)
        except Exception:
            pass


def get_current_wallpaper(state: dict[str, Any] | None = None) -> dict[str, str]:
    st = state if state is not None else load_user_state()
    wid = st.get("wallpaper", "cantabria")
    if wid in _WALLPAPER_BY_ID:
        return _WALLPAPER_BY_ID[wid]
    return WALLPAPERS[0]


def _build_shuffled_cycle(
    valid_ids: list[str],
    avoid_front: set[str] | None = None,
    avoid_next: set[str] | None = None,
) -> list[str]:
    """
    Create a Fisher-Yates permutation of all valid_ids such that:
    - Items in avoid_front do not appear at the very front (prevents wrap-around overlap with previous batch)
    - Items in avoid_next are deferred safely toward the back (prevents immediate repeat on the next draw)
    Every valid ID still appears strictly ONCE per cycle.
    """
    avoid_f = set(avoid_front or ())
    avoid_n = set(avoid_next or ())
    pool = list(valid_ids)
    random.shuffle(pool)
    if len(pool) <= WP_GRID_COUNT * 2:
        return pool
    front_ok = [x for x in pool if x not in avoid_f and x not in avoid_n]
    mid_deferred = [x for x in pool if x in avoid_f and x not in avoid_n]
    tail_deferred = [x for x in pool if x in avoid_n]
    random.shuffle(front_ok)
    random.shuffle(mid_deferred)
    random.shuffle(tail_deferred)
    # Place at least WP_GRID_COUNT*2 safe items ahead before mixing in deferred items
    lead = front_ok[: WP_GRID_COUNT * 2]
    rest = front_ok[WP_GRID_COUNT * 2 :] + mid_deferred
    random.shuffle(rest)
    # Keep tail_deferred (just displayed on wrap-around) in the final third so they never repeat soon
    if tail_deferred:
        split_at = max(0, len(rest) - max(WP_GRID_COUNT * 3, len(tail_deferred) * 2))
        back = rest[split_at:] + tail_deferred
        random.shuffle(back)
        rest = rest[:split_at] + back
    return lead + rest


def _ensure_wallpaper_carousel(st: dict[str, Any]) -> bool:
    """Validate & initialize persisted 100-wallpaper non-repeating carousel state. Returns True if mutated."""
    valid_ids = [w["id"] for w in WALLPAPERS]
    valid_set = set(valid_ids)
    target_n = min(WP_GRID_COUNT, len(valid_ids))
    changed = False

    # Sanitize persisted order (remove missing IDs, append any newly added IDs randomly)
    raw_order = [wid for wid in (st.get("wp_deck_order") or []) if wid in valid_set]
    seen_ord: set[str] = set()
    clean_order: list[str] = []
    for wid in raw_order:
        if wid not in seen_ord:
            seen_ord.add(wid)
            clean_order.append(wid)
    missing = [wid for wid in valid_ids if wid not in seen_ord]
    if missing:
        random.shuffle(missing)
        clean_order.extend(missing)
        changed = True
    if len(clean_order) != len(st.get("wp_deck_order") or []):
        changed = True

    cursor = int(st.get("wp_deck_cursor") or 0)
    if cursor < 0 or cursor > len(clean_order):
        cursor = 0
        changed = True

    raw_disp = [wid for wid in (st.get("wp_displayed_ids") or []) if wid in valid_set]
    disp: list[str] = []
    for wid in raw_disp:
        if wid not in disp:
            disp.append(wid)

    # First-time initialization (or corrupted/too-short displayed list)
    if len(disp) != target_n:
        active_id = get_current_wallpaper(st)["id"]
        clean_order = _build_shuffled_cycle(valid_ids)
        if active_id in clean_order:
            clean_order.remove(active_id)
            clean_order.insert(0, active_id)
        disp = clean_order[:target_n]
        cursor = target_n
        changed = True

    if changed:
        st["wp_deck_order"] = clean_order
        st["wp_deck_cursor"] = cursor
        st["wp_displayed_ids"] = disp
    return changed


def get_wallpaper_cooldown_remaining(st: dict[str, Any], now_ts: float | None = None) -> float:
    now = float(now_ts if now_ts is not None else time.time())
    last_ts = float(st.get("wp_last_refresh_ts") or 0.0)
    if last_ts <= 0.0 or last_ts > now + 2.0:
        # Guard against backwards clock jumps so user is never stuck in permanent cooldown
        return 0.0
    rem = WP_REFRESH_COOLDOWN_SEC - (now - last_ts)
    return max(0.0, rem)


def get_displayed_wallpapers(
    addon_pkg: str,
    state: dict[str, Any] | None = None,
) -> tuple[list[dict[str, str]], int, int]:
    """Return (6 displayed wallpaper dicts with URL, cooldown_remaining_ceil_sec, total_pool_size)."""
    st = state if state is not None else load_user_state()
    if _ensure_wallpaper_carousel(st):
        save_user_state(st)
    items: list[dict[str, str]] = []
    for wid in st.get("wp_displayed_ids") or []:
        wp = _WALLPAPER_BY_ID.get(wid)
        if wp:
            items.append({**wp, "url": f"/_addons/{addon_pkg}/web/wallpapers/{wp['file']}"})
    rem = get_wallpaper_cooldown_remaining(st)
    rem_sec = int(math.ceil(rem)) if rem > 0.05 else 0
    return items, rem_sec, len(WALLPAPERS)


def refresh_wallpaper_batch(
    addon_pkg: str,
    now_ts: float | None = None,
) -> dict[str, Any]:
    """
    Draw the next 6 completely random, non-repeating wallpapers from the 100-item catalog.
    Enforces a strict 10-second persisted cooldown and guarantees zero duplicates within a batch
    and zero repeats across all 100 photos (including across wrap-around boundaries).
    """
    now = float(now_ts if now_ts is not None else time.time())
    st = load_user_state()
    _ensure_wallpaper_carousel(st)

    rem = get_wallpaper_cooldown_remaining(st, now_ts=now)
    if rem > 0.05:
        wait_sec = int(math.ceil(rem))
        return {
            "ok": False,
            "reason": "cooldown",
            "wait": wait_sec,
            "active_id": get_current_wallpaper(st)["id"],
            "pool_size": len(WALLPAPERS),
        }

    valid_ids = [w["id"] for w in WALLPAPERS]
    target_n = min(WP_GRID_COUNT, len(valid_ids))
    order: list[str] = list(st.get("wp_deck_order") or [])
    cursor: int = int(st.get("wp_deck_cursor") or 0)
    prev_disp: list[str] = list(st.get("wp_displayed_ids") or [])
    prev_set = set(prev_disp)

    picked: list[str] = []
    picked_set: set[str] = set()

    # 1. Drain remaining undrawn wallpapers in the current cycle
    while cursor < len(order) and len(picked) < target_n:
        cand = order[cursor]
        cursor += 1
        if cand in _WALLPAPER_BY_ID and cand not in picked_set and cand not in prev_set:
            picked.append(cand)
            picked_set.add(cand)

    # 2. If current cycle ran out mid-batch, generate a brand-new full shuffled cycle
    if len(picked) < target_n:
        tail_from_old = list(picked)
        new_order = _build_shuffled_cycle(
            valid_ids,
            avoid_front=prev_set | picked_set,
            avoid_next=set(tail_from_old),
        )
        new_cursor = 0
        while new_cursor < len(new_order) and len(picked) < target_n:
            cand = new_order[new_cursor]
            new_cursor += 1
            if cand in _WALLPAPER_BY_ID and cand not in picked_set:
                picked.append(cand)
                picked_set.add(cand)
        order = new_order
        cursor = new_cursor

    # Safety fallback for tiny custom pools (< 12 files)
    if len(picked) < target_n:
        for wid in valid_ids:
            if wid not in picked_set:
                picked.append(wid)
                picked_set.add(wid)
                if len(picked) >= target_n:
                    break

    st["wp_deck_order"] = order
    st["wp_deck_cursor"] = cursor
    st["wp_displayed_ids"] = picked
    st["wp_last_refresh_ts"] = now
    save_user_state(st)

    items = [
        {**_WALLPAPER_BY_ID[wid], "url": f"/_addons/{addon_pkg}/web/wallpapers/{_WALLPAPER_BY_ID[wid]['file']}"}
        for wid in picked
        if wid in _WALLPAPER_BY_ID
    ]
    return {
        "ok": True,
        "cooldown": int(WP_REFRESH_COOLDOWN_SEC),
        "wallpapers": items,
        "active_id": get_current_wallpaper(st)["id"],
        "pool_size": len(WALLPAPERS),
    }


def record_checkin_today() -> tuple[bool, int]:
    st = load_user_state()
    today_str = datetime.date.today().isoformat()
    checkins = list(st.get("checkins", []))
    newly = today_str not in checkins
    if newly:
        checkins.append(today_str)
        checkins = sorted(set(checkins))
        st["checkins"] = checkins
        save_user_state(st)
    return newly, compute_streak(set(checkins))


def compute_streak(date_strings: set[str]) -> int:
    today = datetime.date.today()
    dates: set[datetime.date] = set()
    for s in date_strings:
        try:
            dates.add(datetime.date.fromisoformat(s))
        except Exception:
            pass
    streak = 0
    cursor = today
    if cursor not in dates and (cursor - datetime.timedelta(days=1)) in dates:
        cursor = cursor - datetime.timedelta(days=1)
    while cursor in dates:
        streak += 1
        cursor -= datetime.timedelta(days=1)
    return streak


def get_sync_info(mw: Any) -> dict[str, Any]:
    """Read live AnkiWeb cloud sync account info."""
    username = ""
    signed_in = False
    try:
        pm = getattr(mw, "pm", None)
        if pm:
            if hasattr(pm, "sync_username"):
                username = pm.sync_username() or ""
            prof = getattr(pm, "profile", None) or {}
            if not username:
                username = prof.get("syncUser") or ""
            signed_in = bool(prof.get("syncKey") or username)
    except Exception:
        pass
    return {"signed_in": signed_in, "username": username}


def get_active_deck_info(mw: Any) -> dict[str, Any]:
    col = getattr(mw, "col", None)
    if not col:
        return {
            "did": 1,
            "name": "IELTS 雅思词汇",
            "new_count": 0,
            "learn_count": 0,
            "review_count": 0,
            "due_review": 0,
            "intraday_pending": 0,
            "next_review_eta_mins": 0,
            "total_cards": 0,
            "learned_cards": 0,
            "unseen_cards": 0,
            "mastered_cards": 0,
            "learning_cards": 0,
            "per_day": 20,
            "days_left": 0,
            "fsrs_enabled": True,
            "all_decks": [],
        }

    tree = col.sched.deck_due_tree()
    children = list(tree.children) if tree and tree.children else []

    all_decks = []
    for node in children:
        total = col.db.scalar("SELECT count() FROM cards WHERE did = ?", node.deck_id) or 0
        if node.deck_id == 1 and total == 0 and len(children) > 1:
            continue
        all_decks.append(
            {
                "did": node.deck_id,
                "name": node.name,
                "new_count": int(node.new_count),
                "learn_count": int(node.learn_count),
                "review_count": int(node.review_count),
                "total": int(total),
            }
        )

    selected_did = col.decks.selected()
    chosen = None
    for d in all_decks:
        if d["did"] == selected_did:
            chosen = d
            break
    if chosen is None and all_decks:
        chosen = all_decks[0]
        try:
            col.decks.select(chosen["did"])
        except Exception:
            pass

    if chosen is None:
        return {
            "did": 1,
            "name": "我的词书",
            "new_count": 0,
            "learn_count": 0,
            "review_count": 0,
            "due_review": 0,
            "intraday_pending": 0,
            "next_review_eta_mins": 0,
            "total_cards": 0,
            "learned_cards": 0,
            "unseen_cards": 0,
            "mastered_cards": 0,
            "learning_cards": 0,
            "per_day": 20,
            "days_left": 0,
            "fsrs_enabled": True,
            "all_decks": [],
        }

    did = chosen["did"]
    total_cards = chosen["total"]
    unseen_cards = col.db.scalar("SELECT count() FROM cards WHERE did = ? AND type = 0 AND queue != -1", did) or 0
    mastered_cards = col.db.scalar("SELECT count() FROM cards WHERE did = ? AND (queue = -1 OR (type = 2 AND ivl >= 7))", did) or 0
    learned_cards = max(0, total_cards - unseen_cards)
    learning_cards = max(0, learned_cards - mastered_cards)

    # Calculate true due review count right now vs pending intra-day learning cards (e.g., due in 3 hours)
    now_sec = int(time.time())
    try:
        collapse = int(col.get_config("collapseTime", 1200) or 1200)
    except Exception:
        collapse = 1200
    today_idx = int(getattr(col.sched, "today", 0) or 0)

    due_lrn_now = int(
        col.db.scalar(
            "SELECT count() FROM cards WHERE did = ? AND queue = 1 AND due <= ?",
            did,
            now_sec + collapse,
        )
        or 0
    )
    due_day_lrn = int(
        col.db.scalar(
            "SELECT count() FROM cards WHERE did = ? AND queue = 3 AND due <= ?",
            did,
            today_idx,
        )
        or 0
    )
    due_rev_now = int(
        col.db.scalar(
            "SELECT count() FROM cards WHERE did = ? AND queue = 2 AND due <= ?",
            did,
            today_idx,
        )
        or 0
    )
    due_review_now = due_lrn_now + due_day_lrn + due_rev_now

    intraday_pending = int(
        col.db.scalar(
            "SELECT count() FROM cards WHERE did = ? AND queue = 1 AND due > ?",
            did,
            now_sec + collapse,
        )
        or 0
    )
    next_due_sec = col.db.scalar(
        "SELECT min(due) FROM cards WHERE did = ? AND queue = 1 AND due > ?",
        did,
        now_sec + collapse,
    )
    next_review_eta_mins = 0
    if next_due_sec:
        next_review_eta_mins = max(1, int(math.ceil((int(next_due_sec) - now_sec) / 60.0)))

    per_day = 20
    try:
        conf = col.decks.config_dict_for_deck_id(did)
        per_day = int(conf.get("new", {}).get("perDay", 20))
    except Exception:
        per_day = 20

    fsrs_enabled = True
    try:
        fsrs_enabled = bool(col.get_config("fsrs", True))
    except Exception:
        pass

    days_left = math.ceil(unseen_cards / per_day) if (per_day > 0 and unseen_cards > 0) else 0

    return {
        "did": did,
        "name": chosen["name"],
        "new_count": chosen["new_count"],
        "learn_count": due_lrn_now + due_day_lrn,
        "review_count": due_rev_now,
        "due_review": due_review_now,
        "intraday_pending": intraday_pending,
        "next_review_eta_mins": next_review_eta_mins,
        "total_cards": total_cards,
        "learned_cards": learned_cards,
        "unseen_cards": unseen_cards,
        "mastered_cards": mastered_cards,
        "learning_cards": learning_cards,
        "per_day": per_day,
        "days_left": days_left,
        "fsrs_enabled": fsrs_enabled,
        "all_decks": all_decks,
    }


def get_study_stats(mw: Any, user_state: dict[str, Any]) -> dict[str, Any]:
    col = getattr(mw, "col", None)
    today_date = datetime.date.today()
    today_iso = today_date.isoformat()
    monday = today_date - datetime.timedelta(days=today_date.weekday())
    day_labels = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]

    explicit_checkins: set[str] = set(user_state.get("checkins", []))
    checked_in_today = today_iso in explicit_checkins

    today_words = 0
    total_words = 0
    today_mins = 0
    total_mins = 0
    daily_counts: dict[str, int] = {}

    if col:
        try:
            day_cutoff = col.sched.day_cutoff
            today_start_ms = int((day_cutoff - 86400) * 1000)
        except Exception:
            t0 = datetime.datetime.combine(today_date, datetime.time.min).timestamp()
            today_start_ms = int(t0 * 1000)

        today_words = int(
            col.db.scalar("SELECT count(DISTINCT cid) FROM revlog WHERE id >= ?", today_start_ms) or 0
        )
        total_words = int(col.db.scalar("SELECT count(DISTINCT cid) FROM revlog") or 0)
        today_ms = col.db.scalar("SELECT coalesce(sum(time), 0) FROM revlog WHERE id >= ?", today_start_ms) or 0
        total_ms = col.db.scalar("SELECT coalesce(sum(time), 0) FROM revlog") or 0
        today_mins = int(round(today_ms / 60000.0))
        total_mins = int(round(total_ms / 60000.0))

        rows = col.db.all("SELECT id, cid FROM revlog ORDER BY id DESC LIMIT 6000")
        per_day_cids: dict[str, set[int]] = {}
        for rid, cid in rows:
            try:
                ds = datetime.datetime.fromtimestamp(rid / 1000.0).date().isoformat()
                per_day_cids.setdefault(ds, set()).add(cid)
            except Exception:
                pass
        for ds, s in per_day_cids.items():
            daily_counts[ds] = len(s)

    streak = compute_streak(explicit_checkins)

    week_days = []
    for i in range(7):
        d = monday + datetime.timedelta(days=i)
        ds = d.isoformat()
        week_days.append(
            {
                "label": day_labels[i],
                "day": d.day,
                "iso": ds,
                "is_today": d == today_date,
                "checked": ds in explicit_checkins,
                "studied": daily_counts.get(ds, 0),
            }
        )

    chart_7d = []
    max_7d = 1
    for offset in range(6, -1, -1):
        d = today_date - datetime.timedelta(days=offset)
        ds = d.isoformat()
        cnt = daily_counts.get(ds, 0)
        if cnt > max_7d:
            max_7d = cnt
        chart_7d.append(
            {
                "label": f"{d.month}/{d.day}",
                "count": cnt,
                "is_today": offset == 0,
            }
        )

    return {
        "today_words": today_words,
        "total_words": total_words,
        "today_mins": today_mins,
        "total_mins": total_mins,
        "streak": streak,
        "checked_in_today": checked_in_today,
        "week_days": week_days,
        "chart_7d": chart_7d,
        "max_7d": max_7d,
    }


def get_deck_vocabulary_list(mw: Any, did: int) -> list[dict[str, Any]]:
    col = getattr(mw, "col", None)
    if not col:
        return []
    rows = col.db.all(
        """
        SELECT c.id, c.nid, c.type, c.queue, c.ivl, n.flds, n.tags
        FROM cards c
        JOIN notes n ON c.nid = n.id
        WHERE c.did = ?
        ORDER BY c.id ASC
        """,
        did,
    )
    items = []
    for cid, nid, ctype, queue, ivl, flds, tags in rows:
        parts = flds.split("\x1f")
        word = parts[0].strip() if len(parts) > 0 else ""
        meaning = parts[1].strip() if len(parts) > 1 else ""
        note = parts[2].strip() if len(parts) > 2 else ""
        speak = parts[3].strip() if len(parts) > 3 and parts[3].strip() else word
        rich = lookup_rich_entry(word)
        tag_list = [t for t in (tags or "").split() if t]
        starred = "starred" in tag_list
        if queue == -1:
            status = "mastered"
        elif ctype == 0:
            status = "new"
        elif ctype == 2 and ivl >= 7:
            status = "mastered"
        else:
            status = "learning"

        items.append(
            {
                "cid": cid,
                "nid": nid,
                "word": word,
                "syllables": rich.get("syllables") or word,
                "ipa": rich.get("ipa", ""),
                "pos": rich.get("pos", ""),
                "meaning": meaning or rich.get("meaning", ""),
                "note": note,
                "speak": speak,
                "example_en": rich.get("example_en", ""),
                "example_cn": rich.get("example_cn", ""),
                "collocations": rich.get("collocations", []),
                "synonyms": rich.get("synonyms", []),
                "starred": starred,
                "status": status,
                "suspended": queue == -1,
            }
        )
    return items
