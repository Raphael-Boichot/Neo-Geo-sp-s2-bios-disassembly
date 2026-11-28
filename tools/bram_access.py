#!/usr/bin/env python3
"""Backup RAM access table from MAME logs (BRAMLOG of tools/mame_inputs.lua, BRAMLOG_DIR of mame_coverage.sh).

Usage: bram_access.py LOGDIR [OUT.csv]   (default symbols/bram_access.csv; needs build/sp-s2.o from make)
       bram_access.py --md                 rewrite the table of docs/backup_ram.md from symbols/bram_access.csv

One row per backup RAM variable of symbols/ram.csv (its extent up to the next name, or the size known from the
code) and per unused range: the routines that wrote and read it in the runs. The RAM test (MemTestBlock), the
full clear (ClearBackupRam) and the 1M card copies (Card1MSaveWords, Card1MCopyWords) touch everything and are
left out; an access from below $C00000 is listed as "game code" (a cartridge reading a system ROM variable).
"""
import bisect
import collections
import csv
import glob
import os
import re
import subprocess
import sys

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
BULK = {'MemTestBlock', 'ClearBackupRam', 'Card1MSaveWords', 'Card1MCopyWords'}
# extents the next name does not give (size from the code)
ENDS = {'BackupRamStart': 0xD00010, 'BackupRamSignature': 0xD00020, 'CoinInputsNew': 0xD00024,
        'CoinCounts': 0xD0002C, 'CoinCounterPending': 0xD00034, 'Credits2': 0xD00036, 'CoinCounterIndex': 0xD0003A,
        'Coin2Credits': 0xD0003E, 'SlotCount': 0xD00048, 'PlayTimeSeconds': 0xD0004C, 'PlayTimeFrames': 0xD0004D,
        'EyecatchSlot': 0xD00059, 'ClockFrames': 0xD0005E, 'NeoClnSlot': 0xD00060, 'SlotNumberMode': 0xD00062,
        'LastBootDate': 0xD00105, 'LastBootMonth': 0xD00106, 'BookDayIndex': 0xD00123, 'CabinetNumber': 0xD001B2,
        'BookGameHours': 0xD0A4A0}
UNUSED = [(0xD00036, 0xD00038, '(cleared with the coin block)'), (0xD00106, 0xD00108, '(LastBootDate day, weekday)'), (0xD0003E, 0xD00042, 'unused'),
          (0xD0004D, 0xD00058, 'unused'), (0xD00059, 0xD0005A, 'unused'), (0xD00062, 0xD00104, 'unused'), (0xD00123, 0xD00124, 'unused'),
          (0xD001B2, 0xD00200, 'unused'), (0xD0A4A0, 0xD10000, 'unused')]


def inner_labels():
    """Names of symbols/rom_names.csv whose note starts "in Routine:": a loop head or exit inside a routine,
    so an access there belongs to that routine."""
    return {r['name'] for r in csv.DictReader(open(os.path.join(R, 'symbols', 'rom_names.csv')))
            if re.match(r'in [A-Z]\w+:', r['note'])}


def code_labels():
    code = set()
    for f in glob.glob(os.path.join(R, 'src', '*.s')):
        L = [l for l in open(f).read().split('\n') if l and not l.startswith('|')]
        for i, l in enumerate(L[:-1]):
            m = re.match(r'^([A-Z]\w+):$', l)
            if m and re.match(r'\t[a-z]', L[i + 1]) and not L[i + 1].startswith(('\tdc', '\t.')):
                code.add(m.group(1))
    return code - inner_labels()


MD = os.path.join(R, 'docs', 'backup_ram.md')
MD_START, MD_END = '<!-- bram_access table: tools/bram_access.py --md -->', '<!-- end of table -->'


def code_refs():
    """name -> code routines (code labels only) whose instructions name it in src/, bulk routines left out."""
    code, inner, refs, cur = code_labels(), inner_labels(), collections.defaultdict(set), None
    for f in sorted(glob.glob(os.path.join(R, 'src', '*.s'))):
        for ln in open(f):
            m = re.match(r'^([A-Z]\w+):', ln)
            if m:
                if m.group(1) not in inner:
                    cur = m.group(1) if m.group(1) in code else None
            elif cur and ln.startswith('\t') and not ln.startswith(('\tdc', '\t.')):
                for n in re.findall(r'\b([A-Z][A-Za-z0-9]+)\b', ln.split('|')[0]):
                    refs[n].add(cur)
    return refs


