import SwiftUI
import AppKit
import Foundation
import Darwin
import UniformTypeIdentifiers

struct PieceFeedbackNote: Codable, Identifiable, Hashable {
    let id: UUID
    var seconds: Double
    var reason: String
}

struct PieceRecord: Codable, Identifiable, Hashable {
    let id: String
    var heardAt: Date
    let style: String
    let blueprint: String
    let expression: String
    let meter: String
    let seed: Int
    let duration: Double
    var rating: String
    var notes: [PieceFeedbackNote]

    var isGood: Bool { rating == "good" }
    var isBad: Bool { rating == "bad" }
    var reference: String { "PP-\(id)" }
    var shortReference: String { "PP-\(id.prefix(8))…" }

    private enum CodingKeys: String, CodingKey {
        case id, heardAt, style, blueprint, expression, meter, seed, duration, rating, notes, resonated
    }

    init(id: String, heardAt: Date, style: String, blueprint: String, expression: String,
         meter: String, seed: Int, duration: Double, rating: String, notes: [PieceFeedbackNote]) {
        self.id = id
        self.heardAt = heardAt
        self.style = style
        self.blueprint = blueprint
        self.expression = expression
        self.meter = meter
        self.seed = seed
        self.duration = duration
        self.rating = rating
        self.notes = notes
    }

    init(from decoder: Decoder) throws {
        let values = try decoder.container(keyedBy: CodingKeys.self)
        id = try values.decode(String.self, forKey: .id)
        heardAt = try values.decode(Date.self, forKey: .heardAt)
        style = try values.decode(String.self, forKey: .style)
        blueprint = try values.decode(String.self, forKey: .blueprint)
        expression = try values.decode(String.self, forKey: .expression)
        meter = try values.decode(String.self, forKey: .meter)
        seed = try values.decode(Int.self, forKey: .seed)
        duration = try values.decodeIfPresent(Double.self, forKey: .duration) ?? 0
        if let stored = try values.decodeIfPresent(String.self, forKey: .rating) {
            rating = stored
        } else {
            rating = (try values.decodeIfPresent(Bool.self, forKey: .resonated) ?? false) ? "good" : "unmarked"
        }
        notes = try values.decodeIfPresent([PieceFeedbackNote].self, forKey: .notes) ?? []
    }

    func encode(to encoder: Encoder) throws {
        var values = encoder.container(keyedBy: CodingKeys.self)
        try values.encode(id, forKey: .id)
        try values.encode(heardAt, forKey: .heardAt)
        try values.encode(style, forKey: .style)
        try values.encode(blueprint, forKey: .blueprint)
        try values.encode(expression, forKey: .expression)
        try values.encode(meter, forKey: .meter)
        try values.encode(seed, forKey: .seed)
        try values.encode(duration, forKey: .duration)
        try values.encode(rating, forKey: .rating)
        try values.encode(notes, forKey: .notes)
    }

    static func load() -> [PieceRecord] {
        guard let data = UserDefaults.standard.data(forKey: "pieceHistory"),
              let records = try? JSONDecoder().decode([PieceRecord].self, from: data) else { return [] }
        return records
    }
}

struct FeedbackNoteTarget: Identifiable {
    let id = UUID()
    let piece: PieceRecord
    let seconds: Double
}

struct PieceSection: Identifiable {
    let key: String
    let role: String
    let details: [String]
    let start: Double
    let end: Double
    let firstBar: Int
    let lastBar: Int
    var id: Int { firstBar }
    var barLabel: String { firstBar == lastBar ? "Bar \(firstBar)" : "Bars \(firstBar)–\(lastBar)" }

    init?(_ value: [String: Any]) {
        guard let key = value["key"] as? String,
              let start = value["start"] as? Double,
              let end = value["end"] as? Double,
              let first = value["first_bar"] as? Int,
              let last = value["last_bar"] as? Int else { return nil }
        self.key = key; self.start = start; self.end = end
        role = value["role"] as? String ?? key
        details = value["details"] as? [String] ?? []
        firstBar = first; lastBar = last
    }

    var title: String {
        if key.hasPrefix("ground-") {
            return "\(role == "question" ? "Ground statement" : "Ground variation") · \(key.dropFirst(7))"
        }
        if key.hasPrefix("refrain-a") { return "Theme A · \(key.dropFirst(9))" }
        if key.hasPrefix("episode-") { return "Episode \(key.dropFirst(8).uppercased())" }
        let names = ["question": "Opening idea", "partial_answer": "Answer",
                     "opening_out": "Opening out", "retreat": "Retreat",
                     "development": "Development", "apex": "Climax",
                     "release": "Release", "changed_return": "Return",
                     "coda": "Ending", "subtractive-coda": "Ending",
                     "episode-b": "Episode B", "episode-c": "Episode C"]
        return names[key] ?? key.replacingOccurrences(of: "_", with: " ").capitalized
    }
}

@MainActor
final class Player: ObservableObject {
    @Published var sections: [PieceSection] = []
    @Published var state = "idle"
    @Published var detail = "A new piece, every time."
    /// Who writes the music: "composer" is the built-in one, "aria" the model on the other Mac.
    @Published var writer = UserDefaults.standard.string(forKey: "writer") ?? "composer"
    @Published var ariaGenre = UserDefaults.standard.string(forKey: "ariaGenre") ?? "any"
    @Published var character = UserDefaults.standard.string(forKey: "character") ?? "auto"
    @Published var journey = UserDefaults.standard.string(forKey: "journey") ?? "smooth"
    @Published var mood = UserDefaults.standard.string(forKey: "mood") ?? "auto"
    @Published var blueprint = UserDefaults.standard.string(forKey: "blueprint") ?? "developmental_arch"
    @Published var meter = UserDefaults.standard.string(forKey: "meter") ?? "4/4"
    @Published var volume = UserDefaults.standard.object(forKey: "volume") as? Double ?? 0.65
    @Published var coherence = UserDefaults.standard.object(forKey: "coherence") as? Double ?? 0.7
    @Published var pace = UserDefaults.standard.object(forKey: "pace") as? Double ?? 0.5
    @Published var texture = UserDefaults.standard.object(forKey: "texture") as? Double ?? 0.5
    @Published var resolvedRightHandIdea = ""
    @Published var arpeggioShape = UserDefaults.standard.string(forKey: "arpeggioShape") ?? "auto"
    @Published var resolvedArpeggioShape = ""
    @Published var chordShape = UserDefaults.standard.string(forKey: "chordShape") ?? "auto"
    @Published var resolvedChordShape = ""
    @Published var rightHandIdea = UserDefaults.standard.string(forKey: "rightHandIdea")
        ?? UserDefaults.standard.string(forKey: "patternFocus") ?? "auto"
    @Published var resolvedExpression = ""
    @Published var expression = UserDefaults.standard.object(forKey: "expression") as? Double ?? 0.5
    @Published var autoOptions = UserDefaults.standard.dictionary(forKey: "autoOptions") as? [String: [String]] ?? [:]
    @Published var touch = UserDefaults.standard.object(forKey: "touch") as? Double ?? 0.5
    @Published var outputMode = UserDefaults.standard.string(forKey: "outputMode") ?? "instrument"
    /// MIDI-only and PianoDisc output never load the instrument plug-in.
    var usesInstrument: Bool { outputMode == "instrument" || outputMode == "both" }
    @Published var showKeyboard = UserDefaults.standard.object(forKey: "showKeyboard") as? Bool ?? true
    let visualState = PerformanceVisualState()
    @Published var history = PieceRecord.load()
    @Published var currentPieceID: String?
    /// Set while a library piece is current; nil while playing original music.
    @Published private(set) var libraryPiece: LibraryPiece?
    private var libraryQueue: [LibraryPiece] = []
    @Published var editorVisible = false
    @Published var editorOpening = false
    @Published var pluginPath: String
    @Published var availablePluginPaths: [String]
    private var process: Process?
    private var input: FileHandle?
    private var output: Pipe?
    private var pending = Data()
    private var engineID = UUID()
    private var shuttingDown = false
    private var wantsPlayback = false
    private var prepareAfterStop = false
    private var switchAfterStop = false
    private var prepareAfterRestart = false
    private var customizationPreparation: DispatchWorkItem?
    private var exitReply: (() -> Void)?
    private var keyboardGeneration = 0
    private var currentPieceStartedAt: Date?
    private var playbackOffset = 0.0
    private let logURL: URL
    init() {
        let library = try? FileManager.default.url(for: .libraryDirectory, in: .userDomainMask,
                                                    appropriateFor: nil, create: true)
        let logs = library?.appendingPathComponent("Logs/Piano Player", isDirectory: true)
            ?? FileManager.default.temporaryDirectory.appendingPathComponent("Piano Player Logs", isDirectory: true)
        try? FileManager.default.createDirectory(at: logs, withIntermediateDirectories: true)
        logURL = logs.appendingPathComponent("app.log")
        pluginPath = UserDefaults.standard.string(forKey: "pluginPath")
            ?? "/Library/Audio/Plug-Ins/VST3/Kontakt 8.vst3"
        availablePluginPaths = Self.installedVST3Plugins()
        if !availablePluginPaths.contains(pluginPath) { availablePluginPaths.insert(pluginPath, at: 0) }
        appendLog("app_launch plugin=\(pluginPath) bundle=\(Bundle.main.bundlePath)")
    }
    var active: Bool { ["loading", "playing", "paused", "stopping"].contains(state) }
    var canReplayHistory: Bool { !["loading", "playing", "stopping"].contains(state) }
    var parametersLocked: Bool { ["loading", "playing", "preparing", "stopping"].contains(state) }
    var libraryBusy: Bool { state == "loading" || state == "stopping" }
    var currentDuration: Double {
        guard let id = currentPieceID else { return 0 }
        if let piece = libraryPiece, piece.id == id { return piece.duration }
        return history.first(where: { $0.id == id })?.duration ?? 0
    }
    var currentMeter: String? {
        guard let id = currentPieceID else { return nil }
        return history.first(where: { $0.id == id })?.meter
    }
    var previousPieceID: String? {
        if let piece = libraryPiece { return piece.id }
        return history.first(where: { $0.id != currentPieceID })?.id
    }
    var instrumentName: String {
        Self.pluginName(pluginPath)
    }
    private static func pluginName(_ path: String) -> String {
        URL(fileURLWithPath: path).deletingPathExtension().lastPathComponent
    }

