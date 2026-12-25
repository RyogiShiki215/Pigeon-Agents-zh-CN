"""Build the translation tables and apply the UI changes to a verified copy."""

import ctypes as ct
import hashlib
import struct
import subprocess
from pathlib import Path

import pefile
from base import base, d, off, p, q, read, sec

from layout import MENU_NOTICE, interface_edits
from lockglyph import add_padlock
from source_rows import dic, flags, fnv, kept, patterns

assert (
    hashlib.sha256(d).hexdigest().upper()
    == "C293D679C2AE4837D6844EC6C281EBE44D9F2ED8CC65E2C57A0810E1DF426895"
)

words = bytearray()
rows = []
pats = []
for a, b in sorted(dic.items()):
    assert a and len(a) < 1024 and b and len(b) < 1024 and not b"\0" in a + b
    rows.append((fnv(a), len(words), len(a), len(b), int(len(kept[a.lower()]) == 1)))
    words.extend(a + b)
for a, b in sorted(patterns.items(), key=lambda t: -len(t[0])):
    pats.append((len(words), len(words) + len(a), len(a), len(b), flags.get(a, 0)))
    words.extend(a + b)
with open("words.h", "w", encoding="utf8") as f:
    print("static const B words[]={", file=f)
    for i in range(0, len(words), 32):
        print(",".join(map(str, words[i : i + 32])) + ",", file=f)
    print("};", file=f)
    print(
        "#define BOT_LABEL_OFFSET",
        next(o + size for _, o, size, _, _ in rows if words[o : o + size] == b"bot"),
        file=f,
    )
    print("#define BOT_LABEL_LENGTH", len(dic[b"bot"]), file=f)
    for desc, tab in [("Record rows", sorted(rows)), ("Pattern patterns", pats)]:
        print("static const " + desc + "[]={", file=f)
        for row in tab:
            print("{" + ",".join(map(str, row)) + "},", file=f)
        print("};", file=f)
print(len(dic), "labels", len(patterns), "patterns", len(words), "bytes")


def run(cmd):
    subprocess.run(cmd.split(), check=True)


run(
    "gcc -std=c11 -ffreestanding -fno-builtin -fno-stack-protector -fno-ident -Wall -Werror -Os -c localize.c -o temp.o"
)
run("ld --image-base 0x140000000 -T link.ld temp.o -o temp.exe")
lib = pefile.PE("temp.exe", fast_load=True)
textsec, rdata, unwind = lib.sections
assert (
    lib.OPTIONAL_HEADER.AddressOfEntryPoint
    == textsec.VirtualAddress
    == p.OPTIONAL_HEADER.SizeOfImage
    == 0x5B0F000
)
assert lib.OPTIONAL_HEADER.DATA_DIRECTORY[5].Size == 0
buf = bytearray(d)


def put(addr, b, expect=None):
    i = off(addr)
    if expect is not None:
        assert buf[i : i + len(expect)] == expect
    buf[i : i + len(b)] = b


def four(x):
    return struct.pack("<I", x)


