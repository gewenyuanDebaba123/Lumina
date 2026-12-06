import Foundation
import AVFoundation
import CryptoKit

/// Native Swift Microsoft Edge Copilot V2 TTS (Sec-MS-GEC v2) + Youdao Studio Word Audio + AVAudioPlayer
final class AudioEngine {
    static let shared = AudioEngine()

    let cacheDir: URL
    private let lock = NSLock()
    private var currentPlayer: AVAudioPlayer?
    private lazy var sysSynth = AVSpeechSynthesizer()
    private var playGen: Int = 0
    private var clockSkew: Double = 0.0
    private var leadTrimCache: [String: TimeInterval] = [:]
    private var preparedPlayers: [String: (player: AVAudioPlayer, trimStart: TimeInterval)] = [:]
    private let prepareQueue = DispatchQueue(label: "com.lumina.audio.prepare", qos: .userInitiated, attributes: .concurrent)

    private let usVoices = [
        "en-US-AvaMultilingualNeural",
        "en-US-AndrewNeural",
        "en-US-EmmaMultilingualNeural",
        "en-US-BrianMultilingualNeural"
    ]
    private let ukVoices = [
        "en-GB-LibbyNeural",
        "en-GB-RyanNeural"
    ]

    private init() {
        let appSupport = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask).first!
        cacheDir = appSupport.appendingPathComponent("Lumina/audio_cache", isDirectory: true)
        try? FileManager.default.createDirectory(at: cacheDir, withIntermediateDirectories: true)
    }

    func cleanText(_ text: String) -> String {
        let noBold = text.replacingOccurrences(of: "**", with: "")
        let parts = noBold.components(separatedBy: .whitespacesAndNewlines).filter { !$0.isEmpty }
        return parts.joined(separator: " ")
    }

    func sha1Hex(_ s: String) -> String {
        let digest = Insecure.SHA1.hash(data: Data(s.utf8))
        return digest.map { String(format: "%02x", $0) }.joined()
    }

    func cacheURL(for text: String, accent: String) -> URL {
        let clean = cleanText(text).lowercased()
        let key = (accent == "uk") ? clean : "\(accent):\(clean)"
        return cacheDir.appendingPathComponent("\(sha1Hex(key)).mp3")
    }

    func cacheSchemeURLIfExists(for text: String, accent: String) -> String {
        let clean = cleanText(text)
        guard !clean.isEmpty else { return "" }
        let u = cacheURL(for: clean, accent: accent)
        if let attrs = try? FileManager.default.attributesOfItem(atPath: u.path),
           let sz = attrs[.size] as? Int, sz > 1000 {
            return "lumina://app/audio/\(u.lastPathComponent)"
        }
        return ""
    }

    @discardableResult
    func stopPlayback() -> Int {
        lock.lock()
        playGen += 1
        currentPlayer?.stop()
        currentPlayer = nil
        let synth = sysSynth
        lock.unlock()
        if synth.isSpeaking {
            synth.stopSpeaking(at: .immediate)
        }
        return playGen
    }

    private func isGenActive(_ gen: Int) -> Bool {
        lock.lock()
        defer { lock.unlock() }
        return gen == playGen
    }

    func speak(_ text: String, accent: String) {
        let clean = cleanText(text)
        guard !clean.isEmpty else { return }
        let gen = stopPlayback()
        let cached = cacheURL(for: clean, accent: accent)
        if let attrs = try? FileManager.default.attributesOfItem(atPath: cached.path),
           let sz = attrs[.size] as? Int, sz > 1000 {
            if startAVPlayer(url: cached, gen: gen) != nil {
                return
            }
            if !isGenActive(gen) { return }
        }
        DispatchQueue.global(qos: .userInitiated).async {
            guard self.isGenActive(gen) else { return }
            if let url = self.ensureCached(clean, accent: accent),
               self.startAVPlayer(url: url, gen: gen) != nil {
                return
            }
            self.speakSystemFallback(clean, accent: accent, gen: gen)
        }
    }

    private func speakSystemFallback(_ text: String, accent: String, gen: Int) {
        guard isGenActive(gen) else { return }
        let utt = AVSpeechUtterance(string: text)
        utt.voice = AVSpeechSynthesisVoice(language: accent == "uk" ? "en-GB" : "en-US")
        utt.rate = AVSpeechUtteranceDefaultSpeechRate
        DispatchQueue.main.async {
            guard self.isGenActive(gen) else { return }
            self.sysSynth.stopSpeaking(at: .immediate)
            self.sysSynth.speak(utt)
        }
    }

    func speakSequence(_ texts: [String], accent: String, gapSec: Double = 0.09) {
        let cleaned = texts.map { cleanText($0) }.filter { !$0.isEmpty }
        guard !cleaned.isEmpty else { return }
        if cleaned.count == 1 {
            speak(cleaned[0], accent: accent)
            return
        }
        let gen = stopPlayback()
        for extra in cleaned.dropFirst() {
            let u = cacheURL(for: extra, accent: accent)
            if !FileManager.default.fileExists(atPath: u.path) {
                DispatchQueue.global(qos: .userInitiated).async {
                    if let cached = self.ensureCached(extra, accent: accent) {
                        self.preparePlayerAsync(url: cached)
                    }
                }
            } else {
                preparePlayerAsync(url: u)
            }
        }
        DispatchQueue.global(qos: .userInitiated).async {
            for (idx, item) in cleaned.enumerated() {
                if !self.isGenActive(gen) { return }
                guard let url = self.ensureCached(item, accent: accent),
                      let player = self.startAVPlayer(url: url, gen: gen) else {
                    self.speakSystemFallback(item, accent: accent, gen: gen)
                    continue
                }
                while self.isGenActive(gen) {
                    if !player.isPlaying { break }
                    Thread.sleep(forTimeInterval: 0.015)
                }
                if !self.isGenActive(gen) { return }
                if idx < cleaned.count - 1 && gapSec > 0 {
                    let deadline = Date().timeIntervalSinceReferenceDate + gapSec
                    while Date().timeIntervalSinceReferenceDate < deadline {
                        if !self.isGenActive(gen) { return }
                        Thread.sleep(forTimeInterval: 0.015)
                    }
                }
            }
        }
    }

    /// Scans the initial portion of an MP3 to auto-trim leading silence so playback starts instantaneously.
    func computeLeadingSilence(url: URL) -> TimeInterval {
        let key = url.lastPathComponent
        lock.lock()
        if let hit = leadTrimCache[key] {
            lock.unlock()
            return hit
        }
        lock.unlock()

        var trim: TimeInterval = 0.0
        if let file = try? AVAudioFile(forReading: url) {
            let sr = file.processingFormat.sampleRate
            let totalFrames = Int(file.length)
            if sr > 0 && totalFrames > 0 {
                let inspectFrames = min(totalFrames, Int(sr * 0.85))
                if let buf = AVAudioPCMBuffer(pcmFormat: file.processingFormat, frameCapacity: AVAudioFrameCount(inspectFrames)) {
                    do {
                        try file.read(into: buf, frameCount: AVAudioFrameCount(inspectFrames))
                        let n = Int(buf.frameLength)
                        if let ch = buf.floatChannelData?[0], n > 0 {
                            var firstIdx = 0
                            for i in 0..<n {
                                if abs(ch[i]) > 0.012 {
                                    firstIdx = i
                                    break
                                }
                            }
                            let rawLead = Double(firstIdx) / sr
                            let dur = Double(totalFrames) / sr
                            let maxTrim = min(0.75, dur * 0.45)
                            trim = max(0.0, min(maxTrim, rawLead - 0.010))
                        }
                    } catch {}
                }
            }
        }

        lock.lock()
        if leadTrimCache.count > 500 { leadTrimCache.removeAll() }
        leadTrimCache[key] = trim
        lock.unlock()
        return trim
    }

    func preparePlayerAsync(url: URL) {
        let key = url.lastPathComponent
        lock.lock()
        let already = preparedPlayers[key] != nil
        lock.unlock()
        if already { return }

        prepareQueue.async {
            let trim = self.computeLeadingSilence(url: url)
            guard let p = try? AVAudioPlayer(contentsOf: url) else { return }
            p.currentTime = trim
            p.prepareToPlay()
            self.lock.lock()
            if self.preparedPlayers.count >= 28 {
                if let firstKey = self.preparedPlayers.keys.first {
                    self.preparedPlayers.removeValue(forKey: firstKey)
                }
            }
            self.preparedPlayers[key] = (player: p, trimStart: trim)
            self.lock.unlock()
        }
    }

    @discardableResult
    private func startAVPlayer(url: URL, gen: Int) -> AVAudioPlayer? {
        let key = url.lastPathComponent
        var chosenPlayer: AVAudioPlayer?
        var trimStart: TimeInterval = 0.0
        var usedPrepared = false

        lock.lock()
        if let entry = preparedPlayers.removeValue(forKey: key) {
            chosenPlayer = entry.player
            trimStart = entry.trimStart
            usedPrepared = true
        }
        lock.unlock()

        func makeFreshPlayer() -> AVAudioPlayer? {
            let trim = computeLeadingSilence(url: url)
            trimStart = trim
            do {
                let p = try AVAudioPlayer(contentsOf: url)
                p.currentTime = trim
                p.prepareToPlay()
                return p
            } catch {
                // Cached file is likely corrupt or truncated; remove so next attempt re-downloads cleanly.
                try? FileManager.default.removeItem(at: url)
                lock.lock()
                leadTrimCache.removeValue(forKey: key)
                lock.unlock()
                return nil
            }
        }

        if chosenPlayer == nil {
            chosenPlayer = makeFreshPlayer()
        } else if let p = chosenPlayer {
            p.currentTime = trimStart
        }

        guard var player = chosenPlayer else { return nil }

        lock.lock()
        guard gen == playGen else {
            lock.unlock()
            return nil
        }
        currentPlayer?.stop()
        currentPlayer = player
        var started = player.play()
        if !started {
            currentPlayer = nil
        }
        lock.unlock()

        // If a pre-warmed player failed to start, recreate a fresh AVAudioPlayer once and retry.
        if !started && usedPrepared {
            if let fresh = makeFreshPlayer() {
                lock.lock()
                if gen == playGen {
                    currentPlayer?.stop()
                    currentPlayer = fresh
                    started = fresh.play()
                    if !started {
                        currentPlayer = nil
                    }
                    player = fresh
                }
                lock.unlock()
            }
        }

        if started {
            // Replenish a fresh pre-prepared player in the background for instant zero-lag replays
            preparePlayerAsync(url: url)
            return player
        }
        return nil
    }

    func ensureCached(_ text: String, accent: String) -> URL? {
        let clean = cleanText(text)
        guard !clean.isEmpty else { return nil }
        let out = cacheURL(for: clean, accent: accent)
        if let attrs = try? FileManager.default.attributesOfItem(atPath: out.path),
           let sz = attrs[.size] as? Int, sz > 1000 {
            return out
        }
        let wordCount = clean.split(separator: " ").count
        let isShort = wordCount <= 4 && !clean.contains(",") && !clean.contains("=")
        if isShort && downloadYoudao(clean, accent: accent, to: out) {
            return out
        }
        if downloadEdgeTTS(clean, accent: accent, to: out) {
            return out
        }
        if !isShort && downloadYoudao(clean, accent: accent, to: out) {
            return out
        }
        return nil
    }

    func precacheAsync(_ pairs: [(String, String)], accent: String) {
        let batch = Array(pairs.prefix(40))
        // Pass 1 (high priority, concurrent): cache & pre-prepare ALL words first so every word starts in <3ms!
        DispatchQueue.global(qos: .userInitiated).async {
            let sem = DispatchSemaphore(value: 5)
            let group = DispatchGroup()
            for (idx, (w, _)) in batch.enumerated() {
                guard !w.isEmpty else { continue }
                group.enter()
                DispatchQueue.global(qos: .userInitiated).async {
                    sem.wait()
                    defer { sem.signal(); group.leave() }
                    if let url = self.ensureCached(w, accent: accent), idx < 22 {
                        self.preparePlayerAsync(url: url)
                    }
                }
            }
            group.wait()
            // Pass 2 (background): cache example sentences without ever blocking word audio!
            for (idx, (_, ex)) in batch.enumerated() {
                guard !ex.isEmpty else { continue }
                if let url = self.ensureCached(ex, accent: accent), idx < 6 {
                    self.preparePlayerAsync(url: url)
                }
            }
        }
    }

    private func downloadYoudao(_ clean: String, accent: String, to out: URL) -> Bool {
        let vtype = (accent == "uk") ? "1" : "2"
        guard let encoded = clean.addingPercentEncoding(withAllowedCharacters: .urlQueryAllowed),
              let url = URL(string: "https://dict.youdao.com/dictvoice?audio=\(encoded)&type=\(vtype)") else {
            return false
        }
        var req = URLRequest(url: url, timeoutInterval: 8)
        req.setValue("Mozilla/5.0", forHTTPHeaderField: "User-Agent")
        let sem = DispatchSemaphore(value: 0)
        var ok = false
        URLSession.shared.dataTask(with: req) { data, resp, _ in
            defer { sem.signal() }
            if let http = resp as? HTTPURLResponse, http.statusCode == 200,
               let data = data, data.count > 1200 {
                let tmp = out.appendingPathExtension("tmp")
                if (try? data.write(to: tmp)) != nil {
                    _ = try? FileManager.default.replaceItemAt(out, withItemAt: tmp)
                    ok = true
                }
            }
        }.resume()
        _ = sem.wait(timeout: .now() + 9)
        return ok
    }

    private func pickVoices(_ clean: String, accent: String) -> [String] {
        let pool = (accent == "uk") ? ukVoices : usVoices
        let digest = Array(Insecure.SHA1.hash(data: Data(clean.lowercased().utf8)))
        let b0 = Int(digest.first ?? 0)
        let idx = b0 % pool.count
        return (0..<min(2, pool.count)).map { pool[(idx + $0) % pool.count] }
    }

    private func escapeXML(_ s: String) -> String {
        return s
            .replacingOccurrences(of: "&", with: "&amp;")
            .replacingOccurrences(of: "<", with: "&lt;")
            .replacingOccurrences(of: ">", with: "&gt;")
            .replacingOccurrences(of: "\"", with: "&quot;")
            .replacingOccurrences(of: "'", with: "&apos;")
    }

    private func downloadEdgeTTS(_ clean: String, accent: String, to out: URL) -> Bool {
        for voice in pickVoices(clean, accent: accent) {
            if let mp3 = fetchEdgeTTSOnce(text: clean, voice: voice), mp3.count > 1000 {
                let tmp = out.appendingPathExtension("tmp")
                if (try? mp3.write(to: tmp)) != nil {
                    _ = try? FileManager.default.replaceItemAt(out, withItemAt: tmp)
                    return true
                }
            }
        }
        return false
    }

    private func fetchEdgeTTSOnce(text: String, voice: String) -> Data? {
        let connId = UUID().uuidString.replacingOccurrences(of: "-", with: "").lowercased()
        let secGec = EdgeDRM.generateSecMsGecV2(clockSkew: clockSkew)
        let urlStr = "wss://speech.platform.bing.com/consumer/speech/synthesize/readaloud/edge/v1?TrustedClientToken=6A5AA1D4EAFF4E9FB37E23D68491D6F4&ConnectionId=\(connId)&Sec-MS-GEC=\(secGec)&Sec-MS-GEC-Version=2-143.0.3650.75"
        guard let url = URL(string: urlStr) else { return nil }

        var req = URLRequest(url: url, timeoutInterval: 15)
        let muid = (0..<16).map { _ in String(format: "%02X", UInt8.random(in: 0...255)) }.joined()
        req.setValue("no-cache", forHTTPHeaderField: "Pragma")
        req.setValue("no-cache", forHTTPHeaderField: "Cache-Control")
        req.setValue("chrome-extension://jdiccldimpdaibmpdkjnbmckianbfold", forHTTPHeaderField: "Origin")
        req.setValue("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36 Edg/143.0.0.0", forHTTPHeaderField: "User-Agent")
        req.setValue("en-US,en;q=0.9", forHTTPHeaderField: "Accept-Language")
        req.setValue("muid=\(muid);", forHTTPHeaderField: "Cookie")

        let session = URLSession(configuration: .ephemeral)
        let task = session.webSocketTask(with: req)
        task.resume()

        let df = DateFormatter()
        df.locale = Locale(identifier: "en_US_POSIX")
        df.timeZone = TimeZone(secondsFromGMT: 0)
        df.dateFormat = "EEE MMM dd yyyy HH:mm:ss 'GMT+0000 (Coordinated Universal Time)'"
        let dateStr = df.string(from: Date())

        let cfgMsg = "X-Timestamp:\(dateStr)\r\nContent-Type:application/json; charset=utf-8\r\nPath:speech.config\r\n\r\n{\"context\":{\"synthesis\":{\"audio\":{\"metadataoptions\":{\"sentenceBoundaryEnabled\":\"false\",\"wordBoundaryEnabled\":\"false\"},\"outputFormat\":\"audio-24khz-48kbitrate-mono-mp3\"}}}}\r\n"

        let ssml = "<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' xml:lang='en-US'><voice name='\(voice)'><prosody pitch='+0Hz' rate='+0%' volume='+0%'>\(escapeXML(text))</prosody></voice></speak>"
        let ssmlMsg = "X-RequestId:\(connId)\r\nContent-Type:application/ssml+xml\r\nX-Timestamp:\(dateStr)Z\r\nPath:ssml\r\n\r\n\(ssml)"

        var audioData = Data()
        let sem = DispatchSemaphore(value: 0)
        var finished = false
        let finishOnce: () -> Void = {
            if !finished {
                finished = true
                sem.signal()
            }
        }

        func receiveNext() {
            task.receive { result in
                switch result {
                case .failure:
                    finishOnce()
                case .success(let msg):
                    switch msg {
                    case .string(let s):
                        if s.contains("Path:turn.end") {
                            finishOnce()
                            return
                        }
                    case .data(let d):
                        if d.count > 2 {
                            let hdrLen = Int(d[0]) * 256 + Int(d[1])
                            let bodyStart = 2 + hdrLen
                            if bodyStart < d.count {
                                let hdrData = d.subdata(in: 2..<min(bodyStart, d.count))
                                if let hdrStr = String(data: hdrData, encoding: .utf8), hdrStr.contains("Path:audio") {
                                    audioData.append(d.subdata(in: bodyStart..<d.count))
                                }
                            }
                        }
                    @unknown default:
                        break
                    }
                    receiveNext()
                }
            }
        }

        task.send(.string(cfgMsg)) { err in
            if err != nil { finishOnce(); return }
            task.send(.string(ssmlMsg)) { err2 in
                if err2 != nil { finishOnce(); return }
                receiveNext()
            }
        }

        _ = sem.wait(timeout: .now() + 14)
        task.cancel(with: .normalClosure, reason: nil)
        session.invalidateAndCancel()
        return audioData.count > 1000 ? audioData : nil
    }
}

