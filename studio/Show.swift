import AppKit
import CryptoKit
import Foundation
import zlib

let manager = FileManager.default
let app = Bundle.main.bundleURL
let folder = app.deletingLastPathComponent()
let verifyOnly = CommandLine.arguments.contains("--verify")

func failure(_ message: String) -> NSError {
    NSError(domain: "Show", code: 1, userInfo: [NSLocalizedDescriptionKey: message])
}

func checksum(_ url: URL) throws -> String {
    let file = try FileHandle(forReadingFrom: url)
    defer { try? file.close() }
    var digest = SHA256()
    while let data = try file.read(upToCount: 1024 * 1024), !data.isEmpty {
        digest.update(data: data)
    }
    return digest.finalize().map { String(format: "%02x", $0) }.joined()
}

func confirm(_ title: String, _ text: String, _ action: String, cancel: Bool = true) -> Bool {
    NSApplication.shared.setActivationPolicy(.regular)
    NSApplication.shared.activate(ignoringOtherApps: true)
    let alert = NSAlert()
    alert.messageText = title
    alert.informativeText = text
    alert.addButton(withTitle: action)
    if cancel { alert.addButton(withTitle: "Cancel") }
    return alert.runModal() == .alertFirstButtonReturn
}

func localProject(_ url: URL, _ xmlSize: Int) throws -> URL {
    if xmlSize == 0 { return url }
    let packed = [UInt8](try Data(contentsOf: url))
    var xml = [UInt8](repeating: 0, count: xmlSize)
    var size = uLongf(xml.count)
    let status = packed.withUnsafeBytes { raw in
        uncompress(&xml, &size, raw.baseAddress!.advanced(by: 3).assumingMemoryBound(to: UInt8.self),
                   uLong(packed.count - 3))
    }
    guard status == Z_OK && size == xmlSize else { throw failure("Cannot read the Magic project.") }
    let doc = try XMLDocument(data: Data(xml), options: [.nodePreserveWhitespace])
    for node in try doc.nodes(forXPath: "//Node/@isfFilename") {
        guard let path = node.stringValue, path.hasPrefix("Shaders/") else {
            throw failure("Invalid shader path.")
        }
        node.stringValue = folder.appendingPathComponent(path).path
    }
    let output = doc.xmlData
    var length = compressBound(uLong(output.count))
    var bytes = [UInt8](repeating: 0, count: Int(length))
    let result = output.withUnsafeBytes { raw in
        compress2(&bytes, &length, raw.bindMemory(to: UInt8.self).baseAddress!, uLong(output.count), 9)
    }
    guard result == Z_OK else { throw failure("Cannot save local shader paths.") }
    let directory = manager.temporaryDirectory.appendingPathComponent(UUID().uuidString)
    try manager.createDirectory(at: directory, withIntermediateDirectories: true)
    let target = directory.appendingPathComponent(url.lastPathComponent)
    try (Data(packed.prefix(3)) + Data(bytes.prefix(Int(length)))).write(to: target, options: .atomic)
    return target
}

func startBlender(_ scene: String) throws {
    let blender = URL(fileURLWithPath: "/Applications/Blender.app")
    guard let bundle = Bundle(url: blender), let exe = bundle.executableURL,
          let version = bundle.infoDictionary?["CFBundleShortVersionString"] as? String,
          version.hasPrefix("5.3") else {
        throw failure("Install Blender 5.3 with syphon-python and PyObjC in Applications.")
    }
    let process = Process()
    process.executableURL = exe
    process.currentDirectoryURL = folder
    process.arguments = ["--enable-autoexec", folder.appendingPathComponent(scene).path]
    try process.run()
    let deadline = Date().addingTimeInterval(90)
    var lastFrame: Int?
    while process.isRunning && Date() < deadline {
        if let data = try? Data(contentsOf: URL(string: "http://127.0.0.1:9210/api/state")!),
           let state = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
           state["playing"] as? Bool == true,
           let sender = state["syphon"] as? [String: Any], let frames = sender["frames"] as? Int {
            if let previous = lastFrame, frames > previous { return }
            lastFrame = frames
        }
        RunLoop.current.run(until: Date().addingTimeInterval(0.25))
    }
    throw failure("Blender did not send frames. Check the scene page on port 9210 and the Syphon installation.")
}

