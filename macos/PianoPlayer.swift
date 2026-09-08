import SwiftUI
import AppKit
import Foundation
import Darwin

@MainActor
final class Player: ObservableObject {
    @Published var state = "idle"
    @Published var detail = "A new piece, every time."
    @Published var character = UserDefaults.standard.string(forKey: "character") ?? "auto"
    @Published var meter = UserDefaults.standard.string(forKey: "meter") ?? "4/4"
    @Published var volume = UserDefaults.standard.object(forKey: "volume") as? Double ?? 0.65
    @Published var coherence = UserDefaults.standard.object(forKey: "coherence") as? Double ?? 0.7
    @Published var pace = UserDefaults.standard.object(forKey: "pace") as? Double ?? 0.5
    @Published var texture = UserDefaults.standard.object(forKey: "texture") as? Double ?? 0.5
    @Published var touch = UserDefaults.standard.object(forKey: "touch") as? Double ?? 0.5
    @Published var editorVisible = false
    @Published var editorOpening = false
    private var process: Process?
    private var input: FileHandle?
    private var output: Pipe?
    private var pending = Data()
    private var engineID = UUID()
    private var shuttingDown = false
    private var wantsPlayback = false
    private var prepareAfterStop = false
    private var customizationPreparation: DispatchWorkItem?
    private var exitReply: (() -> Void)?
    var active: Bool { ["loading", "playing", "stopping"].contains(state) }
    private var customization: [String: Double] {
        ["pace": pace, "texture": texture, "touch": touch]
    }

    private func startEngine() throws {
        if process?.isRunning == true { return }
        guard let root = Bundle.main.object(forInfoDictionaryKey: "PianoEngineRoot") as? String else {
            throw NSError(domain: "Player", code: 1, userInfo: [NSLocalizedDescriptionKey: "Run ./player once to configure this app."])
        }
        let child = Process()
        child.executableURL = URL(fileURLWithPath: root + "/.venv/bin/python")
        child.arguments = ["-u", "-m", "piano_player.desktop"]
        child.currentDirectoryURL = URL(fileURLWithPath: root)
        let incoming = Pipe(), outgoing = Pipe()
        child.standardInput = incoming
        child.standardOutput = outgoing
        child.standardError = outgoing
        let token = UUID()
        engineID = token
        pending.removeAll()
        outgoing.fileHandleForReading.readabilityHandler = { [weak self] handle in
            let data = handle.availableData
            guard !data.isEmpty else { return }
            Task { @MainActor [weak self] in
                guard let self, self.engineID == token else { return }
                self.receive(data)
            }
        }
        child.terminationHandler = { [weak self] child in
            Task { @MainActor [weak self] in
                guard let self, self.engineID == token else { return }
                self.output?.fileHandleForReading.readabilityHandler = nil
                self.input = nil
                self.process = nil
                self.wantsPlayback = false
                self.editorVisible = false
                self.editorOpening = false
                self.prepareAfterStop = false
                if self.shuttingDown {
                    self.exitReply?()
                    self.exitReply = nil
                } else {
                    self.state = child.terminationStatus == 0 ? "idle" : "error"
                    self.detail = child.terminationStatus == 0 ? "Ready for another piece." : "Audio engine stopped. Press Play to retry."
                }
            }
        }
        try child.run()
        process = child
        input = incoming.fileHandleForWriting
        output = outgoing
    }

    private func receive(_ data: Data) {
        pending.append(data)
        while let newline = pending.firstIndex(of: 10) {
            let line = String(decoding: pending[..<newline], as: UTF8.self)
            pending.removeSubrange(...newline)
            guard line.hasPrefix("PLAYER_EVENT "),
                  let json = line.dropFirst(13).data(using: .utf8),
                  let event = try? JSONSerialization.jsonObject(with: json) as? [String: Any],
                  let next = event["state"] as? String else { continue }
            let preparing = event["preparing"] as? Bool == true
            let wasEditorVisible = editorVisible
            let reportedEditorVisible = event["editor_open"] as? Bool == true
            let reportedEditorOpening = event["editor_loading"] as? Bool == true
            editorVisible = reportedEditorVisible
            if reportedEditorOpening || reportedEditorVisible {
                editorOpening = reportedEditorOpening
            } else if wasEditorVisible || next == "error" {
                editorOpening = false
            }
            if wantsPlayback && (preparing || next == "idle") { continue }
            if next == "idle" && event["ready"] as? Bool == false { continue }
            if next == "idle" && prepareAfterStop {
                prepareAfterStop = false
                state = "idle"
                prepare()
                continue
            }
            state = preparing ? "preparing" : next
            if preparing { detail = "Warming your piano… Play whenever you’re ready."; continue }
            switch next {
            case "loading": detail = "Preparing your piece…"
            case "playing":
                let style = (event["style"] as? String ?? character).capitalized
                detail = "\(style == "Auto" ? "Original" : style) piano · continuous play"
            case "stopping": detail = "Letting the piano settle…"
            case "error":
                wantsPlayback = false
                editorOpening = false
                detail = event["message"] as? String ?? "Unable to play. Try again."
            default: detail = "Ready for another piece."
            }
        }
        if pending.count > 65536 { pending.removeAll() }
    }

