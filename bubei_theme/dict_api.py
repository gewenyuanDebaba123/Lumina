# -*- coding: utf-8 -*-
"""
Authoritative Bilingual Dictionary Service (Zero API Key, Local Disk Cache).
- Connects to authoritative Youdao / Collins / Oxford JSON endpoints + local ielts_rich.json
- English queries: exact word/phrase match prioritized + live prefix/word suggestions,
  UK/US IPA, multi-POS Chinese definitions, Collins example sentence, collocations, synonyms.
- Chinese queries: matches local vocabulary + authoritative Chinese->English words & phrases
  whose definitions contain the searched Chinese meaning.
"""

from __future__ import annotations

import json
import re
import threading
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from .state import load_rich_dict

ADDON_DIR = Path(__file__).resolve().parent
DICT_CACHE_FILE = ADDON_DIR / "data" / "dict_cache.json"

_cache_lock = threading.Lock()
_dict_cache: dict[str, dict[str, Any]] | None = None


def _load_cache() -> dict[str, dict[str, Any]]:
    global _dict_cache
    with _cache_lock:
        if _dict_cache is not None:
            return _dict_cache
        try:
            if DICT_CACHE_FILE.exists():
                with open(DICT_CACHE_FILE, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                if isinstance(loaded, dict):
                    _dict_cache = loaded
                    return _dict_cache
        except Exception:
            pass
        _dict_cache = {}
        return _dict_cache


def _save_cache() -> None:
    with _cache_lock:
        if _dict_cache is None:
            return
        try:
            DICT_CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
            # Keep cache compact (latest 1500 entries)
            if len(_dict_cache) > 1500:
                keys = list(_dict_cache.keys())[-1500:]
                trimmed = {k: _dict_cache[k] for k in keys}
            else:
                trimmed = _dict_cache
            with open(DICT_CACHE_FILE, "w", encoding="utf-8") as f:
                json.dump(trimmed, f, ensure_ascii=False)
        except Exception:
            pass


def _http_json(url: str, timeout: float = 5.0) -> dict[str, Any]:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15"
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _has_cjk(text: str) -> bool:
    return bool(re.search(r"[\u4e00-\u9fff]", text or ""))


def _strip_html(s: str) -> str:
    return re.sub(r"<[^>]+>", "", s or "").strip()


def _parse_pos_and_def(line: str) -> tuple[str, str]:
    line = (line or "").strip()
    m = re.match(r"^([a-zA-Z]{1,5}\.(?:\s*/\s*[a-zA-Z]{1,5}\.)?)\s*(.+)$", line)
    if m:
        return m.group(1).strip(), m.group(2).strip()
    return "", line


def _clean_meaning_short(defs: list[str]) -> str:
    if not defs:
        return ""
    # Take first 2 concise lines without overly verbose parentheticals
    out = []
    for d in defs[:2]:
        _, body = _parse_pos_and_def(d)
        parts = [p.strip() for p in re.split(r"[；;]", body) if p.strip()]
        out.append("；".join(parts[:3]))
    return "；".join(p for p in out if p)[:120]


def _parse_collins_entries(data: dict[str, Any]) -> list[dict[str, Any]]:
    """Parse Youdao Collins English-Chinese entries matching BuBei's Search Detail layout."""
    out: list[dict[str, Any]] = []
    col_entries = (data.get("collins") or {}).get("collins_entries") or []
    for ce in col_entries:
        entries = (ce.get("entries") or {}).get("entry") or []
        for ent in entries:
            for te in ent.get("tran_entry") or []:
                pos_obj = te.get("pos_entry") or {}
                pos = str(pos_obj.get("pos") or "").strip()
                pos_tips = str(pos_obj.get("pos_tips") or "").strip()
                tran_raw = str(te.get("tran") or "").strip()
                if not tran_raw:
                    continue
                tran_bold = re.sub(r"<b>(.*?)</b>", r"**\1**", tran_raw, flags=re.I)
                tran = _strip_html(tran_bold)
                exs: list[dict[str, str]] = []
                for s in ((te.get("exam_sents") or {}).get("sent") or [])[:2]:
                    en = _strip_html(re.sub(r"<b>(.*?)</b>", r"**\1**", str(s.get("eng_sent") or ""), flags=re.I))
                    cn = _strip_html(str(s.get("chn_sent") or ""))
                    if en:
                        exs.append({"en": en, "cn": cn})
                out.append({
                    "pos": pos,
                    "pos_tips": pos_tips,
                    "tran": tran,
                    "examples": exs,
                })
                if len(out) >= 6:
                    return out
    return out


def lookup_word_detail(word: str, use_network: bool = True) -> dict[str, Any]:
    """
    Look up authoritative detail for an English word or phrase.
    Checks:
      1. Local ielts_rich.json (optionally enriched with cached/live Collins & extra examples)
      2. Disk cache (dict_cache.json)
      3. Live Youdao / Collins / Oxford jsonapi (if use_network=True)
    Returns normalized dict:
      word, syllables, ipa, uk_ipa, us_ipa, pos, defs (list[str]), meaning,
      example_en, example_cn, examples, collins, collocations, derivatives, synonyms
    """
    clean = re.sub(r"\s+", " ", (word or "").strip())
    if not clean:
        return {}
    key = clean.lower()

    cache = _load_cache()
    cached = cache.get(key) if isinstance(cache.get(key), dict) else None

    # 1. Local rich IELTS dictionary
    rich = load_rich_dict()
    local_base: dict[str, Any] | None = None
    if key in rich:
        r = rich[key]
        pos = (r.get("pos") or "").strip()
        meaning = (r.get("meaning") or "").strip()
        defs = [f"{pos} {meaning}".strip()] if meaning else []
        ex_en = r.get("example_en") or ""
        ex_cn = r.get("example_cn") or ""
        local_base = {
            "word": r.get("word") or clean,
            "syllables": r.get("syllables") or clean,
            "ipa": r.get("ipa") or "",
            "uk_ipa": r.get("ipa") or "",
            "us_ipa": "",
            "pos": pos,
            "defs": defs,
            "meaning": meaning,
            "example_en": ex_en,
            "example_cn": ex_cn,
            "examples": [{"en": ex_en, "cn": ex_cn}] if ex_en else [],
            "collins": [],
            "collocations": r.get("collocations") or [],
            "derivatives": r.get("derivatives") or [],
            "synonyms": r.get("synonyms") or [],
            "source": "local",
        }
        if not use_network:
            return local_base
        if cached and "collins" in cached:
            merged = dict(local_base)
            merged["collins"] = cached.get("collins") or []
            if cached.get("uk_ipa"):
                merged["uk_ipa"] = cached["uk_ipa"]
            if cached.get("us_ipa"):
                merged["us_ipa"] = cached["us_ipa"]
            extra_ex = cached.get("examples") or []
            if extra_ex:
                seen_en = {ex_en.lower()} if ex_en else set()
                combined = list(merged["examples"])
                for item in extra_ex:
                    if item.get("en") and item["en"].lower() not in seen_en:
                        seen_en.add(item["en"].lower())
                        combined.append(item)
                merged["examples"] = combined[:4]
            if not merged["defs"] and cached.get("defs"):
                merged["defs"] = cached["defs"]
            return merged

    # 2. Disk cache (only return directly if it already has the upgraded collins schema)
    if local_base is None and cached and cached.get("defs") and ("collins" in cached or not use_network):
        out = dict(cached)
        if "examples" not in out:
            out["examples"] = [{"en": out["example_en"], "cn": out.get("example_cn", "")}] if out.get("example_en") else []
        if "collins" not in out:
            out["collins"] = []
        return out

    if not use_network:
        return {
            "word": clean,
            "syllables": clean,
            "ipa": "",
            "uk_ipa": "",
            "us_ipa": "",
            "pos": "",
            "defs": [],
            "meaning": "",
            "example_en": "",
            "example_cn": "",
            "examples": [],
            "collins": [],
            "collocations": [],
            "derivatives": [],
            "synonyms": [],
            "source": "none",
        }

    # 3. Live authoritative Youdao + Collins JSON API
    result: dict[str, Any] = {
        "word": clean,
        "syllables": clean,
        "ipa": "",
        "uk_ipa": "",
        "us_ipa": "",
        "pos": "",
        "defs": [],
        "meaning": "",
        "example_en": "",
        "example_cn": "",
        "examples": [],
        "collins": [],
        "collocations": [],
        "derivatives": [],
        "synonyms": [],
        "source": "youdao",
    }

    try:
        url = "https://dict.youdao.com/jsonapi?q=" + urllib.parse.quote(clean)
        data = _http_json(url, timeout=5.5)

        # Primary EC definitions + UK/US IPA
        ec_words = data.get("ec", {}).get("word") or []
        if ec_words:
            w0 = ec_words[0]
            uk = (w0.get("ukphone") or "").strip()
            us = (w0.get("usphone") or "").strip()
            if uk:
                result["uk_ipa"] = uk if uk.startswith("/") else f"/{uk}/"
            if us:
                result["us_ipa"] = us if us.startswith("/") else f"/{us}/"
            raw_ipa = result["uk_ipa"] or result["us_ipa"]
            if raw_ipa:
                result["ipa"] = raw_ipa

            defs: list[str] = []
            for tr_wrap in w0.get("trs") or []:
                for tr in tr_wrap.get("tr") or []:
                    items = tr.get("l", {}).get("i") or []
                    line = "".join(str(x) for x in items if isinstance(x, str)).strip()
                    if line:
                        pos_p, body_p = _parse_pos_and_def(line)
                        clauses = [c.strip() for c in re.split(r"[；;]", body_p) if c.strip()]
                        concise = "；".join(clauses[:4])
                        defs.append(f"{pos_p} {concise}".strip() if pos_p else concise)
            result["defs"] = defs[:5]
            if defs:
                first_pos, first_body = _parse_pos_and_def(defs[0])
                result["pos"] = first_pos
                result["meaning"] = first_body

        # Fallback to web_trans if ec missing (common for multi-word phrases)
        if not result["defs"]:
            wt = data.get("web_trans", {}).get("web-translation") or []
            if wt:
                trans_list = [t.get("value", "").strip() for t in (wt[0].get("trans") or []) if t.get("value")]
                if trans_list:
                    joined = "；".join(trans_list[:4])
                    result["defs"] = [joined]
                    result["meaning"] = joined

        # Collins English-Chinese entries
        result["collins"] = _parse_collins_entries(data)

        # Bilingual example sentences (up to 4)
        sents = data.get("blng_sents_part", {}).get("sentence-pair") or []
        ex_list: list[dict[str, str]] = []
        for s_item in sents[:4]:
            en_raw = s_item.get("sentence-eng") or s_item.get("sentence") or ""
            en_bold = re.sub(r"<b>(.*?)</b>", r"**\1**", en_raw, flags=re.I)
            en_clean = _strip_html(en_bold)
            cn_clean = _strip_html(s_item.get("sentence-translation") or "")
            if en_clean:
                ex_list.append({"en": en_clean, "cn": cn_clean})
        result["examples"] = ex_list
        if ex_list:
            result["example_en"] = ex_list[0]["en"]
            result["example_cn"] = ex_list[0]["cn"]

        # Collocations / Phrases
        phrs = data.get("phrs", {}).get("phrs") or []
        cols: list[list[str]] = []
        for pw in phrs[:6]:
            pobj = pw.get("phr") or {}
            hw = pobj.get("headword", {}).get("l", {}).get("i")
            if isinstance(hw, list):
                hw = " ".join(str(x) for x in hw)
            tr_list = pobj.get("trs") or []
            cn_val = ""
            if tr_list:
                ti = tr_list[0].get("tr", {}).get("l", {}).get("i")
                cn_val = " ".join(str(x) for x in ti) if isinstance(ti, list) else str(ti or "")
            if hw and cn_val:
                cols.append([str(hw).strip(), cn_val.strip()])
        result["collocations"] = cols

        # Synonyms
        syno_list = data.get("syno", {}).get("synos") or []
        syns: list[str] = []
        seen_s = {key}
        for sw in syno_list:
            sobj = sw.get("syno") or {}
            for hw_obj in sobj.get("ws") or []:
                w_txt = str(hw_obj.get("w") or "").strip()
                if w_txt and w_txt.lower() not in seen_s and len(syns) < 8:
                    seen_s.add(w_txt.lower())
                    syns.append(w_txt)
        result["synonyms"] = syns

        # Derivatives (rel_word)
        rels = data.get("rel_word", {}).get("rels") or []
        derivs: list[str] = []
        for rw in rels:
            robj = rw.get("rel") or {}
            rpos = str(robj.get("pos") or "").strip()
            for witem in robj.get("words") or []:
                dw = str(witem.get("word") or "").strip()
                dt = str(witem.get("tran") or "").strip()
                if dw and dw.lower() != key and len(derivs) < 6:
                    derivs.append(f"{dw} {rpos} {dt}".strip())
        result["derivatives"] = derivs

        if result["defs"] or result["collins"]:
            with _cache_lock:
                cache[key] = dict(result)
            _save_cache()
    except Exception:
        pass

    if local_base is not None:
        merged = dict(local_base)
        merged["collins"] = result.get("collins") or []
        if result.get("uk_ipa"):
            merged["uk_ipa"] = result["uk_ipa"]
        if result.get("us_ipa"):
            merged["us_ipa"] = result["us_ipa"]
        if len(result.get("defs") or []) > len(merged["defs"]):
            merged["defs"] = result["defs"]
        seen_en = {merged["example_en"].lower()} if merged["example_en"] else set()
        combined = list(merged["examples"])
        for item in result.get("examples") or []:
            if item.get("en") and item["en"].lower() not in seen_en:
                seen_en.add(item["en"].lower())
                combined.append(item)
        merged["examples"] = combined[:4]
        return merged

    return result


def search_dictionary(
    query: str,
    local_vocab: list[dict[str, Any]] | None = None,
    limit: int = 14,
) -> dict[str, Any]:
    """
    Authoritative bilingual search for the Home Pull-Down Search bar.
    - English input -> exact match first (with authoritative details) + prefix/related words.
    - Chinese input -> English words & phrases whose authoritative definitions contain that Chinese meaning.
    """
    q = re.sub(r"\s+", " ", (query or "").strip())
    if not q:
        return {"query": "", "mode": "en", "exact": None, "results": []}

    local_vocab = local_vocab or []
    local_map = {str(v.get("word", "")).strip().lower(): v for v in local_vocab if v.get("word")}
    is_cn = _has_cjk(q)

    results: list[dict[str, Any]] = []
    seen: set[str] = set()
    exact_item: dict[str, Any] | None = None

    def _add(item: dict[str, Any]) -> None:
        w = (item.get("word") or "").strip()
        if not w:
            return
        k = w.lower()
        if k in seen:
            return
        seen.add(k)
        item["in_deck"] = k in local_map
        if k in local_map:
            lv = local_map[k]
            item["starred"] = bool(lv.get("starred", False))
            item["nid"] = lv.get("nid")
            if not item.get("ipa"):
                item["ipa"] = lv.get("ipa", "")
        results.append(item)

    if not is_cn:
        # -------- ENGLISH SEARCH: Exact match prioritized --------
        q_low = q.lower()
        # 1. Exact local match or authoritative Youdao exact lookup
        exact_detail = lookup_word_detail(q, use_network=True)
        if exact_detail and exact_detail.get("defs"):
            exact_item = {
                "word": exact_detail.get("word") or q,
                "ipa": exact_detail.get("ipa", ""),
                "pos": exact_detail.get("pos", ""),
                "defs": exact_detail.get("defs", []),
                "meaning": _clean_meaning_short(exact_detail.get("defs", [])) or exact_detail.get("meaning", ""),
                "example_en": exact_detail.get("example_en", ""),
                "example_cn": exact_detail.get("example_cn", ""),
                "collocations": exact_detail.get("collocations", []),
                "synonyms": exact_detail.get("synonyms", []),
                "is_exact": True,
            }
            _add(exact_item)

        # 2. Local deck exact / prefix / substring matches
        for v in local_vocab:
            vw = str(v.get("word", "")).strip()
            if vw.lower() == q_low or vw.lower().startswith(q_low):
                pos = v.get("pos", "")
                m = v.get("meaning", "")
                _add(
                    {
                        "word": vw,
                        "ipa": v.get("ipa", ""),
                        "pos": pos,
                        "defs": [f"{pos} {m}".strip()] if m else [],
                        "meaning": m,
                        "example_en": v.get("example_en", ""),
                        "example_cn": v.get("example_cn", ""),
                        "is_exact": vw.lower() == q_low,
                    }
                )

        # 3. Authoritative Youdao English suggestions
        try:
            s_url = f"https://dict.youdao.com/suggest?num={limit}&doctype=json&q={urllib.parse.quote(q)}"
            s_data = _http_json(s_url, timeout=4.0)
            for ent in s_data.get("data", {}).get("entries") or []:
                ew = str(ent.get("entry") or "").strip()
                ex = str(ent.get("explain") or "").strip()
                if not ew or _has_cjk(ew):
                    continue
                pos, body = _parse_pos_and_def(ex)
                _add(
                    {
                        "word": ew,
                        "ipa": "",
                        "pos": pos,
                        "defs": [ex] if ex else [],
                        "meaning": body or ex,
                        "is_exact": ew.lower() == q_low,
                    }
                )
        except Exception:
            pass

        return {
            "query": q,
            "mode": "en",
            "exact": exact_item,
            "results": results[:limit],
        }

    # -------- CHINESE SEARCH: Match English words & phrases containing Chinese meaning --------
    # 1. Local deck entries whose Chinese meaning contains the query
    for v in local_vocab:
        m = str(v.get("meaning") or "")
        if q in m:
            pos = v.get("pos", "")
            _add(
                {
                    "word": str(v.get("word") or "").strip(),
                    "ipa": v.get("ipa", ""),
                    "pos": pos,
                    "defs": [f"{pos} {m}".strip()],
                    "meaning": m,
                    "example_en": v.get("example_en", ""),
                    "example_cn": v.get("example_cn", ""),
                    "match_cn": q,
                }
            )

    # 2. Authoritative Youdao Chinese->English jsonapi (returns single words + idiomatic phrases!)
    try:
        url = "https://dict.youdao.com/jsonapi?q=" + urllib.parse.quote(q)
        data = _http_json(url, timeout=5.0)
        ce_words = data.get("ce", {}).get("word") or []
        if ce_words:
            for tr_wrap in ce_words[0].get("trs") or []:
                for tr in tr_wrap.get("tr") or []:
                    lobj = tr.get("l") or {}
                    pos = str(lobj.get("pos") or "").strip()
                    tran = str(lobj.get("#tran") or "").strip()
                    parts = []
                    for elem in lobj.get("i") or []:
                        if isinstance(elem, dict) and "#text" in elem:
                            parts.append(str(elem["#text"]))
                        elif isinstance(elem, str):
                            parts.append(elem)
                    eng = re.sub(r"\s+", " ", "".join(parts)).strip()
                    if eng and re.search(r"[A-Za-z]", eng) and not _has_cjk(eng):
                        meaning_txt = tran or q
                        _add(
                            {
                                "word": eng,
                                "ipa": "",
                                "pos": pos,
                                "defs": [f"{pos} {meaning_txt}".strip()],
                                "meaning": meaning_txt[:110],
                                "match_cn": q,
                            }
                        )

        # Also extract phrase translations from web_trans
        for wt in (data.get("web_trans", {}).get("web-translation") or [])[:3]:
            cn_key = str(wt.get("key") or q).strip()
            for t in (wt.get("trans") or [])[:4]:
                val = str(t.get("value") or "").strip()
                if val and re.search(r"[A-Za-z]", val) and not _has_cjk(val) and len(val) <= 48:
                    _add(
                        {
                            "word": val,
                            "ipa": "",
                            "pos": "phr." if " " in val else "",
                            "defs": [cn_key],
                            "meaning": cn_key,
                            "match_cn": cn_key,
                        }
                    )
    except Exception:
        pass

    # 3. Youdao Chinese suggest (phrases like 潮湿气候 -> humid climate, wet climate)
    try:
        s_url = f"https://dict.youdao.com/suggest?num=10&doctype=json&q={urllib.parse.quote(q)}"
        s_data = _http_json(s_url, timeout=4.0)
        for ent in s_data.get("data", {}).get("entries") or []:
            cn_phrase = str(ent.get("entry") or "").strip()
            ex = str(ent.get("explain") or "").strip()
            if not ex:
                continue
            for cand in re.split(r"[;；,]", ex):
                eng = cand.strip(" .")
                if eng and re.search(r"[A-Za-z]", eng) and not _has_cjk(eng) and len(eng) <= 44:
                    _add(
                        {
                            "word": eng,
                            "ipa": "",
                            "pos": "phr." if " " in eng else "",
                            "defs": [cn_phrase],
                            "meaning": cn_phrase,
                            "match_cn": cn_phrase,
                        }
                    )
                    if len(results) >= limit:
                        break
            if len(results) >= limit:
                break
    except Exception:
        pass

    return {
        "query": q,
        "mode": "cn",
        "exact": None,
        "results": results[:limit],
    }
