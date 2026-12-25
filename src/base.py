"""Read the original executable and address its sections for build 3354."""

import os
import struct
from pathlib import Path

import pefile

FONT_DIR = Path(os.environ["SystemRoot"]) / "Fonts"
d = Path("game/pigeon.exe").read_bytes()
p = pefile.PE(data=d, fast_load=True)
base = p.OPTIONAL_HEADER.ImageBase


def sec(name):
    return next(s for s in p.sections if s.Name.startswith(name.encode()))


def off(address):
    rva = address - base if address >= base else address
    return p.get_offset_from_rva(rva)


def read(address, size):
    start = off(address)
    return d[start : start + size]


def q(value):
    return struct.pack("<Q", value)
