"""Test the translation functions and verify the generated executable."""

import collections
import ctypes as c
import hashlib
import io
import random
import struct
import subprocess
from ctypes import wintypes as w
from pathlib import Path

import pefile
from base import FONT_DIR, base, p, q
from fontTools.ttLib import TTFont
from layout import MENU_NOTICE, button_set, choose, estimate, interface_edits
from source_rows import (
    clean,
    formats,
    label,
    marker,
    official_maps,
    original,
    title_en,
    title_zh,
    values,
)

subprocess.check_call(
    [
        "gcc",
        "-std=c11",
        "-Os",
        "-shared",
        "-ffreestanding",
        "-fno-builtin",
        "-o",
        "mock.dll",
        "mock.c",
    ]
)
fn = c.CDLL(str(Path("mock.dll").absolute())).run_sample
fn.argtypes = [c.c_char_p, c.c_uint32, c.c_char_p, c.POINTER(c.c_uint32), c.c_uint32, c.c_uint32]
fn.restype = c.c_int


def tr(*parts, keep=0):
    src = b"".join(parts)
    assert len(src) > 0
    sizes = (c.c_uint32 * len(parts))(*map(len, parts))
    buf = c.create_string_buffer(2053)
    length = fn(src, len(src), buf, sizes, len(parts), keep)
    assert 0 <= length <= 2048 and sum(sizes) == length
    t = buf.raw[:length]
    t.decode("utf-8")
    ret = []
    off = 0
    for n in sizes:
        ret.append(t[off : off + n])
        off += n
    return ret


cases = []


def addcase(a, b):
    a = a.encode()
    b = b.encode()
    result = tr(a)
    assert result == [b], (a, b, result)
    assert tr(a, keep=1) == [a]
    cases.append((a, b))


for i, (a, b) in values.items():
    if not b.strip():
        continue
    a, b = clean(a), clean(b)
    if "{}" in a:
        types = formats.get(i, marker(a) * a.count("{}"))
        params = [str(31 + k) if t == "#" else "iTest" + str(k) for k, t in enumerate(types)]
        addcase(a.format(*params), b.format(*params))
    else:
        addcase(a, b)
print("Checked", len(cases), "original and translated pairs, plus input-field exclusions")
for map_id in official_maps:
    for mode_id in (712, 713, 714):
        addcase(
            title_en.format(values[map_id][0].upper(), values[mode_id][0].upper()),
            title_zh.format(values[map_id][1], values[mode_id][1]),
        )
for i in [2398, 2403, 2404, 2645, 2646, 2647, 2648, 2649]:
    for n in ("Classic", "Play", "The Roof", "ABC_123", "Test 游戏", "Player🎮"):
        addcase(values[i][0].format(n), values[i][1].format(n))
for mode_id in (712, 713, 714):
    addcase(
        title_en.format("Map42", values[mode_id][0].upper()),
        title_zh.format("Map42", values[mode_id][1]),
    )
for i in [2405, 2406, 2407, 2413]:
    addcase(values[i][0].format(1, 25, 4), values[i][1].format(1, 25, 4))
print("Nested titles, spectator / round counts and unmodified player names passed")
for k in ("Bot 11", "BOT 11", "bot 11"):
    addcase(k, label(1013) + " 11")
for spaces in (1, 2, 3):
    addcase("MAP" + " " * spaces + "·" + " " * spaces + "CLASSIC", label(2249) + " · " + label(712))
    addcase("HOST" + " " * spaces + "0 ms", label(1420) + " 0 ms")
addcase("Ready", label(1422))
addcase("invite only · The Roof · Classic", " · ".join(label(i) for i in [1992, 2376, 712]))
addcase("friends only · Map42 · TEAM DEATHMATCH", " · ".join([label(2372), "Map42", label(713)]))
addcase("draw", label(2689))
addcase("Draw", label(2389))
addcase("DRAW", label(2389))
addcase("mine", label(2690) if 2690 in values else label(2021))
assert tr(b"draw") != tr(b"Draw") and tr(b"mine") != tr(b"Mine")
if 2680 in values:
    addcase("ROUND 1 TO BOT 11", label(2680).format("1", label(1013) + " 11"))
    addcase("ROUND 1 TO Classic", label(2680).format("1", "Classic"))
