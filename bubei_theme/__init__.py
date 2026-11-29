# -*- coding: utf-8 -*-
"""
不背单词沉浸主题 (BuBei Studio Theme) v5.0 for Anki
- True 不背单词 Study Round Engine (Learn 4-Choice + 3-Dot Consecutive Mastery;
  Review 认识 Green Seal / 模糊 No Badge + 4-Choice Re-queue / 忘记了 Only Next + 4-Choice Re-queue;
  Post-Round Summary + Optional Alpha-Only Spelling Test + One-Time Skip Nudge)
- Auto-enabled FSRS Next-Gen Forgetting Curve + 3-Hour Same-Day Consolidation Step
- Home Screen Pull-Down Authoritative Bilingual Dictionary Search (Collins / Oxford / Youdao EN & CN)
- Dark-Indigo Floating Synonym Mini-Dictionary Popover
- Studio UK/US Human & Neural Pronunciation (Zero robotic voice)
- 100% Free Smart Importer (Apple Vision OCR + Free Authoritative Dictionary Auto-Enrichment + Optional Gemini/OpenAI)
- Custom Rainbow ANKI macOS App Icon + Zero Top/Bottom Black Bars + Zero Hover Lift + Zero Tab Shift + Zero Wallpaper Drag Bug
"""

from __future__ import annotations

import ctypes
import ctypes.util
import json
import os
import sys
import threading
import urllib.parse
from pathlib import Path
from typing import Any

from aqt import gui_hooks, mw
from aqt.qt import QAction, QApplication, QFileDialog, QIcon, QTimer, QWidget
from aqt.theme import Theme, theme_manager

APP_NAME = "Lumina"

from . import audio
from .ai_importer import extract_from_file_or_text
from .dict_api import lookup_word_detail, search_dictionary
from .home_view import render_home_css, render_home_html
from .reviewer_view import render_reviewer_card_html, render_reviewer_head
from .state import (
    ADDON_DIR,
    ALLOWED_ROUND_SIZES,
    ensure_fsrs_and_steps,
    get_active_deck_info,
    get_deck_vocabulary_list,
    load_user_state,
    merge_rich_entries,
    record_checkin_today,
    refresh_wallpaper_batch,
    save_active_round,
    save_user_state,
)
from .study_engine import commit_card_to_anki, fetch_round_payload

ADDON_PKG = mw.addonManager.addonFromModule(__name__)
mw.addonManager.setWebExports(__name__, r"(?:web|audio_cache)/.*")

_just_finished_session = False
_title_patched = False
_drop_patched = False
_orig_set_title = None
_bar_originals: dict[int, dict[str, Any]] = {}
_badge_timer: QTimer | None = None
_objc_helpers: dict[str, Any] | None = None


def _get_objc_helpers() -> dict[str, Any] | None:
    """Lazily initialize ARM64-safe typed objc_msgSend wrappers for macOS Dock badge & Menu Bar title."""
    global _objc_helpers
    if sys.platform != "darwin":
        return None
    if _objc_helpers is not None:
        return _objc_helpers
    try:
        objc = ctypes.CDLL(ctypes.util.find_library("objc") or "/usr/lib/libobjc.A.dylib")
        ctypes.CDLL("/System/Library/Frameworks/Foundation.framework/Foundation")
        ctypes.CDLL("/System/Library/Frameworks/AppKit.framework/AppKit")

        objc.objc_getClass.argtypes = [ctypes.c_char_p]
        objc.objc_getClass.restype = ctypes.c_void_p
        objc.sel_registerName.argtypes = [ctypes.c_char_p]
        objc.sel_registerName.restype = ctypes.c_void_p

        msg0 = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(("objc_msgSend", objc))
        msg0_void = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p)(("objc_msgSend", objc))
        msg1_cstr = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_char_p)(("objc_msgSend", objc))
        msg1_int = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_long)(("objc_msgSend", objc))
        msg1_void = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(("objc_msgSend", objc))

        _objc_helpers = {
            "NSApplication": objc.objc_getClass(b"NSApplication"),
            "NSString": objc.objc_getClass(b"NSString"),
            "s_shared": objc.sel_registerName(b"sharedApplication"),
            "s_dockTile": objc.sel_registerName(b"dockTile"),
            "s_setBadge": objc.sel_registerName(b"setBadgeLabel:"),
            "s_display": objc.sel_registerName(b"display"),
            "s_str": objc.sel_registerName(b"stringWithUTF8String:"),
            "s_mainMenu": objc.sel_registerName(b"mainMenu"),
            "s_itemAtIndex": objc.sel_registerName(b"itemAtIndex:"),
            "s_submenu": objc.sel_registerName(b"submenu"),
            "s_setTitle": objc.sel_registerName(b"setTitle:"),
            "msg0": msg0,
            "msg0_void": msg0_void,
            "msg1_cstr": msg1_cstr,
            "msg1_int": msg1_int,
            "msg1_void": msg1_void,
        }
        return _objc_helpers
    except Exception:
        return None


