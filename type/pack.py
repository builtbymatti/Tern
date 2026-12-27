"""Trim Tern Sans and Tern Text to European Latin and write them where the site and the app load them.
Needs fonttools and brotli: python3 -m venv .venv && .venv/bin/pip install fonttools brotli"""
from pathlib import Path
from fontTools import subset
from fontTools.ttLib import TTFont, TTCollection
HERE = Path(__file__).resolve().parent
SITE = HERE.parent/'site'
APP = HERE.parent/'native/tern/Resources'
# Latin with its accents, punctuation, currency, letterlike signs, arrows and math.
CHARS = [*range(0x20,0x250),*range(0x2b0,0x330),0x3bc,0x3c0,*range(0x1e80,0x1e86),0x1e9e,0x1ef2,0x1ef3,*range(0x2000,0x20c0),*range(0x2100,0x2130),*range(0x2150,0x2160),*range(0x2190,0x2196),*range(0x2200,0x2270),0xfb01,0xfb02]
def cut(path):
    o = subset.Options()
    o.layout_features = ['kern','mark','mkmk','ccmp','locl','case','frac','rvrn']
    o.name_IDs = ['*']; o.notdef_outline = True; o.glyph_names = False
    font = TTFont(path); s = subset.Subsetter(o); s.populate(unicodes=CHARS); s.subset(font)
    return font
for name in ('TernSans','TernText'):
    font = cut(HERE/f'variable/{name}Variable.ttf')
    if name == 'TernSans':
        # A lower line box, so selected headline lines do not paint over each other. The baseline stays put,
        # because ascent minus descent is still 0.77 em.
        em = font['head'].unitsPerEm; up, down = round(.89*em), round(.12*em)
        font['hhea'].ascent = font['OS/2'].sTypoAscender = font['OS/2'].usWinAscent = up
        font['hhea'].descent = font['OS/2'].sTypoDescender = -down
        font['OS/2'].usWinDescent = down
        font['hhea'].lineGap = font['OS/2'].sTypoLineGap = 0
    font.flavor = 'woff2'; font.save(SITE/f'{name}.woff2')
# One collection, so the app registers one file at launch.
pack = TTCollection(); pack.fonts = [cut(HERE/f'desktop/TernText-{w}.ttf') for w in ('Regular','Medium','SemiBold')]
pack.save(APP/'TernText.ttc', shareTables=True)
