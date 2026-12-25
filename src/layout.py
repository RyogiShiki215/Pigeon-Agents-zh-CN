"""Measure lobby text and update the scoreboard and HUD for Chinese fonts."""

import struct
from functools import lru_cache
from math import ceil

from base import FONT_DIR, base, q, read
from PIL import ImageFont
from source_rows import label, values

button_starts = [
    0x21D3191,
    0x21D3225,
    0x21D32E1,
    0x21D33FD,
    0x21D3485,
    0x21D3542,
    0x21D3651,
    0x21D38D5,
]


def button_set():
    return [
        [label(2714) if 2714 in values else "Leave"],
        [label(1842)],
        [label(2571), label(2575)],
        [label(1422), label(1421)],
        [
            (label(2730) if 2730 in values else "Start anyway ({} in)").format(k)
            for k in (1, 8, 16, 32)
        ],
    ]


@lru_cache(None)
def font(sz):
    return ImageFont.truetype(str(FONT_DIR / "msyhbd.ttc"), int(sz * 20), index=0)


def estimate(sz, padding, gap, groups):
    f = font(sz)
    # Extra room for invitation icon plus pixel alignment and rounding.
    widths = [ceil(max(f.getlength(x) for x in g) / 20) + padding + 1 for g in groups]
    widths[1] += 26
    return widths, sum(widths) + gap * (len(groups) - 1)


def choose():
    groups = button_set()
    for sz, pad in [
        (14, 15),
        (14, 14),
        (13.5, 14),
        (13.5, 12),
        (13, 12),
        (12.5, 11),
        (12, 10),
        (11.5, 10),
    ]:
        _, total = estimate(sz, pad, 6, groups)
        if total <= 429:
            return sz, pad
    raise ValueError("Lobby row too wide")


def f32(x):
    return struct.pack("<f", x)


def ping_font_edit():
    # Tab scoreboard: the formatter returns "host", "bot", a dash or a
    # numeric value. The stock monospace family has no CJK glyphs.
    # Use the same FontFamily lookup as the column heading. Keep the
    # original formatter, pixel size, optional color and right alignment.
    addr = 0x1E8EA6F
    old = bytes.fromhex(
        "488b44246048898424b00000000f104424500f298424a0000000"
        "f644246801b88a9ab6ff74048b44246cf3410f10542404488b8c2440020000"
        "f30f59711cf30f5f35bf5c9f00f30f1174246848c74424500100000089442438"
    )
    assert read(addr, len(old)) == old and addr + len(old) == 0x1E8EAC8
    assert read(0x1E8EA35, 8) == bytes.fromhex("488d9c24a0000000")
    assert read(0x1E8EA5F, 16) == bytes.fromhex("4c8d7424504c89f14889fae8a1003c00")
    # r14 = &rsp[50], rbx = &rsp[a0]; their values survive both calls.
    b = bytearray.fromhex("498b4610 48894310 410f1006 0f2903")
    b.extend(bytes.fromhex("f644246801 b88a9ab6ff 0f4544246c 89442438"))

    def rel(op, target):
        b.extend(bytes.fromhex(op))
        b.extend(struct.pack("<i", target - (addr + len(b) + 4)))

    rel("488d15", 0x2CF2ED8)
    b.extend(bytes.fromhex("41b802000000 4c89f1"))
    rel("e8", 0xB4A0A0)
    b.extend(bytes.fromhex("f3410f10542404 488b8c2440020000 f30f59711c"))
    rel("f30f5f35", 0x2884774)
    b.extend(bytes.fromhex("f30f11742468"))
    assert len(b) == len(old), (len(b), len(old))
    return addr, old, bytes(b)


def hud_font_edit():
    # Build 3354 selects the built-in monospace family for the network status.
    # Reuse the adjacent status panel's game-managed UI font selection instead.
    # rsi points at the current String and is reused for the FontId after the
    # String moves to rsp+90. Keep the color, placement and scaled height.
    addr = 0x1E5FAC4
    old = bytes.fromhex(
        "4883bc24c0010000ff0f84a00000000f28bc2420030000"
        "0f28dff30f58de488b8424d001000048898424a00000000f108424c00100000f298424900000008b8424d8010000f30f1005a3b9b900f3410f59c7f30f5f05564ca200f30f118424d801000048c78424c00100000100000089442438"
        "4889742430488d8424900000004889442428"
    )
    assert read(addr, len(old)) == old and addr + len(old) == 0x1E5FB49
    assert read(0x1E5FAB4, 8) == bytes.fromhex("488db424c0010000")
    assert read(0x2CF2ED8, 32) == q(base + 0x2CF2EC8) + q(6) + q(base + 0x2CF2ECE) + q(5)
    assert read(0x2CF2EC8, 11) == b"tahomasegoe"
    b = bytearray()

    def rel(op, target):
        b.extend(bytes.fromhex(op))
        b.extend(struct.pack("<i", target - (addr + len(b) + 4)))

    b.extend(bytes.fromhex("48833eff"))  # test the same optional String via rsi
    rel("0f84", 0x1E5FB73)
    b.extend(bytes.fromhex("0f28bc2420030000 488d842490000000 4889442428"))
    b.extend(bytes.fromhex("488b5610 48895010 0f1006 0f2900"))
    b.extend(bytes.fromhex("8b4618 89442438"))  # save color outside shadow space
    rel("488d15", 0x2CF2ED8)
    b.extend(bytes.fromhex("41b802000000 4889f1"))
    rel("e8", 0xB4A0A0)
    rel("f30f1005", 0x29FB4B4)
    b.extend(bytes.fromhex("f3410f59c7"))
    rel("f30f5f05", 0x2884774)
    b.extend(bytes.fromhex("f30f114618"))
    # When the built-in knockout replay label is present, leave two font
    # heights for its red dot and the name. Keep the live HUD unchanged.
    assert read(0x1E5F88B, 20) == bytes.fromhex("4983bc2458020000ff0f94c008c80f84160a0000")
    b.extend(bytes.fromhex("4983bc2458020000ff 7408 f30f58f0 f30f58f0"))
    b.extend(bytes.fromhex("0f28df f30f58de 4889742430"))
    assert len(b) <= len(old)
    return addr, old, bytes(b).ljust(len(old), b"\x90")