def _macos_set_dock_badge(label: str) -> None:
    h = _get_objc_helpers()
    if not h:
        return
    try:
        nsapp = h["msg0"](h["NSApplication"], h["s_shared"])
        if not nsapp:
            return
        tile = h["msg0"](nsapp, h["s_dockTile"])
        if not tile:
            return
        ns_str = h["msg1_cstr"](h["NSString"], h["s_str"], (label or "").encode("utf-8"))
        h["msg1_void"](tile, h["s_setBadge"], ns_str)
        h["msg0_void"](tile, h["s_display"])
    except Exception:
        pass


def _macos_set_menubar_title(title: str) -> None:
    h = _get_objc_helpers()
    if not h:
        return
    try:
        nsapp = h["msg0"](h["NSApplication"], h["s_shared"])
        if not nsapp:
            return
        menu = h["msg0"](nsapp, h["s_mainMenu"])
        if not menu:
            return
        first_item = h["msg1_int"](menu, h["s_itemAtIndex"], 0)
        if not first_item:
            return
        sub = h["msg0"](first_item, h["s_submenu"])
        ns_str = h["msg1_cstr"](h["NSString"], h["s_str"], title.encode("utf-8"))
        h["msg1_void"](first_item, h["s_setTitle"], ns_str)
        if sub:
            h["msg1_void"](sub, h["s_setTitle"], ns_str)
    except Exception:
        pass


def _update_dock_badge(total_unfinished: int | None = None) -> None:
    """Display unfinished Learn + Review word count as a live macOS Dock red notification badge."""
    try:
        if total_unfinished is None:
            if not getattr(mw, "col", None):
                return
            deck = get_active_deck_info(mw)
            total_unfinished = int(deck.get("new_count", 0)) + int(deck.get("due_review", 0))
        cnt = max(0, int(total_unfinished))
        _macos_set_dock_badge(str(cnt) if cnt > 0 else "")
    except Exception:
        pass


def _ensure_badge_timer() -> None:
    """Refresh Dock badge every 60s so newly due intra-day FSRS reviews appear automatically."""
    global _badge_timer
    if _badge_timer is not None:
        return
    try:
        _badge_timer = QTimer(mw)
        _badge_timer.setInterval(60_000)
        _badge_timer.timeout.connect(_update_dock_badge)
        _badge_timer.start()
    except Exception:
        pass

TOOLBAR_CSS = """
<style id="bubei-toolbar-css">
html, body { background: #0e131d !important; margin: 0 !important; padding: 0 !important; overflow: hidden !important; }
.header { padding: 6px 16px 2px 16px !important; border-bottom: none !important; background: #0e131d !important; }
body.fancy .toolbar, body.fancy:not(.flat) .toolbar, .toolbar {
  background: rgba(255, 255, 255, 0.06) !important;
  border: 1px solid rgba(255, 255, 255, 0.10) !important;
  border-radius: 999px !important;
  box-shadow: none !important;
}
body.fancy .hitem, .hitem {
  background: transparent !important; border: none !important; border-radius: 999px !important;
  color: rgba(226, 232, 240, 0.78) !important; font-size: 13px !important; padding: 5px 14px !important;
}
body.fancy .hitem:hover, .hitem:hover { background: rgba(255, 255, 255, 0.12) !important; color: #fff !important; }
</style>
"""


def _show_native_enabled() -> bool:
    return bool(load_user_state().get("show_native_toolbar", False))


def _apply_custom_icon() -> None:
    """Apply the custom rainbow magnifying-glass icon and Lumina display branding."""
    try:
        app = QApplication.instance()
        if app is not None:
            app.setApplicationDisplayName(APP_NAME)
        for fname in ("anki_rainbow.png", "anki_rainbow.icns"):
            p = ADDON_DIR / "web" / fname
            if p.exists():
                icon = QIcon(str(p))
                if not icon.isNull():
                    mw.setWindowIcon(icon)
                    if app is not None:
                        app.setWindowIcon(icon)
                    break
        _macos_set_menubar_title(APP_NAME)
    except Exception:
        pass


def _collapse_bar_widget(bar: Any) -> None:
    """Safely collapse and hide TopWebView / BottomWebView using base QWidget calls (ZERO recursion)."""
    try:
        QWidget.setMinimumHeight(bar, 0)
        QWidget.setMaximumHeight(bar, 0)
        QWidget.setFixedHeight(bar, 0)
        QWidget.setVisible(bar, False)
    except Exception:
        pass


def _restore_bar_widget(bar: Any, default_h: int) -> None:
    try:
        QWidget.setMinimumHeight(bar, 0)
        QWidget.setMaximumHeight(bar, 16777215)
        QWidget.setFixedHeight(bar, default_h)
        QWidget.setVisible(bar, True)
    except Exception:
        pass


