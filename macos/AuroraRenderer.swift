import SwiftUI
import AppKit
import MetalKit

// SwiftUI supplies note snapshots only. MetalKit owns continuous display-paced drawing.
struct AuroraMetalView: NSViewRepresentable {
    let activeNotes: Set<Int>
    let attacks: [VisualAttack]
    let playing: Bool
    let reduceMotion: Bool
    var edgeToEdge = false

    func makeCoordinator() -> AuroraRenderer { AuroraRenderer() }

    func makeNSView(context: Context) -> AuroraMetalSurface {
        let view = AuroraMetalSurface(frame: .zero, device: MTLCreateSystemDefaultDevice())
        view.colorPixelFormat = .bgra8Unorm
        view.framebufferOnly = true
        view.clearColor = MTLClearColor(red: 0.012, green: 0.018, blue: 0.045, alpha: 1)
        view.delegate = context.coordinator
        do { try context.coordinator.prepare(device: view.device) }
        catch {
            view.isPaused = true
            let label = NSTextField(wrappingLabelWithString: "Aurora could not start: \(error.localizedDescription)")
            label.textColor = .white
            label.frame = NSRect(x: 24, y: 24, width: 380, height: 70)
            view.addSubview(label)
        }
        return view
    }

    func updateNSView(_ view: AuroraMetalSurface, context: Context) {
        context.coordinator.update(notes: activeNotes, attacks: attacks, playing: playing,
                                   reduceMotion: reduceMotion, edgeToEdge: edgeToEdge)
        view.reducedMotion = reduceMotion
        view.updateCadence()
        if reduceMotion { view.setNeedsDisplay(view.bounds) }
    }

    static func dismantleNSView(_ view: AuroraMetalSurface, coordinator: AuroraRenderer) {
        view.isPaused = true
        view.delegate = nil
    }
}

final class AuroraMetalSurface: MTKView {
    var reducedMotion = false
    private var occlusionObserver: NSObjectProtocol?
    override func viewDidMoveToWindow() {
        super.viewDidMoveToWindow()
        if let observer = occlusionObserver { NotificationCenter.default.removeObserver(observer) }
        occlusionObserver = nil
        if let window {
            occlusionObserver = NotificationCenter.default.addObserver(
                forName: NSWindow.didChangeOcclusionStateNotification, object: window, queue: .main
            ) { [weak self] _ in self?.updateCadence() }
        }
        updateCadence()
    }
    override func viewDidChangeBackingProperties() {
        super.viewDidChangeBackingProperties()
        updateCadence()
    }
    func updateCadence() {
        let target = min(120, max(30, window?.screen?.maximumFramesPerSecond ?? 60))
        if preferredFramesPerSecond != target { preferredFramesPerSecond = target }
        enableSetNeedsDisplay = reducedMotion
        isPaused = reducedMotion || window == nil || !(window?.occlusionState.contains(.visible) ?? false)
    }
    deinit {
        if let observer = occlusionObserver { NotificationCenter.default.removeObserver(observer) }
    }
}

final class AuroraRenderer: NSObject, MTKViewDelegate {
    private struct Uniforms {
        var scene = SIMD4<Float>(0, 0, 0, 0) // logical width, height, continuous time, energy
        var options = SIMD4<UInt32>(0, 0, 0, 0) // draw kind, reduced motion, reserved
    }
    private var queue: MTLCommandQueue?
    private var background: MTLRenderPipelineState?
    private var light: MTLRenderPipelineState?
    private let inFlight = DispatchSemaphore(value: 3)
    private var notes: Set<Int> = []
    private var trails: [VisualAttack] = []
    private var lastAttack = -Double.infinity
    private var held = [Float](repeating: 0, count: 88)
    private var influence = [SIMD4<Float>](repeating: .zero, count: 128)
    private var events = [SIMD4<Float>](repeating: .zero, count: 48)
    private let epoch = ProcessInfo.processInfo.systemUptime
    private var previousTime = 0.0
    private var reducedMotion = false
    private var edgeToEdge = false

