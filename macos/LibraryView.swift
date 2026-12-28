import SwiftUI

/// One performed MIDI file, as listed in the library manifest.
struct LibraryPiece: Decodable, Identifiable, Hashable {
    let id: String
    let title: String
    let composer: String
    let duration: Double
    var genre: String? = nil
    var mood: String? = nil
    var method: String? = nil
    /// Playlist name to position. Comes from playlists.json, not the manifest.
    var lists: [String: Int]? = nil
    /// Other instruments kept as a backing track. Comes from accompaniment.json; only the website plays it so far.
    var hasBacking: Bool? = nil

    /// Keys and pedal captured as they were played, instead of estimated from a recording.
    var isCaptured: Bool { method?.contains("Disklavier") ?? false }

    /// The engine owns this folder; see piano_player/library.py. Read on demand so new files appear at once.
    static func load() -> [LibraryPiece] {
        let folder = FileManager.default.homeDirectoryForCurrentUser
            .appendingPathComponent("Library/Application Support/Piano Player/Library")
        func read<T: Decodable>(_ name: String, as type: T.Type) -> T? {
            (try? Data(contentsOf: folder.appendingPathComponent(name))).flatMap { try? JSONDecoder().decode(type, from: $0) }
        }
        var pieces = read("manifest.json", as: [LibraryPiece].self) ?? []
        var lists: [String: [String: Int]] = [:]
        for (name, songs) in read("playlists.json", as: [String: [String: Int]].self) ?? [:] {
            for (id, position) in songs { lists[id, default: [:]][name] = position }
        }
        let backing = read("accompaniment.json", as: [String: Double].self) ?? [:]
        for index in pieces.indices {
            pieces[index].lists = lists[pieces[index].id]
            pieces[index].hasBacking = backing[pieces[index].id] != nil
        }
        return pieces
    }
}

/// What the sidebar or an artist card can open.
enum LibraryPage: Hashable {
    case songs, artists, favorites, captured, backed, playlist(String), genre(String), mood(String), artist(String)

    var title: String {
        switch self {
        case .songs: return "All Songs"
        case .artists: return "Artists"
        case .favorites: return "Favorites"
        case .captured: return "Recorded on a Real Piano"
        case .backed: return "With a Backing Track"
        case .playlist("Study Music 100"): return "Study Music"
        case .playlist(let name): return name.components(separatedBy: " - ")[0]
        case .genre("film and tv"): return "Film and TV"
        case .genre(let name), .mood(let name): return name.prefix(1).uppercased() + name.dropFirst()
        case .artist(let name): return name
        }
    }
    var symbol: String {
        switch self {
        case .songs: return "music.note"
        case .artists, .artist: return "person.2"
        case .favorites: return "heart"
        case .captured: return "pianokeys.inverse"
        case .backed: return "music.quarternote.3"
        case .playlist: return "music.note.list"
        case .genre("classical"): return "building.columns"
        case .genre("jazz"): return "wineglass"
        case .genre("bossa nova"): return "sun.max"
        case .genre("musicals"): return "theatermasks"
        case .genre("holiday"): return "snowflake"
        case .genre("pop"): return "star"
        case .genre("dance"): return "waveform"
        case .genre("rock and soul"): return "guitars"
        case .genre("film and tv"): return "film"
        case .genre("ragtime and blues"): return "metronome"
        case .genre("tango and latin"): return "flame"
        case .genre: return "pianokeys"
        case .mood("calm"): return "moon.stars"
        case .mood("lively"): return "bolt"
        case .mood: return "wind"
        }
    }
    func contains(_ piece: LibraryPiece, favorites: Set<String>) -> Bool {
        switch self {
        case .songs, .artists: return true
        case .favorites: return favorites.contains(piece.id)
        case .captured: return piece.isCaptured
        case .backed: return piece.hasBacking ?? false
        case .playlist(let name): return piece.lists?[name] != nil
        case .genre(let name): return (piece.genre ?? "modern") == name
        case .mood(let name): return (piece.mood ?? "flowing") == name
        case .artist(let name): return piece.composer == name
        }
    }
}

