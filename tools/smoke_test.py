#!/usr/bin/env python3
"""MAME smoke test of the rebuilt board ROMs: boot, test menu, hardware test and one game.

Usage: smoke_test.py [--update]      (make smoke; needs make first, MAME 0.264 and Pillow)
Environment: MAME (default mame), MAME_ROMS (default mame/roms) holding neogeo.zip and sengoku2.zip.

The four ROMs from build/ (sp-s2.sp1, sfix.sfix, 000-lo.lo, sm1.sm1) replace their copies in a
temporary neogeo.zip, so MAME runs exactly what the source builds. Each scenario runs headless with
tools/mame_run.lua and takes screenshots at fixed frames; the SHA-1 of each picture's pixels is
compared with tests/smoke.csv (scenario, frame, what the screen shows, an area blacked out before
hashing such as the date line of the test menu, sha1). --update rewrites the hashes after a deliberate
change (check the pictures in the printed folder first).
"""
import csv
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
EXPECTED = os.path.join(R, 'tests', 'smoke.csv')
# scenario: (environment of mame_run.lua, game)
SCENARIOS = {
    'boot': ({'MODE': 'boot'}, 'sengoku2'),
    'test_mode': ({'MODE': 'dip', 'KEYS': '440:P1 A'}, 'sengoku2'),
}
BUILT = ('sp-s2.sp1', 'sfix.sfix', '000-lo.lo', 'sm1.sm1')


def pixels_sha1(path, mask):
    from PIL import Image, ImageDraw
    im = Image.open(path).convert('RGB')
    if mask:
        ImageDraw.Draw(im).rectangle([int(v) for v in mask.split()], fill=(0, 0, 0))
    return hashlib.sha1(f'{im.size}'.encode() + im.tobytes()).hexdigest()


def make_roms(src, dst):
    os.makedirs(dst)
    with zipfile.ZipFile(os.path.join(src, 'neogeo.zip')) as zin, \
            zipfile.ZipFile(os.path.join(dst, 'neogeo.zip'), 'w') as zout:
        for n in zin.namelist():
            if n in BUILT:
                zout.write(os.path.join(R, 'build', n), n)
            else:
                zout.writestr(n, zin.read(n))
    for g in {g for _, g in SCENARIOS.values()}:
        os.symlink(os.path.abspath(os.path.join(src, g + '.zip')), os.path.join(dst, g + '.zip'))


def run(name, env, game, frames, masks, roms, work):
    d = os.path.join(work, name)
    e = dict(os.environ, SHOTS=','.join(str(f) for f in frames), LAST=str(max(frames)), **env)
    r = subprocess.run([os.environ.get('MAME', 'mame'), game, '-bios', 'euro', '-rompath', roms,
                        '-cfg_directory', d + '/cfg', '-nvram_directory', d + '/nvram',
                        '-snapshot_directory', d + '/snap', '-video', 'none', '-sound', 'none',
                        '-nothrottle', '-skip_gameinfo', '-autoboot_script',
                        os.path.join(R, 'tools', 'mame_run.lua')], env=e, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f'{name}: MAME exit status {r.returncode}\n{r.stdout[-500:]}{r.stderr[-500:]}')
    out = {}
    for f in frames:
        p = os.path.join(d, 'snap', f'{env["MODE"]}_{f:05d}.png')
        out[f] = (pixels_sha1(p, masks[f]), p) if os.path.exists(p) else (None, p)
    return out


def main():
    update = '--update' in sys.argv
    for n in BUILT:
        if not os.path.exists(os.path.join(R, 'build', n)):
            sys.exit(f'build/{n} missing: run make first')
    rows = list(csv.DictReader(open(EXPECTED)))
    work = tempfile.mkdtemp(prefix='smoke_', dir=os.path.join(R, 'build'))
    roms = os.path.join(work, 'roms')
    make_roms(os.environ.get('MAME_ROMS', os.path.join(R, 'mame', 'roms')), roms)
    bad = 0
    for name, (env, game) in SCENARIOS.items():
        mine = [r for r in rows if r['scenario'] == name]
        got = run(name, env, game, [int(r['frame']) for r in mine], {int(r['frame']): r['mask'] for r in mine},
                  roms, work)
        for r in mine:
            sha, path = got[int(r['frame'])]
            ok = sha == r['sha1']
            if not ok and update:
                r['sha1'] = sha
            bad += not ok and not update
            print(f'{"OK  " if ok else ("NEW " if update else "FAIL")} {name} frame {r["frame"]}: {r["screen"]}'
                  + ('' if ok else f'  ({path})'))
    if update:
        with open(EXPECTED, 'w', newline='') as f:
            w = csv.DictWriter(f, ['scenario', 'frame', 'screen', 'mask', 'sha1'], lineterminator='\n')
            w.writeheader()
            w.writerows(rows)
        print(f'{EXPECTED} updated; pictures in {work}')
    elif bad:
        sys.exit(f'{bad} screen(s) differ; pictures in {work}')
    else:
        shutil.rmtree(work)
        print('smoke test passed')


if __name__ == '__main__':
    main()