    // Pipelines compile once on view creation, never in a Play handler or a frame.
    private static var cachedPipelines: (MTLDevice, MTLRenderPipelineState, MTLRenderPipelineState)?
    func prepare(device: MTLDevice?) throws {
        guard let device else {
            throw NSError(domain: "Aurora", code: 1, userInfo: [NSLocalizedDescriptionKey: "Metal is unavailable."])
        }
        queue = device.makeCommandQueue()
        if let cached = Self.cachedPipelines, cached.0.registryID == device.registryID {
            background = cached.1; light = cached.2
            return
        }
        let library = try device.makeLibrary(source: Self.shader, options: nil)
        let descriptor = MTLRenderPipelineDescriptor()
        descriptor.vertexFunction = library.makeFunction(name: "auroraVertex")
        descriptor.fragmentFunction = library.makeFunction(name: "auroraBackground")
        descriptor.colorAttachments[0].pixelFormat = .bgra8Unorm
        let bg = try device.makeRenderPipelineState(descriptor: descriptor)
        descriptor.fragmentFunction = library.makeFunction(name: "auroraLight")
        let blend = descriptor.colorAttachments[0]!
        blend.isBlendingEnabled = true
        blend.sourceRGBBlendFactor = .one
        blend.destinationRGBBlendFactor = .one
        blend.sourceAlphaBlendFactor = .zero
        blend.destinationAlphaBlendFactor = .one
        let lights = try device.makeRenderPipelineState(descriptor: descriptor)
        Self.cachedPipelines = (device, bg, lights)
        background = bg; light = lights
    }

    func update(notes: Set<Int>, attacks: [VisualAttack], playing: Bool, reduceMotion: Bool, edgeToEdge: Bool) {
        self.notes = notes
        reducedMotion = reduceMotion
        self.edgeToEdge = edgeToEdge
        // Releases ease out; existing trails dissipate while paused instead of freezing.
        if playing && attacks.isEmpty { trails.removeAll() }
        for attack in attacks where attack.time > lastAttack { trails.append(attack) }
        if let latest = attacks.last { lastAttack = max(lastAttack, latest.time) }
        if trails.count > 48 { trails.removeFirst(trails.count - 48) }
    }

    func mtkView(_ view: MTKView, drawableSizeWillChange size: CGSize) {}