/// Exact Swift port of Microsoft Edge TTS Sec-MS-GEC v2 DRM token generator (zero Python dependency).
private enum EdgeDRM {
    static let winEpoch: Double = 11644473600.0
    static let token = "6A5AA1D4EAFF4E9FB37E23D68491D6F4"

    static let shaInitial: [UInt32] = [
        0x6A09E667, 0xBB67AE85, 0x3C6EF372, 0xA54FF53A,
        0x510E527F, 0x9B05688C, 0x1F83D9AB, 0x5BE0CD19
    ]
    static let shaState: [UInt32] = [
        0xFD9FBEA2, 0x91243CE7, 0xBE499094, 0xCD2E1E0A,
        0x6C006F49, 0x04BD35AB, 0xFEB0A7E4, 0x03EFFBD2
    ]
    static let shaSchedule: [UInt32] = [
        0xEB24BF9E, 0x1558691F, 0xA0C09EE2, 0x0CFA32BA,
        0xA622EE8C, 0xD1DD9491, 0xC0DD25A0, 0xF9E70AB6,
        0xF0C31573, 0x7058CE4E, 0x7188E606, 0x00E5AB33,
        0xD258B060, 0x72766564
    ]
    static let kRound: [UInt32] = [
        0x428A2F98, 0x71374491, 0xB5C0FBCF, 0xE9B5DBA5, 0x3956C25B, 0x59F111F1, 0x923F82A4, 0xAB1C5ED5,
        0xD807AA98, 0x12835B01, 0x243185BE, 0x550C7DC3, 0x72BE5D74, 0x80DEB1FE, 0x9BDC06A7, 0xC19BF174,
        0xE49B69C1, 0xEFBE4786, 0x0FC19DC6, 0x240CA1CC, 0x2DE92C6F, 0x4A7484AA, 0x5CB0A9DC, 0x76F988DA,
        0x983E5152, 0xA831C66D, 0xB00327C8, 0xBF597FC7, 0xC6E00BF3, 0xD5A79147, 0x06CA6351, 0x14292967,
        0x27B70A85, 0x2E1B2138, 0x4D2C6DFC, 0x53380D13, 0x650A7354, 0x766A0ABB, 0x81C2C92E, 0x92722C85,
        0xA2BFE8A1, 0xA81A664B, 0xC24B8B70, 0xC76C51A3, 0xD192E819, 0xD6990624, 0xF40E3585, 0x106AA070,
        0x19A4C116, 0x1E376C08, 0x2748774C, 0x34B0BCB5, 0x391C0CB3, 0x4ED8AA4A, 0x5B9CCA4F, 0x682E6FF3,
        0x748F82EE, 0x78A5636F, 0x84C87814, 0x8CC70208, 0x90BEFFFA, 0xA4506CEB, 0xBEF9A3F7, 0xC67178F2
    ]
    static let kAdj: UInt32 = 0xC9DC06A7
    static let kBlock: [UInt32] = {
        var arr = kRound
        arr[14] = kAdj
        return arr
    }()
    static let cs64Coeff: [(UInt32, UInt32)] = [
        (0xE82E91B1, 0xB32700D0), (0x44DE24C6, 0x88DFF51D), (0x3BEB65BC, 0x29514038),
        (0xC89C5933, 0xB328CBDF), (0x8D1EC211, 0xD405B4D5), (0x314EF5D5, 0x26E55F3C),
        (0xE92491B1, 0x607801C6), (0xF0A5B9D5, 0x82B2C1FB), (0x06064CF3, 0xFA51A3DA),
        (0xDA79FA60, 0x207CC464), (0xBED20560, 0x3C3C74F3), (0x89F9C9F8, 0xD2D14B61),
        (0x35FA38C6, 0xBB04A2C1), (0xCB49E3C6, 0xC5626167)
    ]

