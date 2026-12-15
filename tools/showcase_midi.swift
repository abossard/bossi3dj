// A temporary MIDI 1.0 source for the Night Orchard factory-map check.
// --list enumerates sources. --listen [seconds] passively monitors the physical MIDI Mix.
// --read-preset sends the editor's Load From Hardware request and prints the reply as JSON.
// With no arguments, send "CC VALUE" or "note NUMBER VELOCITY" on stdin.
// A zero note velocity emits an actual Note Off on channel 1.
import Foundation
import CoreMIDI

let endpointName = "Night Orchard Test MIDI"

func check(_ status: OSStatus, _ operation: String) {
    if status != noErr {
        FileHandle.standardError.write(Data("\(operation): CoreMIDI status \(status)\n".utf8))
        exit(1)
    }
}

func displayName(_ endpoint: MIDIEndpointRef) -> String {
    var property: Unmanaged<CFString>?
    check(MIDIObjectGetStringProperty(endpoint, kMIDIPropertyDisplayName, &property), "Get display name")
    return property?.takeRetainedValue() as String? ?? ""
}

func publish(_ message: MIDIMessage_32, _ endpoint: MIDIEndpointRef) {
    var word = message
    var list = MIDIEventList()
    withUnsafeMutablePointer(to: &list) { buffer in
        let packet = MIDIEventListInit(buffer, ._1_0)
        _ = MIDIEventListAdd(buffer, MemoryLayout<MIDIEventList>.size, packet, 0, 1, &word)
        check(MIDIReceivedEventList(endpoint, buffer), "Publish MIDI message")
    }
}

func monitorHardware(_ client: MIDIClientRef, seconds: Double) {
    let sources = (0..<MIDIGetNumberOfSources()).map { MIDIGetSource($0) }
    guard let hardware = sources.first(where: { displayName($0) == "MIDI Mix" }) else {
        FileHandle.standardError.write(Data("CoreMIDI source MIDI Mix is unavailable.\n".utf8))
        exit(1)
    }
    var input = MIDIPortRef()
    check(MIDIInputPortCreateWithProtocol(client, "Physical CC monitor" as CFString, ._1_0, &input) { events, _ in
        MIDIEventListForEachEvent(events, { _, _, message in
            guard message.type.rawValue == 0x2 else { return }
            let voice = message.channelVoice1
            switch voice.status.rawValue {
            case 0x8, 0x9:
                let edge = voice.status.rawValue == 0x9 && voice.note.velocity > 0 ? "on" : "off"
                print("Channel \(voice.channel + 1) note \(voice.note.number) \(edge) velocity \(voice.note.velocity)")
            case 0xB:
                print("Channel \(voice.channel + 1) CC \(voice.controlChange.index) value \(voice.controlChange.data)")
            default:
                return
            }
            fflush(stdout)
        }, nil)
    }, "Create physical input port")
    defer { MIDIPortDispose(input) }
    check(MIDIPortConnectSource(input, hardware, nil), "Subscribe to MIDI Mix")
    print("Listening to MIDI Mix for \(seconds) seconds")
    fflush(stdout)
    RunLoop.current.run(until: Date(timeIntervalSinceNow: seconds))
}

func presetError(_ message: String) -> Never {
    FileHandle.standardError.write(Data((message + "\n").utf8))
    exit(1)
}

// Configuration response format from "Communications Protocol for Akai MidiMix
// Controller", pp. 13–18. The 138 data bytes can arrive in several MIDI packets.
final class PresetResponse {
    private var bytes: [UInt8] = []
    private var result: [UInt8]?
    private let lock = NSLock()
    let arrived = DispatchSemaphore(value: 0)

    func receive(_ list: UnsafePointer<MIDIPacketList>) {
        let packetOffset = MemoryLayout<MIDIPacketList>.offset(of: \.packet)!
        let dataOffset = MemoryLayout<MIDIPacket>.offset(of: \.data)!
        var packet = UnsafeRawPointer(list).advanced(by: packetOffset).assumingMemoryBound(to: MIDIPacket.self)
        lock.lock()
        defer { lock.unlock() }
        for _ in 0..<list.pointee.numPackets {
            let data = UnsafeRawPointer(packet).advanced(by: dataOffset)
            for byte in UnsafeRawBufferPointer(start: data, count: Int(packet.pointee.length)) {
                if result != nil { return }
                if byte == 0xf0 {
                    bytes = [byte]
                } else if byte == 0xf7 {
                    if bytes.count == 145 && bytes.starts(with: [0xf0, 0x47, 0, 0x31, 0x67, 1, 10]) {
                        result = bytes + [byte]
                        arrived.signal()
                    }
                    bytes.removeAll(keepingCapacity: true)
                } else if byte < 0x80 && !bytes.isEmpty && bytes.count < 145 {
                    bytes.append(byte)
                } else if byte < 0xf8 {
                    bytes.removeAll(keepingCapacity: true)
                }
            }
            packet = UnsafePointer(MIDIPacketNext(packet))
        }
    }

