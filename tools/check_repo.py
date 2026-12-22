#!/usr/bin/env python3
"""Consistency check of the whole repository. Run from the repository root: python3 tools/check_repo.py

1. symbol files: parse, unique names and addresses, valid tags, scoped ranges
2. doubts.csv: every row names an existing I or ? entry, every I entry has a row
3. sources: every label of symbols/rom_names.csv is in src/, every sm1 name in sm1/src/sm1.asm; every
   register and header name in src/neogeo.inc at its address; every row of symbols/comments.csv on its line;
   symbols/bram_access.csv covers the backup RAM in order with known names and routines
4. documents: relative links, images and #anchors exist; one definition of the C tag; `Name` (`$addr`) pairs agree with the symbol files;
   backticked CamelCase names exist in a symbol file, and so does every BIOS call, register and system
   variable name (CREDIT_CHECK, REG_SOUND, BIOS_USER_MODE), also in the notes of the symbol files; the access table of docs/backup_ram.md matches
   symbols/bram_access.csv
5. counts stated in README.md, ROADMAP.md and docs/ against the symbol files, src/ram.inc, the
   scenario lists and coverage/ (with roms/sp-s2.sp1: the coverage totals and the module table too); regions.csv tags against rom_names.csv; stale module descriptions
6. game survey: every log of survey/logs/ agrees with the tables of docs/games.md (tools/survey.py)
7. tools (and the boot checksum tool rejects a bad byte at $80 or $81): every Python file compiles, every shell script parses; the tracer finds no overlapping
   instructions and no speculative entry outside the known list (when roms/sp-s2.sp1 is present)

Prints one line per problem and a summary; exit code 1 when a problem was found.
The rebuild itself is `make verify`, which ends with this check.
"""
import csv
import glob
import os
import py_compile
import re
import subprocess
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
os.chdir(ROOT)
problems = []


def bad(msg):
    problems.append(msg)
    print('  ' + msg)


def rows(path):
    return list(csv.DictReader(open(path, newline='')))


print('1. symbol files')
rom = rows('symbols/rom_names.csv')
ram = rows('symbols/ram.csv')
scoped = rows('symbols/ram_scoped.csv')
hdr = rows('symbols/cart_header.csv')
sm1 = rows('sm1/names.csv')
regs, aliases = rows('symbols/registers.csv'), rows('symbols/register_aliases.csv')
TAGS = {'C', 'I', 'W', '?'}
for name, data in (('rom_names', rom), ('ram', ram), ('cart_header', hdr), ('sm1/names', sm1)):
    seen_n, seen_a = {}, {}
    for r in data:
        if r['tag'] not in TAGS:
            bad(f'{name}: {r["addr"]} {r["name"]}: tag {r["tag"]!r}')
        if r['name'] in seen_n:
            bad(f'{name}: name {r["name"]} twice ({seen_n[r["name"]]}, {r["addr"]})')
        if r['addr'] in seen_a:
            bad(f'{name}: address {r["addr"]} twice ({seen_a[r["addr"]]}, {r["name"]})')
        seen_n[r['name']] = r['addr']
        seen_a[r['addr']] = r['name']
        if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', r['name']):
            bad(f'{name}: {r["addr"]}: name {r["name"]!r} is not an identifier')
for r in rom:
    a = int(r['addr'], 16)
    if not 0xC00000 <= a < 0xC20000:
        bad(f'rom_names: {r["addr"]} outside the system ROM')
global_names = {r['name'] for r in rom} | {r['name'] for r in ram} | {r['name'] for r in hdr}
by_addr = {}
for r in scoped:
    if r['tag'] not in TAGS:
        bad(f'ram_scoped: {r["addr"]} {r["name"]}: tag {r["tag"]!r}')
    if int(r['first'], 16) > int(r['last'], 16):
        bad(f'ram_scoped: {r["name"]}: range {r["first"]}-{r["last"]} reversed')
    by_addr.setdefault(r['addr'], []).append(r)
    if r['name'] in global_names:
        bad(f'ram_scoped: {r["name"]} is also a global name')