    func draw(in view: MTKView) {
        guard view.window != nil, !view.visibleRect.isEmpty,
              let queue, let background, let light else { return }
        // Never block the UI waiting for a busy GPU or let latency grow without a bound.
        guard inFlight.wait(timeout: .now()) == .success else { return }
        guard let drawable = view.currentDrawable, let pass = view.currentRenderPassDescriptor,
              let command = queue.makeCommandBuffer(), let encoder = command.makeRenderCommandEncoder(descriptor: pass)
        else { inFlight.signal(); return }
        let now = ProcessInfo.processInfo.systemUptime
        let dt = previousTime == 0 ? 1.0 / 60 : min(0.1, max(0, now - previousTime))
        previousTime = now
        let easing = Float(1 - exp(-dt * 12))
        for i in 0..<88 {
            let target: Float = notes.contains(i + 21) ? 1 : 0
            held[i] = reducedMotion ? target : held[i] + (target - held[i]) * easing
        }
        trails.removeAll { now - $0.time > 4 }
        let count = reducedMotion ? 0 : min(48, trails.count)
        for i in 0..<count {
            events[i] = SIMD4(Float(trails[i].note - 21) / 87, Float(now - trails[i].time), 0, 0)
        }
        // Only small, fixed-size parameter arrays cross the CPU/GPU boundary.
        for step in 0..<128 {
            let x = Float(step) / 127
            var weight: Float = 0
            var ripple: Float = 0
            for i in 0..<88 where held[i] > 0.002 {
                let distance = (x - Float(i) / 87) / 0.055
                weight += exp(-distance * distance) * held[i]
            }
            for i in 0..<min(count, 24) {
                let event = events[count - 1 - i]
                let distance = abs(x - event.x)
                ripple += sin(distance * 28 - event.y * 6) * exp(-event.y * 1.6 - distance * 4) * 0.018
            }
            influence[step] = SIMD4(weight, ripple, 0, 0)
        }
        var uniforms = Uniforms()
        uniforms.scene = SIMD4(Float(view.bounds.width), Float(view.bounds.height),
                               reducedMotion ? 0 : Float(now - epoch), min(1, held.reduce(0,+) / 7))
        uniforms.options.y = reducedMotion ? 1 : 0
        uniforms.options.z = edgeToEdge ? 1 : 0
        encoder.setRenderPipelineState(background)
        encoder.setVertexBytes(&uniforms, length: MemoryLayout<Uniforms>.stride, index: 0)
        encoder.setFragmentBytes(&uniforms, length: MemoryLayout<Uniforms>.stride, index: 0)
        influence.withUnsafeBytes { encoder.setVertexBytes($0.baseAddress!, length: $0.count, index: 1) }
        events.withUnsafeBytes { encoder.setVertexBytes($0.baseAddress!, length: $0.count, index: 2) }
        encoder.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
        encoder.setRenderPipelineState(light)
        for (kind, vertices, instances) in [(1, 127 * 6, 36), (2, 64 * 6, count * 5),
                                           (3, 64 * 6, count), (4, 6, count * 8), (5, 6, 88)] where instances > 0 {
            uniforms.options.x = UInt32(kind)
            encoder.setVertexBytes(&uniforms, length: MemoryLayout<Uniforms>.stride, index: 0)
            encoder.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: vertices, instanceCount: instances)
        }
        encoder.endEncoding()
        let semaphore = inFlight
        command.addCompletedHandler { buffer in
            semaphore.signal()
            #if VISUALIZER_PERF
            AuroraFrameProbe.completed((buffer.gpuEndTime - buffer.gpuStartTime) * 1000)
            #endif
        }
        #if VISUALIZER_PERF
        drawable.addPresentedHandler { AuroraFrameProbe.presented($0.presentedTime) }
        #endif
        command.present(drawable)
        command.commit()
    }

    private static let shader = """
    #include <metal_stdlib>
    using namespace metal;
    struct Uniforms { float4 scene; uint4 options; };
    struct VertexOut {
        float4 position [[position]];
        float2 uv;
        float3 color;
        float intensity;
        float core;
        float round;
    };
    float3 spectrum(float x) {
        float3 a = float3(0.06, 0.68, 1.0), b = float3(0.44, 0.16, 1.0);
        float3 c = float3(1.0, 0.13, 0.58), d = float3(1.0, 0.52, 0.18);
        return x < 0.45 ? mix(a,b,x/0.45) : x < 0.8 ? mix(b,c,(x-0.45)/0.35) : mix(c,d,(x-0.8)/0.2);
    }
    float2 field(float x, constant float4 *influence) {
        float at = clamp(x,0.0,1.0)*127;
        uint i = min(126u,uint(at));
        return mix(influence[i].xy,influence[i+1].xy,fract(at));
    }
    float pitchX(float pitch, constant Uniforms &u) {
        return (u.options.z != 0 ? pitch : 0.06+0.88*pitch)*u.scene.x;
    }
    float2 ribbon(float x, float depth, constant Uniforms &u, constant float4 *influence) {
        float t=u.scene.z*0.35;
        float2 f=field(x,influence);
        float envelope=pow(max(0.0,sin(x*M_PI_F)),0.7);
        float wave=sin(x*8+depth*4+t)*0.065 + cos(x*13-depth*3-t*0.7)*0.032;
        float reaction=f.x*(0.048+0.025*sin(depth*5+t*4))+f.y;
        float y=0.62+(depth-0.5)*0.23+envelope*(wave-reaction*(0.3+depth*0.7));
        return float2(pitchX(x,u),y*u.scene.y);
    }
    float2 plume(float x, uint filament, float4 e, constant Uniforms &u) {
        float offset=float(filament)-2;
        float rise=1-exp(-e.y*7);
        float twist=sin(x*6+e.x*18+e.y*1.1+offset*0.2);
        return float2(pitchX(e.x,u)+twist*x*(24+18*e.x)+offset*(1+x*3),
                      u.scene.y*0.63-x*u.scene.y*(0.3+e.x*0.13)*rise-e.y*9);
    }
    vertex VertexOut auroraVertex(uint vertexID [[vertex_id]], uint instance [[instance_id]],
        constant Uniforms &u [[buffer(0)]], constant float4 *influence [[buffer(1)]],
        constant float4 *events [[buffer(2)]]) {
        VertexOut o;
        o.color=float3(1); o.intensity=1; o.core=100; o.round=0;
        uint kind=u.options.x;
        if (kind==0) {
            float2 p=float2((vertexID<<1)&2,vertexID&2);
            o.position=float4(p*2-1,0,1); o.uv=float2(p.x,1-p.y); return o;
        }
        constexpr uint corners[6]={0,1,2,2,1,3};
        uint corner=corners[vertexID%6];
        uint segment=vertexID/6;
        float side=(corner%2)==0 ? -1.0 : 1.0;
        float endpoint=corner>=2 ? 1.0 : 0.0;
        float2 a,b;
        float width=7;
        if (kind==1) {
            float depth=float(instance)/35;
            float x=float(segment)/127;
            a=ribbon(x,depth,u,influence); b=ribbon(x+1.0/127,depth,u,influence);
            o.color=spectrum(x); o.intensity=instance%6==0 ? 0.85 : 0.48;
            o.core=instance%6==0 ? 95 : 180;
        } else if (kind==2) {
            float4 e=events[instance/5];
            float x=float(segment)/64;
            a=plume(x,instance%5,e,u); b=plume(x+1.0/64,instance%5,e,u);
            width=5; o.core=65;
            o.color=spectrum(e.x);
            o.intensity=pow(max(0.0,1-e.y/4),2)*(1-x*x)*(instance%5==2 ? 1.2 : 0.55);
        } else if (kind==3) {
            float4 e=events[instance];
            float angle=float(segment)*2*M_PI_F/64;
            float radius=8+e.y*70;
            float2 center=float2(pitchX(e.x,u),u.scene.y*0.63);
            a=center+float2(cos(angle),sin(angle)*0.24)*radius;
            angle+=2*M_PI_F/64;
            b=center+float2(cos(angle),sin(angle)*0.24)*radius;
            width=4; o.core=100; o.color=spectrum(e.x);
            o.intensity=max(0.0,1-e.y/1.6)*0.7;
        } else {
            float2 center;
            float radius;
            if (kind==4) {
                float4 e=events[instance/8];
                float spark=float(instance%8), seed=spark*2.399+e.x*87;
                float spread=8+e.y*24;
                center=float2(pitchX(e.x,u)+sin(seed+e.y)*spread,
                              u.scene.y*0.63-e.y*(26+spark*8)+cos(seed)*spread*0.4);
                radius=4; o.color=spectrum(e.x); o.intensity=pow(max(0.0,1-e.y/4),2);
            } else {
                float pitch=float(instance)/87;
                float weight=field(pitch,influence).x;
                center=float2(pitchX(pitch,u),u.scene.y*0.63);
                radius=14; o.color=spectrum(pitch); o.intensity=min(1.0,weight)*0.16;
            }
            o.uv=float2(side,endpoint*2-1); o.round=1;
            float2 p=center+o.uv*radius;
            o.position=float4(p.x/u.scene.x*2-1,1-p.y/u.scene.y*2,0,1);
            return o;
        }
        float2 tangent=normalize(b-a+float2(0.00001));
        float2 p=mix(a,b,endpoint)+float2(-tangent.y,tangent.x)*side*width;
        o.position=float4(p.x/u.scene.x*2-1,1-p.y/u.scene.y*2,0,1);
        o.uv=float2(side,0); return o;
    }
    fragment float4 auroraLight(VertexOut in [[stage_in]]) {
        float d=in.round>0 ? dot(in.uv,in.uv) : in.uv.x*in.uv.x;
        float alpha=in.round>0 ? exp(-d*7) : exp(-d*in.core)+0.13*exp(-d*4);
        float3 c=in.color*alpha*in.intensity;
        return float4(c,0);
    }
    float hash(float2 p) { return fract(sin(dot(p,float2(127.1,311.7)))*43758.5453); }
    fragment float4 auroraBackground(VertexOut in [[stage_in]], constant Uniforms &u [[buffer(0)]]) {
        float2 uv=in.uv;
        float dist=length((uv-float2(0.5,0.52))*float2(1,0.85));
        float3 color=float3(0.012,0.018,0.045)+float3(0.05,0.025,0.10)*exp(-dist*dist*5);
        float2 grid=uv*u.scene.xy/52;
        float2 cell=floor(grid);
        float seed=hash(cell);
        float2 star=fract(grid)-float2(hash(cell+3),hash(cell+17));
        float intensity=exp(-dot(star,star)*1600)*step(0.52,seed);
        color+=intensity*(0.10+0.09*sin(u.scene.z*0.3+seed*20));
        return float4(color,1);
    }
    """
}