    @discardableResult
    private func send(_ command: [String: Any]) -> Bool {
        guard let input else { return false }
        do {
            var data = try JSONSerialization.data(withJSONObject: command)
            data.append(10)
            try input.write(contentsOf: data)
            return true
        } catch {
            wantsPlayback = false
            editorOpening = false
            prepareAfterStop = false
            state = "error"
            detail = "Lost connection to the piano. Press Play to retry."
            return false
        }
    }

    func prepare() {
        customizationPreparation?.cancel()
        customizationPreparation = nil
        guard !active && !shuttingDown else { return }
        UserDefaults.standard.set(character, forKey: "character")
        do {
            try startEngine()
            send(["command": "volume", "value": volume])
            guard send(["command": "prepare", "style": character, "coherence": coherence,
                        "customization": customization, "meter": meter]) else { return }
            state = "preparing"
            detail = "Warming your piano… Play whenever you’re ready."
        } catch {
            state = "error"
            detail = error.localizedDescription
        }
    }

    func showDiagnostics() {
        let folder = FileManager.default.homeDirectoryForCurrentUser
            .appendingPathComponent("Library/Logs/Piano Player")
        try? FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        NSWorkspace.shared.open(folder)
    }

    func toggle() {
        if active {
            wantsPlayback = false
            prepareAfterStop = true
            guard send(["command": "stop"]) else { return }
            state = "stopping"
        } else {
            do {
                wantsPlayback = true
                try startEngine()
                send(["command": "volume", "value": volume])
                guard send(["command": "play", "style": character, "coherence": coherence,
                            "customization": customization, "meter": meter]) else { return }
                UserDefaults.standard.set(character, forKey: "character")
                state = "loading"
                detail = "Preparing your piano…"
            } catch {
                wantsPlayback = false
                state = "error"
                detail = error.localizedDescription
            }
        }
    }

    func toggleEditor() {
        if editorVisible {
            send(["command": "close_editor"])
            return
        }
        guard !editorOpening else { return }
        customizationPreparation?.cancel()
        customizationPreparation = nil
        UserDefaults.standard.set(character, forKey: "character")
        UserDefaults.standard.set(coherence, forKey: "coherence")
        do {
            try startEngine()
            send(["command": "volume", "value": volume])
            guard send(["command": "editor", "style": character, "coherence": coherence,
                        "customization": customization, "meter": meter]) else { return }
            editorOpening = true
        } catch {
            editorOpening = false
            state = "error"
            detail = error.localizedDescription
        }
    }

    func changeVolume(_ value: Double) {
        volume = value
        UserDefaults.standard.set(value, forKey: "volume")
        send(["command": "volume", "value": value])
    }

    func changeCoherence(_ value: Double) {
        coherence = value
        UserDefaults.standard.set(value, forKey: "coherence")
        scheduleCustomizationPreparation()
    }

    func changePace(_ value: Double) {
        pace = value
        UserDefaults.standard.set(value, forKey: "pace")
        scheduleCustomizationPreparation()
    }

    func changeTexture(_ value: Double) {
        texture = value
        UserDefaults.standard.set(value, forKey: "texture")
        scheduleCustomizationPreparation()
    }

    func changeTouch(_ value: Double) {
        touch = value
        UserDefaults.standard.set(value, forKey: "touch")
        scheduleCustomizationPreparation()
    }

    func resetCustomization() {
        pace = 0.5
        texture = 0.5
        touch = 0.5
        coherence = 0.7
        UserDefaults.standard.set(pace, forKey: "pace")
        UserDefaults.standard.set(texture, forKey: "texture")
        UserDefaults.standard.set(touch, forKey: "touch")
        UserDefaults.standard.set(coherence, forKey: "coherence")
        scheduleCustomizationPreparation()
    }

