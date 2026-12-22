#!/usr/bin/env python3
"""The game survey: what each game does with the system ROM, as raw logs in survey/logs/.

Usage: survey.py run <folder with the game sets as SET.zip> [SET ...]   (default: every set of survey/games.csv)
       survey.py check                                                 (the logs against docs/games.md)

`run` writes survey/logs/SET.txt for each set found in the folder: the program ROMs with their SHA-1,
the static scan (tools/scan_bios_calls.py --all; `program` = `mame` in games.csv: of the program region as MAME
holds it, unscrambled, saved with tools/mame_program.lua) and, unless survey/games.csv says `scan`, the MAME
call log (tools/mame_bios_calls.sh: 6,000 frames, KEYS below, SP-S2). The folder also needs neogeo.zip.
MAME binary: MAME (default mame). JOBS runs at a time (default 4).

`check` counts the references listed in each log and compares them with the row of docs/games.md;
tools/check_repo.py runs it.
"""
import csv
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LOGS = os.path.join(ROOT, 'survey', 'logs')
LAST = 6000
# 4 coins, P1 START, a P2 START at frame 2,600; from frame 1,700 both players tap A (then B 20 frames later)
KEYS = ','.join([f'{f}-{f + 3}:Coin 1' for f in (1200, 1230, 1260, 1290)]
                + ['1500-1503:1 Player Start', '2600-2603:2 Players Start']
                + [f'{f + d}-{f + d + 3}:{p} {b}' for f in range(1700, LAST - 60, 60)
                   for d, b in ((0, 'A'), (20, 'B')) for p in ('P1', 'P2')])
CALLS = ('SYSTEM_RETURN', 'SYSTEM_IO', 'CREDIT_CHECK', 'CREDIT_DOWN', 'READ_CALENDAR', 'CARD', 'CARD_ERROR',
         'HOW_TO_PLAY', 'FIX_CLEAR', 'LSP_1ST', 'MESS_OUT')


def games():
    return list(csv.DictReader(open(os.path.join(ROOT, 'survey', 'games.csv'), newline='')))


def region(name, folder, out):
    """Save the program region of a set as MAME holds it."""
    work = os.path.dirname(out)
    subprocess.run([os.environ.get('MAME', 'mame'), name, '-rompath', os.path.abspath(folder), '-cfg_directory', 'cfg',
                    '-nvram_directory', 'nv', '-video', 'none', '-sound', 'none', '-nothrottle', '-skip_gameinfo',
                    '-autoboot_delay', '0', '-autoboot_script', os.path.join(HERE, 'mame_program.lua')],
                   cwd=work, env=dict(os.environ, PROGRAM_OUT=out), capture_output=True)
    return os.path.exists(out)


def one(g, folder):
    with tempfile.TemporaryDirectory() as tmp:
        return log(g, folder, tmp)


def log(g, folder, tmp):
    import scan_bios_calls as scan
    path = os.path.join(folder, g['set'] + '.zip')
    if not os.path.exists(path):
        return f'{g["set"]}: no {g["set"]}.zip in the folder, skipped'
    target = path + (':' + g['folder'] if g['folder'] else '')
    kind = 'program ROM'
    if g['program'] == 'mame':
        kind, target = "MAME's program region", os.path.join(tmp, g['set'] + '-region')
        if not region(g['set'], folder, target):
            return f'{g["set"]}: MAME did not save the program region'
    out = [f'{g["game"]} ({g["set"]}), NGH {g["ngh"]}', '']
    for name, data in scan.proms(target):
        out.append(f'{kind} {name}: {len(data)} bytes, SHA-1 {hashlib.sha1(data).hexdigest()}')
    r = subprocess.run([sys.executable, os.path.join(HERE, 'scan_bios_calls.py'), '--all', target],
                       capture_output=True, text=True)
    if r.returncode:
        return f'{g["set"]}: scan failed: {r.stderr.strip().splitlines()[-1]}'
    out += ['', 'STATIC SCAN (tools/scan_bios_calls.py --all)', r.stdout.rstrip()]
    if g['runs'] != 'scan':
        env = dict(os.environ, MAME_ROMS=os.path.abspath(folder))
        r = subprocess.run(['bash', os.path.join(HERE, 'mame_bios_calls.sh'), g['set'], str(LAST), KEYS,
                            os.environ.get('SHOTS', '99999')], capture_output=True, text=True, env=env)
        lines = r.stdout.splitlines()
        work = lines.pop().partition('work folder: ')[2] if lines else ''
        if r.returncode or not work:
            return f'{g["set"]}: MAME run failed: {r.stderr.strip()[-300:]}'
        if os.environ.get('SHOTS'):
            print(f'{g["set"]}: {work}')
        else:
            shutil.rmtree(work)
        out += ['', f'MAME RUN (tools/mame_bios_calls.sh, {LAST} frames, KEYS of tools/survey.py)'] + lines
    os.makedirs(LOGS, exist_ok=True)
    open(os.path.join(LOGS, g['set'] + '.txt'), 'w').write('\n'.join(out) + '\n')
    return ''