def _guard_bar_widget(bar: Any, default_h: int) -> None:
    """Wrap show/animate_height/adjustHeightToFit on a bar without ever calling bar.hide() recursively."""
    bid = id(bar)
    if bid in _bar_originals:
        return
    origs = {
        "show": getattr(bar, "show", None),
        "animate_height": getattr(bar, "animate_height", None),
        "adjustHeightToFit": getattr(bar, "adjustHeightToFit", None),
    }
    _bar_originals[bid] = origs

    def _guarded_show(*args: Any, **kwargs: Any) -> None:
        if _show_native_enabled():
            _restore_bar_widget(bar, default_h)
            if origs["show"]:
                origs["show"](*args, **kwargs)
        else:
            _collapse_bar_widget(bar)

    def _guarded_anim(*args: Any, **kwargs: Any) -> None:
        if _show_native_enabled():
            if origs["animate_height"]:
                origs["animate_height"](*args, **kwargs)
        else:
            _collapse_bar_widget(bar)

    def _guarded_adjust(*args: Any, **kwargs: Any) -> None:
        if _show_native_enabled():
            if origs["adjustHeightToFit"]:
                origs["adjustHeightToFit"](*args, **kwargs)
        else:
            _collapse_bar_widget(bar)

    try:
        bar.show = _guarded_show
        if origs["animate_height"] is not None:
            bar.animate_height = _guarded_anim
        if origs["adjustHeightToFit"] is not None:
            bar.adjustHeightToFit = _guarded_adjust
    except Exception:
        pass


def _collect_bar_widgets() -> list[tuple[Any, int]]:
    bars: list[tuple[Any, int]] = []
    seen: set[int] = set()
    main_web = getattr(mw, "web", None)

    for candidate, dh in (
        (getattr(mw, "toolbarWeb", None), 38),
        (getattr(getattr(mw, "toolbar", None), "web", None), 38),
        (getattr(mw, "bottomWeb", None), 58),
    ):
        if candidate is not None and candidate is not main_web and id(candidate) not in seen:
            seen.add(id(candidate))
            bars.append((candidate, dh))

    for lay in (getattr(mw, "mainLayout", None), getattr(mw.centralWidget(), "layout", lambda: None)()):
        if lay is None:
            continue
        try:
            for i in range(lay.count()):
                item = lay.itemAt(i)
                w = item.widget() if item else None
                if w is not None and w is not main_web and id(w) not in seen:
                    seen.add(id(w))
                    dh = 58 if "bottom" in type(w).__name__.lower() else 38
                    bars.append((w, dh))
        except Exception:
            pass

    return bars


def _install_drop_guard() -> None:
    """Prevent accidentally dragged internal wallpaper/UI images from triggering Anki's file drop importer."""
    global _drop_patched
    if _drop_patched:
        return
    web = getattr(mw, "web", None)
    if web is None:
        return
    try:
        orig_drop = web.dropEvent
        orig_drag = web.dragEnterEvent

        def _is_internal_drag(ev: Any) -> bool:
            try:
                md = ev.mimeData()
                if md and md.hasUrls():
                    for u in md.urls():
                        s = u.toString()
                        if "127.0.0.1" in s or "localhost" in s or "/_addons/" in s:
                            return True
            except Exception:
                pass
            return False

        def _safe_drag_enter(ev: Any) -> None:
            if _is_internal_drag(ev):
                ev.ignore()
                return
            orig_drag(ev)

        def _safe_drop(ev: Any) -> None:
            if _is_internal_drag(ev):
                ev.ignore()
                return
            orig_drop(ev)

        web.dragEnterEvent = _safe_drag_enter
        web.dropEvent = _safe_drop
        _drop_patched = True
    except Exception:
        pass


def _install_chrome_patches() -> None:
    """Permanently guard TopWebView, BottomWebView, layout margins, window title, and dropEvent."""
    global _title_patched, _orig_set_title

    if not _title_patched:
        try:
            _orig_set_title = mw.setWindowTitle

            def _clean_title(title: str) -> None:
                _orig_set_title(APP_NAME)

            mw.setWindowTitle = _clean_title
            _orig_set_title(APP_NAME)
            _title_patched = True
        except Exception:
            pass

    for lay in (getattr(mw, "mainLayout", None), getattr(mw.centralWidget(), "layout", lambda: None)()):
        if lay is not None:
            try:
                lay.setContentsMargins(0, 0, 0, 0)
                lay.setSpacing(0)
            except Exception:
                pass

    for bar, dh in _collect_bar_widgets():
        _guard_bar_widget(bar, dh)

    _install_drop_guard()


def _sync_chrome_visibility(state: str | None = None) -> None:
    _install_chrome_patches()
    show_native = _show_native_enabled()

    for bar, dh in _collect_bar_widgets():
        if show_native:
            _restore_bar_widget(bar, dh)
        else:
            _collapse_bar_widget(bar)

    try:
        mw.setWindowTitle(APP_NAME)
        _macos_set_menubar_title(APP_NAME)
    except Exception:
        pass


def _focus_web() -> None:
    try:
        if mw.web:
            mw.web.setFocus()
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Hooks
# ---------------------------------------------------------------------------

def on_deck_browser_will_render_content(deck_browser: Any, content: Any) -> None:
    global _just_finished_session
    finished = _just_finished_session
    _just_finished_session = False
    ensure_fsrs_and_steps(mw)
    content.tree = ""
    content.stats = render_home_html(mw, ADDON_PKG, just_finished=finished)
    _update_dock_badge()