/// Stand-in cover art: a stable colour per name, so artists stay recognisable while scrolling.
struct LibraryCover: View {
    let name: String
    var symbol: String?
    var size: CGFloat
    var round = false

    private static let hues: [Double] = [0.98, 0.04, 0.09, 0.45, 0.52, 0.58, 0.64, 0.74, 0.84, 0.92]
    static func color(_ name: String) -> Color {
        let sum = name.unicodeScalars.reduce(5381) { ($0 &* 33 &+ Int($1.value)) & 0xFFFFFF }
        return Color(hue: hues[sum % hues.count], saturation: 0.55, brightness: 0.62)
    }
    private var initials: String {
        name.split(whereSeparator: { !$0.isLetter }).prefix(2).compactMap(\.first).map(String.init).joined().uppercased()
    }
    var body: some View {
        let color = Self.color(name)
        ZStack {
            LinearGradient(colors: [color, color.opacity(0.55)], startPoint: .topLeading, endPoint: .bottomTrailing)
            if let symbol {
                Image(systemName: symbol).font(.system(size: size * 0.4, weight: .medium))
            } else {
                Text(initials).font(.system(size: size * 0.36, weight: .semibold, design: .serif))
            }
        }
        .foregroundStyle(.white)
        .frame(width: size, height: size)
        .clipShape(RoundedRectangle(cornerRadius: round ? size / 2 : size * 0.09, style: round ? .circular : .continuous))
        .accessibilityHidden(true)
    }
}

struct LibraryView: View {
    @ObservedObject var player: Player
    @State private var pieces: [LibraryPiece] = []
    @State var page: LibraryPage? = .songs
    @State private var search = ""
    @State private var hovered: String?
    @AppStorage("librarySort") private var sort = "title"
    @State private var playlistSort = "playlist"
    @AppStorage("libraryFavorites") private var favoriteIDs = ""

    private var favorites: Set<String> { Set(favoriteIDs.split(separator: "\n").map(String.init)) }
    private var current: LibraryPage { page ?? .songs }

    private var songs: [LibraryPiece] {
        let words = search.split(separator: " "), favorites = favorites
        var playlist: String?, sort = sort
        if words.isEmpty, case .playlist(let name) = current { playlist = name; sort = playlistSort }
        // Searching always looks through everything, whatever page is open.
        return pieces.filter { piece in
            words.isEmpty ? current.contains(piece, favorites: favorites)
                : words.allSatisfy { "\(piece.title) \(piece.composer)".localizedStandardContains($0) }
        }
        .sorted { a, b in
            if sort == "playlist", let playlist { return (a.lists?[playlist] ?? 0) < (b.lists?[playlist] ?? 0) }
            if sort == "duration" { return a.duration < b.duration }
            let first = sort == "title" ? (a.title, b.title) : (a.composer, b.composer)
            let order = first.0.localizedStandardCompare(first.1)
            return order == .orderedSame
                ? a.title.localizedStandardCompare(b.title) == .orderedAscending : order == .orderedAscending
        }
    }
    private var artists: [(name: String, count: Int)] {
        Dictionary(grouping: pieces, by: \.composer).map { ($0.key, $0.value.count) }
            .sorted { $0.1 == $1.1 ? $0.0.localizedStandardCompare($1.0) == .orderedAscending : $0.1 > $1.1 }
    }

    private var playlists: [LibraryPage] {
        Set(pieces.flatMap { ($0.lists ?? [:]).keys }).map { LibraryPage.playlist($0) }
            .sorted { $0.title.localizedStandardCompare($1.title) == .orderedAscending }
    }
    private var isPlaylist: Bool { if case .playlist = current { return search.isEmpty } else { return false } }