    private static func installedVST3Plugins() -> [String] {
        let home = FileManager.default.homeDirectoryForCurrentUser.path
        let roots = ["/Library/Audio/Plug-Ins/VST3", home + "/Library/Audio/Plug-Ins/VST3"]
        var found = Set<String>()
        for root in roots {
            guard let enumerator = FileManager.default.enumerator(
                at: URL(fileURLWithPath: root),
                includingPropertiesForKeys: [.isDirectoryKey],
                options: [.skipsHiddenFiles, .skipsPackageDescendants]
            ) else { continue }
            for case let url as URL in enumerator where url.pathExtension.lowercased() == "vst3" {
                found.insert(url.path)
                enumerator.skipDescendants()
            }
        }
        return found.sorted {
            pluginName($0).localizedCaseInsensitiveCompare(pluginName($1)) == .orderedAscending
        }
    }
    private var customization: [String: Any] {
        var values: [String: Any] = ["pace": pace, "texture": texture, "touch": touch, "expression": expression,
                                     "right_hand": rightHandIdea, "arpeggio_shape": arpeggioShape,
                                     "chord_shape": chordShape]
        // -1 is only the native preference tag; the engine receives "auto".
        if expression == -1 { values["expression"] = "auto" }
        return values
    }

    func selectedOptions(_ key: String, preference: String, all: [String]) -> [String] {
        if preference != "auto" { return all.contains(preference) ? [preference] : all }
        let saved = autoOptions[key] ?? (key == "blueprint" ? ["developmental_arch", "refrain"] : all)
        let valid = all.filter { saved.contains($0) }
        return valid.isEmpty ? all : valid
    }

    func toggleOption(_ key: String, value: String, preference: String, all: [String]) -> String? {
        guard !parametersLocked else { return nil }
        var selected = selectedOptions(key, preference: preference, all: all)
        if selected.contains(value) {
            guard selected.count > 1 else { return nil }
            selected.removeAll { $0 == value }
        } else {
            selected.append(value)
        }
        autoOptions[key] = all.filter { selected.contains($0) }
        UserDefaults.standard.set(autoOptions, forKey: "autoOptions")
        return selected.count == 1 ? selected[0] : "auto"
    }

    func selectAllOptions(_ key: String, all: [String]) {
        guard !parametersLocked else { return }
        autoOptions[key] = all
        UserDefaults.standard.set(autoOptions, forKey: "autoOptions")
    }

    private func startEngine() throws {
        if process?.isRunning == true { return }
        let root = try engineRoot()
        let python = root + "/python/bin/python3.12"
        guard FileManager.default.isExecutableFile(atPath: python) else {
            appendLog("engine_missing python=\(python)")
            throw NSError(domain: "Player", code: 2, userInfo: [NSLocalizedDescriptionKey:
                "The bundled playback engine is missing. Reveal Logs for details."])
        }
        let child = Process()
        child.executableURL = URL(fileURLWithPath: python)
        child.arguments = ["-u", "-m", "piano_player.desktop", "--plugin", pluginPath,
                           "--state", statePath(for: pluginPath)]
        child.currentDirectoryURL = URL(fileURLWithPath: root)
        let incoming = Pipe(), outgoing = Pipe()
        child.standardInput = incoming
        child.standardOutput = outgoing
        child.standardError = outgoing
        appendLog("engine_start python=\(python) plugin=\(pluginPath) state=\(statePath(for: pluginPath))")
        let token = UUID()
        engineID = token
        pending.removeAll()
        outgoing.fileHandleForReading.readabilityHandler = { [weak self] handle in
            let data = handle.availableData
            guard !data.isEmpty else { return }
            Task { @MainActor [weak self] in
                guard let self, self.engineID == token else { return }
                self.appendLog("engine_output \(String(decoding: data, as: UTF8.self).trimmingCharacters(in: .newlines))")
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
                let shouldSwitch = self.switchAfterStop
                self.switchAfterStop = false
                if self.shuttingDown {
                    self.exitReply?()
                    self.exitReply = nil
                } else if shouldSwitch {
                    self.openSelectedInstrument()
                } else if self.prepareAfterRestart {
                    self.prepareAfterRestart = false
                    self.state = "idle"
                    self.prepare()
                } else {
                    self.state = child.terminationStatus == 0 ? "idle" : "error"
                    self.appendLog("engine_exit status=\(child.terminationStatus) reason=\(child.terminationReason.rawValue)")
                    self.detail = child.terminationStatus == 0 ? "Ready for another piece." : "Audio engine stopped (code \(child.terminationStatus)). Reveal Logs for details."
                }
            }
        }
        do {
            try child.run()
        } catch {
            appendLog("engine_launch_error \(error.localizedDescription)")
            throw error
        }
        process = child
        input = incoming.fileHandleForWriting
        output = outgoing
    }

    private func statePath(for plugin: String) -> String {
        // Stable FNV-1a keeps identically named plug-ins in different locations separate.
        var hash: UInt64 = 14695981039346656037
        for byte in plugin.utf8 { hash = (hash ^ UInt64(byte)) &* 1099511628211 }
        let base = URL(fileURLWithPath: plugin).deletingPathExtension().lastPathComponent
        let safe = base.map { $0.isLetter || $0.isNumber ? $0 : "-" }
        let root = (try? stateRoot()) ?? ""
        if plugin == "/Library/Audio/Plug-Ins/VST3/Kontakt 8.vst3" {
            return root + "/.local/noire.state"
        }
        return root + "/.local/instruments/\(String(safe))-\(String(hash, radix: 16)).state"
    }

    private func engineRoot() throws -> String {
        let configured = Bundle.main.object(forInfoDictionaryKey: "PianoEngineRoot") as? String
        if configured == "@bundle", let resources = Bundle.main.resourceURL {
            return resources.appendingPathComponent("engine").path
        }
        guard let configured, !configured.isEmpty else {
            throw NSError(domain: "Player", code: 1, userInfo: [NSLocalizedDescriptionKey: "The app bundle is missing its playback engine."])
        }
        return configured
    }

    private func stateRoot() throws -> String {
        let base = try FileManager.default.url(
            for: .applicationSupportDirectory, in: .userDomainMask,
            appropriateFor: nil, create: true
        ).appendingPathComponent("Piano Player", isDirectory: true)
        try FileManager.default.createDirectory(at: base, withIntermediateDirectories: true)
        return base.path
    }

    private func appendLog(_ message: String) {
        let line = "\(ISO8601DateFormatter().string(from: Date())) \(message)\n"
        guard let data = line.data(using: .utf8) else { return }
        if FileManager.default.fileExists(atPath: logURL.path) {
            if let handle = try? FileHandle(forWritingTo: logURL) {
                defer { try? handle.close() }
                _ = try? handle.seekToEnd()
                try? handle.write(contentsOf: data)
            }
        } else {
            try? data.write(to: logURL, options: .atomic)
        }
    }

    func revealLogs() {
        let engineLog = FileManager.default.homeDirectoryForCurrentUser
            .appendingPathComponent("Library/Logs/Piano Player/engine.jsonl")
        appendLog("reveal_logs")
        NSWorkspace.shared.activateFileViewerSelecting([logURL, engineLog].filter {
            FileManager.default.fileExists(atPath: $0.path)
        })
    }

    private func openSelectedInstrument() {
        do {
            try startEngine()
            send(["command": "volume", "value": volume])
            guard send(["command": "editor", "style": character, "coherence": coherence,
                        "customization": customization, "meter": meter,
                        "journey": journey, "mode": mood, "blueprint": blueprint, "auto_options": autoOptions]) else { return }
            editorOpening = true
            state = "loading"
            detail = "Loading \(instrumentName)…"
        } catch {
            editorOpening = false
            state = "error"
            detail = error.localizedDescription
        }
    }

    func selectInstrument(_ path: String) {
        guard !active && !editorVisible && !editorOpening else { return }
        guard path != pluginPath else { return }
        pluginPath = path
        if !availablePluginPaths.contains(path) { availablePluginPaths.append(path) }
        UserDefaults.standard.set(pluginPath, forKey: "pluginPath")
        customizationPreparation?.cancel()
        prepareAfterStop = false
        wantsPlayback = false
        if process?.isRunning == true {
            switchAfterStop = true
            editorOpening = true
            state = "loading"
            detail = "Switching to \(instrumentName)…"
            if !send(["command": "quit"]) {
                switchAfterStop = false
                editorOpening = false
            }
        } else {
            openSelectedInstrument()
        }
    }

    func chooseInstrument() {
        guard !active && !editorVisible && !editorOpening else { return }
        let panel = NSOpenPanel()
        panel.title = "Choose an instrument plug-in"
        panel.prompt = "Use Instrument"
        panel.directoryURL = URL(fileURLWithPath: "/Library/Audio/Plug-Ins/VST3")
        if let vst3 = UTType(filenameExtension: "vst3") { panel.allowedContentTypes = [vst3] }
        panel.allowsMultipleSelection = false
        panel.canChooseDirectories = false
        panel.treatsFilePackagesAsDirectories = false
        guard panel.runModal() == .OK, let url = panel.url else { return }
        selectInstrument(url.path)
    }

    private func receive(_ data: Data) {
        pending.append(data)
        while let newline = pending.firstIndex(of: 10) {
            let line = String(decoding: pending[..<newline], as: UTF8.self)
            pending.removeSubrange(...newline)
            if line.hasPrefix("PLAYER_KEYS "),
               let json = line.dropFirst(12).data(using: .utf8),
               let event = try? JSONSerialization.jsonObject(with: json) as? [String: Any],
               let changes = event["keys"] as? [[String: Any]] {
                scheduleKeyChanges(changes, outputDelay: event["visual_delay"] as? Double ?? 0)
                continue
            }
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
            if preparing {
                detail = writer == "aria" ? "Aria is writing a piece…" : "Warming your piano… Play whenever you’re ready."
                continue
            }
            switch next {
            case "loading": detail = writer == "aria" ? "Aria is writing a piece. This can take a minute." : "Preparing your piece…"
            case "playing":
                resolvedExpression = event["expression"] as? String ?? ""
                resolvedRightHandIdea = event["right_hand"] as? String ?? ""
                resolvedArpeggioShape = event["arpeggio_shape"] as? String ?? ""
                resolvedChordShape = event["chord_shape"] as? String ?? ""
                let style = (event["style"] as? String ?? character).capitalized
                let mode = (event["mode"] as? String ?? "").capitalized
                let tonic = event["tonic"] as? Int
                let names = ["C", "C♯", "D", "E♭", "E", "F", "F♯", "G", "A♭", "A", "B♭", "B"]
                let mood = tonic.map { names[(($0 % 12) + 12) % 12] + " " + mode } ?? mode
                if let id = event["library_id"] as? String {
                    let piece = LibraryPiece(id: id, title: event["title"] as? String ?? "",
                                             composer: event["composer"] as? String ?? "",
                                             duration: event["duration"] as? Double ?? 0)
                    libraryPiece = piece
                    sections = []
                    currentPieceID = id
                    playbackOffset = event["position"] as? Double ?? 0
                    currentPieceStartedAt = Date()
                    detail = "\(piece.title) · \(piece.composer)"
                    continue
                }
                libraryPiece = nil
                remember(event)
                if let title = event["title"] as? String {
                    detail = "Aria · \(title)"
                    continue
                }
                detail = "\(style == "Auto" ? "Original" : style) piano · \(mood.isEmpty ? "continuous play" : mood)"
            case "paused":
                playbackOffset = event["position"] as? Double ?? playbackOffset
                currentPieceStartedAt = nil
                clearKeyboard()
                detail = "Paused · your place is saved"
            case "stopping": detail = "Letting the piano settle…"
            case "error":
                wantsPlayback = false
                editorOpening = false
                clearKeyboard()
                detail = event["message"] as? String ?? "Unable to play. Try again."
            default: detail = "Ready for another piece."
            }
        }
        if pending.count > 65536 { pending.removeAll() }
    }

