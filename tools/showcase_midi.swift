// A temporary MIDI 1.0 source for the Night Orchard factory-map check.
// --list enumerates sources. --listen passively monitors the physical MIDI Mix for 100 s.
// With no arguments, send "CC VALUE" lines to the virtual test source on stdin.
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

func publish(_ cc: UInt8, _ value: UInt8, _ endpoint: MIDIEndpointRef) {
    // CoreMIDI counts channels from zero. The project displays this channel as 1.
    var word = MIDI1UPControlChange(0, 0, cc, value)
    var list = MIDIEventList()
    withUnsafeMutablePointer(to: &list) { buffer in
        let packet = MIDIEventListInit(buffer, ._1_0)
        _ = MIDIEventListAdd(buffer, MemoryLayout<MIDIEventList>.size, packet, 0, 1, &word)
        check(MIDIReceivedEventList(endpoint, buffer), "Publish CC")
    }
}

func monitorHardware(_ client: MIDIClientRef) {
    let sources = (0..<MIDIGetNumberOfSources()).map { MIDIGetSource($0) }
    guard let hardware = sources.first(where: { displayName($0) == "MIDI Mix" }) else {
        FileHandle.standardError.write(Data("CoreMIDI source MIDI Mix is unavailable.\n".utf8))
        exit(1)
    }
    var input = MIDIPortRef()
    check(MIDIInputPortCreateWithProtocol(client, "Physical CC monitor" as CFString, ._1_0, &input) { events, _ in
        MIDIEventListForEachEvent(events, { _, _, message in
            guard message.type.rawValue == 0x2, message.channelVoice1.status.rawValue == 0xB else { return }
            let voice = message.channelVoice1
            print("Channel \(voice.channel + 1) CC \(voice.controlChange.index) value \(voice.controlChange.data)")
            fflush(stdout)
        }, nil)
    }, "Create physical input port")
    defer { MIDIPortDispose(input) }
    check(MIDIPortConnectSource(input, hardware, nil), "Subscribe to MIDI Mix")
    print("Listening to MIDI Mix for 100 seconds")
    fflush(stdout)
    RunLoop.current.run(until: Date(timeIntervalSinceNow: 100))
}

func main() {
    var client = MIDIClientRef()
    check(MIDIClientCreateWithBlock("Night Orchard map test" as CFString, &client, nil), "Create client")
    defer { MIDIClientDispose(client) }
    let inputs = (0..<MIDIGetNumberOfSources()).map { displayName(MIDIGetSource($0)) }
    if CommandLine.arguments.dropFirst().elementsEqual(["--list"]) {
        inputs.forEach { print($0) }
        return
    }
    if CommandLine.arguments.dropFirst().elementsEqual(["--listen"]) {
        monitorHardware(client)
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
    publish(119, 73, endpoint)
    guard arrived.wait(timeout: .now()+2) == .success else {
        FileHandle.standardError.write(Data("No MIDI 1.0 loopback received for CC119.\n".utf8))
        exit(1)
    }
    check(MIDIPortDispose(listener), "Dispose loopback port")
    print(displayName(endpoint))
    fflush(stdout)

    while let line = readLine() {
        let fields = line.split(separator: " ")
        guard fields.count == 2, let cc = UInt8(fields[0]), let value = UInt8(fields[1]),
              cc <= 127, value <= 127 else {
            FileHandle.standardError.write(Data("Expected CC and value, each in 0...127.\n".utf8))
            exit(1)
        }
        publish(cc, value, endpoint)
    }
}

main()