func launch() throws {
    let manifest = folder.appendingPathComponent("show.json")
    let seal = try String(contentsOf: app.appendingPathComponent("Contents/Resources/sha256"), encoding: .utf8)
    guard try checksum(manifest) == seal else { throw failure("The show manifest changed. Restore the original folder.") }
    guard let show = try JSONSerialization.jsonObject(with: Data(contentsOf: manifest)) as? [String: Any],
          let paths = show["files"] as? [String: String],
          let project = show["project"] as? String, paths[project] != nil,
          let title = show["title"] as? String, let needs = show["needs"] as? [String],
          let slots = show["slots"] as? [String], let xmlSize = show["xmlSize"] as? Int
    else { throw failure("Cannot read the show manifest.") }
    for (path, expected) in paths {
        let url = folder.appendingPathComponent(path)
        guard url.resolvingSymlinksInPath().path.hasPrefix(folder.resolvingSymlinksInPath().path + "/"),
              manager.fileExists(atPath: url.path) else { throw failure("Missing file: \(path)") }
        guard try checksum(url) == expected else { throw failure("Changed file: \(path)") }
    }
    let hostURL = folder.appendingPathComponent("Runtime/MacOS/three-host")
    if !slots.isEmpty && !manager.isExecutableFile(atPath: hostURL.path) {
        throw failure("The scene host is not executable.")
    }
    let meterPath = "Runtime/MacOS/borg-meter"
    let hasMeter = paths[meterPath] != nil
    let meterURL = folder.appendingPathComponent(meterPath)
    if hasMeter && !manager.isExecutableFile(atPath: meterURL.path) {
        throw failure("The BlackHole meter is not executable.")
    }
    if verifyOnly {
        print("Verified \(paths.count) files for \(title).")
        if CommandLine.arguments.contains("--resolve") {
            print(try localProject(folder.appendingPathComponent(project), xmlSize).path)
        }
        return
    }

    let workspace = NSWorkspace.shared
    let identifier = "com.magicmusicvisuals.magic"
    guard let magic = workspace.urlForApplication(withBundleIdentifier: identifier),
          let version = Bundle(url: magic)?.infoDictionary?["CFBundleShortVersionString"] as? String,
          version.split(separator: ".").first == "3" else {
        throw failure("Install Magic 3 on this Mac before starting the show.")
    }
    guard NSRunningApplication.runningApplications(withBundleIdentifier: identifier).isEmpty else {
        throw failure("Save your work and close Magic first. The project in Magic was left open.")
    }
    let scene = show["blend"] as? String ?? ""
    if !scene.isEmpty || !slots.isEmpty {
        let running = workspace.runningApplications.compactMap { $0.executableURL?.lastPathComponent }
        if running.contains(where: { ["Blender", "Godot", "three-host"].contains($0) }) {
            throw failure("Close the other renderer before starting this show.")
        }
    }
    let audio = hasMeter ? "\n\nSend five levels from BlackHole 2ch to Magic. No sound is stored." : ""
    guard confirm(title, "Files verified. Check the audio input and display." + audio + "\n\nRequired: " +
                  needs.joined(separator: ", ") + "\n\nOpen \(project) in Magic?", "Start show") else { return }
    let local = try localProject(folder.appendingPathComponent(project), xmlSize)
    if !scene.isEmpty { try startBlender(scene) }
    let host = Process()
    defer { if host.isRunning { host.terminate() } }
    if !slots.isEmpty {
        host.executableURL = hostURL
        host.currentDirectoryURL = folder
        host.arguments = ["--osc-port", "9201"] + slots.flatMap { ["--slot", $0] }
        try host.run()
        for slot in slots {
            let port = slot.split(separator: ",").last!
            let url = URL(string: "http://127.0.0.1:\(port)/api/state")!
            let deadline = Date().addingTimeInterval(35)
            var ready = false
            while host.isRunning && Date() < deadline {
                if let data = try? Data(contentsOf: url),
                   let state = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
                   (state["host"] as? [String: Any])?["pid"] as? Int == Int(host.processIdentifier),
                   (state["frames"] as? Int ?? 0) > 1 {
                    ready = true
                    break
                }
                RunLoop.current.run(until: Date().addingTimeInterval(0.2))
            }
            guard ready else { throw failure("No picture from \(slot). Check the GPU and ports, then retry.") }
        }
    }
    let open = Process()
    open.executableURL = URL(fileURLWithPath: "/usr/bin/open")
    open.arguments = ["-a", magic.path, local.path]
    try open.run()
    open.waitUntilExit()
    guard open.terminationStatus == 0 else { throw failure("Magic could not open \(project).") }
    if hasMeter {
        let deadline = Date().addingTimeInterval(20)
        while NSRunningApplication.runningApplications(withBundleIdentifier: identifier).isEmpty {
            if Date() >= deadline { throw failure("Magic did not start. Check the project.") }
            RunLoop.current.run(until: Date().addingTimeInterval(0.2))
        }
        let meter = Process()
        meter.executableURL = meterURL
        try meter.run()
        while meter.isRunning { RunLoop.current.run(until: Date().addingTimeInterval(0.25)) }
        if meter.terminationStatus != 0 {
            throw failure("The picture can continue. Check BlackHole 2ch and the audio permission for Start Show.")
        }
    }
    if !slots.isEmpty {
        while confirm(title, "Keep this window open during playback. Check the picture and music in Magic.\n\nScene controls: 127.0.0.1:9210 and 127.0.0.1:9211", "Stop scenes…", cancel: false) {
            if confirm("Stop both scenes?", "Magic will lose both Syphon inputs.", "Stop scenes") { break }
        }
    }
}

do {
    try launch()
} catch {
    if verifyOnly { FileHandle.standardError.write(Data((error.localizedDescription + "\n").utf8)) }
    else { _ = confirm("Show blocked", error.localizedDescription, "Close", cancel: false) }
    exit(1)
}