if 2678 in values:
    addcase("NEXT ROUND 2   ·   REPLAY", label(2678).format("2", label(1273)))
    addcase("NEXT ROUND 2  ·  REPLAY", label(2678).format("2", label(1273)))
else:
    for sep in (" · ", "  ·  ", "   ·   "):
        addcase("NEXT ROUND 2" + sep + "REPLAY", label(2605) + " 2 · " + label(1273))
if 2696 in values:
    addcase("Tab scores", label(2696).format(label(1637)))
for k, arg in [(2730, (1,)), (2782, (0,)), (2787, (0, 1)), (2691, ("R",)), (2693, ("A_B", "8.5"))]:
    if k in values:
        addcase(original(k).format(*arg), label(k).format(*arg))
for key in ("Enter", "T", "F7", "Mouse 4", "回车"):
    addcase("Press " + key + " to chat", label(2829).format(key))
if 2828 in values:
    for k in (2688, 2689, 2690, 2709, 2714, 2780, 2781, 2783, 2784, 2785, 2786, 2797, 2801):
        addcase(original(k), label(k))
    for amount in (0, 1, 10, 32):
        addcase("hosting · " + str(amount) + " players", label(2782).format(amount))
        addcase("Start anyway (" + str(amount) + " in)", label(2730).format(amount))
    addcase("ROUND 1 TO BOT 11", label(2680).format(1, label(1013) + " 11"))
    addcase("ROUND 7 TO Player 示例", label(2680).format(7, "Player 示例"))
    addcase("not enough crumbs: 0/1", label(2787).format(0, 1))
    addcase("Host: you", label(2790))
    addcase("SPOTTED BY  Bot 5   ·   14.2 m away", label(2693).format(label(1013) + " 5", "14.2"))
    addcase("quick match · Classic · waiting for players", label(2717).format(label(712), ""))
if 2836 in values:
    assert set(values) == set(range(1, 2837))
    for n in (2, 7, 11, 32):
        for i in (2831, 2833, 2835):
            addcase(original(i).format(n), label(i).format(n))
    for i in (2830, 2832, 2834, 2836):
        assert tr(b"Bot 3", b"   ", original(i).encode()) == [
            (label(1013) + " 3").encode(),
            b"   ",
            label(i).encode(),
        ]
print("In-game UI text checks passed")
rnd = random.Random(3354)
for it in range(5000):
    v = rnd.choices(cases, k=rnd.randrange(1, 17))
    if sum(len(a) for a, b in v) > 1024 or sum(len(b) for a, b in v) > 2048:
        continue
    outs = tr(*[a for a, b in v])
    assert outs == [b for a, b in v], (v, outs)
for it in range(2500):
    text = b"x" + rnd.randbytes(rnd.randrange(0, 450)).hex().encode()
    assert tr(text) == [text]
for x in [b"1234", b"!", b"   ", b"\t\n", b"x" * 1025, b"Open_XYZ", b"W", "玩家_abc".encode()]:
    assert tr(x) == [x]
print("Passed mixed-section and unknown text checks")
# The padlock is supplied by the embedded icon font, verified separately below.
characters = {
    c
    for original_text, text in values.values()
    if original_text != text
    for c in text
    if not c.isspace() and ord(c) != 0x1F512
}
for name in ["msyh.ttc", "msyhbd.ttc"]:
    with TTFont(str(FONT_DIR / name), fontNumber=0, lazy=True) as font:
        cmap = font.getBestCmap()
        missing = sorted(c for c in characters if ord(c) not in cmap)
        if missing:
            print(name, "缺少字形", "".join(missing))
out = Path("candidate") / "pigeon.exe"
newdata = out.read_bytes()
new = pefile.PE(data=newdata, fast_load=True)
assert new.get_data(0x2CB8100, 0xF0) == p.get_data(0x2CB8100, 0xF0)
assert new.get_data(0x2CB81F8, 0x90) == p.get_data(0x2CB81F8, 0x90)
assert new.get_data(0x2CB80DE, 4) == b"Draw"
slot = new.get_qword_at_rva(0x2CB81F0) - base
assert slot == 0x2CB79A3
assert tr(new.get_data(slot, 4)) == tr(b"draw") != tr(b"Draw")
assert new.OPTIONAL_HEADER.AddressOfEntryPoint == p.OPTIONAL_HEADER.AddressOfEntryPoint
assert len(new.sections) == len(p.sections) + 2
for idx in range(16):
    if idx not in (3, 5):
        assert (
            new.OPTIONAL_HEADER.DATA_DIRECTORY[idx].dump()
            == p.OPTIONAL_HEADER.DATA_DIRECTORY[idx].dump()
        )