    /// Every genre in the library, biggest first.
    private var genres: [LibraryPage] {
        var sizes: [String: Int] = [:]
        for piece in pieces { sizes[piece.genre ?? "modern", default: 0] += 1 }
        let names = sizes.keys.sorted { a, b in sizes[a]! == sizes[b]! ? a < b : sizes[a]! > sizes[b]! }
        return names.map { LibraryPage.genre($0) }
    }

    var body: some View {
        NavigationSplitView {
            List(selection: $page) {
                Section("Library") { ForEach([LibraryPage.songs, .artists, .favorites, .captured, .backed], id: \.self, content: link) }
                if !playlists.isEmpty {
                    Section("Playlists") { ForEach(playlists, id: \.self, content: link) }
                }
                Section("Genre") {
                    ForEach(genres, id: \.self, content: link)
                }
                Section("Mood") { ForEach(["calm", "flowing", "lively"].map(LibraryPage.mood), id: \.self, content: link) }
            }
            .navigationSplitViewColumnWidth(min: 170, ideal: 200, max: 260)
        } detail: {
            ScrollView {
                if current == .artists && search.isEmpty { artistGrid } else { songPage }
            }
            .id(current)
            .navigationTitle(search.isEmpty ? current.title : "Search")
            .toolbar {
                if case .artist = current {
                    ToolbarItem(placement: .navigation) {
                        Button { page = .artists } label: { Label("All Artists", systemImage: "chevron.left") }
                    }
                }
                ToolbarItem {
                    Picker("Sort", selection: isPlaylist ? $playlistSort : $sort) {
                        if isPlaylist { Text("Playlist Order").tag("playlist") }
                        Text("Title").tag("title")
                        Text("Artist").tag("composer")
                        Text("Length").tag("duration")
                    }
                    .help("Sort songs")
                }
            }
        }
        .searchable(text: $search, placement: .toolbar, prompt: "Songs or artists")
        .safeAreaInset(edge: .bottom, spacing: 0) { LibraryNowPlaying(player: player) }
        .frame(minWidth: 820, minHeight: 520)
        .onAppear(perform: reload)
        .onReceive(NotificationCenter.default.publisher(for: NSWindow.didBecomeKeyNotification)) { _ in reload() }
        .onChange(of: page) { _ in search = "" }
    }

    private func reload() {
        let fresh = LibraryPiece.load()
        if fresh != pieces { pieces = fresh }
    }
    private func link(_ page: LibraryPage) -> some View { Label(page.title, systemImage: page.symbol).tag(page) }

    private var artistGrid: some View {
        LazyVGrid(columns: [GridItem(.adaptive(minimum: 150, maximum: 200), spacing: 20)], spacing: 26) {
            ForEach(artists, id: \.name) { artist in
                Button { page = .artist(artist.name) } label: {
                    VStack(spacing: 8) {
                        LibraryCover(name: artist.name, size: 132, round: true)
                        Text(artist.name).font(.body.weight(.medium)).lineLimit(2).multilineTextAlignment(.center)
                        Text(count(artist.count)).font(.callout).foregroundStyle(.secondary)
                    }
                    .frame(maxWidth: .infinity, alignment: .top)
                    .contentShape(Rectangle())
                }
                .buttonStyle(.plain)
            }
        }
        .padding(28)
    }

    private var songPage: some View {
        let shown = songs
        return LazyVStack(spacing: 0) {
            header(shown)
            if shown.isEmpty {
                Text(emptyMessage).foregroundStyle(.secondary).padding(.vertical, 60)
            }
            ForEach(Array(shown.enumerated()), id: \.element.id) { index, piece in row(piece, index, shown) }
        }
        .padding(.bottom, 20)
    }
    private var emptyMessage: String {
        if pieces.isEmpty { return "No songs yet. See docs/LIBRARY.md to add some." }
        return search.isEmpty ? "Click the heart on a song to keep it here." : "No songs match “\(search)”."
    }