    private func remember(_ event: [String: Any]) {
        guard let id = event["piece_id"] as? String,
              let seed = event["seed"] as? Int else { return }
        let previous = history.first { $0.id == id }
        if let spans = event["sections"] as? [[String: Any]] {
            sections = spans.compactMap(PieceSection.init)
        } else if id != currentPieceID {
            sections = []
        }
        let record = PieceRecord(
            id: id,
            heardAt: Date(timeIntervalSince1970: event["heard_at"] as? Double ?? Date().timeIntervalSince1970),
            style: event["style"] as? String ?? "original",
            blueprint: event["blueprint"] as? String ?? "developmental_arch",
            expression: event["expression"] as? String ?? "Natural",
            meter: event["meter"] as? String ?? meter,
            seed: seed,
            duration: event["duration"] as? Double ?? previous?.duration ?? 0,
            rating: previous?.rating ?? event["rating"] as? String ?? "unmarked",
            notes: previous?.notes ?? []
        )
        currentPieceID = id
        playbackOffset = event["position"] as? Double ?? 0
        currentPieceStartedAt = Date()
        history.removeAll { $0.id == id }
        history.insert(record, at: 0)
        var ordinary = 0
        history = history.filter { item in
            if item.rating != "unmarked" || !item.notes.isEmpty { return true }
            ordinary += 1
            return ordinary <= 25
        }
        saveHistory()
    }

    private func saveHistory() {
        if let data = try? JSONEncoder().encode(history) {
            UserDefaults.standard.set(data, forKey: "pieceHistory")
        }
    }

    func copyReference(_ piece: PieceRecord) {
        NSPasteboard.general.clearContents()
        NSPasteboard.general.setString(piece.reference, forType: .string)
        detail = "Copied song reference \(piece.reference)."
    }

    func setRating(_ id: String, _ rating: String) {
        guard let index = history.firstIndex(where: { $0.id == id }) else { return }
        history[index].rating = history[index].rating == rating ? "unmarked" : rating
        saveHistory()
        syncFeedback(history[index])
    }

    func addNote(_ id: String, seconds: Double, reason: String) {
        guard let index = history.firstIndex(where: { $0.id == id }) else { return }
        let cleaned = reason.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !cleaned.isEmpty else { return }
        history[index].notes.append(PieceFeedbackNote(
            id: UUID(), seconds: max(0, min(seconds, history[index].duration)), reason: String(cleaned.prefix(1000))))
        saveHistory()
        syncFeedback(history[index])
    }

    func removeNote(_ pieceID: String, noteID: UUID) {
        guard let index = history.firstIndex(where: { $0.id == pieceID }) else { return }
        history[index].notes.removeAll { $0.id == noteID }
        saveHistory()
        syncFeedback(history[index])
    }

    func currentPosition(for id: String, at date: Date = Date()) -> Double {
        let duration = currentDuration
        guard id == currentPieceID, duration > 0 else { return 0 }
        if state == "paused" { return min(duration, max(0, playbackOffset)) }
        guard state == "playing", let started = currentPieceStartedAt else { return 0 }
        return min(duration, max(0, playbackOffset + date.timeIntervalSince(started)))
    }

    private func syncFeedback(_ piece: PieceRecord) {
        do {
            try startEngine()
            let notes = piece.notes.map { ["seconds": $0.seconds, "reason": $0.reason] as [String: Any] }
            send(["command": "feedback", "piece_id": piece.id,
                  "rating": piece.rating, "notes": notes])
        } catch {
            state = "error"
            detail = "Saved your feedback here, but could not update the score archive."
        }
    }

    func replay(_ id: String) {
        guard canReplayHistory else { return }
        do {
            customizationPreparation?.cancel()
            wantsPlayback = true
            try startEngine()
            send(["command": "volume", "value": volume])
            guard send(["command": "replay", "piece_id": id, "output_mode": outputMode]) else { return }
            state = "loading"
            detail = "Preparing that performance again…"
        } catch {
            wantsPlayback = false
            state = "error"
            detail = error.localizedDescription
        }
    }

    private var keyboardOutputDelay = 0.0

    private func scheduleKeyChanges(_ changes: [[String: Any]], outputDelay: Double) {
        guard showKeyboard else { return }
        if abs(keyboardOutputDelay - outputDelay) > 0.001 {
            clearKeyboard()
            keyboardOutputDelay = outputDelay
        }
        let generation = keyboardGeneration
        for change in changes {
            guard let note = change["note"] as? Int,
                  let pressed = change["pressed"] as? Bool else { continue }
            let delay = max(0, change["offset"] as? Double ?? 0) + max(0, min(10, outputDelay))
            if delay == 0 {
                setKey(note, pressed: pressed, generation: generation)
            } else {
                Task { @MainActor [weak self] in
                    try? await Task.sleep(nanoseconds: UInt64(delay * 1_000_000_000))
                    self?.setKey(note, pressed: pressed, generation: generation)
                }
            }
        }
    }

    private func setKey(_ note: Int, pressed: Bool, generation: Int) {
        guard generation == keyboardGeneration, showKeyboard else { return }
        visualState.setKey(note, pressed: pressed)
    }

    private func clearKeyboard() {
        keyboardGeneration += 1
        visualState.clear()
    }