    private func scheduleCustomizationPreparation() {
        customizationPreparation?.cancel()
        let work = DispatchWorkItem { [weak self] in self?.prepare() }
        customizationPreparation = work
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.3, execute: work)
    }

    func shutdown(completion: @escaping () -> Void) {
        customizationPreparation?.cancel()
        shuttingDown = true
        guard let child = process, child.isRunning else { completion(); return }
        exitReply = completion
        send(["command": "quit"])
        try? input?.close()
        // Permit fade and temporary-file cleanup. A stuck third-party plugin
        // cannot keep this app or an orphan audio process alive indefinitely.
        DispatchQueue.main.asyncAfter(deadline: .now() + 2) { [weak self, weak child] in
            guard let self, let child, child.isRunning else { return }
            kill(child.processIdentifier, SIGKILL)
            self.exitReply?()
            self.exitReply = nil
        }
    }

}

@MainActor
final class AppDelegate: NSObject, NSApplicationDelegate {
    let player = Player()
    func applicationDidFinishLaunching(_ notification: Notification) { player.prepare() }
    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }
    func applicationShouldTerminate(_ sender: NSApplication) -> NSApplication.TerminateReply {
        DispatchQueue.main.async {
            self.player.shutdown { sender.reply(toApplicationShouldTerminate: true) }
        }
        return .terminateLater
    }
}

