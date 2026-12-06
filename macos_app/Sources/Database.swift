import Foundation
import SQLite3
import zlib

/// Thread-safe local SQLite3 database + FSRS-5 scheduling + built-in 14 open-source wordbooks + real study-time tracker.
final class LuminaDB {
    static let shared = LuminaDB()

    let appSupportDir: URL
    let dbURL: URL
    private let defaults: UserDefaults
    private let queue = DispatchQueue(label: "com.lumina.db")
    private let syncQueue = DispatchQueue(label: "com.lumina.sync")
    private var pushWorkItem: DispatchWorkItem?
    private var db: OpaquePointer?

    let dailyWords: [(String, String)] = [
        ("Serpentine", "蜿蜒曲折的"), ("Ephemeral", "短暂而美好的"), ("Solitude", "宁静的独处"),
        ("Luminous", "散发柔和微光的"), ("Resilience", "韧性与复原力"), ("Eloquent", "雄辩而富有感染力的"),
        ("Ethereal", "空灵轻盈的"), ("Aurora", "极光；曙光"), ("Mellifluous", "宛转悦耳的"),
        ("Vellichor", "旧书店里时光沉淀的气息"), ("Sonder", "觉察众生皆有各自悲欢的顿悟"),
        ("Petrichor", "雨落干土时的清新泥香"), ("Apricity", "冬日暖阳的温润"), ("Numinous", "令人敬畏而神圣的"),
        ("Quiescent", "沉静蛰伏的"), ("Labyrinth", "曲折迷宫"), ("Aureate", "镀金般灿烂的"),
        ("Crepuscular", "黄昏薄暮的"), ("Ineffable", "难以言喻的美妙"), ("Liminal", "临界与过渡之境"),
        ("Nocturne", "夜曲；夜景画"), ("Opaline", "如蛋白石般流光溢彩的"), ("Pellucid", "清澈透明的"),
        ("Reverie", "白日梦；沉醉的遐思"), ("Sylvan", "幽林深处的"), ("Talisman", "护身符；信念寄托"),
        ("Umbra", "本影；深邃的暗影"), ("Vespertine", "傍晚盛放的"), ("Wistful", "淡淡眷恋与怅惘的"),
        ("Zenith", "天顶；鼎盛之巅"), ("Alpenglow", "日落映照雪峰的玫瑰余晖"), ("Brumal", "深冬寒冽的"),
        ("Celestial", "苍穹星辰的"), ("Driftwood", "随波远行的浮木"), ("Evensong", "暮色晚祷之声")
    ]

