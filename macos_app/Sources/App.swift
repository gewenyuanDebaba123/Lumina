import Foundation
import AppKit
import WebKit
import CoreImage
import ImageIO
import Carbon
import UniformTypeIdentifiers

// MARK: - Native ABC Input Method Lock for Spelling Mode

final class InputMethodLock {
    static let shared = InputMethodLock()

    private var locked = false
    private var previousSourceID: String?
    private var isSwitching = false
    private var observer: NSObjectProtocol?

    private init() {
        let name = Notification.Name(kTISNotifySelectedKeyboardInputSourceChanged as String)
        observer = DistributedNotificationCenter.default().addObserver(
            forName: name,
            object: nil,
            queue: .main
        ) { [weak self] _ in
            guard let self = self, self.locked, !self.isSwitching, NSApp.isActive else { return }
            if !self.isCurrentSourceABC() {
                DispatchQueue.main.async { [weak self] in
                    self?.enforceABCIfLocked()
                }
            }
        }
    }

    func setLocked(_ enable: Bool) {
        DispatchQueue.main.async { [weak self] in
            guard let self = self else { return }
            if enable {
                if !self.locked {
                    self.previousSourceID = self.currentInputSourceID()
                }
                self.locked = true
                if NSApp.isActive {
                    self.selectABC()
                }
            } else {
                self.locked = false
                self.restorePrevious()
            }
        }
    }

    func handleAppWillResignActive() {
        DispatchQueue.main.async { [weak self] in
            guard let self = self, self.locked else { return }
            self.restorePrevious(clearSaved: false)
        }
    }

    func handleAppDidBecomeActive() {
        DispatchQueue.main.async { [weak self] in
            guard let self = self, self.locked else { return }
            self.selectABC()
        }
    }

    func unlockAndRestore() {
        if Thread.isMainThread {
            locked = false
            restorePrevious(clearSaved: true)
        } else {
            DispatchQueue.main.sync {
                locked = false
                restorePrevious(clearSaved: true)
            }
        }
    }

    private func enforceABCIfLocked() {
        guard locked, !isSwitching, NSApp.isActive else { return }
        if !isCurrentSourceABC() {
            selectABC()
        }
    }

    private func currentInputSourceID() -> String? {
        guard let cur = TISCopyCurrentKeyboardInputSource()?.takeRetainedValue(),
              let ptr = TISGetInputSourceProperty(cur, kTISPropertyInputSourceID) else {
            return nil
        }
        return Unmanaged<CFString>.fromOpaque(ptr).takeUnretainedValue() as String
    }

    private func isCurrentSourceABC() -> Bool {
        guard let cid = currentInputSourceID() else { return false }
        return cid == "com.apple.keylayout.ABC" || cid == "com.apple.keylayout.US"
    }

    private func selectABC() {
        guard !isSwitching else { return }
        if isCurrentSourceABC() { return }
        isSwitching = true
        defer { isSwitching = false }

        let candidates = ["com.apple.keylayout.ABC", "com.apple.keylayout.US"]
        for targetId in candidates {
            let filter = [kTISPropertyInputSourceID as String: targetId] as CFDictionary
            if let list = TISCreateInputSourceList(filter, false)?.takeRetainedValue() as? [TISInputSource],
               let src = list.first {
                TISSelectInputSource(src)
                return
            }
        }
        if let list = TISCreateASCIICapableInputSourceList()?.takeRetainedValue() as? [TISInputSource],
           let src = list.first {
            TISSelectInputSource(src)
        }
    }

    private func restorePrevious(clearSaved: Bool = true) {
        guard let prev = previousSourceID, !prev.isEmpty else {
            if clearSaved { previousSourceID = nil }
            return
        }
        if currentInputSourceID() == prev {
            if clearSaved { previousSourceID = nil }
            return
        }
        isSwitching = true
        defer {
            isSwitching = false
            if clearSaved { previousSourceID = nil }
        }
        let filter = [kTISPropertyInputSourceID as String: prev] as CFDictionary
        if let list = TISCreateInputSourceList(filter, false)?.takeRetainedValue() as? [TISInputSource],
           let src = list.first {
            TISSelectInputSource(src)
        }
    }
}

// MARK: - Native Pre-Blurred Wallpaper Cache (Zero live CSS blur per frame!)

final class WallpaperBlurCache {
    static let shared = WallpaperBlurCache()

    private let lock = NSLock()
    private var cache: [String: (data: Data, isLight: Bool)] = [:]
    private var catalogToneByFile: [String: Bool]? = nil
    private let ciContext = CIContext(options: [.useSoftwareRenderer: false])
    private let srgb = CGColorSpace(name: CGColorSpace.sRGB) ?? CGColorSpaceCreateDeviceRGB()

    private func explicitToneLocked(forFilename safeName: String) -> Bool? {
        if catalogToneByFile == nil {
            var map: [String: Bool] = [:]
            if let url = LuminaDB.resourceURL("wallpapers/wallpapers.json"),
               let data = try? Data(contentsOf: url),
               let arr = try? JSONSerialization.jsonObject(with: data) as? [[String: Any]] {
                for item in arr {
                    if let f = item["file"] as? String, let t = item["tone"] as? String {
                        map[(f as NSString).lastPathComponent] = (t == "light")
                    }
                }
            }
            catalogToneByFile = map
        }
        return catalogToneByFile?[safeName]
    }

    func isLight(forFilename name: String) -> Bool {
        return entry(forFilename: name)?.isLight ?? false
    }

