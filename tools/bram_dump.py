#!/usr/bin/env python3
"""Decode an SP-S2 backup RAM image ($D00000-$D0FFFF, 64 KB) with the map of README (Backup RAM map).

Usage: bram_dump.py SAVERAM [--raw] [--all]
  SAVERAM  MAME's nvram/<system>/saveram (16-bit words stored little-endian, swapped here), or a
           big-endian dump with --raw
  --all    also print the empty records and the unused area check
"""
import struct
import sys

BASE = 0xD00000


def load(path, raw):
    d = open(path, 'rb').read()
    if len(d) != 0x10000:
        sys.exit(f'{path}: {len(d)} bytes, expected 65536')
    if not raw:
        d = bytes(b for i in range(0, len(d), 2) for b in (d[i + 1], d[i]))
    return d


class Bram:
    def __init__(self, d):
        self.d = d

    def b(self, a):
        return self.d[a - BASE]

    def w(self, a):
        return struct.unpack('>H', self.d[a - BASE:a - BASE + 2])[0]

    def l(self, a):
        return struct.unpack('>I', self.d[a - BASE:a - BASE + 4])[0]

    def raw(self, a, n):
        return self.d[a - BASE:a - BASE + n]


def bcd(v):
    return f'{v:02X}'


def date_str(r, a):
    y, m, d, wd = r.raw(a, 4)
    if y == m == d == 0:
        return '----------'
    cent = '19' if y >= 0x90 else '20'
    return f'{cent}{y:02X}-{m:02X}-{d:02X} wd{wd}'


def record(r, a, coin=False):
    """16-byte book keeping record: date, then three longs (COIN1/COIN2/SERVICE or PLAY/CONT./time)."""
    c = [r.l(a + 4), r.l(a + 8), r.l(a + 12)]
    if coin:
        return f'{date_str(r, a)}  COIN1 {c[0]}  COIN2 {c[1]}  SERVICE {c[2]}', any(c)
    return f'{date_str(r, a)}  PLAY {c[0]}  CONT. {c[1]}  time {c[2]} s', any(c)


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    r = Bram(load(sys.argv[1], '--raw' in sys.argv))
    show_all = '--all' in sys.argv
    sig = r.raw(0xD00010, 16)
    print(f'signature   {sig!r}  ' + ('ok' if sig.startswith(b'BACKUP RAM OK !') else 'NOT VALID: the next power-on clears it'))
    print(f'credits     {bcd(r.b(0xD00034))} (Credits2 {bcd(r.b(0xD00035))}), coins toward a credit '
          f'{r.b(0xD00024)} / {r.b(0xD00025)}, counter pulses pending {r.b(0xD0002C)} / {r.b(0xD0002D)}')
    print(f'coin rates  COIN1 {r.b(0xD0003A)} coin(s) = {r.b(0xD0003B)} credit(s), '
          f'COIN2 {r.b(0xD0003C)} = {r.b(0xD0003D)}')
    print(f'cabinet     GAME SELECT {"FREE" if r.b(0xD00042) else "ONLY WHEN CREDITED"}, START COMPULSION '
          f'{"WITHOUT" if r.b(0xD00043) else bcd(r.b(0xD00044)) + " s"}, DEMO SOUND '
          f'{"WITHOUT" if r.b(0xD00046) else "WITH"}, slots {r.b(0xD00047)}')
    print(f'play time   {r.l(0xD00048)} s (frames {r.b(0xD0004C)}); clock {r.b(0xD0005A) // 4:02d}:'
          f'{r.b(0xD0005B):02d}:{r.b(0xD0005C):02d}')
    print(f'slots       eyecatcher slot {r.b(0xD00058):02X}, NEO-CLN slot {r.b(0xD0005E):02X}, slot-number mode '
          f'{r.b(0xD00060):02X}, current slot {r.b(0xD00108)}, book slot {r.b(0xD00109)}')
    print(f'last boot   {r.b(0xD00104):02X}/{r.b(0xD00105):02X} (year/month BCD), day index {r.b(0xD00122)}')
    cn = r.l(0xD001AC)
    print(f'1M card     code number {cn:08X}' + (' (none)' if cn == 0xF0F0F0F0 else '')
          + f', cabinet number {r.w(0xD001B0):04X}' + (' (none)' if r.w(0xD001B0) == 0xFFFF else ''))
    print('slot table  slot: NGH  index  date')
    for s in range(8):
        ngh, idx = r.w(0xD00124 + 4 * s), r.w(0xD00126 + 4 * s)
        if ngh or show_all:
            print(f'            {s}: {ngh:04X}  {idx:04X}  {date_str(r, 0xD00144 + 4 * s)}')
    for s in range(8):
        a = 0xD00164 + 8 * s
        if r.w(a) or show_all:
            print(f'removed     {s}: NGH {r.w(a):04X} index {r.w(a + 2):04X} {date_str(r, a + 4)}')
    used = sorted({r.w(0xD00126 + 4 * s) & 0xFF for s in range(8) if r.w(0xD00124 + 4 * s)})
    for g in range(8):
        name = r.raw(0xD002A0 + 16 * g, 16)
        if g not in used and not show_all and not name.strip(b'\0 '):
            continue
        print(f'game {g}      {name.decode("latin-1").rstrip()!r}, days in a slot {r.l(0xD00200 + 4 * g)}, '
              f'day index {r.b(0xD0011A + g)}')
        print(f'            soft DIPs {r.raw(0xD00220 + 16 * g, 16).hex(" ")}')
        txt, _ = record(r, 0xD09B20 + 16 * g)
        print(f'            total   {txt}')
        for m in range(12):
            txt, nz = record(r, 0xD09520 + 0xC0 * g + 16 * m)
            if nz or show_all:
                print(f'            month {m + 1:2d} {txt}')
        for d in range(36):
            txt, nz = record(r, 0xD08320 + 0x240 * g + 16 * d)
            if nz or show_all:
                print(f'            day {d:2d}  {txt}')
        hours = [r.l(0xD0A1A0 + 0x60 * g + 4 * h) for h in range(24)]
        if any(hours) or show_all:
            print('            starts by hour ' + ' '.join(f'{h}:{v}' for h, v in enumerate(hours) if v or show_all))
        back = r.raw(0xD00320 + 0x1000 * g, 0x1000)
        print(f'            game backup copy: {sum(1 for x in back if x)} non-zero bytes of 4096')
    for title, a, n, coin in (('CABINET/COIN day', 0xD09BA0, 36, True), ('CABINET/PLAY day', 0xD09DE0, 36, False),
                              ('CABINET/COIN month', 0xD0A020, 12, True), ('CABINET/PLAY month', 0xD0A0E0, 12, False)):
        for i in range(n):
            txt, nz = record(r, a + 16 * i, coin)
            if nz or show_all:
                print(f'{title} {i + (1 if n == 12 else 0):2d}  {txt}')
    free = r.raw(0xD0A4A0, 0x10000 - 0xA4A0)
    nz = sum(1 for x in free if x)
    print(f'$D0A4A0-$D0FFFF (no use found): {nz} non-zero bytes')


if __name__ == '__main__':
    main()