def relocations(pe):
    directory = pe.OPTIONAL_HEADER.DATA_DIRECTORY[5]
    data = pe.get_data(directory.VirtualAddress, directory.Size)
    off = 0
    entries = []
    while off < len(data):
        page, size = struct.unpack_from("<II", data, off)
        assert size >= 8 and size % 4 == 0 and off + size <= len(data)
        for (v,) in struct.iter_unpack("<H", data[off + 8 : off + size]):
            if v >> 12:
                entries.append((page + (v & 4095), v >> 12))
        off += size
    return collections.Counter(entries)


refs = relocations(new)
assert refs == relocations(p) + collections.Counter([(0x2CB7DB0, 10)])
assert p.get_data(0x2CB7DB0, 16) == q(1) + q(0)
for imgbase in [base, 0x180000000, 0x7FF500000000]:
    shown = []
    for i in range(8):
        cell = 0x2CB7D50 + 16 * i
        assert refs[(cell, 10)] == 1 and new.get_qword_at_rva(cell + 8) == 1
        if i != 6:
            assert new.get_data(cell, 16) == p.get_data(cell, 16)
        address = new.get_qword_at_rva(cell) + (imgbase - base)
        label_bytes = new.get_data(address - imgbase, 1)
        assert label_bytes == str(i + 1).encode()
        shown += tr(label_bytes)
    assert b"".join(shown) == b"12345678"
print("All eight hotbar labels passed at three load addresses. Other relocation entries preserved.")
assert not any((s.Characteristics & 0xA0000000) == 0xA0000000 for s in new.sections[-2:])
icons = new.get_data(0x15107C + new.get_dword_at_rva(0x151078), new.get_dword_at_rva(0x151084))
assert 0x1F512 in TTFont(io.BytesIO(icons)).getBestCmap()
print("Padlock glyph verified in the embedded icon font")
for lo, hi in [(0x1000, 0x151078), (0x15107C, 0x151084), (0x151088, 0x16429F)]:
    assert new.get_data(lo, hi - lo) == p.get_data(lo, hi - lo)
pt = 0x1642B2
notice_rva = 0x15107C + new.get_dword_at_rva(0x151078) + len(icons)
assert new.get_data(notice_rva, len(MENU_NOTICE)) == MENU_NOTICE
assert newdata.count(MENU_NOTICE) == 1
assert new.get_data(0x2A4BB1F, 41) == p.get_data(0x2A4BB1F, 41)
for off1, old1, new1 in sorted(interface_edits(notice_rva)):
    assert new.get_data(pt, off1 - pt) == p.get_data(pt, off1 - pt)
    assert new.get_data(off1, len(new1)) == new1 and p.get_data(off1, len(old1)) == old1
    pt = off1 + len(new1)
assert new.sections[0].get_data()[pt - 0x1000 :] == p.sections[0].get_data()[pt - 0x1000 :]
widths, total = estimate(*choose(), 6, button_set())
print("Host toolbar widest estimated group:", widths, "total", total, "within 436 logical pixels")
assert total <= 429
assert new.get_data(0x16429F, 10) == bytes.fromhex("48 89 c1 4c 89 f2 41 88 d8 e8")
assert int.from_bytes(new.get_data(0x1642A9, 4), "little") + 0x1642AD == 0x5B0F000
assert not any(
    s in newdata for s in [str(Path.cwd()).encode(), str(Path.cwd()).encode("utf-16-le")]
)
chk1 = w.DWORD()
chk2 = w.DWORD()
assert c.windll.imagehlp.MapFileAndCheckSumW(str(out.absolute()), c.byref(chk1), c.byref(chk2)) == 0
assert chk1.value == chk2.value and chk2.value == new.OPTIONAL_HEADER.CheckSum
print("PE checksum valid", hex(chk1.value), "sha256", hashlib.sha256(newdata).hexdigest())