def on_deck_browser_did_render(deck_browser: Any) -> None:
    _sync_chrome_visibility("deckBrowser")
    QTimer.singleShot(30, _sync_chrome_visibility)
    QTimer.singleShot(60, _focus_web)


def on_card_will_show(text: str, card: Any, kind: str) -> str:
    if kind in ("reviewQuestion", "reviewAnswer"):
        try:
            return render_reviewer_card_html(mw, card, ADDON_PKG)
        except Exception:
            return text
    return text


def on_reviewer_did_show_question(card: Any) -> None:
    _sync_chrome_visibility("review")
    QTimer.singleShot(30, _focus_web)
    st = load_user_state()
    if st.get("auto_audio", True):
        try:
            fields = card.note().fields
            speak_txt = (fields[3].strip() if len(fields) > 3 and fields[3].strip() else fields[0].strip())
            audio.speak(speak_txt, accent=st.get("accent", "uk"))
        except Exception:
            pass


def on_reviewer_will_play_question_sounds(card: Any, sounds: list[Any]) -> None:
    sounds.clear()


def on_reviewer_will_play_answer_sounds(card: Any, sounds: list[Any]) -> None:
    sounds.clear()


def on_webview_will_set_content(web_content: Any, context: Any) -> None:
    ctx_name = type(context).__name__
    if ctx_name == "DeckBrowser":
        web_content.head += render_home_css()
    elif ctx_name == "Reviewer":
        web_content.head += render_reviewer_head(ADDON_PKG)
    elif ctx_name in ("Toolbar", "TopToolbar"):
        web_content.head += TOOLBAR_CSS


def on_state_did_change(new_state: str, old_state: str) -> None:
    global _just_finished_session
    if new_state == "overview" and old_state == "review":
        _just_finished_session = True
        QTimer.singleShot(0, lambda: mw.moveToState("deckBrowser"))
        return
    _sync_chrome_visibility(new_state)
    _update_dock_badge()


def on_profile_did_open() -> None:
    ensure_fsrs_and_steps(mw)
    _apply_custom_icon()
    _sync_chrome_visibility("deckBrowser")
    _update_dock_badge()
    _ensure_badge_timer()
    QTimer.singleShot(350, _update_dock_badge)
    QTimer.singleShot(350, lambda: _macos_set_menubar_title(APP_NAME))


def on_state_shortcuts_will_change(state: str, shortcuts: list[tuple[str, Any]]) -> None:
    if state == "review":
        blocked = {
            "q", "w", "e", "r", "s", "c", "f", "j", "k", "n", "v", "d",
            "1", "2", "3", "4", " ", "space", "return", "enter",
            "delete", "backspace", "escape", "esc",
        }
        shortcuts[:] = [
            (k, fn) for (k, fn) in shortcuts
            if not (isinstance(k, str) and k.strip().lower() in blocked)
        ]
    elif state == "deckBrowser":
        if not _show_native_enabled():
            blocked = {
                "l", "r", "a", "b", "t", "s", "d", "y",
                "q", "w", "e", "c", "f", "j", "k", "n", "v", "/",
                "1", "2", "3", "4", " ", "space", "return", "enter",
                "delete", "backspace", "escape", "esc",
            }
            shortcuts[:] = [
                (k, fn) for (k, fn) in shortcuts
                if not (isinstance(k, str) and k.strip().lower() in blocked)
            ]


# ---------------------------------------------------------------------------
# Authoritative Bilingual Dictionary Async Handlers
# ---------------------------------------------------------------------------

def _handle_dict_search(raw_q: str) -> None:
    q = urllib.parse.unquote(raw_q or "").strip()
    if not q:
        return
    try:
        deck = get_active_deck_info(mw)
        local_vocab = get_deck_vocabulary_list(mw, deck["did"])
    except Exception:
        local_vocab = []

    def _bg() -> None:
        res = search_dictionary(q, local_vocab=local_vocab, limit=14)

        def _done() -> None:
            if mw.web:
                mw.web.eval(
                    f"window._bbOnDictSearchResult && window._bbOnDictSearchResult({json.dumps(res, ensure_ascii=False)});"
                )

        mw.taskman.run_on_main(_done)

    threading.Thread(target=_bg, daemon=True).start()


def _handle_dict_detail(raw_json: str) -> None:
    try:
        req = json.loads(urllib.parse.unquote(raw_json))
        word = (req.get("word") or "").strip()
        target = (req.get("target") or "syn").strip()
    except Exception:
        return
    if not word:
        return

    def _bg() -> None:
        detail = lookup_word_detail(word, use_network=True)

        def _done() -> None:
            if not mw.web:
                return
            cb = "_bbOnSynDetail" if target == "syn" else "_bbOnSearchDetail"
            mw.web.eval(
                f"window.{cb} && window.{cb}({json.dumps(word, ensure_ascii=False)}, {json.dumps(detail, ensure_ascii=False)});"
            )

        mw.taskman.run_on_main(_done)

    threading.Thread(target=_bg, daemon=True).start()