for a, rs in by_addr.items():
    rs = sorted(rs, key=lambda r: int(r['first'], 16))
    for x, y in zip(rs, rs[1:]):
        if int(y['first'], 16) <= int(x['last'], 16):
            bad(f'ram_scoped: {a}: {x["name"]} and {y["name"]} overlap')
ram_addrs = {r['addr'] for r in ram}
for r in scoped:
    if r['addr'] in ram_addrs:
        bad(f'ram_scoped: {r["addr"]} {r["name"]} also has a global name')

print('2. doubts.csv')
doubts = rows('symbols/doubts.csv')
files = {'rom_names': rom, 'ram': ram, 'ram_scoped': scoped}
listed = set()
for d in doubts:
    src = files.get(d['file'])
    if src is None:
        bad(f'doubts: {d["name"]}: unknown file {d["file"]}')
        continue
    hit = [r for r in src if r['name'] == d['name']]
    if not hit:
        bad(f'doubts: {d["name"]} not in {d["file"]}')
        continue
    if hit[0]['addr'] != d['addr']:
        bad(f'doubts: {d["name"]}: address {d["addr"]}, {d["file"]} says {hit[0]["addr"]}')
    if hit[0]['tag'] not in ('I', '?'):
        bad(f'doubts: {d["name"]} is tagged {hit[0]["tag"]} in {d["file"]}: no longer a doubt')
    if d['tag'] != hit[0]['tag']:
        bad(f'doubts: {d["name"]}: tag {d["tag"]} here, {hit[0]["tag"]} in {d["file"]}')
    listed.add((d['file'], d['name']))
for f, src in files.items():
    for r in src:
        if r['tag'] in ('I', '?') and (f, r['name']) not in listed:
            bad(f'{f}: {r["name"]} is tagged {r["tag"]} but has no row in doubts.csv')

print('3. sources')
src_text = ''.join(open(p).read() for p in sorted(glob.glob('src/*.s')) + sorted(glob.glob('src/*.inc')))
labels = set(re.findall(r'^([A-Za-z_][A-Za-z0-9_]*):', src_text, re.M))
equs = set(re.findall(r'\.equ\s+([A-Za-z_][A-Za-z0-9_]*)', src_text))
for r in rom:
    if r['name'] not in labels and r['name'] not in equs:
        bad(f'rom_names: {r["name"]} ({r["addr"]}) is not a label in src/')
inc_equ = {n: int(v, 16) for n, v in re.findall(r'^\s*\.equ\s+(\w+),\s*(0x[0-9A-Fa-f]+)',
                                               open('src/neogeo.inc').read(), re.M)}
for r in regs + aliases + hdr:
    if inc_equ.get(r['name']) != int(r['addr'], 16):
        bad(f'src/neogeo.inc: {r["name"]} should be ${r["addr"]} (make source not run since the symbol files changed?)')
for n in sorted(set(inc_equ) - {r['name'] for r in regs + aliases + hdr} - {'A5_BASE', 'A4_BASE'}):
    bad(f'src/neogeo.inc: {n} is in no symbol file')
# the comment of an address stands after it: "| C11C48  text" on an instruction or the first line of a data block
noted = dict(re.findall(r'\| ([0-9A-F]{6})(?:: [^\n]*?)?  (.*)$', src_text, re.M))
for r in rows('symbols/comments.csv'):
    if not noted.get(r['addr'], '').endswith(r['comment']):
        bad(f'comments.csv: the comment of {r["addr"]} is not in src/ (run make source)')
for r in ram + scoped:
    if r['name'] not in src_text:
        bad(f'{"ram" if r in ram else "ram_scoped"}: {r["name"]} never used in src/')
