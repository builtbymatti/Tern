// Turns the SVGs in this folder into src/glyphs.blood. Run `node Artwork/glyphs.mjs` after editing one.
// Every icon is a round-capped line plus one solid mass on a 20-unit grid. `data-drift` is how far the
// mass travels on hover ("dx dy degrees"); `data-spin` turns the whole glyph instead.
import { readdirSync, readFileSync, writeFileSync } from 'node:fs'
const here = new URL('./', import.meta.url), size = { M: 2, L: 2, H: 1, V: 1, C: 6, Q: 4, A: 7, Z: 0 }
const arc = (x1, y1, rx, ry, turn, large, sweep, x2, y2) => {
  if (x1 === x2 && y1 === y2) return []
  const p = turn * Math.PI / 180, c = Math.cos(p), s = Math.sin(p), dx = (x1 - x2) / 2, dy = (y1 - y2) / 2
  const a = c * dx + s * dy, b = c * dy - s * dx, grow = Math.max(1, Math.sqrt(a * a / rx / rx + b * b / ry / ry)); rx *= grow; ry *= grow
  const k = (large === sweep ? -1 : 1) * Math.sqrt(Math.max(0, (rx * rx * ry * ry - rx * rx * b * b - ry * ry * a * a) / (rx * rx * b * b + ry * ry * a * a)))
  const u = k * rx * b / ry, v = -k * ry * a / rx, cx = c * u - s * v + (x1 + x2) / 2, cy = s * u + c * v + (y1 + y2) / 2
  const from = Math.atan2((b - v) / ry, (a - u) / rx); let span = Math.atan2((-b - v) / ry, (-a - u) / rx) - from
  if (sweep && span < 0) span += 2 * Math.PI; if (!sweep && span > 0) span -= 2 * Math.PI
  const n = Math.ceil(Math.abs(span) / (Math.PI / 2) - 1e-9), step = span / n, t = 4 / 3 * Math.tan(step / 4), at = (q, z) => [cx + c * rx * q - s * ry * z, cy + s * rx * q + c * ry * z]
  return Array.from({ length: n }, (_, i) => { const f = from + i * step, g = f + step
    return ['C', ...at(Math.cos(f) - t * Math.sin(f), Math.sin(f) + t * Math.cos(f)), ...at(Math.cos(g) + t * Math.sin(g), Math.sin(g) - t * Math.cos(g)), ...at(Math.cos(g), Math.sin(g))] })
}
// Whole hundredths of a unit, absolute M L C Q Z only, so the app needs a very small reader.
export const flatten = d => {
  const out = []; let x = 0, y = 0, sx = 0, sy = 0
  for (const [, op, rest] of d.matchAll(/([MLHVCQAZ])([^MLHVCQAZ]*)/g)) {
    const n = (rest.match(/-?(?:\d+\.?\d*|\.\d+)/g) ?? []).map(Number), w = size[op]
    if (w && (!n.length || n.length % w)) throw Error(`bad ${op} in ${d}`)
    if (!w) { out.push(['Z']); x = sx; y = sy; continue }
    for (let i = 0; i < n.length; i += w) {
      const v = n.slice(i, i + w)
      if (op === 'H') out.push(['L', x = v[0], y]); else if (op === 'V') out.push(['L', x, y = v[0]])
      else if (op === 'A') { out.push(...arc(x, y, ...v)); [x, y] = v.slice(5) }
      else { out.push([op === 'M' && i ? 'L' : op, ...v]); [x, y] = v.slice(-2); if (op === 'M' && !i) [sx, sy] = [x, y] }
    }
  }
  return out.map(([op, ...v]) => op + v.map(n => Math.round(n * 100)).join(' ')).join('')
}
// The ring around a chosen app icon is the outline of the icon's own tile, moved outwards. Around a shape like this a
// larger copy would not do: the gap has to be the same everywhere. The icon fills a cell of 46 points, and the
// middle of the ring runs 3.5 points outside the tile.
const hoop = d => {
  const cell = 46 / 1024, away = 3.5 / cell, curves = []; let at, bend
  for (const [, op, rest] of d.matchAll(/([MCSZ])([^MCSZ]*)/g)) {
    const n = (rest.match(/-?[\d.]+/g) ?? []).map(Number), w = { M: 2, C: 6, S: 4 }[op]
    if (op === 'M') at = n; else for (let i = 0; i < n.length; i += w) {
      const v = [...(op === 'S' ? [2 * at[0] - bend[0], 2 * at[1] - bend[1]] : []), ...n.slice(i, i + w)]
      curves.push([at, v.slice(0, 2), v.slice(2, 4), v.slice(4)]); bend = v.slice(2, 4); at = v.slice(4)
    }
  }
  const both = f => [0, 1].map(f), put = p => p.map(x => Math.round(x * cell * 100)).join(' ')
  const moved = curves.map(([a, b, c, e]) => {
    const way = t => { const v = both(k => (1 - t) ** 2 * (b[k] - a[k]) + 2 * (1 - t) * t * (c[k] - b[k]) + t * t * (e[k] - c[k])), l = Math.hypot(...v); return v.map(x => x / l) }
    const out = t => { const w = way(t); return both(k => (1 - t) ** 3 * a[k] + 3 * (1 - t) ** 2 * t * b[k] + 3 * (1 - t) * t * t * c[k] + t ** 3 * e[k] + (k ? -w[0] : w[1]) * away) }
    // Same ends, same directions, and through the same middle.
    const p = out(0), q = out(1), m = out(.5), u = way(0), w = way(1), g = both(k => (8 * m[k] - 4 * p[k] - 4 * q[k]) / 3), z = u[1] * w[0] - u[0] * w[1]
    const s = (q => (q[1] * w[0] - q[0] * w[1]) / z)(g), r = (u[0] * g[1] - u[1] * g[0]) / z
    return [p, both(k => p[k] + s * u[k]), both(k => q[k] - r * w[k]), q]
  })
  return `M${put(moved[0][0])}${moved.map(c => `C${c.slice(1).map(put).join(' ')}`).join('')}Z`
}
const names = readdirSync(here).filter(f => /^[a-z]+\.svg$/.test(f)).map(f => f.slice(0, -4)).sort()
const cap = s => s[0].toUpperCase() + s.slice(1)
const read = name => {
  const svg = readFileSync(new URL(`${name}.svg`, here), 'utf8'), part = id => { const tag = svg.match(new RegExp(`<path id="${id}"[^>]*>`))?.[0] ?? ''
    return { d: flatten(tag.match(/ d="([^"]*)"/)?.[1] ?? ''), drift: (tag.match(/data-drift="([^"]*)"/)?.[1] ?? '0 0 0').split(' ').map(Number) } }
  return { line: part('line'), mass: part('mass'), twin: part('twin'), spin: Number(svg.match(/data-spin="([^"]*)"/)?.[1] ?? 0) }
}
if (process.argv[1]?.endsWith('glyphs.mjs')) {
  const g = names.map(n => [cap(n), read(n)]), real = n => Number.isInteger(n) ? `${n}.0` : String(n).replace(/^(-?)\./, '$10.')
  const table = (fn, type, pick, none) => `priv fn ${fn}(i:Icon) -> ${type} {\n match i {\n${g.filter(([, v]) => pick(v) !== none).map(([n, v]) => `  .${n} => ${pick(v)},`).join('\n')}\n${g.some(([, v]) => pick(v) === none) ? `  _ => ${none},\n` : ''} }\n}`
  const move = p => p.drift.some(Boolean) ? `Drift{x:${real(p.drift[0])},y:${real(p.drift[1])},turn:${real(p.drift[2])}}` : 'Drift{x:0.0,y:0.0,turn:0.0}'
  const bird = readFileSync(new URL('Bird.svg', here), 'utf8').match(/ d="([^"]*)"/)[1]
  const tile = readFileSync(new URL('Tern.svg', here), 'utf8').match(/ id="tile" d="([^"]*)"/)[1]
  writeFileSync(new URL('../src/glyphs.blood', here), `namespace tern
// Generated from Artwork/*.svg by Artwork/glyphs.mjs. Edit the artwork, not this file.
@derive(Copy,Eq)
priv enum Icon { None, ${g.map(([n]) => n).join(', ')} }
@derive(Copy)
priv struct Drift { x:f64, y:f64, turn:f64 }
priv const BIRD:str = "${flatten(bird)}"
priv const HOOP:str = "${hoop(tile)}"
${table('icon_line', 'str', v => `"${v.line.d}"`, '""')}
${table('icon_mass', 'str', v => `"${v.mass.d}"`, '""')}
${table('icon_twin', 'str', v => `"${v.twin.d}"`, '""')}
${table('icon_drift', 'Drift', v => move(v.mass), 'Drift{x:0.0,y:0.0,turn:0.0}')}
${table('icon_drift_twin', 'Drift', v => move(v.twin), 'Drift{x:0.0,y:0.0,turn:0.0}')}
${table('icon_spin', 'f64', v => real(v.spin), '0.0')}
`)
  console.log(`${g.length} icons`)
}
