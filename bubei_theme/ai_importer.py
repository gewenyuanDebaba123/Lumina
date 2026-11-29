# -*- coding: utf-8 -*-
"""
AI Multimodal & Free Smart Wordbook Importer (v5.2):
- Accepts images (.png/.jpg/.jpeg/.webp/.heic), Word (.docx), PDF (.pdf), CSV (.csv), TXT (.txt), or pasted text
- Automatically compresses images with macOS sips (max 1600px, JPEG q=80) before OCR / Vision AI
- 100% Free Mode (Zero API Key): macOS Apple Vision OCR + native docx/pdf/csv parser
  + AUTOMATIC authoritative dictionary enrichment (real UK IPA, POS, definitions, Collins examples, collocations, synonyms!)
- Optional Cloud Vision AI: Google Gemini Vision (has generous free tier) & OpenAI-compatible Vision APIs
"""

from __future__ import annotations

import base64
import csv
import json
import os
import re
import subprocess
import tempfile
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from .dict_api import lookup_word_detail

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".heic", ".bmp", ".tiff"}

EXTRACTION_PROMPT = """你是一位专业的英语教学与雅思词库整理专家。请从用户提供的图片或文档内容中，提取所有需要背诵的英文单词和词组，整理成标准 JSON 数组。

要求：
1. 严格去重，自动修正明显的 OCR 或手误拼写错误（若修正，请在 note 中简短注明）。
2. 为每个词补全高质量的：
   - word: 英文单词或短语（干净无序号）
   - syllables: 音节拆分（如 do·mes·ti·cate，短语保持原样）
   - ipa: 标准英式音标（如 /dəˈmestɪkeɪt/）
   - pos: 词性（如 n. / v. / adj. / phr.）
   - meaning: 精准中文释义（保留原文档的释义核心）
   - note: 易混词/拼写纠错/记忆备注（无则为空字符串 ""）
   - example_en: 一句地道自然的雅思难度英文例句，用 **目标词** 加粗目标词
   - example_cn: 例句的流畅中文翻译
   - collocations: 2组高频搭配 [["collocation", "中文"], ...]
   - derivatives: 1-2个常见派生词 ["word pos. 中文", ...]
   - synonyms: 2-4个同义替换词 ["syn1", "syn2"]
3. 仅返回纯 JSON 数组（不要 markdown 代码块包裹，不要任何额外解释文字）。
"""