struct PlayerView: View {
    @ObservedObject var player: Player
    @State private var personalizationExpanded = false
    private let choices = [("auto", "A little of everything"), ("spacious", "Spacious"),
                           ("lyrical", "Lyrical"), ("flowing", "Flowing"),
                           ("driving", "Driving"), ("unfolding", "Unfolding"), ("reverie", "Reverie")]
    private let characterDescriptions = [
        "reverie": "Warm melodies, rippling chords and expressive swells. Try Waltz for a gentle sway; raise Texture for fuller motion.",
        "auto": "Varies the character naturally from piece to piece.",
        "spacious": "Leaves more silence and room between gestures.",
        "lyrical": "Favors singing melodies and expressive phrasing.",
        "flowing": "Keeps a smooth, gently moving pulse.",
        "driving": "Builds stronger momentum and rhythmic energy.",
        "unfolding": "Develops ideas gradually over a broader arc."
    ]
    var body: some View {
        VStack(spacing: personalizationExpanded ? 12 : 26) {
            VStack(spacing: 10) {
                if !personalizationExpanded {
                    Image(systemName: "pianokeys").font(.system(size: 30, weight: .light))
                        .foregroundStyle(.secondary).accessibilityHidden(true)
                }
                Text("Piano Player").font(.system(size: 29, weight: .medium, design: .serif))
                if !personalizationExpanded {
                    Text("Original music. Room to breathe.")
                        .font(.subheadline).foregroundStyle(.secondary)
                }
            }
            Button(action: player.toggle) {
                Image(systemName: player.active ? "stop.fill" : "play.fill")
                    .font(.system(size: 24, weight: .medium))
                    .frame(width: personalizationExpanded ? 60 : 76, height: personalizationExpanded ? 60 : 76)
                    .foregroundStyle(.white)
                    .background(Color(red: 0.22, green: 0.35, blue: 0.31), in: Circle())
                    .contentShape(Circle())
            }
            .buttonStyle(.plain)
            .keyboardShortcut(.space, modifiers: [])
            .accessibilityLabel(player.active ? "Stop" : "Play")
            .disabled(player.state == "stopping")
            VStack(spacing: 10) {
                HStack(spacing: 7) {
                    if player.state == "loading" || player.state == "preparing" || player.state == "stopping" {
                        ProgressView().controlSize(.small)
                    }
                    Text(player.state == "playing" ? "Playing" : player.state == "loading" ? "Getting ready" : player.state == "preparing" ? "Warming up" : player.state == "error" ? "Something needs attention" : player.state == "stopping" ? "Stopping" : "Ready when you are")
                        .font(.subheadline.weight(.medium))
                }
                Text(player.detail).font(.caption).foregroundStyle(.secondary)
                    .multilineTextAlignment(.center).lineLimit(3).frame(height: 32)
                    .textSelection(.enabled)
            }
            Divider()
            HStack {
                Text("Character").foregroundStyle(.secondary)
                Spacer()
                Picker("Character", selection: Binding(get: { player.character }, set: { player.character = $0; player.prepare() })) {
                    ForEach(choices, id: \.0) { Text($0.1).tag($0.0) }
                }.labelsHidden().frame(width: 195).disabled(player.active)
            }
            Text(characterDescriptions[player.character] ?? characterDescriptions["auto"]!)
                .font(.caption).foregroundStyle(.secondary)
                .fixedSize(horizontal: false, vertical: true)
                .frame(maxWidth: .infinity, alignment: .leading)
            HStack {
                Text("Meter").foregroundStyle(.secondary)
                Spacer()
                Picker("Meter", selection: Binding(get: { player.meter }, set: {
                    player.meter = $0
                    UserDefaults.standard.set($0, forKey: "meter")
                    player.prepare()
                })) {
                    Text("4/4 · Steady").tag("4/4")
                    Text("3/4 · Waltz").tag("3/4")
                    Text("12/8 · Rolling").tag("12/8")
                }.labelsHidden().frame(width: 195).disabled(player.active)
            }
            Text(player.meter == "3/4" ? "Three beats per bar, with a gentle sway." :
                 player.meter == "12/8" ? "Four rolling pulses, each divided into three." :
                 "Four beats per bar, with natural breathing.")
                .font(.caption).foregroundStyle(.secondary)
                .frame(maxWidth: .infinity, alignment: .leading)
                .help("Meter shapes the rhythm of every piece. Stop playback to change it; your choice is saved.")
            DisclosureGroup("Personalize", isExpanded: $personalizationExpanded) {
                VStack(spacing: 8) {
                    personalizationSlider("Pace", low: "Slower", high: "Quicker",
                        value: Binding(get: { player.pace }, set: { player.changePace($0) }),
                        description: "Keeps natural breathing while changing how quickly the music moves.")
                    personalizationSlider("Texture", low: "Bare", high: "Layered",
                        value: Binding(get: { player.texture }, set: { player.changeTexture($0) }),
                        description: "Changes the accompaniment while leaving the melody intact.")
                    personalizationSlider("Touch", low: "Gentle", high: "Emphatic",
                        value: Binding(get: { player.touch }, set: { player.changeTouch($0) }),
                        description: "Changes how firmly the keys are struck, separate from speaker volume.")
                    personalizationSlider("Coherence", low: "Exploring", high: "Returning",
                        value: Binding(get: { player.coherence }, set: { player.changeCoherence($0) }),
                        description: "Controls extra returns; a familiar homecoming always remains.")
                    Text(player.active ? "Stop playback to adjust. Changes are saved automatically."
                                       : "Changes apply to the next Play and are saved automatically.")
                        .font(.caption2).foregroundStyle(.secondary)
                        .frame(maxWidth: .infinity, alignment: .leading)
                    HStack {
                        Spacer()
                        Button("Reset to defaults", action: player.resetCustomization)
                            .help("Restore personalization defaults.")
                    }
                }
                .padding(.top, 8)
                .disabled(player.active)
            }
            VStack(spacing: 6) {
                Button(player.editorVisible ? "Close instrument" : "Instrument…", action: player.toggleEditor)
                    .disabled(player.editorOpening)
                    .help("Open the piano instrument to adjust its sound.")
                if player.editorVisible {
                    Text("Changes in the instrument are heard as it plays.")
                        .font(.caption).foregroundStyle(.secondary)
                        .multilineTextAlignment(.center)
                } else if player.editorOpening {
                    HStack(spacing: 6) {
                        ProgressView().controlSize(.small)
                        Text("Opening instrument…")
                    }
                    .font(.caption).foregroundStyle(.secondary)
                }
            }
            HStack(spacing: 12) {
                Image(systemName: "speaker.fill").foregroundStyle(.secondary).accessibilityHidden(true)
                Slider(value: Binding(get: { player.volume }, set: { player.changeVolume($0) }), in: 0...1)
                    .accessibilityLabel("Volume")
                Image(systemName: "speaker.wave.3.fill").foregroundStyle(.secondary).accessibilityHidden(true)
            }
        }
        .padding(personalizationExpanded ? 24 : 32).frame(width: 370)
        .background(Color(nsColor: .windowBackgroundColor))
    }

    private func personalizationSlider(
        _ title: String, low: String, high: String, value: Binding<Double>, description: String
    ) -> some View {
        VStack(alignment: .leading, spacing: 3) {
            Text(title).font(.caption).foregroundStyle(.secondary)
            HStack(spacing: 7) {
                Text(low).frame(width: 52, alignment: .trailing)
                Slider(value: value, in: 0...1).accessibilityLabel(title)
                Text(high).frame(width: 58, alignment: .leading)
            }
            .font(.caption2)
            .help(description)
            Text(description)
                .font(.caption2).foregroundStyle(.secondary)
        }
    }
}

@main
struct PianoPlayerApp: App {
    @NSApplicationDelegateAdaptor(AppDelegate.self) var delegate
    var body: some Scene {
        Window("Piano Player", id: "player") { PlayerView(player: delegate.player) }
            .windowResizability(.contentSize)
            .defaultPosition(.center)
            .commands {
                CommandGroup(after: .help) {
                    Button("Show Diagnostics…") { delegate.player.showDiagnostics() }
                }
            }
    }
}
