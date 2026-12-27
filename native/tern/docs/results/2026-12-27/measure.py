#!/usr/bin/env python3
"""Measures Tern 0.1.1 against the source in this repository.

  measure.py [runs] [folder]     30 runs of each, in a temporary folder

Both versions are copied, given the same probe, and built with the same flags. They run one at a time in
alternating order, in a window behind everything else, and never take the keyboard. Raw values are written
to the folder as CSV. Nothing in the repository changes."""
import csv, os, pathlib, re, shutil, statistics, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
NEW = HERE.parents[2]
OLD = NEW.parents[1] / 'previous/native-0.1.1'
RUNS = int(sys.argv[1]) if len(sys.argv) > 1 else 30
WORK = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else tempfile.gettempdir() + '/tern-measure').resolve()
FILES = ['manual-400', 'scan-60', 'vector-24']
os.environ['PATH'] = f'{NEW.parent}/.blood/bin:{pathlib.Path.home()}/.blood/bin:' + os.environ['PATH']

BEHIND = 'set(win(),c"setLevel:",0xffffffff80000018); set(win(),c"setCollectionBehavior:",1); set(win(),c"orderFrontRegardless")'
SHARED = '''
priv fn tellms(name:std.ffi.CStr,ms:f64) needs { Mac } {
 let n = Mac.real(Mac.cls(c"NSNumber"),Mac.sel(c"numberWithDouble:"),ms)
 Mac.SAY(join(ns(name),msg(n,c"stringValue")))
}
priv fn slice(seconds:f64) needs { Mac } {
 let until = Mac.real(Mac.cls(c"NSDate"),Mac.sel(c"dateWithTimeIntervalSinceNow:"),seconds)
 let _ = msg(msg(Mac.cls(c"NSRunLoop"),c"currentRunLoop"),c"runMode:beforeDate:",ns(c"kCFRunLoopDefaultMode"),until)
}
priv fn spin(seconds:f64) needs { Mac } {
 let until = Mac.real(Mac.cls(c"NSDate"),Mac.sel(c"dateWithTimeIntervalSinceNow:"),seconds)
 set(msg(Mac.cls(c"NSRunLoop"),c"currentRunLoop"),c"runUntilDate:",until)
}
priv fn special(args:u64) needs { Mac } {
 let n = msg(args,c"count")
 if n<3 { return }
 let how = msg(args,c"objectAtIndex:",n-2)
 let path = msg(args,c"objectAtIndex:",n-1)
 if msg(how,c"isEqualToString:",ns(c"--probe"))!=0 { probe(path); Mac.stop(0) }
 if msg(how,c"isEqualToString:",ns(c"--hold"))!=0 { let _ = show(msg(Mac.cls(c"NSURL"),c"fileURLWithPath:",path)) }
}
'''
# 0.1.1 draws every picture in the rail while it scrolls and searches the whole file in one call, so what it
# has finished and what it has blocked are the same time.
OLD_PROBE = '''
priv fn probe(path:u64) needs { Mac } {
 let t0 = Mac.now()
 let _ = show(msg(Mac.cls(c"NSURL"),c"fileURLWithPath:",path))
 set(win(),c"displayIfNeeded")
 tellms(c"open_ms=",(Mac.now()-t0)*1000.0)
 spin(0.6)
 let clip = msg(get(c"scroll"),c"contentView")
 let h = Mac.rect(get(c"list"),Mac.sel(c"bounds"),0).h
 let vis = Mac.rect(clip,Mac.sel(c"bounds"),0)
 let worst:f64 = 0.0
 let total:f64 = 0.0
 let steps:f64 = 0.0
 for i in 1..41 {
  let y = h-vis.h-(i.to_f64()*173.0)
  if y<0.0 { break }
  let t = Mac.now()
  Mac.size(clip,Mac.sel(c"scrollToPoint:"),0.0,y)
  let d = (Mac.now()-t)*1000.0
  total=total+d
  steps=steps+1.0
  if d>worst { worst=d }
 }
 tellms(c"rail_steps=",steps)
 tellms(c"rail_total_ms=",total)
 tellms(c"rail_worst_ms=",worst)
 tellms(c"rail_ready_ms=",total)
 let t2 = Mac.now()
 let _ = msg(doc(),c"findString:fromSelection:withOptions:",ns(c"zqxj not present"),0,1)
 tellms(c"first_search_block_ms=",(Mac.now()-t2)*1000.0)
 tellms(c"first_search_done_ms=",(Mac.now()-t2)*1000.0)
 let t3 = Mac.now()
 let all = msg(doc(),c"findString:withOptions:",ns(c"concrete"),1)
 tellms(c"search_all_block_ms=",(Mac.now()-t3)*1000.0)
 tellms(c"search_all_hits=",msg(all,c"count").to_f64())
}
'''
NEW_PROBE = '''
priv fn all_pictured() -> bool needs { Mac } {
 let rows = msg(get(c"list"),c"subviews")
 let clip = Mac.rect(msg(get(c"railScroll"),c"contentView"),Mac.sel(c"bounds"),0)
 for i in 0..count(rows) {
  let v = item(rows,i)
  if yes(v,c"isHidden") { continue }
  let r = frame_of(v)
  if r.y+r.h<clip.y || r.y>clip.y+clip.h { continue }
  if msg(pinned(v,c"pic"),c"contents")==0 { return false }
 }
 true
}
priv fn probe(path:u64) needs { Mac } {
 let t0 = Mac.now()
 let _ = show(msg(Mac.cls(c"NSURL"),c"fileURLWithPath:",path))
 set(win(),c"displayIfNeeded")
 tellms(c"open_ms=",(Mac.now()-t0)*1000.0)
 spin(0.6)
 let clip = msg(get(c"railScroll"),c"contentView")
 let h = bounds_of(get(c"list")).h
 let vis = Mac.rect(clip,Mac.sel(c"bounds"),0)
 let worst:f64 = 0.0
 let total:f64 = 0.0
 let steps:f64 = 0.0
 let from = Mac.now()
 for i in 1..41 {
  let y = i.to_f64()*173.0
  if y>h-vis.h { break }
  let t = Mac.now()
  let _ = Mac.pair(clip,Mac.sel(c"scrollToPoint:"),0.0,y,0)
  let d = (Mac.now()-t)*1000.0
  total=total+d
  steps=steps+1.0
  if d>worst { worst=d }
 }
 tellms(c"rail_steps=",steps)
 tellms(c"rail_total_ms=",total)
 tellms(c"rail_worst_ms=",worst)
 while !all_pictured() && Mac.now()-from<20.0 { slice(0.001) }
 tellms(c"rail_ready_ms=",(Mac.now()-from)*1000.0)
 spin(0.3)
 let t2 = Mac.now()
 find_open(ns(c"zqxj not present"))
 let block = (Mac.now()-t2)*1000.0
 while !(all_read() && same(msg(get(c"tally"),c"stringValue"),c"No matches")) && Mac.now()-t2<30.0 {
  let t = Mac.now()
  slice(0.001)
  block=high(block,(Mac.now()-t)*1000.0)
 }
 tellms(c"first_search_block_ms=",block)
 tellms(c"first_search_done_ms=",(Mac.now()-t2)*1000.0)
 spin(0.2)
 set(get(c"query"),c"setStringValue:",ns(c"concrete"))
 let t3 = Mac.now()
 asked()
 tellms(c"search_all_block_ms=",(Mac.now()-t3)*1000.0)
 tellms(c"search_all_hits=",hits_count().to_f64())
}
'''

