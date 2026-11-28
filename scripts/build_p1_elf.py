#!/usr/bin/env python3
"""Build a minimal static FreeBSD/Orbis x86-64 ELF (OSABI=9) for PID 1 test.

The program prints an ASCII PlayStation logo followed by
"ORBIS PID 1 ALIVE!" to debugcon (I/O port 0x402), then spins forever.
I/O uses `out` because the test enters ring 3 with IOPL=3
(RFLAGS 0x3002); no syscall/MSR setup is required.
"""
import os, struct
from keystone import Ks, KS_ARCH_X86, KS_MODE_64

BASE = 0x70000000
ENTRY = 0x70001000

LOGO_LINES = [
    "@@@@                  ",
    "             @@@@@@@@@@            ",
    "             @@@@@@ @@@@@@         ",
    "             @@@@@@  @@@@@@        ",
    "             @@@@@@  @@@@@@        ",
    "             @@@@@@  @@@@@@        ",
    "             @@@@@@  @@@@@@        ",
    "             @@@@@@  @@@@@         ",
    "        @@@@ @@@@@@                ",
    "   @@@@@@@@@ @@@@@@ @@@@@@@@@@@@@@ ",
    "@@@@@@@      @@@@@@ @@      @@@@@@@",
    " @@@@@@@@@@@ @@@@@@   @@@@@@@@@@   ",
    "             @@@@@@ @@@@@@@     @  ",
    "                @@@ @          @@@ ",
]
MSG = ("\n".join(LOGO_LINES) + "\n\nORBIS PID 1 ALIVE!\n").encode('ascii')

ASM = f"""
    mov dx, 0x402
    lea rsi, [rip + msg]
    mov ecx, {len(MSG)}
    cld
print_loop:
    lodsb
    out dx, al
    loop print_loop
hang:
    jmp hang
msg:
    .byte {','.join(str(b) for b in MSG)}, 0
"""

ks = Ks(KS_ARCH_X86, KS_MODE_64)
enc, _ = ks.asm(ASM, ENTRY)
code = bytes(enc)

# ELF64 header + one RWX PT_LOAD; code at file offset 0x1000 => VA 0x401000
code_off = 0x1000
ident = b'\x7fELF' + bytes([2, 1, 1, 9, 0]) + b'\x00' * 7
ehdr = struct.pack('<16sHHIQQQIHHHHHH', ident, 2, 62, 1, ENTRY, 0x40, 0, 0,
                   0x40, 0x38, 1, 0, 0, 0)
phdr = struct.pack('<IIQQQQQQ', 1, 7, 0, BASE, BASE, code_off + len(code),
                   code_off + len(code), 0x1000)
out = bytearray(ehdr + phdr)
out += b'\x00' * (code_off - len(out))
out += code
os.makedirs('userland', exist_ok=True)
path = 'userland/pid1.elf'
open(path, 'wb').write(out)
print(f'built {path}: {len(out)} bytes, entry=0x{ENTRY:x}, osabi=9, msg={MSG!r}')
