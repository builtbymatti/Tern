import AppKit
// Build on macOS with swiftc -O -target arm64-apple-macosx14.0 open.swift -o measure
// ./measure /path/to/Tern.app "/Applications/Adobe Acrobat DC/Adobe Acrobat.app" /path/to/tern-benchmark-manual-400.pdf 30
let args = CommandLine.arguments
func now() -> Double { Double(DispatchTime.now().uptimeNanoseconds)/1e6 }
func matches(_ im:CGImage, _ tern:Bool) -> Int {
    // First page text area below Section 1. Count separate bands of ink on white.
    let w=im.width, h=im.height
    let x1=Int(Double(w)*(tern ? 0.284 : 0.26)), x2=Int(Double(w)*(tern ? 0.51 : 0.745))
    let y1=Int(Double(h)*(tern ? 0.171 : 0.368)), y2=Int(Double(h)*(tern ? 0.48 : 0.86))
    guard im.bitsPerPixel==32, let data=im.dataProvider?.data, let ptr=CFDataGetBytePtr(data) else {return 0}
    var n=0, ink=false
    for y in y1..<y2 {
        var dark=0,white=0
        for x in x1..<x2 {
            let v=ptr[y*im.bytesPerRow+x*4+1]
            if v<205 {dark+=1}
            if v>242 {white+=1}
        }
        let row=dark*25>(x2-x1) && white*3>(x2-x1)
        if row && !ink {n+=1}
        ink=row
    }
    return n
}
func run(_ tern:Bool, _ i:Int) {
    let path=args[tern ? 1:2], file=args[3]
    let task=Process()
    task.executableURL=URL(fileURLWithPath:"/usr/bin/open")
    task.arguments=["-gn","-a",path,file]
    let existing=Set(NSWorkspace.shared.runningApplications.map{$0.processIdentifier})
    let t=now()
    try! task.run()
    var polls=0
    while now()-t<12000 {
        let list=CGWindowListCopyWindowInfo(.optionOnScreenOnly,0) as! [[String:Any]]
        for w in list {
            guard (w["kCGWindowName"] as? String ?? "").contains("tern-benchmark-manual-400"),
                let pid=w["kCGWindowOwnerPID"] as? Int32, !existing.contains(pid), let app=NSRunningApplication(processIdentifier:pid),
                app.bundleURL?.path==path, let id=w["kCGWindowNumber"] as? UInt32,
                let im=CGWindowListCreateImage(.null,.optionIncludingWindow,id,.boundsIgnoreFraming) else {continue}
            polls+=1
            let lines=matches(im,tern)
            let ms=now()-t
            if lines>=10 {
                print("\(i),\(tern ? "Tern":"Acrobat"),\(ms),\(lines),\(im.width),\(im.height),\(polls)")
                fflush(stdout)
                if i==0 {try! NSBitmapImageRep(cgImage:im).representation(using:.png,properties:[:])!.write(to:URL(fileURLWithPath:tern ? "Tern.png":"Acrobat.png"))}
                Thread.sleep(forTimeInterval:0.35)
                guard app.terminate() else {exit(2)}
                for _ in 0..<120 {if kill(pid,0) != 0 {break};Thread.sleep(forTimeInterval:0.05)}
                if kill(pid,0) == 0 {exit(3)}
                Thread.sleep(forTimeInterval:0.35)
                return
            }
        }
        Thread.sleep(forTimeInterval:0.01)
    }
    print("timeout",tern,polls);exit(1)
}
print("run,app,ms,bands,width,height,captures")
for i in 0...Int(args[4])! { run(i%2==0,i); run(i%2 != 0,i) }