    func wait() -> [UInt8] {
        guard arrived.wait(timeout: .now() + 4) == .success else {
            presetError("MIDI Mix did not return a complete configuration response within four seconds.")
        }
        lock.lock()
        defer { lock.unlock() }
        return result!
    }
}

func readPreset(_ client: MIDIClientRef) {
    let source = (0..<MIDIGetNumberOfSources()).map(MIDIGetSource).filter { displayName($0) == "MIDI Mix" }
    let destination = (0..<MIDIGetNumberOfDestinations()).map(MIDIGetDestination).filter { displayName($0) == "MIDI Mix" }
    guard source.count == 1 && destination.count == 1 else {
        presetError("Expected exactly one MIDI Mix source and one MIDI Mix destination.")
    }
    var sourceEntity = MIDIEntityRef(), destinationEntity = MIDIEntityRef()
    check(MIDIEndpointGetEntity(source[0], &sourceEntity), "Identify physical input")
    check(MIDIEndpointGetEntity(destination[0], &destinationEntity), "Identify physical output")
    guard sourceEntity != 0 && sourceEntity == destinationEntity else {
        presetError("The MIDI Mix endpoints do not belong to the same physical device.")
    }

    var input = MIDIPortRef(), output = MIDIPortRef()
    let response = PresetResponse()
    check(MIDIInputPortCreateWithBlock(client, "MIDI Mix configuration reply" as CFString, &input) { list, _ in
        response.receive(list)
    }, "Create configuration reply port")
    defer { MIDIPortDispose(input) }
    check(MIDIPortConnectSource(input, source[0], nil), "Subscribe to physical MIDI Mix")
    check(MIDIOutputPortCreate(client, "MIDI Mix configuration query" as CFString, &output), "Create request port")
    defer { MIDIPortDispose(output) }

    // Complete MIDI 1.0 SysEx = F0 47 00 31 66 00 01 F7. The MIDI 1.0
    // UMP carries its six data bytes; CoreMIDI supplies F0 and F7 on the wire.
    let query = MIDI1UPSysEx(0, 0, 6, 0x47, 0x00, 0x31, 0x66, 0x00, 0x01)
    let words = [query.word0, query.word1]
    var events = MIDIEventList()
    withUnsafeMutablePointer(to: &events) { buffer in
        let first = MIDIEventListInit(buffer, ._1_0)
        _ = MIDIEventListAdd(buffer, MemoryLayout<MIDIEventList>.size, first, 0, words.count, words)
        check(MIDISendEventList(output, destination[0], buffer), "Request existing configuration")
    }
    let bytes = response.wait()
    var buttons: [[String: Any]] = []
    for (row, offset) in [("Mute", 73), ("Rec Arm", 97)] {
        for index in 0..<8 {
            let start = offset + 3 * index
            guard bytes[start] < 16 && bytes[start + 1] <= 1 else { presetError("Invalid button configuration.") }
            buttons.append(["row": row, "column": index + 1, "channel": Int(bytes[start]) + 1,
                            "type": bytes[start + 1] == 0 ? "note" : "cc", "number": Int(bytes[start + 2])])
        }
    }
    let report: [String: Any] = ["endpoint": displayName(source[0]), "buttons": buttons,
                                 "requestHex": "F0 47 00 31 66 00 01 F7",
                                 "responseHex": bytes.map { String(format: "%02X", $0) }.joined(separator: " ")]
    do {
        let encoded = try JSONSerialization.data(withJSONObject: report, options: [.prettyPrinted, .sortedKeys])
        FileHandle.standardOutput.write(encoded + Data("\n".utf8))
    } catch {
        presetError("Could not encode configuration: \(error)")
    }
}

