#!/usr/bin/env python3
"""Count references to the BIOS calls in Neo Geo game program ROMs.

Usage: scan_bios_calls.py <game.zip or P ROM file> ...

Looks for the 32-bit address of every BIOS call slot ($C00402-$C004DA) in every
program ROM of the set (P1 (`.p1` or `.ep1`), and P2 (`.p2` or `.sp2`) when there is one: the bank switched in at $200000; MAME order,
byte-swapped back; clone folders of the zip are left out) and prints the count and the first offsets, plus the game's NGH number and level 2 (HBL) interrupt vector (header at $100 of the
program, or at $100000 in the file for a 2 MB P1 that MAME loads second half first). A reference is
usually `jsr`/`jmp` to the slot; 0 references means the game never calls it.
"""
import io
import os
import struct
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import symbols as S  # noqa: E402


def proms(path):
    """[(name, data)]: the set's P1 (first in name order), then its P2 if any."""
    if path.lower().endswith('.zip'):
        with zipfile.ZipFile(path) as z:
            top = [n for n in z.namelist() if '/' not in n]
            out = []
            for ext in (('.p1', '.ep1'), ('.p2', '.sp2')):   # pbobblen: d96-07.ep1; aof3: 096-p2.sp2
                names = sorted(n for n in top if n.lower().endswith(ext))
                if not names and ext[0] == '.p1':   # zintrckb: zin-p1.bin
                    names = sorted(n for n in top if 'p1' in n.lower())
                if names:
                    out.append((names[0], z.read(names[0])))
            return out
    return [(os.path.basename(path), open(path, 'rb').read())]


def main():
    slots = sorted((a, n) for a, n in S.ROM_NAMES.items() if 0xC00402 <= a <= 0xC004DA)
    for path in sys.argv[1:]:
        roms = [(n, bytes(d[i ^ 1] for i in range(len(d)))) for n, d in proms(path)]
        name, rom = roms[0]
        # a 2 MB P1 (KOF '94) is loaded by MAME second half first: its header is at $100000 in the file
        hdr = 0 if rom[0x100:0x107] == b'NEO-GEO' else 0x100000
        assert rom[hdr + 0x100:hdr + 0x107] == b'NEO-GEO', 'no NEO-GEO header'
        hbl = struct.unpack('>I', rom[hdr + 0x68:hdr + 0x6C])[0]
        ngh = rom[hdr + 0x108] << 8 | rom[hdr + 0x109]
        print(f'{os.path.basename(path)} ({", ".join(n for n, _ in roms)}): NGH {ngh:03X}, '
              f'level 2 (HBL) vector ${hbl:08X}')
        for a, n in slots:
            b, counts, first = a.to_bytes(4, 'big'), [], []
            for k, (_, data) in enumerate(roms):
                offs, i = [], -1
                while True:
                    i = data.find(b, i + 1)
                    if i < 0:
                        break
                    offs.append(i - 2)
                counts.append(len(offs))
                first += [('' if k == 0 else 'p2:') + f'{o:06X}' for o in offs[:5]]
            extra = f' (P2 {counts[1]})' if len(counts) > 1 else ''
            print(f'  {n:18s} ${a:06X}: {counts[0]:3d}{extra}  ' + ' '.join(first[:5]))

if __name__ == '__main__':
    main()
