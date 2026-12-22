#!/usr/bin/env python3
"""Assemble a modified BIOS (`make custom SRC=mysrc`), making far calls long where needed.

Usage: custom_build.py <source folder> <output folder>
       custom_build.py --check <source folder>          only report the lines that do not reach

Works on a copy, <output folder>/src; the source folder is never changed. Code inserted in the middle
of the main code can push a routine out of reach of a short form (32 KB for `(Label,pc)`, `bsr.w` and
`bra.w`, 128 bytes for the `.b` branches). GNU as 2.42 reports that for a target that is too far back, but
for one too far ahead it wraps the 16-bit distance and says nothing. So this tool has the assembler
measure every such line (`distances`), and replaces the ones that do not reach in the copy, until all do:

  (Label,pc)     -> (Label).l            jsr, jmp, lea, pea, move ...
  bsr Label      -> jsr (Label).l
  bra.b / Bcc.b  -> bra.w / Bcc.w
  bra.w Label    -> jmp (Label).l
  Bcc.w Label    -> the opposite branch over a jmp (Label).l

The rewritten lines are printed. What has no longer form (a table read with `(Table,pc,d0.w)`, a dbra,
a full area) stops the build with an explanation. Then: 128 KB size, BIOS call slots and ROM tables at the
fixed addresses games use, MAME byte order and boot checksum (tools/romtool.py). Result: <output folder>/sp-s2.sp1.
"""
import os
import re
import shutil
import subprocess
import struct
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import symbols as S  # noqa: E402

BASE = 0xC00000
AS = ['m68k-linux-gnu-as', '-m68000', '--register-prefix-optional']
LD = ['m68k-linux-gnu-ld', '-Ttext=0xC00000', '-e', '0xC00402', '--oformat', 'binary']
OPPOSITE = {}
for pair in ('eq ne', 'cs cc', 'lo hs', 'mi pl', 'vs vc', 'hi ls', 'gt le', 'lt ge'):
    x, y = pair.split()
    OPPOSITE[x], OPPOSITE[y] = y, x
LINE = re.compile(r'^((?:[A-Za-z_.$][\w.$]*:)?\s*)([a-z]+)(\.[bswl])?\s+(.*?)(\s*\|.*)?$')
PC = re.compile(r'\(([^(),]+),pc\)', re.I)
PC_INDEXED = re.compile(r'\(([^(),]+),pc,[ad][0-7]', re.I)


def lengthen(line, serial):
    """The line in its next longer form (a list of lines), or None when it has none."""
    m = LINE.match(line)
    if not m:
        return None
    head, op, size, args, note = m.group(1), m.group(2), m.group(3) or '', m.group(4), m.group(5) or ''
    if PC.search(args):
        return [f'{head}{op}{size}\t{PC.sub(r"(" + chr(92) + r"1).l", args)}{note}']
    if op == 'bsr':
        return [f'{head}jsr\t({args}).l{note}']
    if op != 'bra' and op[1:] not in OPPOSITE or op[0] != 'b':
        return None
    if size in ('.b', '.s'):
        return [f'{head}{op}.w\t{args}{note}']
    if op == 'bra':
        return [f'{head}jmp\t({args}).l{note}']
    return [f'{head}b{OPPOSITE[op[1:]]}.b\t.Lnear{serial}{note}', f'\tjmp\t({args}).l', f'.Lnear{serial}:']


def assemble(src, obj, listing):
    r = subprocess.run(AS + ['-I', src, f'-al={listing}', '-o', obj, os.path.join(src, 'sp-s2.s')],
                       capture_output=True, text=True)
    return r.returncode, r.stderr


def reach(line):
    """(target expression, lowest, highest distance) of a line with a pc-relative operand, or None.
    The distance runs from the word after the opcode. A second word in between (movem, btst #n) moves
    that base by 2, so the 16-bit limit is taken 2 bytes short."""
    m = LINE.match(line)
    if not m:
        return None
    op, size, args = m.group(2), m.group(3) or '', m.group(4)
    if PC_INDEXED.search(args):
        return PC_INDEXED.search(args).group(1), -126, 127
    if PC.search(args):
        return PC.search(args).group(1), -32766, 32767
    if op.startswith('db') and ',' in args:
        return args.rsplit(',', 1)[1], -32768, 32767
    if op in ('bra', 'bsr') or op[0] == 'b' and op[1:] in OPPOSITE:
        if size in ('.b', '.s'):
            return args, -128, 127
        if size == '.w':
            return args, -32768, 32767
    return None


