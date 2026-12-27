import AppKit
// Build on macOS with swiftc -O -target arm64-apple-macosx14.0 memory.swift -o measure
// ./measure /path/to/Tern.app "/Applications/Adobe Acrobat DC/Adobe Acrobat.app" /path/to/tern-benchmark-manual-400.pdf 6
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
func footprint(_ pid:Int32) -> UInt64 {
    var usage = rusage_info_v2()
    let status = withUnsafeMutablePointer(to:&usage) { p in
        p.withMemoryRebound(to:rusage_info_t?.self,capacity:1) { proc_pid_rusage(pid, RUSAGE_INFO_V2, $0) }
    }
    precondition(status==0)
    return usage.ri_phys_footprint
}
func sample(_ pid:Int32, _ tern:Bool, _ i:Int, _ seconds:Int) {
    let task=Process(), pipe=Pipe()
    task.executableURL=URL(fileURLWithPath:"/bin/ps")
    task.arguments=["-axo","pid=,ppid="]
    task.standardOutput=pipe
    try! task.run()
    let lines=String(decoding:pipe.fileHandleForReading.readDataToEndOfFile(),as:UTF8.self)
    task.waitUntilExit()
    precondition(task.terminationStatus==0)
    var family=Set([pid])
    var parents=[Int32:Int32]()
    for row in lines.split(separator:"\n") {
        let ids=row.split(separator:" ").compactMap{Int32($0)}
        if ids.count==2 {parents[ids[0]]=ids[1]}
    }
    while true {
        let before=family.count
        for (child,parent) in parents where family.contains(parent) { family.insert(child) }
        if before==family.count {break}
    }
    let main=footprint(pid)
    let extra=family.subtracting([pid]).map(footprint).reduce(0,+)
    print("\(i),\(tern ? "Tern":"Acrobat"),\(seconds),\(main),\(family.count-1),\(extra),\(main+extra)")
    fflush(stdout)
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
            if lines>=10 {
                let start=now()
                for s in 10...14 {
                    Thread.sleep(forTimeInterval:max(0,Double(s)-(now()-start)/1000))
                    sample(pid,tern,i,s)
                }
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
print("run,app,seconds,main_bytes,descendants,descendant_bytes,total_bytes")
for i in 0...Int(args[4])! { run(i%2==0,i); run(i%2 != 0,i) }
