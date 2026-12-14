import Accelerate
import AppKit
import AVFoundation
import Darwin

let bands = ["Sub", "Low", "Mid", "HiMid", "Air"]
let count = 2048

final class Meter: NSObject, AVCaptureAudioDataOutputSampleBufferDelegate {
    let queue = DispatchQueue(label: "SYNTH-BORG.BlackHole")
    let socketFD = socket(AF_INET, SOCK_DGRAM, 0)
    let fft = vDSP_DFT_zop_CreateSetup(nil, vDSP_Length(count), .FORWARD)!
    let ranges = [20, 80, 320, 1200, 5000, 20000].map { Int(ceil(Double($0 * count) / 48000)) }
    let messages = bands.map { band -> Data in
        var message = Data("/borg/input/\(band)".utf8)
        message.append(contentsOf: repeatElement(0, count: 4 - message.count % 4))
        message.append(contentsOf: [44, 102, 0, 0])
        return message
    }
    var window = [Float](repeating: 0, count: count)
    var ring = [[Float]](repeating: [Float](repeating: 0, count: count), count: 2)
    var input = [Float](repeating: 0, count: count)
    let zero = [Float](repeating: 0, count: count)
    var real = [Float](repeating: 0, count: count)
    var imag = [Float](repeating: 0, count: count)
    var cursor = 0
    var samples = 0
    var last = 0.0

    init(port: UInt16) throws {
        super.init()
        var address = sockaddr_in()
        address.sin_len = UInt8(MemoryLayout<sockaddr_in>.size)
        address.sin_family = sa_family_t(AF_INET)
        address.sin_port = port.bigEndian
        address.sin_addr.s_addr = inet_addr("127.0.0.1")
        let status = withUnsafePointer(to: &address) {
            $0.withMemoryRebound(to: sockaddr.self, capacity: 1) {
                connect(socketFD, $0, socklen_t(MemoryLayout<sockaddr_in>.size))
            }
        }
        guard status == 0 else { throw Failure.port }
        vDSP_hann_window(&window, vDSP_Length(count), Int32(vDSP_HANN_DENORM))
    }

    deinit {
        vDSP_DFT_DestroySetup(fft)
        close(socketFD)
    }

    func publish(_ levels: [Float]) {
        for (header, level) in zip(messages, levels) {
            var packet = header
            var value = level.bitPattern.bigEndian
            withUnsafeBytes(of: &value) { packet.append(contentsOf: $0) }
            packet.withUnsafeBytes { bytes in
                _ = send(socketFD, bytes.baseAddress, bytes.count, 0)
            }
        }
    }

    func measure() {
        var levels = [Float](repeating: 0, count: bands.count)
        for channel in ring {
            for i in 0..<count { input[i] = channel[(cursor + i) % count] * window[i] }
            vDSP_DFT_Execute(fft, input, zero, &real, &imag)
            for i in bands.indices {
                var power: Float = 0
                for j in ranges[i]..<ranges[i+1] {
                    power += real[j] * real[j] + imag[j] * imag[j]
                }
                let rms = sqrt(power * 16 / 3) / Float(count)
                levels[i] = max(levels[i], min(1, rms))
            }
        }
        publish(levels)
        last = ProcessInfo.processInfo.systemUptime
    }

    func captureOutput(_ output: AVCaptureOutput, didOutput sample: CMSampleBuffer, from connection: AVCaptureConnection) {
        guard let data = CMSampleBufferGetDataBuffer(sample) else { return }
        var length = 0
        var pointer: UnsafeMutablePointer<Int8>?
        guard CMBlockBufferGetDataPointer(data, atOffset: 0, lengthAtOffsetOut: &length,
                                          totalLengthOut: nil, dataPointerOut: &pointer) == kCMBlockBufferNoErr,
              let pointer, length == CMSampleBufferGetNumSamples(sample) * 8 else { return }
        let stereo = UnsafeRawPointer(pointer).assumingMemoryBound(to: Float.self)
        for i in stride(from: 0, to: length / 4, by: 2) {
            ring[0][cursor] = stereo[i]
            ring[1][cursor] = stereo[i+1]
            cursor = (cursor + 1) % count
            samples += 1
            if samples % 800 == 0 { measure() }
        }
    }
}

enum Failure: Error { case device, permission, port, format, noSamples }

func run() throws {
    let devices = AVCaptureDevice.DiscoverySession(deviceTypes: [.microphone, .external],
                                                   mediaType: .audio, position: .unspecified)
    guard let device = devices.devices.first(where: { $0.uniqueID == "BlackHole2ch_UID" && $0.localizedName == "BlackHole 2ch" })
    else { throw Failure.device }
    guard let port = UInt16(CommandLine.arguments.dropFirst().first ?? "11111"), port > 1023 else { throw Failure.port }
    let meter = try Meter(port: port)
    let session = AVCaptureSession()
    let source = try AVCaptureDeviceInput(device: device)
    let output = AVCaptureAudioDataOutput()
    output.audioSettings = [AVFormatIDKey: kAudioFormatLinearPCM, AVSampleRateKey: 48000, AVNumberOfChannelsKey: 2,
                            AVLinearPCMIsFloatKey: true, AVLinearPCMBitDepthKey: 32,
                            AVLinearPCMIsBigEndianKey: false, AVLinearPCMIsNonInterleaved: false]
    output.setSampleBufferDelegate(meter, queue: meter.queue)
    guard session.canAddInput(source) else { throw Failure.format }
    session.addInput(source)
    guard session.canAddOutput(output) else { throw Failure.format }
    session.addOutput(output)
    session.startRunning()
    var running = true
    signal(SIGTERM, SIG_IGN)
    let stop = DispatchSource.makeSignalSource(signal: SIGTERM, queue: .main)
    stop.setEventHandler { running = false }
    stop.resume()
    defer {
        session.stopRunning()
        meter.queue.sync { meter.publish([0, 0, 0, 0, 0]) }
        stop.cancel()
    }
    let start = ProcessInfo.processInfo.systemUptime
    while running {
        RunLoop.current.run(until: Date().addingTimeInterval(0.25))
        let access = AVCaptureDevice.authorizationStatus(for: .audio)
        if access == .restricted || access == .denied { throw Failure.permission }
        if access == .authorized {
            let last = meter.queue.sync { meter.last }
            if ProcessInfo.processInfo.systemUptime - max(start, last) > 4 { throw Failure.noSamples }
        }
        if !device.isConnected || !session.isRunning { throw Failure.device }
        if NSRunningApplication.runningApplications(withBundleIdentifier: "com.magicmusicvisuals.magic").isEmpty { break }
    }
}

do {
    try run()
} catch {
    FileHandle.standardError.write(Data("BlackHole 2ch meter stopped (\(error)). Check the virtual input and audio permission.\n".utf8))
    exit(1)
}