    init(customAppSupportDir: URL? = nil, defaults: UserDefaults = .standard) {
        self.defaults = defaults
        if let custom = customAppSupportDir {
            appSupportDir = custom
        } else {
            let base = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask).first!
            appSupportDir = base.appendingPathComponent("Lumina", isDirectory: true)
        }
        try? FileManager.default.createDirectory(at: appSupportDir, withIntermediateDirectories: true)
        dbURL = appSupportDir.appendingPathComponent("lumina.sqlite")
        queue.sync {
            openAndMigrate()
        }
        if defaults.object(forKey: "lumina_sync_dir") == nil, let detected = detectDefaultSyncDir() {
            defaults.set(detected.dir, forKey: "lumina_sync_dir")
            if defaults.object(forKey: "lumina_sync_enabled") == nil {
                defaults.set(true, forKey: "lumina_sync_enabled")
            }
        }
    }

    private func openAndMigrate() {
        if sqlite3_open(dbURL.path, &db) != SQLITE_OK {
            return
        }
        execLocked("PRAGMA journal_mode=WAL;")
        execLocked("PRAGMA foreign_keys=ON;")
        execLocked("""
        CREATE TABLE IF NOT EXISTS decks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            book_id TEXT DEFAULT '',
            color TEXT DEFAULT '#1d5a7a',
            tag TEXT DEFAULT 'VOCAB',
            per_day INTEGER DEFAULT 20,
            created_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS cards (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            deck_id INTEGER NOT NULL,
            word TEXT NOT NULL,
            speak TEXT DEFAULT '',
            syllables TEXT DEFAULT '',
            uk_ipa TEXT DEFAULT '',
            us_ipa TEXT DEFAULT '',
            pos TEXT DEFAULT '',
            meaning TEXT DEFAULT '',
            defs_json TEXT DEFAULT '[]',
            example_en TEXT DEFAULT '',
            example_cn TEXT DEFAULT '',
            collocations_json TEXT DEFAULT '[]',
            derivatives_json TEXT DEFAULT '[]',
            synonyms_json TEXT DEFAULT '[]',
            note TEXT DEFAULT '',
            starred INTEGER DEFAULT 0,
            mastered INTEGER DEFAULT 0,
            state INTEGER DEFAULT 0,
            stability REAL DEFAULT 0,
            difficulty REAL DEFAULT 0,
            reps INTEGER DEFAULT 0,
            lapses INTEGER DEFAULT 0,
            due_ts REAL DEFAULT 0,
            last_review_ts REAL DEFAULT 0,
            added_at INTEGER NOT NULL,
            FOREIGN KEY(deck_id) REFERENCES decks(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_cards_deck ON cards(deck_id);
        CREATE INDEX IF NOT EXISTS idx_cards_state_due ON cards(deck_id, mastered, state, due_ts);
        CREATE TABLE IF NOT EXISTS revlog (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            card_id INTEGER NOT NULL,
            deck_id INTEGER NOT NULL,
            ease INTEGER NOT NULL,
            duration_ms INTEGER DEFAULT 0,
            ts INTEGER NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_revlog_ts ON revlog(ts);
        CREATE TABLE IF NOT EXISTS study_time (
            day TEXT PRIMARY KEY,
            seconds INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS kv (
            key TEXT PRIMARY KEY,
            val TEXT NOT NULL
        );
        """)
        repairMalformedCardsLocked()
    }

    /// Cleans any legacy compound/malformed card words like "innovative = original" or "accordingly=thus"
    /// while preserving existing FSRS study history and deduplicating cleanly per deck.
    private func repairMalformedCardsLocked() {
        var stmt: OpaquePointer?
        var dirtyRows: [(id: Int, deckId: Int, word: String, speak: String)] = []
        let sql = """
        SELECT id, deck_id, word, speak FROM cards
        WHERE word LIKE '%=%' OR word LIKE '%＝%' OR word LIKE '%≈%' OR word LIKE '%~%'
           OR word LIKE '%/%' OR word LIKE '%;%' OR word LIKE '%；%' OR word LIKE '%|%' OR word LIKE '%｜%'
        """
        if sqlite3_prepare_v2(db, sql, -1, &stmt, nil) == SQLITE_OK {
            while sqlite3_step(stmt) == SQLITE_ROW {
                dirtyRows.append((
                    Int(sqlite3_column_int64(stmt, 0)),
                    Int(sqlite3_column_int64(stmt, 1)),
                    colStr(stmt, 2),
                    colStr(stmt, 3)
                ))
            }
        }
        sqlite3_finalize(stmt)
        guard !dirtyRows.isEmpty else { return }

        let seps = CharacterSet(charactersIn: "=＝≈~～/;；|｜")
        for row in dirtyRows {
            let parts = row.word.components(separatedBy: seps)
            let cleanedPrimary = (parts.first ?? "")
                .replacingOccurrences(of: #"[^A-Za-z\s'\-]"#, with: " ", options: .regularExpression)
                .components(separatedBy: .whitespaces).filter { !$0.isEmpty }.joined(separator: " ")
                .trimmingCharacters(in: CharacterSet(charactersIn: " -'"))
            guard cleanedPrimary.count >= 2 else { continue }

            // If another clean card with the same word already exists in this deck, skip renaming to avoid dupes
            var existingCleanId = 0
            var chk: OpaquePointer?
            if sqlite3_prepare_v2(db, "SELECT id FROM cards WHERE deck_id = ? AND lower(word) = lower(?) AND id != ? LIMIT 1", -1, &chk, nil) == SQLITE_OK {
                sqlite3_bind_int64(chk, 1, Int64(row.deckId))
                bindText(chk, 2, cleanedPrimary)
                sqlite3_bind_int64(chk, 3, Int64(row.id))
                if sqlite3_step(chk) == SQLITE_ROW {
                    existingCleanId = Int(sqlite3_column_int64(chk, 0))
                }
            }
            sqlite3_finalize(chk)

            if existingCleanId > 0 {
                // Keep whichever has progress; if dirty row has no progress delete it, else preserve cleaned primary name
                var repsDirty = 0
                var rchk: OpaquePointer?
                if sqlite3_prepare_v2(db, "SELECT reps FROM cards WHERE id = ?", -1, &rchk, nil) == SQLITE_OK {
                    sqlite3_bind_int64(rchk, 1, Int64(row.id))
                    if sqlite3_step(rchk) == SQLITE_ROW { repsDirty = Int(sqlite3_column_int(rchk, 0)) }
                }
                sqlite3_finalize(rchk)
                if repsDirty == 0 {
                    execLocked("DELETE FROM cards WHERE id = \(row.id)")
                    continue
                }
            }

            var upd: OpaquePointer?
            if sqlite3_prepare_v2(db, "UPDATE cards SET word = ?, speak = ?, syllables = CASE WHEN syllables = '' OR syllables LIKE '%=%' THEN ? ELSE syllables END WHERE id = ?", -1, &upd, nil) == SQLITE_OK {
                bindText(upd, 1, cleanedPrimary)
                bindText(upd, 2, cleanedPrimary)
                bindText(upd, 3, Self.autoSyllabify(cleanedPrimary))
                sqlite3_bind_int64(upd, 4, Int64(row.id))
                sqlite3_step(upd)
            }
            sqlite3_finalize(upd)
        }
    }

    @discardableResult
    private func execLocked(_ sql: String) -> Bool {
        guard let db = db else { return false }
        return sqlite3_exec(db, sql, nil, nil, nil) == SQLITE_OK
    }

    private func bindText(_ stmt: OpaquePointer?, _ idx: Int32, _ str: String) {
        let transient = unsafeBitCast(-1, to: sqlite3_destructor_type.self)
        sqlite3_bind_text(stmt, idx, str, -1, transient)
    }

    private func colStr(_ stmt: OpaquePointer?, _ idx: Int32) -> String {
        guard let c = sqlite3_column_text(stmt, idx) else { return "" }
        return String(cString: c)
    }

    // MARK: - Key-Value State

    func loadState() -> [String: Any] {
        return queue.sync { loadStateLocked() }
    }

    private func loadStateLocked() -> [String: Any] {
        var st: [String: Any] = [
            "wallpaper": "cur_pastel_sky",
            "wp_deck_order": [String](),
            "wp_deck_cursor": 0,
            "wp_displayed_ids": [String](),
            "wp_last_refresh_ts": 0.0,
            "accent": "us",
            "font_size": "md",
            "auto_audio": true,
            "auto_example_audio": true,
            "round_size": 15,
            "post_review_spelling": true,
            "spelling_skip_count": 0,
            "spelling_nudge_shown": false,
            "learn_dots_tip_dismissed": false,
            "active_deck_id": 0,
            "search_history": [[String: Any]](),
            "checkins": [String](),
            "active_rounds": [String: Any]()
        ]
        var stmt: OpaquePointer?
        if sqlite3_prepare_v2(db, "SELECT val FROM kv WHERE key = 'user_state'", -1, &stmt, nil) == SQLITE_OK {
            if sqlite3_step(stmt) == SQLITE_ROW {
                let raw = colStr(stmt, 0)
                if let data = raw.data(using: .utf8),
                   let obj = try? JSONSerialization.jsonObject(with: data) as? [String: Any] {
                    for (k, v) in obj { st[k] = v }
                }
            }
        }
        sqlite3_finalize(stmt)
        if let rs = st["round_size"] as? Int, ![10, 15, 20].contains(rs) { st["round_size"] = 15 }
        if let fs = st["font_size"] as? String, !["sm", "md", "lg"].contains(fs) { st["font_size"] = "md" }
        return st
    }

    func updateState(_ mutate: (inout [String: Any]) -> Void) -> [String: Any] {
        return queue.sync {
            var st = loadStateLocked()
            mutate(&st)
            saveStateLocked(st)
            return st
        }
    }

    private func saveStateLocked(_ st: [String: Any]) {
        guard let data = try? JSONSerialization.data(withJSONObject: st, options: []),
              let raw = String(data: data, encoding: .utf8) else { return }
        var stmt: OpaquePointer?
        if sqlite3_prepare_v2(db, "INSERT OR REPLACE INTO kv(key, val) VALUES('user_state', ?)", -1, &stmt, nil) == SQLITE_OK {
            bindText(stmt, 1, raw)
            sqlite3_step(stmt)
        }
        sqlite3_finalize(stmt)
    }

    // MARK: - Resources (Wallpapers & Built-in Wordbook Catalog)

    static func resourceURL(_ subPath: String) -> URL? {
        if let res = Bundle.main.resourceURL {
            let u = res.appendingPathComponent(subPath)
            if FileManager.default.fileExists(atPath: u.path) { return u }
        }
        let dev = URL(fileURLWithPath: FileManager.default.currentDirectoryPath).appendingPathComponent("app/Resources/\(subPath)")
        if FileManager.default.fileExists(atPath: dev.path) { return dev }
        return nil
    }

    func loadWallpaperCatalog() -> [[String: String]] {
        guard let url = Self.resourceURL("wallpapers/wallpapers.json"),
              let data = try? Data(contentsOf: url),
              let arr = try? JSONSerialization.jsonObject(with: data) as? [[String: String]] else {
            return [["id": "cur_pastel_sky", "file": "cur_pastel_sky.jpg", "tone": "light", "title": "Pastel Sky", "subtitle": "北欧暮空 · 粉霞与薰衣草柔云"]]
        }
        return arr
    }

    func getDisplayedWallpapers(state st: inout [String: Any]) -> (list: [[String: Any]], cooldownRem: Int, poolSize: Int) {
        let catalog = loadWallpaperCatalog()
        let byId = Dictionary(uniqueKeysWithValues: catalog.compactMap { w -> (String, [String: String])? in
            guard let id = w["id"] else { return nil }
            return (id, w)
        })
        var displayed = (st["wp_displayed_ids"] as? [String] ?? []).filter { byId[$0] != nil }
        if displayed.count < 6 {
            var order = catalog.compactMap { $0["id"] }.shuffled()
            let cur = (st["wallpaper"] as? String) ?? "cur_pastel_sky"
            if let idx = order.firstIndex(of: cur) {
                order.remove(at: idx)
                order.insert(cur, at: 0)
            }
            displayed = Array(order.prefix(6))
            st["wp_deck_order"] = order
            st["wp_deck_cursor"] = displayed.count
            st["wp_displayed_ids"] = displayed
        }
        let now = Date().timeIntervalSince1970
        let lastTs = (st["wp_last_refresh_ts"] as? Double) ?? 0.0
        let rem = max(0, Int(ceil(10.0 - (now - lastTs))))
        let list: [[String: Any]] = displayed.compactMap { id in
            guard let w = byId[id], let f = w["file"] else { return nil }
            return [
                "id": id,
                "file": f,
                "url": "lumina://app/wallpapers/\(f)",
                "blur_url": "lumina://app/blur/\(f)",
                "is_light": WallpaperBlurCache.shared.isLight(forFilename: f),
                "title": w["title"] ?? id,
                "subtitle": w["subtitle"] ?? ""
            ]
        }
        return (list, rem, catalog.count)
    }

    func refreshWallpapers() -> [String: Any] {
        return queue.sync {
            var st = loadStateLocked()
            let catalog = loadWallpaperCatalog()
            let now = Date().timeIntervalSince1970
            let lastTs = (st["wp_last_refresh_ts"] as? Double) ?? 0.0
            let rem = 10.0 - (now - lastTs)
            if rem > 0.1 {
                return ["ok": false, "cooldown": Int(ceil(rem))]
            }
            let byId = Dictionary(uniqueKeysWithValues: catalog.compactMap { w -> (String, [String: String])? in
                guard let id = w["id"] else { return nil }
                return (id, w)
            })
            let prev = Set(st["wp_displayed_ids"] as? [String] ?? [])
            var order = (st["wp_deck_order"] as? [String] ?? []).filter { byId[$0] != nil }
            var cursor = (st["wp_deck_cursor"] as? Int) ?? 0
            if order.count < catalog.count {
                order = catalog.compactMap { $0["id"] }.shuffled()
                cursor = 0
            }
            var chosen: [String] = []
            var tries = 0
            while chosen.count < min(6, order.count) && tries < 4 {
                if cursor >= order.count {
                    order.shuffle()
                    cursor = 0
                    tries += 1
                }
                let cand = order[cursor]
                cursor += 1
                if !chosen.contains(cand) && (!prev.contains(cand) || tries >= 2) {
                    chosen.append(cand)
                }
            }
            st["wp_deck_order"] = order
            st["wp_deck_cursor"] = cursor
            st["wp_displayed_ids"] = chosen
            st["wp_last_refresh_ts"] = now
            saveStateLocked(st)
            let items: [[String: Any]] = chosen.compactMap { id in
                guard let w = byId[id], let f = w["file"] else { return nil }
                return [
                    "id": id,
                    "file": f,
                    "url": "lumina://app/wallpapers/\(f)",
                    "blur_url": "lumina://app/blur/\(f)",
                    "is_light": WallpaperBlurCache.shared.isLight(forFilename: f),
                    "title": w["title"] ?? id,
                    "subtitle": w["subtitle"] ?? ""
                ]
            }
            return ["ok": true, "wallpapers": items, "cooldown": 10]
        }
    }

    func loadWordbookCatalog() -> [[String: Any]] {
        guard let url = Self.resourceURL("wordbooks/catalog.json"),
              let data = try? Data(contentsOf: url),
              let arr = try? JSONSerialization.jsonObject(with: data) as? [[String: Any]] else {
            return []
        }
        let installedIds = queue.sync { installedBookIdsLocked() }
        return arr.map { item in
            var m = item
            let bid = (item["id"] as? String) ?? ""
            m["installed"] = installedIds[bid] != nil
            m["deck_id"] = installedIds[bid] ?? 0
            return m
        }
    }

    private func installedBookIdsLocked() -> [String: Int] {
        var map: [String: Int] = [:]
        var stmt: OpaquePointer?
        if sqlite3_prepare_v2(db, "SELECT id, book_id FROM decks WHERE book_id != ''", -1, &stmt, nil) == SQLITE_OK {
            while sqlite3_step(stmt) == SQLITE_ROW {
                let id = Int(sqlite3_column_int64(stmt, 0))
                let bid = colStr(stmt, 1)
                if !bid.isEmpty { map[bid] = id }
            }
        }
        sqlite3_finalize(stmt)
        return map
    }

    private func gunzipFile(at url: URL) -> Data? {
        guard let gz = gzopen(url.path, "rb") else { return nil }
        defer { gzclose(gz) }
        var out = Data()
        var buf = [UInt8](repeating: 0, count: 65536)
        while true {
            let n = gzread(gz, &buf, UInt32(buf.count))
            if n > 0 {
                out.append(buf, count: Int(n))
            } else {
                break
            }
        }
        return out
    }

    func installBuiltinWordbook(bookId: String) -> [String: Any] {
        guard let catURL = Self.resourceURL("wordbooks/catalog.json"),
              let catData = try? Data(contentsOf: catURL),
              let catalog = try? JSONSerialization.jsonObject(with: catData) as? [[String: Any]],
              let meta = catalog.first(where: { ($0["id"] as? String) == bookId }),
              let fileName = meta["file"] as? String,
              let gzURL = Self.resourceURL("wordbooks/\(fileName)"),
              let rawJSON = gunzipFile(at: gzURL),
              let entries = try? JSONSerialization.jsonObject(with: rawJSON) as? [[String: Any]] else {
            return ["ok": false, "error": "词书文件加载失败"]
        }

        return queue.sync {
            // If already installed, just switch to it!
            let existing = installedBookIdsLocked()
            if let did = existing[bookId] {
                var st = loadStateLocked()
                st["active_deck_id"] = did
                saveStateLocked(st)
                return ["ok": true, "did": did, "already": true, "title": meta["title"] ?? bookId]
            }

            let title = (meta["title"] as? String) ?? bookId
            let color = (meta["color"] as? String) ?? "#1d5a7a"
            let tag = (meta["tag"] as? String) ?? "VOCAB"
            let nowSec = Int(Date().timeIntervalSince1970)

            execLocked("BEGIN TRANSACTION;")
            var deckId = 0
            var dstmt: OpaquePointer?
            if sqlite3_prepare_v2(db, "INSERT INTO decks(name, book_id, color, tag, per_day, created_at) VALUES(?,?,?,?,25,?)", -1, &dstmt, nil) == SQLITE_OK {
                bindText(dstmt, 1, title)
                bindText(dstmt, 2, bookId)
                bindText(dstmt, 3, color)
                bindText(dstmt, 4, tag)
                sqlite3_bind_int64(dstmt, 5, Int64(nowSec))
                if sqlite3_step(dstmt) == SQLITE_DONE {
                    deckId = Int(sqlite3_last_insert_rowid(db))
                }
            }
            sqlite3_finalize(dstmt)

            guard deckId > 0 else {
                execLocked("ROLLBACK;")
                return ["ok": false, "error": "创建词书失败"]
            }

            var cstmt: OpaquePointer?
            let insSQL = """
            INSERT INTO cards(deck_id, word, speak, syllables, uk_ipa, us_ipa, pos, meaning, defs_json,
                example_en, example_cn, collocations_json, derivatives_json, synonyms_json, note, added_at)
            VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """
            if sqlite3_prepare_v2(db, insSQL, -1, &cstmt, nil) == SQLITE_OK {
                for item in entries {
                    let w = (item["w"] as? String ?? "").trimmingCharacters(in: .whitespacesAndNewlines)
                    if w.isEmpty { continue }
                    let syl = (item["syl"] as? String) ?? ""
                    let uk = (item["uk"] as? String) ?? ""
                    let us = (item["us"] as? String) ?? ""
                    let pos = (item["p"] as? String) ?? ""
                    let meaning = (item["m"] as? String) ?? ""
                    let defsStr = jsonString(item["d"] ?? [])
                    let ee = (item["ee"] as? String) ?? ""
                    let ec = (item["ec"] as? String) ?? ""
                    let colsStr = jsonString(item["c"] ?? [])
                    let drStr = jsonString(item["dr"] ?? [])
                    let synStr = jsonString(item["s"] ?? [])

                    sqlite3_reset(cstmt)
                    sqlite3_bind_int64(cstmt, 1, Int64(deckId))
                    bindText(cstmt, 2, w)
                    bindText(cstmt, 3, w.replacingOccurrences(of: "=", with: ","))
                    bindText(cstmt, 4, syl)
                    bindText(cstmt, 5, uk)
                    bindText(cstmt, 6, us)
                    bindText(cstmt, 7, pos)
                    bindText(cstmt, 8, meaning)
                    bindText(cstmt, 9, defsStr)
                    bindText(cstmt, 10, ee)
                    bindText(cstmt, 11, ec)
                    bindText(cstmt, 12, colsStr)
                    bindText(cstmt, 13, drStr)
                    bindText(cstmt, 14, synStr)
                    bindText(cstmt, 15, "")
                    sqlite3_bind_int64(cstmt, 16, Int64(nowSec))
                    sqlite3_step(cstmt)
                }
            }
            sqlite3_finalize(cstmt)
            execLocked("COMMIT;")

            var st = loadStateLocked()
            st["active_deck_id"] = deckId
            saveStateLocked(st)
            scheduleCloudPush()
            return ["ok": true, "did": deckId, "count": entries.count, "title": title]
        }
    }

    func createCustomDeck(name: String, entries: [[String: Any]]) -> [String: Any] {
        return queue.sync {
            let cleanName = name.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty ? "自定义词书" : name.trimmingCharacters(in: .whitespacesAndNewlines)
            let nowSec = Int(Date().timeIntervalSince1970)
            execLocked("BEGIN TRANSACTION;")
            var deckId = 0
            var dstmt: OpaquePointer?
            if sqlite3_prepare_v2(db, "INSERT INTO decks(name, book_id, color, tag, per_day, created_at) VALUES(?, '', '#2a4f6e', 'CUSTOM', 25, ?)", -1, &dstmt, nil) == SQLITE_OK {
                bindText(dstmt, 1, cleanName)
                sqlite3_bind_int64(dstmt, 2, Int64(nowSec))
                if sqlite3_step(dstmt) == SQLITE_DONE {
                    deckId = Int(sqlite3_last_insert_rowid(db))
                }
            }
            sqlite3_finalize(dstmt)
            guard deckId > 0 else {
                execLocked("ROLLBACK;")
                return ["ok": false, "error": "创建词书失败"]
            }

            var added = 0
            var cstmt: OpaquePointer?
            let insSQL = """
            INSERT INTO cards(deck_id, word, speak, syllables, uk_ipa, us_ipa, pos, meaning, defs_json,
                example_en, example_cn, collocations_json, derivatives_json, synonyms_json, note, added_at)
            VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """
            if sqlite3_prepare_v2(db, insSQL, -1, &cstmt, nil) == SQLITE_OK {
                for item in entries {
                    let w = (item["word"] as? String ?? "").trimmingCharacters(in: .whitespacesAndNewlines)
                    if w.isEmpty { continue }
                    let pos = (item["pos"] as? String) ?? ""
                    let meaning = (item["meaning"] as? String) ?? ""
                    let ipa = (item["ipa"] as? String) ?? ""
                    let defs = (item["defs"] as? [String]) ?? (meaning.isEmpty ? [] : ["\(pos) \(meaning)".trimmingCharacters(in: .whitespaces)])

                    sqlite3_reset(cstmt)
                    sqlite3_bind_int64(cstmt, 1, Int64(deckId))
                    bindText(cstmt, 2, w)
                    bindText(cstmt, 3, (item["speak"] as? String) ?? w)
                    bindText(cstmt, 4, (item["syllables"] as? String) ?? "")
                    bindText(cstmt, 5, (item["uk_ipa"] as? String) ?? ipa)
                    bindText(cstmt, 6, (item["us_ipa"] as? String) ?? ipa)
                    bindText(cstmt, 7, pos)
                    bindText(cstmt, 8, meaning)
                    bindText(cstmt, 9, jsonString(defs))
                    bindText(cstmt, 10, (item["example_en"] as? String) ?? "")
                    bindText(cstmt, 11, (item["example_cn"] as? String) ?? "")
                    bindText(cstmt, 12, jsonString(item["collocations"] ?? []))
                    bindText(cstmt, 13, jsonString(item["derivatives"] ?? []))
                    bindText(cstmt, 14, jsonString(item["synonyms"] ?? []))
                    bindText(cstmt, 15, (item["note"] as? String) ?? "")
                    sqlite3_bind_int64(cstmt, 16, Int64(nowSec))
                    if sqlite3_step(cstmt) == SQLITE_DONE { added += 1 }
                }
            }
            sqlite3_finalize(cstmt)
            execLocked("COMMIT;")

            var st = loadStateLocked()
            st["active_deck_id"] = deckId
            saveStateLocked(st)
            scheduleCloudPush()
            return ["ok": true, "did": deckId, "added": added, "name": cleanName]
        }
    }

    func addWordToActiveDeck(_ detail: [String: Any], starred: Bool = true) -> [String: Any] {
        return queue.sync {
            let w = (detail["word"] as? String ?? "").trimmingCharacters(in: .whitespacesAndNewlines)
            guard !w.isEmpty else { return ["ok": false] }
            let nowSec = Int(Date().timeIntervalSince1970)
            var did = activeDeckIdLocked()
            if did == 0 {
                // Create default "我的生词本" if user hasn't picked a book yet!
                var dstmt: OpaquePointer?
                if sqlite3_prepare_v2(db, "INSERT INTO decks(name, book_id, color, tag, per_day, created_at) VALUES('我的生词本', '', '#2b594f', 'VOCAB', 20, ?)", -1, &dstmt, nil) == SQLITE_OK {
                    sqlite3_bind_int64(dstmt, 1, Int64(nowSec))
                    if sqlite3_step(dstmt) == SQLITE_DONE {
                        did = Int(sqlite3_last_insert_rowid(db))
                        var st = loadStateLocked()
                        st["active_deck_id"] = did
                        saveStateLocked(st)
                    }
                }
                sqlite3_finalize(dstmt)
            }

            // Check if word already exists in deck
            var chk: OpaquePointer?
            var existingId = 0
            if sqlite3_prepare_v2(db, "SELECT id FROM cards WHERE deck_id = ? AND lower(word) = lower(?) LIMIT 1", -1, &chk, nil) == SQLITE_OK {
                sqlite3_bind_int64(chk, 1, Int64(did))
                bindText(chk, 2, w)
                if sqlite3_step(chk) == SQLITE_ROW {
                    existingId = Int(sqlite3_column_int64(chk, 0))
                }
            }
            sqlite3_finalize(chk)

            if existingId > 0 {
                if starred {
                    execLocked("UPDATE cards SET starred = 1 WHERE id = \(existingId)")
                }
                return ["ok": true, "cid": existingId, "existed": true]
            }

            let pos = (detail["pos"] as? String) ?? ""
            let meaning = (detail["meaning"] as? String) ?? ""
            let ipa = (detail["ipa"] as? String) ?? ""
            let defs = (detail["defs"] as? [String]) ?? (meaning.isEmpty ? [] : ["\(pos) \(meaning)".trimmingCharacters(in: .whitespaces)])

            var ins: OpaquePointer?
            let sql = """
            INSERT INTO cards(deck_id, word, speak, syllables, uk_ipa, us_ipa, pos, meaning, defs_json,
                example_en, example_cn, collocations_json, derivatives_json, synonyms_json, note, starred, added_at)
            VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """
            var newId = 0
            if sqlite3_prepare_v2(db, sql, -1, &ins, nil) == SQLITE_OK {
                sqlite3_bind_int64(ins, 1, Int64(did))
                bindText(ins, 2, w)
                bindText(ins, 3, w)
                bindText(ins, 4, (detail["syllables"] as? String) ?? "")
                bindText(ins, 5, (detail["uk_ipa"] as? String) ?? ipa)
                bindText(ins, 6, (detail["us_ipa"] as? String) ?? ipa)
                bindText(ins, 7, pos)
                bindText(ins, 8, meaning)
                bindText(ins, 9, jsonString(defs))
                bindText(ins, 10, (detail["example_en"] as? String) ?? "")
                bindText(ins, 11, (detail["example_cn"] as? String) ?? "")
                bindText(ins, 12, jsonString(detail["collocations"] ?? []))
                bindText(ins, 13, jsonString(detail["derivatives"] ?? []))
                bindText(ins, 14, jsonString(detail["synonyms"] ?? []))
                bindText(ins, 15, "")
                sqlite3_bind_int(ins, 16, starred ? 1 : 0)
                sqlite3_bind_int64(ins, 17, Int64(nowSec))
                if sqlite3_step(ins) == SQLITE_DONE {
                    newId = Int(sqlite3_last_insert_rowid(db))
                }
            }
            sqlite3_finalize(ins)
            if newId > 0 { scheduleCloudPush() }
            return ["ok": newId > 0, "cid": newId, "existed": false]
        }
    }

    func deleteDeck(did: Int) -> Bool {
        return queue.sync {
            execLocked("DELETE FROM decks WHERE id = \(did)")
            var st = loadStateLocked()
            if (st["active_deck_id"] as? Int) == did {
                st["active_deck_id"] = firstDeckIdLocked()
                saveStateLocked(st)
            }
            scheduleCloudPush()
            return true
        }
    }

    func selectDeck(did: Int) {
        _ = updateState { st in
            st["active_deck_id"] = did
        }
        scheduleCloudPush()
    }

    func setPerDay(did: Int, perDay: Int) {
        queue.sync {
            let v = max(1, min(999, perDay))
            execLocked("UPDATE decks SET per_day = \(v) WHERE id = \(did)")
            scheduleCloudPush()
        }
    }

    // MARK: - Queries for Home, Profile, Vocab List, Dock Badge

    private func firstDeckIdLocked() -> Int {
        var stmt: OpaquePointer?
        var res = 0
        if sqlite3_prepare_v2(db, "SELECT id FROM decks ORDER BY id ASC LIMIT 1", -1, &stmt, nil) == SQLITE_OK {
            if sqlite3_step(stmt) == SQLITE_ROW { res = Int(sqlite3_column_int64(stmt, 0)) }
        }
        sqlite3_finalize(stmt)
        return res
    }

    private func activeDeckIdLocked() -> Int {
        let st = loadStateLocked()
        let saved = (st["active_deck_id"] as? Int) ?? 0
        if saved > 0 {
            var stmt: OpaquePointer?
            var ok = false
            if sqlite3_prepare_v2(db, "SELECT 1 FROM decks WHERE id = ?", -1, &stmt, nil) == SQLITE_OK {
                sqlite3_bind_int64(stmt, 1, Int64(saved))
                ok = sqlite3_step(stmt) == SQLITE_ROW
            }
            sqlite3_finalize(stmt)
            if ok { return saved }
        }
        return firstDeckIdLocked()
    }

    private func scalarIntLocked(_ sql: String) -> Int {
        var stmt: OpaquePointer?
        var res = 0
        if sqlite3_prepare_v2(db, sql, -1, &stmt, nil) == SQLITE_OK {
            if sqlite3_step(stmt) == SQLITE_ROW { res = Int(sqlite3_column_int64(stmt, 0)) }
        }
        sqlite3_finalize(stmt)
        return res
    }

    private func todayDayString() -> String {
        let df = DateFormatter()
        df.dateFormat = "yyyy-MM-dd"
        return df.string(from: Date())
    }

    private func startOfTodayTs() -> Int {
        return Int(Calendar.current.startOfDay(for: Date()).timeIntervalSince1970)
    }

    func getDeckSummary() -> [String: Any] {
        return queue.sync { getDeckSummaryLocked() }
    }

    private func getDeckSummaryLocked() -> [String: Any] {
        // List all installed decks
        var allDecks: [[String: Any]] = []
        var dstmt: OpaquePointer?
        if sqlite3_prepare_v2(db, "SELECT id, name, book_id, color, tag, per_day FROM decks ORDER BY id ASC", -1, &dstmt, nil) == SQLITE_OK {
            while sqlite3_step(dstmt) == SQLITE_ROW {
                let id = Int(sqlite3_column_int64(dstmt, 0))
                let total = scalarIntLocked("SELECT COUNT(*) FROM cards WHERE deck_id = \(id)")
                allDecks.append([
                    "did": id,
                    "name": colStr(dstmt, 1),
                    "book_id": colStr(dstmt, 2),
                    "color": colStr(dstmt, 3),
                    "tag": colStr(dstmt, 4),
                    "per_day": Int(sqlite3_column_int64(dstmt, 5)),
                    "total": total
                ])
            }
        }
        sqlite3_finalize(dstmt)

        let did = activeDeckIdLocked()
        if did == 0 {
            return [
                "did": 0, "has_deck": false, "name": "", "color": "#1d5a7a", "tag": "VOCAB",
                "new_count": 0, "due_review": 0, "next_review_eta_mins": 0,
                "total_cards": 0, "learned_cards": 0, "unseen_cards": 0,
                "mastered_cards": 0, "learning_cards": 0, "starred_cards": 0,
                "per_day": 25, "days_left": 0, "all_decks": allDecks
            ]
        }

        let curMeta = allDecks.first(where: { ($0["did"] as? Int) == did })
        let name = (curMeta?["name"] as? String) ?? "我的词书"
        let color = (curMeta?["color"] as? String) ?? "#1d5a7a"
        let tag = (curMeta?["tag"] as? String) ?? "VOCAB"
        let perDay = max(1, (curMeta?["per_day"] as? Int) ?? 25)

        let nowTs = Date().timeIntervalSince1970
        let todayStart = startOfTodayTs()

        let total = scalarIntLocked("SELECT COUNT(*) FROM cards WHERE deck_id = \(did)")
        let unseen = scalarIntLocked("SELECT COUNT(*) FROM cards WHERE deck_id = \(did) AND mastered = 0 AND state = 0")
        let learning = scalarIntLocked("SELECT COUNT(*) FROM cards WHERE deck_id = \(did) AND mastered = 0 AND state IN (1, 3)")
        let reviewDone = scalarIntLocked("SELECT COUNT(*) FROM cards WHERE deck_id = \(did) AND mastered = 0 AND state = 2")
        let mastered = scalarIntLocked("SELECT COUNT(*) FROM cards WHERE deck_id = \(did) AND mastered = 1")
        let starred = scalarIntLocked("SELECT COUNT(*) FROM cards WHERE deck_id = \(did) AND starred = 1")
        let learned = total - unseen

        // Count ONLY cards whose VERY FIRST study/review occurred today (never count due reviews of older cards against new quota!)
        let newToday = scalarIntLocked("""
            SELECT COUNT(*) FROM (
                SELECT card_id FROM revlog
                WHERE deck_id = \(did)
                GROUP BY card_id
                HAVING MIN(ts) >= \(todayStart)
            )
            """)
        let newQuota = max(0, perDay - newToday)
        let newCount = min(unseen, newQuota)
        let quotaReached = (unseen > 0 && newQuota == 0)

        // Due review = learning/review/relearning cards whose due_ts <= now + 1200s (20m collapse window)
        let dueCutoff = nowTs + 1200.0
        let dueReview = scalarIntLocked("SELECT COUNT(*) FROM cards WHERE deck_id = \(did) AND mastered = 0 AND state > 0 AND due_ts <= \(dueCutoff)")

        // Next intra-day review ETA if dueReview == 0
        var etaMins = 0
        if dueReview == 0 {
            var estmt: OpaquePointer?
            if sqlite3_prepare_v2(db, "SELECT MIN(due_ts) FROM cards WHERE deck_id = \(did) AND mastered = 0 AND state > 0 AND due_ts > \(dueCutoff)", -1, &estmt, nil) == SQLITE_OK {
                if sqlite3_step(estmt) == SQLITE_ROW && sqlite3_column_type(estmt, 0) != SQLITE_NULL {
                    let nextTs = sqlite3_column_double(estmt, 0)
                    let diff = nextTs - nowTs
                    if diff > 0 && diff < 86400 {
                        etaMins = max(1, Int(ceil(diff / 60.0)))
                    }
                }
            }
            sqlite3_finalize(estmt)
        }

        let daysLeft = unseen > 0 ? Int(ceil(Double(unseen) / Double(perDay))) : 0

        return [
            "did": did,
            "has_deck": true,
            "name": name,
            "color": color,
            "tag": tag,
            "new_count": newCount,
            "quota_reached": quotaReached,
            "due_review": dueReview,
            "next_review_eta_mins": etaMins,
            "total_cards": total,
            "learned_cards": learned,
            "unseen_cards": unseen,
            "mastered_cards": mastered,
            "learning_cards": learning + reviewDone,
            "starred_cards": starred,
            "per_day": perDay,
            "days_left": daysLeft,
            "all_decks": allDecks
        ]
    }

    func getUnfinishedBadgeCount() -> Int {
        let sum = getDeckSummary()
        return ((sum["new_count"] as? Int) ?? 0) + ((sum["due_review"] as? Int) ?? 0)
    }

    // MARK: - Real Study Duration Tracking + Check-ins + Stats

    func addStudySeconds(_ secs: Int) {
        guard secs > 0 else { return }
        let clamped = min(secs, 600)
        let day = todayDayString()
        queue.sync {
            var stmt: OpaquePointer?
            let sql = "INSERT INTO study_time(day, seconds) VALUES(?, ?) ON CONFLICT(day) DO UPDATE SET seconds = seconds + excluded.seconds"
            if sqlite3_prepare_v2(db, sql, -1, &stmt, nil) == SQLITE_OK {
                bindText(stmt, 1, day)
                sqlite3_bind_int64(stmt, 2, Int64(clamped))
                sqlite3_step(stmt)
            }
            sqlite3_finalize(stmt)
            scheduleCloudPush()
        }
    }

    func recordCheckinToday() -> [String: Any] {
        return queue.sync {
            var st = loadStateLocked()
            var list = (st["checkins"] as? [String]) ?? []
            let today = todayDayString()
            if !list.contains(today) {
                list.append(today)
                list.sort()
                st["checkins"] = list
                saveStateLocked(st)
                scheduleCloudPush()
            }
            return getStudyStatsLocked(st)
        }
    }

    func getStudyStats() -> [String: Any] {
        return queue.sync {
            let st = loadStateLocked()
            return getStudyStatsLocked(st)
        }
    }

    private func getStudyStatsLocked(_ st: [String: Any]) -> [String: Any] {
        let todayStart = startOfTodayTs()
        let todayDay = todayDayString()

        let todayWords = scalarIntLocked("SELECT COUNT(DISTINCT card_id) FROM revlog WHERE ts >= \(todayStart)")
        let totalWords = scalarIntLocked("SELECT COUNT(DISTINCT card_id) FROM revlog")

        var todaySecs = 0
        var totalSecs = 0
        var tstmt: OpaquePointer?
        if sqlite3_prepare_v2(db, "SELECT day, seconds FROM study_time", -1, &tstmt, nil) == SQLITE_OK {
            while sqlite3_step(tstmt) == SQLITE_ROW {
                let d = colStr(tstmt, 0)
                let s = Int(sqlite3_column_int64(tstmt, 1))
                totalSecs += s
                if d == todayDay { todaySecs = s }
            }
        }
        sqlite3_finalize(tstmt)

        // Show at least 1 min once user has studied >= 30s so progress feels responsive!
        let todayMins = todaySecs >= 30 ? max(1, Int(round(Double(todaySecs) / 60.0))) : 0
        let totalMins = totalSecs >= 30 ? max(1, Int(round(Double(totalSecs) / 60.0))) : 0

        let checkins = Set((st["checkins"] as? [String]) ?? [])
        let checkedToday = checkins.contains(todayDay)

        let cal = Calendar.current
        let df = DateFormatter()
        df.dateFormat = "yyyy-MM-dd"
        let nowDate = Date()

        // Streak
        var streak = 0
        var cursor = checkedToday ? nowDate : (cal.date(byAdding: .day, value: -1, to: nowDate) ?? nowDate)
        while checkins.contains(df.string(from: cursor)) {
            streak += 1
            guard let prev = cal.date(byAdding: .day, value: -1, to: cursor) else { break }
            cursor = prev
        }

        // Current week MON..SUN
        let weekday = cal.component(.weekday, from: nowDate) // 1=Sun, 2=Mon..7=Sat
        let daysSinceMon = (weekday + 5) % 7
        let monday = cal.date(byAdding: .day, value: -daysSinceMon, to: cal.startOfDay(for: nowDate)) ?? nowDate
        let labels = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]
        var weekDays: [[String: Any]] = []
        for i in 0..<7 {
            let d = cal.date(byAdding: .day, value: i, to: monday) ?? monday
            let ds = df.string(from: d)
            weekDays.append([
                "label": labels[i],
                "day": cal.component(.day, from: d),
                "date": ds,
                "checked": checkins.contains(ds),
                "is_today": ds == todayDay
            ])
        }

        return [
            "today_words": todayWords,
            "total_words": totalWords,
            "today_mins": todayMins,
            "total_mins": totalMins,
            "today_secs": todaySecs,
            "total_secs": totalSecs,
            "checked_in_today": checkedToday,
            "streak": streak,
            "week_days": weekDays
        ]
    }

    // MARK: - Vocab List (Date-Grouped 生词本 / 单词本!)

    func getVocabList(deckId: Int? = nil, starredOnly: Bool = false) -> [[String: Any]] {
        return queue.sync {
            let did = deckId ?? activeDeckIdLocked()
            guard did > 0 else { return [] }
            let st = loadStateLocked()
            let accent = (st["accent"] as? String) ?? "us"

            var sql = """
            SELECT id, word, speak, uk_ipa, us_ipa, pos, meaning, example_en, example_cn,
                   collocations_json, note, starred, mastered, state, added_at, last_review_ts
            FROM cards WHERE deck_id = ?
            """
            if starredOnly { sql += " AND starred = 1" }
            sql += " ORDER BY added_at DESC, id ASC LIMIT 2500"

            var out: [[String: Any]] = []
            var stmt: OpaquePointer?
            if sqlite3_prepare_v2(db, sql, -1, &stmt, nil) == SQLITE_OK {
                sqlite3_bind_int64(stmt, 1, Int64(did))
                while sqlite3_step(stmt) == SQLITE_ROW {
                    let cid = Int(sqlite3_column_int64(stmt, 0))
                    let w = colStr(stmt, 1)
                    let sp = colStr(stmt, 2)
                    let uk = colStr(stmt, 3)
                    let us = colStr(stmt, 4)
                    let ipa = (accent == "us") ? (us.isEmpty ? uk : us) : (uk.isEmpty ? us : uk)
                    let pos = colStr(stmt, 5)
                    let meaning = colStr(stmt, 6)
                    let ee = colStr(stmt, 7)
                    let ec = colStr(stmt, 8)
                    let cols = parseJSONArray(colStr(stmt, 9))
                    let note = colStr(stmt, 10)
                    let starred = sqlite3_column_int(stmt, 11) != 0
                    let mastered = sqlite3_column_int(stmt, 12) != 0
                    let state = Int(sqlite3_column_int(stmt, 13))
                    let addedAt = Int(sqlite3_column_int64(stmt, 14))
                    let lastRev = Int(sqlite3_column_double(stmt, 15))

                    let status: String
                    if mastered { status = "mastered" }
                    else if state == 0 { status = "new" }
                    else if state == 2 { status = "review_done" }
                    else { status = "learning" }

                    out.append([
                        "cid": cid,
                        "nid": cid,
                        "word": w,
                        "speak": sp.isEmpty ? w : sp,
                        "ipa": ipa,
                        "pos": pos,
                        "meaning": meaning,
                        "example_en": ee,
                        "example_cn": ec,
                        "collocations": cols,
                        "note": note,
                        "starred": starred,
                        "mastered": mastered,
                        "status": status,
                        "added_at": lastRev > 0 ? lastRev : addedAt
                    ])
                }
            }
            sqlite3_finalize(stmt)
            return out
        }
    }

    // MARK: - Study Round Engine

    func fetchRoundPayload(mode: String, customCids: [Int]? = nil) -> [String: Any] {
        return queue.sync {
            let st = loadStateLocked()
            let accent = (st["accent"] as? String) ?? "us"
            let roundSize = (st["round_size"] as? Int) ?? 15
            let summary = getDeckSummaryLocked()
            let did = (summary["did"] as? Int) ?? 0
            if did == 0 && (customCids == nil || customCids!.isEmpty) {
                return ["ok": false, "reason": "no_deck", "message": "请先在「词书库」选择一本词书，或导入自己的词表"]
            }

            let stats = getStudyStatsLocked(st)
            let prefsDict: [String: Any] = [
                "round_size": roundSize,
                "post_review_spelling": (st["post_review_spelling"] as? Bool) ?? true,
                "spelling_skip_count": (st["spelling_skip_count"] as? Int) ?? 0,
                "spelling_nudge_shown": (st["spelling_nudge_shown"] as? Bool) ?? false,
                "learn_dots_tip_dismissed": (st["learn_dots_tip_dismissed"] as? Bool) ?? false,
                "accent": accent,
                "auto_audio": (st["auto_audio"] as? Bool) ?? true,
                "auto_example_audio": (st["auto_example_audio"] as? Bool) ?? true
            ]

            // Distractors from active deck
            let distractors = fetchDistractorsLocked(did: did)

            // Resume persisted in-progress round (unless launching a custom subset from 单词本!)
            if customCids == nil,
               let activeRounds = st["active_rounds"] as? [String: Any],
               let saved = activeRounds["\(did):\(mode)"] as? [String: Any],
               let qArr = saved["queue"] as? [[String: Any]], !qArr.isEmpty {
                var resumedQueue: [[String: Any]] = []
                for entry in qArr {
                    guard let cid = entry["cid"] as? Int,
                          let cp = cardPayloadLocked(cid: cid, accent: accent) else { continue }
                    resumedQueue.append([
                        "card": cp,
                        "streak": (entry["streak"] as? Int) ?? 0,
                        "reviewStage": (entry["reviewStage"] as? String) ?? "initial",
                        "hadMistake": (entry["hadMistake"] as? Bool) ?? false,
                        "hadFuzzy": (entry["hadFuzzy"] as? Bool) ?? false,
                        "pendingCommit": false,
                        "finalEase": (entry["finalEase"] as? Int) ?? 3,
                        "nextLabel": (entry["nextLabel"] as? String) ?? ""
                    ])
                }
                if !resumedQueue.isEmpty {
                    var resumedCompleted: [[String: Any]] = []
                    for entry in (saved["completed"] as? [[String: Any]] ?? []) {
                        guard let cid = entry["cid"] as? Int,
                              let cp = cardPayloadLocked(cid: cid, accent: accent) else { continue }
                        resumedCompleted.append([
                            "card": cp,
                            "streak": (entry["streak"] as? Int) ?? 3,
                            "reviewStage": (entry["reviewStage"] as? String) ?? "done",
                            "hadMistake": (entry["hadMistake"] as? Bool) ?? false,
                            "hadFuzzy": (entry["hadFuzzy"] as? Bool) ?? false,
                            "pendingCommit": false,
                            "finalEase": (entry["finalEase"] as? Int) ?? 3,
                            "nextLabel": (entry["nextLabel"] as? String) ?? ""
                        ])
                    }
                    precacheCards(resumedQueue.compactMap { $0["card"] as? [String: Any] }, accent: accent)
                    let doneCnt = resumedCompleted.count
                    return [
                        "ok": true, "resumed": true, "did": did, "mode": mode,
                        "deck_name": summary["name"] ?? "", "round_size": roundSize,
                        "cards": [], "resumed_queue": resumedQueue, "resumed_completed": resumedCompleted,
                        "done_count": doneCnt, "total_count": doneCnt + resumedQueue.count,
                        "distractors": distractors,
                        "today_words": stats["today_words"] ?? 0,
                        "new_count": summary["new_count"] ?? 0,
                        "due_review": summary["due_review"] ?? 0,
                        "prefs": prefsDict
                    ]
                }
            }

            var cids: [Int] = []
            var quotaReachedForLearn = false
            if let custom = customCids, !custom.isEmpty {
                cids = Array(custom.prefix(roundSize))
            } else if mode == "learn" {
                let unseenAvail = (summary["unseen_cards"] as? Int) ?? 0
                let newAvail = (summary["new_count"] as? Int) ?? 0
                // Even if today's custom daily target is already completed, tapping Learn allows continuing with remaining unseen words!
                quotaReachedForLearn = (summary["quota_reached"] as? Bool) ?? false
                let targetCount = newAvail > 0 ? min(roundSize, newAvail) : min(roundSize, unseenAvail)
                if targetCount > 0 {
                    cids = queryCidsLocked("SELECT id FROM cards WHERE deck_id = \(did) AND mastered = 0 AND state = 0 ORDER BY id ASC LIMIT \(targetCount)")
                }
            } else {
                let dueCutoff = Date().timeIntervalSince1970 + 1200.0
                cids = queryCidsLocked("SELECT id FROM cards WHERE deck_id = \(did) AND mastered = 0 AND state > 0 AND due_ts <= \(dueCutoff) ORDER BY due_ts ASC, id ASC LIMIT \(roundSize)")
            }

            if cids.isEmpty {
                if mode == "learn" {
                    return ["ok": false, "reason": "no_new", "message": "本词书所有新词已全部学完！可在「词书库」切换或导入新词书"]
                }
                let eta = (summary["next_review_eta_mins"] as? Int) ?? 0
                if eta > 0 {
                    let h = eta / 60, m = eta % 60
                    let t = h > 0 ? "\(h) 小时 \(m) 分钟" : "\(m) 分钟"
                    return ["ok": false, "reason": "waiting_intraday", "message": "当前暂无到期复习词，今天刚学的词将在约 \(t) 后到达最佳遗忘曲线复习点"]
                }
                return ["ok": false, "reason": "no_review", "message": "今日暂无待复习词，先点左侧 Learn 学一轮新词吧"]
            }

            let cards = cids.compactMap { cardPayloadLocked(cid: $0, accent: accent) }
            precacheCards(cards, accent: accent)
            return [
                "ok": true, "resumed": false, "did": did, "mode": mode,
                "deck_name": summary["name"] ?? "", "round_size": roundSize,
                "quota_reached": quotaReachedForLearn,
                "cards": cards, "distractors": distractors,
                "today_words": stats["today_words"] ?? 0,
                "new_count": summary["new_count"] ?? 0,
                "due_review": summary["due_review"] ?? 0,
                "prefs": prefsDict
            ]
        }
    }

    private func precacheCards(_ cards: [[String: Any]], accent: String) {
        let pairs: [(String, String)] = cards.compactMap { c in
            let w = (c["speak"] as? String) ?? (c["word"] as? String) ?? ""
            let ex = (c["example_en"] as? String) ?? ""
            let missingW = ((c["word_audio_url"] as? String) ?? "").isEmpty
            let missingEx = !ex.isEmpty && ((c["ex_audio_url"] as? String) ?? "").isEmpty
            if missingW || missingEx { return (w, ex) }
            return nil
        }
        if !pairs.isEmpty {
            AudioEngine.shared.precacheAsync(pairs, accent: accent)
        }
    }

    private func queryCidsLocked(_ sql: String) -> [Int] {
        var out: [Int] = []
        var stmt: OpaquePointer?
        if sqlite3_prepare_v2(db, sql, -1, &stmt, nil) == SQLITE_OK {
            while sqlite3_step(stmt) == SQLITE_ROW {
                out.append(Int(sqlite3_column_int64(stmt, 0)))
            }
        }
        sqlite3_finalize(stmt)
        return out
    }

    private func fetchDistractorsLocked(did: Int) -> [[String: String]] {
        var out: [[String: String]] = []
        var stmt: OpaquePointer?
        if sqlite3_prepare_v2(db, "SELECT word, pos, meaning FROM cards WHERE deck_id = \(did) AND meaning != '' ORDER BY RANDOM() LIMIT 80", -1, &stmt, nil) == SQLITE_OK {
            while sqlite3_step(stmt) == SQLITE_ROW {
                out.append([
                    "word": colStr(stmt, 0),
                    "pos": colStr(stmt, 1),
                    "meaning": colStr(stmt, 2)
                ])
            }
        }
        sqlite3_finalize(stmt)
        return out
    }

    private func cardPayloadLocked(cid: Int, accent: String) -> [String: Any]? {
        let sql = """
        SELECT id, word, speak, syllables, uk_ipa, us_ipa, pos, meaning, defs_json,
               example_en, example_cn, collocations_json, derivatives_json, synonyms_json, note, starred
        FROM cards WHERE id = ?
        """
        var stmt: OpaquePointer?
        defer { sqlite3_finalize(stmt) }
        guard sqlite3_prepare_v2(db, sql, -1, &stmt, nil) == SQLITE_OK else { return nil }
        sqlite3_bind_int64(stmt, 1, Int64(cid))
        guard sqlite3_step(stmt) == SQLITE_ROW else { return nil }

        let w = colStr(stmt, 1)
        let sp = colStr(stmt, 2).isEmpty ? w : colStr(stmt, 2)
        let rawSyl = colStr(stmt, 3)
        let syl = rawSyl.isEmpty ? Self.autoSyllabify(w) : rawSyl
        let uk = colStr(stmt, 4)
        let us = colStr(stmt, 5)
        let ipa = (accent == "us") ? (us.isEmpty ? uk : us) : (uk.isEmpty ? us : uk)
        let pos = colStr(stmt, 6)
        let meaning = colStr(stmt, 7)
        let rawDefs = parseJSONArray(colStr(stmt, 8)) as? [String] ?? []
        var defsObjs: [[String: String]] = []
        for line in rawDefs {
            let trimmed = line.trimmingCharacters(in: .whitespacesAndNewlines)
            if trimmed.isEmpty { continue }
            let parts = Self.splitPos(trimmed)
            defsObjs.append(["pos": parts.0, "text": parts.1])
        }
        if defsObjs.isEmpty && !meaning.isEmpty {
            defsObjs.append(["pos": pos, "text": meaning])
        }
        let ee = colStr(stmt, 9)
        let ec = colStr(stmt, 10)
        let cols = parseJSONArray(colStr(stmt, 11))
        let derivs = parseJSONArray(colStr(stmt, 12))
        let syns = parseJSONArray(colStr(stmt, 13))
        let note = colStr(stmt, 14)
        let starred = sqlite3_column_int(stmt, 15) != 0

        return [
            "cid": cid,
            "nid": cid,
            "word": w,
            "syllables": syl,
            "ipa": ipa,
            "pos": pos,
            "meaning": meaning,
            "defs": defsObjs,
            "note": note,
            "speak": sp,
            "word_audio_url": AudioEngine.shared.cacheSchemeURLIfExists(for: sp, accent: accent),
            "example_en": ee,
            "ex_audio_url": AudioEngine.shared.cacheSchemeURLIfExists(for: ee, accent: accent),
            "example_cn": ec,
            "collocations": cols,
            "derivatives": derivs,
            "synonyms": syns,
            "starred": starred
        ]
    }

    func commitRoundCard(cid: Int, ease: Int, durationMs: Int) -> [String: Any] {
        return queue.sync {
            var stmt: OpaquePointer?
            guard sqlite3_prepare_v2(db, "SELECT deck_id, state, stability, difficulty, reps, lapses, due_ts, last_review_ts FROM cards WHERE id = ?", -1, &stmt, nil) == SQLITE_OK else {
                return ["ok": false]
            }
            sqlite3_bind_int64(stmt, 1, Int64(cid))
            guard sqlite3_step(stmt) == SQLITE_ROW else {
                sqlite3_finalize(stmt)
                return ["ok": false]
            }
            let did = Int(sqlite3_column_int64(stmt, 0))
            let cur = FSRSCard(
                state: Int(sqlite3_column_int(stmt, 1)),
                stability: sqlite3_column_double(stmt, 2),
                difficulty: sqlite3_column_double(stmt, 3),
                reps: Int(sqlite3_column_int(stmt, 4)),
                lapses: Int(sqlite3_column_int(stmt, 5)),
                dueTs: sqlite3_column_double(stmt, 6),
                lastReviewTs: sqlite3_column_double(stmt, 7)
            )
            sqlite3_finalize(stmt)

            let now = Date().timeIntervalSince1970
            let res = FSRS.schedule(cur, rating: ease, now: now)

            var up: OpaquePointer?
            if sqlite3_prepare_v2(db, "UPDATE cards SET state=?, stability=?, difficulty=?, reps=?, lapses=?, due_ts=?, last_review_ts=? WHERE id=?", -1, &up, nil) == SQLITE_OK {
                sqlite3_bind_int(up, 1, Int32(res.card.state))
                sqlite3_bind_double(up, 2, res.card.stability)
                sqlite3_bind_double(up, 3, res.card.difficulty)
                sqlite3_bind_int(up, 4, Int32(res.card.reps))
                sqlite3_bind_int(up, 5, Int32(res.card.lapses))
                sqlite3_bind_double(up, 6, res.card.dueTs)
                sqlite3_bind_double(up, 7, res.card.lastReviewTs)
                sqlite3_bind_int64(up, 8, Int64(cid))
                sqlite3_step(up)
            }
            sqlite3_finalize(up)

            var rlog: OpaquePointer?
            if sqlite3_prepare_v2(db, "INSERT INTO revlog(card_id, deck_id, ease, duration_ms, ts) VALUES(?,?,?,?,?)", -1, &rlog, nil) == SQLITE_OK {
                sqlite3_bind_int64(rlog, 1, Int64(cid))
                sqlite3_bind_int64(rlog, 2, Int64(did))
                sqlite3_bind_int(rlog, 3, Int32(ease))
                sqlite3_bind_int(rlog, 4, Int32(min(60000, max(0, durationMs))))
                sqlite3_bind_int64(rlog, 5, Int64(now))
                sqlite3_step(rlog)
            }
            sqlite3_finalize(rlog)

            let summary = getDeckSummaryLocked()
            let stats = getStudyStatsLocked(loadStateLocked())
            scheduleCloudPush()
            return [
                "ok": true,
                "cid": cid,
                "next_label": res.nextLabel,
                "new_count": summary["new_count"] ?? 0,
                "due_review": summary["due_review"] ?? 0,
                "next_review_eta_mins": summary["next_review_eta_mins"] ?? 0,
                "today_words": stats["today_words"] ?? 0,
                "today_mins": stats["today_mins"] ?? 0,
                "total_mins": stats["total_mins"] ?? 0
            ]
        }
    }

    func masterCard(cid: Int) -> [String: Any] {
        return queue.sync {
            execLocked("UPDATE cards SET mastered = 1, last_review_ts = \(Date().timeIntervalSince1970) WHERE id = \(cid)")
            let summary = getDeckSummaryLocked()
            let stats = getStudyStatsLocked(loadStateLocked())
            scheduleCloudPush()
            return [
                "ok": true,
                "cid": cid,
                "new_count": summary["new_count"] ?? 0,
                "due_review": summary["due_review"] ?? 0,
                "next_review_eta_mins": summary["next_review_eta_mins"] ?? 0,
                "today_words": stats["today_words"] ?? 0
            ]
        }
    }

    func toggleMasterCard(cid: Int) -> Bool {
        return queue.sync {
            let cur = scalarIntLocked("SELECT mastered FROM cards WHERE id = \(cid)")
            let next = (cur == 0) ? 1 : 0
            execLocked("UPDATE cards SET mastered = \(next), last_review_ts = \(Date().timeIntervalSince1970) WHERE id = \(cid)")
            scheduleCloudPush()
            return next == 1
        }
    }

    func fetchCardsByIds(_ cids: [Int]) -> [[String: Any]] {
        return queue.sync {
            let st = loadStateLocked()
            let accent = (st["accent"] as? String) ?? "us"
            let cards = cids.prefix(30).compactMap { cardPayloadLocked(cid: $0, accent: accent) }
            precacheCards(cards, accent: accent)
            return cards
        }
    }

    func getFullAppPayload() -> [String: Any] {
        let catalog = loadWordbookCatalog()
        return queue.sync {
            var st = loadStateLocked()
            let wpCatalog = loadWallpaperCatalog()
            let savedWpId = (st["wallpaper"] as? String) ?? "cur_pastel_sky"
            if !wpCatalog.contains(where: { $0["id"] == savedWpId }), let firstId = wpCatalog.first?["id"] {
                st["wallpaper"] = firstId
            }
            let wpInfo = getDisplayedWallpapers(state: &st)
            saveStateLocked(st)
            let deck = getDeckSummaryLocked()
            let stats = getStudyStatsLocked(st)
            let curWpId = (st["wallpaper"] as? String) ?? "cur_pastel_sky"
            let curWp = wpCatalog.first(where: { $0["id"] == curWpId }) ?? wpCatalog.first ?? ["id": "cur_pastel_sky", "file": "cur_pastel_sky.jpg", "tone": "light", "title": "Pastel Sky", "subtitle": ""]
            let dayOfYear = Calendar.current.ordinality(of: .day, in: .year, for: Date()) ?? 1
            let dw = dailyWords[(dayOfYear - 1) % dailyWords.count]

            let did = (deck["did"] as? Int) ?? 0
            var vocab: [[String: Any]] = []
            if did > 0 {
                let accent = (st["accent"] as? String) ?? "us"
                let sql = """
                SELECT id, word, speak, uk_ipa, us_ipa, pos, meaning, example_en, example_cn,
                       collocations_json, note, starred, mastered, state, added_at, last_review_ts
                FROM cards WHERE deck_id = ?
                ORDER BY COALESCE(NULLIF(last_review_ts, 0), added_at) DESC, id ASC LIMIT 2500
                """
                var stmt: OpaquePointer?
                if sqlite3_prepare_v2(db, sql, -1, &stmt, nil) == SQLITE_OK {
                    sqlite3_bind_int64(stmt, 1, Int64(did))
                    while sqlite3_step(stmt) == SQLITE_ROW {
                        let cid = Int(sqlite3_column_int64(stmt, 0))
                        let w = colStr(stmt, 1)
                        let sp = colStr(stmt, 2)
                        let uk = colStr(stmt, 3)
                        let us = colStr(stmt, 4)
                        let ipa = (accent == "us") ? (us.isEmpty ? uk : us) : (uk.isEmpty ? us : uk)
                        let pos = colStr(stmt, 5)
                        let meaning = colStr(stmt, 6)
                        let ee = colStr(stmt, 7)
                        let ec = colStr(stmt, 8)
                        let cols = parseJSONArray(colStr(stmt, 9))
                        let note = colStr(stmt, 10)
                        let starred = sqlite3_column_int(stmt, 11) != 0
                        let mastered = sqlite3_column_int(stmt, 12) != 0
                        let state = Int(sqlite3_column_int(stmt, 13))
                        let addedAt = Int(sqlite3_column_int64(stmt, 14))
                        let lastRev = Int(sqlite3_column_double(stmt, 15))
                        let status: String
                        if mastered { status = "mastered" }
                        else if state == 0 { status = "new" }
                        else if state == 2 { status = "review_done" }
                        else { status = "learning" }
                        vocab.append([
                            "cid": cid, "nid": cid, "word": w, "speak": sp.isEmpty ? w : sp,
                            "ipa": ipa, "pos": pos, "meaning": meaning,
                            "example_en": ee, "example_cn": ec, "collocations": cols,
                            "note": note, "starred": starred, "mastered": mastered,
                            "status": status, "added_at": lastRev > 0 ? lastRev : addedAt
                        ])
                    }
                }
                sqlite3_finalize(stmt)
            }

            let curFile = curWp["file"] ?? "cur_pastel_sky.jpg"
            let appVer = (Bundle.main.infoDictionary?["CFBundleShortVersionString"] as? String) ?? "1.2.5"
            let appBuild = (Bundle.main.infoDictionary?["CFBundleVersion"] as? String) ?? "112"
            return [
                "app_version": appVer,
                "app_build": appBuild,
                "deck": deck,
                "stats": stats,
                "state": st,
                "current_wallpaper": [
                    "id": curWp["id"] ?? "cur_pastel_sky",
                    "url": "lumina://app/wallpapers/\(curFile)",
                    "blur_url": "lumina://app/blur/\(curFile)",
                    "is_light": WallpaperBlurCache.shared.isLight(forFilename: curFile),
                    "title": curWp["title"] ?? "",
                    "subtitle": curWp["subtitle"] ?? ""
                ],
                "displayed_wallpapers": wpInfo.list,
                "wp_cooldown": wpInfo.cooldownRem,
                "wp_pool_size": wpInfo.poolSize,
                "daily_word": ["word": dw.0, "cn": dw.1],
                "catalog": catalog,
                "vocab": vocab,
                "sync": getSyncStatus()
            ]
        }
    }

    func toggleStar(cid: Int) -> Bool {
        return queue.sync {
            let cur = scalarIntLocked("SELECT starred FROM cards WHERE id = \(cid)")
            let next = (cur == 0) ? 1 : 0
            execLocked("UPDATE cards SET starred = \(next) WHERE id = \(cid)")
            scheduleCloudPush()
            return next == 1
        }
    }

    func saveNote(cid: Int, note: String) {
        queue.sync {
            var stmt: OpaquePointer?
            if sqlite3_prepare_v2(db, "UPDATE cards SET note = ? WHERE id = ?", -1, &stmt, nil) == SQLITE_OK {
                bindText(stmt, 1, note)
                sqlite3_bind_int64(stmt, 2, Int64(cid))
                sqlite3_step(stmt)
            }
            sqlite3_finalize(stmt)
            scheduleCloudPush()
        }
    }

    func saveActiveRound(did: Int, mode: String, data: [String: Any]?) {
        _ = updateState { st in
            var rounds = (st["active_rounds"] as? [String: Any]) ?? [:]
            let key = "\(did):\(mode)"
            if let d = data { rounds[key] = d } else { rounds.removeValue(forKey: key) }
            st["active_rounds"] = rounds
        }
    }

    // MARK: - Local Backup Export / Import (Replaces AnkiWeb Cloud Sync)

    func exportBackupData() -> Data? {
        return queue.sync {
            execLocked("PRAGMA wal_checkpoint(TRUNCATE);")
            return try? Data(contentsOf: dbURL)
        }
    }

    func importBackupFile(from srcURL: URL) -> Bool {
        return queue.sync {
            guard let data = try? Data(contentsOf: srcURL),
                  data.prefix(15) == Data("SQLite format 3".utf8) else {
                return false
            }
            if db != nil {
                sqlite3_close(db)
                db = nil
            }
            try? FileManager.default.removeItem(at: appSupportDir.appendingPathComponent("lumina.sqlite-wal"))
            try? FileManager.default.removeItem(at: appSupportDir.appendingPathComponent("lumina.sqlite-shm"))
            do {
                try data.write(to: dbURL, options: .atomic)
                openAndMigrate()
                return true
            } catch {
                openAndMigrate()
                return false
            }
        }
    }

    // MARK: - Cloud Folder Auto-Sync & Conflict-Free 2-Way SQLite Merge (iCloud Drive / Google Drive / Any Cloud Folder)

    var deviceId: String {
        if let existing = defaults.string(forKey: "lumina_device_id"), !existing.isEmpty {
            return existing
        }
        let id = UUID().uuidString
        defaults.set(id, forKey: "lumina_device_id")
        return id
    }

    var deviceName: String {
        return Host.current().localizedName ?? "Mac"
    }

    func detectDefaultSyncDir() -> (dir: String, provider: String)? {
        let home = FileManager.default.homeDirectoryForCurrentUser
        let icloudDocs = home.appendingPathComponent("Library/Mobile Documents/com~apple~CloudDocs", isDirectory: true)
        var isDir: ObjCBool = false
        if FileManager.default.fileExists(atPath: icloudDocs.path, isDirectory: &isDir), isDir.boolValue {
            return (icloudDocs.appendingPathComponent("Lumina", isDirectory: true).path, "iCloud Drive")
        }
        let cloudStorage = home.appendingPathComponent("Library/CloudStorage", isDirectory: true)
        if let entries = try? FileManager.default.contentsOfDirectory(atPath: cloudStorage.path) {
            if let gd = entries.first(where: { $0.hasPrefix("GoogleDrive-") }) {
                let gdRoot = cloudStorage.appendingPathComponent(gd, isDirectory: true)
                for candidate in ["My Drive", "我的云端硬盘"] {
                    let sub = gdRoot.appendingPathComponent(candidate, isDirectory: true)
                    if FileManager.default.fileExists(atPath: sub.path, isDirectory: &isDir), isDir.boolValue {
                        return (sub.appendingPathComponent("Lumina", isDirectory: true).path, "Google Drive")
                    }
                }
                return (gdRoot.appendingPathComponent("Lumina", isDirectory: true).path, "Google Drive")
            }
            if let od = entries.first(where: { $0.hasPrefix("OneDrive") }) {
                return (cloudStorage.appendingPathComponent(od).appendingPathComponent("Lumina").path, "OneDrive")
            }
        }
        let dropbox = home.appendingPathComponent("Dropbox", isDirectory: true)
        if FileManager.default.fileExists(atPath: dropbox.path, isDirectory: &isDir), isDir.boolValue {
            return (dropbox.appendingPathComponent("Lumina", isDirectory: true).path, "Dropbox")
        }
        return nil
    }

    func detectProviderName(for path: String) -> String {
        if path.isEmpty { return "未设置" }
        if path.contains("com~apple~CloudDocs") || path.contains("Mobile Documents") { return "iCloud Drive" }
        if path.contains("GoogleDrive") { return "Google Drive" }
        if path.contains("OneDrive") { return "OneDrive" }
        if path.contains("Dropbox") { return "Dropbox" }
        return "自定义同步目录"
    }

    private func displaySyncPath(_ path: String) -> String {
        guard !path.isEmpty else { return "" }
        let prov = detectProviderName(for: path)
        let last = URL(fileURLWithPath: path).lastPathComponent
        if prov == "iCloud Drive" { return "iCloud Drive/\(last)" }
        if prov == "Google Drive" { return "Google Drive/\(last)" }
        let home = FileManager.default.homeDirectoryForCurrentUser.path
        return path.hasPrefix(home) ? "~" + String(path.dropFirst(home.count)) : path
    }

    func getSyncStatus() -> [String: Any] {
        let dir = defaults.string(forKey: "lumina_sync_dir") ?? ""
        let enabled = !dir.isEmpty && (defaults.object(forKey: "lumina_sync_enabled") as? Bool ?? true)
        let lastTs = defaults.double(forKey: "lumina_last_sync_ts")
        return [
            "enabled": enabled,
            "dir": dir,
            "display_dir": displaySyncPath(dir),
            "provider": detectProviderName(for: dir),
            "last_sync_ts": lastTs,
            "device_name": deviceName
        ]
    }

    func setSyncDir(_ path: String) {
        let clean = path.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !clean.isEmpty else { return }
        defaults.set(clean, forKey: "lumina_sync_dir")
        defaults.set(true, forKey: "lumina_sync_enabled")
        defaults.set(0.0, forKey: "lumina_last_pulled_ts")
    }

    func setSyncEnabled(_ enabled: Bool) {
        defaults.set(enabled, forKey: "lumina_sync_enabled")
    }

    func scheduleCloudPush() {
        let dir = defaults.string(forKey: "lumina_sync_dir") ?? ""
        let enabled = !dir.isEmpty && (defaults.object(forKey: "lumina_sync_enabled") as? Bool ?? true)
        guard enabled else { return }
        syncQueue.async { [weak self] in
            guard let self = self else { return }
            self.pushWorkItem?.cancel()
            let item = DispatchWorkItem { [weak self] in
                guard let self = self else { return }
                self.pushWorkItem = nil
                _ = self.pushToCloudSyncLocked()
            }
            self.pushWorkItem = item
            self.syncQueue.asyncAfter(deadline: .now() + 2.5, execute: item)
        }
    }

    @discardableResult
    func pushToCloudSync(immediate: Bool = false) -> Bool {
        if !immediate {
            scheduleCloudPush()
            return true
        }
        return syncQueue.sync {
            pushWorkItem?.cancel()
            pushWorkItem = nil
            return pushToCloudSyncLocked()
        }
    }

    private func pushToCloudSyncLocked() -> Bool {
        let dir = defaults.string(forKey: "lumina_sync_dir") ?? ""
        let enabled = !dir.isEmpty && (defaults.object(forKey: "lumina_sync_enabled") as? Bool ?? true)
        guard enabled else { return false }

        let syncDirURL = URL(fileURLWithPath: dir, isDirectory: true)
        do {
            try FileManager.default.createDirectory(at: syncDirURL, withIntermediateDirectories: true)
        } catch {
            return false
        }

        let tmpSnap = URL(fileURLWithPath: NSTemporaryDirectory()).appendingPathComponent("lumina-push-\(UUID().uuidString).sqlite")
        defer { try? FileManager.default.removeItem(at: tmpSnap) }

        var snapOk = false
        queue.sync {
            guard let srcDB = db else { return }
            var destDB: OpaquePointer?
            if sqlite3_open(tmpSnap.path, &destDB) == SQLITE_OK, let dest = destDB {
                if let backup = sqlite3_backup_init(dest, "main", srcDB, "main") {
                    sqlite3_backup_step(backup, -1)
                    let rc = sqlite3_backup_finish(backup)
                    if rc == SQLITE_OK {
                        // Convert cloud snapshot to pure single-file rollback mode so read-only / cloud opens never need -wal/-shm
                        sqlite3_exec(dest, "PRAGMA journal_mode=DELETE;", nil, nil, nil)
                        snapOk = true
                    }
                }
            }
            if let dest = destDB { sqlite3_close(dest) }
        }
        guard snapOk else { return false }

        let targetDB = syncDirURL.appendingPathComponent("lumina-sync.sqlite")
        let hiddenTmpDB = syncDirURL.appendingPathComponent(".lumina-sync-\(UUID().uuidString).tmp")
        do {
            try FileManager.default.copyItem(at: tmpSnap, to: hiddenTmpDB)
            _ = try FileManager.default.replaceItemAt(targetDB, withItemAt: hiddenTmpDB)
        } catch {
            try? FileManager.default.removeItem(at: hiddenTmpDB)
            return false
        }

        let now = Date().timeIntervalSince1970
        let meta: [String: Any] = [
            "version": 1,
            "updated_at": now,
            "device_id": deviceId,
            "device_name": deviceName
        ]
        if let metaData = try? JSONSerialization.data(withJSONObject: meta, options: [.prettyPrinted]) {
            let targetMeta = syncDirURL.appendingPathComponent("sync-meta.json")
            try? metaData.write(to: targetMeta, options: .atomic)
        }

        defaults.set(now, forKey: "lumina_last_sync_ts")
        defaults.set(now, forKey: "lumina_last_pulled_ts")
        return true
    }

    @discardableResult
    func pullAndMergeFromCloudSync(force: Bool = false) -> [String: Any] {
        return syncQueue.sync {
            let dir = defaults.string(forKey: "lumina_sync_dir") ?? ""
            let enabled = !dir.isEmpty && (defaults.object(forKey: "lumina_sync_enabled") as? Bool ?? true)
            guard enabled else {
                return ["ok": false, "merged": false, "action": "disabled"]
            }

            let syncDirURL = URL(fileURLWithPath: dir, isDirectory: true)
            try? FileManager.default.createDirectory(at: syncDirURL, withIntermediateDirectories: true)
            let remoteDBURL = syncDirURL.appendingPathComponent("lumina-sync.sqlite")
            let remoteMetaURL = syncDirURL.appendingPathComponent("sync-meta.json")
            let remoteStubURL = syncDirURL.appendingPathComponent(".lumina-sync.sqlite.icloud")
            let remoteMetaStubURL = syncDirURL.appendingPathComponent(".sync-meta.json.icloud")

            // Trigger iCloud Drive download if files are cloud placeholders (.icloud stubs)
            try? FileManager.default.startDownloadingUbiquitousItem(at: remoteMetaURL)
            try? FileManager.default.startDownloadingUbiquitousItem(at: remoteDBURL)
            if FileManager.default.fileExists(atPath: remoteMetaStubURL.path) {
                try? FileManager.default.startDownloadingUbiquitousItem(at: remoteMetaStubURL)
            }
            if FileManager.default.fileExists(atPath: remoteStubURL.path) {
                try? FileManager.default.startDownloadingUbiquitousItem(at: remoteStubURL)
            }

            if !FileManager.default.fileExists(atPath: remoteDBURL.path) {
                if FileManager.default.fileExists(atPath: remoteStubURL.path) {
                    for _ in 0..<40 {
                        if FileManager.default.fileExists(atPath: remoteDBURL.path) { break }
                        Thread.sleep(forTimeInterval: 0.2)
                    }
                    if !FileManager.default.fileExists(atPath: remoteDBURL.path) {
                        return ["ok": false, "merged": false, "action": "icloud_downloading", "provider": detectProviderName(for: dir)]
                    }
                } else {
                    let hasLocalData = queue.sync {
                        scalarIntLocked("SELECT COUNT(*) FROM decks") > 0 || scalarIntLocked("SELECT COUNT(*) FROM study_time") > 0
                    }
                    if hasLocalData {
                        let seeded = pushToCloudSyncLocked()
                        return ["ok": seeded, "merged": false, "action": "seeded", "provider": detectProviderName(for: dir)]
                    } else {
                        return ["ok": true, "merged": false, "action": "empty_cloud", "provider": detectProviderName(for: dir)]
                    }
                }
            }

            var remoteUpdatedAt = 0.0
            var remoteDeviceId = ""
            if let md = try? Data(contentsOf: remoteMetaURL),
               let meta = try? JSONSerialization.jsonObject(with: md) as? [String: Any] {
                remoteUpdatedAt = (meta["updated_at"] as? Double) ?? 0.0
                remoteDeviceId = (meta["device_id"] as? String) ?? ""
            }
            let lastPulled = defaults.double(forKey: "lumina_last_pulled_ts")
            if !force && remoteDeviceId == deviceId && remoteUpdatedAt > 0 && remoteUpdatedAt <= lastPulled {
                return ["ok": true, "merged": false, "action": "up_to_date", "provider": detectProviderName(for: dir)]
            }

            let tmpPull = URL(fileURLWithPath: NSTemporaryDirectory()).appendingPathComponent("lumina-pull-\(UUID().uuidString).sqlite")
            defer { try? FileManager.default.removeItem(at: tmpPull) }
            do {
                try FileManager.default.copyItem(at: remoteDBURL, to: tmpPull)
            } catch {
                return ["ok": false, "merged": false, "action": "copy_failed", "provider": detectProviderName(for: dir)]
            }

            var changedLocal = false
            var pushBackNeeded = false
            let mergeOk: Bool = queue.sync {
                guard let localDB = db else { return false }
                var remDB: OpaquePointer?
                guard sqlite3_open_v2(tmpPull.path, &remDB, SQLITE_OPEN_READWRITE, nil) == SQLITE_OK,
                      let rdb = remDB else {
                    if remDB != nil { sqlite3_close(remDB) }
                    return false
                }
                defer { sqlite3_close(rdb) }

                execLocked("BEGIN IMMEDIATE TRANSACTION;")

                // 1. Merge decks (match by non-empty book_id first, then lower(name))
                var deckMap: [Int: Int] = [:]
                var dStmt: OpaquePointer?
                if sqlite3_prepare_v2(rdb, "SELECT id, name, book_id, color, tag, per_day, created_at FROM decks ORDER BY id ASC", -1, &dStmt, nil) == SQLITE_OK {
                    while sqlite3_step(dStmt) == SQLITE_ROW {
                        let rDid = Int(sqlite3_column_int64(dStmt, 0))
                        let rName = colStr(dStmt, 1)
                        let rBookId = colStr(dStmt, 2)
                        let rColor = colStr(dStmt, 3)
                        let rTag = colStr(dStmt, 4)
                        let rPerDay = max(1, Int(sqlite3_column_int64(dStmt, 5)))
                        let rCreated = Int(sqlite3_column_int64(dStmt, 6))

                        var lDid = 0
                        if !rBookId.isEmpty {
                            var fStmt: OpaquePointer?
                            if sqlite3_prepare_v2(localDB, "SELECT id FROM decks WHERE book_id = ? LIMIT 1", -1, &fStmt, nil) == SQLITE_OK {
                                bindText(fStmt, 1, rBookId)
                                if sqlite3_step(fStmt) == SQLITE_ROW { lDid = Int(sqlite3_column_int64(fStmt, 0)) }
                            }
                            sqlite3_finalize(fStmt)
                        }
                        if lDid == 0 {
                            var fStmt: OpaquePointer?
                            if sqlite3_prepare_v2(localDB, "SELECT id FROM decks WHERE lower(name) = lower(?) LIMIT 1", -1, &fStmt, nil) == SQLITE_OK {
                                bindText(fStmt, 1, rName)
                                if sqlite3_step(fStmt) == SQLITE_ROW { lDid = Int(sqlite3_column_int64(fStmt, 0)) }
                            }
                            sqlite3_finalize(fStmt)
                        }

                        if lDid == 0 {
                            var iStmt: OpaquePointer?
                            if sqlite3_prepare_v2(localDB, "INSERT INTO decks(name, book_id, color, tag, per_day, created_at) VALUES(?,?,?,?,?,?)", -1, &iStmt, nil) == SQLITE_OK {
                                bindText(iStmt, 1, rName)
                                bindText(iStmt, 2, rBookId)
                                bindText(iStmt, 3, rColor)
                                bindText(iStmt, 4, rTag)
                                sqlite3_bind_int64(iStmt, 5, Int64(rPerDay))
                                sqlite3_bind_int64(iStmt, 6, Int64(rCreated))
                                if sqlite3_step(iStmt) == SQLITE_DONE {
                                    lDid = Int(sqlite3_last_insert_rowid(localDB))
                                    changedLocal = true
                                }
                            }
                            sqlite3_finalize(iStmt)
                        }
                        if lDid > 0 { deckMap[rDid] = lDid }
                    }
                }
                sqlite3_finalize(dStmt)

                // Check if local has decks that remote lacks
                let remDeckCount = deckMap.count
                let locDeckCount = scalarIntLocked("SELECT COUNT(*) FROM decks")
                if locDeckCount > remDeckCount { pushBackNeeded = true }

                // 2. Merge cards per deck
                var cardMap: [Int: Int] = [:]
                for (rDid, lDid) in deckMap {
                    // Load local cards map for O(1) lookup by lower(word)
                    struct LocalCardMeta {
                        let id: Int
                        let lastRev: Double
                        let reps: Int
                        let starred: Int
                        let mastered: Int
                        let note: String
                    }
                    var localCards: [String: LocalCardMeta] = [:]
                    var lcStmt: OpaquePointer?
                    if sqlite3_prepare_v2(localDB, "SELECT id, word, last_review_ts, reps, starred, mastered, note FROM cards WHERE deck_id = ?", -1, &lcStmt, nil) == SQLITE_OK {
                        sqlite3_bind_int64(lcStmt, 1, Int64(lDid))
                        while sqlite3_step(lcStmt) == SQLITE_ROW {
                            let cid = Int(sqlite3_column_int64(lcStmt, 0))
                            let w = colStr(lcStmt, 1).lowercased()
                            localCards[w] = LocalCardMeta(
                                id: cid,
                                lastRev: sqlite3_column_double(lcStmt, 2),
                                reps: Int(sqlite3_column_int(lcStmt, 3)),
                                starred: Int(sqlite3_column_int(lcStmt, 4)),
                                mastered: Int(sqlite3_column_int(lcStmt, 5)),
                                note: colStr(lcStmt, 6)
                            )
                        }
                    }
                    sqlite3_finalize(lcStmt)

                    var rcStmt: OpaquePointer?
                    let rcSQL = """
                    SELECT id, word, speak, syllables, uk_ipa, us_ipa, pos, meaning, defs_json,
                           example_en, example_cn, collocations_json, derivatives_json, synonyms_json,
                           note, starred, mastered, state, stability, difficulty, reps, lapses,
                           due_ts, last_review_ts, added_at
                    FROM cards WHERE deck_id = ?
                    """
                    var insStmt: OpaquePointer?
                    let insSQL = """
                    INSERT INTO cards(deck_id, word, speak, syllables, uk_ipa, us_ipa, pos, meaning, defs_json,
                        example_en, example_cn, collocations_json, derivatives_json, synonyms_json,
                        note, starred, mastered, state, stability, difficulty, reps, lapses, due_ts, last_review_ts, added_at)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                    """
                    _ = sqlite3_prepare_v2(localDB, insSQL, -1, &insStmt, nil)

                    var updStmt: OpaquePointer?
                    let updSQL = """
                    UPDATE cards SET state=?, stability=?, difficulty=?, reps=?, lapses=?, due_ts=?, last_review_ts=?,
                                     starred=?, mastered=?, note=?
                    WHERE id=?
                    """
                    _ = sqlite3_prepare_v2(localDB, updSQL, -1, &updStmt, nil)

                    var remSeen = Set<String>()
                    if sqlite3_prepare_v2(rdb, rcSQL, -1, &rcStmt, nil) == SQLITE_OK {
                        sqlite3_bind_int64(rcStmt, 1, Int64(rDid))
                        while sqlite3_step(rcStmt) == SQLITE_ROW {
                            let rCid = Int(sqlite3_column_int64(rcStmt, 0))
                            let rWord = colStr(rcStmt, 1)
                            let wKey = rWord.lowercased()
                            remSeen.insert(wKey)

                            let rNote = colStr(rcStmt, 14)
                            let rStar = Int(sqlite3_column_int(rcStmt, 15))
                            let rMaster = Int(sqlite3_column_int(rcStmt, 16))
                            let rState = Int(sqlite3_column_int(rcStmt, 17))
                            let rStab = sqlite3_column_double(rcStmt, 18)
                            let rDiff = sqlite3_column_double(rcStmt, 19)
                            let rReps = Int(sqlite3_column_int(rcStmt, 20))
                            let rLapses = Int(sqlite3_column_int(rcStmt, 21))
                            let rDue = sqlite3_column_double(rcStmt, 22)
                            let rLastRev = sqlite3_column_double(rcStmt, 23)
                            let rAdded = Int64(sqlite3_column_int64(rcStmt, 24))

                            if let loc = localCards[wKey] {
                                cardMap[rCid] = loc.id
                                let remoteNewerFSRS = (rLastRev > loc.lastRev + 0.001) || (abs(rLastRev - loc.lastRev) <= 0.001 && rReps > loc.reps)
                                let localNewerFSRS = (loc.lastRev > rLastRev + 0.001) || (abs(loc.lastRev - rLastRev) <= 0.001 && loc.reps > rReps)
                                if localNewerFSRS || (loc.starred > rStar) || (loc.mastered > rMaster) || (!loc.note.isEmpty && rNote.isEmpty) {
                                    pushBackNeeded = true
                                }
                                let mergedStar = max(loc.starred, rStar)
                                let mergedMaster = max(loc.mastered, rMaster)
                                let mergedNote = !loc.note.isEmpty ? loc.note : rNote
                                if remoteNewerFSRS || mergedStar != loc.starred || mergedMaster != loc.mastered || mergedNote != loc.note {
                                    if remoteNewerFSRS, let u = updStmt {
                                        sqlite3_reset(u)
                                        sqlite3_bind_int(u, 1, Int32(rState))
                                        sqlite3_bind_double(u, 2, rStab)
                                        sqlite3_bind_double(u, 3, rDiff)
                                        sqlite3_bind_int(u, 4, Int32(rReps))
                                        sqlite3_bind_int(u, 5, Int32(rLapses))
                                        sqlite3_bind_double(u, 6, rDue)
                                        sqlite3_bind_double(u, 7, rLastRev)
                                        sqlite3_bind_int(u, 8, Int32(mergedStar))
                                        sqlite3_bind_int(u, 9, Int32(mergedMaster))
                                        bindText(u, 10, mergedNote)
                                        sqlite3_bind_int64(u, 11, Int64(loc.id))
                                        sqlite3_step(u)
                                        changedLocal = true
                                    } else {
                                        var metaStmt: OpaquePointer?
                                        if sqlite3_prepare_v2(localDB, "UPDATE cards SET starred=?, mastered=?, note=? WHERE id=?", -1, &metaStmt, nil) == SQLITE_OK {
                                            sqlite3_bind_int(metaStmt, 1, Int32(mergedStar))
                                            sqlite3_bind_int(metaStmt, 2, Int32(mergedMaster))
                                            bindText(metaStmt, 3, mergedNote)
                                            sqlite3_bind_int64(metaStmt, 4, Int64(loc.id))
                                            sqlite3_step(metaStmt)
                                            changedLocal = true
                                        }
                                        sqlite3_finalize(metaStmt)
                                    }
                                }
                            } else if let ins = insStmt {
                                sqlite3_reset(ins)
                                sqlite3_bind_int64(ins, 1, Int64(lDid))
                                bindText(ins, 2, rWord)
                                bindText(ins, 3, colStr(rcStmt, 2))
                                bindText(ins, 4, colStr(rcStmt, 3))
                                bindText(ins, 5, colStr(rcStmt, 4))
                                bindText(ins, 6, colStr(rcStmt, 5))
                                bindText(ins, 7, colStr(rcStmt, 6))
                                bindText(ins, 8, colStr(rcStmt, 7))
                                bindText(ins, 9, colStr(rcStmt, 8))
                                bindText(ins, 10, colStr(rcStmt, 9))
                                bindText(ins, 11, colStr(rcStmt, 10))
                                bindText(ins, 12, colStr(rcStmt, 11))
                                bindText(ins, 13, colStr(rcStmt, 12))
                                bindText(ins, 14, colStr(rcStmt, 13))
                                bindText(ins, 15, rNote)
                                sqlite3_bind_int(ins, 16, Int32(rStar))
                                sqlite3_bind_int(ins, 17, Int32(rMaster))
                                sqlite3_bind_int(ins, 18, Int32(rState))
                                sqlite3_bind_double(ins, 19, rStab)
                                sqlite3_bind_double(ins, 20, rDiff)
                                sqlite3_bind_int(ins, 21, Int32(rReps))
                                sqlite3_bind_int(ins, 22, Int32(rLapses))
                                sqlite3_bind_double(ins, 23, rDue)
                                sqlite3_bind_double(ins, 24, rLastRev)
                                sqlite3_bind_int64(ins, 25, rAdded)
                                if sqlite3_step(ins) == SQLITE_DONE {
                                    cardMap[rCid] = Int(sqlite3_last_insert_rowid(localDB))
                                    changedLocal = true
                                }
                            }
                        }
                    }
                    sqlite3_finalize(rcStmt)
                    sqlite3_finalize(insStmt)
                    sqlite3_finalize(updStmt)

                    if localCards.keys.contains(where: { !remSeen.contains($0) }) {
                        pushBackNeeded = true
                    }
                }

                // 3. Merge revlog (dedupe by card_id + ts)
                var revStmt: OpaquePointer?
                var revChk: OpaquePointer?
                var revIns: OpaquePointer?
                _ = sqlite3_prepare_v2(localDB, "SELECT 1 FROM revlog WHERE card_id = ? AND ts = ? LIMIT 1", -1, &revChk, nil)
                _ = sqlite3_prepare_v2(localDB, "INSERT INTO revlog(card_id, deck_id, ease, duration_ms, ts) VALUES(?,?,?,?,?)", -1, &revIns, nil)
                if sqlite3_prepare_v2(rdb, "SELECT card_id, deck_id, ease, duration_ms, ts FROM revlog", -1, &revStmt, nil) == SQLITE_OK {
                    while sqlite3_step(revStmt) == SQLITE_ROW {
                        let rCid = Int(sqlite3_column_int64(revStmt, 0))
                        let rDid = Int(sqlite3_column_int64(revStmt, 1))
                        guard let lCid = cardMap[rCid], let lDid = deckMap[rDid] else { continue }
                        let ease = sqlite3_column_int(revStmt, 2)
                        let dur = sqlite3_column_int(revStmt, 3)
                        let ts = sqlite3_column_int64(revStmt, 4)
                        var exists = false
                        if let chk = revChk {
                            sqlite3_reset(chk)
                            sqlite3_bind_int64(chk, 1, Int64(lCid))
                            sqlite3_bind_int64(chk, 2, ts)
                            exists = (sqlite3_step(chk) == SQLITE_ROW)
                        }
                        if !exists, let ins = revIns {
                            sqlite3_reset(ins)
                            sqlite3_bind_int64(ins, 1, Int64(lCid))
                            sqlite3_bind_int64(ins, 2, Int64(lDid))
                            sqlite3_bind_int(ins, 3, ease)
                            sqlite3_bind_int(ins, 4, dur)
                            sqlite3_bind_int64(ins, 5, ts)
                            if sqlite3_step(ins) == SQLITE_DONE { changedLocal = true }
                        }
                    }
                }
                sqlite3_finalize(revStmt)
                sqlite3_finalize(revChk)
                sqlite3_finalize(revIns)

                // 4. Merge study_time (MAX per day)
                var stStmt: OpaquePointer?
                var stUpd: OpaquePointer?
                var stChk: OpaquePointer?
                _ = sqlite3_prepare_v2(localDB, "SELECT seconds FROM study_time WHERE day = ?", -1, &stChk, nil)
                _ = sqlite3_prepare_v2(localDB, "INSERT INTO study_time(day, seconds) VALUES(?, ?) ON CONFLICT(day) DO UPDATE SET seconds = MAX(study_time.seconds, excluded.seconds)", -1, &stUpd, nil)
                if sqlite3_prepare_v2(rdb, "SELECT day, seconds FROM study_time", -1, &stStmt, nil) == SQLITE_OK {
                    while sqlite3_step(stStmt) == SQLITE_ROW {
                        let day = colStr(stStmt, 0)
                        let rSecs = Int(sqlite3_column_int64(stStmt, 1))
                        var lSecs = 0
                        if let chk = stChk {
                            sqlite3_reset(chk)
                            bindText(chk, 1, day)
                            if sqlite3_step(chk) == SQLITE_ROW { lSecs = Int(sqlite3_column_int64(chk, 0)) }
                        }
                        if lSecs > rSecs { pushBackNeeded = true }
                        if rSecs > lSecs, let u = stUpd {
                            sqlite3_reset(u)
                            bindText(u, 1, day)
                            sqlite3_bind_int64(u, 2, Int64(rSecs))
                            sqlite3_step(u)
                            changedLocal = true
                        }
                    }
                }
                sqlite3_finalize(stStmt)
                sqlite3_finalize(stChk)
                sqlite3_finalize(stUpd)

                // 5. Merge user_state (checkins union, search_history union, active_deck_id fallback)
                var remKV: OpaquePointer?
                if sqlite3_prepare_v2(rdb, "SELECT val FROM kv WHERE key = 'user_state'", -1, &remKV, nil) == SQLITE_OK {
                    if sqlite3_step(remKV) == SQLITE_ROW {
                        let raw = colStr(remKV, 0)
                        if let d = raw.data(using: .utf8),
                           let remSt = try? JSONSerialization.jsonObject(with: d) as? [String: Any] {
                            var locSt = loadStateLocked()
                            var stChanged = false

                            let locCheckins = (locSt["checkins"] as? [String]) ?? []
                            let remCheckins = (remSt["checkins"] as? [String]) ?? []
                            let unionCheckins = Array(Set(locCheckins).union(remCheckins)).sorted()
                            if unionCheckins != locCheckins.sorted() {
                                locSt["checkins"] = unionCheckins
                                stChanged = true
                            }
                            if unionCheckins.count > Set(remCheckins).count { pushBackNeeded = true }

                            let locHist = (locSt["search_history"] as? [[String: Any]]) ?? []
                            let remHist = (remSt["search_history"] as? [[String: Any]]) ?? []
                            var mergedHist = locHist
                            var seenHist = Set(locHist.compactMap { ($0["word"] as? String)?.lowercased() })
                            for item in remHist {
                                if let w = (item["word"] as? String)?.lowercased(), !seenHist.contains(w) {
                                    seenHist.insert(w)
                                    mergedHist.append(item)
                                    stChanged = true
                                }
                            }
                            if stChanged { locSt["search_history"] = Array(mergedHist.prefix(20)) }

                            let locActive = (locSt["active_deck_id"] as? Int) ?? 0
                            let remActive = (remSt["active_deck_id"] as? Int) ?? 0
                            if locActive == 0 {
                                let mappedActive = (remActive > 0 ? deckMap[remActive] : nil) ?? deckMap.values.min()
                                if let ma = mappedActive, ma > 0 {
                                    locSt["active_deck_id"] = ma
                                    stChanged = true
                                }
                                if let remWp = remSt["wallpaper"] as? String, !remWp.isEmpty,
                                   (locSt["wallpaper"] as? String) != remWp {
                                    locSt["wallpaper"] = remWp
                                    stChanged = true
                                }
                            }

                            if stChanged {
                                saveStateLocked(locSt)
                                changedLocal = true
                            }
                        }
                    }
                }
                sqlite3_finalize(remKV)

                execLocked("COMMIT;")
                if changedLocal { repairMalformedCardsLocked() }
                return true
            }

            if mergeOk {
                let now = Date().timeIntervalSince1970
                defaults.set(remoteUpdatedAt > 0 ? remoteUpdatedAt : now, forKey: "lumina_last_pulled_ts")
                defaults.set(now, forKey: "lumina_last_sync_ts")
                if pushBackNeeded || force {
                    _ = pushToCloudSyncLocked()
                }
            }

            return [
                "ok": mergeOk,
                "merged": changedLocal,
                "action": changedLocal ? "merged" : "up_to_date",
                "provider": detectProviderName(for: dir)
            ]
        }
    }

    // MARK: - Helpers

    private func jsonString(_ obj: Any) -> String {
        guard let d = try? JSONSerialization.data(withJSONObject: obj, options: []),
              let s = String(data: d, encoding: .utf8) else { return "[]" }
        return s
    }

    private func parseJSONArray(_ raw: String) -> [Any] {
        guard let d = raw.data(using: .utf8),
              let arr = try? JSONSerialization.jsonObject(with: d) as? [Any] else { return [] }
        return arr
    }

    static func splitPos(_ line: String) -> (String, String) {
        let pattern = #"^([a-zA-Z]{1,5}\.(?:\s*/\s*[a-zA-Z]{1,5}\.)?)\s*(.+)$"#
        if let rx = try? NSRegularExpression(pattern: pattern),
           let m = rx.firstMatch(in: line, range: NSRange(line.startIndex..., in: line)),
           let r1 = Range(m.range(at: 1), in: line),
           let r2 = Range(m.range(at: 2), in: line) {
            return (String(line[r1]), String(line[r2]))
        }
        return ("", line)
    }

    static func autoSyllabify(_ word: String) -> String {
        let w = word.trimmingCharacters(in: .whitespacesAndNewlines)
        guard w.count >= 5, w.allSatisfy({ $0.isASCII && $0.isLetter }) else { return w }
        let vowels = Set("aeiouyAEIOUY")
        let chars = Array(w)
        var out = ""
        var i = 0
        while i < chars.count {
            out.append(chars[i])
            if vowels.contains(chars[i]) && i + 2 < chars.count {
                var j = i + 1
                while j < chars.count && !vowels.contains(chars[j]) { j += 1 }
                if j < chars.count && j - i >= 2 {
                    let consCount = j - i - 1
                    let splitAt = (consCount == 1) ? (i + 1) : (i + 1 + consCount / 2)
                    if splitAt > i && splitAt < chars.count - 1 {
                        for k in (i + 1)..<splitAt { out.append(chars[k]) }
                        out.append("·")
                        i = splitAt
                        continue
                    }
                }
            }
            i += 1
        }
        return out
    }
}
