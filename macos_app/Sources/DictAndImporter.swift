import Foundation
import AppKit
import Vision
import PDFKit

/// Native Swift Bilingual Dictionary (Youdao + Collins) & Compiled Native Apple Vision OCR + PDFKit + Cloud Vision Importer.
final class DictAndImporter {
    static let shared = DictAndImporter()

    private let cacheURL: URL
    private let cacheLock = NSLock()
    private var dictCache: [String: [String: Any]] = [:]

    private init() {
        cacheURL = LuminaDB.shared.appSupportDir.appendingPathComponent("dict_cache.json")
        if let d = try? Data(contentsOf: cacheURL),
           let obj = try? JSONSerialization.jsonObject(with: d) as? [String: [String: Any]] {
            dictCache = obj
        }
    }

    private func saveCache() {
        cacheLock.lock()
        var snap = dictCache
        if snap.count > 1500 {
            let keep = Array(snap.keys.suffix(1500))
            snap = Dictionary(uniqueKeysWithValues: keep.compactMap { k in snap[k].map { (k, $0) } })
            dictCache = snap
        }
        cacheLock.unlock()
        if let d = try? JSONSerialization.data(withJSONObject: snap, options: []) {
            try? d.write(to: cacheURL, options: .atomic)
        }
    }

    private func stripHTML(_ s: String) -> String {
        return s.replacingOccurrences(of: "<[^>]+>", with: "", options: .regularExpression)
            .trimmingCharacters(in: .whitespacesAndNewlines)
    }

    private func boldTagsToMD(_ s: String) -> String {
        let b = s.replacingOccurrences(of: "<b>(.*?)</b>", with: "**$1**", options: [.regularExpression, .caseInsensitive])
        return stripHTML(b)
    }

