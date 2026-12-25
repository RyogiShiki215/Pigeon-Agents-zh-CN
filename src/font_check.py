"""Exercise the Tab scoreboard and HUD at multiple scales without launching the game."""

import struct
from itertools import product
from pathlib import Path

import pefile
from base import base, q
from layout import f32, hud_font_edit, ping_font_edit
from unicorn import UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_64, Uc
from unicorn.x86_const import (
    UC_X86_REG_R8,
    UC_X86_REG_R12,
    UC_X86_REG_R14,
    UC_X86_REG_RBX,
    UC_X86_REG_RCX,
    UC_X86_REG_RDX,
    UC_X86_REG_RIP,
    UC_X86_REG_RSI,
    UC_X86_REG_RSP,
    UC_X86_REG_XMM2,
    UC_X86_REG_XMM3,
    UC_X86_REG_XMM6,
    UC_X86_REG_XMM15,
)

exe = pefile.PE(str(Path("candidate") / "pigeon.exe"), fast_load=True)
S = 0x100000


def checksetup(record):
    addr, _, code = record()
    machine = Uc(UC_ARCH_X86, UC_MODE_64)
    machine.mem_map(S - 0x1000, 0xA000)
    machine.mem_map(base + 0x1000, 0x2D60000)
    machine.mem_write(addr + base, exe.get_data(addr, len(code)))
    for value in (0x29FB4B4, 0x2884774):
        machine.mem_write(base + value, exe.get_data(value, 4))
    # Run the embedded UI family's lookup routine with a ready test registry.
    machine.mem_map(base + 0x5A21000, 0x7000)
    for rva, n in [(0xB4A0A0, 0x270), (0x2CF2EC8, 48), (0x2A86E10, 16)]:
        machine.mem_write(base + rva, exe.get_data(rva, n))
    machine.mem_write(base + 0x5A27220, struct.pack("<I", 63))
    for i in range(6):
        machine.mem_write(base + 0x5A21DA0 + i * 24, q(2) + q(S + 0x5000 + i * 0x100) + q(6))
        machine.mem_write(S + 0x5000 + i * 0x100, q(1) + q(1))
    machine.reg_write(UC_X86_REG_RSP, S)
    machine.reg_write(UC_X86_REG_R12, S + 0x2000)
    return machine, addr + base, addr + base + len(code)


def readint(addr, n=8):
    return int.from_bytes(cpu.mem_read(addr, n), "little")


def fv(v):
    return struct.unpack("<f", int(v & 0xFFFFFFFF).to_bytes(4, "little"))[0]


def ff(f):
    return int.from_bytes(f32(f), "little")


def choose_ui(vm, pc, sz, data):
    # Confirm the lookup uses the same family slice as the game header.
    assert vm.reg_read(UC_X86_REG_RCX) == dest
    assert vm.reg_read(UC_X86_REG_RDX) == base + 0x2CF2ED8
    assert vm.reg_read(UC_X86_REG_R8) == 2
    assert vm.reg_read(UC_X86_REG_RSP) == S - 8


def hook():
    cpu.hook_add(UC_HOOK_CODE, choose_ui, begin=base + 0xB4A0A0, end=base + 0xB4A0A0)


cpu, begin, end = checksetup(ping_font_edit)
dest = S + 0x50
hook()
samples = 0
for text, col, scale in product(
    [b"host", b"bot", b"-", b"0", b"58", b"245", b"1000", b"65535"],
    [None, 0xFF223344],
    [0.5, 0.75, 1, 1.5, 2],
):
    cpu.reg_write(UC_X86_REG_RBX, S + 0xA0)
    cpu.reg_write(UC_X86_REG_R14, dest)
    cpu.reg_write(UC_X86_REG_XMM6, ff(scale))
    cpu.mem_write(S + 0x240, q(S + 0x3000))
    cpu.mem_write(S + 0x301C, f32(14))
    cpu.mem_write(S + 0x2004, f32(390))
    cpu.mem_write(S + 0x4000, text)
    src = q(len(text)) + q(S + 0x4000) + q(len(text))
    cpu.mem_write(dest, src + struct.pack("<II", int(col is not None), col or 0))
    cpu.emu_start(begin, end, count=450)
    assert cpu.reg_read(UC_X86_REG_RIP) == end
    assert readint(dest) == 2 and readint(dest + 16) == 6 and readint(dest + 8) == S + 0x5000
    assert readint(S + 0x5000) == samples + 2
    assert readint(S + 0x38, 4) == (col or 0xFFB69A8A)
    assert bytes(cpu.mem_read(S + 0xA0, 24)) == src
    assert bytes(cpu.mem_read(S + 0x4000, len(text))) == text
    assert fv(cpu.reg_read(UC_X86_REG_XMM2)) == 390
    assert fv(readint(dest + 24, 4)) == max(8, 14 * scale)
    samples += 1