def _handle_dict_add_word(raw_json: str) -> None:
    try:
        item = json.loads(urllib.parse.unquote(raw_json))
        word = (item.get("word") or "").strip()
    except Exception:
        return
    if not word or not mw.col:
        return

    def _bg() -> None:
        detail = lookup_word_detail(word, use_network=True)
        # Merge provided fields with authoritative lookup
        merged = {
            "word": detail.get("word") or word,
            "syllables": detail.get("syllables") or word,
            "ipa": detail.get("ipa") or item.get("ipa") or "",
            "pos": detail.get("pos") or item.get("pos") or "",
            "meaning": detail.get("meaning") or item.get("meaning") or "",
            "defs": detail.get("defs") or item.get("defs") or [],
            "note": "",
            "speak": word,
            "example_en": detail.get("example_en") or item.get("example_en") or "",
            "example_cn": detail.get("example_cn") or item.get("example_cn") or "",
            "collocations": detail.get("collocations") or item.get("collocations") or [],
            "derivatives": detail.get("derivatives") or [],
            "synonyms": detail.get("synonyms") or item.get("synonyms") or [],
        }

        def _commit_on_main() -> None:
            try:
                deck = get_active_deck_info(mw)
                did = deck["did"]
                # Avoid duplicate insert into same deck
                existing = mw.col.db.all(
                    "SELECT n.flds FROM cards c JOIN notes n ON c.nid = n.id WHERE c.did = ?",
                    did,
                )
                for (flds,) in existing:
                    if flds.split("\x1f")[0].strip().lower() == merged["word"].lower():
                        if mw.web:
                            mw.web.eval(f"window.bbToast && window.bbToast({json.dumps('「' + merged['word'] + '」已在当前词书中')});")
                        return

                model = mw.col.models.by_name("IELTS 雅思词汇卡") or mw.col.models.current()
                if not model:
                    return
                note = mw.col.new_note(model)
                fcount = len(note.fields)
                if fcount >= 1:
                    note.fields[0] = merged["word"]
                if fcount >= 2:
                    m_txt = f"{merged['pos']} {merged['meaning']}".strip() if merged["pos"] else merged["meaning"]
                    note.fields[1] = m_txt
                if fcount >= 3:
                    note.fields[2] = ""
                if fcount >= 4:
                    note.fields[3] = merged["speak"]
                note.add_tag("starred")
                mw.col.add_note(note, did)
                merge_rich_entries([merged])

                st = load_user_state()
                audio.precache_entries_async([merged], accent=st.get("accent", "uk"))

                upd = get_active_deck_info(mw)
                _update_dock_badge(int(upd.get("new_count", 0)) + int(upd.get("due_review", 0)))
                if mw.web:
                    mw.web.eval(
                        f"window._bbUpdateHomeCounts && window._bbUpdateHomeCounts({json.dumps(upd)});"
                        f"window.bbToast && window.bbToast({json.dumps('已将「' + merged['word'] + '」加入当前词书 ★')});"
                    )
            except Exception as exc:
                if mw.web:
                    mw.web.eval(f"window.bbToast && window.bbToast({json.dumps('加入词书失败：' + str(exc))});")

        mw.taskman.run_on_main(_commit_on_main)

    threading.Thread(target=_bg, daemon=True).start()


# ---------------------------------------------------------------------------
# AI / Free Multimodal Import Helpers
# ---------------------------------------------------------------------------

def _handle_ai_pick_file() -> None:
    try:
        fpath, _ = QFileDialog.getOpenFileName(
            mw,
            "选择要导入的图片或单词文档",
            str(Path.home() / "Documents"),
            "词表图片与文档 (*.png *.jpg *.jpeg *.webp *.heic *.docx *.pdf *.csv *.txt);;所有文件 (*)",
        )
        if fpath and mw.web:
            bname = os.path.basename(fpath)
            mw.web.eval(
                f"window._bbOnFilePicked && window._bbOnFilePicked({json.dumps(fpath)}, {json.dumps(bname)});"
            )
    except Exception:
        pass


def _handle_ai_extract(raw_json: str) -> None:
    try:
        req = json.loads(urllib.parse.unquote(raw_json))
    except Exception as exc:
        if mw.web:
            mw.web.eval(f"window._bbOnAiExtractDone && window._bbOnAiExtractDone(false, [], {json.dumps(str(exc))});")
        return

    file_path = (req.get("file_path") or "").strip() or None
    pasted_text = req.get("pasted_text") or ""
    st = load_user_state()
    ai_cfg = {
        "provider": st.get("ai_provider", "gemini"),
        "api_key": st.get("ai_api_key", ""),
        "base_url": st.get("ai_base_url", "https://api.openai.com/v1"),
        "model": st.get("ai_model", "gemini-2.5-flash"),
    }

    def _bg() -> None:
        try:
            entries, msg = extract_from_file_or_text(file_path, pasted_text, ai_cfg)
            if not entries:
                raise RuntimeError("未提取到有效英文词条，请检查文件内容")

            def _on_ok() -> None:
                if mw.web:
                    mw.web.eval(
                        f"window._bbOnAiExtractDone && window._bbOnAiExtractDone(true, {json.dumps(entries, ensure_ascii=False)}, {json.dumps(msg, ensure_ascii=False)});"
                    )

            mw.taskman.run_on_main(_on_ok)
        except Exception as exc:
            err_msg = str(exc)

            def _on_err() -> None:
                if mw.web:
                    mw.web.eval(
                        f"window._bbOnAiExtractDone && window._bbOnAiExtractDone(false, [], {json.dumps(err_msg, ensure_ascii=False)});"
                    )

            mw.taskman.run_on_main(_on_err)

    threading.Thread(target=_bg, daemon=True).start()