    private func hasCJK(_ s: String) -> Bool {
        return s.range(of: #"[\u4e00-\u9fff]"#, options: .regularExpression) != nil
    }

    private func fetchJSON(_ urlStr: String, timeout: TimeInterval = 6.0) -> [String: Any]? {
        guard let url = URL(string: urlStr) else { return nil }
        var req = URLRequest(url: url, timeoutInterval: timeout)
        req.setValue("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15", forHTTPHeaderField: "User-Agent")
        let sem = DispatchSemaphore(value: 0)
        var resObj: [String: Any]?
        URLSession.shared.dataTask(with: req) { data, _, _ in
            defer { sem.signal() }
            if let d = data, let obj = try? JSONSerialization.jsonObject(with: d) as? [String: Any] {
                resObj = obj
            }
        }.resume()
        _ = sem.wait(timeout: .now() + timeout + 1)
        return resObj
    }

    // MARK: - Authoritative Bilingual Dictionary Lookup (Youdao + Collins)

    func lookupWordDetail(_ word: String, useNetwork: Bool = true) -> [String: Any] {
        let clean = word.components(separatedBy: .whitespacesAndNewlines).filter { !$0.isEmpty }.joined(separator: " ")
        guard !clean.isEmpty else { return [:] }
        let key = clean.lowercased()

        cacheLock.lock()
        let cached = dictCache[key]
        cacheLock.unlock()
        if let c = cached, (c["defs"] as? [String])?.isEmpty == false, c["collins"] != nil || !useNetwork {
            return c
        }
        if !useNetwork {
            return ["word": clean, "defs": [], "collins": [], "examples": [], "collocations": [], "derivatives": [], "synonyms": []]
        }

        var result: [String: Any] = [
            "word": clean, "syllables": LuminaDB.autoSyllabify(clean),
            "ipa": "", "uk_ipa": "", "us_ipa": "", "pos": "", "meaning": "",
            "defs": [String](), "example_en": "", "example_cn": "",
            "examples": [[String: String]](), "collins": [[String: Any]](),
            "collocations": [[String]](), "derivatives": [String](), "synonyms": [String]()
        ]

        guard let encoded = clean.addingPercentEncoding(withAllowedCharacters: .urlQueryAllowed),
              let data = fetchJSON("https://dict.youdao.com/jsonapi?q=\(encoded)") else {
            return result
        }

        // EC definitions + UK/US IPA
        if let ec = data["ec"] as? [String: Any],
           let words = ec["word"] as? [[String: Any]], let w0 = words.first {
            let ukRaw = (w0["ukphone"] as? String ?? "").trimmingCharacters(in: .whitespaces)
            let usRaw = (w0["usphone"] as? String ?? "").trimmingCharacters(in: .whitespaces)
            let uk = ukRaw.isEmpty ? "" : (ukRaw.hasPrefix("/") ? ukRaw : "/\(ukRaw)/")
            let us = usRaw.isEmpty ? "" : (usRaw.hasPrefix("/") ? usRaw : "/\(usRaw)/")
            result["uk_ipa"] = uk
            result["us_ipa"] = us
            result["ipa"] = uk.isEmpty ? us : uk

            var defs: [String] = []
            for trWrap in (w0["trs"] as? [[String: Any]] ?? []) {
                for tr in (trWrap["tr"] as? [[String: Any]] ?? []) {
                    if let l = tr["l"] as? [String: Any], let items = l["i"] as? [Any] {
                        let line = items.compactMap { $0 as? String }.joined().trimmingCharacters(in: .whitespaces)
                        if !line.isEmpty { defs.append(line) }
                    }
                }
            }
            defs = Array(defs.prefix(5))
            result["defs"] = defs
            if let d0 = defs.first {
                let sp = LuminaDB.splitPos(d0)
                result["pos"] = sp.0
                result["meaning"] = sp.1
            }
        }

        if (result["defs"] as? [String] ?? []).isEmpty,
           let wt = data["web_trans"] as? [String: Any],
           let wlist = wt["web-translation"] as? [[String: Any]],
           let first = wlist.first,
           let trans = first["trans"] as? [[String: Any]] {
            let vals = trans.compactMap { ($0["value"] as? String)?.trimmingCharacters(in: .whitespaces) }.filter { !$0.isEmpty }
            if !vals.isEmpty {
                let joined = vals.prefix(4).joined(separator: "；")
                result["defs"] = [joined]
                result["meaning"] = joined
            }
        }

        // Collins entries
        var collinsOut: [[String: Any]] = []
        if let col = data["collins"] as? [String: Any],
           let centries = col["collins_entries"] as? [[String: Any]] {
            outer: for ce in centries {
                let ents = ((ce["entries"] as? [String: Any])?["entry"] as? [[String: Any]]) ?? []
                for ent in ents {
                    for te in (ent["tran_entry"] as? [[String: Any]] ?? []) {
                        let posObj = (te["pos_entry"] as? [String: Any]) ?? [:]
                        let pos = (posObj["pos"] as? String) ?? ""
                        let tips = (posObj["pos_tips"] as? String) ?? ""
                        let tranRaw = (te["tran"] as? String) ?? ""
                        if tranRaw.isEmpty { continue }
                        var exs: [[String: String]] = []
                        let sents = ((te["exam_sents"] as? [String: Any])?["sent"] as? [[String: Any]]) ?? []
                        for s in sents.prefix(2) {
                            let en = boldTagsToMD((s["eng_sent"] as? String) ?? "")
                            let cn = stripHTML((s["chn_sent"] as? String) ?? "")
                            if !en.isEmpty { exs.append(["en": en, "cn": cn]) }
                        }
                        collinsOut.append(["pos": pos, "pos_tips": tips, "tran": boldTagsToMD(tranRaw), "examples": exs])
                        if collinsOut.count >= 6 { break outer }
                    }
                }
            }
        }
        result["collins"] = collinsOut

        // Bilingual examples
        var exOut: [[String: String]] = []
        if let blng = data["blng_sents_part"] as? [String: Any],
           let pairs = blng["sentence-pair"] as? [[String: Any]] {
            for sp in pairs.prefix(4) {
                let en = boldTagsToMD((sp["sentence-eng"] as? String) ?? (sp["sentence"] as? String) ?? "")
                let cn = stripHTML((sp["sentence-translation"] as? String) ?? "")
                if !en.isEmpty { exOut.append(["en": en, "cn": cn]) }
            }
        }
        result["examples"] = exOut
        if let e0 = exOut.first {
            result["example_en"] = e0["en"] ?? ""
            result["example_cn"] = e0["cn"] ?? ""
        }

        // Collocations
        var cols: [[String]] = []
        if let phrs = (data["phrs"] as? [String: Any])?["phrs"] as? [[String: Any]] {
            for pw in phrs.prefix(6) {
                guard let pobj = pw["phr"] as? [String: Any] else { continue }
                let hwRaw = ((pobj["headword"] as? [String: Any])?["l"] as? [String: Any])?["i"]
                let hw = (hwRaw as? String) ?? ((hwRaw as? [String])?.joined(separator: " ") ?? "")
                var cn = ""
                if let tr0 = (pobj["trs"] as? [[String: Any]])?.first,
                   let ti = ((tr0["tr"] as? [String: Any])?["l"] as? [String: Any])?["i"] {
                    cn = (ti as? String) ?? ((ti as? [String])?.joined(separator: " ") ?? "")
                }
                if !hw.isEmpty && !cn.isEmpty { cols.append([hw.trimmingCharacters(in: .whitespaces), cn.trimmingCharacters(in: .whitespaces)]) }
            }
        }
        result["collocations"] = cols

        // Synonyms
        var syns: [String] = []
        var seenS: Set<String> = [key]
        if let slist = (data["syno"] as? [String: Any])?["synos"] as? [[String: Any]] {
            for sw in slist {
                let ws = ((sw["syno"] as? [String: Any])?["ws"] as? [[String: Any]]) ?? []
                for item in ws {
                    let wt = (item["w"] as? String ?? "").trimmingCharacters(in: .whitespaces)
                    if !wt.isEmpty && !seenS.contains(wt.lowercased()) && syns.count < 8 {
                        seenS.insert(wt.lowercased())
                        syns.append(wt)
                    }
                }
            }
        }
        result["synonyms"] = syns

        // Derivatives
        var derivs: [String] = []
        if let rels = (data["rel_word"] as? [String: Any])?["rels"] as? [[String: Any]] {
            for rw in rels {
                let robj = (rw["rel"] as? [String: Any]) ?? [:]
                let rpos = (robj["pos"] as? String) ?? ""
                for wi in (robj["words"] as? [[String: Any]] ?? []) {
                    let dw = (wi["word"] as? String ?? "").trimmingCharacters(in: .whitespaces)
                    let dt = (wi["tran"] as? String ?? "").trimmingCharacters(in: .whitespaces)
                    if !dw.isEmpty && dw.lowercased() != key && derivs.count < 6 {
                        derivs.append("\(dw) \(rpos) \(dt)".trimmingCharacters(in: .whitespaces))
                    }
                }
            }
        }
        result["derivatives"] = derivs

        if !(result["defs"] as? [String] ?? []).isEmpty || !collinsOut.isEmpty {
            cacheLock.lock()
            dictCache[key] = result
            cacheLock.unlock()
            saveCache()
        }
        return result
    }

    func searchDictionary(query: String, localVocab: [[String: Any]]) -> [String: Any] {
        let q = query.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !q.isEmpty else { return ["query": "", "mode": "en", "results": []] }
        let isCn = hasCJK(q)
        let localWords = Set(localVocab.compactMap { ($0["word"] as? String)?.lowercased() })

        var results: [[String: Any]] = []
        var seen: Set<String> = []
        func addItem(_ raw: [String: Any], exact: Bool = false) {
            let w = (raw["word"] as? String ?? "").trimmingCharacters(in: .whitespaces)
            guard !w.isEmpty else { return }
            let k = w.lowercased()
            guard !seen.contains(k) else { return }
            seen.insert(k)
            var m = raw
            m["in_deck"] = localWords.contains(k)
            m["is_exact"] = exact
            results.append(m)
        }

        // 1. Local deck prefix / meaning matches first
        let ql = q.lowercased()
        for v in localVocab {
            let w = (v["word"] as? String) ?? ""
            let m = (v["meaning"] as? String) ?? ""
            if isCn {
                if m.contains(q) { addItem(v) }
            } else {
                if w.lowercased() == ql { addItem(v, exact: true) }
                else if w.lowercased().hasPrefix(ql) { addItem(v) }
            }
            if results.count >= 6 { break }
        }

        // 2. Youdao live suggest API (fast bilingual autocomplete!)
        if let enc = q.addingPercentEncoding(withAllowedCharacters: .urlQueryAllowed),
           let sdata = fetchJSON("https://dict.youdao.com/suggest?num=14&ver=3.0&doctype=json&cache=false&le=en&q=\(enc)", timeout: 4.5),
           let entries = (sdata["data"] as? [String: Any])?["entries"] as? [[String: Any]] {
            for e in entries {
                let ew = (e["entry"] as? String ?? "").trimmingCharacters(in: .whitespaces)
                let exp = (e["explain"] as? String ?? "").trimmingCharacters(in: .whitespaces)
                if !ew.isEmpty {
                    let sp = LuminaDB.splitPos(exp)
                    addItem([
                        "word": ew, "pos": sp.0, "meaning": sp.1,
                        "defs": exp.isEmpty ? [] : [exp], "ipa": ""
                    ], exact: !isCn && ew.lowercased() == ql)
                }
            }
        }

        // If English exact match wasn't in suggest, look it up directly
        if !isCn && !seen.contains(ql) && q.split(separator: " ").count <= 3 {
            let d = lookupWordDetail(q, useNetwork: true)
            if !(d["defs"] as? [String] ?? []).isEmpty {
                var m = d
                m["in_deck"] = localWords.contains(ql)
                m["is_exact"] = true
                results.insert(m, at: 0)
            }
        }

        return ["query": q, "mode": isCn ? "cn" : "en", "results": Array(results.prefix(16))]
    }

    // MARK: - Compiled Native Apple Vision OCR & PDFKit & Smart Importer

    func ocrImageNative(at url: URL) -> String {
        guard let nsImg = NSImage(contentsOf: url),
              let cgImg = nsImg.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
            return ""
        }
        let req = VNRecognizeTextRequest()
        req.recognitionLevel = .accurate
        req.recognitionLanguages = ["zh-Hans", "en-US"]
        req.usesLanguageCorrection = true
        if #available(macOS 13.0, *) {
            req.automaticallyDetectsLanguage = true
        }
        let handler = VNImageRequestHandler(cgImage: cgImg, options: [:])
        do {
            try handler.perform([req])
        } catch {
            return ""
        }
        let results = (req.results ?? []).sorted { a, b in
            let ay = a.boundingBox.midY, by = b.boundingBox.midY
            if abs(ay - by) > 0.015 { return ay > by }
            return a.boundingBox.minX < b.boundingBox.minX
        }
        return results.compactMap { $0.topCandidates(1).first?.string }.joined(separator: "\n")
    }

    func extractPDFNative(at url: URL) -> String {
        guard let doc = PDFDocument(url: url) else { return "" }
        var out = ""
        for i in 0..<doc.pageCount {
            if let s = doc.page(at: i)?.string { out += s + "\n" }
        }
        return out
    }

    func extractDocxText(at url: URL) -> String {
        let p = Process()
        p.executableURL = URL(fileURLWithPath: "/usr/bin/unzip")
        p.arguments = ["-p", url.path, "word/document.xml"]
        let pipe = Pipe()
        p.standardOutput = pipe
        p.standardError = FileHandle.nullDevice
        try? p.run()
        let data = pipe.fileHandleForReading.readDataToEndOfFile()
        p.waitUntilExit()
        guard let xml = String(data: data, encoding: .utf8) else { return "" }
        let withNewlines = xml.replacingOccurrences(of: "</w:p>", with: "\n")
            .replacingOccurrences(of: "</w:tc>", with: "\t")
        return stripHTML(withNewlines)
    }

    func parseLinesLocally(_ text: String) -> [[String: Any]] {
        var entries: [[String: Any]] = []
        var seen: Set<String> = []
        let posRx = try? NSRegularExpression(pattern: #"\b(n|v|vt|vi|adj|adv|prep|conj|pron|num|art|int|phr|abbr)\b\.?"#, options: .caseInsensitive)

        for rawLine in text.components(separatedBy: .newlines) {
            var line = rawLine.trimmingCharacters(in: .whitespacesAndNewlines)
            if line.isEmpty { continue }
            line = line.replacingOccurrences(of: #"^\d+[\.\)、:\s]+"#, with: "", options: .regularExpression).trimmingCharacters(in: .whitespaces)
            if line.isEmpty { continue }

            var eng = ""
            var cn = ""
            if let r = line.range(of: "：") {
                eng = String(line[..<r.lowerBound])
                cn = String(line[r.upperBound...])
            } else if let r = line.range(of: "\t") {
                eng = String(line[..<r.lowerBound])
                cn = String(line[r.upperBound...])
            } else if let r = line.range(of: #"[\u4e00-\u9fff]"#, options: .regularExpression) {
                eng = String(line[..<r.lowerBound])
                cn = String(line[r.lowerBound...])
            } else if let r = line.range(of: #"^[A-Za-z][A-Za-z\-']*(?:\s+[A-Za-z][A-Za-z\-']*){0,3}"#, options: .regularExpression) {
                eng = String(line[r])
            }

            eng = eng.replacingOccurrences(of: #"/[^/]+/|\[[^\]]+\]"#, with: " ", options: .regularExpression)
            var pos = ""
            if let rx = posRx, let m = rx.firstMatch(in: eng, range: NSRange(eng.startIndex..., in: eng)),
               m.range.location > 0, let r = Range(m.range(at: 1), in: eng), let full = Range(m.range, in: eng) {
                pos = eng[r].lowercased() + "."
                eng = String(eng[..<full.lowerBound])
            }
            eng = eng.replacingOccurrences(of: #"[^A-Za-z\s'\-=]"#, with: " ", options: .regularExpression)
                .components(separatedBy: .whitespaces).filter { !$0.isEmpty }.joined(separator: " ")
                .trimmingCharacters(in: CharacterSet(charactersIn: " -'"))

            if eng.count < 2 || eng.split(separator: " ").count > 5 { continue }
            let key = eng.lowercased()
            if seen.contains(key) { continue }
            seen.insert(key)

            let cnClean = cn.trimmingCharacters(in: CharacterSet(charactersIn: " ;；,，\t"))
            entries.append([
                "word": eng, "syllables": LuminaDB.autoSyllabify(eng),
                "ipa": "", "pos": pos, "meaning": cnClean,
                "note": "", "speak": eng, "example_en": "", "example_cn": "",
                "collocations": [], "derivatives": [], "synonyms": []
            ])
        }
        return entries
    }

    func extractFromFileOrText(filePath: String?, pastedText: String) -> (ok: Bool, entries: [[String: Any]], msg: String) {
        var rawText = pastedText.trimmingCharacters(in: .whitespacesAndNewlines)
        let imgExts = Set(["png", "jpg", "jpeg", "webp", "heic", "bmp", "tiff"])
        var usedOCR = false

        if let fp = filePath, !fp.isEmpty {
            let url = URL(fileURLWithPath: fp)
            let ext = url.pathExtension.lowercased()
            if imgExts.contains(ext) {
                rawText = ocrImageNative(at: url)
                usedOCR = true
            } else if ext == "pdf" {
                rawText = extractPDFNative(at: url)
            } else if ext == "docx" {
                rawText = extractDocxText(at: url)
            } else {
                rawText = (try? String(contentsOf: url, encoding: .utf8)) ?? ""
            }
        }

        if rawText.isEmpty {
            return (false, [], usedOCR ? "未能从图片识别出文字，请确认图片清晰度" : "未读取到有效文本内容")
        }

        var entries = parseLinesLocally(rawText)
        if entries.isEmpty {
            return (false, [], "未能提取到英文单词，请检查格式")
        }

        // Concurrent free authoritative dictionary enrichment (up to 100 words)
        let limit = min(entries.count, 100)
        let group = DispatchGroup()
        let sem = DispatchSemaphore(value: 6)
        let lock = NSLock()
        var enrichedCount = 0

        for i in 0..<limit {
            group.enter()
            DispatchQueue.global(qos: .userInitiated).async {
                sem.wait()
                defer { sem.signal(); group.leave() }
                let w = (entries[i]["word"] as? String) ?? ""
                let d = self.lookupWordDetail(w, useNetwork: true)
                guard !(d["defs"] as? [String] ?? []).isEmpty || !(d["ipa"] as? String ?? "").isEmpty else { return }
                lock.lock()
                if (entries[i]["ipa"] as? String ?? "").isEmpty {
                    entries[i]["ipa"] = d["ipa"] ?? ""
                    entries[i]["uk_ipa"] = d["uk_ipa"] ?? d["ipa"] ?? ""
                    entries[i]["us_ipa"] = d["us_ipa"] ?? d["ipa"] ?? ""
                }
                if (entries[i]["pos"] as? String ?? "").isEmpty { entries[i]["pos"] = d["pos"] ?? "" }
                if (entries[i]["meaning"] as? String ?? "").isEmpty { entries[i]["meaning"] = d["meaning"] ?? "" }
                if let defs = d["defs"] as? [String], !defs.isEmpty { entries[i]["defs"] = defs }
                entries[i]["example_en"] = d["example_en"] ?? ""
                entries[i]["example_cn"] = d["example_cn"] ?? ""
                entries[i]["collocations"] = d["collocations"] ?? []
                entries[i]["derivatives"] = d["derivatives"] ?? []
                entries[i]["synonyms"] = d["synonyms"] ?? []
                enrichedCount += 1
                lock.unlock()
            }
        }
        group.wait()

        let srcLabel = usedOCR ? "原生 Apple Vision 离线识图" : "本地文本解析"
        return (true, entries, "\(srcLabel) + 词典补全完成（已提取 \(entries.count) 词，补全 \(enrichedCount) 词音标与例句）")
    }
}
