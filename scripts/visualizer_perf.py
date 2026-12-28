"""Replay note events through the native UI; measure presented frames and UI stalls.

Runs a separate, silent test window, without starting or changing the instrument.
uv run python scripts/visualizer_perf.py --mode aurora --output .local/aurora-perf.json
"""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

parser = argparse.ArgumentParser()
parser.add_argument('--mode', choices=['aurora', 'orbit', 'prism', 'keyboard'], default='aurora')
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--source', type=Path)
parser.add_argument('--paused', action='store_true')
parser.add_argument('--immersive', action='store_true')
parser.add_argument('--min-fps', type=float, default=55)
parser.add_argument('--max-p95-ms', type=float, default=20)
parser.add_argument('--max-gap-ms', type=float, default=100)
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
source = (args.source or root / 'macos/PianoPlayer.swift').read_text().split('@main\nstruct PianoPlayerApp: App')[0]
if 'AuroraMetalView(' not in source:
    source = source.replace('        var context = original', '        AuroraFrameProbe.presented(ProcessInfo.processInfo.systemUptime)\n        var context = original')
else:
    source += '\n' + (root / 'macos/AuroraRenderer.swift').read_text()
if 'LibraryView(' in source:
    source += '\n' + (root / 'macos/LibraryView.swift').read_text()
if args.immersive:
    source = source.replace('@State private var immersiveVisualizer = false', '@State private var immersiveVisualizer = true')
