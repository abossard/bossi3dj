import AppKit
import MetalKit
import Syphon
import WebKit

let soundcheck = CommandLine.arguments.contains("--test-soundcheck")
let testing = soundcheck || CommandLine.arguments.contains("--test")
let port = soundcheck ? 19377 : testing ? 19492 : 9201
let page = testing ? 19493 : 9210
let serverName = soundcheck ? "STUDIO_TEST_0" : testing ? "THREE_TEST_NATIVE" : "THREE_LIVE"
let resources = Bundle.main.resourceURL!
let lime = NSColor(srgbRed: 0.753, green: 0.98, blue: 0.443, alpha: 1)
let ink = NSColor(srgbRed: 0.065, green: 0.071, blue: 0.08, alpha: 1)
let railColor = NSColor(srgbRed: 0.098, green: 0.102, blue: 0.118, alpha: 1)
let muted = NSColor(srgbRed: 0.66, green: 0.68, blue: 0.72, alpha: 1)
typealias Object = [String: Any]

class Surface: NSView {
    override var isFlipped: Bool { true }
    override func hitTest(_ point: NSPoint) -> NSView? {
        let hit = super.hitTest(point)
        return hit === self ? nil : hit
    }
    var resize: (() -> Void)?
    override func layout() {
        super.layout()
        resize?()
    }
}

final class Monitor: MTKView {
    var gravity: ((Double, Double, Bool) -> Void)?
    var snapshot: ((CGImage) -> Void)?
    private var pulling = false
    private var client: SyphonMetalClient?
    private var pipeline: MTLRenderPipelineState!
    private var queue: MTLCommandQueue!
    private(set) var lastFrame = 0.0

    func prepare(_ gpu: MTLDevice) throws {
        device = gpu
        framebufferOnly = !testing
        queue = gpu.makeCommandQueue()
        isPaused = true
        enableSetNeedsDisplay = true
        let library = try gpu.makeLibrary(source: """
        #include <metal_stdlib>
        using namespace metal;
        struct Vertex { float4 position [[position]]; float2 uv; };
        vertex Vertex screen(uint i [[vertex_id]]) {
            float2 uv = float2((i << 1) & 2, i & 2);
            return { float4(uv * 2 - 1, 0, 1), uv };
        }
        fragment half4 color(Vertex in [[stage_in]], texture2d<half> image [[texture(0)]]) {
            constexpr sampler filter(coord::normalized, address::clamp_to_edge, filter::linear);
            return half4(image.sample(filter, in.uv).rgb, 1);
        }
        """, options: nil)
        let descriptor = MTLRenderPipelineDescriptor()
        descriptor.vertexFunction = library.makeFunction(name: "screen")
        descriptor.fragmentFunction = library.makeFunction(name: "color")
        descriptor.colorAttachments[0].pixelFormat = colorPixelFormat
        pipeline = try gpu.makeRenderPipelineState(descriptor: descriptor)
    }

    func connect(_ uuid: String) {
        if client?.isValid == true { return }
        guard let server = SyphonServerDirectory.shared().servers.first(where: {
            $0[SyphonServerDescriptionUUIDKey] as? String == uuid
        }), let device else { return }
        client = SyphonMetalClient(serverDescription: server, device: device, options: nil) { [weak self] _ in
            DispatchQueue.main.async { self?.needsDisplay = true }
        }
    }

    override func draw(_ rect: NSRect) {
        guard let image = client?.newFrameImage(), let pass = currentRenderPassDescriptor,
              let drawable = currentDrawable, let buffer = queue.makeCommandBuffer(),
              let encoder = buffer.makeRenderCommandEncoder(descriptor: pass) else { return }
        encoder.setRenderPipelineState(pipeline)
        encoder.setFragmentTexture(image, index: 0)
        encoder.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
        encoder.endEncoding()
        let pixels = drawable.texture
        let stride = ((pixels.width*4 + 255)/256)*256
        let capture = snapshot == nil ? nil : device?.makeBuffer(length: stride*pixels.height, options: .storageModeShared)
        if let capture, let blit = buffer.makeBlitCommandEncoder() {
            blit.copy(from: pixels, sourceSlice: 0, sourceLevel: 0, sourceOrigin: .init(),
                      sourceSize: .init(width: pixels.width, height: pixels.height, depth: 1),
                      to: capture, destinationOffset: 0, destinationBytesPerRow: stride,
                      destinationBytesPerImage: capture.length)
            blit.endEncoding()
        }
        buffer.present(drawable)
        buffer.commit()
        lastFrame = CACurrentMediaTime()
        if let capture, let snapshot {
            self.snapshot = nil
            buffer.waitUntilCompleted()
            let bytes = Data(bytes: capture.contents(), count: capture.length)
            let picture = CGImage(width: pixels.width, height: pixels.height, bitsPerComponent: 8, bitsPerPixel: 32,
                                  bytesPerRow: stride, space: CGColorSpace(name: CGColorSpace.sRGB)!,
                                  bitmapInfo: [.byteOrder32Little, .init(rawValue: CGImageAlphaInfo.noneSkipFirst.rawValue)],
                                  provider: CGDataProvider(data: bytes as CFData)!, decode: nil,
                                  shouldInterpolate: false, intent: .defaultIntent)!
            DispatchQueue.main.async { snapshot(picture) }
        }
    }

    private func pull(_ event: NSEvent, _ held: Bool) {
        let point = convert(event.locationInWindow, from: nil)
        gravity?(min(1, max(0, point.x / bounds.width)), min(1, max(0, 1 - point.y / bounds.height)), held)
    }