    private func header(_ shown: [LibraryPiece]) -> some View {
        let title = search.isEmpty ? current.title : "Results for “\(search)”"
        var isArtist = false
        if case .artist = current { isArtist = search.isEmpty }
        let minutes = Int(shown.map(\.duration).reduce(0, +) / 60)
        return HStack(alignment: .bottom, spacing: 24) {
            LibraryCover(name: title, symbol: isArtist ? nil : search.isEmpty ? current.symbol : "magnifyingglass",
                         size: 168, round: isArtist)
                .shadow(color: .black.opacity(0.25), radius: 14, y: 6)
            VStack(alignment: .leading, spacing: 10) {
                Text(title).font(.system(size: 42, weight: .bold)).lineLimit(2).minimumScaleFactor(0.5)
                Text("\(count(shown.count)), \(minutes >= 60 ? "\(minutes / 60) hr \(minutes % 60) min" : "\(minutes) min")")
                    .foregroundStyle(.secondary)
                HStack(spacing: 12) {
                    Button { player.playLibrary(shown, at: 0) } label: {
                        Label("Play", systemImage: "play.fill").frame(minWidth: 84)
                    }
                    .buttonStyle(.borderedProminent)
                    Button { player.playLibrary(shown.shuffled(), at: 0) } label: {
                        Label("Shuffle", systemImage: "shuffle").frame(minWidth: 84)
                    }
                }
                .controlSize(.large)
                .disabled(shown.isEmpty || player.libraryBusy)
            }
            Spacer(minLength: 0)
        }
        .padding(28)
        .background(LinearGradient(colors: [LibraryCover.color(title).opacity(0.35), .clear], startPoint: .top, endPoint: .bottom))
    }

    private func row(_ piece: LibraryPiece, _ index: Int, _ queue: [LibraryPiece]) -> some View {
        let playing = player.libraryPiece?.id == piece.id, hover = hovered == piece.id, loved = favorites.contains(piece.id)
        return HStack(spacing: 14) {
            Button { playing ? player.toggle() : player.playLibrary(queue, at: index) } label: {
                Group {
                    if hover { Image(systemName: playing && player.state == "playing" ? "pause.fill" : "play.fill") }
                    else if playing { Image(systemName: "speaker.wave.2.fill").foregroundStyle(Color.accentColor) }
                    else { Text("\(index + 1)").monospacedDigit().foregroundStyle(.secondary) }
                }
                .frame(width: 32, height: 32).contentShape(Rectangle())
            }
            .buttonStyle(.plain)
            .disabled(player.libraryBusy)
            .accessibilityLabel(playing && player.state == "playing" ? "Pause" : "Play \(piece.title)")
            LibraryCover(name: piece.composer, size: 42)
            VStack(alignment: .leading, spacing: 2) {
                Text(piece.title).font(.body.weight(.medium)).lineLimit(1)
                    .foregroundStyle(playing ? Color.accentColor : Color.primary)
                Button(piece.composer) { page = .artist(piece.composer) }
                    .buttonStyle(.plain).font(.callout).foregroundStyle(.secondary).lineLimit(1)
                    .help("Show everything by \(piece.composer)")
            }
            Spacer(minLength: 12)
            if piece.hasBacking ?? false {
                Text("Backing track").font(.caption).foregroundStyle(.secondary)
                    .padding(.horizontal, 8).padding(.vertical, 2)
                    .overlay(Capsule().strokeBorder(Color.secondary.opacity(0.4)))
                    .help("Other instruments play along on the website. This app plays the piano part only.")
            }
            Text((piece.mood ?? "").capitalized).font(.callout).foregroundStyle(.secondary).frame(width: 70, alignment: .leading)
            Button { toggleFavorite(piece.id) } label: {
                Image(systemName: loved ? "heart.fill" : "heart").foregroundStyle(loved ? Color.pink : Color.secondary)
                    .frame(width: 30, height: 30).contentShape(Rectangle())
            }
            .buttonStyle(.plain)
            .accessibilityLabel(loved ? "Remove favorite" : "Add favorite")
            Text(PieceHistoryView.formatTime(piece.duration)).monospacedDigit().foregroundStyle(.secondary)
                .frame(width: 48, alignment: .trailing)
        }
        .padding(.horizontal, 12).padding(.vertical, 7)
        .background(RoundedRectangle(cornerRadius: 8).fill(Color.primary.opacity(hover ? 0.08 : playing ? 0.05 : 0)))
        .padding(.horizontal, 16)
        .contentShape(Rectangle())
        .onTapGesture(count: 2) { player.playLibrary(queue, at: index) }
        .onHover { inside in if inside { hovered = piece.id } else if hovered == piece.id { hovered = nil } }
    }