    @inline(__always) static func rotr(_ v: UInt32, _ n: UInt32) -> UInt32 { (v >> n) | (v << (32 - n)) }
    @inline(__always) static func rol16(_ v: UInt32) -> UInt32 { (v << 16) | (v >> 16) }
    @inline(__always) static func sigma0(_ v: UInt32) -> UInt32 { rotr(v, 7) ^ rotr(v, 18) ^ (v >> 3) }
    @inline(__always) static func sigma1(_ v: UInt32) -> UInt32 { rotr(v, 17) ^ rotr(v, 19) ^ (v >> 10) }

    static func expandSchedule(_ w: inout [UInt32], from start: Int = 16) {
        for i in start..<64 {
            let v = sigma1(w[i - 2]) &+ w[i - 7] &+ sigma0(w[i - 15]) &+ w[i - 16]
            w.append(v)
        }
    }

    static func shaRounds(_ state: [UInt32], _ w: [UInt32], firstRound: Int = 0) -> [UInt32] {
        var a = state[0], b = state[1], c = state[2], d = state[3]
        var e = state[4], f = state[5], g = state[6], h = state[7]
        let ks = (firstRound == 14) ? kBlock : kRound
        for i in firstRound..<64 {
            let s1 = rotr(e, 6) ^ rotr(e, 11) ^ rotr(e, 25)
            let ch = (e & f) ^ ((~e) & g)
            let t1 = h &+ s1 &+ ch &+ ks[i] &+ w[i]
            let s0 = rotr(a, 2) ^ rotr(a, 13) ^ rotr(a, 22)
            let maj = (a & b) ^ (a & c) ^ (b & c)
            let t2 = s0 &+ maj
            h = g; g = f; f = e; e = d &+ t1
            d = c; c = b; b = a; a = t1 &+ t2
        }
        return [a, b, c, d, e, f, g, h]
    }