def compress_image_to_jpeg(path: Path, max_dim: int = 2048, quality: int = 90) -> bytes:
    """Use macOS built-in sips to resize & compress any image format (incl. HEIC/PNG/WEBP) into a compact JPEG."""
    with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tf:
        tmp_out = tf.name
    try:
        subprocess.run(
            [
                "sips",
                "-s", "format", "jpeg",
                "-s", "formatOptions", str(quality),
                "-Z", str(max_dim),
                str(path),
                "--out", tmp_out,
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=20,
        )
        data = Path(tmp_out).read_bytes()
        if data:
            return data
    except Exception:
        pass
    finally:
        try:
            os.unlink(tmp_out)
        except Exception:
            pass
    return path.read_bytes()


def extract_text_from_docx(path: Path) -> str:
    lines: list[str] = []
    with zipfile.ZipFile(path) as z:
        xml_content = z.read("word/document.xml")
    tree = ET.fromstring(xml_content)
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    body = tree.find("w:body", ns)
    if body is None:
        return ""
    for elem in body:
        tag = elem.tag.split("}")[-1]
        if tag == "p":
            txt = "".join(t.text or "" for t in elem.findall(".//w:t", ns)).strip()
            if txt:
                lines.append(txt)
        elif tag == "tbl":
            for row in elem.findall(".//w:tr", ns):
                cells = [
                    " ".join("".join(t.text or "" for t in p.findall(".//w:t", ns)).strip() for p in cell.findall(".//w:p", ns)).strip()
                    for cell in row.findall(".//w:tc", ns)
                ]
                row_txt = "  ".join(c for c in cells if c)
                if row_txt:
                    lines.append(row_txt)
    return "\n".join(lines)


def extract_text_from_pdf_local(path: Path) -> str:
    """Extract text from PDF via macOS PDFKit using swift (zero third-party pip deps)."""
    swift_code = r"""
import Foundation
import PDFKit
let args = CommandLine.arguments
guard args.count > 1 else { exit(1) }
let url = URL(fileURLWithPath: args[1])
guard let doc = PDFDocument(url: url) else { exit(2) }
var out = ""
for i in 0..<doc.pageCount {
    if let s = doc.page(at: i)?.string {
        out += s + "\n"
    }
}
print(out)
"""
    res = subprocess.run(
        ["swift", "-", str(path)],
        input=swift_code,
        text=True,
        capture_output=True,
        timeout=30,
    )
    if res.returncode == 0 and res.stdout.strip():
        return res.stdout.strip()
    return ""


def ocr_image_macos_vision(jpeg_bytes: bytes) -> str:
    """Zero-API-key local OCR using Apple macOS native Vision Framework (English + Chinese)."""
    with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tf:
        tf.write(jpeg_bytes)
        img_path = tf.name
    swift_code = r"""
import Foundation
import Vision
import AppKit

let args = CommandLine.arguments
guard args.count > 1 else { exit(1) }
let url = URL(fileURLWithPath: args[1])
guard let nsImg = NSImage(contentsOfFile: args[1]),
      let cgImg = nsImg.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
    exit(2)
}
let req = VNRecognizeTextRequest()
req.recognitionLevel = .accurate
req.recognitionLanguages = ["zh-Hans", "en-US"]
req.usesLanguageCorrection = true
if #available(macOS 13.0, *) {
    req.automaticallyDetectsLanguage = true
}
let handler = VNImageRequestHandler(cgImage: cgImg, options: [:])
try handler.perform([req])
let results = req.results ?? []
let sorted = results.sorted { a, b in
    let ay = a.boundingBox.midY
    let by = b.boundingBox.midY
    if abs(ay - by) > 0.015 { return ay > by }
    return a.boundingBox.minX < b.boundingBox.minX
}
for obs in sorted {
    if let top = obs.topCandidates(1).first {
        print(top.string)
    }
}
"""
    try:
        res = subprocess.run(
            ["swift", "-", img_path],
            input=swift_code,
            text=True,
            capture_output=True,
            timeout=40,
        )
        if res.returncode == 0:
            return res.stdout.strip()
    except Exception:
        pass
    finally:
        try:
            os.unlink(img_path)
        except Exception:
            pass
    return ""


def _parse_json_array(raw_text: str) -> list[dict[str, Any]]:
    txt = (raw_text or "").strip()
    txt = re.sub(r"^```(?:json)?\s*", "", txt)
    txt = re.sub(r"\s*```$", "", txt)
    m = re.search(r"\[.*\]", txt, flags=re.S)
    if m:
        txt = m.group(0)
    data = json.loads(txt)
    if not isinstance(data, list):
        raise ValueError("AI response is not a JSON list")
    cleaned = []
    seen = set()
    for item in data:
        if not isinstance(item, dict):
            continue
        word = str(item.get("word", "")).strip()
        if not word:
            continue
        key = word.lower()
        if key in seen:
            continue
        seen.add(key)
        cleaned.append(
            {
                "word": word,
                "syllables": str(item.get("syllables") or word).strip(),
                "ipa": str(item.get("ipa") or "").strip(),
                "pos": str(item.get("pos") or "").strip(),
                "meaning": str(item.get("meaning") or "").strip(),
                "note": str(item.get("note") or "").strip(),
                "speak": word.replace("=", ","),
                "example_en": str(item.get("example_en") or "").strip(),
                "example_cn": str(item.get("example_cn") or "").strip(),
                "collocations": item.get("collocations") if isinstance(item.get("collocations"), list) else [],
                "derivatives": item.get("derivatives") if isinstance(item.get("derivatives"), list) else [],
                "synonyms": item.get("synonyms") if isinstance(item.get("synonyms"), list) else [],
            }
        )
    return cleaned


def call_vision_ai(
    provider: str,
    api_key: str,
    base_url: str,
    model: str,
    text_content: str = "",
    image_jpeg: bytes | None = None,
) -> list[dict[str, Any]]:
    """Invoke Gemini native Vision API or OpenAI-compatible Vision API."""
    if provider == "gemini":
        m = (model or "gemini-2.5-flash").strip()
        endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={api_key.strip()}"
        parts: list[dict[str, Any]] = [{"text": EXTRACTION_PROMPT}]
        if text_content:
            parts.append({"text": f"\n\n以下是文档内容：\n{text_content[:30000]}"})
        if image_jpeg:
            parts.append(
                {
                    "inline_data": {
                        "mime_type": "image/jpeg",
                        "data": base64.b64encode(image_jpeg).decode("ascii"),
                    }
                }
            )
        payload = {
            "contents": [{"parts": parts}],
            "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"},
        }
        req = urllib.request.Request(
            endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=60) as r:
            resp = json.loads(r.read().decode("utf-8"))
        out_text = resp["candidates"][0]["content"]["parts"][0]["text"]
        return _parse_json_array(out_text)

    # OpenAI-compatible Vision endpoint
    url = (base_url or "https://api.openai.com/v1").rstrip("/")
    m = (model or "gpt-4o-mini").strip()
    auth_val = f"Bearer {api_key.strip()}"

    if not url.endswith("/chat/completions"):
        url += "/chat/completions"

    content_items: list[dict[str, Any]] = [{"type": "text", "text": EXTRACTION_PROMPT}]
    if text_content:
        content_items.append({"type": "text", "text": f"\n\n以下是文档内容：\n{text_content[:30000]}"})
    if image_jpeg:
        b64 = base64.b64encode(image_jpeg).decode("ascii")
        content_items.append(
            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}}
        )
    payload = {
        "model": m,
        "temperature": 0.2,
        "messages": [{"role": "user", "content": content_items}],
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": auth_val,
        },
    )
    with urllib.request.urlopen(req, timeout=90) as r:
        resp = json.loads(r.read().decode("utf-8"))
    out_text = resp["choices"][0]["message"]["content"]
    return _parse_json_array(out_text)