def run(folder, only):
    todo = [g for g in games() if (g['set'] in only if only else g['runs'] != 'missing')]
    unknown = set(only) - {g['set'] for g in todo}
    problems = [f'{s}: not in survey/games.csv' for s in sorted(unknown)]
    with ThreadPoolExecutor(int(os.environ.get('JOBS', '4'))) as ex:
        problems += [m for m in ex.map(lambda g: one(g, folder), todo) if m]
    print('\n'.join(problems))
    return 1 if problems else 0


def stated(cell):
    """The number of matches a table cell states: "4 (ran in MAME)" is 4, "0 (1 in data)" is 1."""
    n, data = re.match(r'\s*(\d+)(?: \((\d+) in data\))?', cell).groups()
    return int(n) + int(data or 0)


def table():
    """{(ngh, game name without its note): [counts]} of docs/games.md."""
    text = open(os.path.join(ROOT, 'docs', 'games.md')).read()
    text = text[text.index('## BIOS call references'):]
    out = {}
    for ngh, game, cells in re.findall(r'^\| ((?!NGH)\w{3}) \| ([^|]+) \|(.*)\|$', text, re.M):
        out[ngh, game.split(' (')[0].strip()] = [stated(c) for c in cells.split('|')]
    return out


def check():
    """Problems found between survey/games.csv, survey/logs/ and docs/games.md."""
    problems, rows, seen, timer = [], table(), set(), 0
    for g in games():
        path = os.path.join(LOGS, g['set'] + '.txt')
        seen.add(g['set'] + '.txt')
        if g['runs'] == 'missing':
            if os.path.exists(path):
                problems.append(f'survey: {g["set"]} has a log but games.csv says missing')
            continue
        if not os.path.exists(path):
            problems.append(f'survey: no log for {g["set"]}')
            continue
        text = open(path).read()
        if (g['runs'] != 'scan') != ('MAME RUN' in text):
            problems.append(f'survey: {g["set"]}: MAME run and games.csv disagree')
        timer += bool(re.search(r'^LSPCMODE', text, re.M))
        row = rows.get((g['ngh'], g['row'] or g['game']))
        if row is None:
            problems.append(f'survey: {g["set"]}: no row {g["ngh"]} {g["row"] or g["game"]} in docs/games.md')
            continue
        for call, want in zip(CALLS, row):
            m = re.search(rf'^  {call} +\$C[0-9A-F]{{5}}: +(\d+)(?: \(P2 (\d+)\))? *(.*)$', text, re.M)
            p1, p2, offs = int(m.group(1)), int(m.group(2) or 0), m.group(3).split()
            if len(offs) != p1 + p2:
                problems.append(f'survey: {g["set"]}: {call}: {len(offs)} offsets for {p1 + p2} matches')
            even = [o for o in (offs if g['count'] == 'both' else offs[:p1])
                    if int(o.rpartition(':')[2], 16) % 2 == 0]   # an odd offset is data
            n = len(even) // (2 if g['count'] == 'half' else 1)
            if n != want:
                problems.append(f'docs/games.md: {g["game"]}: {call} {want}, survey/logs/{g["set"]}.txt has {n}')
    for f in sorted(os.listdir(LOGS)):
        if f not in seen:
            problems.append(f'survey: {f} is not in games.csv')
    for doc, words in (('docs/games.md', 'games turn it on'), ('README.md', 'games turn the timer interrupt on')):
        if f'{timer} {words}' not in open(os.path.join(ROOT, *doc.split('/'))).read():
            problems.append(f'{doc}: {timer} logs show the timer interrupt turned on: expected "{timer} {words}"')
    return problems


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == 'run':
        sys.exit(run(sys.argv[2], sys.argv[3:]))
    if sys.argv[1:] != ['check']:
        sys.exit(__doc__)
    found = check()
    print('\n'.join(found) or 'survey: every log agrees with docs/games.md')
    sys.exit(1 if found else 0)
