// Writes the PDFs that measure.py uses. The same bytes of content every time, and nothing from anyone else.
// usage: fixtures <folder>
import CoreGraphics
import CoreText
import Foundation

struct Rng { var s: UInt64
  mutating func next() -> UInt64 { s ^= s << 13; s ^= s >> 7; s ^= s << 17; return s }
  mutating func pick<T>(_ a: [T]) -> T { a[Int(next() % UInt64(a.count))] }
  mutating func unit() -> CGFloat { CGFloat(next() % 100_000) / 100_000 }
}
let words = "light concrete shade edge canopy board grain surface formwork column beam window field wall roof stair section plan elevation timber steel glass joint seam plaster lintel arch vault drain gutter sill frame truss anchor bolt panel screen court garden path terrace shadow aperture mass weight span load bearing thermal moisture facade western eastern northern southern morning afternoon winter summer".split(separator: " ").map(String.init)
let out = URL(fileURLWithPath: CommandLine.arguments[1])

func font(_ n: String, _ s: CGFloat) -> CTFont { CTFontCreateWithName(n as CFString, s, nil) }
func draw(_ s: String, _ f: CTFont, _ r: CGRect, _ c: CGContext) {
  let p = CTParagraphStyleCreate([], 0)
  let a = NSAttributedString(string: s, attributes: [kCTFontAttributeName as NSAttributedString.Key: f, kCTParagraphStyleAttributeName as NSAttributedString.Key: p])
  let fs = CTFramesetterCreateWithAttributedString(a)
  CTFrameDraw(CTFramesetterCreateFrame(fs, CFRange(), CGPath(rect: r, transform: nil), nil), c)
}
func sentence(_ r: inout Rng) -> String {
  let n = 7 + Int(r.next() % 11)
  var w = (0..<n).map { _ in r.pick(words) }
  w[0] = w[0].capitalized
  return w.joined(separator: " ") + "."
}
func make(_ name: String, _ body: (CGContext) -> Void) {
  let url = out.appendingPathComponent(name)
  var box = CGRect(x: 0, y: 0, width: 612, height: 792)
  let c = CGContext(url as CFURL, mediaBox: &box, nil)!
  body(c); c.closePDF()
}
func manual(_ name: String, pages: Int, seed: UInt64) {
  make(name) { c in
    var r = Rng(s: seed)
    let head = font("Helvetica", 26), text = font("Times-Roman", 11.5), foot = font("Helvetica", 9)
    for i in 1...pages {
      // Mixed page sizes: every tenth page is landscape, every seventh is A4.
      var box = i % 10 == 0 ? CGRect(x: 0, y: 0, width: 792, height: 612) : i % 7 == 0 ? CGRect(x: 0, y: 0, width: 595, height: 842) : CGRect(x: 0, y: 0, width: 612, height: 792)
      c.beginPage(mediaBox: &box)
      draw("Section \(i)", head, CGRect(x: 64, y: box.height - 120, width: box.width - 128, height: 56), c)
      var t = ""
      for _ in 0..<6 { for _ in 0..<6 { t += sentence(&r) + " " }; t += "\n\n" }
      if i % 97 == 0 { t = "The western façade needle appears on page \(i). " + t }
      draw(t, text, CGRect(x: 64, y: 70, width: box.width - 128, height: box.height - 200), c)
      draw("\(i)", foot, CGRect(x: box.width - 90, y: 30, width: 40, height: 20), c)
      c.endPage()
    }
  }
}
func scans(_ name: String, pages: Int) {
  make(name) { c in
    var r = Rng(s: 77)
    for _ in 1...pages {
      let w = 2550, h = 3300
      let b = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue)!
      b.setFillColor(CGColor(red: 0.965, green: 0.955, blue: 0.93, alpha: 1)); b.fill(CGRect(x: 0, y: 0, width: w, height: h))
      let p = b.data!.assumingMemoryBound(to: UInt8.self)
      for i in stride(from: 0, to: w * h * 4, by: 4) { let n = UInt8(r.next() % 14); p[i] &-= n; p[i+1] &-= n; p[i+2] &-= n }
      var t = ""; for _ in 0..<7 { for _ in 0..<6 { t += sentence(&r) + " " }; t += "\n\n" }
      draw(t, font("Times-Roman", 50), CGRect(x: 280, y: 280, width: w - 560, height: h - 560), b)
      let img = b.makeImage()!
      let d = NSMutableData()
      let dst = CGImageDestinationCreateWithData(d, "public.jpeg" as CFString, 1, nil)!
      CGImageDestinationAddImage(dst, img, [kCGImageDestinationLossyCompressionQuality: 0.72] as CFDictionary); CGImageDestinationFinalize(dst)
      let jpg = CGImage(jpegDataProviderSource: CGDataProvider(data: d)!, decode: nil, shouldInterpolate: true, intent: .defaultIntent)!
      c.beginPage(mediaBox: nil); c.draw(jpg, in: CGRect(x: 0, y: 0, width: 612, height: 792)); c.endPage()
    }
  }
}
func vectors(_ name: String, pages: Int) {
  make(name) { c in
    var r = Rng(s: 991)
    for i in 1...pages {
      c.beginPage(mediaBox: nil)
      for _ in 0..<14_000 {
        c.setStrokeColor(CGColor(red: r.unit(), green: r.unit(), blue: r.unit(), alpha: 0.35)); c.setLineWidth(0.2 + r.unit())
        c.move(to: CGPoint(x: r.unit() * 612, y: r.unit() * 792))
        c.addCurve(to: CGPoint(x: r.unit() * 612, y: r.unit() * 792), control1: CGPoint(x: r.unit() * 612, y: r.unit() * 792), control2: CGPoint(x: r.unit() * 612, y: r.unit() * 792)); c.strokePath()
      }
      draw("Plate \(i)", font("Helvetica", 22), CGRect(x: 40, y: 720, width: 300, height: 40), c)
      c.endPage()
    }
  }
}
import ImageIO
manual("manual-400.pdf", pages: 400, seed: 4001)
scans("scan-60.pdf", pages: 60)
vectors("vector-24.pdf", pages: 24)