def lobby_edits():
    sz, pad = choose()
    for rva in button_starts:
        assert read(rva, 24) == bytes.fromhex("c744245000000842c74424480000b041c744244000007041")
        yield rva + 12, f32(22), f32(pad)
        yield rva + 20, f32(15), f32(sz)
    # This instruction is local to the lobby row. Point it at the game's read-only 6.0.
    assert read(0x21D3160, 4) == bytes.fromhex("f30f103d") and read(0x296DEA8, 4) == f32(6)
    yield (
        0x21D3164,
        struct.pack("<i", 0x2884774 - 0x21D3168),
        struct.pack("<i", 0x296DEA8 - 0x21D3168),
    )


# Both layout passes use the frame's saved page ID, including on navigation.
MENU_CREDIT = "Ha. 汉化 · 免费禁售"
MENU_PROJECT = "RyogiShiki215/Pigeon-Agents-zh-CN"
ENGINE_LABEL = read(0x2A4BB28, 19)
assert ENGINE_LABEL == b"Pigeon Engine 1.015"
MENU_NOTICE = ENGINE_LABEL + ("    " + MENU_CREDIT + "    " + MENU_PROJECT).encode("utf-8")
# label dispatch, empty text, abbreviated label, plain text copy, join destination
MENU_LABELS = (
    (0x1ED572B, 0x1ED5950, 0x1ED58CF, 0x1ED5972, 0x930),
    (0x1EDC48C, 0x1EDC696, 0x1EDC61A, 0x1EDC6CD, 0x420),
)


def menu_label_edits(notice_rva):
    # Keep the existing single-line font, background, metrics and draw calls.
    # Only the source of the displayed string on page zero changes. The
    # engine's version fields, matchmaking version and window title are intact.
    assert read(0x1ED55BE, 8) == bytes.fromhex("4c898424a8000000")
    assert read(0x1EDC205, 8) == bytes.fromhex("4c8b8424a8000000")
    assert read(0x1EEFE66, 17) == bytes.fromhex("80bf8989000000756e80bf818900000075")
    for addr, empty, short, plain, dest in MENU_LABELS:
        measure = dest == 0x930
        old = read(addr, 147)
        assert old[:7] == bytes.fromhex("4c8bb7a8870000" if measure else "488b9fa8870000")
        assert old[7:15] == bytes.fromhex("80bc24300c000000")
        assert old[21:24] == bytes.fromhex("4d85f6" if measure else "4885db")
        assert old[30:40] == bytes.fromhex("488b87d88700004885c0")
        assert old[-16:] == bytes.fromhex("488d8c24") + struct.pack("<I", dest) + bytes.fromhex(
            "488d9424e0010000"
        )
        assert read(plain, 12) == bytes.fromhex(
            "4c8bbfa087000031d24d89f0" if measure else "488bb7a087000031d24989d8"
        )
        call = addr + len(old)
        assert read(call, 5) == b"\xe8" + struct.pack("<i", 0x1F36510 - call - 5)
        # Use RDX as the base of the engine's three version strings.
        b = bytearray.fromhex("488d97a0870000")
        b.extend(bytes.fromhex("4c8b7208" if measure else "488b5a08"))
        b.extend(old[21:24])

        def rel(op, target):
            b.extend(bytes.fromhex(op))
            b.extend(struct.pack("<i", target - (addr + len(b) + 4)))

        rel("0f84", empty)
        # Options and quit dialogs are overlays on screen zero. Only show
        # the string when neither overlay nor another page is active.
        b.extend(bytes.fromhex("8a8781890000 0a8789890000 0a8424a8000000"))
        b.extend(bytes((0x75, 18 if measure else 17)))
        # Single-line string copy uses r15/r14 when measuring and rsi/rbx
        # when painting. Enter after the original source pointer load.
        rel("4c8d3d" if measure else "488d35", notice_rva)
        b.extend(bytes.fromhex("41be" if measure else "bb"))
        b.extend(struct.pack("<I", len(MENU_NOTICE)))
        rel("e9", plain + 7)
        # Preserve both original formatting modes everywhere else. Address
        # the three slices via RDX so the dispatch fits in the same block.
        b.extend(old[7:15])
        rel("0f84", addr + 21 + struct.unpack_from("<i", old, 17)[0])
        b.extend(bytes.fromhex("488b4238 4885c0"))
        rel("0f84", short)
        b.extend(bytes.fromhex("0f104218 488b4a30 0f100a"))
        b.extend(old[-8:])
        b.extend(bytes.fromhex(
            "48c70200000000 48c7420803000000 "
            "0f114a10 0f114220 48894a30 48894238"
        ))
        b.extend(old[-16:-8])
        assert len(b) <= len(old)
        yield addr, old, bytes(b).ljust(len(old), b"\x90")


def interface_edits(notice_rva):
    yield from menu_label_edits(notice_rva)
    yield hud_font_edit()
    yield ping_font_edit()
    yield from lobby_edits()