source += r'''
import Combine
final class AuroraFrameProbe: @unchecked Sendable {
    static let shared = AuroraFrameProbe()
    let lock = NSLock()
    var times: [Double] = []
    var gpu: [Double] = []
    var enabled = false
    static func presented(_ time: Double) {
        shared.lock.lock(); defer { shared.lock.unlock() }
        if shared.enabled && time > 0 { shared.times.append(time) }
    }
    static func completed(_ milliseconds: Double) {
        shared.lock.lock(); defer { shared.lock.unlock() }
        if shared.enabled { shared.gpu.append(milliseconds) }
    }
    static func start() {
        shared.lock.lock(); defer { shared.lock.unlock() }
        shared.times = []; shared.gpu = []; shared.enabled = true
    }
    static func result() -> [String: Any] {
        shared.lock.lock(); defer { shared.lock.unlock() }
        shared.enabled = false
        let times = shared.times.sorted()
        let gaps = zip(times.dropFirst(), times).map { $0 - $1 }.sorted()
        let fps = times.count > 1 ? Double(times.count - 1) / (times.last! - times.first!) : 0
        return ["frames": times.count, "fps": fps,
                "p95_frame_gap_ms": gaps.isEmpty ? 0 : gaps[Int(Double(gaps.count - 1) * 0.95)] * 1000,
                "gaps_over_25ms": gaps.filter { $0 > 0.025 }.count,
                "gpu_mean_ms": shared.gpu.isEmpty ? 0 : shared.gpu.reduce(0,+) / Double(shared.gpu.count)]
    }
}
@MainActor
extension Player {
    func replayVisualProbe(_ step: Int) {
        let notes = [43, 50, 55, 59, 62, 67, 71, 74]
        let changes: [[String: Any]] = notes.enumerated().flatMap { index, note in
            [["note": note + (step % 3), "pressed": true, "offset": 0.0],
             ["note": note + (step % 3), "pressed": false, "offset": 0.12]]
        }
        let json = try! JSONSerialization.data(withJSONObject: ["keys": changes, "visual_delay": 0.0])
        receive(Data("PLAYER_KEYS ".utf8) + json + Data("\n".utf8))
    }
}
@MainActor
final class PerfDelegate: NSObject, NSApplicationDelegate {
    let player = Player()
    var window: NSWindow!
    var timers: [Timer] = []
    var gaps: [Double] = []
    var last = 0.0
    var started = 0.0
    var step = 0
    var cpuStart = 0.0
    var rootUpdates = 0
    var observer: AnyCancellable?
    func cpu() -> Double {
        var usage = rusage()
        getrusage(RUSAGE_SELF, &usage)
        return Double(usage.ru_utime.tv_sec + usage.ru_stime.tv_sec)
            + Double(usage.ru_utime.tv_usec + usage.ru_stime.tv_usec) / 1e6
    }
    func applicationDidFinishLaunching(_ notification: Notification) {
        player.showKeyboard = true
        window = NSWindow(contentRect: NSRect(x: 80, y: 80, width: 1400, height: 900),
                          styleMask: [.titled, .resizable], backing: .buffered, defer: false)
        window.title = "Visualizer performance probe"
        window.contentView = NSHostingView(rootView: PlayerView(player: player))
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
        DispatchQueue.main.asyncAfter(deadline: .now() + 1) { self.begin() }
    }
    func begin() {
        started = ProcessInfo.processInfo.systemUptime
        last = started
        cpuStart = cpu()
        player.state = CommandLine.arguments.contains("--paused") ? "paused" : "playing"
        AuroraFrameProbe.start()
        observer = player.objectWillChange.sink { self.rootUpdates += 1 }
        timers.append(Timer.scheduledTimer(timeInterval: 0.01, target: self,
                                          selector: #selector(poll), userInfo: nil, repeats: true))
        timers.append(Timer.scheduledTimer(timeInterval: 0.20, target: self,
                                          selector: #selector(notes), userInfo: nil, repeats: true))
        DispatchQueue.main.asyncAfter(deadline: .now() + 8) { self.finish() }
    }
    @objc func poll() {
        let now = ProcessInfo.processInfo.systemUptime
        gaps.append(now - last)
        last = now
    }
    @objc func notes() {
        guard player.state == "playing" else { return }
        player.replayVisualProbe(step)
        step += 1
    }
    func finish() {
        timers.forEach { $0.invalidate() }
        let elapsed = ProcessInfo.processInfo.systemUptime - started
        let sorted = gaps.sorted()
        let p95 = sorted[min(sorted.count - 1, Int(Double(sorted.count) * 0.95))] * 1000
        let result: [String: Any] = ["frames": AuroraFrameProbe.result(), "root_invalidations_from_notes": rootUpdates, "elapsed_seconds": elapsed, "cpu_percent": (cpu() - cpuStart) / elapsed * 100,
            "main_loop_p95_ms": p95, "main_loop_max_ms": (sorted.last ?? 0) * 1000,
            "stalls_over_100ms": gaps.filter { $0 > 0.1 }.count, "note_batches": step]
        let data = try! JSONSerialization.data(withJSONObject: result, options: [.prettyPrinted, .sortedKeys])
        print(String(decoding: data, as: UTF8.self))
        NSApp.terminate(nil)
    }
}
@main
struct PerfMain {
    @MainActor static func main() {
        let app = NSApplication.shared
        let delegate = PerfDelegate()
        app.setActivationPolicy(.accessory)
        app.delegate = delegate
        app.run()
    }
}
'''
with tempfile.TemporaryDirectory(prefix='piano-visual-perf-') as directory:
    src = Path(directory) / 'Perf.swift'
    binary = Path(directory) / 'Perf'
    src.write_text(source)
    subprocess.run(['swiftc', '-O', '-D', 'VISUALIZER_PERF', '-swift-version', '5', '-parse-as-library', str(src), '-o', str(binary), '-framework', 'SwiftUI', '-framework', 'AppKit'], check=True)
    result = subprocess.run([str(binary), '-visualizerMode', args.mode] + (['--paused'] if args.paused else []), capture_output=True, text=True, timeout=45, check=True)
    data = json.loads(result.stdout)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, indent=2) + '\n')
    print(json.dumps(data, indent=2))

    if data['main_loop_p95_ms'] > args.max_p95_ms or data['main_loop_max_ms'] > args.max_gap_ms or (not args.paused and data['note_batches'] < 38) or data['root_invalidations_from_notes'] != 0:
        raise SystemExit('FAIL: main-loop responsiveness budget exceeded')

    if args.mode in ('aurora', 'orbit', 'prism') and (data['frames']['fps'] < args.min_fps or data['frames']['p95_frame_gap_ms'] > 25):
        raise SystemExit('FAIL: animation frame-delivery budget exceeded')