    private func count(_ number: Int) -> String { number == 1 ? "1 song" : "\(number) songs" }
    private func toggleFavorite(_ id: String) {
        var ids = favorites
        if ids.remove(id) == nil { ids.insert(id) }
        favoriteIDs = ids.sorted().joined(separator: "\n")
    }
}

/// Transport along the bottom of the Library window.
struct LibraryNowPlaying: View {
    @ObservedObject var player: Player
    @State private var dragged: Double?      // seek once, when the drag ends

    var body: some View {
        if let piece = player.libraryPiece {
            HStack(spacing: 20) {
                HStack(spacing: 12) {
                    LibraryCover(name: piece.composer, size: 46)
                    VStack(alignment: .leading, spacing: 2) {
                        Text(piece.title).font(.body.weight(.semibold)).lineLimit(1)
                        Text(piece.composer).font(.callout).foregroundStyle(.secondary).lineLimit(1)
                    }
                }
                .frame(maxWidth: .infinity, alignment: .leading)
                VStack(spacing: 2) {
                    HStack(spacing: 22) {
                        Button(action: player.previous) { Image(systemName: "backward.fill") }.accessibilityLabel("Previous")
                        Button(action: player.toggle) {
                            Image(systemName: player.state == "playing" ? "pause.circle.fill" : "play.circle.fill")
                                .font(.system(size: 34))
                        }
                        .accessibilityLabel(player.state == "playing" ? "Pause" : "Play")
                        Button(action: player.next) { Image(systemName: "forward.fill") }.accessibilityLabel("Next")
                    }
                    .buttonStyle(.plain).font(.title3).disabled(player.libraryBusy)
                    TimelineView(.periodic(from: .now, by: 0.5)) { _ in
                        let time = dragged ?? min(player.currentPosition(for: piece.id), piece.duration)
                        HStack(spacing: 8) {
                            Text(PieceHistoryView.formatTime(time)).frame(width: 42, alignment: .trailing)
                            Slider(value: Binding(get: { time }, set: { dragged = $0 }), in: 0...max(piece.duration, 1)) { editing in
                                if !editing, let target = dragged { player.seek(to: target); dragged = nil }
                            }
                                .controlSize(.small).accessibilityLabel("Position in song")
                            Text(PieceHistoryView.formatTime(piece.duration)).frame(width: 42, alignment: .leading)
                        }
                        .font(.caption).monospacedDigit().foregroundStyle(.secondary)
                    }
                }
                .frame(maxWidth: 440)
                HStack(spacing: 8) {
                    Image(systemName: "speaker.wave.2.fill").foregroundStyle(.secondary).accessibilityHidden(true)
                    Slider(value: Binding(get: { player.volume }, set: { player.changeVolume($0) }), in: 0...1)
                        .controlSize(.small).frame(width: 120).accessibilityLabel("Volume")
                        .disabled(!player.usesInstrument && player.outputMode != "pianodisc")
                }
                .frame(maxWidth: .infinity, alignment: .trailing)
            }
            .padding(.horizontal, 20).padding(.vertical, 10)
            .background(.bar)
            .overlay(alignment: .top) { Divider() }
        }
    }
}