func readPerformanceInput(_ write: (MIDIMessage_32) -> Void) {
    while let line = readLine() {
        var fields = line.split(separator: " ")[...]
        let note = fields.first == "note"
        if note { fields = fields.dropFirst() }
        guard fields.count == 2, let number = UInt8(fields.first!), let value = UInt8(fields.last!),
              number <= 127, value <= 127 else {
            FileHandle.standardError.write(Data("Expected CC VALUE or note NUMBER VELOCITY in 0...127.\n".utf8))
            exit(1)
        }
        if note {
            let message = value > 0 ? MIDI1UPNoteOn(0, 0, number, value) : MIDI1UPNoteOff(0, 0, number, 127)
            write(message)
        } else {
            write(MIDI1UPControlChange(0, 0, number, value))
        }
    }
}

// Magic enumerates existing CoreMIDI endpoints on launch. Its scan can retain
// an obsolete ref when a temporary endpoint is disposed and then re-created.
func playIAC(_ client: MIDIClientRef) {
    let name = "IAC Driver MagicBus"
    let endpoints = (0..<MIDIGetNumberOfDestinations()).map { MIDIGetDestination($0) }
    guard let bus = endpoints.first(where: { displayName($0) == name }) else {
        FileHandle.standardError.write(Data("IAC Driver MagicBus is unavailable.\n".utf8))
        exit(1)
    }
    var port = MIDIPortRef()
    check(MIDIOutputPortCreate(client, "Eclipse SOLO rehearsal" as CFString, &port), "Open rehearsal output")
    defer { MIDIPortDispose(port) }
    print(name)
    fflush(stdout)
    readPerformanceInput { message in
        var word = message
        var list = MIDIEventList()
        withUnsafeMutablePointer(to: &list) { buffer in
            let packet = MIDIEventListInit(buffer, ._1_0)
            _ = MIDIEventListAdd(buffer, MemoryLayout<MIDIEventList>.size, packet, 0, 1, &word)
            check(MIDISendEventList(port, bus, buffer), "Send rehearsal note to MagicBus")
        }
    }
}

func main() {
    var client = MIDIClientRef()
    check(MIDIClientCreateWithBlock("Night Orchard map test" as CFString, &client, nil), "Create client")
    defer { MIDIClientDispose(client) }
    let inputs = (0..<MIDIGetNumberOfSources()).map { displayName(MIDIGetSource($0)) }
    if CommandLine.arguments.dropFirst().elementsEqual(["--iac"]) {
        playIAC(client)
        return
    }
    if CommandLine.arguments.dropFirst().elementsEqual(["--list"]) {
        inputs.forEach { print($0) }
        return
    }
    if CommandLine.arguments.dropFirst().elementsEqual(["--read-preset"]) {
        readPreset(client)
        return
    }
    if CommandLine.arguments.dropFirst().first == "--listen" {
        guard CommandLine.arguments.count <= 3,
              let duration = Double(CommandLine.arguments.dropFirst(2).first ?? "100"),
              duration.isFinite, duration > 0 else {
            FileHandle.standardError.write(Data("Expected --listen [positive seconds].\n".utf8))
            exit(1)
        }
        monitorHardware(client, seconds: duration)
        return
    }
    guard CommandLine.arguments.count == 1, !inputs.contains(endpointName) else {
        FileHandle.standardError.write(Data("Unexpected argument or test endpoint already active.\n".utf8))
        exit(1)
    }
    var endpoint = MIDIEndpointRef()
    check(MIDISourceCreateWithProtocol(client, endpointName as CFString, ._1_0, &endpoint), "Create virtual source")
    defer { MIDIEndpointDispose(endpoint) }

    // Subscribe back through the CoreMIDI server to validate the transport before
    // testing Magic. CC119 is outside this show's factory map.
    let arrived = DispatchSemaphore(value: 0)
    var listener = MIDIPortRef()
    check(MIDIInputPortCreateWithProtocol(client, "Loopback" as CFString, ._1_0, &listener) { events, _ in
        let packet = events.pointee.packet
        if packet.wordCount > 0 && packet.words.0 == MIDI1UPControlChange(0, 0, 119, 73) {
            arrived.signal()
        }
    }, "Create loopback port")
    check(MIDIPortConnectSource(listener, endpoint, nil), "Connect loopback")
    publish(MIDI1UPControlChange(0, 0, 119, 73), endpoint)
    guard arrived.wait(timeout: .now()+2) == .success else {
        FileHandle.standardError.write(Data("No MIDI 1.0 loopback received for CC119.\n".utf8))
        exit(1)
    }
    check(MIDIPortDispose(listener), "Dispose loopback port")
    print(displayName(endpoint))
    fflush(stdout)

    readPerformanceInput { publish($0, endpoint) }
}

main()
