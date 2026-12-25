from io import BytesIO

from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable


def add_padlock(raw):
    font = TTFont(BytesIO(raw), recalcTimestamp=False)
    oldmap = font.getBestCmap().copy()
    assert font["head"].unitsPerEm == 1024 and len(oldmap) == 5
    pen = TTGlyphPen(None)
    pen.moveTo((207, 500))
    pen.lineTo((207, 630))
    pen.qCurveTo((207, 924), (512, 924))
    pen.qCurveTo((817, 924), (817, 630))
    pen.lineTo((817, 500))
    pen.lineTo((854, 500))
    pen.qCurveTo((935, 500), (935, 419))
    pen.lineTo((935, 54))
    pen.qCurveTo((935, -28), (854, -28))
    pen.lineTo((170, -28))
    pen.qCurveTo((89, -28), (89, 54))
    pen.lineTo((89, 419))
    pen.qCurveTo((89, 500), (170, 500))
    pen.closePath()
    pen.moveTo((350, 500))
    pen.lineTo((674, 500))
    pen.lineTo((674, 630))
    pen.qCurveTo((674, 788), (512, 788))
    pen.qCurveTo((350, 788), (350, 630))
    pen.closePath()
    pen.moveTo((449, 99))
    pen.lineTo((575, 99))
    pen.lineTo((562, 212))
    pen.qCurveTo((610, 240), (610, 287))
    pen.qCurveTo((610, 382), (512, 382))
    pen.qCurveTo((414, 382), (414, 287))
    pen.qCurveTo((414, 240), (462, 212))
    pen.closePath()
    name = "u1F512"
    font.setGlyphOrder(font.getGlyphOrder() + [name])
    font["glyf"][name] = pen.glyph()
    font["hmtx"].metrics[name] = (1024, 89)
    for p, e in [(0, 4), (3, 10)]:
        map12 = CmapSubtable.newSubtable(12)
        map12.platformID = p
        map12.platEncID = e
        map12.language = 0
        map12.cmap = {**oldmap, 0x1F512: name}
        font["cmap"].tables.append(map12)
    out = BytesIO()
    font.save(out)
    new = out.getvalue()
    after = TTFont(BytesIO(new))
    assert set(after.getBestCmap()) == set(oldmap) | {0x1F512}
    return new
