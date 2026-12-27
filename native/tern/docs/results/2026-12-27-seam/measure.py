#!/usr/bin/env python3
"""Measures Tern 0.2.0 against the source in this repository.

  measure.py [runs] [folder]     30 runs of each, in a temporary folder

Uses the probe, the files and the method of ../2026-12-27/measure.py and adds what a reader feels: the first
match, a scroll step and a zoom. Nothing in the repository changes."""
import importlib.util, pathlib, re, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('base', HERE.parent / '2026-12-27/measure.py')
sys.dont_write_bytecode = True
base = importlib.util.module_from_spec(spec); spec.loader.exec_module(base)
OLD = base.NEW.parents[1] / 'previous/native-0.2.0'

FEEL = '''
priv fn steps(name:std.ffi.CStr) needs { Mac } {
 let total:f64 = 0.0
 for i in 0..300 {
  let t = Mac.now()
  scroll_to(200.0+i.to_f64()*11.0)
  total+=(Mac.now()-t)*1000.0
  if i%30==0 { slice(0.002) }
 }
 tellms(name,total/300.0)
}
priv fn feel(path:u64) needs { Mac } {
 let t0 = Mac.now()
 let _ = show(msg(Mac.cls(c"NSURL"),c"fileURLWithPath:",path))
 set(win(),c"displayIfNeeded")
 tellms(c"open_ms=",(Mac.now()-t0)*1000.0)
 spin(0.5)
 let t2 = Mac.now()
 find_open(ns(c"concrete"))
 while get(c"hit")==0 && Mac.now()-t2<30.0 { slice(0.001) }
 tellms(c"first_match_ms=",(Mac.now()-t2)*1000.0)
 tellms(c"first_match_page=",(peek_hit(count_of(get(c"hit")),0)+1).to_f64())
 while !(all_read() && !yes(msg(get(c"tally"),c"stringValue"),c"hasSuffix:",ns(c"+"))) && Mac.now()-t2<30.0 { slice(0.001) }
 tellms(c"all_matches_ms=",(Mac.now()-t2)*1000.0)
 find_close(false)
 spin(0.2)
 steps(c"scroll_step_ms=")
 let t4 = Mac.now()
 zoom_to(3.2)
 tellms(c"zoom_ms=",(Mac.now()-t4)*1000.0)
 move_to((bounds_of(sheets()).w-bounds_of(clip()).w)*0.42,depth())
 spin(0.2)
 steps(c"zoomed_scroll_step_ms=")
}
'''

def probe(copy):
    base.new_probe(copy)
    file = copy / 'src/probe.blood'
    ask = ' if msg(how,c"isEqualToString:",ns(c"--hold"))!=0'
    base.patch(file, [(ask, ' if msg(how,c"isEqualToString:",ns(c"--feel"))!=0 { feel(path); Mac.stop(0) }\n' + ask)])
    file.write_text(file.read_text() + FEEL)

def feel(name): return lambda app: {k: float(v) for k, v in re.findall(r'([a-z_]+)=([0-9.eE+-]+)', base.once(app, '--feel', base.pdf(name))[1])}

if __name__ == '__main__':
    base.WORK.mkdir(parents=True, exist_ok=True)
    if not all(pathlib.Path(base.pdf(f)).exists() for f in base.FILES):
        subprocess.run(['swiftc', '-O', '-o', base.WORK / 'fixtures', HERE.parent / '2026-12-27/fixtures.swift'], check=True)
        subprocess.run([base.WORK / 'fixtures', base.WORK], check=True)
    for name, source in (('old', OLD), ('new', base.NEW)):
        base.build(name, source, ['src', 'package.blood', 'Info.plist', 'Resources'], f'measure{name}', probe)
    base.compare('launch', base.launch)
    base.compare('feel-manual-400', feel('manual-400'))
    for f in base.FILES: base.compare(f, base.probe(f))
    for name in ('old', 'new'): subprocess.run(['defaults', 'delete', f'org.ternpdf.Tern.measure{name}'], capture_output=True)
    print(f'\nRaw values: {base.WORK}')