ram_names = {r['name'] for r in ram}
prev_end = 0xCFFFFF
for r in rows('symbols/bram_access.csv'):
    a, e = int(r['start'], 16), int(r['end'], 16)
    if a != prev_end + 1 or e < a:
        bad(f'bram_access: {r["start"]}-{r["end"]} {r["name"]}: rows must cover $D00000-$D0FFFF in order')
    prev_end = e
    if r['name'] not in ram_names and not r['name'].startswith(('(', 'unused')):
        bad(f'bram_access: {r["name"]} is not in symbols/ram.csv')
    for n in (r['writers'] + ' ' + r['readers']).replace('game code', '').split():
        if n not in labels:
            bad(f'bram_access: {r["name"]}: routine {n} is not a label in src/')
if prev_end != 0xD0FFFF:
    bad('bram_access: rows end before $D0FFFF')
sm1_src = open('sm1/src/sm1.asm').read()
for r in sm1:
    if not re.search(r'\b' + re.escape(r['name']) + r'\b', sm1_src):
        bad(f'sm1/names: {r["name"]} not in sm1/src/sm1.asm')

print('4. documents')
docs = ['README.md', 'ROADMAP.md', 'HOWTO.md', 'SKILL.md'] + sorted(glob.glob('docs/*.md'))
addr_of = {}
for r in rom + ram + hdr + regs + aliases:
    addr_of.setdefault(r['name'], set()).add(int(r['addr'], 16))
for r in scoped:
    addr_of.setdefault(r['name'], set()).add(int(r['addr'], 16))
sm1_addr = {}
for r in sm1:
    if not r['addr'].startswith('P'):
        sm1_addr[r['name']] = int(r['addr'], 16)
known = set(addr_of) | set(sm1_addr) | {r['name'] for r in sm1}
for r in rows('symbols/sfix.csv'):
    known.add(r['name'])
known |= labels | equs
# former names quoted where a rename is recorded
known |= {'TestCodeNumberCard', 'MvsLedUpdate', 'SelectSlot'}
known |= {'NqNq'}  # tile data that looked like text (SKILL.md)
# UPPER_SNAKE names: BIOS calls, registers, system variables. The other words of that form are the
# environment variables and constants of the tools, and the wiki's names of the game's own entry points
UPPER = re.compile(r'(?<![\w$./-])[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+(?!\w)')
SYSTEM_NAME = re.compile(r'(REG|BIOS|CART|SYSTEM)_')
tool_words = {w for p in glob.glob('tools/*') if os.path.isfile(p) for w in UPPER.findall(open(p).read())
              if not SYSTEM_NAME.match(w)}
tool_words |= {'PLAYER_START', 'DEMO_END', 'COIN_SOUND'}


def check_names(where, text):
    for w in sorted(set(UPPER.findall(text)) - known - tool_words):
        bad(f'{where}: {w} is not a known BIOS call, register or variable name')


for f in ('rom_names', 'ram', 'ram_scoped', 'registers', 'register_aliases', 'cart_header', 'comments',
          'doubts', 'regions', 'modules', 'bram_access'):
    check_names(f'symbols/{f}.csv', open(f'symbols/{f}.csv').read())
check_names('tools/hints.txt', open('tools/hints.txt').read())


def anchors(path):
    """GitHub's heading anchors of a Markdown file."""
    out, code = set(), False
    for line in open(path):
        if line.startswith('```'):
            code = not code
        m = re.match(r'#+\s+(.*?)\s*$', line)
        if m and not code:
            h = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', m.group(1)).lower()
            h = re.sub(r'[^\w\- ]', '', h).replace(' ', '-')
            n = 1
            while (h if n == 1 else f'{h}-{n - 1}') in out:
                n += 1
            out.add(h if n == 1 else f'{h}-{n - 1}')
    return out