    static func shaDigest(_ data: [UInt8]) -> [UInt8] {
        var w = [UInt32](repeating: 0, count: 14)
        let w14 = (UInt32(data[0]) << 16) | (UInt32(data[1]) << 8) | UInt32(data[2])
        let w15 = (UInt32(data[3]) << 24) | (UInt32(data[4]) << 16) | (UInt32(data[5]) << 8) | UInt32(data[6])
        w.append(w14)
        w.append(w15)
        for i in 16..<30 {
            var val = shaSchedule[i - 16]
            if i - 2 >= 14 {
                val = val &+ ((i == 16) ? (sigma1(w[i - 2]) ^ 0x000B92C0) : sigma1(w[i - 2]))
            }
            if i - 7 >= 14 {
                val = val &+ w[i - 7]
            }
            if i - 15 >= 14 {
                val = val &+ ((i == 29) ? (sigma0(w[i - 15]) ^ 0x059C0B80) : sigma0(w[i - 15]))
            }
            w.append(val)
        }
        let w30 = sigma1(w[28]) &+ w[23] &+ sigma0(w[15]) &+ w[14] &+ kAdj &- kRound[14]
        w.append(w30)
        expandSchedule(&w, from: 31)
        let working0 = shaRounds(shaState, w, firstRound: 14)
        var state = (0..<8).map { shaInitial[$0] &+ working0[$0] }

        let totalLen = 57 + data.count
        var padded = Array(data[7...])
        padded.append(0x80)
        let padZeros = ((55 - totalLen) % 64 + 64) % 64
        padded.append(contentsOf: [UInt8](repeating: 0, count: padZeros))
        let bitLen = UInt64(totalLen) * 8
        for shift in stride(from: 56, through: 0, by: -8) {
            padded.append(UInt8((bitLen >> shift) & 0xFF))
        }
        for off in stride(from: 0, to: padded.count, by: 64) {
            var bw: [UInt32] = []
            bw.reserveCapacity(64)
            for j in stride(from: 0, to: 64, by: 4) {
                let word = (UInt32(padded[off + j]) << 24) |
                           (UInt32(padded[off + j + 1]) << 16) |
                           (UInt32(padded[off + j + 2]) << 8) |
                           UInt32(padded[off + j + 3])
                bw.append(word)
            }
            expandSchedule(&bw, from: 16)
            let wk = shaRounds(state, bw, firstRound: 0)
            state = (0..<8).map { state[$0] &+ wk[$0] }
        }
        var out: [UInt8] = []
        out.reserveCapacity(32)
        for v in state {
            out.append(UInt8((v >> 24) & 0xFF))
            out.append(UInt8((v >> 16) & 0xFF))
            out.append(UInt8((v >> 8) & 0xFF))
            out.append(UInt8(v & 0xFF))
        }
        return out
    }