def parse_lines_locally(text: str) -> list[dict[str, Any]]:
    """Heuristic local parser for word-meaning lines when no cloud API key is configured."""
    entries: list[dict[str, Any]] = []
    seen: set[str] = set()
    pos_re = re.compile(r"\b(n|v|vt|vi|adj|adv|prep|conj|pron|num|art|int|phr|abbr)\b\.?", re.I)
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line:
            continue
        line = re.sub(r"^\d+[\.\)、:\s]+", "", line).strip()
        if not line:
            continue
        eng = ""
        cn = ""
        if "：" in line:
            eng, cn = line.split("：", 1)
        elif "\t" in line:
            parts = line.split("\t", 1)
            eng, cn = parts[0], parts[1]
        else:
            m = re.search(r"[\u4e00-\u9fff]", line)
            if m:
                eng = line[: m.start()].strip(" -:：,，;/[]()")
                cn = line[m.start() :].strip()
            else:
                # Fallback: extract leading English word/phrase even if trailing POS/punctuation exists
                lm = re.match(r"^([A-Za-z][A-Za-z\-']*(?:\s+[A-Za-z][A-Za-z\-']*){0,3})\b", line)
                if lm:
                    eng = lm.group(1)
                    cn = ""
        # Strip IPA like /.../ or [...] from English side
        eng = re.sub(r"/[^/]+/|\[[^\]]+\]", " ", eng)
        pos = ""
        pm = pos_re.search(eng)
        if pm and pm.start() > 0:
            pos = pm.group(1).lower() + "."
            eng = eng[: pm.start()].strip()
        eng = re.sub(r"[^A-Za-z\s'\-=]", " ", eng)
        eng = re.sub(r"\s+", " ", eng).strip(" -'")
        if not eng or len(eng) < 2 or not re.search(r"[A-Za-z]", eng):
            continue
        if len(eng.split()) > 5:
            continue
        key = eng.lower()
        if key in seen:
            continue
        seen.add(key)
        # Clean leading POS marker duplicated at start of cn
        cn_clean = re.sub(r"^[;；,，\s]+", "", cn.strip())
        entries.append(
            {
                "word": eng,
                "syllables": eng,
                "ipa": "",
                "pos": pos,
                "meaning": re.sub(r"\s+", "；", cn_clean),
                "note": "",
                "speak": eng.replace("=", ","),
                "example_en": "",
                "example_cn": "",
                "collocations": [],
                "derivatives": [],
                "synonyms": [],
            }
        )
    return entries