for doc in docs:
    text = open(doc).read()
    check_names(doc, text)
    for m in re.finditer(r'\]\(([^)#\s]*)#([^)\s]+)\)', text):
        if re.match(r'[a-z]+://', m.group(1)):
            continue
        target = os.path.join(os.path.dirname(doc), m.group(1)) if m.group(1) else doc
        if target.endswith('.md') and os.path.exists(target) and m.group(2) not in anchors(target):
            bad(f'{doc}: no heading #{m.group(2)} in {os.path.normpath(target)}')
    base = os.path.dirname(doc)
    for m in re.finditer(r'\]\(([^)#\s]+)(#[^)]*)?\)', text):
        target = m.group(1)
        if re.match(r'[a-z]+://', target):
            continue
        if not os.path.exists(os.path.join(base, target)):
            bad(f'{doc}: link to missing {target}')
    for m in re.finditer(r'`([A-Za-z_][A-Za-z0-9_]*)`,?\s*\(?`\$([0-9A-F]{4,6})`', text):
        name, a = m.group(1), int(m.group(2), 16)
        if name in addr_of:
            if a not in addr_of[name] and (a | 0xC00000) not in addr_of[name]:
                bad(f'{doc}: `{name}` given as ${m.group(2)}, symbol files say '
                    + ', '.join(f'${x:06X}' for x in sorted(addr_of[name])))
        elif name in sm1_addr and 'sound' in doc + text[:200].lower():
            if a != sm1_addr[name]:
                bad(f'{doc}: `{name}` given as ${m.group(2)}, sm1/names.csv says ${sm1_addr[name]:04X}')
    for m in set(re.findall(r'`([A-Z][a-z0-9]+(?:[A-Z][A-Za-z0-9]*)+)`', text)):
        if m not in known:
            bad(f'{doc}: `{m}` is not a known name')

sys.path.insert(0, 'tools')
import bram_access  # noqa: E402
md = open(bram_access.MD).read()
if bram_access.md_table() not in md:
    bad('docs/backup_ram.md: access table differs from symbols/bram_access.csv (tools/bram_access.py --md)')

print('5. counts')
def tagcount(data):
    c = {}
    for r in data:
        c[r['tag']] = c.get(r['tag'], 0) + 1
    return c
rc, mc, sc = tagcount(rom), tagcount(ram), tagcount(sm1)
checks = [
    (rf'{len(rom)} names \(C {rc.get("C", 0)}, I {rc.get("I", 0)}, W {rc.get("W", 0)}\)', ['ROADMAP.md']),
    (rf'{len(rom)} routines, tables and data blocks named \(C {rc.get("C", 0)}, I {rc.get("I", 0)}, W {rc.get("W", 0)}\)', ['README.md']),
    (rf'{len(ram)} names \(W {mc.get("W", 0)} from the NeoGeoDev wiki, C {mc.get("C", 0)}, I {mc.get("I", 0)}\)', ['README.md']),
    (rf'{len(scoped)} names valid in one part', ['README.md']),
    (rf'{len(sm1)} names in `sm1/names.csv` \(C {sc.get("C", 0)}, I {sc.get("I", 0)}, W {sc.get("W", 0)}, \? {sc.get("?", 0)}\)', ['docs/sound.md']),
]
for pattern, where in checks:
    for doc in where:
        if not re.search(pattern, open(doc).read()):
            bad(f'{doc}: count not found or stale: expected /{pattern}/')
inc = open('src/ram.inc').read()
inc_names = re.findall(r'^\s*\.equ\s+([A-Za-z_][A-Za-z0-9_]*)', inc, re.M)
if len(inc_names) != len({r['name'] for r in ram} | {r['name'] for r in scoped}):
    bad(f'src/ram.inc: {len(inc_names)} names, the RAM symbol files have a different number')
n_addr = len({r['addr'] for r in ram} | {r['addr'] for r in scoped})
for doc in ('README.md', 'ROADMAP.md'):
    t = open(doc).read()
    for m in re.finditer(r'(\d+) RAM (?:names|addresses)', t):
        if int(m.group(1)) not in (len(inc_names), n_addr):
            bad(f'{doc}: "{m.group(0)}" ({len(inc_names)} names, {n_addr} addresses)')
    for m in re.finditer(r'(\d+) named, 0 automatic', t):
        if int(m.group(1)) != len(inc_names):
            bad(f'{doc}: "{m.group(0)}" ({len(inc_names)} RAM names)')
