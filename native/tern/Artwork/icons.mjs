// Draws the two other app icons and the strip the settings show. Run `node Artwork/icons.mjs` after editing
// Black.svg, White.svg or Tern.svg. It needs the packages of the root folder and macOS's own iconutil.
// Every size is drawn from the artwork. None is scaled down from another.
import { execFileSync } from 'node:child_process'
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { Resvg } from '@resvg/resvg-js'
import sharp from 'sharp'
const here = fileURLToPath(new URL('./', import.meta.url)), out = join(here, '../Resources')
const draw = (name, side) => new Resvg(readFileSync(join(here, `${name}.svg`), 'utf8'), { fitTo: { mode: 'width', value: side } }).render().asPng()
const work = mkdtempSync(join(tmpdir(), 'tern-icons-'))
for (const name of ['Black', 'White']) {
  const set = join(work, `${name}.iconset`)
  mkdirSync(set)
  for (const side of [16, 32, 128, 256, 512]) for (const scale of [1, 2]) writeFileSync(join(set, `icon_${side}x${side}${scale === 2 ? '@2x' : ''}.png`), draw(name, side * scale))
  execFileSync('iconutil', ['-c', 'icns', set, '-o', join(out, `Tern${name}.icns`)])
}
rmSync(work, { recursive: true })
// Three cells of 46 points beside each other, in the order of the settings, at two pixels to the point.
const side = 92, strip = ['Tern', 'Black', 'White'].map((name, i) => ({ input: draw(name, side), left: i * side, top: 0 }))
await sharp({ create: { width: side * strip.length, height: side, channels: 4, background: { r: 0, g: 0, b: 0, alpha: 0 } } }).composite(strip).png({ compressionLevel: 9 }).toFile(join(out, 'Icons.png'))
console.log(`${strip.length} icons`)