def align(n, a):
    return ((n + a - 1) // a) * a


def addsec(name, rva, blob, flags):
    assert rva == p.OPTIONAL_HEADER.SizeOfImage and len(buf) % 512 == 0
    cur = p.sections[-1].get_file_offset() + 40 * (
        p.FILE_HEADER.NumberOfSections - len(p.sections) + 1
    )
    assert cur + 40 <= p.OPTIONAL_HEADER.SizeOfHeaders and not any(buf[cur : cur + 40])
    vlen = len(blob)
    blob += bytes(align(vlen, 512) - vlen)
    hdr = struct.pack("<8sIIIIIIHHI", name, vlen, rva, len(blob), len(buf), 0, 0, 0, 0, flags)
    buf[cur : cur + 40] = hdr
    buf.extend(blob)
    p.FILE_HEADER.NumberOfSections += 1
    p.OPTIONAL_HEADER.SizeOfImage = align(rva + vlen, 4096)
    if flags & 32:
        p.OPTIONAL_HEADER.SizeOfCode += len(blob)
    else:
        p.OPTIONAL_HEADER.SizeOfInitializedData += len(blob)


addsec(b".zhui", textsec.VirtualAddress, textsec.get_data()[: textsec.Misc_VirtualSize], 0x60000020)
icons = add_padlock(read(0x296C485, 0xD9C))
language = rdata.get_data()[: rdata.Misc_VirtualSize]
language += bytes(align(len(language), 16) - len(language))
icon_rva = rdata.VirtualAddress + len(language)
addsec(b".zhlang", rdata.VirtualAddress, language + icons + MENU_NOTICE, 0x40000040)
put(0x151078, four(icon_rva - 0x15107C), four(0x296C485 - 0x15107C))
put(0x151084, four(len(icons)), four(0xD9C))
# The outfit menu's Draw category is the weapon animation, not the result.
# Use the existing verb in this display cell only, preserving the ID and size.
assert read(0x2CB79A3, 4) == b"draw" and read(0x2CB80DE, 4) == b"Draw"
assert read(0x2CB81E0, 32) == q(base + 0x2CB79A3) + q(4) + q(base + 0x2CB80DE) + q(4)
put(0x2CB81F0, q(base + 0x2CB79A3), q(base + 0x2CB80DE))
# The HUD and its slot highlight share 8 (address, byte length) pairs.
# Index six in the original is the empty Rust string (1,0). Its new
# pointer must be relocated by Windows just like the other seven.
seventh = 0x2CB7D50 + 6 * 16
assert read(0x1E632EB, 7) == bytes.fromhex("4c8d2d664ae500")
assert read(0x1E63B35, 7) == bytes.fromhex("488d051442e500")
assert read(0x2D41923, 9) == b"Hot bar 7"
put(seventh, q(base + 0x2D4192B) + q(1), q(1) + q(0))
reloc = sec(".reloc")
reloc_dir = p.OPTIONAL_HEADER.DATA_DIRECTORY[5]
assert reloc.VirtualAddress == reloc_dir.VirtualAddress and reloc.Misc_VirtualSize == reloc_dir.Size
assert reloc.Misc_VirtualSize + 4 <= reloc.SizeOfRawData
reloc_end = reloc.VirtualAddress + reloc_dir.Size
pos = reloc.VirtualAddress
while pos < reloc_end:
    page, size = struct.unpack("<II", read(pos, 8))
    assert 8 <= size <= reloc_end - pos and size % 4 == 0
    if page == seventh & ~4095:
        break
    pos += size
assert pos < reloc_end
entries = [v[0] for v in struct.iter_unpack("<H", read(pos + 8, size - 8))]
target = 0xA000 | (seventh & 4095)
assert entries == sorted(entries) and all(e >> 12 == 10 for e in entries)
assert target not in entries and target - 16 in entries and target + 16 in entries
new_block = struct.pack("<II", page, size + 4) + b"".join(
    struct.pack("<H", v) for v in sorted(entries + [target]) + [0]
)
old_tail = read(pos + size, reloc_end - pos - size)
put(pos, new_block + old_tail, read(pos, size) + old_tail + bytes(4))
reloc.Misc_VirtualSize += 4
reloc_dir.Size += 4
fun = sec(".pdata")
directory = p.OPTIONAL_HEADER.DATA_DIRECTORY[3]
assert fun.Misc_VirtualSize == directory.Size
eh = unwind.get_data()[: unwind.Misc_VirtualSize]
assert len(eh) % 12 == 0 and len(eh) + fun.Misc_VirtualSize <= fun.SizeOfRawData
entries = list(struct.iter_unpack("<III", eh))
assert all(
    textsec.VirtualAddress <= a < b <= textsec.VirtualAddress + textsec.Misc_VirtualSize
    and rdata.VirtualAddress <= c < rdata.VirtualAddress + rdata.Misc_VirtualSize
    for a, b, c in entries
), entries
put(
    fun.VirtualAddress + directory.Size,
    b"".join(struct.pack("<III", *e) for e in sorted(entries)),
    bytes(len(eh)),
)
directory.Size += len(eh)
fun.Misc_VirtualSize = directory.Size
# Only the copy of the last 24 bytes of the owned job changes, before paragraph splitting.
stub = (
    bytes.fromhex("48 89 c1 4c 89 f2 41 88 d8 e8")
    + four(textsec.VirtualAddress - 0x1642AD)
    + bytes.fromhex("0f1f440000")
)
put(0x16429F, stub, bytes.fromhex("f3410f6f4640f30f7f4050498b4e5048894860"))
for rva, old_bytes, new_bytes in interface_edits(icon_rva + len(icons)):
    assert len(old_bytes) == len(new_bytes)
    put(rva, new_bytes, old_bytes)
for addr, ln, past, now in [
    (0x2A85E0E, 0x2A85E40, b"tahoma.ttf", b"msyh.ttc"),
    (0x2A85E73, 0x2A85EB8, b"tahomabd.ttf", b"msyhbd.ttc"),
    (0x2A85F80, 0x2A85FA0, b"consola.ttf", b"msyh.ttc"),
]:
    put(addr, now, past)
    put(ln, q(len(now)), q(len(past)))
p.OPTIONAL_HEADER.CheckSum = 0
for obj in [p.FILE_HEADER, p.OPTIONAL_HEADER, directory, fun, reloc, reloc_dir]:
    at = obj.get_file_offset()
    buf[at : at + obj.sizeof()] = obj.__pack__()
new = pefile.PE(data=bytes(buf), fast_load=True)
assert len(new.sections) == len(p.sections) + 2
chk = ct.c_uint32()
old = ct.c_uint32()
assert ct.windll.imagehlp.CheckSumMappedFile(
    (ct.c_byte * len(buf)).from_buffer(buf), len(buf), ct.byref(old), ct.byref(chk)
)
cs = chk.value
i = new.OPTIONAL_HEADER.get_field_absolute_offset("CheckSum")
buf[i : i + 4] = four(cs)
out = Path("candidate") / "pigeon.exe"
out.parent.mkdir(exist_ok=True)
out.write_bytes(buf)
print(out, len(buf), hashlib.sha256(buf).hexdigest())