    func entry(forFilename name: String) -> (data: Data, isLight: Bool)? {
        let safeName = (name as NSString).lastPathComponent
        guard !safeName.isEmpty else { return nil }

        lock.lock()
        if let hit = cache[safeName] {
            lock.unlock()
            return hit
        }
        let overrideTone = explicitToneLocked(forFilename: safeName)
        lock.unlock()

        guard let fileURL = LuminaDB.resourceURL("wallpapers/\(safeName)"),
              let imgSrc = CGImageSourceCreateWithURL(fileURL as CFURL, nil),
              let srcImage = CGImageSourceCreateImageAtIndex(imgSrc, 0, nil) else {
            return nil
        }

        let isLight = overrideTone ?? computeIsLight(srcImage)
        guard let pngData = renderBlurredPNG(srcImage, isLight: isLight) else {
            return nil
        }

        let item = (data: pngData, isLight: isLight)
        lock.lock()
        cache[safeName] = item
        lock.unlock()
        return item
    }

    private func computeIsLight(_ image: CGImage) -> Bool {
        let w = 32
        let h = 20
        let bytesPerRow = w * 4
        var pixels = [UInt8](repeating: 0, count: h * bytesPerRow)
        guard let ctx = CGContext(
            data: &pixels,
            width: w,
            height: h,
            bitsPerComponent: 8,
            bytesPerRow: bytesPerRow,
            space: srgb,
            bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue
        ) else {
            return false
        }
        ctx.interpolationQuality = .high
        let iw = CGFloat(image.width)
        let ih = CGFloat(image.height)
        let cropRect = CGRect(x: iw * 0.08, y: ih * 0.08, width: max(1, iw * 0.84), height: max(1, ih * 0.84))
        let drawImg = image.cropping(to: cropRect) ?? image
        ctx.draw(drawImg, in: CGRect(x: 0, y: 0, width: w, height: h))

        var sumY: Double = 0
        let count = w * h
        for i in 0..<count {
            let off = i * 4
            let r = Double(pixels[off])
            let g = Double(pixels[off + 1])
            let b = Double(pixels[off + 2])
            sumY += 0.299 * r + 0.587 * g + 0.114 * b
        }
        return (sumY / Double(max(1, count))) >= 138.0
    }

    private func renderBlurredPNG(_ image: CGImage, isLight: Bool) -> Data? {
        let sw = 320
        let sh = 200
        guard let smallCtx = CGContext(
            data: nil,
            width: sw,
            height: sh,
            bitsPerComponent: 8,
            bytesPerRow: sw * 4,
            space: srgb,
            bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue
        ) else {
            return nil
        }
        smallCtx.interpolationQuality = .high
        let iw = CGFloat(image.width)
        let ih = CGFloat(image.height)
        let cropRect = CGRect(x: iw * 0.04, y: ih * 0.04, width: max(1, iw * 0.92), height: max(1, ih * 0.92))
        let drawImg = image.cropping(to: cropRect) ?? image
        smallCtx.draw(drawImg, in: CGRect(x: 0, y: 0, width: sw, height: sh))
        guard let smallCG = smallCtx.makeImage() else { return nil }

        let extent = CGRect(x: 0, y: 0, width: sw, height: sh)
        let blurredCI = CIImage(cgImage: smallCG)
            .clampedToExtent()
            .applyingGaussianBlur(sigma: 32.0)
            .applyingFilter("CIColorControls", parameters: [
                kCIInputSaturationKey: isLight ? 1.36 : 1.30,
                kCIInputBrightnessKey: isLight ? 0.08 : -0.10
            ])
            .cropped(to: extent)

        guard let blurredCG = ciContext.createCGImage(blurredCI, from: extent, format: .RGBAh, colorSpace: srgb) else {
            return nil
        }

        let ow = 512
        let oh = 320
        guard let outCtx = CGContext(
            data: nil,
            width: ow,
            height: oh,
            bitsPerComponent: 8,
            bytesPerRow: ow * 4,
            space: srgb,
            bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue
        ) else {
            return nil
        }
        outCtx.interpolationQuality = .high
        outCtx.draw(blurredCG, in: CGRect(x: 0, y: 0, width: ow, height: oh))
        if isLight {
            outCtx.setFillColor(red: 1.0, green: 250/255.0, blue: 248/255.0, alpha: 0.14)
        } else {
            outCtx.setFillColor(red: 8/255.0, green: 12/255.0, blue: 22/255.0, alpha: 0.22)
        }
        outCtx.fill(CGRect(x: 0, y: 0, width: ow, height: oh))
        guard let finalCG = outCtx.makeImage() else { return nil }

        let rep = NSBitmapImageRep(cgImage: finalCG)
        return rep.representation(using: .png, properties: [:])
    }
}

// MARK: - Custom URL Scheme Handler (lumina://)