def md_table():
    """Markdown table of symbols/bram_access.csv with the tag of each name (symbols/ram.csv) and the
    routines that name it in the code but did not touch it in the runs."""
    refs = code_refs()
    tag = {r['name']: r['tag'] for r in csv.DictReader(open(os.path.join(R, 'symbols', 'ram.csv')))}
    out = ['| Range | Bytes | Name | Tag | Written by (runs) | Read by (runs) | Also named in the code |',
           '|---|---|---|---|---|---|---|']
    for r in csv.DictReader(open(os.path.join(R, 'symbols', 'bram_access.csv'))):
        a, e = int(r['start'], 16), int(r['end'], 16)
        rng = f'`${a:06X}`' if a == e else f'`${a:06X}-${e:06X}`'
        name = f'`{r["name"]}`' if r['name'] in tag else r['name']
        def fmt(x):
            game = 'game code' in x
            names = [f'`{n}`' for n in x.replace('game code', '').split()] + (['game code'] if game else [])
            return ', '.join(names) or '-'
        other = ' '.join(sorted(refs.get(r['name'], set()) - BULK - set((r['writers'] + ' ' + r['readers']).split())))
        out.append(f'| {rng} | {e - a + 1} | {name} | {tag.get(r["name"], "C")} | {fmt(r["writers"])} | '
                   f'{fmt(r["readers"])} | {fmt(other)} |')
    return '\n'.join(out)


def write_md():
    s = open(MD).read()
    i, j = s.index(MD_START) + len(MD_START), s.index(MD_END)
    open(MD, 'w').write(s[:i] + '\n' + md_table() + '\n' + s[j:])
    print(f'table of {MD} rewritten')


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    if sys.argv[1] == '--md':
        return write_md()
    code = code_labels()
    syms = []
    nm = subprocess.run(['m68k-linux-gnu-nm', os.path.join(R, 'build', 'sp-s2.o')], capture_output=True, text=True)
    for ln in nm.stdout.split('\n'):
        p = ln.split()
        if len(p) == 3 and p[2] in code:
            syms.append((int(p[0], 16) + 0xC00000, p[2]))
    syms.sort()
    sa = [a for a, _ in syms]

    def routine(pc):
        if pc < 0xC00000:
            return 'game code'
        i = bisect.bisect_right(sa, pc) - 1
        return syms[i][1] if i >= 0 else f'{pc:06X}'
    acc = collections.defaultdict(lambda: {'r': set(), 'w': set()})
    for f in glob.glob(os.path.join(sys.argv[1], '*.csv')):
        for ln in open(f):
            a, k, pc, _ = ln.strip().split(',')
            acc[int(a, 16)][k].add(routine(int(pc, 16)))
    names = sorted((int(r['addr'], 16), r['name']) for r in csv.DictReader(open(os.path.join(R, 'symbols', 'ram.csv')))
                   if 0xD00000 <= int(r['addr'], 16) < 0xD10000 and r['name'] != 'BramA4Base')
    rows = []
    for i, (a, n) in enumerate(names):
        e = ENDS.get(n, names[i + 1][0] if i + 1 < len(names) else 0xD10000)
        w, r = set(), set()
        for x in range(a, e):
            w |= acc[x]['w'] - BULK
            r |= acc[x]['r'] - BULK
        rows.append((a, e, n, w, r))
    for a, e, n in UNUSED:
        w, r = set(), set()
        for x in range(a, e):
            w |= acc[x]['w'] - BULK
            r |= acc[x]['r'] - BULK
        rows.append((a, e, n, w, r))
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(R, 'symbols', 'bram_access.csv')
    with open(out, 'w', newline='') as f:
        wr = csv.writer(f, lineterminator='\n')
        wr.writerow(['start', 'end', 'name', 'writers', 'readers'])
        for a, e, n, w, r in sorted(rows):
            wr.writerow([f'{a:06X}', f'{e - 1:06X}', n, ' '.join(sorted(w)), ' '.join(sorted(r))])
    print(f'{len(rows)} rows, {len(glob.glob(os.path.join(sys.argv[1], "*.csv")))} logs -> {out}')


if __name__ == '__main__':
    main()