    override func mouseDown(with event: NSEvent) {
        pulling = gravity != nil
        if pulling { pull(event, true) }
    }
    override var mouseDownCanMoveWindow: Bool { false }
    override func acceptsFirstMouse(for event: NSEvent?) -> Bool { true }
    override func mouseDragged(with event: NSEvent) { if pulling { pull(event, true) } }
    override func mouseUp(with event: NSEvent) {
        if pulling { pull(event, false) }
        pulling = false
    }
}

func label(_ text: String, _ size: CGFloat, _ color: NSColor = .white,
           _ weight: NSFont.Weight = .medium, mono: Bool = false) -> NSTextField {
    let field = NSTextField(labelWithString: text)
    field.font = mono ? .monospacedSystemFont(ofSize: size, weight: weight) : .systemFont(ofSize: size, weight: weight)
    field.textColor = color
    field.lineBreakMode = .byTruncatingTail
    return field
}

final class Key: NSButton {
    var scene = false
    var primary = false
    override func draw(_ rect: NSRect) {
        let bright = primary || (scene && state == .on)
        let color = bright ? lime : scene ? .clear : NSColor(white: 0.18, alpha: 1)
        (isHighlighted ? color.blended(withFraction: 0.23, of: .white)! : color).setFill()
        NSBezierPath(roundedRect: bounds, xRadius: 8, yRadius: 8).fill()
        let foreground: NSColor = bright ? ink : .white
        let text = NSAttributedString(string: title, attributes: [
            .font: NSFont.systemFont(ofSize: scene ? 14 : 13, weight: bright ? .bold : .semibold),
            .foregroundColor: isEnabled ? foreground : muted])
        let x = scene ? 48 : (bounds.width - text.size().width) / 2
        text.draw(at: NSPoint(x: x, y: (bounds.height - text.size().height) / 2))
        if scene {
            let number = NSAttributedString(string: String(format: "%02d", tag), attributes: [
                .font: NSFont.monospacedSystemFont(ofSize: 12, weight: .medium),
                .foregroundColor: bright ? ink : muted])
            number.draw(at: NSPoint(x: 14, y: (bounds.height - number.size().height) / 2))
        }
    }
}