final class LuminaSchemeHandler: NSObject, WKURLSchemeHandler {
    func webView(_ webView: WKWebView, start urlSchemeTask: WKURLSchemeTask) {
        guard let url = urlSchemeTask.request.url else {
            urlSchemeTask.didFailWithError(NSError(domain: "Lumina", code: 400))
            return
        }
        let host = url.host ?? ""
        let relPath = url.path.trimmingCharacters(in: CharacterSet(charactersIn: "/"))

        var fileURL: URL?
        var memData: Data?
        var extraHeaders: [String: String] = [:]
        var mime = "application/octet-stream"

        if host == "app" {
            if relPath.hasPrefix("wallpapers/") {
                fileURL = LuminaDB.resourceURL(relPath)
                mime = relPath.lowercased().hasSuffix(".png") ? "image/png" : "image/jpeg"
            } else if relPath.hasPrefix("blur/") {
                let fname = String(relPath.dropFirst("blur/".count))
                if let entry = WallpaperBlurCache.shared.entry(forFilename: fname) {
                    memData = entry.data
                    mime = "image/png"
                    extraHeaders["X-Lumina-Tone"] = entry.isLight ? "light" : "dark"
                }
            } else if relPath.hasPrefix("audio/") {
                let safeName = (String(relPath.dropFirst("audio/".count)) as NSString).lastPathComponent
                let candidate = AudioEngine.shared.cacheDir.appendingPathComponent(safeName)
                if FileManager.default.fileExists(atPath: candidate.path) {
                    fileURL = candidate
                }
                mime = "audio/mpeg"
            } else {
                let target = relPath.isEmpty ? "index.html" : relPath
                fileURL = LuminaDB.resourceURL("ui/\(target)")
                if target.hasSuffix(".html") { mime = "text/html; charset=utf-8" }
                else if target.hasSuffix(".js") { mime = "application/javascript; charset=utf-8" }
                else if target.hasSuffix(".css") { mime = "text/css; charset=utf-8" }
                else if target.hasSuffix(".png") { mime = "image/png" }
            }
        } else if host == "wallpapers" {
            fileURL = LuminaDB.resourceURL("wallpapers/\(relPath)")
            mime = relPath.lowercased().hasSuffix(".png") ? "image/png" : "image/jpeg"
        } else if host == "audio" {
            let safeName = (relPath as NSString).lastPathComponent
            let candidate = AudioEngine.shared.cacheDir.appendingPathComponent(safeName)
            if FileManager.default.fileExists(atPath: candidate.path) {
                fileURL = candidate
            }
            mime = "audio/mpeg"
        }

        let resolvedData: Data?
        if let md = memData {
            resolvedData = md
        } else if let targetURL = fileURL {
            resolvedData = try? Data(contentsOf: targetURL)
        } else {
            resolvedData = nil
        }

        guard let data = resolvedData else {
            let resp = HTTPURLResponse(url: url, statusCode: 404, httpVersion: "HTTP/1.1", headerFields: [
                "Content-Type": "text/plain; charset=utf-8",
                "Access-Control-Allow-Origin": "*"
            ])!
            urlSchemeTask.didReceive(resp)
            urlSchemeTask.didReceive(Data("Not Found".utf8))
            urlSchemeTask.didFinish()
            return
        }

        let isStaticAsset = (host != "app") || relPath.hasPrefix("wallpapers/") || relPath.hasPrefix("blur/") || relPath.hasPrefix("audio/")
        var headers: [String: String] = [
            "Content-Type": mime,
            "Content-Length": "\(data.count)",
            "Access-Control-Allow-Origin": "*",
            "Cache-Control": isStaticAsset ? "public, max-age=86400" : "no-cache"
        ]
        for (k, v) in extraHeaders { headers[k] = v }
        let resp = HTTPURLResponse(url: url, statusCode: 200, httpVersion: "HTTP/1.1", headerFields: headers)!
        urlSchemeTask.didReceive(resp)
        urlSchemeTask.didReceive(data)
        urlSchemeTask.didFinish()
    }

    func webView(_ webView: WKWebView, stop urlSchemeTask: WKURLSchemeTask) {
        // Nothing async to cancel for local file reads.
    }
}

// MARK: - Main macOS Application Delegate & JS Bridge

final class LuminaAppDelegate: NSObject, NSApplicationDelegate, NSWindowDelegate, WKScriptMessageHandler, WKNavigationDelegate {
    var window: NSWindow!
    var webView: WKWebView!
    private var badgeTimer: Timer?
    private var lastActivePullAt: TimeInterval = 0

    func applicationDidFinishLaunching(_ notification: Notification) {
        setupMainMenu()
        setupWindowAndWebView()
        updateDockBadge()

        DispatchQueue.global(qos: .utility).async { [weak self] in
            let res = LuminaDB.shared.pullAndMergeFromCloudSync()
            if (res["merged"] as? Bool) == true {
                self?.hydrateUI()
            } else {
                self?.evalJS("window._bbOnSyncUpdated && window._bbOnSyncUpdated(\(self?.jsonStr(LuminaDB.shared.getSyncStatus()) ?? "{}"));")
            }
        }

        badgeTimer = Timer.scheduledTimer(withTimeInterval: 60.0, repeats: true) { [weak self] _ in
            self?.updateDockBadge()
        }
        NSApp.activate(ignoringOtherApps: true)
    }

    func applicationDidBecomeActive(_ notification: Notification) {
        InputMethodLock.shared.handleAppDidBecomeActive()
        let now = Date().timeIntervalSince1970
        guard now - lastActivePullAt >= 12.0 else { return }
        lastActivePullAt = now
        DispatchQueue.global(qos: .utility).async { [weak self] in
            let res = LuminaDB.shared.pullAndMergeFromCloudSync()
            if (res["merged"] as? Bool) == true {
                self?.hydrateUI()
            }
        }
    }

    func applicationWillResignActive(_ notification: Notification) {
        InputMethodLock.shared.handleAppWillResignActive()
    }

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool {
        return true
    }

    func applicationWillTerminate(_ notification: Notification) {
        InputMethodLock.shared.unlockAndRestore()
        AudioEngine.shared.stopPlayback()
        badgeTimer?.invalidate()
        LuminaDB.shared.pushToCloudSync(immediate: true)
    }

    func applicationShouldHandleReopen(_ sender: NSApplication, hasVisibleWindows flag: Bool) -> Bool {
        if !flag {
            window.makeKeyAndOrderFront(nil)
        }
        return true
    }

    // MARK: - Native Menu Bar (Enables ⌘C / ⌘V / ⌘A / ⌘Z inside WKWebView!)