def enrich_entries_with_free_dict(entries: list[dict[str, Any]], max_words: int = 120) -> int:
    """
    100% Free authoritative enrichment using dict_api (Collins / Oxford / Youdao JSON API).
    Fills missing IPA, POS, Chinese meaning, example sentence, collocations, derivatives, and synonyms
    concurrently without any paid API key!
    """
    enriched = 0

    def _enrich_one(item: dict[str, Any]) -> bool:
        word = (item.get("word") or "").split("=")[0].strip()
        if not word:
            return False
        if item.get("ipa") and item.get("example_en") and item.get("meaning"):
            return False
        d = lookup_word_detail(word, use_network=True)
        if not d or not (d.get("ipa") or d.get("defs") or d.get("example_en")):
            return False
        if not item.get("ipa") and d.get("ipa"):
            item["ipa"] = d["ipa"]
        if not item.get("pos") and d.get("pos"):
            item["pos"] = d["pos"]
        if not item.get("meaning") and d.get("meaning"):
            item["meaning"] = d["meaning"]
        if d.get("defs"):
            item["defs"] = d["defs"]
        if not item.get("example_en") and d.get("example_en"):
            item["example_en"] = d["example_en"]
            item["example_cn"] = d.get("example_cn") or ""
        if not item.get("collocations") and d.get("collocations"):
            item["collocations"] = d["collocations"]
        if not item.get("derivatives") and d.get("derivatives"):
            item["derivatives"] = d["derivatives"]
        if not item.get("synonyms") and d.get("synonyms"):
            item["synonyms"] = d["synonyms"]
        return True

    subset = entries[:max_words]
    with ThreadPoolExecutor(max_workers=6) as pool:
        for ok in pool.map(_enrich_one, subset):
            if ok:
                enriched += 1
    return enriched


def extract_from_file_or_text(
    file_path: str | None,
    pasted_text: str,
    ai_cfg: dict[str, str],
) -> tuple[list[dict[str, Any]], str]:
    """
    Main entry: extracts structured vocab entries from any file (image/docx/pdf/csv/txt) or pasted text.
    Returns (entries, mode_description).
    """
    api_key = (ai_cfg.get("api_key") or "").strip()
    provider = (ai_cfg.get("provider") or "gemini").strip()
    base_url = (ai_cfg.get("base_url") or "").strip()
    model = (ai_cfg.get("model") or "").strip()

    image_jpeg: bytes | None = None
    raw_text = (pasted_text or "").strip()

    if file_path:
        p = Path(file_path)
        ext = p.suffix.lower()
        if ext in IMAGE_EXTS:
            image_jpeg = compress_image_to_jpeg(p)
        elif ext == ".docx":
            raw_text = extract_text_from_docx(p)
        elif ext == ".pdf":
            raw_text = extract_text_from_pdf_local(p)
        elif ext == ".csv":
            with open(p, "r", encoding="utf-8-sig", errors="ignore") as f:
                rows = list(csv.reader(f))
            lines = []
            for idx, r in enumerate(rows):
                if idx == 0 and r and r[0].strip().lower() in ("word", "english", "单词"):
                    continue
                if len(r) >= 2 and r[0].strip():
                    lines.append(f"{r[0].strip()}\t{r[1].strip()}")
                elif len(r) == 1 and r[0].strip():
                    lines.append(r[0].strip())
            raw_text = "\n".join(lines)
        else:
            raw_text = p.read_text(encoding="utf-8", errors="ignore")

    if api_key:
        eff_provider = "openai" if provider == "openai" else "gemini"
        entries = call_vision_ai(
            provider=eff_provider,
            api_key=api_key,
            base_url=base_url,
            model=model,
            text_content=raw_text,
            image_jpeg=image_jpeg,
        )
        return entries, f"AI 视觉识别完成（{eff_provider} · 已自动补全音标/例句/搭配）"

    # 100% Free Zero-Key Mode: Apple Vision OCR / Local Doc Parser + Free Authoritative Dictionary Enrichment!
    if image_jpeg is not None:
        raw_text = ocr_image_macos_vision(image_jpeg)
        if not raw_text:
            raise RuntimeError("未能从图片中识别出文字，可检查图片清晰度或在高级设置中配置 Gemini 免费额度 Key")
        entries = parse_lines_locally(raw_text)
        n_rich = enrich_entries_with_free_dict(entries)
        return entries, f"免费本地 Apple Vision OCR + 权威词典自动补全完成（已补全 {n_rich} 词音标/例句/搭配）"

    entries = parse_lines_locally(raw_text)
    n_rich = enrich_entries_with_free_dict(entries)
    return entries, f"免费本地解析 + 权威词典自动补全完成（已补全 {n_rich} 词音标/例句/搭配）"
