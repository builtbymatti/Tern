import AppKit
import Metal
import QuartzCore
// swiftc -O bench.swift -o bench && ./bench <folder for the pictures>
// What one frame of scrolling costs the compositor, with the old fade and with the progressive blur. The same
// Core Animation renderer draws both into a texture the size of Tern's window, at 2x. No window is shown.
let W = 1120.0, H = 772.0, RAIL = 172.0, scale = 2.0
let dev = MTLCreateSystemDefaultDevice()!, queue = dev.makeCommandQueue()!
func soften(_ t: Double) -> Double { let x = min(max(t, 0), 1); return x*x*x*(x*(x*6-15)+10) }
func lensAt(_ t: Double) -> Double { let x = min(max(t/0.95, 0), 1); return x*x*(0.6+0.4*x) }
func veilAt(_ t: Double) -> Double { soften((t-0.05)/0.86) }
let desk = CGColor(srgbRed: 237/255, green: 235/255, blue: 231/255, alpha: 1)
func picture(_ w: Double, _ h: Double, _ draw: (CGContext) -> Void) -> CGImage {
  let c = CGContext(data: nil, width: Int(w*scale), height: Int(h*scale), bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: 1)!
  c.scaleBy(x: scale, y: scale); draw(c); return c.makeImage()!
}
let sheet = picture(864, 2200) { c in
  c.setFillColor(.white); c.fill(CGRect(x: 0, y: 0, width: 864, height: 2200))
  NSGraphicsContext.current = NSGraphicsContext(cgContext: c, flipped: false)
  for i in 0..<120 { ("Light summer steel aperture screen southern load beam. Section bolt court garden plaster board sill steel \(i)" as NSString).draw(at: NSPoint(x: 90, y: 2170 - Double(i)*18), withAttributes: [.font: NSFont(name: "Times New Roman", size: 14)!]) }
}
func mask(_ across: Bool) -> CGImage {
  let n = 256
  let c = CGContext(data: nil, width: across ? n : 1, height: across ? 1 : n, bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: 1)!
  for i in 0..<n { let t = (Double(i)+0.5)/Double(n); c.setFillColor(red: 0, green: 0, blue: 0, alpha: lensAt(across ? 1-t : t)); c.fill(across ? CGRect(x: i, y: 0, width: 1, height: 1) : CGRect(x: 0, y: i, width: 1, height: 1)) }
  return c.makeImage()!
}
func fade(_ r: CGRect, _ across: Bool, _ curve: (Double) -> Double) -> CALayer {
  let g = CAGradientLayer(); g.frame = r
  g.colors = (0...24).map { desk.copy(alpha: curve(1-Double($0)/24))! }
  g.startPoint = .zero; g.endPoint = across ? CGPoint(x: 1, y: 0) : CGPoint(x: 0, y: 1); return g
}
func lens(_ r: CGRect, _ across: Bool) -> CALayer {
  let f = (NSClassFromString("CAFilter") as! NSObject.Type).perform(NSSelectorFromString("filterWithType:"), with: "variableBlur")!.takeUnretainedValue() as! NSObject
  f.setValue(20, forKey: "inputRadius"); f.setValue(mask(across), forKey: "inputMaskImage"); f.setValue(true, forKey: "inputNormalizeEdges"); f.setValue(true, forKey: "inputDither")
  let l = (NSClassFromString("CABackdropLayer") as! CALayer.Type).init(); l.frame = r; l.filters = [f]; return l
}
func box(_ x: Double, _ y: Double, _ w: Double, _ h: Double) -> CGRect { CGRect(x: x, y: y, width: w, height: h) }
final class Rig {
  let root = CALayer(), paper = CALayer(), tex: MTLTexture, r: CARenderer
  init(_ kind: String) {
    let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm, width: Int(W*scale), height: Int(H*scale), mipmapped: false)
    d.usage = [.renderTarget, .shaderRead]; d.storageMode = .managed
    tex = dev.makeTexture(descriptor: d)!
    r = CARenderer(mtlTexture: tex, options: [kCARendererMetalCommandQueue: queue])
    root.isGeometryFlipped = true; root.backgroundColor = desk; root.frame = box(0, 0, W, H); root.contentsScale = scale
    root.sublayerTransform = CATransform3DIdentity
    paper.contents = sheet; paper.contentsScale = scale; paper.frame = box(kind == "zoomed" ? 60 : 214, 0, 864, 2200); root.addSublayer(paper)
    let rail = CALayer(); rail.frame = box(0, 0, RAIL, H); rail.backgroundColor = desk; root.addSublayer(rail)
    if kind == "zoomed" { let s = CALayer(); s.masksToBounds = true; s.frame = box(RAIL, 0, 36, H); s.addSublayer(lens(box(0, 0, 36, H), true)); s.addSublayer(fade(box(0, 0, 36, H), true, veilAt)); root.addSublayer(s) }
    if kind == "fade" { root.addSublayer(fade(box(0, 52, W, 20), false, soften)); let h = CALayer(); h.frame = box(0, 0, W, 52); h.backgroundColor = desk; root.addSublayer(h) }
    if kind == "blur" || kind == "zoomed" { root.addSublayer(lens(box(0, 0, W, 72), false)); root.addSublayer(fade(box(0, 0, W, 72), false, veilAt)) }
    let host = CALayer(); host.frame = box(0, 0, W*scale, H*scale); root.setAffineTransform(CGAffineTransform(scaleX: scale, y: scale)); root.anchorPoint = .zero; root.position = .zero; host.addSublayer(root)
    r.layer = host; r.bounds = box(0, 0, W*scale, H*scale)
  }
  func frame(_ i: Int) -> Double {
    CATransaction.begin(); CATransaction.setDisableActions(true); paper.position.y = 1100 - Double(i % 300)*4 + 60; CATransaction.commit(); CATransaction.flush()
    let t = CACurrentMediaTime()
    r.beginFrame(atTime: t, timeStamp: nil); r.addUpdate(r.bounds); r.render(); r.endFrame()
    let b = queue.makeCommandBuffer()!; b.commit(); b.waitUntilCompleted()
    return (CACurrentMediaTime()-t)*1000
  }
  func save(_ name: String) {
    let b = queue.makeCommandBuffer()!, e = b.makeBlitCommandEncoder()!; e.synchronize(resource: tex); e.endEncoding(); b.commit(); b.waitUntilCompleted()
    var px = [UInt8](repeating: 0, count: tex.width*tex.height*4); tex.getBytes(&px, bytesPerRow: tex.width*4, from: MTLRegionMake2D(0, 0, tex.width, tex.height), mipmapLevel: 0)
    let c = CGContext(data: &px, width: tex.width, height: tex.height, bitsPerComponent: 8, bytesPerRow: tex.width*4, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.premultipliedFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue)!
    try! NSBitmapImageRep(cgImage: c.makeImage()!).representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: name))
  }
}
let out = CommandLine.arguments[1], kinds = ["fade", "blur", "zoomed"], rigs = kinds.map { Rig($0) }
func mid(_ a: [Double], _ q: Double) -> String { String(format: "%.2f", a.sorted()[Int(Double(a.count-1)*q)]) }
for (k, r) in zip(kinds, rigs) { for i in 0..<60 { _ = r.frame(i) }; r.save("\(out)/bench-\(k).png") }
for paced in [false, true] {
  var all = kinds.map { _ in [Double]() }
  for _ in 0..<(paced ? 4 : 8) { for (n, r) in rigs.enumerated() { for i in 0..<(paced ? 120 : 150) { let ms = r.frame(i); if i > 9 { all[n].append(ms) }; if paced { usleep(UInt32(max(0, 8333-ms*1000))) } } } }
  print(paced ? "one frame every 8.3 ms, as in real scrolling at 120 Hz:" : "frames back to back:")
  for (n, k) in kinds.enumerated() { print("  \(k)\tmedian \(mid(all[n], 0.5)) ms\t95th \(mid(all[n], 0.95)) ms\t(\(all[n].count) frames)") }
}