    func toggleKeyboard() {
        showKeyboard.toggle()
        UserDefaults.standard.set(showKeyboard, forKey: "showKeyboard")
        if !showKeyboard { clearKeyboard() }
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

    private var playCommand: [String: Any] {
        if writer == "aria" { return ["command": "aria", "genre": ariaGenre, "output_mode": outputMode] }
        return ["command": "play", "style": character, "coherence": coherence,
                "customization": customization, "meter": meter,
                "journey": journey, "mode": mood, "blueprint": blueprint, "auto_options": autoOptions,
                "output_mode": outputMode]
    }

    func changeWriter(_ value: String) {
        writer = value
        UserDefaults.standard.set(value, forKey: "writer")
        prepare()
    }

    func changeAriaGenre(_ value: String) {
        ariaGenre = value
        UserDefaults.standard.set(value, forKey: "ariaGenre")
        prepare()
    }

    func prepare() {
        customizationPreparation?.cancel()
        customizationPreparation = nil
        UserDefaults.standard.set(character, forKey: "character")
        guard !active && !shuttingDown else { return }
        do {
            try startEngine()
            send(["command": "volume", "value": volume])
            guard send(playCommand.merging(writer == "aria" ? ["prepare": true] : ["command": "prepare"]) { $1 })
            else { return }
            state = "preparing"
            detail = outputMode == "midi" ? "Preparing MIDI… Play whenever you’re ready."
                   : outputMode == "pianodisc" ? "Preparing PianoDisc… Play whenever you’re ready."
                   : "Warming your piano… Play whenever you’re ready."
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
        if state == "playing" {
            clearKeyboard()
            guard send(["command": "pause"]) else { return }
        } else if state == "paused" {
            guard send(["command": "resume"]) else { return }
        } else {
            do {
                wantsPlayback = true
                try startEngine()
                send(["command": "volume", "value": volume])
                guard send(playCommand) else { return }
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

    func stop() {
        guard state == "playing" || state == "paused" || state == "loading" else { return }
        wantsPlayback = false
        prepareAfterStop = true
        clearKeyboard()
        guard send(["command": "stop"]) else { return }
        state = "stopping"
    }

    /// Play performed MIDI files in order, starting at `index`; the queue repeats.
    func playLibrary(_ queue: [LibraryPiece], at index: Int) {
        guard !queue.isEmpty, !libraryBusy else { return }
        let start = (index % queue.count + queue.count) % queue.count
        do {
            customizationPreparation?.cancel()
            wantsPlayback = true
            try startEngine()
            send(["command": "volume", "value": volume])
            guard send(["command": "library", "piece_ids": (queue[start...] + queue[..<start]).map(\.id),
                        "output_mode": outputMode]) else { return }
            libraryQueue = queue
            clearKeyboard()
            state = "loading"
            detail = "Preparing \(queue[start].title)…"
        } catch {
            wantsPlayback = false
            state = "error"
            detail = error.localizedDescription
        }
    }

    private func stepLibrary(_ step: Int) -> Bool {
        guard let piece = libraryPiece,
              let index = libraryQueue.firstIndex(where: { $0.id == piece.id }) else { return false }
        playLibrary(libraryQueue, at: index + step)
        return true
    }

    /// Leave the library and return to newly composed music.
    func playOriginal() {
        guard !libraryBusy else { return }
        libraryPiece = nil
        next()
    }

    func previous() {
        if stepLibrary(-1) { return }
        guard let id = previousPieceID, state != "loading", state != "stopping" else { return }
        do {
            customizationPreparation?.cancel()
            wantsPlayback = true
            try startEngine()
            send(["command": "volume", "value": volume])
            guard send(["command": "replay", "piece_id": id, "output_mode": outputMode]) else { return }
            clearKeyboard()
            state = "loading"
            detail = "Returning to the previous piece…"
        } catch {
            wantsPlayback = false
            state = "error"
            detail = error.localizedDescription
        }
    }

    func next() {
        if stepLibrary(1) { return }
        guard state != "loading", state != "stopping" else { return }
        do {
            customizationPreparation?.cancel()
            wantsPlayback = true
            try startEngine()
            send(["command": "volume", "value": volume])
            guard send(playCommand) else { return }
            clearKeyboard()
            UserDefaults.standard.set(character, forKey: "character")
            state = "loading"
            detail = "Preparing a new piece…"
        } catch {
            wantsPlayback = false
            state = "error"
            detail = error.localizedDescription
        }
    }

    func seek(by delta: Double) {
        guard let id = currentPieceID, state == "playing" || state == "paused" else { return }
        seek(to: currentPosition(for: id) + delta)
    }

    func seek(to seconds: Double) {
        guard currentPieceID != nil, state == "playing" || state == "paused" else { return }
        let target = max(0, min(currentDuration, seconds))
        playbackOffset = target
        if state == "playing" { currentPieceStartedAt = Date() }
        clearKeyboard()
        send(["command": "seek", "seconds": target])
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
                        "customization": customization, "meter": meter,
                        "journey": journey, "mode": mood, "blueprint": blueprint, "auto_options": autoOptions]) else { return }
            editorOpening = true
        } catch {
            editorOpening = false
            state = "error"
            detail = error.localizedDescription
        }
    }

    func changeOutputMode(_ value: String) {
        guard !active && value != outputMode else { return }
        outputMode = value
        UserDefaults.standard.set(value, forKey: "outputMode")
        customizationPreparation?.cancel()
        if process?.isRunning == true {
            prepareAfterRestart = true
            state = "loading"
            detail = "Changing output…"
            send(["command": "quit"])
        } else {
            prepare()
        }
    }

    func changeJourney(_ value: String) {
        guard !parametersLocked && value != journey else { return }
        journey = value
        UserDefaults.standard.set(value, forKey: "journey")
        prepare()
    }

    func changeMood(_ value: String) {
        guard !parametersLocked else { return }
        mood = value
        UserDefaults.standard.set(value, forKey: "mood")
        prepare()
    }

    func changeBlueprint(_ value: String) {
        guard !parametersLocked else { return }
        blueprint = value
        UserDefaults.standard.set(value, forKey: "blueprint")
        prepare()
    }

    func panic() {
        wantsPlayback = false
        prepareAfterStop = false
        clearKeyboard()
        guard send(["command": "stop"]) else { return }
        state = "stopping"
        detail = "Releasing all notes…"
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

    func changeArpeggioShape(_ value: String) {
        arpeggioShape = value
        resolvedArpeggioShape = ""
        UserDefaults.standard.set(value, forKey: "arpeggioShape")
        scheduleCustomizationPreparation()
    }

    func changeChordShape(_ value: String) {
        chordShape = value
        resolvedChordShape = ""
        UserDefaults.standard.set(value, forKey: "chordShape")
        scheduleCustomizationPreparation()
    }

    func changeRightHandIdea(_ value: String) {
        rightHandIdea = value
        resolvedRightHandIdea = ""
        UserDefaults.standard.set(value, forKey: "rightHandIdea")
        scheduleCustomizationPreparation()
    }

    func changeTouch(_ value: Double) {
        touch = value
        UserDefaults.standard.set(value, forKey: "touch")
        scheduleCustomizationPreparation()
    }

    func changeExpression(_ value: Double) {
        resolvedExpression = ""
        expression = value
        UserDefaults.standard.set(value, forKey: "expression")
        scheduleCustomizationPreparation()
    }

    func resetCustomization() {
        expression = 0.5
        UserDefaults.standard.set(expression, forKey: "expression")
        pace = 0.5
        texture = 0.5
        rightHandIdea = "auto"
        arpeggioShape = "auto"
        chordShape = "auto"
        resolvedArpeggioShape = ""
        resolvedChordShape = ""
        UserDefaults.standard.set(arpeggioShape, forKey: "arpeggioShape")
        UserDefaults.standard.set(chordShape, forKey: "chordShape")
        touch = 0.5
        coherence = 0.7
        UserDefaults.standard.set(pace, forKey: "pace")
        UserDefaults.standard.set(texture, forKey: "texture")
        UserDefaults.standard.set(rightHandIdea, forKey: "rightHandIdea")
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

// Note-rate updates must never invalidate transport, settings, or the structure sidebar.
@MainActor
final class PerformanceVisualState: ObservableObject {
    private(set) var activeNotes: Set<Int> = []
    private(set) var attacks: [VisualAttack] = []

    func setKey(_ note: Int, pressed: Bool) {
        guard pressed || activeNotes.contains(note) else { return }
        objectWillChange.send()
        if pressed {
            activeNotes.insert(note)
            let now = ProcessInfo.processInfo.systemUptime
            attacks.removeAll { now - $0.time > 4 }
            attacks.append(VisualAttack(note: note, time: now))
            if attacks.count > 128 { attacks.removeFirst(attacks.count - 128) }
        } else { activeNotes.remove(note) }
    }

    func clear() {
        guard !activeNotes.isEmpty || !attacks.isEmpty else { return }
        objectWillChange.send()
        activeNotes.removeAll()
        attacks.removeAll()
    }
}

struct ImmersiveAuroraView: View {
    @ObservedObject var player: Player
    let mode: String
    let exit: () -> Void
    private var busy: Bool { player.state == "loading" || player.state == "stopping" }
    private var canSeek: Bool { player.state == "playing" || player.state == "paused" }

    var body: some View {
        ImmersiveAuroraSurface(visualState: player.visualState, playing: player.state == "playing", mode: mode)
            .ignoresSafeArea()
            .overlay(alignment: .bottom) {
                VStack(spacing: 10) {
                    HStack(spacing: 16) {
                        Button(action: exit) { Image(systemName: "arrow.down.right.and.arrow.up.left") }
                            .keyboardShortcut(.escape, modifiers: [])
                            .help("Back to player (Escape)")
                            .accessibilityLabel("Back to player")
                        Spacer(minLength: 0)
                        Button(action: player.previous) { Image(systemName: "backward.end.fill") }
                            .disabled(player.previousPieceID == nil || busy)
                            .help("Previous piece").accessibilityLabel("Previous piece")
                        Button { player.seek(by: -10) } label: { Image(systemName: "gobackward.10") }
                            .disabled(!canSeek).help("Rewind 10 seconds").accessibilityLabel("Rewind 10 seconds")
                        Button(action: player.toggle) {
                            Image(systemName: player.state == "playing" ? "pause.fill" : "play.fill")
                                .font(.system(size: 18, weight: .semibold))
                                .frame(width: 42, height: 36)
                                .background(.white.opacity(0.13), in: RoundedRectangle(cornerRadius: 10))
                        }
                        .keyboardShortcut(.space, modifiers: [])
                        .disabled(busy)
                        .help(player.state == "playing" ? "Pause (Space)" : "Play (Space)")
                        .accessibilityLabel(player.state == "playing" ? "Pause" : "Play")
                        Button { player.seek(by: 10) } label: { Image(systemName: "goforward.10") }
                            .disabled(!canSeek).help("Forward 10 seconds").accessibilityLabel("Forward 10 seconds")
                        Button(action: player.next) { Image(systemName: "forward.end.fill") }
                            .disabled(busy).help("Next piece").accessibilityLabel("Next piece")
                        Spacer(minLength: 0)
                    }
                    .buttonStyle(.plain)
                    .font(.system(size: 16, weight: .medium))
                    if let id = player.currentPieceID, player.currentDuration > 0, canSeek {
                        ImmersivePlaybackProgress(player: player, pieceID: id)
                    } else {
                        Text(player.detail).font(.caption).foregroundStyle(.secondary).lineLimit(1)
                    }
                }
                .padding(.horizontal, 18)
                .padding(.vertical, 12)
                .frame(maxWidth: 540)
                .background(.ultraThinMaterial, in: RoundedRectangle(cornerRadius: 18))
                .overlay(RoundedRectangle(cornerRadius: 18).strokeBorder(.white.opacity(0.1)))
                .padding(20)
            }
            .preferredColorScheme(.dark)
    }
}

struct ImmersivePlaybackProgress: View {
    @ObservedObject var player: Player
    let pieceID: String
    @State private var scrubbing = false
    @State private var scrubPosition = 0.0
    private func time(_ seconds: Double) -> String {
        let total = max(0, Int(seconds))
        return String(format: "%d:%02d", total / 60, total % 60)
    }
    var body: some View {
        TimelineView(.periodic(from: .now, by: 0.25)) { timeline in
            let position = scrubbing ? scrubPosition : player.currentPosition(for: pieceID, at: timeline.date)
            HStack(spacing: 10) {
                Text(time(position)).frame(width: 36, alignment: .trailing)
                Slider(value: Binding(get: { position }, set: { scrubPosition = $0 }),
                       in: 0...max(1, player.currentDuration), onEditingChanged: { editing in
                    if editing { scrubPosition = player.currentPosition(for: pieceID) }
                    scrubbing = editing
                    if !editing { player.seek(to: scrubPosition) }
                })
                .tint(.white.opacity(0.8))
                .accessibilityLabel("Playback position")
                Text(time(player.currentDuration)).frame(width: 36, alignment: .leading)
            }
            .font(.system(size: 11, design: .monospaced))
            .foregroundStyle(.white.opacity(0.65))
        }
    }
}

struct ImmersiveAuroraSurface: View {
    @ObservedObject var visualState: PerformanceVisualState
    let playing: Bool
    let mode: String
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    var body: some View {
        AuroraMetalView(activeNotes: visualState.activeNotes, attacks: visualState.attacks,
                        playing: playing, reduceMotion: reduceMotion, edgeToEdge: true,
                        orbit: mode == "orbit", prism: mode == "prism")
            .accessibilityLabel("Full screen \(mode == "prism" ? "Kaleidoscope" : mode == "orbit" ? "Orbit" : "Aurora") music visualizer. Press Escape to return to the player; Space to play or pause.")
    }
}

struct PerformanceVisualizerPanel: View {
    @ObservedObject var visualState: PerformanceVisualState
    let playing: Bool
    @Binding var visualizerMode: String
    @Binding var immersiveVisualizer: Bool
    var body: some View {
        VStack(spacing: 16) {
            HStack {
                VStack(alignment: .leading, spacing: 3) {
                    Text("LIVE PERFORMANCE")
                        .font(.caption2.weight(.semibold))
                        .tracking(1.4)
                        .foregroundStyle(.secondary)
                    Text(visualizerMode == "aurora" ? "Prismatic Aurora" : visualizerMode == "orbit" ? "Celestial Orbit" : visualizerMode == "prism" ? "Kaleidoscope" : activeNoteSummary)
                        .font(.title3.weight(.medium))
                }
                Spacer(minLength: 8)
                Picker("Visualizer", selection: $visualizerMode) {
                    Text("Keyboard").tag("keyboard")
                    Text("Aurora").tag("aurora")
                    Text("Orbit").tag("orbit")
                    Text("Kaleidoscope").tag("prism")
                }
                .pickerStyle(.segmented)
                .labelsHidden()
                .frame(maxWidth: 360)
                if visualizerMode != "keyboard" {
                    Button { immersiveVisualizer = true } label: {
                        Image(systemName: "arrow.up.left.and.arrow.down.right")
                    }
                    .buttonStyle(.plain)
                    .help("Immerse in visualizer")
                    .accessibilityLabel("Immerse in visualizer")
                }
            }
            if visualizerMode != "keyboard" {
                AuroraVisualizer(activeNotes: visualState.activeNotes,
                                 attacks: visualState.attacks, playing: playing, mode: visualizerMode)
                    .frame(height: 440)
            } else {
                GeometryReader { geometry in
                    PianoKeyboardView(activeNotes: visualState.activeNotes, height: geometry.size.height)
                }
                .aspectRatio(4.5, contentMode: .fit)
            }
        }
        .padding(20)
        .frame(maxWidth: 1200)
        .transition(.opacity)
    }

    private var activeNoteSummary: String {
        if !playing { return "Ready at the keys" }
        if visualState.activeNotes.isEmpty { return "Listening for the next phrase" }
        return visualState.activeNotes.count == 1 ? "1 key held" : "\(visualState.activeNotes.count) keys held"
    }

}

// Kept on the same output-latency clock as the keys, including repeated attacks.
struct VisualAttack {
    let note: Int
    let time: TimeInterval
}

struct AuroraVisualizer: View {
    let activeNotes: Set<Int>
    let attacks: [VisualAttack]
    let playing: Bool
    let mode: String
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    var body: some View {
        AuroraMetalView(activeNotes: activeNotes, attacks: attacks, playing: playing,
                        reduceMotion: reduceMotion, orbit: mode == "orbit", prism: mode == "prism")
        .background(Color(red: 0.012, green: 0.018, blue: 0.045))
        .overlay(alignment: .topLeading) {
            VStack(alignment: .leading, spacing: 5) {
                Text(mode == "prism" ? "K A L E I D O S C O P E" : mode == "orbit" ? "O R B I T" : "A U R O R A").font(.system(size: 11, weight: .semibold, design: .monospaced))
                Text(mode == "prism" ? "A faceted tunnel shaped by the notes" : mode == "orbit" ? "Each pitch finds its own path" : playing ? "A living sculpture of your performance" : "Light follows every note")
                    .font(.system(size: 11)).foregroundStyle(.white.opacity(0.45))
            }
            .foregroundStyle(.white.opacity(0.85)).padding(22)
            .allowsHitTesting(false)
        }
        .overlay(alignment: .bottom) {
            HStack {
                Text(mode == "prism" ? "LOW SPACE" : mode == "orbit" ? "LOW ORBITS" : "BASS")
                Rectangle().fill(LinearGradient(colors: mode == "prism" ? [.mint, .yellow] : mode == "orbit" ? [.orange, .mint] : [.cyan, .blue, .purple, .pink, .orange],
                                               startPoint: .leading, endPoint: .trailing))
                    .frame(height: 1).opacity(0.5)
                Text(mode == "prism" ? "HIGH SPACE" : mode == "orbit" ? "HIGH ORBITS" : "TREBLE")
            }
            .font(.system(size: 8, weight: .medium, design: .monospaced))
            .tracking(2).foregroundStyle(.white.opacity(0.4)).padding(22)
            .allowsHitTesting(false)
        }
        .clipShape(RoundedRectangle(cornerRadius: 22))
        .overlay(RoundedRectangle(cornerRadius: 22).strokeBorder(.white.opacity(0.09)))
        .shadow(color: .indigo.opacity(0.15), radius: 24, y: 12)
        .accessibilityElement(children: .ignore)
        .accessibilityLabel(mode == "prism" ? "Kaleidoscope music visualizer" : mode == "orbit" ? "Celestial Orbit music visualizer" : "Prismatic Aurora music visualizer")
        .accessibilityValue("\(activeNotes.count) keys held. Bass on the left, treble on the right.")
    }

}

struct PianoKeyboardView: View {
    let activeNotes: Set<Int>
    var height: CGFloat = 72
    private let notes = Array(21...108)
    private func isBlack(_ note: Int) -> Bool { [1, 3, 6, 8, 10].contains(note % 12) }

    var body: some View {
        ZStack {
            RoundedRectangle(cornerRadius: 18, style: .continuous)
                .fill(LinearGradient(colors: [Color(white: 0.13), Color(white: 0.045)],
                                     startPoint: .top, endPoint: .bottom))
                .shadow(color: .black.opacity(0.42), radius: 18, y: 10)
            Canvas { context, size in
                let keyboard = CGRect(x: 18, y: 24, width: size.width - 36, height: size.height - 42)
                let whiteNotes = notes.filter { !isBlack($0) }
                let whiteWidth = keyboard.width / CGFloat(whiteNotes.count)

                // A slim felt rail visually seats the keys inside the piano case.
                let felt = CGRect(x: keyboard.minX, y: keyboard.minY - 3,
                                  width: keyboard.width, height: 6)
                context.fill(Path(felt), with: .linearGradient(
                    Gradient(colors: [Color(red: 0.31, green: 0.08, blue: 0.07),
                                      Color(red: 0.12, green: 0.025, blue: 0.02)]),
                    startPoint: CGPoint(x: felt.midX, y: felt.minY),
                    endPoint: CGPoint(x: felt.midX, y: felt.maxY)))

                for (index, note) in whiteNotes.enumerated() {
                    let pressed = activeNotes.contains(note)
                    let inset: CGFloat = 0.65
                    let drop: CGFloat = pressed ? 4 : 0
                    let rect = CGRect(x: keyboard.minX + CGFloat(index) * whiteWidth + inset,
                                      y: keyboard.minY + drop,
                                      width: max(1, whiteWidth - inset * 2),
                                      height: keyboard.height - drop)
                    context.fill(Path(roundedRect: rect, cornerRadius: 2.5), with: .linearGradient(
                        Gradient(colors: pressed
                            ? [Color(red: 0.52, green: 0.78, blue: 0.68),
                               Color(red: 0.25, green: 0.48, blue: 0.41)]
                            : [Color(white: 0.995), Color(white: 0.91)]),
                        startPoint: CGPoint(x: rect.midX, y: rect.minY),
                        endPoint: CGPoint(x: rect.midX, y: rect.maxY)))
                    context.stroke(Path(roundedRect: rect, cornerRadius: 2.5),
                                   with: .color(.black.opacity(pressed ? 0.5 : 0.24)), lineWidth: 0.7)
                    if note == 60 {
                        let dot = CGRect(x: rect.midX - 1.5, y: rect.maxY - 13, width: 3, height: 3)
                        context.fill(Path(ellipseIn: dot), with: .color(.black.opacity(0.24)))
                    }
                }

                let blackWidth = whiteWidth * 0.60
                for note in notes where isBlack(note) {
                    let pressed = activeNotes.contains(note)
                    let precedingWhites = notes.filter { $0 < note && !isBlack($0) }.count
                    let drop: CGFloat = pressed ? 3 : 0
                    let rect = CGRect(x: keyboard.minX + CGFloat(precedingWhites) * whiteWidth - blackWidth / 2,
                                      y: keyboard.minY + drop, width: blackWidth,
                                      height: keyboard.height * 0.61 - drop)
                    context.drawLayer { layer in
                        layer.addFilter(.shadow(color: .black.opacity(0.55), radius: 2, x: 0, y: 3))
                        layer.fill(Path(roundedRect: rect, cornerRadius: 2.5), with: .linearGradient(
                            Gradient(colors: pressed
                                ? [Color(red: 0.88, green: 0.67, blue: 0.30),
                                   Color(red: 0.50, green: 0.31, blue: 0.08)]
                                : [Color(white: 0.22), Color(white: 0.025)]),
                            startPoint: CGPoint(x: rect.midX, y: rect.minY),
                            endPoint: CGPoint(x: rect.midX, y: rect.maxY)))
                        let highlight = CGRect(x: rect.minX + 1.2, y: rect.minY + 1,
                                               width: max(1, rect.width - 2.4), height: 1)
                        layer.fill(Path(highlight), with: .color(.white.opacity(pressed ? 0.34 : 0.13)))
                    }
                }
            }
            .padding(3)
        }
        .frame(height: height)
        .accessibilityElement(children: .ignore)
        .accessibilityLabel(activeNotes.isEmpty ? "Piano keyboard" : "Piano keyboard, \(activeNotes.count) keys pressed")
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
    @AppStorage("showStructure") private var showStructure = true
    @AppStorage("visualizerMode") private var visualizerMode = "aurora"
    @State private var immersiveVisualizer = false
    @State private var enteredFullScreenForAurora = false
    @State private var personalizationExpanded = false
    @State private var showingHistory = false
    @Environment(\.openWindow) private var openWindow
    @State private var feedbackTarget: FeedbackNoteTarget?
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
    private let blueprintChoices = [
        ("developmental_arch", "Developmental Arch"),
        ("ground", "Ground Variations"),
        ("refrain", "Refrain & Episodes"),
        ("auto", "Random each song")
    ]
    private let blueprintDescriptions = [
        "developmental_arch": "Develops through expressive phrases, then returns home changed.",
        "ground": "Reworks a repeating harmonic ground, then strips it back.",
        "refrain": "Alternates contrasting episodes with a familiar returning theme.",
        "auto": "Chooses a Developmental Arch or Refrain & Episodes each song."
    ]
    private func selectorFace(_ summary: String) -> some View {
        HStack(spacing: 6) {
            Text(summary).font(.body).lineLimit(1).truncationMode(.tail)
            Spacer(minLength: 0)
            Image(systemName: "chevron.up.chevron.down").font(.caption2)
        }
        .padding(.horizontal, 12)
        .frame(width: 166, height: 36)
        .background(RoundedRectangle(cornerRadius: 7)
            .fill(Color.primary.opacity(0.10)))
        .overlay(RoundedRectangle(cornerRadius: 7)
            .stroke(Color.primary.opacity(0.06), lineWidth: 1))
    }

    private func singleChoiceControl(_ title: String, value: String,
                                     choices: [(String, String)], disabled: Bool,
                                     onChange: @escaping (String) -> Void) -> some View {
        let summary = choices.first { $0.0 == value }?.1 ?? value
        return HStack(spacing: 0) {
            Text(title).foregroundStyle(.secondary)
                .frame(width: 110, alignment: .leading)
            Spacer(minLength: 0)
            Menu {
                ForEach(choices, id: \.0) { option, label in
                    Button(label) { onChange(option) }
                }
            } label: {
                selectorFace(summary)
            }
            .menuStyle(.button)
            .buttonStyle(.plain)
            .menuIndicator(.hidden)
            .frame(width: 166, height: 36)
            .background(RoundedRectangle(cornerRadius: 7).fill(Color.primary.opacity(0.12)))
            .disabled(disabled)
            .accessibilityLabel("\(title): \(summary)")
        }
        .frame(maxWidth: .infinity, alignment: .trailing)
    }

    private func choiceControl(_ title: String, key: String, preference: String,
                               choices: [(String, String)], onChange: @escaping (String) -> Void) -> some View {
        let all = choices.map(\.0)
        let selected = player.selectedOptions(key, preference: preference, all: all)
        let summary = selected.count == all.count ? "All choices" :
            selected.count == 1 ? (choices.first { $0.0 == selected[0] }?.1 ?? selected[0]) :
            selected.count == 2 ? choices.filter { selected.contains($0.0) }.map(\.1).joined(separator: " + ") :
            "\(selected.count) selected"
        return HStack(spacing: 0) {
            Text(title).foregroundStyle(.secondary)
                .lineLimit(1).minimumScaleFactor(0.85)
                .frame(width: 110, alignment: .leading)
            Spacer(minLength: 0)
            Menu {
                ForEach(choices, id: \.0) { value, label in
                    Button {
                        if let next = player.toggleOption(key, value: value,
                                                          preference: preference, all: all) {
                            onChange(next)
                        }
                    } label: {
                        if selected.contains(value) {
                            Label(label, systemImage: "checkmark")
                        } else {
                            Text(label)
                        }
                    }
                }
                Divider()
                Button("Select all") {
                    player.selectAllOptions(key, all: all)
                    onChange("auto")
                }
            } label: {
                selectorFace(summary)
            }
            .menuStyle(.button)
            .buttonStyle(.plain)
            .menuIndicator(.hidden)
            .frame(width: 166, height: 36)
            .background(RoundedRectangle(cornerRadius: 7).fill(Color.primary.opacity(0.12)))
            .disabled(player.parametersLocked)
            .accessibilityLabel("\(title): \(summary). Select one or more choices")
        }
        .frame(maxWidth: .infinity, alignment: .trailing)
        .help("Select one to keep it fixed, or several to vary between them each piece.")
    }
    var body: some View {
        GeometryReader { proxy in
            if immersiveVisualizer {
                ImmersiveAuroraView(player: player, mode: visualizerMode) { immersiveVisualizer = false }
            } else if proxy.size.width >= 860 {
                HStack(spacing: 0) {
                    if showStructure && proxy.size.width >= 1120 {
                        ScrollView(.vertical) {
                            structurePanel(sidebar: true)
                                .padding(16)
                        }
                        .frame(width: 280)
                        .background(Color(nsColor: .controlBackgroundColor))
                        Divider()
                    }
                    ScrollView(.vertical) {
                        listeningArea(showInlineStructure: proxy.size.width < 1120)
                            .frame(minHeight: proxy.size.height)
                    }
                    .frame(maxWidth: .infinity)
                    Divider()
                    ScrollView(.vertical) { settings }
                        .frame(width: 350)
                }
            } else {
                VStack(spacing: 0) {
                    controls.padding(20)
                    Divider()
                    ScrollView(.vertical) {
                        VStack(spacing: 0) {
                            if showStructure { structurePanel().padding(.horizontal, 20) }
                            if player.showKeyboard { keyboardPanel }
                            settings
                        }
                        .frame(maxWidth: 600)
                        .frame(maxWidth: .infinity)
                    }
                }
            }
        }
        .ignoresSafeArea(.container, edges: immersiveVisualizer ? .all : [])
        .frame(minWidth: 380, minHeight: 520)
        .toolbar(immersiveVisualizer ? .hidden : .automatic, for: .windowToolbar)
        .onChange(of: immersiveVisualizer) { enabled in
            guard let window = NSApp.keyWindow ?? NSApp.windows.first(where: { $0.title == "Piano Player" }) else { return }
            if enabled {
                enteredFullScreenForAurora = !window.styleMask.contains(.fullScreen)
                if enteredFullScreenForAurora { window.toggleFullScreen(nil) }
            } else {
                if enteredFullScreenForAurora && window.styleMask.contains(.fullScreen) { window.toggleFullScreen(nil) }
                enteredFullScreenForAurora = false
            }
        }
        .onReceive(NotificationCenter.default.publisher(for: NSWindow.didExitFullScreenNotification)) { _ in
            if immersiveVisualizer { immersiveVisualizer = false }
        }
        .animation(.easeInOut(duration: 0.18), value: player.showKeyboard)
        .background(Color(nsColor: .windowBackgroundColor))
        .toolbar {
            ToolbarItem {
                Button { showStructure.toggle() } label: {
                    Label(showStructure ? "Hide structure" : "Show structure", systemImage: "sidebar.left")
                }
                .help(showStructure ? "Hide piece structure" : "Show piece structure")
                .accessibilityLabel(showStructure ? "Hide piece structure" : "Show piece structure")
            }
            ToolbarItem {
                Button(action: player.toggleKeyboard) {
                    Label(player.showKeyboard ? "Hide visualizer" : "Show visualizer", systemImage: "pianokeys")
                }
                .help(player.showKeyboard ? "Hide visualizer" : "Show visualizer")
            }
            ToolbarItem(placement: .primaryAction) {
                Button(action: toggleFullScreen) {
                    Label("Full Screen", systemImage: "arrow.up.left.and.arrow.down.right")
                }
                .help("Enter or exit full screen")
            }
        }
        .sheet(isPresented: $showingHistory) {
            PieceHistoryView(player: player)
        }
        .sheet(item: $feedbackTarget) { target in
            FeedbackNoteView(player: player, target: target)
        }
    }

    private func listeningArea(showInlineStructure: Bool) -> some View {
        VStack(spacing: 24) {
            Spacer(minLength: 20)
            controls.frame(maxWidth: 480)
            if showStructure && showInlineStructure { structurePanel().frame(maxWidth: 720) }
            if player.showKeyboard { keyboardPanel }
            Spacer(minLength: 20)
        }
        .padding(28)
        .frame(maxWidth: .infinity)
        .background(.regularMaterial)
    }

    private func structurePanel(sidebar: Bool = false) -> some View {
        Group {
            if !player.sections.isEmpty {
                TimelineView(.periodic(from: .now, by: 0.25)) { _ in
                    let live = player.state == "playing" || player.state == "paused"
                    let position = player.currentPieceID.map { player.currentPosition(for: $0) } ?? 0
                    let active = live ? player.sections.last(where: { position >= $0.start })?.id : nil
                    VStack(alignment: .leading, spacing: 12) {
                        VStack(alignment: .leading, spacing: 6) {
                            Text("PIECE STRUCTURE")
                                .font(.caption2.weight(.semibold)).tracking(1.4)
                            if let section = player.sections.first(where: { $0.id == active }) {
                                Text("\(player.state == "paused" ? "Paused" : "Now") · \(section.title)")
                                    .font(.caption.weight(.medium))
                            }
                        }
                        .foregroundStyle(.secondary)
                        LazyVGrid(columns: sidebar ? [GridItem(.flexible(), alignment: .leading)] : [GridItem(.adaptive(minimum: 180), alignment: .leading)], spacing: 8) {
                            ForEach(player.sections) { section in
                                let selected = section.id == active
                                Button { player.seek(to: section.start) } label: {
                                    HStack(spacing: 8) {
                                        Image(systemName: selected ? (player.state == "paused" ? "pause.circle.fill" : "play.circle.fill") : "circle")
                                            .foregroundStyle(selected ? Color.accentColor : Color.secondary)
                                        VStack(alignment: .leading, spacing: 3) {
                                            Text(section.title).font(.callout.weight(selected ? .semibold : .regular))
                                            Text("\(section.barLabel) · \(Int(section.start) / 60):\(String(format: "%02d", Int(section.start) % 60))")
                                                .font(.caption2).foregroundStyle(.secondary)
                                            Text(section.role == section.key ? section.role : "\(section.role) · \(section.key)")
                                                .font(.caption2.monospaced()).foregroundStyle(.secondary)
                                                .fixedSize(horizontal: false, vertical: true)
                                            ForEach(Array(section.details.enumerated()), id: \.offset) { _, detail in
                                                Text(detail)
                                                    .font(.caption2).foregroundStyle(.secondary)
                                                    .fixedSize(horizontal: false, vertical: true)
                                            }
                                        }
                                        Spacer(minLength: 0)
                                    }
                                    .padding(10)
                                    .frame(maxWidth: .infinity, alignment: .leading)
                                    .background(selected ? Color.accentColor.opacity(0.12) : Color.primary.opacity(0.035))
                                    .clipShape(RoundedRectangle(cornerRadius: 8))
                                    .contentShape(Rectangle())
                                }
                                .buttonStyle(.plain)
                                .disabled(!live)
                                .help("Jump to \(section.title)")
                                .accessibilityLabel("\(section.title), \(section.role), bars \(section.firstBar) to \(section.lastBar)\(selected ? ", current section" : ""). \(section.details.joined(separator: ". "))")
                            }
                        }
                    }
                    .padding(.vertical, 12)
                }
            } else if sidebar {
                VStack(alignment: .leading, spacing: 12) {
                    Text("PIECE STRUCTURE").font(.caption2.weight(.semibold)).tracking(1.4)
                    Text("Play a piece to see its sections here.").font(.callout)
                }
                .foregroundStyle(.secondary)
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(.vertical, 12)
            }
        }
    }

    private var keyboardPanel: some View {
        PerformanceVisualizerPanel(visualState: player.visualState, playing: player.state == "playing",
                                   visualizerMode: $visualizerMode, immersiveVisualizer: $immersiveVisualizer)
    }

    private func toggleFullScreen() {
        (NSApp.keyWindow ?? NSApp.windows.first(where: { $0.title == "Piano Player" }))?.toggleFullScreen(nil)
    }

    private var controls: some View {
        VStack(spacing: 16) {
            VStack(spacing: 10) {
                Text("Piano Player").font(.system(size: 29, weight: .medium, design: .serif))
                Text("Original music. Room to breathe.")
                    .font(.subheadline).foregroundStyle(.secondary)
            }
            HStack(spacing: 18) {
                Button(action: player.previous) {
                    Image(systemName: "backward.end.fill").font(.system(size: 16, weight: .medium))
                }
                .disabled(player.previousPieceID == nil || player.state == "loading" || player.state == "stopping")
                .accessibilityLabel("Previous piece")
                .help("Play the previous piece")
                Button { player.seek(by: -10) } label: {
                    Image(systemName: "gobackward.10").font(.system(size: 19, weight: .medium))
                }
                .disabled(player.state != "playing" && player.state != "paused")
                .help("Rewind 10 seconds")
                Button(action: player.toggle) {
                    Image(systemName: player.state == "playing" ? "pause.fill" : "play.fill")
                        .font(.system(size: 24, weight: .medium))
                        .frame(width: 64, height: 64)
                        .foregroundStyle(.white)
                        .background(Color(red: 0.22, green: 0.35, blue: 0.31), in: Circle())
                        .contentShape(Circle())
                }
                .buttonStyle(.plain)
                .keyboardShortcut(.space, modifiers: [])
                .accessibilityLabel(player.state == "playing" ? "Pause" : player.state == "paused" ? "Resume" : "Play")
                .disabled(player.state == "loading" || player.state == "stopping")
                Button { player.seek(by: 10) } label: {
                    Image(systemName: "goforward.10").font(.system(size: 19, weight: .medium))
                }
                .disabled(player.state != "playing" && player.state != "paused")
                .help("Forward 10 seconds")
                Button(action: player.next) {
                    Image(systemName: "forward.end.fill").font(.system(size: 16, weight: .medium))
                }
                .disabled(player.state == "loading" || player.state == "stopping")
                .accessibilityLabel("Next piece")
                .help("Start a new piece")
            }
            if let id = player.currentPieceID, player.currentDuration > 0,
               player.state == "playing" || player.state == "paused" {
                TimelineView(.periodic(from: .now, by: 0.25)) { _ in
                    Slider(value: Binding(
                        get: { player.currentPosition(for: id) },
                        set: { player.seek(to: $0) }
                    ), in: 0...player.currentDuration)
                    .help("Playback position")
                }
            }
            HStack(spacing: 14) {
                Button {
                    openWindow(id: "library")
                } label: {
                    Label("Library", systemImage: "music.note.list")
                }
                .help("Play real pieces from your MIDI library")
                if player.libraryPiece != nil {
                    Button("Original music", action: player.playOriginal)
                        .disabled(player.libraryBusy)
                        .help("Return to newly composed pieces")
                }
                Button {
                    showingHistory = true
                } label: {
                    Label("History", systemImage: "clock.arrow.circlepath")
                }
                .disabled(player.history.isEmpty)
                if let id = player.currentPieceID,
                   let piece = player.history.first(where: { $0.id == id }) {
                    Button {
                        player.setRating(id, "good")
                    } label: {
                        Image(systemName: piece.isGood ? "hand.thumbsup.fill" : "hand.thumbsup")
                    }
                    .help("Mark this piece as good sounding.")
                    Button {
                        player.setRating(id, "bad")
                    } label: {
                        Image(systemName: piece.isBad ? "hand.thumbsdown.fill" : "hand.thumbsdown")
                    }
                    .help("Mark this piece as not good sounding.")
                    Button {
                        feedbackTarget = FeedbackNoteTarget(piece: piece, seconds: player.currentPosition(for: id))
                    } label: {
                        Label("Note", systemImage: "text.badge.plus")
                    }
                    .help("Note the current moment and explain why it stood out.")
                }
            }
            .font(.caption)
            if let id = player.currentPieceID,
               let piece = player.history.first(where: { $0.id == id }) {
                Button {
                    player.copyReference(piece)
                } label: {
                    Label("Song \(piece.shortReference)", systemImage: "doc.on.doc")
                        .monospaced()
                }
                .font(.caption2)
                .help("Copy \(piece.reference) to reference this exact performance in ChatGPT.")
            }
            VStack(spacing: 10) {
                HStack(spacing: 7) {
                    if player.state == "loading" || player.state == "preparing" || player.state == "stopping" {
                        ProgressView().controlSize(.small)
                    }
                    Text(player.state == "playing" ? "Playing" : player.state == "paused" ? "Paused" : player.state == "loading" ? "Getting ready" : player.state == "preparing" ? "Warming up" : player.state == "error" ? "Something needs attention" : player.state == "stopping" ? "Stopping" : "Ready when you are")
                        .font(.subheadline.weight(.medium))
                }
                if (player.state == "playing" || player.state == "paused"), let meter = player.currentMeter {
                    Text("Meter · \(meter)")
                        .font(.caption.weight(.medium))
                        .foregroundStyle(.secondary)
                        .accessibilityLabel("Current meter: \(meter)")
                }
                Text(player.detail).font(.caption).foregroundStyle(.secondary)
                    .multilineTextAlignment(.center).lineLimit(3)
                    .fixedSize(horizontal: false, vertical: true)
                    .textSelection(.enabled)
                if player.state == "error" {
                    Button("Reveal Logs") { player.revealLogs() }
                        .font(.caption)
                }
            }
            volumeControl
        }
    }

    private var settings: some View {
        VStack(alignment: .leading, spacing: 14) {
            Text("Shape the music").font(.title3.weight(.semibold))
            Text("Changes apply to the next piece.")
                .font(.caption).foregroundStyle(.secondary)
            Divider()
            singleChoiceControl("Output", value: player.outputMode,
                                choices: [("instrument", "Instrument"), ("midi", "MIDI"),
                                          ("both", "Both"), ("pianodisc", "PianoDisc")],
                                disabled: player.active,
                                onChange: player.changeOutputMode)
            Text(player.outputMode == "midi"
                 ? "Sends expressive notes and sustain through the Piano Player virtual MIDI port."
                 : player.outputMode == "pianodisc"
                 ? "Plays a PianoDisc player piano: sends its encoded control signal to the audio output selected in macOS, such as a Bluetooth receiver on the piano. Leave the Mac's volume at a level that works and use this app's volume slider for loudness: it changes how hard the keys strike, never the pedal."
                 : player.outputMode == "both"
                 ? "Plays through System Default and sends the same performance over MIDI."
                 : "System Default: follows the audio output selected in macOS.")
                .font(.caption).foregroundStyle(.secondary)
                .fixedSize(horizontal: false, vertical: true)
                .frame(maxWidth: .infinity, alignment: .leading)
            singleChoiceControl("Music", value: player.writer,
                                choices: [("composer", "Composer"), ("aria", "Aria (AI)")],
                                disabled: player.parametersLocked,
                                onChange: player.changeWriter)
            if player.writer == "aria" {
                Text("New music from a model trained on human pianists. Needs the M1 Max.")
                    .font(.caption).foregroundStyle(.secondary)
                    .fixedSize(horizontal: false, vertical: true)
                singleChoiceControl("Style", value: player.ariaGenre,
                                    choices: [("any", "Any"), ("modern", "Modern"), ("classical", "Classical"),
                                              ("jazz", "Jazz"), ("film and tv", "Film and TV"), ("pop", "Pop"),
                                              ("gospel", "Gospel"), ("bossa nova", "Bossa nova")],
                                    disabled: player.parametersLocked,
                                    onChange: player.changeAriaGenre)
                Text("Each piece grows out of the opening of a song in your library. Only the new part is played.")
                    .font(.caption).foregroundStyle(.secondary)
                    .fixedSize(horizontal: false, vertical: true)
            } else {
                composerSettings
            }
            VStack(spacing: 6) {
                singleChoiceControl("Instrument", value: player.pluginPath,
                                    choices: player.availablePluginPaths.map { path in
                                        (path, URL(fileURLWithPath: path).deletingPathExtension().lastPathComponent)
                                    },
                                    disabled: !player.usesInstrument || player.active ||
                                        player.editorVisible || player.editorOpening,
                                    onChange: player.selectInstrument)
                    .help(player.pluginPath)
                Button("Browse for VST3…", action: player.chooseInstrument)
                    .disabled(!player.usesInstrument || player.active || player.editorVisible || player.editorOpening)
                    .help("Choose a VST3 outside the standard system or user plug-in folders.")
                Button(player.editorVisible ? "Close instrument" : "Instrument…", action: player.toggleEditor)
                    .disabled(!player.usesInstrument || player.editorOpening)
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
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(24)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(Color(nsColor: .windowBackgroundColor))
    }

    /// Everything that shapes the built-in composer's pieces.
    @ViewBuilder private var composerSettings: some View {
        singleChoiceControl("Journey", value: player.journey,
                            choices: [("smooth", "Smooth journey"), ("shuffle", "Shuffle")],
                            disabled: player.parametersLocked,
                            onChange: player.changeJourney)
        Text(player.journey == "smooth"
             ? "Connects related tonal moods with gentle changes in pace and touch."
             : "Chooses each piece’s tonal mood independently.")
            .font(.caption).foregroundStyle(.secondary)
        choiceControl("Mood", key: "mode", preference: player.mood,
                      choices: [("minor", "Minor"), ("major", "Major"), ("dorian", "Dorian"),
                                ("mixolydian", "Mixolydian"), ("lydian", "Lydian")],
                      onChange: player.changeMood)
        Text(player.mood == "auto"
             ? "Varies between the selected moods each piece."
             : "Keeps every new piece in \(player.mood.capitalized).")
            .font(.caption).foregroundStyle(.secondary)
        choiceControl("Character", key: "style", preference: player.character,
                      choices: Array(choices.dropFirst())) { value in
            player.character = value
            player.prepare()
        }
        Text(player.character == "auto"
             ? "Varies between the selected characters each piece."
             : characterDescriptions[player.character] ?? "")
            .font(.caption).foregroundStyle(.secondary)
            .fixedSize(horizontal: false, vertical: true)
            .frame(maxWidth: .infinity, alignment: .leading)
        choiceControl("Right-hand idea", key: "right_hand", preference: player.rightHandIdea,
                      choices: [("melody", "Melodic line"), ("arpeggios", "Arpeggios"),
                                ("chords", "Voiced chords"), ("pedal", "Held top note")],
                      onChange: player.changeRightHandIdea)
        Text(player.rightHandIdea == "auto"
             ? (player.resolvedRightHandIdea.isEmpty ? "Varies between the selected ideas each piece."
                : "This piece: \(player.resolvedRightHandIdea). Chooses again for the next piece.")
             : player.rightHandIdea == "arpeggios" ? "A repeating broken-chord shape carries the tune and follows the harmony."
             : player.rightHandIdea == "chords" ? "A moving top line shapes block, spread, split or rolled chords."
             : player.rightHandIdea == "pedal" ? "An upper note carries across changing harmony and can resolve gently."
             : "A melodic theme develops through the existing phrase and ornament vocabulary.")
            .font(.caption).foregroundStyle(.secondary)
        choiceControl("Arpeggio shape", key: "arpeggio_shape", preference: player.arpeggioShape,
                      choices: [("rising", "Rising"), ("falling", "Falling"),
                                ("wave", "Wave"), ("rolling", "Rolling"), ("anchored", "Anchored"),
                                ("expanding", "Converging / diverging"), ("irregular", "Fixed irregular")],
                      onChange: player.changeArpeggioShape)
        Text(player.resolvedArpeggioShape.isEmpty
             ? "Used when an arpeggio idea is chosen."
             : "This piece: \(player.resolvedArpeggioShape).")
            .font(.caption).foregroundStyle(.secondary)
        choiceControl("Chord shape", key: "chord_shape", preference: player.chordShape,
                      choices: [("block", "Block chords"), ("spread", "Spread chords"),
                                ("thumb-dyad", "Thumb then upper pair"), ("dyad-thumb", "Upper pair then thumb"),
                                ("roll-up", "Roll upward"), ("roll-down", "Roll downward")],
                      onChange: player.changeChordShape)
        Text(player.resolvedChordShape.isEmpty
             ? "Used when a voiced-chord idea is chosen."
             : "This piece: \(player.resolvedChordShape).")
            .font(.caption).foregroundStyle(.secondary)
        choiceControl("Blueprint", key: "blueprint", preference: player.blueprint,
                      choices: Array(blueprintChoices.dropLast()),
                      onChange: player.changeBlueprint)
        Text(player.blueprint == "auto"
             ? "Varies between the selected forms each piece."
             : blueprintDescriptions[player.blueprint] ?? "")
            .font(.caption).foregroundStyle(.secondary)
            .fixedSize(horizontal: false, vertical: true)
            .frame(maxWidth: .infinity, alignment: .leading)
        choiceControl("Meter", key: "meter", preference: player.meter,
                      choices: [("4/4", "4/4 · Steady"), ("3/4", "3/4 · Waltz"),
                                ("6/8", "6/8 · Lilting"), ("12/8", "12/8 · Rolling")]) { value in
            player.meter = value
            UserDefaults.standard.set(value, forKey: "meter")
            player.prepare()
        }
        Text(player.meter == "auto" ? "Varies between the selected meters each piece." :
             player.meter == "3/4" ? "Three beats per bar, with a gentle sway." :
             player.meter == "6/8" ? "Two lilting pulses, each divided into three." :
             player.meter == "12/8" ? "Four rolling pulses, each divided into three." :
             "Four beats per bar, with natural breathing.")
            .font(.caption).foregroundStyle(.secondary)
            .frame(maxWidth: .infinity, alignment: .leading)
        choiceControl("Expression", key: "expression",
                      preference: player.expression == -1 ? "auto" :
                          player.expression == 0 ? "0" : player.expression == 1 ? "1" : "0.5",
                      choices: [("0", "Restrained"), ("0.5", "Natural"), ("1", "Expansive")]) { value in
            player.changeExpression(value == "auto" ? -1 : (Double(value) ?? 0.5))
        }
        Text(player.expression == -1
             ? (player.state == "playing" && !player.resolvedExpression.isEmpty
                ? "This piece: \(player.resolvedExpression). Chooses again for the next piece."
                : "Varies between the selected expression levels each piece.")
             : "Shapes tempo and dynamic breathing around each phrase.")
            .font(.caption).foregroundStyle(.secondary)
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
                Text(player.parametersLocked ? "Pause playback to adjust. Changes are saved automatically."
                                             : player.state == "paused"
                                             ? "Changes apply to the next piece; Resume keeps this one unchanged."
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
            .disabled(player.parametersLocked)
        }
    }

    private var volumeControl: some View {
        VStack(spacing: 8) {
            HStack(spacing: 12) {
                Image(systemName: "speaker.fill").foregroundStyle(.secondary).accessibilityHidden(true)
                Slider(value: Binding(get: { player.volume }, set: { player.changeVolume($0) }), in: 0...1)
                    .accessibilityLabel("Volume")
                    .disabled(!player.usesInstrument && player.outputMode != "pianodisc")
                Image(systemName: "speaker.wave.3.fill").foregroundStyle(.secondary).accessibilityHidden(true)
            }
            Button("Panic · Release all notes", action: player.panic)
                .font(.caption)
                .disabled(!player.active)
        }
        .frame(maxWidth: 320)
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

struct PieceHistoryView: View {
    @ObservedObject var player: Player
    @Environment(\.dismiss) private var dismiss
    @State private var feedbackTarget: FeedbackNoteTarget?

    private static let dateFormatter: DateFormatter = {
        let formatter = DateFormatter()
        formatter.dateStyle = .medium
        formatter.timeStyle = .short
        return formatter
    }()

    var body: some View {
        VStack(alignment: .leading, spacing: 16) {
            HStack {
                VStack(alignment: .leading, spacing: 3) {
                    Text("Listening History").font(.title2.weight(.semibold))
                    Text("Rate whole pieces or attach notes to exact moments. Any piece with feedback is kept.")
                        .font(.caption).foregroundStyle(.secondary)
                }
                Spacer()
                Button("Done") { dismiss() }.keyboardShortcut(.defaultAction)
            }
            List {
                ForEach(player.history) { piece in
                    VStack(alignment: .leading, spacing: 8) {
                        HStack(spacing: 12) {
                            HStack(spacing: 8) {
                                Button {
                                    player.setRating(piece.id, "good")
                                } label: {
                                    Image(systemName: piece.isGood ? "hand.thumbsup.fill" : "hand.thumbsup")
                                        .foregroundStyle(piece.isGood ? Color.green : Color.secondary)
                                }
                                Button {
                                    player.setRating(piece.id, "bad")
                                } label: {
                                    Image(systemName: piece.isBad ? "hand.thumbsdown.fill" : "hand.thumbsdown")
                                        .foregroundStyle(piece.isBad ? Color.orange : Color.secondary)
                                }
                            }
                            .buttonStyle(.plain)
                            VStack(alignment: .leading, spacing: 3) {
                                Text("\(piece.style.capitalized) · \(piece.meter)")
                                    .font(.body.weight(.medium))
                                Text("\(Self.dateFormatter.string(from: piece.heardAt)) · \(piece.expression) · seed \(piece.seed)")
                                    .font(.caption).foregroundStyle(.secondary)
                            }
                            Spacer()
                            Button {
                                player.copyReference(piece)
                            } label: {
                                Label(piece.shortReference, systemImage: "doc.on.doc")
                                    .monospaced()
                            }
                            .help("Copy \(piece.reference) for ChatGPT")
                            Button("Add note") {
                                feedbackTarget = FeedbackNoteTarget(piece: piece, seconds: 0)
                            }
                            Button("Replay") {
                                dismiss()
                                player.replay(piece.id)
                            }
                            .disabled(!player.canReplayHistory)
                        }
                        ForEach(piece.notes) { note in
                            HStack(spacing: 8) {
                                Text(Self.formatTime(note.seconds)).monospacedDigit()
                                    .foregroundStyle(.secondary)
                                Text(note.reason).lineLimit(2)
                                Spacer()
                                Button {
                                    player.removeNote(piece.id, noteID: note.id)
                                } label: {
                                    Image(systemName: "trash")
                                }
                                .buttonStyle(.plain)
                                .help("Delete this note")
                            }
                            .font(.caption)
                            .padding(.leading, 66)
                        }
                    }
                    .padding(.vertical, 4)
                }
            }
        }
        .padding(24)
        .frame(minWidth: 620, minHeight: 420)
        .sheet(item: $feedbackTarget) { target in
            FeedbackNoteView(player: player, target: target)
        }
    }

    static func formatTime(_ seconds: Double) -> String {
        String(format: "%d:%02d", Int(seconds) / 60, Int(seconds) % 60)
    }
}

struct FeedbackNoteView: View {
    @ObservedObject var player: Player
    let target: FeedbackNoteTarget
    @Environment(\.dismiss) private var dismiss
    @State private var seconds: Double
    @State private var reason = ""

    init(player: Player, target: FeedbackNoteTarget) {
        self.player = player
        self.target = target
        _seconds = State(initialValue: target.seconds)
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 18) {
            Text("Note a moment").font(.title2.weight(.semibold))
            Text("\(target.piece.style.capitalized) · \(target.piece.meter)")
                .foregroundStyle(.secondary)
            VStack(alignment: .leading, spacing: 6) {
                HStack {
                    Text("When")
                    Spacer()
                    Text(PieceHistoryView.formatTime(seconds)).monospacedDigit()
                }
                Slider(value: $seconds, in: 0...max(1, target.piece.duration))
                    .accessibilityLabel("Moment in piece")
            }
            VStack(alignment: .leading, spacing: 6) {
                Text("What did you notice, and why was it good or not good?")
                TextEditor(text: $reason)
                    .frame(minHeight: 100)
                    .overlay(RoundedRectangle(cornerRadius: 6).stroke(.separator))
            }
            HStack {
                Spacer()
                Button("Cancel") { dismiss() }
                Button("Save note") {
                    player.addNote(target.piece.id, seconds: seconds, reason: reason)
                    dismiss()
                }
                .keyboardShortcut(.defaultAction)
                .disabled(reason.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
            }
        }
        .padding(24)
        .frame(width: 500)
    }
}

@main
struct PianoPlayerApp: App {
    @NSApplicationDelegateAdaptor(AppDelegate.self) var delegate
    var body: some Scene {
        Window("Piano Player", id: "player") { PlayerView(player: delegate.player) }
            .windowResizability(.contentMinSize)
            .defaultSize(width: 1_030, height: 760)
            .defaultPosition(.center)
            .commands {
                CommandGroup(after: .windowArrangement) {
                    Button("Toggle Full Screen") {
                        (NSApp.keyWindow ?? NSApp.windows.first(where: { $0.title == "Piano Player" }))?.toggleFullScreen(nil)
                    }
                    .keyboardShortcut("f", modifiers: [.command, .control])
                }
                CommandGroup(after: .help) {
                    Button("Show Diagnostics…") { delegate.player.showDiagnostics() }
                }
            }
        Window("Library", id: "library") { LibraryView(player: delegate.player) }
            .defaultSize(width: 1_180, height: 800)
            .keyboardShortcut("l", modifiers: .command)
    }
}