def patch(path, pairs):
    text = path.read_text()
    for old, new in pairs:
        if text.count(old) != 1: sys.exit(f'{path.name} has changed. The probe expects this once:\n{old}')
        text = text.replace(old, new)
    path.write_text(text)

def build(name, source, parts, suffix, probe):
    copy, app = WORK / name, WORK / f'{name}.app'
    for old in (copy, app): shutil.rmtree(old, ignore_errors=True)
    copy.mkdir(parents=True)
    for part in parts:
        (shutil.copytree if (source / part).is_dir() else shutil.copy)(source / part, copy / part)
    probe(copy)
    (app / 'Contents/MacOS').mkdir(parents=True)
    shutil.copytree(copy / 'Resources', app / 'Contents/Resources')
    shutil.copy(copy / 'Info.plist', app / 'Contents')
    for edit in (f'Set :CFBundleIdentifier org.ternpdf.Tern.{suffix}', 'Delete :CFBundleDocumentTypes'):
        subprocess.run(['/usr/libexec/PlistBuddy', '-c', edit, app / 'Contents/Info.plist'], check=True)
    subprocess.run(['blood', 'build', '--release', '--opt', '3', '-o', app / 'Contents/MacOS/Tern'], cwd=copy, check=True, stdout=subprocess.DEVNULL)
    subprocess.run(['codesign', '--force', '--sign', '-', app], check=True, capture_output=True)

def old_probe(copy):
    main = copy / 'main.blood'
    patch(main, [
        (' set(win(),c"makeKeyAndOrderFront:",0)\n set(app(),c"activateIgnoringOtherApps:",1)\n set(win(),c"displayIfNeeded")\n let elapsed',
         f' Mac.size(win(),Mac.sel(c"setContentSize:"),1120.0,772.0)\n {BEHIND}\n set(win(),c"displayIfNeeded")\n let elapsed'),
        (' if verify { smoke()', ' special(args)\n if verify { smoke()'),
        (' set(app(),c"setActivationPolicy:",0)', ' set(app(),c"setActivationPolicy:",2)'),
        (' set(w,c"setFrameAutosaveName:",ns(c"TernWorkspace"))\n', '')])
    text = main.read_text().replace('set(win(),c"makeKeyAndOrderFront:",0)', 'set(win(),c"orderFrontRegardless")')
    main.write_text(text + SHARED.replace('SAY', 'print_obj') + OLD_PROBE)