sys.path.insert(0, 'tools')
try:
    import fault_scenarios
    import test_mode_scenarios
    n_test, n_fault = len(test_mode_scenarios.scenarios()), len(fault_scenarios.SCENARIOS)
    road = open('ROADMAP.md').read()
    m = re.search(r'test_mode_scenarios.py` drives every screen \((\d+) scenarios', road)
    if not m or int(m.group(1)) != n_test:
        bad(f'ROADMAP.md: test-mode scenario count should be {n_test}')
    m = re.search(r'fault_scenarios.py` \((\d+) scenarios\)', road)
    if not m or int(m.group(1)) != n_fault:
        bad(f'ROADMAP.md: fault scenario count should be {n_fault}')
except Exception as e:  # noqa: BLE001
    bad(f'scenario modules: {e}')
n_cov = len(glob.glob('coverage/*.txt'))
for doc in ('README.md', 'ROADMAP.md'):
    for m in re.finditer(r'(\d+) scenarios', open(doc).read()):
        if int(m.group(1)) > 40 and int(m.group(1)) != n_cov:
            bad(f'{doc}: "{m.group(0)}" but coverage/ has {n_cov} runs')
    for m in re.finditer(r'(\d+)\s+MAME\s+scenarios', open(doc).read()):
        if int(m.group(1)) != n_cov:
            bad(f'{doc}: "{m.group(0)}" but coverage/ has {n_cov} runs')
m = re.search(r'(\d+) routines, data blocks and key branch targets are named', open('README.md').read())
if not m or int(m.group(1)) != len(rom):
    bad(f'README.md: At a glance should say {len(rom)} names')
regions = rows('symbols/regions.csv')
rom_by_addr = {r['addr']: r for r in rom}
for g in regions:
    r = rom_by_addr.get(g['start'])
    if r and r['name'] == g['name'] and r['tag'] != g['tag']:
        bad(f'regions.csv: {g["name"]} tagged {g["tag"]}, rom_names.csv says {r["tag"]}')
for r in rows('symbols/modules.csv'):
    if re.search(r'not (all )?read yet|to do|unknown yet', r['description'], re.I):
        bad(f'modules.csv: {r["file"]}: "{r["description"]}" looks stale')
ri = sum(1 for r in rom if r['tag'] == 'I')
ram_i = sum(1 for r in ram + scoped if r['tag'] == 'I')
if not re.search(rf'one line per I name \({ri} ROM, {ram_i} RAM\)', open('ROADMAP.md').read()):
    bad(f'ROADMAP.md: doubts list line should read "({ri} ROM, {ram_i} RAM)"')
if not re.search(rf'the {ri} I and {ram_i} RAM I in `symbols/doubts.csv`', open('ROADMAP.md').read()):
    bad(f'ROADMAP.md: doubt counts should read "the {ri} I and {ram_i} RAM I"')
if len(doubts) != ri + ram_i + sum(1 for r in rom + ram + scoped if r['tag'] == '?'):
    bad(f'doubts.csv: {len(doubts)} rows for {ri} + {ram_i} I names')

print('6. game survey')
import survey  # noqa: E402
for msg in survey.check():
    bad(msg)

print('7. tools')
import tempfile
tmp = tempfile.mkdtemp()
for p in sorted(glob.glob('tools/*.py')):
    try:
        py_compile.compile(p, doraise=True, cfile=os.path.join(tmp, 'x.pyc'))
    except py_compile.PyCompileError as e:
        bad(f'{p}: {e.msg.splitlines()[0]}')
for p in sorted(glob.glob('tools/*.sh')):
    if subprocess.run(['bash', '-n', p]).returncode:
        bad(f'{p}: shell syntax error')