def distances(src):
    """[(file, line number)] of the lines whose target is out of reach. A scratch copy of the source gets a
    label on each pc-relative line and the distance to its target in a section of its own, so that the
    assembler works out every expression itself; the code stays the same."""
    where, far = [], []
    with tempfile.TemporaryDirectory() as tmp:
        for name in sorted(os.listdir(src)):
            path = os.path.join(src, name)
            if not name.endswith('.s'):
                if os.path.isfile(path):
                    shutil.copy(path, tmp)
                continue
            out = []
            for n, line in enumerate(open(path).read().split('\n'), 1):
                r = reach(line)
                if r:
                    k = len(where)
                    where.append((path, n, r[1], r[2]))
                    out += [f'\t.pushsection .reach,"",@progbits\n\t.long\t{k},{r[0]}-ReachFrom{k}\n\t.popsection',
                            f'ReachFrom{k}:']
                out.append(line)
            open(os.path.join(tmp, name), 'w').write('\n'.join(out))
        obj, table = os.path.join(tmp, 'x.o'), os.path.join(tmp, 'x.reach')
        rc, err = assemble(tmp, obj, os.path.join(tmp, 'x.lst'))
        if rc:
            sys.exit('measuring the distances failed:\n' + err[:2000])
        subprocess.run(['m68k-linux-gnu-objcopy', '-O', 'binary', '-j', '.reach', '--set-section-flags',
                        '.reach=alloc', obj, table], check=True)
        data = open(table, 'rb').read() if where else b''
    for k, d in struct.iter_unpack('>Ii', data):         # in the order of the .include lines
        path, n, low, high = where[k]
        if not low <= d - 2 <= high:
            far.append((path, n))
    return far


def build(source, out):
    if os.path.realpath(out) == os.path.realpath(source) or \
            os.path.realpath(source).startswith(os.path.realpath(out) + os.sep):
        sys.exit('the output folder must not hold the source folder')
    copy = os.path.join(out, 'src')
    shutil.rmtree(copy, ignore_errors=True)
    shutil.copytree(source, copy)
    obj, binf, rom, lst = (os.path.join(out, 'sp-s2.' + e) for e in ('o', 'bin', 'sp1', 'lst'))
    for p in (obj, binf, rom, lst):
        if os.path.exists(p):
            os.remove(p)
    serial, changed = 0, 0
    while True:
        rc, err = assemble(copy, obj, lst)
        far, stop = {}, []
        if rc == 0:
            for path, n in distances(copy):
                far.setdefault(path, set()).add(n)
            if not far:
                break
        for text in err.splitlines():
            m = re.match(r'(.*?):(\d+): (?:Error|Fatal error): (.*)', text)
            if not m:
                continue
            path, n, msg = m.group(1), int(m.group(2)), m.group(3)
            if re.search(r'out of range|too large for field', msg):
                far.setdefault(path, set()).add(n)
            elif 'backwards' in msg:
                stop.append(f'{path}:{n}: the code before this .org no longer fits: the free space there is used up')
            else:
                stop.append(f'{path}:{n}: {msg}')
        for path, numbers in far.items():
            lines = open(path).read().split('\n')
            for n in sorted(numbers, reverse=True):
                new = lengthen(lines[n - 1], serial)
                if new is None:
                    stop.append(f'{path}:{n}: out of reach, and this form has no longer one: '
                                f'{lines[n - 1].split("|")[0].strip()!r}. Insert the code elsewhere '
                                f'(HOWTO.md, "Tables next to their code").')
                    continue
                print(f'{os.path.relpath(path, copy)}:{n}: {lines[n - 1].split("|")[0].strip()} -> '
                      + ' / '.join(x.split('|')[0].strip() for x in new))
                lines[n - 1:n] = new
                serial += 1
                changed += 1
            open(path, 'w').write('\n'.join(lines))
        if stop or not far:
            sys.exit('\n'.join(stop) or err)
    if changed:
        print(f'{changed} line(s) made long in {copy}; {source} is unchanged')
    subprocess.run(LD + ['-o', binf, obj], check=True)
    # what games reach at a fixed address: the BIOS call slots and the scale and sine tables
    fixed = {a: n for a, n in S.ROM_NAMES.items() if 0xC00402 <= a <= 0xC004DA
             or n in ('ScaleTableA', 'ScaleTableB', 'AbsSineTable')}
    where = {n: int(a, 16) + BASE for a, _, n in
             (x.split() for x in subprocess.run(['m68k-linux-gnu-nm', obj], check=True, capture_output=True,
                                                text=True).stdout.splitlines() if len(x.split()) == 3)}
    moved = [f'{n} is at ${where[n]:06X}, games use it at ${a:06X}' if n in where else f'{n} (${a:06X}) has no label'
             for a, n in sorted(fixed.items()) if where.get(n) != a]
    if moved:
        sys.exit('moved, but games use a fixed address:\n' + '\n'.join(moved))
    tool = [sys.executable, os.path.join(HERE, 'romtool.py')]
    subprocess.run(tool + ['swap', binf, rom], check=True)
    subprocess.run(tool + ['checksum', rom, '--fix'], check=True)


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    if sys.argv[1] == '--check':
        with tempfile.TemporaryDirectory() as folder:
            status, errors = assemble(sys.argv[2], os.path.join(folder, 'x.o'), os.path.join(folder, 'x.lst'))
        if status:
            sys.exit(errors)
        out_of_reach = distances(sys.argv[2])
        for file, number in out_of_reach:
            print(f'{file}:{number}: the target is out of reach (make custom makes such calls long)')
        sys.exit(1 if out_of_reach else 0)
    build(sys.argv[1], sys.argv[2])