def _handle_ai_commit_import(raw_json: str) -> None:
    try:
        payload = json.loads(urllib.parse.unquote(raw_json))
        deck_name = (payload.get("deck_name") or "").strip() or "AI 导入词书"
        entries = payload.get("entries") or []
        if not entries or not mw.col:
            return

        did = mw.col.decks.id(deck_name)
        model = mw.col.models.by_name("IELTS 雅思词汇卡") or mw.col.models.current()
        if not model:
            return

        added = 0
        for e in entries:
            w = (e.get("word") or "").strip()
            if not w:
                continue
            note = mw.col.new_note(model)
            fcount = len(note.fields)
            if fcount >= 1:
                note.fields[0] = w
            if fcount >= 2:
                note.fields[1] = (e.get("meaning") or "").strip()
            if fcount >= 3:
                note.fields[2] = (e.get("note") or "").strip()
            if fcount >= 4:
                note.fields[3] = (e.get("speak") or w).strip()
            note.add_tag("AI_Imported")
            mw.col.add_note(note, did)
            added += 1

        merge_rich_entries(entries)
        st = load_user_state()
        audio.precache_entries_async(entries, accent=st.get("accent", "uk"))

        mw.col.decks.select(did)
        mw.deckBrowser.refresh()
        QTimer.singleShot(
            180,
            lambda: mw.web.eval(f"window.bbToast && window.bbToast('已一键导入 {added} 个词到「{deck_name}」');")
            if mw.web else None,
        )
    except Exception as exc:
        if mw.web:
            mw.web.eval(f"window.bbToast && window.bbToast({json.dumps('导入失败：' + str(exc))});")


# ---------------------------------------------------------------------------
# JS Bridge
# ---------------------------------------------------------------------------