# the tracer on the real ROM (skipped when roms/sp-s2.sp1 is not there): no overlapping instructions,
# and the speculative entries are the known ones: the nop halves of the reserved BIOS call slots,
# PowerOnTestOld, the skipped slot LED cycle, ControllerTest, ChecksumCompare, CabinetSettingsOld
KNOWN_SPECULATIVE = {0xC00484 + 6 * i for i in range(11)} | {0xC118DC, 0xC126C4, 0xC14EA2, 0xC16C42, 0xC19CF6}
if os.path.exists('roms/sp-s2.sp1'):
    sys.path.insert(0, 'tools')
    import trace as T
    d = open('roms/sp-s2.sp1', 'rb').read()
    t = T.trace(bytes(b for i in range(0, len(d), 2) for b in (d[i + 1], d[i])), T.load_hints('tools/hints.txt'))
    for c in t.conflicts:
        bad(f'tracer conflict: {c}')
    # coverage totals and the module table, recomputed from coverage/
    import coverage as COV
    runs = {os.path.basename(p)[:-4]: COV.load(p) for p in glob.glob('coverage/*.txt')}
    n = len(t.insn)
    readme, road = open('README.md').read(), open('ROADMAP.md').read()
    ran, unforced, plain = COV.totals(t.insn, runs)
    for want in (f'{ran:,} of {n:,} instructions ran ({100 * ran / n:.1f} %)', f'{unforced:,} without the forced',
                 f'{100 * unforced / n:.1f} % ran without any forcing', f'({plain:,}, {100 * plain / n:.1f} %',
                 f'{100 * ran / n:.0f} % of the instructions ran'):
        if want not in readme:
            bad(f'README.md: coverage count not found or stale: expected "{want}"')
    for want in (f'{n:,} instructions traced; {ran:,} ran in MAME ({100 * ran / n:.1f} %)',
                 f'{unforced:,} without the forced ones ({plain:,}'):
        if want not in road:
            bad(f'ROADMAP.md: coverage count not found or stale: expected "{want}"')
    for name, (h, k) in COV.modules(t.insn, runs).items():
        m = re.search(rf'^\| `{re.escape(name)}`[^|]*\| (\d+) %(?: \(([\d,]*\d) / ([\d,]*\d))?', road, re.M)
        if not m:
            if k > 5:
                bad(f'ROADMAP.md: {name} is not in the module table')
        elif int(m.group(1)) != round(100 * h / k) or (m.group(2) and (m.group(2), m.group(3)) != (f'{h:,}', f'{k:,}')):
            bad(f'ROADMAP.md: {name}: should be {100 * h / k:.0f} % ({h:,} / {k:,})')
    for a, _ in t.speculative:
        if a not in KNOWN_SPECULATIVE:
            bad(f'tracer: new speculative entry ${a:06X} (type it with a hint, or add it to KNOWN_SPECULATIVE)')

# the boot checksum tool on the built ROM (skipped without build/sp-s2.sp1): it must accept the ROM
# and reject it when either stored byte ($80 or $81 of the native image) is wrong
if os.path.exists('build/sp-s2.sp1'):
    good = open('build/sp-s2.sp1', 'rb').read()
    for label, offs in (('both correct', ()), ('$80 bad', (0x80,)), ('$81 bad', (0x81,)), ('both bad', (0x80, 0x81))):
        img = bytearray(good)
        for o in offs:
            img[o ^ 1] ^= 0xFF          # MAME order: native byte o is file byte o ^ 1
        path = os.path.join(tmp, 'cs.sp1')
        open(path, 'wb').write(img)
        rc = subprocess.run([sys.executable, 'tools/romtool.py', 'checksum', path], capture_output=True).returncode
        if (rc == 0) != (not offs):
            bad(f'romtool.py checksum: {label}: exit status {rc}')

# one definition of the C tag in every document that defines the tags
CANON = 'confirmed: read in the code or seen in MAME'
for p in ['README.md', 'HOWTO.md'] + sorted(glob.glob('docs/*.md')):
    txt = re.sub(r'\s+', ' ', open(p).read())
    if re.search(r'\*\*C\*\* [a-z]', txt) or 'Tags: W (' in txt:
        if CANON not in txt:
            bad(f'{p}: the C tag is not defined as "{CANON}"')

print(f'{len(problems)} problem(s)')
sys.exit(1 if problems else 0)