final class Desk: NSObject, NSApplicationDelegate, NSWindowDelegate {
    let host = Process()
    let udp = socket(AF_INET, SOCK_DGRAM, IPPROTO_UDP)
    let window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 1192, height: 772),
                          styleMask: [.closable,.miniaturizable,.titled,.resizable,.fullSizeContentView],
                          backing: .buffered, defer: false)
    let surface = Surface()
    let bar = Surface()
    let rail = Surface()
    let monitor = Monitor()
    let inspector = Surface()
    let scroll = NSScrollView()
    let picker = NSPopUpButton()
    let sections = ["Lens","Light effects","Colour grade","Pulse effects","Drive","Skin","Live"]
    var groupKeys: [Key] = []
    var section = 0
    var sectionRows: [Object] = []
    var choices: [String: NSPopUpButton] = [:]
    let meterNames = ["WHEEL","FLUID","HEAT"].map { label($0, 10, muted, .semibold) }
    let meterValues = (0..<3).map { _ in label("0%", 13, .white, .semibold, mono: true) }
    let tracks = (0..<3).map { _ in NSView() }
    let fills = (0..<3).map { _ in NSView() }
    let metric = label("", 11, muted, .medium, mono: true)
    let reset = Key()
    let bypass = Key()
    let theory = Key()
    var driveWindow: NSWindow?
    var lastCompare = 0.0
    let logo = NSImageView()
    let brand = label("Three Live", 18, .white, .bold)
    let heading = label("SCENES", 11, muted, .bold)
    let count = label("13", 11, muted, .medium, mono: true)
    let title = label("The Crossing", 23, .white, .bold)
    let detail = label("", 13, muted)
    let status = label("Starting", 12, muted, .bold)
    let address = label("OSC   127.0.0.1   /   \(port)", 11, muted, .medium, mono: true)
    let feed = label("Syphon   /   \(serverName)", 11, muted, .medium, mono: true)
    let signal = label("", 12, muted, .regular, mono: true)
    let notice = label("Preparing 13 scenes…", 18)
    let cameraTitle = label("CAMERA", 11, muted, .bold)
    let camera = NSPopUpButton()
    let buildTitle = label("BUILD", 11, muted, .bold)
    let build = NSSlider(value: 0, minValue: 0, maxValue: 1, target: nil, action: nil)
    let autoFlight = NSButton(checkboxWithTitle: "Auto flight", target: nil, action: nil)
    let pulse = Key()
    let drop = Key()
    let expand = Key()
    let controls = Key()
    var rows: [Object] = []
    var scenes: [Key] = []
    var knobs: [String: NSSlider] = [:]
    var readings: [String: NSTextField] = [:]
    var active = -1
    var live = false
    var clean = false
    var polling = false
    var shuttingDown = false
    var latest = CACurrentMediaTime()
    var published = 0
    var timer: Timer?
    var signals: [DispatchSourceSignal] = []

    func applicationDidFinishLaunching(_ notification: Notification) {
        let contract = try! Data(contentsOf: resources.appendingPathComponent("osc/contract.json"))
        let data = try! JSONSerialization.jsonObject(with: contract) as! Object
        rows = (data["controls"] as! [Object]).filter {
            let names = ($0["three"] as? Object)?["scenes"] as? [String] ?? []
            return names.contains("native_set") || names.contains("core")
        }
        setup()
        guard let gpu = MTLCreateSystemDefaultDevice() else { fail("Metal is not available on this Mac."); return }
        do {
            try monitor.prepare(gpu)
            for (number, kind) in [(port, SOCK_DGRAM), (page, SOCK_STREAM)] {
                let fd = socket(AF_INET, kind, 0)
                defer { close(fd) }
                if kind == SOCK_STREAM {
                    var reuse: Int32 = 1
                    setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, &reuse, socklen_t(MemoryLayout<Int32>.size))
                }
                var address = destination(number)
                let bound = withUnsafePointer(to: &address) { ptr in
                    ptr.withMemoryRebound(to: sockaddr.self, capacity: 1) {
                        Darwin.bind(fd, $0, socklen_t(MemoryLayout<sockaddr_in>.size))
                    }
                }
                if bound != 0 { fail("Port \(number) is in use. Close the other player and open Three Live again."); return }
            }
            host.executableURL = Bundle.main.bundleURL.appendingPathComponent("Contents/Helpers/three-host")
            host.currentDirectoryURL = resources
            host.arguments = ["--scene", resources.appendingPathComponent("Stage").path,
                              "--osc-port", String(port), "--page-port", String(page),
                              "--syphon-name", serverName, "--size", "1920x1080",
                              "--window-state", "invisible", "--capture-mode", "ipc",
                              "--page-query", "seed=9&live=1"]
            host.standardInput = FileHandle.nullDevice
            host.terminationHandler = { [weak self] task in
                DispatchQueue.main.async {
                    guard let self, !self.shuttingDown else { return }
                    self.timer?.invalidate()
                    self.fail("The renderer stopped (\(task.terminationStatus)). Open Three Live again.")
                }
            }
            try host.run()
        } catch { fail(error.localizedDescription); return }
        timer = Timer(timeInterval: 0.15, repeats: true) { [weak self] _ in self?.poll() }
        RunLoop.main.add(timer!, forMode: .common)
        for number in [SIGTERM,SIGINT] {
            Darwin.signal(number, SIG_IGN)
            let source = DispatchSource.makeSignalSource(signal: number, queue: .main)
            source.setEventHandler { NSApp.terminate(nil) }
            source.resume()
            signals.append(source)
        }
        if testing {
            print("WINDOW \(window.windowNumber) HOST \(host.processIdentifier)")
            fflush(stdout)
            DispatchQueue.global().async {
                while let action = readLine() {
                    DispatchQueue.main.async { self.rehearse(action) }
                }
                DispatchQueue.main.async { NSApp.terminate(nil) }
            }
        }
    }

    func destination(_ number: Int) -> sockaddr_in {
        var addr = sockaddr_in()
        addr.sin_len = UInt8(MemoryLayout<sockaddr_in>.size)
        addr.sin_family = sa_family_t(AF_INET)
        addr.sin_port = UInt16(number).bigEndian
        addr.sin_addr.s_addr = inet_addr("127.0.0.1")
        return addr
    }

    func send(_ events: [(String, Double)]) {
        guard live, host.isRunning else { return }
        var bytes = Data("#bundle\0".utf8)
        bytes.append(contentsOf: [0,0,0,0,0,0,0,1])
        for (key, value) in events {
            var msg = Data("/vj/\(key)\0".utf8)
            while msg.count % 4 != 0 { msg.append(0) }
            msg.append(contentsOf: [44,102,0,0])
            withUnsafeBytes(of: Float(value).bitPattern.bigEndian) { msg.append(contentsOf: $0) }
            withUnsafeBytes(of: UInt32(msg.count).bigEndian) { bytes.append(contentsOf: $0) }
            bytes.append(msg)
        }
        var addr = destination(port)
        let sent = withUnsafePointer(to: &addr) { raw in
            raw.withMemoryRebound(to: sockaddr.self, capacity: 1) { ptr in
                bytes.withUnsafeBytes { sendto(udp, $0.baseAddress, $0.count, 0, ptr, socklen_t(MemoryLayout<sockaddr_in>.size)) }
            }
        }
        if sent != bytes.count { fail("Cannot send OSC on UDP \(port).") }
    }

    func fire(_ name: String) { send([(name,1),(name,0)]) }

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }
    func applicationWillTerminate(_ notification: Notification) {
        shuttingDown = true
        timer?.invalidate()
        if host.isRunning { host.terminate(); host.waitUntilExit() }
        close(udp)
    }

    func key(_ button: Key, _ name: String, _ action: Selector) {
        button.title = name
        button.target = self
        button.action = action
        button.isBordered = false
        button.focusRingType = .none
        button.setAccessibilityLabel(name)
    }

    func setup() {
        let menu = NSMenu()
        let item = menu.addItem(withTitle: "Three Live", action: nil, keyEquivalent: "")
        let app = NSMenu()
        app.addItem(withTitle: "Quit Three Live", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
        menu.setSubmenu(app, for: item)
        NSApp.mainMenu = menu
        window.title = "Three Live"
        window.delegate = self
        window.isReleasedWhenClosed = false
        window.appearance = NSAppearance(named: .darkAqua)
        window.titlebarAppearsTransparent = true
        window.titleVisibility = .hidden
        window.backgroundColor = ink
        window.isMovableByWindowBackground = true
        window.contentMinSize = NSSize(width: 1030, height: 675)
        window.collectionBehavior = [.fullScreenPrimary]
        window.contentView = surface
        surface.addSubview(monitor)
        surface.addSubview(bar)
        surface.addSubview(rail)
        surface.addSubview(inspector)
        inspector.isHidden = true
        inspector.wantsLayer = true
        inspector.layer?.backgroundColor = railColor.cgColor
        rail.wantsLayer = true
        rail.layer?.backgroundColor = railColor.cgColor
        for view in [logo,brand,heading,count] as [NSView] { rail.addSubview(view) }
        logo.image = NSImage(contentsOf: resources.appendingPathComponent("logo.svg"))
        let selector = rows.first { $0["address"] as? String == "/vj/scene" }!
        for stop in selector["stops"] as! [Object] {
            let button = Key()
            button.tag = stop["wire"] as! Int
            button.scene = true
            key(button, stop["name"] as! String, #selector(selectScene(_:)))
            button.toolTip = "/vj/scene  \(button.tag)"
            rail.addSubview(button)
            scenes.append(button)
        }
        for view in [title,detail,status,signal,feed,address,expand,controls,cameraTitle,camera,
                     buildTitle,build,autoFlight,pulse,drop] as [NSView] { bar.addSubview(view) }
        picker.addItems(withTitles: scenes.map { String(format: "%02d    %@", $0.tag, $0.title) })
        picker.target = self
        picker.action = #selector(pickScene)
        picker.font = .systemFont(ofSize: 14, weight: .semibold)
        picker.controlSize = .large
        picker.setAccessibilityLabel("Live scene")
        inspector.addSubview(picker)
        for (i, name) in ["Lens","Light","Grade","Pulse","Drive","Skin","Live"].enumerated() {
            let button = Key()
            key(button, name, #selector(pickGroup(_:)))
            button.tag = i
            groupKeys.append(button)
            inspector.addSubview(button)
        }
        key(reset, "Reset", #selector(resetGroup))
        reset.toolTip = "Restore the controls in this group"
        inspector.addSubview(reset)
        key(bypass, "Effects on", #selector(compare))
        bypass.toolTip = "Switch lens, light effects and grade off or on"
        inspector.addSubview(bypass)
        key(theory, "Open model", #selector(openModel))
        inspector.addSubview(theory)
        scroll.hasVerticalScroller = true
        scroll.scrollerStyle = .overlay
        scroll.drawsBackground = false
        inspector.addSubview(scroll)
        inspector.addSubview(metric)
        for i in 0..<3 {
            bar.addSubview(meterNames[i])
            bar.addSubview(meterValues[i])
            bar.addSubview(tracks[i])
            tracks[i].addSubview(fills[i])
            tracks[i].wantsLayer = true
            tracks[i].layer?.backgroundColor = NSColor(white: 0.22, alpha: 1).cgColor
            fills[i].wantsLayer = true
            fills[i].layer?.backgroundColor = (i == 2 ? NSColor.systemOrange : lime).cgColor
        }
        surface.addSubview(notice)
        notice.alignment = .center
        notice.maximumNumberOfLines = 2
        notice.lineBreakMode = .byWordWrapping
        key(expand, "Full screen  ↗", #selector(full))
        expand.toolTip = "Show the picture only (F). Press Esc to return."
        key(controls, "OSC controls", #selector(showControls))
        key(pulse, "Pulse", #selector(strike))
        pulse.toolTip = "Pulse (P)"
        key(drop, "Launch", #selector(cue))
        drop.primary = true
        drop.toolTip = "Trigger (Space)"
        autoFlight.target = self
        autoFlight.action = #selector(automatic)
        autoFlight.state = .on
        autoFlight.contentTintColor = lime
        build.trackFillColor = lime
        build.isContinuous = true
        build.target = self
        build.action = #selector(fader(_:))
        build.identifier = .init("build")
        camera.target = self
        camera.action = #selector(selectCamera)
        camera.controlSize = .large
        camera.font = .systemFont(ofSize: 14, weight: .medium)
        camera.setAccessibilityLabel("Camera")
        build.setAccessibilityLabel("Build")
        choose(0)
        enable(false)
        surface.resize = { [weak self] in self?.layout() }
        layout()
        window.center()
        if testing { window.orderBack(nil) }
        else {
            window.makeKeyAndOrderFront(nil)
            NSApp.activate(ignoringOtherApps: true)
        }
        NSEvent.addLocalMonitorForEvents(matching: .keyDown) { [weak self] event in
            guard let self, event.window === self.window,
                  event.modifierFlags.intersection([.command,.control,.option]).isEmpty else { return event }
            if event.keyCode == 53 && !self.clean && !self.inspector.isHidden { self.showControls(); return nil }
            if event.keyCode == 53 && self.clean { self.full(); return nil }
            switch event.charactersIgnoringModifiers {
            case "f": self.full()
            case "p": self.strike()
            case " ": if !event.isARepeat { self.cue() }
            default:
                if event.keyCode == 126 || event.keyCode == 125 {
                    self.scenes[(self.active + (event.keyCode == 126 ? 12 : 1)) % 13].performClick(nil)
                } else if let key = Int(event.charactersIgnoringModifiers ?? ""), key > 0,
                          key <= self.camera.numberOfItems {
                    self.camera.selectItem(at: key - 1)
                    self.selectCamera()
                } else { return event }
            }
            return nil
        }
    }

    func layout() {
        let w = surface.bounds.width, h = surface.bounds.height
        let railWidth: CGFloat = inspector.isHidden ? (w < 1120 ? 194 : 218) : min(412, max(351, w-755))
        let space = clean ? w : w - railWidth - 44
        let height = clean ? h : h - 214
        let width = min(space, height * 16/9)
        let x = clean ? 0 : railWidth + 22
        monitor.frame = NSRect(x: x + (space - width)/2, y: (clean ? 0 : 80) + (height - width*9/16)/2,
                               width: width, height: width*9/16).integral
        notice.frame = NSRect(x: x+20, y: monitor.frame.midY-22, width: space-40, height: 48)
        if clean { return }
        if !inspector.isHidden {
            inspector.frame = NSRect(x: 0, y: 0, width: railWidth, height: h)
            picker.frame = NSRect(x: 14, y: 38, width: railWidth-143, height: 38)
            bypass.frame = NSRect(x: railWidth-122, y: 39, width: 105, height: 33)
            let tabWidth = (railWidth-52)/4
            for (i, b) in (groupKeys+[reset]).enumerated() {
                b.frame = NSRect(x: 17 + CGFloat(i%4)*(tabWidth+6), y: 87+CGFloat(i/4)*39,
                                 width: tabWidth, height: 33).integral
            }
            metric.frame = NSRect(x: 19, y: h-33, width: railWidth-(section == 4 ? 149 : 32), height: 19)
            theory.frame = NSRect(x: railWidth-131, y: h-42, width: 112, height: 32)
            scroll.frame = NSRect(x: 0, y: 173, width: railWidth, height: h-220)
            if scroll.documentView?.frame.width != railWidth { populateGroup() }
        }
        rail.frame = NSRect(x: 0, y: 0, width: railWidth, height: h)
        bar.frame = NSRect(x: railWidth, y: 0, width: w-railWidth, height: h)
        logo.frame = NSRect(x: 21, y: 44, width: 26, height: 26)
        brand.frame = NSRect(x: 56, y: 45, width: 136, height: 28)
        heading.frame = NSRect(x: 24, y: 99, width: 120, height: 18)
        count.frame = NSRect(x: railWidth-41, y: 99, width: 30, height: 18)
        let step = min(49, (h - 144) / CGFloat(scenes.count))
        for button in scenes {
            button.frame = NSRect(x: 10, y: 126 + CGFloat(button.tag)*step, width: railWidth-20, height: step-3).integral
        }
        let machine = active == 0 || active == 1
        title.frame = NSRect(x: 22, y: 20, width: machine ? 176 : space-313, height: 32)
        detail.frame = NSRect(x: 22, y: 51, width: machine ? 176 : space-300, height: 22)
        let cell = min(95, (space-480)/3)
        for i in 0..<3 {
            let left = CGFloat(i)*cell+203
            meterNames[i].frame = NSRect(x: left, y: 21, width: cell-4, height: 16)
            meterValues[i].frame = NSRect(x: left, y: 37, width: cell-4, height: 18)
            tracks[i].frame = NSRect(x: left, y: 59, width: cell-12, height: 3)
            meterNames[i].isHidden = !machine
            meterValues[i].isHidden = !machine
            tracks[i].isHidden = !machine
        }
        controls.frame = NSRect(x: space-228, y: 26, width: 116, height: 36)
        expand.frame = NSRect(x: space-102, y: 26, width: 124, height: 36)
        status.frame = NSRect(x: space-304, y: 36, width: 68, height: 22)
        status.alignment = .right
        let top = h-113
        cameraTitle.frame = NSRect(x: 22, y: top, width: 158, height: 18)
        camera.frame = NSRect(x: 19, y: top+15, width: 173, height: 37)
        buildTitle.frame = NSRect(x: 216, y: top, width: 160, height: 18)
        build.frame = NSRect(x: 214, y: top+20, width: space-(active == 0 ? 564 : 434), height: 26)
        autoFlight.frame = NSRect(x: space-323, y: top+17, width: 118, height: 32)
        pulse.frame = NSRect(x: space-194, y: top+8, width: 92, height: 43)
        drop.frame = NSRect(x: space-92, y: top+8, width: 114, height: 43)
        address.frame = NSRect(x: 22, y: h-34, width: 200, height: 18)
        feed.frame = NSRect(x: 216, y: h-34, width: max(0,space-519), height: 18)
        feed.isHidden = space < 697
        signal.frame = NSRect(x: space-289, y: h-35, width: 311, height: 20)
        signal.alignment = .right
    }

    func choose(_ index: Int) {
        guard active != index, scenes.indices.contains(index) else { return }
        if active == 3 { monitor.gravity = nil }
        active = index
        for button in scenes {
            button.state = button.tag == active ? .on : .off
            button.needsDisplay = true
        }
        title.stringValue = scenes[index].title
        picker.selectItem(at: index)
        drop.title = index == 0 ? "Launch" : "Drop"
        autoFlight.isHidden = index != 0
        detail.stringValue = index == 3 ? "Drag on the rings. Release to send a wave." :
            index == 4 ? "Armillary   /   Magnetar   /   Roche   /   Superbloom" :
            index == 2 ? "Use Orbit and Sun Angle in OSC controls." :
            "1920 × 1080    /    WebGPU"
        if index == 3 {
            monitor.gravity = { [weak self] x,y,held in
                self?.send([("gravity_x",x),("gravity_y",y),("gravity",held ? 1 : 0)])
            }
        }
        let angles: [String]
        switch index {
        case 0: angles = ["Director","Escort","Chase","Worlds","Detail","Swarm","Shadow","Skim","Polar","Eclipse","Dive","Body"]
        case 1: angles = ["Director","Wide","Close","Orbit","Body"]
        case 2: angles = ["Director","Skim","Survey","Crescent","Shadow","Below"]
        case 3: angles = ["Director","Shadow","Skim","Polar","Eclipse","Dive"]
        case 9,10,11: angles = ["Wide","Close"]
        case 12: angles = ["Camera 1","Camera 2","Camera 3","Camera 4"]
        default: angles = ["Director","Wide","Close","Orbit"]
        }
        camera.removeAllItems()
        for (i, name) in angles.enumerated() { camera.addItem(withTitle: "\(i)    \(name)") }
        layout()
    }

    func enable(_ on: Bool) {
        live = on
        for view in scenes + [controls,pulse,drop,expand] { view.isEnabled = on }
        for view in [camera,autoFlight,build] as [NSControl] { view.isEnabled = on }
    }

    @objc func selectScene(_ button: Key) {
        send([("scene", Double(button.tag)),("cam",0),("gravity",0)])
        button.state = button.tag == active ? .on : .off
    }
    @objc func selectCamera() { send([("cam",Double(camera.indexOfSelectedItem))]) }
    @objc func automatic() { send([("flight_auto",autoFlight.state == .on ? 1 : 0)]) }
    @objc func strike() { fire("pulse") }
    @objc func cue() { fire(active == 0 ? "launch" : "drop") }
    @objc func trigger(_ button: NSButton) { fire(button.identifier!.rawValue) }
    @objc func fader(_ slider: NSSlider) {
        let name = slider.identifier!.rawValue
        var events = [(name,slider.doubleValue)]
        if name == "focus" { events.append(("autofocus",0)) }
        send(events)
    }
    @objc func full() { if clean || live { window.toggleFullScreen(nil) } }
    func windowWillEnterFullScreen(_ notification: Notification) { setClean(true) }
    func windowDidEnterFullScreen(_ notification: Notification) {
        if testing { print("FULL"); fflush(stdout) }
    }
    func windowDidExitFullScreen(_ notification: Notification) {
        setClean(false)
        if testing { print("WINDOWED"); fflush(stdout) }
    }
    func windowDidFailToEnterFullScreen(_ window: NSWindow) { setClean(false) }
    func window(_ window: NSWindow, willUseFullScreenPresentationOptions proposed: NSApplication.PresentationOptions)
        -> NSApplication.PresentationOptions {
        proposed.union([.autoHideToolbar, .autoHideMenuBar])
    }
    func setClean(_ value: Bool) {
        clean = value
        for button in [NSWindow.ButtonType.closeButton,.miniaturizeButton,.zoomButton] {
            window.standardWindowButton(button)?.isHidden = value
        }
        if clean && !inspector.isHidden { showControls() }
        rail.isHidden = clean
        bar.isHidden = clean
        window.backgroundColor = clean ? .black : ink
        layout()
    }

    @objc func showControls() {
        inspector.isHidden.toggle()
        rail.isHidden = !inspector.isHidden
        controls.title = inspector.isHidden ? "OSC controls" : "Scenes"
        controls.setAccessibilityLabel(controls.title)
        layout()
    }

    @objc func pickScene() { selectScene(scenes[picker.indexOfSelectedItem]) }

    @objc func pickGroup(_ button: Key) {
        section = button.tag
        populateGroup()
        layout()
    }

    @objc func openModel() {
        if driveWindow == nil {
            let rect = NSRect(x: 0, y: 0, width: 1120, height: 795)
            let model = NSWindow(contentRect: rect, styleMask: [.titled,.resizable,.closable],
                                 backing: .buffered, defer: false)
            model.title = "Inside Dawn Carrier"
            model.delegate = self
            model.appearance = NSAppearance(named: .darkAqua)
            let web = WKWebView(frame: rect)
            web.underPageBackgroundColor = ink
            model.contentView = web
            let file = resources.appendingPathComponent("Drive.html")
            web.loadFileURL(file, allowingReadAccessTo: file)
            model.center()
            model.isReleasedWhenClosed = false
            driveWindow = model
        }
        if testing { driveWindow?.orderBack(nil) }
        else { driveWindow?.makeKeyAndOrderFront(nil) }
    }

    func windowWillClose(_ notification: Notification) {
        if notification.object as? NSWindow === window { driveWindow?.close() }
        else if notification.object as? NSWindow === driveWindow { driveWindow = nil }
    }

    @objc func resetGroup() {
        send(sectionRows.compactMap { row -> (String, Double)? in
            let address = row["address"] as! String
            if row["kind"] as? String == "trigger" || address == "/vj/scene" { return nil }
            return (String(address.dropFirst(4)), row["default"] as! Double)
        })
    }

    @objc func compare() {
        lastCompare = CACurrentMediaTime()
        bypass.primary.toggle()
        bypass.title = bypass.primary ? "Effects on" : "Bypassed"
        send([("post",bypass.primary ? 1 : 0)])
    }

    @objc func menuValue(_ menu: NSPopUpButton) {
        let name = menu.identifier!.rawValue
        if name == "scene" { selectScene(scenes[menu.indexOfSelectedItem]) }
        else { send([(name,Double(menu.indexOfSelectedItem))]) }
    }

    func populateGroup() {
        theory.isHidden = section != 4
        for button in groupKeys {
            button.primary = button.tag == section
            button.needsDisplay = true
        }
        sectionRows = rows.filter {
            let group = $0["group"] as! String
            return (sections.firstIndex(of: group) ?? (sections.count-1)) == section
        }
        choices.removeAll()
        knobs.removeAll()
        readings.removeAll()
        let w = scroll.bounds.width
        let document = Surface(frame: NSRect(x: 0, y: 0, width: w, height: CGFloat(sectionRows.count)*50+4))
        for (i,row) in sectionRows.enumerated() {
            let address = row["address"] as! String
            let name = String(address.dropFirst(4))
            let y = CGFloat(i*50+4)
            let caption = label(row["label"] as! String, 13, .white, .semibold)
            caption.frame = NSRect(x: 18, y: y, width: 144, height: 18)
            let effects = (row["three"] as? Object)?["effects"] as? [String:String]
            caption.toolTip = effects?["native_set"] ?? effects?["core"] ?? row["plain"] as? String
            document.addSubview(caption)
            let path = label(address, 10.5, muted, .regular, mono: true)
            path.frame = NSRect(x: 18, y: y+20, width: 149, height: 17)
            document.addSubview(path)
            if let stops = row["stops"] as? [Object] {
                let popup = NSPopUpButton()
                popup.addItems(withTitles: stops.map { "\($0["wire"]!)    \($0["name"]!)" })
                popup.identifier = .init(name)
                popup.target = self
                popup.action = #selector(menuValue(_:))
                popup.toolTip = caption.toolTip
                popup.setAccessibilityLabel(caption.stringValue)
                popup.frame = NSRect(x: 165, y: y+3, width: w-182, height: 30)
                document.addSubview(popup)
                choices[name] = popup
                continue
            } else if row["kind"] as? String == "trigger" {
                let button = Key()
                key(button, "Fire", #selector(trigger(_:)))
                button.identifier = .init(name)
                button.toolTip = caption.toolTip
                button.frame = NSRect(x: 168, y: y+1, width: 86, height: 31)
                document.addSubview(button)
            } else {
                let slider = NSSlider(value: row["default"] as! Double, minValue: 0, maxValue: row["max"] as! Double,
                                      target: self, action: #selector(fader(_:)))
                slider.isContinuous = true
                slider.trackFillColor = lime
                slider.identifier = .init(name)
                slider.toolTip = caption.toolTip
                slider.setAccessibilityLabel(caption.stringValue)
                slider.frame = NSRect(x: 167, y: y+4, width: w-258, height: 28)
                if row["kind"] as? String == "int" {
                    slider.numberOfTickMarks = Int(slider.maxValue)+1
                    slider.allowsTickMarkValuesOnly = true
                }
                document.addSubview(slider)
                knobs[name] = slider
            }
            let reading = label("", 12, lime, .medium, mono: true)
            reading.alignment = .right
            reading.frame = NSRect(x: w-88, y: y+9, width: 70, height: 18)
            document.addSubview(reading)
            readings[name] = reading
        }
        scroll.documentView = document
        document.scroll(.zero)
    }

    func fail(_ text: String) {
        enable(false)
        notice.stringValue = text
        notice.isHidden = false
        status.stringValue = "No signal"
        status.textColor = .systemOrange
        monitor.isHidden = true
        if testing {
            print(text)
            fflush(stdout)
            if !host.isRunning { DispatchQueue.main.async { NSApp.terminate(nil) } }
        }
    }

    func poll() {
        if CACurrentMediaTime() - latest > (live ? 4 : 60), !monitor.isHidden {
            fail("No frames from the renderer. Check the GPU and the OSC ports.")
        }
        guard !polling, host.isRunning else { return }
        polling = true
        var request = URLRequest(url: URL(string: "http://127.0.0.1:\(page)/api/state")!)
        request.timeoutInterval = 1.5
        request.cachePolicy = .reloadIgnoringLocalCacheData
        URLSession.shared.dataTask(with: request) { [weak self] data,_,_ in
            let info = data.flatMap { try? JSONSerialization.jsonObject(with: $0) as? Object }
            DispatchQueue.main.async {
                guard let self else { return }
                self.polling = false
                guard let info, self.host.isRunning,
                      (info["host"] as? Object)?["pid"] as? Int32 == self.host.processIdentifier,
                      info["syphon_name"] as? String == serverName,
                      let id = info["syphon_uuid"] as? String else { return }
                self.monitor.connect(id)
                self.report(info)
            }
        }.resume()
    }

    func report(_ info: Object) {
        guard let kit = info["kit"] as? Object, let values = kit["values"] as? [String:Object],
              let frames = info["frames"] as? Int, frames > 0,
              let age = kit["last_report_age_ms"] as? Double, age < 2500 else { return }
        if frames != published {
            latest = CACurrentMediaTime()
            published = frames
        } else if CACurrentMediaTime() - latest > 4 { return }
        if !live {
            monitor.isHidden = false
            if monitor.lastFrame == 0 && window.occlusionState.contains(.visible) {
                notice.stringValue = "Connecting to Syphon…"
                return
            }
            enable(true)
            notice.isHidden = true
            status.stringValue = "●  LIVE"
            status.textColor = lime
        }
        func value(_ name: String) -> Double { values["/vj/" + name]?["value"] as? Double ?? 0 }
        let index = Int(value("scene"))
        choose(index)
        let shot = Int(value("cam"))
        let cameraIndex = index == 1 && shot > 4 ? shot % 4 :
            [2,11,12].contains(index) ? min(shot, camera.numberOfItems-1) : shot % camera.numberOfItems
        if camera.indexOfSelectedItem != cameraIndex { camera.selectItem(at: cameraIndex) }
        if picker.indexOfSelectedItem != index { picker.selectItem(at: index) }
        for (i, name) in ["wheel","pressure","heat"].enumerated() {
            let level = min(1,max(0,values["engine."+name]?["value"] as? Double ?? 0))
            meterValues[i].stringValue = "\(Int(round(level*100)))%"
            fills[i].frame = NSRect(x: 0, y: 0, width: tracks[i].bounds.width*level, height: 3)
        }
        if index == 0, let phase = kit["scene_name"] as? String, phase != "native_set" {
            detail.stringValue = phase
            autoFlight.state = value("flight_auto") > 0 ? .on : .off
        }
        if build.cell?.isHighlighted != true { build.doubleValue = value("build") }
        buildTitle.stringValue = "BUILD     \(Int(round(value("build")*100)))%"
        let messages = (info["osc"] as? Object)?["messages"] as? Int ?? 0
        signal.stringValue = "Level \(Int(value("level")*100))%   Bass \(Int(value("bass")*100))%   OSC \(messages)"
        if !inspector.isHidden {
            let on = value("post") == 1
            if on == bypass.primary || CACurrentMediaTime()-lastCompare > 0.5 {
                bypass.title = on ? "Effects on" : "Bypassed"
                bypass.primary = on
                bypass.needsDisplay = true
            }
            let depth = values["engine.focus"]?["value"] as? Double ?? 0
            let focal = values["engine.focal"]?["value"] as? Double ?? 0
            let particles = values["engine.fragments"]?["value"] as? Int ?? 0
            metric.stringValue = section == 4 ? String(format: "Stroke %d%% · %d particles",
                Int((values["engine.stroke"]?["value"] as? Double ?? 0)*100), particles)
                : String(format: "Focus %.2f   ·   %d particles   ·   OSC %d", depth, particles, port)
            for (name, popup) in choices {
                let id = Int(value(name))
                if popup.indexOfSelectedItem != id { popup.selectItem(at: id) }
            }
            for (key,reading) in readings {
                if let slider = knobs[key] {
                    if slider.cell?.isHighlighted != true { slider.doubleValue = value(key) }
                    switch key {
                    case "zoom": reading.stringValue = String(format: "%.0f mm",focal)
                    case "focus": reading.stringValue = String(format: "%.1f",depth)
                    case "aperture":
                        let opening = value(key)
                        reading.stringValue = opening < 0.1 ? "Deep" : String(format: "ƒ/%.1f",1/(opening*opening))
                    case "exposure": reading.stringValue = String(format: "%+.1f EV",4*(value(key)-0.5))
                    case "time_scale": reading.stringValue = String(format: "%.2f×",2*value(key))
                    default: reading.stringValue = String(format: slider.numberOfTickMarks > 0 ? "%.0f" : "%.2f", value(key))
                    }
                    reading.toolTip = String(format: "/vj/%@   %.3f",key,value(key))
                } else {
                    reading.stringValue = "\(values["/vj/" + key]?["hits_total"] as? Int ?? 0)"
                }
            }
        }
    }

    func rehearse(_ command: String) {
        switch command {
        case "cue": drop.performClick(nil)
        case "pulse": pulse.performClick(nil)
        case "auto": autoFlight.performClick(nil)
        case "controls": controls.performClick(nil)
        case "model": theory.performClick(nil)
        case "modelShot":
            if let web = driveWindow?.contentView as? WKWebView {
                web.takeSnapshot(with: nil) { image,_ in
                    guard let tiff = image?.tiffRepresentation, let rep = NSBitmapImageRep(data:tiff) else { return }
                    let file = URL(fileURLWithPath: "view.png")
                    try! rep.representation(using: .png, properties: [:])!.write(to: file)
                    print("SNAPSHOT " + file.path)
                    fflush(stdout)
                    self.driveWindow?.close()
                }
            }
        case "compare": bypass.performClick(nil)
        case "reset": reset.performClick(nil)
        case "manual":
            if let slider = knobs["focus"] {
                slider.doubleValue = 0.43
                slider.sendAction(slider.action, to: slider.target)
            }
        case "silver":
            if let menu = choices["grade"] {
                menu.selectItem(at: 5)
                menu.sendAction(menu.action, to: menu.target)
            }
        case "compact": window.setContentSize(NSSize(width: 1030, height: 675))
        case "camera":
            camera.selectItem(at: 1)
            camera.sendAction(camera.action, to: camera.target)
        case "build":
            build.doubleValue = 0.72
            build.sendAction(build.action, to: build.target)
        case "pull", "drag", "release":
            let position = NSPoint(x: monitor.bounds.width*(command == "pull" ? 0.45 : 0.65),
                                   y: monitor.bounds.height*(command == "pull" ? 0.46 : 0.60))
            let point = monitor.convert(position, to: nil)
            let type: NSEvent.EventType = command == "pull" ? .leftMouseDown :
                command == "drag" ? .leftMouseDragged : .leftMouseUp
            let event = NSEvent.mouseEvent(with: type, location: point, modifierFlags: [],
                                           timestamp: CACurrentMediaTime(), windowNumber: window.windowNumber,
                                           context: nil, eventNumber: 0, clickCount: 1, pressure: 1)!
            if surface.hitTest(point) === monitor { window.sendEvent(event) }
        case "inspect":
            if !inspector.isHidden {
                for (key, field) in readings {
                    let needed = field.cell!.cellSize.width
                    if needed > field.bounds.width { print("CLIPPED \(key) \(needed) \(field.bounds.width)") }
                }
                let scroll = inspector
                let bitmap = scroll.bitmapImageRepForCachingDisplay(in: scroll.bounds)!
                scroll.cacheDisplay(in: scroll.bounds, to: bitmap)
                let file = URL(fileURLWithPath: "view.png")
                try! bitmap.representation(using: .png, properties: [:])!.write(to: file)
                print("SNAPSHOT " + file.path)
                fflush(stdout)
            }
        case "clean": setClean(!clean)
        case "full": full()
        case "snapshot":
            monitor.snapshot = { image in
                let view = self.surface.superview!
                let bitmap = view.bitmapImageRepForCachingDisplay(in: view.bounds)!
                view.cacheDisplay(in: view.bounds, to: bitmap)
                NSGraphicsContext.saveGraphicsState()
                NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: bitmap)
                let box = self.monitor.convert(self.monitor.bounds, to: nil)
                NSImage(cgImage: image, size: box.size).draw(in: box)
                NSGraphicsContext.restoreGraphicsState()
                let file = URL(fileURLWithPath: "view.png")
                try! bitmap.representation(using: .png, properties: [:])!.write(to: file)
                print("SNAPSHOT " + file.path)
                fflush(stdout)
            }
        case "status":
            print("DESK \(active) \(camera.indexOfSelectedItem) \(monitor.lastFrame) \(status.stringValue) \(detail.stringValue)")
            fflush(stdout)
        default:
            if let tab = sections.firstIndex(of: command) { groupKeys[tab].performClick(nil) }
            else if let index = Int(command), scenes.indices.contains(index) { scenes[index].performClick(nil) }
        }
    }
}

let app = NSApplication.shared
let desk = Desk()
app.setActivationPolicy(testing ? .accessory : .regular)
app.delegate = desk
app.run()