    private func setupMainMenu() {
        let mainMenu = NSMenu()

        // App Menu
        let appMenuItem = NSMenuItem()
        mainMenu.addItem(appMenuItem)
        let appMenu = NSMenu()
        appMenu.addItem(withTitle: "关于 Lumina", action: #selector(NSApplication.orderFrontStandardAboutPanel(_:)), keyEquivalent: "")
        appMenu.addItem(NSMenuItem.separator())
        appMenu.addItem(withTitle: "隐藏 Lumina", action: #selector(NSApplication.hide(_:)), keyEquivalent: "h")
        let hideOthers = appMenu.addItem(withTitle: "隐藏其他", action: #selector(NSApplication.hideOtherApplications(_:)), keyEquivalent: "h")
        hideOthers.keyEquivalentModifierMask = [.command, .option]
        appMenu.addItem(withTitle: "全部显示", action: #selector(NSApplication.unhideAllApplications(_:)), keyEquivalent: "")
        appMenu.addItem(NSMenuItem.separator())
        appMenu.addItem(withTitle: "退出 Lumina", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
        appMenuItem.submenu = appMenu

        // Edit Menu (crucial for text inputs!)
        let editMenuItem = NSMenuItem()
        mainMenu.addItem(editMenuItem)
        let editMenu = NSMenu(title: "编辑")
        editMenu.addItem(withTitle: "撤销", action: Selector(("undo:")), keyEquivalent: "z")
        editMenu.addItem(withTitle: "重做", action: Selector(("redo:")), keyEquivalent: "Z")
        editMenu.addItem(NSMenuItem.separator())
        editMenu.addItem(withTitle: "剪切", action: #selector(NSText.cut(_:)), keyEquivalent: "x")
        editMenu.addItem(withTitle: "拷贝", action: #selector(NSText.copy(_:)), keyEquivalent: "c")
        editMenu.addItem(withTitle: "粘贴", action: #selector(NSText.paste(_:)), keyEquivalent: "v")
        editMenu.addItem(withTitle: "全选", action: #selector(NSText.selectAll(_:)), keyEquivalent: "a")
        editMenuItem.submenu = editMenu

        // Window Menu
        let winMenuItem = NSMenuItem()
        mainMenu.addItem(winMenuItem)
        let winMenu = NSMenu(title: "窗口")
        winMenu.addItem(withTitle: "最小化", action: #selector(NSWindow.performMiniaturize(_:)), keyEquivalent: "m")
        winMenu.addItem(withTitle: "缩放", action: #selector(NSWindow.performZoom(_:)), keyEquivalent: "")
        winMenu.addItem(withTitle: "关闭窗口", action: #selector(NSWindow.performClose(_:)), keyEquivalent: "w")
        winMenuItem.submenu = winMenu

        NSApp.mainMenu = mainMenu
        NSApp.windowsMenu = winMenu
    }

    private func setupWindowAndWebView() {
        let config = WKWebViewConfiguration()
        config.setURLSchemeHandler(LuminaSchemeHandler(), forURLScheme: "lumina")
        config.userContentController.add(self, name: "lumina")
        config.preferences.setValue(true, forKey: "developerExtrasEnabled")
        if #available(macOS 10.12, *) {
            config.mediaTypesRequiringUserActionForPlayback = []
        }

        let rect = NSRect(x: 0, y: 0, width: 1180, height: 760)
        window = NSWindow(
            contentRect: rect,
            styleMask: [.titled, .closable, .miniaturizable, .resizable, .fullSizeContentView],
            backing: .buffered,
            defer: false
        )
        window.title = "Lumina"
        window.titleVisibility = .hidden
        window.titlebarAppearsTransparent = true
        window.isMovableByWindowBackground = false
        window.minSize = NSSize(width: 880, height: 600)
        window.backgroundColor = NSColor(red: 14/255.0, green: 19/255.0, blue: 29/255.0, alpha: 1.0)
        window.appearance = NSAppearance(named: .darkAqua)
        window.delegate = self
        window.center()
        window.setFrameAutosaveName("LuminaMainWindowV1")

        webView = WKWebView(frame: window.contentView!.bounds, configuration: config)
        webView.autoresizingMask = [.width, .height]
        webView.navigationDelegate = self
        if #available(macOS 12.0, *) {
            webView.underPageBackgroundColor = NSColor(red: 14/255.0, green: 19/255.0, blue: 29/255.0, alpha: 1.0)
        }

        window.contentView?.addSubview(webView)
        window.makeKeyAndOrderFront(nil)

        if let appURL = URL(string: "lumina://app/index.html") {
            webView.load(URLRequest(url: appURL))
        }
    }

    func updateDockBadge() {
        DispatchQueue.global(qos: .utility).async {
            let count = LuminaDB.shared.getUnfinishedBadgeCount()
            DispatchQueue.main.async {
                NSApp.dockTile.badgeLabel = count > 0 ? "\(count)" : nil
                NSApp.dockTile.display()
            }
        }
    }

    // MARK: - JS Evaluation Helper

    private func evalJS(_ js: String) {
        DispatchQueue.main.async { [weak self] in
            self?.webView?.evaluateJavaScript(js, completionHandler: nil)
        }
    }

    private func jsonStr(_ obj: Any) -> String {
        guard let data = try? JSONSerialization.data(withJSONObject: obj, options: []),
              let str = String(data: data, encoding: .utf8) else {
            return "{}"
        }
        return str
    }

    private func jsStringLiteral(_ s: String) -> String {
        if let d = try? JSONSerialization.data(withJSONObject: [s], options: []),
           let arr = String(data: d, encoding: .utf8),
           arr.count >= 2 {
            return String(arr.dropFirst().dropLast())
        }
        return "\"\""
    }

    private func toast(_ msg: String) {
        evalJS("window.bbToast && window.bbToast(\(jsStringLiteral(msg)));")
    }

    private func hydrateUI() {
        DispatchQueue.global(qos: .userInitiated).async {
            let payload = LuminaDB.shared.getFullAppPayload()
            let js = "window._bbHydrate && window._bbHydrate(\(self.jsonStr(payload)));"
            self.evalJS(js)
            self.updateDockBadge()
        }
    }

    // MARK: - WKScriptMessageHandler (window.pycmd bridge)

    func userContentController(_ userContentController: WKUserContentController, didReceive message: WKScriptMessage) {
        guard let raw = message.body as? String, raw.hasPrefix("bubei:") else { return }
        handleCommand(raw)
    }

    private func handleCommand(_ msg: String) {
        let rest = String(msg.dropFirst("bubei:".count))
        let parts = rest.split(separator: ":", maxSplits: 2, omittingEmptySubsequences: false).map(String.init)
        let cmd = parts.first ?? ""
        let arg1 = parts.count > 1 ? parts[1] : ""
        let arg2 = parts.count > 2 ? parts[2] : ""
        let fullArg = parts.count > 1 ? String(rest.dropFirst(cmd.count + 1)) : ""

        switch cmd {
        case "init_state", "refresh_home":
            if cmd == "refresh_home" { AudioEngine.shared.stopPlayback() }
            hydrateUI()

        // ---- Study Rounds ----
        case "start_round":
            let mode = (arg1 == "review") ? "review" : "learn"
            DispatchQueue.global(qos: .userInitiated).async {
                let payload = LuminaDB.shared.fetchRoundPayload(mode: mode)
                self.evalJS("window._bbOnRoundLoaded && window._bbOnRoundLoaded(\(self.jsonStr(payload)));")
            }

        case "start_custom_round":
            if let decoded = fullArg.removingPercentEncoding,
               let d = decoded.data(using: .utf8),
               let cids = try? JSONSerialization.jsonObject(with: d) as? [Int] {
                DispatchQueue.global(qos: .userInitiated).async {
                    let payload = LuminaDB.shared.fetchRoundPayload(mode: "review", customCids: cids)
                    self.evalJS("window._bbOnRoundLoaded && window._bbOnRoundLoaded(\(self.jsonStr(payload)));")
                }
            }

        case "start_custom_spelling":
            if let decoded = fullArg.removingPercentEncoding,
               let d = decoded.data(using: .utf8),
               let cids = try? JSONSerialization.jsonObject(with: d) as? [Int] {
                DispatchQueue.global(qos: .userInitiated).async {
                    let cards = LuminaDB.shared.fetchCardsByIds(cids)
                    let st = LuminaDB.shared.loadState()
                    let payload: [String: Any] = [
                        "ok": !cards.isEmpty,
                        "cards": cards,
                        "accent": (st["accent"] as? String) ?? "us",
                        "auto_audio": (st["auto_audio"] as? Bool) ?? true
                    ]
                    self.evalJS("window._bbOnCustomSpellingLoaded && window._bbOnCustomSpellingLoaded(\(self.jsonStr(payload)));")
                }
            }

        case "commit_round_card":
            if let decoded = fullArg.removingPercentEncoding,
               let d = decoded.data(using: .utf8),
               let obj = try? JSONSerialization.jsonObject(with: d) as? [String: Any] {
                let cid = (obj["cid"] as? Int) ?? 0
                let ease = (obj["ease"] as? Int) ?? 3
                let elapsed = (obj["elapsed_ms"] as? Int) ?? 4000
                DispatchQueue.global(qos: .userInitiated).async {
                    let res = LuminaDB.shared.commitRoundCard(cid: cid, ease: ease, durationMs: elapsed)
                    self.evalJS("window._bbOnCardCommitted && window._bbOnCardCommitted(\(self.jsonStr(res)));")
                    self.updateDockBadge()
                }
            }

        case "master_round_card":
            if let cid = Int(arg1) {
                DispatchQueue.global(qos: .userInitiated).async {
                    let res = LuminaDB.shared.masterCard(cid: cid)
                    self.evalJS("window._bbOnCardCommitted && window._bbOnCardCommitted(\(self.jsonStr(res)));")
                    self.updateDockBadge()
                }
            }

        case "toggle_master":
            if let cid = Int(arg1) {
                DispatchQueue.global(qos: .userInitiated).async {
                    let isM = LuminaDB.shared.toggleMasterCard(cid: cid)
                    self.toast(isM ? "已标熟，后续不再安排复习" : "已取消标熟")
                    self.hydrateUI()
                }
            }

        case "save_round_state":
            if let decoded = fullArg.removingPercentEncoding,
               let d = decoded.data(using: .utf8),
               let snap = try? JSONSerialization.jsonObject(with: d) as? [String: Any] {
                let did = (snap["did"] as? Int) ?? ((LuminaDB.shared.getDeckSummary()["did"] as? Int) ?? 0)
                let mode = (snap["mode"] as? String) == "review" ? "review" : "learn"
                DispatchQueue.global(qos: .utility).async {
                    LuminaDB.shared.saveActiveRound(did: did, mode: mode, data: snap)
                }
            }

        case "clear_round_state":
            if let did = Int(arg1) {
                let mode = (arg2 == "review") ? "review" : "learn"
                DispatchQueue.global(qos: .utility).async {
                    LuminaDB.shared.saveActiveRound(did: did, mode: mode, data: nil)
                }
            }

        // ---- Real Study & Review Duration Tracking ----
        case "add_study_time":
            if let secs = Int(arg1), secs > 0 {
                DispatchQueue.global(qos: .utility).async {
                    LuminaDB.shared.addStudySeconds(secs)
                    let stats = LuminaDB.shared.getStudyStats()
                    self.evalJS("window._bbOnStatsUpdated && window._bbOnStatsUpdated(\(self.jsonStr(stats)));")
                }
            }

        // ---- Built-in Wordbooks & Deck Management ----
        case "install_wordbook":
            let bid = arg1.trimmingCharacters(in: .whitespacesAndNewlines)
            guard !bid.isEmpty else { return }
            DispatchQueue.global(qos: .userInitiated).async {
                let res = LuminaDB.shared.installBuiltinWordbook(bookId: bid)
                let ok = (res["ok"] as? Bool) ?? false
                let title = (res["title"] as? String) ?? bid
                if ok {
                    let already = (res["already"] as? Bool) ?? false
                    self.toast(already ? "已切换到「\(title)」" : "已添加词书「\(title)」✓")
                    self.hydrateUI()
                } else {
                    self.toast((res["error"] as? String) ?? "词书加载失败")
                }
                self.evalJS("window._bbOnWordbookInstalled && window._bbOnWordbookInstalled(\(self.jsonStr(res)));")
            }

        case "select_deck":
            if let did = Int(arg1) {
                LuminaDB.shared.selectDeck(did: did)
                hydrateUI()
            }

        case "delete_deck":
            if let did = Int(arg1) {
                _ = LuminaDB.shared.deleteDeck(did: did)
                toast("已移除词书")
                hydrateUI()
            }

        case "set_per_day":
            if let n = Int(arg1) {
                let did = (LuminaDB.shared.getDeckSummary()["did"] as? Int) ?? 0
                if did > 0 {
                    LuminaDB.shared.setPerDay(did: did, perDay: n)
                    hydrateUI()
                }
            }

        // ---- Audio ----
        case "speak":
            let text = fullArg.removingPercentEncoding ?? fullArg
            let accent = (LuminaDB.shared.loadState()["accent"] as? String) ?? "us"
            AudioEngine.shared.speak(text, accent: accent)

        case "speak_seq":
            if let decoded = fullArg.removingPercentEncoding,
               let d = decoded.data(using: .utf8),
               let arr = try? JSONSerialization.jsonObject(with: d) as? [String] {
                let accent = (LuminaDB.shared.loadState()["accent"] as? String) ?? "us"
                AudioEngine.shared.speakSequence(arr, accent: accent)
            }

        case "stop_audio":
            AudioEngine.shared.stopPlayback()

        case "ime_lock":
            InputMethodLock.shared.setLocked(arg1 == "1")

        // ---- Authoritative Pull-Down Search & Dictionary ----
        case "dict_search":
            let q = (fullArg.removingPercentEncoding ?? fullArg).trimmingCharacters(in: .whitespacesAndNewlines)
            DispatchQueue.global(qos: .userInitiated).async {
                let local = LuminaDB.shared.getVocabList()
                let res = DictAndImporter.shared.searchDictionary(query: q, localVocab: local)
                self.evalJS("window._bbOnDictSearchResult && window._bbOnDictSearchResult(\(self.jsonStr(res)));")
            }

        case "dict_detail":
            if let decoded = fullArg.removingPercentEncoding,
               let d = decoded.data(using: .utf8),
               let req = try? JSONSerialization.jsonObject(with: d) as? [String: Any],
               let word = req["word"] as? String, !word.isEmpty {
                let target = (req["target"] as? String) ?? "syn"
                DispatchQueue.global(qos: .userInitiated).async {
                    let detail = DictAndImporter.shared.lookupWordDetail(word, useNetwork: true)
                    let cb = (target == "syn") ? "_bbOnSynDetail" : "_bbOnSearchDetail"
                    self.evalJS("window.\(cb) && window.\(cb)(\(self.jsStringLiteral(word)), \(self.jsonStr(detail)));")
                }
            }

        case "dict_add_word":
            if let decoded = fullArg.removingPercentEncoding,
               let d = decoded.data(using: .utf8),
               let item = try? JSONSerialization.jsonObject(with: d) as? [String: Any],
               let word = item["word"] as? String, !word.isEmpty {
                DispatchQueue.global(qos: .userInitiated).async {
                    let detail = DictAndImporter.shared.lookupWordDetail(word, useNetwork: true)
                    var merged = item
                    for (k, v) in detail {
                        if let s = v as? String, !s.isEmpty { merged[k] = s }
                        else if let a = v as? [Any], !a.isEmpty { merged[k] = a }
                    }
                    merged["word"] = (detail["word"] as? String).flatMap { $0.isEmpty ? nil : $0 } ?? word
                    let res = LuminaDB.shared.addWordToActiveDeck(merged, starred: true)
                    let existed = (res["existed"] as? Bool) ?? false
                    self.toast(existed ? "「\(word)」已在当前词书中（已标星）" : "已将「\(word)」加入当前词书 ★")
                    let accent = (LuminaDB.shared.loadState()["accent"] as? String) ?? "us"
                    AudioEngine.shared.precacheAsync([(word, (merged["example_en"] as? String) ?? "")], accent: accent)
                    self.hydrateUI()
                }
            }

        case "save_search_history":
            if let decoded = fullArg.removingPercentEncoding,
               let d = decoded.data(using: .utf8),
               let item = try? JSONSerialization.jsonObject(with: d) as? [String: Any],
               let w = item["word"] as? String, !w.isEmpty {
                _ = LuminaDB.shared.updateState { st in
                    var hist = (st["search_history"] as? [[String: Any]] ?? []).filter {
                        (($0["word"] as? String) ?? "").lowercased() != w.lowercased()
                    }
                    hist.insert([
                        "word": w,
                        "ipa": (item["ipa"] as? String) ?? "",
                        "pos": (item["pos"] as? String) ?? "",
                        "meaning": String(((item["meaning"] as? String) ?? "").prefix(100))
                    ], at: 0)
                    st["search_history"] = Array(hist.prefix(20))
                }
            }

        case "clear_search_history":
            _ = LuminaDB.shared.updateState { $0["search_history"] = [[String: Any]]() }

        // ---- Smart File / Photo OCR Importer ----
        case "ai_pick_file":
            DispatchQueue.main.async { [weak self] in
                let panel = NSOpenPanel()
                panel.title = "选择词表文件或照片（图片 / PDF / Word / TXT / CSV）"
                panel.canChooseFiles = true
                panel.canChooseDirectories = false
                panel.allowsMultipleSelection = false
                panel.allowedContentTypes = [
                    .png, .jpeg, .heic, .tiff, .bmp, .pdf, .plainText, .commaSeparatedText,
                    UTType(filenameExtension: "webp") ?? .image,
                    UTType(filenameExtension: "docx") ?? .data,
                    UTType(filenameExtension: "md") ?? .plainText
                ]
                if panel.runModal() == .OK, let url = panel.url {
                    let path = url.path
                    let name = url.lastPathComponent
                    self?.evalJS("window._bbOnFilePicked && window._bbOnFilePicked(\(self?.jsStringLiteral(path) ?? "\"\""), \(self?.jsStringLiteral(name) ?? "\"\""));")
                }
            }

        case "ai_extract":
            if let decoded = fullArg.removingPercentEncoding,
               let d = decoded.data(using: .utf8),
               let req = try? JSONSerialization.jsonObject(with: d) as? [String: Any] {
                let fp = req["file_path"] as? String
                let pasted = (req["text"] as? String) ?? ""
                DispatchQueue.global(qos: .userInitiated).async {
                    let out = DictAndImporter.shared.extractFromFileOrText(filePath: fp, pastedText: pasted)
                    self.evalJS("window._bbOnAiExtractDone && window._bbOnAiExtractDone(\(out.ok ? "true" : "false"), \(self.jsonStr(out.entries)), \(self.jsStringLiteral(out.msg)));")
                }
            }

        case "ai_commit_import":
            if let decoded = fullArg.removingPercentEncoding,
               let d = decoded.data(using: .utf8),
               let req = try? JSONSerialization.jsonObject(with: d) as? [String: Any] {
                let deckName = (req["deck_name"] as? String) ?? "自定义导入词书"
                let entries = (req["entries"] as? [[String: Any]]) ?? []
                DispatchQueue.global(qos: .userInitiated).async {
                    let res = LuminaDB.shared.createCustomDeck(name: deckName, entries: entries)
                    let ok = (res["ok"] as? Bool) ?? false
                    let added = (res["added"] as? Int) ?? 0
                    if ok {
                        let accent = (LuminaDB.shared.loadState()["accent"] as? String) ?? "us"
                        let pairs: [(String, String)] = entries.prefix(20).map {
                            (($0["word"] as? String) ?? "", ($0["example_en"] as? String) ?? "")
                        }
                        AudioEngine.shared.precacheAsync(pairs, accent: accent)
                        self.toast("已创建词书「\(deckName)」· 共导入 \(added) 词 ✓")
                        self.hydrateUI()
                    } else {
                        self.toast((res["error"] as? String) ?? "导入失败")
                    }
                }
            }

        case "ai_save_cfg":
            if let decoded = fullArg.removingPercentEncoding,
               let d = decoded.data(using: .utf8),
               let cfg = try? JSONSerialization.jsonObject(with: d) as? [String: Any] {
                _ = LuminaDB.shared.updateState { st in
                    if let p = cfg["provider"] as? String { st["ai_provider"] = p }
                    if let m = cfg["model"] as? String { st["ai_model"] = m }
                    if let k = cfg["api_key"] as? String { st["ai_api_key"] = k }
                    if let b = cfg["base_url"] as? String { st["ai_base_url"] = b }
                }
            }

        // ---- Stars, Notes, Checkin ----
        case "toggle_star":
            if let cid = Int(arg1) {
                _ = LuminaDB.shared.toggleStar(cid: cid)
            }

        case "save_note":
            if let cid = Int(arg1) {
                let noteText = arg2.removingPercentEncoding ?? arg2
                LuminaDB.shared.saveNote(cid: cid, note: noteText)
            }

        case "checkin":
            let stats = LuminaDB.shared.recordCheckinToday()
            evalJS("window._bbOnStatsUpdated && window._bbOnStatsUpdated(\(jsonStr(stats)));")

        // ---- Wallpapers & Preferences ----
        case "set_wallpaper":
            let wid = arg1.trimmingCharacters(in: .whitespacesAndNewlines)
            if !wid.isEmpty {
                _ = LuminaDB.shared.updateState { $0["wallpaper"] = wid }
            }

        case "refresh_wallpapers":
            DispatchQueue.global(qos: .userInitiated).async {
                let res = LuminaDB.shared.refreshWallpapers()
                self.evalJS("window._bbOnWallpapersRefreshed && window._bbOnWallpapersRefreshed(\(self.jsonStr(res)));")
            }

        case "set_accent":
            _ = LuminaDB.shared.updateState { $0["accent"] = (arg1 == "uk") ? "uk" : "us" }

        case "set_font_size":
            let fs = ["sm", "md", "lg"].contains(arg1) ? arg1 : "md"
            _ = LuminaDB.shared.updateState { $0["font_size"] = fs }

        case "set_round_size":
            if let n = Int(arg1), [10, 15, 20].contains(n) {
                _ = LuminaDB.shared.updateState { $0["round_size"] = n }
            }

        case "toggle_auto_audio":
            _ = LuminaDB.shared.updateState { $0["auto_audio"] = (arg1 == "1") }

        case "toggle_auto_example_audio":
            _ = LuminaDB.shared.updateState { $0["auto_example_audio"] = (arg1 == "1") }

        case "toggle_post_review_spelling":
            _ = LuminaDB.shared.updateState { $0["post_review_spelling"] = (arg1 == "1") }

        case "record_spelling_skip":
            _ = LuminaDB.shared.updateState { st in
                st["spelling_skip_count"] = ((st["spelling_skip_count"] as? Int) ?? 0) + 1
            }

        case "mark_spelling_nudge_shown":
            _ = LuminaDB.shared.updateState { $0["spelling_nudge_shown"] = true }

        case "dismiss_learn_dots_tip":
            _ = LuminaDB.shared.updateState { $0["learn_dots_tip_dismissed"] = true }

        // ---- Cloud Folder Auto-Sync & Local Backup / Vocab Export ----
        case "sync_now":
            DispatchQueue.global(qos: .userInitiated).async { [weak self] in
                let res = LuminaDB.shared.pullAndMergeFromCloudSync(force: true)
                let ok = (res["ok"] as? Bool) ?? false
                let merged = (res["merged"] as? Bool) ?? false
                let act = (res["action"] as? String) ?? ""
                let prov = (res["provider"] as? String) ?? "云盘"
                if ok {
                    if act == "empty_cloud" {
                        self?.toast("云盘中暂无词书数据，请先在已有数据的 Mac 上打开新版 Lumina 同步")
                    } else if act == "seeded" {
                        self?.toast("已将本机词书与进度上传至 \(prov) ✓")
                    } else if merged {
                        self?.toast("已从 \(prov) 同步词书与进度 ✓")
                    } else {
                        self?.toast("已通过 \(prov) 完成双向同步 ✓")
                    }
                    self?.hydrateUI()
                } else if act == "icloud_downloading" {
                    self?.toast("iCloud 文件正在下载中，请稍候几秒再点「立即同步」")
                } else {
                    self?.toast("同步未开启或云盘目录不可达，请检查设置")
                }
            }

        case "pick_sync_dir":
            DispatchQueue.main.async { [weak self] in
                let panel = NSOpenPanel()
                panel.title = "选择云盘同步目录（iCloud Drive / Google Drive / 任意同步文件夹）"
                panel.canChooseFiles = false
                panel.canChooseDirectories = true
                panel.canCreateDirectories = true
                panel.allowsMultipleSelection = false
                let curDir = LuminaDB.shared.getSyncStatus()["dir"] as? String ?? ""
                if !curDir.isEmpty {
                    panel.directoryURL = URL(fileURLWithPath: curDir)
                }
                if panel.runModal() == .OK, let url = panel.url {
                    var target = url
                    if target.lastPathComponent != "Lumina" {
                        let sub = target.appendingPathComponent("Lumina", isDirectory: true)
                        if !FileManager.default.fileExists(atPath: target.appendingPathComponent("lumina-sync.sqlite").path) {
                            target = sub
                        }
                    }
                    LuminaDB.shared.setSyncDir(target.path)
                    DispatchQueue.global(qos: .userInitiated).async {
                        _ = LuminaDB.shared.pullAndMergeFromCloudSync(force: true)
                        let prov = LuminaDB.shared.detectProviderName(for: target.path)
                        self?.toast("同步目录已切换至 \(prov)/\(target.lastPathComponent) ✓")
                        self?.hydrateUI()
                    }
                }
            }

        case "toggle_sync":
            let enabled = (arg1 == "1")
            LuminaDB.shared.setSyncEnabled(enabled)
            if enabled {
                DispatchQueue.global(qos: .userInitiated).async { [weak self] in
                    _ = LuminaDB.shared.pullAndMergeFromCloudSync(force: true)
                    self?.hydrateUI()
                }
            } else {
                hydrateUI()
            }

        case "export_backup":
            DispatchQueue.main.async { [weak self] in
                guard let data = LuminaDB.shared.exportBackupData() else {
                    self?.toast("导出备份失败")
                    return
                }
                let panel = NSSavePanel()
                panel.title = "导出 Lumina 学习数据备份"
                let df = DateFormatter()
                df.dateFormat = "yyyyMMdd"
                panel.nameFieldStringValue = "Lumina-backup-\(df.string(from: Date())).sqlite"
                if panel.runModal() == .OK, let url = panel.url {
                    do {
                        try data.write(to: url, options: .atomic)
                        self?.toast("学习数据已备份到 \(url.lastPathComponent) ✓")
                    } catch {
                        self?.toast("保存备份失败")
                    }
                }
            }

        case "import_backup":
            DispatchQueue.main.async { [weak self] in
                let panel = NSOpenPanel()
                panel.title = "选择 Lumina 备份文件 (.sqlite)"
                panel.canChooseFiles = true
                panel.allowsMultipleSelection = false
                if panel.runModal() == .OK, let url = panel.url {
                    if LuminaDB.shared.importBackupFile(from: url) {
                        LuminaDB.shared.scheduleCloudPush()
                        self?.toast("备份已恢复 ✓")
                        self?.hydrateUI()
                    } else {
                        self?.toast("无效的 Lumina 备份文件")
                    }
                }
            }

        case "export_vocab":
            if let decoded = fullArg.removingPercentEncoding,
               let d = decoded.data(using: .utf8),
               let obj = try? JSONSerialization.jsonObject(with: d) as? [String: Any],
               let text = obj["text"] as? String {
                let filename = (obj["filename"] as? String) ?? "Lumina-vocab.txt"
                DispatchQueue.main.async { [weak self] in
                    let panel = NSSavePanel()
                    panel.title = "导出单词本"
                    panel.nameFieldStringValue = filename
                    if panel.runModal() == .OK, let url = panel.url {
                        do {
                            try text.write(to: url, atomically: true, encoding: .utf8)
                            self?.toast("已导出到 \(url.lastPathComponent) ✓")
                        } catch {
                            self?.toast("导出失败")
                        }
                    }
                }
            }

        default:
            break
        }
    }
}

// MARK: - Entry Point

@main
enum LuminaMain {
    static func main() {
        let app = NSApplication.shared
        app.setActivationPolicy(.regular)
        let delegate = LuminaAppDelegate()
        app.delegate = delegate
        app.run()
    }
}
