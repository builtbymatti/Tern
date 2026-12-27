#!/usr/bin/env python3
"""Measures Tern 0.4.0, which drew with PDFKit, against the source in this repository.

  measure.py [runs] [folder]     20 runs of each, in a new folder

Both versions are copied, given the same probe, and built with the same flags. They run one at a time in
alternating order, in a window behind everything else, and never take the keyboard. Raw values are written
to the folder as CSV. Nothing in the repository changes. The probes end in .txt because Blood would take
them for a part of the app otherwise."""
import csv, io, os, pathlib, re, shutil, statistics, subprocess, sys, tarfile, tempfile, time

HERE = pathlib.Path(__file__).resolve().parent
NEW = HERE.parents[2]
RUNS = int(sys.argv[1]) if len(sys.argv) > 1 else 20
WORK = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else tempfile.gettempdir() + '/tern-engine-measure').resolve()
os.environ['PATH'] = f'{NEW.parent}/.blood/bin:{pathlib.Path.home()}/.blood/bin:' + os.environ['PATH']
APPS = {'0.4.0': WORK / 'old/Tern.app', '0.5.0': WORK / 'new/Tern.app'}

def sh(*args, **more): return subprocess.run([str(a) for a in args], check=True, **more)

def swap(text, a, b):
    assert text.count(a) == 1, a
    return text.replace(a, b)

def build(name, folder, probe):
    main = folder / 'src/main.blood'
    s = main.read_text()
    s = swap(s, ' if checking { set(win(),c"orderBack:",0) } else { set(win(),c"makeKeyAndOrderFront:",0); set(app(),c"activateIgnoringOtherApps:",1) }\n',
             ' let _ = Mac.pair(win(),Mac.sel(c"setContentSize:"),1120.0,772.0,0)\n set(win(),c"setLevel:",0xffffffff80000018); set(win(),c"setCollectionBehavior:",1); set(win(),c"orderFrontRegardless")\n')
    s = swap(s, '  menu_bar()\n', '  menu_bar()\n  special(msg(msg(Mac.cls(c"NSProcessInfo"),c"processInfo"),c"arguments"))\n')
    s = swap(s, ' set(app(),c"setActivationPolicy:",if checking { 2 } else { 0 })\n', ' set(app(),c"setActivationPolicy:",2)\n')
    s = swap(s, ' if !checking { set(w,c"setFrameAutosaveName:",ns(c"TernWorkspace")) }\n', '')
    main.write_text(s)
    shutil.copy(HERE / probe, folder / 'src/probe.blood')
    app = folder / 'Tern.app/Contents'
    (app / 'MacOS').mkdir(parents=True)
    shutil.copytree(folder / 'Resources', app / 'Resources')
    shutil.copy(folder / 'Info.plist', app)
    for change in (f'Set :CFBundleIdentifier org.ternpdf.Tern.measure{name.replace(".", "")}', 'Delete :CFBundleDocumentTypes'):
        sh('/usr/libexec/PlistBuddy', '-c', change, app / 'Info.plist')
    if (folder / 'engine').is_dir():
        sh('blood', 'build', '--release', '--opt', '3', '-o', app / 'MacOS/tern-engine', cwd=folder / 'engine')
        sh('codesign', '--force', '--sign', '-', app / 'MacOS/tern-engine')
    sh('blood', 'build', '--release', '--opt', '3', '-o', app / 'MacOS/Tern', cwd=folder)
    sh('codesign', '--force', '--sign', '-', app.parent)

def run(app, *args):
    t = time.perf_counter()
    r = subprocess.run([str(APPS[app] / 'Contents/MacOS/Tern'), '-NSTreatUnknownArgumentsAsOpen', 'NO', *map(str, args)], capture_output=True, text=True, timeout=120)
    whole = (time.perf_counter() - t) * 1000
    assert r.returncode == 0, (app, args, r.stderr[-400:])
    return {'process_ms': whole, **{k: float(v) for k, v in re.findall(r'([a-z_]+)=([0-9.eE+-]+)', r.stdout + r.stderr)}}

def series(name, runs, *args):
    rows = []
    for app in APPS: run(app, *args)
    for i in range(runs):
        for app in (list(APPS) if i % 2 == 0 else list(APPS)[::-1]): rows.append({'run': i, 'app': app, **run(app, *args)})
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(WORK / f'{name}.csv', 'w') as f: w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(rows)
    print(f'\n{name}, {runs} runs of each: median (95th percentile)')
    for k in keys[2:]:
        cells = []
        for app in APPS:
            x = sorted(r[k] for r in rows if r['app'] == app and k in r)
            cells.append(f'{statistics.median(x):9.1f} ({x[round(.95 * (len(x) - 1))]:.1f})' if x else '-')
        print(f'  {k:26}' + ''.join(f'{c:>22}' for c in cells), flush=True)

if WORK.exists(): sys.exit(f'{WORK} is there already. Name a new folder, or remove that one first.')
WORK.mkdir(parents=True)
old = subprocess.run(['git', 'archive', 'v0.4.0:native/tern'], cwd=NEW.parents[1], check=True, capture_output=True).stdout
tarfile.open(fileobj=io.BytesIO(old)).extractall(WORK / 'old', filter='data')
(WORK / 'new').mkdir()
for part in ('src', 'engine', 'Resources'): shutil.copytree(NEW / part, WORK / 'new' / part)
for part in ('package.blood', 'Info.plist'): shutil.copy(NEW / part, WORK / 'new' / part)
build('0.4.0', WORK / 'old', 'probe-0.4.0.blood.txt')
build('0.5.0', WORK / 'new', 'probe-0.5.0.blood.txt')
sh('swiftc', '-O', HERE.parent / '2026-12-27/fixtures.swift', '-o', WORK / 'fixtures')
sh(WORK / 'fixtures', WORK)
series('launch', RUNS, '--bench')
for name in ('manual-400', 'scan-60'): series('sharp-' + name, RUNS, '--sharp', WORK / f'{name}.pdf')
series('sharp-vector-24', max(1, RUNS // 2), '--sharp', WORK / 'vector-24.pdf')
series('feel-manual-400', RUNS, '--feel', WORK / 'manual-400.pdf')