def on_js_message(handled: tuple[bool, Any], message: str, context: Any) -> tuple[bool, Any]:
    if not isinstance(message, str) or not message.startswith("bubei:"):
        return handled

    parts = message.split(":", 3)
    cmd = parts[1] if len(parts) > 1 else ""

    # ---- True v5.0 BuBei Study Round Engine ----
    if cmd == "start_round" and len(parts) > 2:
        mode = "review" if parts[2] == "review" else "learn"
        payload = fetch_round_payload(mw, mode, addon_pkg=ADDON_PKG)
        if mw.web:
            mw.web.eval(
                f"window._bbOnRoundLoaded && window._bbOnRoundLoaded({json.dumps(payload, ensure_ascii=False)});"
            )
        return (True, None)

    if cmd == "commit_round_card":
        try:
            req = json.loads(urllib.parse.unquote(message[len("bubei:commit_round_card:"):]))
            res = commit_card_to_anki(
                mw,
                cid=int(req.get("cid", 0)),
                ease=int(req.get("ease", 3)),
                elapsed_ms=int(req.get("elapsed_ms", 4000)),
            )
            if res.get("ok"):
                _update_dock_badge(int(res.get("new_count", 0)) + int(res.get("due_review", 0)))
            if mw.web:
                mw.web.eval(
                    f"window._bbOnCardCommitted && window._bbOnCardCommitted({json.dumps(res, ensure_ascii=False)});"
                )
        except Exception:
            pass
        return (True, None)

    if cmd == "master_round_card" and len(parts) > 2:
        try:
            cid = int(parts[2])
            mw.col.sched.suspend_cards([cid])
            upd = get_active_deck_info(mw)
            _update_dock_badge(int(upd.get("new_count", 0)) + int(upd.get("due_review", 0)))
            if mw.web:
                mw.web.eval(
                    f"window._bbOnCardCommitted && window._bbOnCardCommitted({json.dumps({'ok': True, **upd})});"
                )
        except Exception:
            pass
        return (True, None)

    if cmd == "save_round_state":
        try:
            snap = json.loads(urllib.parse.unquote(message[len("bubei:save_round_state:"):]))
            did = int(snap.get("did") or get_active_deck_info(mw)["did"])
            mode = "review" if snap.get("mode") == "review" else "learn"
            save_active_round(did, mode, snap)
        except Exception:
            pass
        return (True, None)

    if cmd == "clear_round_state" and len(parts) > 3:
        try:
            did = int(parts[2])
            mode = "review" if parts[3] == "review" else "learn"
            save_active_round(did, mode, None)
        except Exception:
            pass
        return (True, None)

    if cmd == "refresh_home":
        audio.stop_playback()
        try:
            mw.deckBrowser.refresh()
        except Exception:
            pass
        return (True, None)

    # ---- Authoritative Pull-Down Search & Synonym Popover ----
    if cmd == "dict_search":
        _handle_dict_search(message[len("bubei:dict_search:"):])
        return (True, None)

    if cmd == "dict_detail":
        _handle_dict_detail(message[len("bubei:dict_detail:"):])
        return (True, None)

    if cmd == "dict_add_word":
        _handle_dict_add_word(message[len("bubei:dict_add_word:"):])
        return (True, None)

    if cmd == "save_search_history":
        try:
            item = json.loads(urllib.parse.unquote(message[len("bubei:save_search_history:"):]))
            w = (item.get("word") or "").strip()
            if w:
                st = load_user_state()
                hist = [h for h in (st.get("search_history") or []) if (h.get("word") or "").lower() != w.lower()]
                hist.insert(
                    0,
                    {
                        "word": w,
                        "ipa": (item.get("ipa") or "").strip(),
                        "pos": (item.get("pos") or "").strip(),
                        "meaning": (item.get("meaning") or "").strip()[:100],
                    },
                )
                st["search_history"] = hist[:20]
                save_user_state(st)
        except Exception:
            pass
        return (True, None)

    if cmd == "clear_search_history":
        st = load_user_state()
        st["search_history"] = []
        save_user_state(st)
        return (True, None)

    # ---- Learning Preferences (Round Size 10/15/20, Font Size sm/md/lg, Post-Review Spelling, Nudge, Dots Tip) ----
    if cmd == "set_round_size" and len(parts) > 2:
        try:
            n = int(parts[2])
            if n in ALLOWED_ROUND_SIZES:
                st = load_user_state()
                st["round_size"] = n
                save_user_state(st)
        except Exception:
            pass
        return (True, None)

    if cmd == "set_font_size" and len(parts) > 2:
        val = parts[2].strip()
        if val in ("sm", "md", "lg"):
            st = load_user_state()
            st["font_size"] = val
            save_user_state(st)
        return (True, None)

    if cmd == "toggle_post_review_spelling" and len(parts) > 2:
        st = load_user_state()
        st["post_review_spelling"] = parts[2] == "1"
        save_user_state(st)
        return (True, None)

    if cmd == "record_spelling_skip":
        st = load_user_state()
        st["spelling_skip_count"] = int(st.get("spelling_skip_count", 0)) + 1
        save_user_state(st)
        return (True, None)

    if cmd == "mark_spelling_nudge_shown":
        st = load_user_state()
        st["spelling_nudge_shown"] = True
        save_user_state(st)
        return (True, None)

    if cmd == "dismiss_learn_dots_tip":
        st = load_user_state()
        st["learn_dots_tip_dismissed"] = True
        save_user_state(st)
        return (True, None)

    # ---- Legacy / Native Reviewer & General Controls ----
    if cmd in ("learn", "review"):
        mode = "review" if cmd == "review" else "learn"
        payload = fetch_round_payload(mw, mode, addon_pkg=ADDON_PKG)
        if mw.web:
            mw.web.eval(
                f"window._bbOnRoundLoaded && window._bbOnRoundLoaded({json.dumps(payload, ensure_ascii=False)});"
            )
        return (True, None)

    if cmd == "home":
        audio.stop_playback()
        mw.moveToState("deckBrowser")
        return (True, None)

    if cmd == "speak":
        text = message[len("bubei:speak:"):]
        st = load_user_state()
        audio.speak(text, accent=st.get("accent", "uk"))
        return (True, None)

    if cmd == "speak_seq":
        try:
            texts = json.loads(urllib.parse.unquote(message[len("bubei:speak_seq:"):]))
            if isinstance(texts, list):
                st = load_user_state()
                audio.speak_sequence([str(x) for x in texts if x], accent=st.get("accent", "uk"))
        except Exception:
            pass
        return (True, None)

    if cmd == "stop_audio":
        audio.stop_playback()
        return (True, None)

    if cmd == "set_accent" and len(parts) > 2:
        st = load_user_state()
        st["accent"] = "us" if parts[2] == "us" else "uk"
        save_user_state(st)
        return (True, None)

    if cmd == "checkin":
        record_checkin_today()
        return (True, None)

    if cmd == "set_wallpaper" and len(parts) > 2:
        st = load_user_state()
        st["wallpaper"] = parts[2].strip()
        save_user_state(st)
        return (True, None)

    if cmd == "refresh_wallpapers":
        res = refresh_wallpaper_batch(ADDON_PKG)
        if mw.web:
            mw.web.eval(
                f"window._bbOnWallpapersRefreshed && window._bbOnWallpapersRefreshed({json.dumps(res, ensure_ascii=False)});"
            )
        return (True, None)

    if cmd == "toggle_auto_audio" and len(parts) > 2:
        st = load_user_state()
        st["auto_audio"] = parts[2] == "1"
        save_user_state(st)
        return (True, None)

    if cmd == "toggle_auto_example_audio" and len(parts) > 2:
        st = load_user_state()
        st["auto_example_audio"] = parts[2] == "1"
        save_user_state(st)
        return (True, None)

    if cmd == "toggle_toolbar" and len(parts) > 2:
        st = load_user_state()
        st["show_native_toolbar"] = parts[2] == "1"
        save_user_state(st)
        _sync_chrome_visibility()
        return (True, None)

    if cmd == "select_deck" and len(parts) > 2:
        try:
            did = int(parts[2])
            mw.col.decks.select(did)
            mw.deckBrowser.refresh()
        except Exception:
            pass
        return (True, None)

    if cmd == "set_per_day" and len(parts) > 2:
        try:
            val = max(1, min(999, int(parts[2])))
            info = get_active_deck_info(mw)
            conf = mw.col.decks.config_dict_for_deck_id(info["did"])
            conf["new"]["perDay"] = val
            mw.col.decks.update_config(conf)
            mw.deckBrowser.refresh()
        except Exception:
            pass
        return (True, None)

    if cmd == "toggle_star" and len(parts) > 2:
        try:
            nid = int(parts[2])
            note = mw.col.get_note(nid)
            if note.has_tag("starred"):
                note.remove_tag("starred")
            else:
                note.add_tag("starred")
            mw.col.update_note(note)
        except Exception:
            pass
        return (True, None)

    if cmd == "save_note" and len(parts) > 3:
        try:
            nid = int(parts[2])
            new_note_text = urllib.parse.unquote(parts[3])
            note = mw.col.get_note(nid)
            if len(note.fields) > 2:
                note.fields[2] = new_note_text
                mw.col.update_note(note)
        except Exception:
            pass
        return (True, None)

    if cmd == "commit" and len(parts) > 2:
        try:
            ease = int(parts[2])
            rev = mw.reviewer
            if rev and rev.card:
                max_btns = mw.col.sched.answerButtons(rev.card)
                ease = max(1, min(ease, max_btns))
                rev.state = "answer"
                rev._answerCard(ease)
        except Exception:
            pass
        return (True, None)

    if cmd == "master" and len(parts) > 2:
        try:
            cid = int(parts[2])
            mw.col.sched.suspend_cards([cid])
            if mw.state == "review" and mw.reviewer:
                mw.reviewer.nextCard()
        except Exception:
            pass
        return (True, None)

    if cmd == "undo":
        try:
            mw.onUndo()
        except Exception:
            pass
        return (True, None)

    if cmd == "sync":
        mw.onSync()
        return (True, None)

    if cmd == "ai_pick_file":
        _handle_ai_pick_file()
        return (True, None)

    if cmd == "ai_save_cfg":
        try:
            cfg = json.loads(urllib.parse.unquote(message[len("bubei:ai_save_cfg:"):]))
            st = load_user_state()
            st["ai_provider"] = cfg.get("provider", "gemini")
            st["ai_model"] = cfg.get("model", "gemini-2.5-flash")
            st["ai_api_key"] = cfg.get("api_key", "")
            st["ai_base_url"] = cfg.get("base_url", "https://api.openai.com/v1")
            save_user_state(st)
        except Exception:
            pass
        return (True, None)

    if cmd == "ai_extract":
        _handle_ai_extract(message[len("bubei:ai_extract:"):])
        return (True, None)

    if cmd == "ai_commit_import":
        _handle_ai_commit_import(message[len("bubei:ai_commit_import:"):])
        return (True, None)

    return handled