print(samples, "Tab latency cell tests passed")
cpu, begin, end = checksetup(hud_font_edit)
dest = S + 0x1C0
hook()
for replay, scale in product((0, 1), [0.5, 0.75, 1, 1.5, 2]):
    cpu.reg_write(UC_X86_REG_RSI, dest)
    cpu.reg_write(UC_X86_REG_XMM6, ff(26))
    cpu.reg_write(UC_X86_REG_XMM15, ff(scale))
    cpu.mem_write(S + 0x320, f32(40))
    cpu.mem_write(S + 0x2258, q(5 if replay else (1 << 64) - 1))
    src = q(25) + q(S + 0x4000) + q(20)
    cpu.mem_write(dest, src + struct.pack("<I", 0xFF998877))
    cpu.emu_start(begin, end, count=450)
    assert cpu.reg_read(UC_X86_REG_RIP) == end
    assert readint(dest) == 2 and readint(S + 0x38, 4) == 0xFF998877
    assert readint(S + 0x28) == S + 0x90 and readint(S + 0x30) == dest
    assert bytes(cpu.mem_read(S + 0x90, 24)) == src
    assert fv(cpu.reg_read(UC_X86_REG_XMM3)) == 66 + replay * 2 * max(8, 13 * scale)
print("HUD font and replay spacing verified at five scales")


def verify_home_label():
    # Check the two passes against the saved frame state. The live screen
    # deliberately differs, as it can change between measurement and drawing.
    from layout import MENU_LABELS, MENU_NOTICE
    from unicorn.x86_const import UC_X86_REG_RDI, UC_X86_REG_R15

    notice = 0x15107C + exe.get_dword_at_rva(0x151078) + exe.get_dword_at_rva(0x151084)
    assert exe.get_data(notice, len(MENU_NOTICE)) == MENU_NOTICE
    assert not any(c in MENU_NOTICE for c in (b"\n", b"\r", b"\0"))
    samples = 0
    for addr, empty, short, plain, dest in MENU_LABELS:
        vm = Uc(UC_ARCH_X86, UC_MODE_64)
        vm.mem_map(S, 0x10000)
        vm.mem_map(base + (addr & ~4095), 0x1000)
        vm.mem_write(base + addr, exe.get_data(addr, 147))
        origin = S + 0x2000
        fields = origin + 0x87A0
        no_details = 0x1ED58C6 if dest == 0x930 else 0x1EDC615
        for screen, details, has_label, has_build, panel in product(
            range(11), (0, 1), (0, 1), (0, 1), range(4)
        ):
            vm.reg_write(UC_X86_REG_RSP, S)
            vm.reg_write(UC_X86_REG_RDI, origin)
            vm.mem_write(S + 0xA8, q(screen))
            vm.mem_write(S + 0xC30, q(details))
            vm.mem_write(origin + 0x8998, q(1 if screen == 0 else 0))
            vm.mem_write(origin + 0x8981, bytes([panel & 1]))
            vm.mem_write(origin + 0x8989, bytes([panel >> 1]))
            first = q(S + 0x1000) + q(19 * has_label)
            second = q(S + 0x1100) + q(5)
            third = q(S + 0x1200) + q(4 * has_build)
            raw = first + q(5) + second + q(4) + third
            vm.mem_write(fields, raw)
            vm.mem_write(S + 0x1E0, b"\xcc" * 64)
            end = addr + 147
            if not has_label:
                end = empty
            elif not screen and not panel:
                end = plain + 7
            else:
                if not details:
                    end = no_details
                elif not has_build:
                    end = short
            vm.emu_start(base + addr, base + end, count=60)
            assert vm.reg_read(UC_X86_REG_RIP) == base + end
            assert bytes(vm.mem_read(fields, len(raw))) == raw
            if end == plain + 7:
                ptr, size = ((UC_X86_REG_R15, UC_X86_REG_R14) if dest == 0x930
                             else (UC_X86_REG_RSI, UC_X86_REG_RBX))
                assert vm.reg_read(ptr) == base + notice
                assert vm.reg_read(size) == len(MENU_NOTICE)
            if end == addr + 147:
                assert vm.reg_read(UC_X86_REG_RCX) == S + dest
                assert vm.reg_read(UC_X86_REG_RDX) == S + 0x1E0
                expected = q(0) + q(3) + first + second + third
                assert bytes(vm.mem_read(S + 0x1E0, 64)) == expected
            samples += 1
    print(samples, "menu label cases passed, including return to home and other screens")


verify_home_label()