    static func cs64Digest(_ data: [UInt8], digest: [UInt8]) -> (UInt32, UInt32) {
        let keyA: UInt32 = (UInt32(digest[0]) | (UInt32(digest[1]) << 8) | (UInt32(digest[2]) << 16) | (UInt32(digest[3]) << 24)) | 1
        let keyB: UInt32 = (UInt32(digest[4]) | (UInt32(digest[5]) << 8) | (UInt32(digest[6]) << 16) | (UInt32(digest[7]) << 24)) | 1
        let factorA = keyA &* 0x82893933
        let factorB = keyB &* 0x82893933

        var terms: [UInt32] = []
        var offsets: [UInt32] = []
        for (idx, pair) in cs64Coeff.enumerated() {
            terms.append(pair.0 &* ((idx % 2 == 0) ? factorA : factorB))
            offsets.append(pair.1)
        }
        var raw: [UInt8] = [0] + data
        while raw.count % 4 != 0 { raw.append(0) }
        var leWords: [UInt32] = []
        for i in stride(from: 0, to: raw.count, by: 4) {
            leWords.append(UInt32(raw[i]) | (UInt32(raw[i + 1]) << 8) | (UInt32(raw[i + 2]) << 16) | (UInt32(raw[i + 3]) << 24))
        }
        if leWords.count % 2 != 0 { leWords.append(0) }
        for (idx, word) in leWords.enumerated() {
            var term = word &* ((idx % 2 == 0) ? keyA : keyB)
            var offset = rol16(word) &* ((idx % 2 == 0) ? 0xEF0569FB : 0xC31713DB)
            if idx == 0 {
                term = term &+ (0xF2F90B1A &* factorA)
                offset = offset &+ 0x0B1A0000
            }
            terms.append(term)
            offsets.append(offset)
        }
        var swapAcc: UInt32 = 0
        var swapLast: UInt32 = 0
        var state: UInt32 = 0
        var acc: UInt32 = 0
        for i in stride(from: 0, to: terms.count, by: 2) {
            let x = terms[i], y = terms[i + 1]
            var t = rol16(offsets[i] &+ x)
            var q = t &* 0x76F50F34
            swapAcc = swapAcc &+ ((rol16(q) &* 0xC3EFEA97) &+ q)
            t = rol16(offsets[i + 1] &+ y)
            q = t &* 0x1881CE3C
            swapLast = (rol16(q) &* 0x35BD1EC9) &+ q
            swapAcc = swapAcc &+ swapLast

            state = (state &* keyA) &+ x
            state = rol16(state) &* 0xCF98B111
            state = rol16(state) &* 0x87085B9F
            state = rol16(state) &* 0x12CEB96D
            state = rol16(state) &* 0x257E1D83
            acc = acc &+ state
            t = (state &* keyB) &+ y
            t = rol16(t) &* 0xA27416F5
            t = rol16(t) &* 0xD38396FF
            state = rol16(rol16(t) &* 0x7C932B89) &* 0xBFA49F69
            acc = acc &+ state
        }
        return (swapLast ^ state, swapAcc ^ acc)
    }

    static func generateSecMsGecV2(clockSkew: Double = 0.0) -> String {
        var ticks = Date().timeIntervalSince1970 + clockSkew + winEpoch
        ticks -= ticks.truncatingRemainder(dividingBy: 300.0)
        ticks *= 1e7
        let str = String(format: "%.0f%@", ticks, token)
        let bytes = Array(str.utf8)
        let dig = shaDigest(bytes)
        let (c0, c1) = cs64Digest(bytes, digest: dig)
        let csBytes: [UInt8] = [
            UInt8(c0 & 0xFF), UInt8((c0 >> 8) & 0xFF), UInt8((c0 >> 16) & 0xFF), UInt8((c0 >> 24) & 0xFF),
            UInt8(c1 & 0xFF), UInt8((c1 >> 8) & 0xFF), UInt8((c1 >> 16) & 0xFF), UInt8((c1 >> 24) & 0xFF)
        ]
        let csHex = csBytes.map { String(format: "%02X", $0) }.joined()
        let shaHex = dig.map { String(format: "%02X", $0) }.joined()
        return "\(csHex)-\(shaHex)"
    }
}