def _toggle_toolbar_menu() -> None:
    st = load_user_state()
    st["show_native_toolbar"] = not bool(st.get("show_native_toolbar", False))
    save_user_state(st)
    _sync_chrome_visibility()


def on_main_window_did_init() -> None:
    try:
        if not theme_manager.night_mode:
            mw.pm.set_theme(Theme.DARK)
            theme_manager.apply_style()
    except Exception:
        pass
    try:
        mw.setStyleSheet("QMainWindow, QWidget#centralwidget { background-color: #0e131d; }")
    except Exception:
        pass
    try:
        action = QAction("切换 Anki 原生顶部栏（不背单词主题）", mw)
        action.triggered.connect(_toggle_toolbar_menu)
        mw.form.menuTools.addAction(action)
    except Exception:
        pass
    _apply_custom_icon()
    ensure_fsrs_and_steps(mw)
    _sync_chrome_visibility("deckBrowser")


gui_hooks.deck_browser_will_render_content.append(on_deck_browser_will_render_content)
gui_hooks.deck_browser_did_render.append(on_deck_browser_did_render)
gui_hooks.profile_did_open.append(on_profile_did_open)
gui_hooks.card_will_show.append(on_card_will_show)
gui_hooks.reviewer_did_show_question.append(on_reviewer_did_show_question)
gui_hooks.reviewer_will_play_question_sounds.append(on_reviewer_will_play_question_sounds)
gui_hooks.reviewer_will_play_answer_sounds.append(on_reviewer_will_play_answer_sounds)
gui_hooks.webview_will_set_content.append(on_webview_will_set_content)
gui_hooks.state_did_change.append(on_state_did_change)
gui_hooks.state_shortcuts_will_change.append(on_state_shortcuts_will_change)
gui_hooks.webview_did_receive_js_message.append(on_js_message)
gui_hooks.main_window_did_init.append(on_main_window_did_init)