def new_probe(copy):
    patch(copy / 'src/main.blood', [
        (' if checking { set(win(),c"orderBack:",0) } else { set(win(),c"makeKeyAndOrderFront:",0); set(app(),c"activateIgnoringOtherApps:",1) }\n',
         f' let _ = Mac.pair(win(),Mac.sel(c"setContentSize:"),1120.0,772.0,0)\n {BEHIND}\n'),
        ('  menu_bar()\n', '  menu_bar()\n  special(msg(msg(Mac.cls(c"NSProcessInfo"),c"processInfo"),c"arguments"))\n'),
        (' set(app(),c"setActivationPolicy:",if checking { 2 } else { 0 })\n', ' set(app(),c"setActivationPolicy:",2)\n'),
        (' if !checking { set(w,c"setFrameAutosaveName:",ns(c"TernWorkspace")) }\n', '')])
    (copy / 'src/probe.blood').write_text('namespace tern\n' + SHARED.replace('SAY', 'print') + NEW_PROBE)

def binary(app): return str(WORK / f'{app}.app/Contents/MacOS/Tern')
def pdf(name): return str(WORK / f'{name}.pdf')

def once(app, *args):
    began = time.perf_counter()
    run = subprocess.run([binary(app), '-NSTreatUnknownArgumentsAsOpen', 'NO', *args], capture_output=True, text=True, timeout=60)
    wall = (time.perf_counter() - began) * 1000
    if run.returncode: sys.exit(f'{app} stopped with {run.returncode}:\n{(run.stdout + run.stderr)[-600:]}')
    return wall, run.stdout + run.stderr

def launch(app):
    wall, out = once(app, '--bench')
    return {'process_ms': wall, 'inside_ms': float(re.findall(r'\d+\.\d+', out)[-1])}

def probe(name): return lambda app: {k: float(v) for k, v in re.findall(r'([a-z_]+)=([0-9.eE+-]+)', once(app, '--probe', pdf(name))[1])}

def settled(app, name):
    held = subprocess.Popen([binary(app), '-NSTreatUnknownArgumentsAsOpen', 'NO', *(['--hold', pdf(name)] if name else [])], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(10)
        out = subprocess.run(['footprint', '-p', str(held.pid), '-f', 'bytes'], capture_output=True, text=True).stdout
        return int(re.search(r'phys_footprint: (\d+)', out)[1]) / 1048576
    finally: held.kill(); held.wait()

def report(title, rows):
    print(f'\n{title}\n{"":24}{"old median":>12}{"p95":>9}{"min to max":>20}{"new median":>16}{"p95":>9}{"min to max":>20}')
    for key in rows[0][2]:
        line = f'{key:24}'
        for app in ('old', 'new'):
            x = sorted(row[2][key] for row in rows if row[1] == app)
            line += f'{statistics.median(x):{12 if app == "old" else 16}.2f}{x[round(.95 * (len(x) - 1))]:9.2f}{f"{x[0]:.1f} to {x[-1]:.1f}":>20}'
        print(line, flush=True)
    with open(WORK / f'{title}.csv', 'w', newline='') as f:
        out = csv.writer(f)
        out.writerow(['run', 'app', *rows[0][2]])
        out.writerows([i, app, *values.values()] for i, app, values in rows)

def compare(title, measure):
    for app in ('old', 'new'): measure(app)  # One of each to warm the caches, not counted.
    report(title, [(i, app, measure(app)) for i in range(RUNS) for app in (('old', 'new') if i % 2 == 0 else ('new', 'old'))])

if __name__ == '__main__':
    WORK.mkdir(parents=True, exist_ok=True)
    if not all(os.path.exists(pdf(f)) for f in FILES):
        subprocess.run(['swiftc', '-O', '-o', WORK / 'fixtures', HERE / 'fixtures.swift'], check=True)
        subprocess.run([WORK / 'fixtures', WORK], check=True)
    build('old', OLD, ['main.blood', 'package.blood', 'Info.plist', 'Resources', 'Artwork'], 'measureold', old_probe)
    build('new', NEW, ['src', 'package.blood', 'Info.plist', 'Resources'], 'measurenew', new_probe)
    compare('launch', launch)
    for f in FILES: compare(f, probe(f))
    # Memory does not depend on timing, so four at once are as good as one.
    cases = [(i, app, name) for i in range(3) for name in ['', *FILES] for app in ('old', 'new')]
    with ThreadPoolExecutor(4) as pool: sizes = list(pool.map(lambda c: settled(c[1], c[2]), cases))
    for name in ['', *FILES]: report(f'memory {name or "home"}', [(i, app, {'settled_mib': mib}) for (i, app, n), mib in zip(cases, sizes) if n == name])
    for app in ('old', 'new'): subprocess.run(['defaults', 'delete', f'org.ternpdf.Tern.measure{app}'], capture_output=True)
    print(f'\nRaw values: {WORK}')
