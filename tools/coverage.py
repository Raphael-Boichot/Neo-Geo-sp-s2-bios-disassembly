#!/usr/bin/env python3
"""Compare MAME execution coverage with the static trace.

Usage: coverage.py <rom.sp1> coverage/*.txt

Each coverage file lists executed instruction addresses (one hex address per
line, from tools/mame_coverage.sh). Prints the executed share of the traced
code, the executed addresses the tracer missed, the check of every speculative
entry, and which scenarios run each named routine.
"""
import csv
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_source as G  # noqa: E402
import symbols as S     # noqa: E402
import trace as T       # noqa: E402


def load(path):
    out = set()
    for line in open(path):
        line = line.strip()
        if line:
            try:
                out.add(int(line, 16))
            except ValueError:
                pass
    return {a for a in out if T.in_rom(a)}


# runs that force a state, or start code nothing calls (monitor, checksum slot, card fill loop)
FORCED = re.compile(r'boot_error_|monitor_|checksum_loop|card_full_|card_word_|card_sparse_|eyecatcher_(us|japan)'
                    r'|_us_credit_down|_timer_irq')
# runs of the hidden-programs test build (controller test, card utility)
HIDDEN = re.compile(r'card_util_|_testbuild|controller_test')


def totals(insn, runs):
    """Instructions run: by every scenario, without the forced ones, without the hidden-programs build either."""
    def ran(keep):
        return len(set().union(*(v for k, v in runs.items() if keep(k))) & set(insn))
    return (ran(lambda k: True), ran(lambda k: not FORCED.search(k)),
            ran(lambda k: not FORCED.search(k) and not HIDDEN.search(k)))


def modules(insn, runs):
    """{module file: (instructions run, instructions traced)}, boundaries of symbols/modules.csv."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'symbols', 'modules.csv')
    mods = [(int(r['start'], 16), r['file']) for r in csv.DictReader(open(path, newline=''))]
    allpc = set().union(*runs.values())
    out = {}
    for a in insn:
        name = [n for s, n in mods if s <= a][-1]
        hit, n = out.get(name, (0, 0))
        out[name] = (hit + (a in allpc), n + 1)
    return out


def main():
    rom = G.swap(open(sys.argv[1], 'rb').read())
    t = T.trace(rom, T.load_hints(os.path.join(os.path.dirname(__file__), 'hints.txt')))
    runs = {os.path.splitext(os.path.basename(p))[0]: load(p) for p in sys.argv[2:]}
    allpc = set().union(*runs.values()) if runs else set()

    starts = set(t.insn)
    hit = allpc & starts
    code_bytes = sum(i.size for i in t.insn.values())
    hit_bytes = sum(t.insn[a].size for a in hit)
    print(f'scenarios: {", ".join(f"{k} ({len(v)})" for k, v in sorted(runs.items()))}')
    print(f'executed instructions: {len(hit)} of {len(starts)} traced '
          f'({100 * len(hit) / len(starts):.1f} %), {hit_bytes} of {code_bytes} code bytes '
          f'({100 * hit_bytes / code_bytes:.1f} %)')

    if runs:
        _, unforced, plain = totals(t.insn, runs)
        print(f'without the forced runs: {unforced} ({100 * unforced / len(starts):.1f} %); without the '
              f'hidden-programs build either: {plain} ({100 * plain / len(starts):.1f} %)')
        for name, (h, n) in modules(t.insn, runs).items():
            print(f'  {name}: {100 * h / n:.0f} % ({h:,} / {n:,})')

    missed = sorted(a for a in allpc if a not in starts)
    inside = [a for a in missed if t.owner[a - T.BASE] is not None]
    outside = [a for a in missed if t.owner[a - T.BASE] is None]
    print(f'executed but not traced: {len(outside)} outside traced code, '
          f'{len(inside)} inside another instruction')
    for a in (outside + inside)[:60]:
        print(f'  {a:06X}')

    print('speculative entries:')
    for a, why in t.speculative:
        print(f'  {a:06X} ({why}): {"executed" if a in allpc else "not executed"}')

    print('named routines executed, by scenario (BIOS call slots show their target):')
    for a, n in sorted(S.ROM_NAMES.items()):
        if a not in t.insn:
            continue                     # data or table name
        tgt = a
        ins = t.insn.get(a)
        if ins is not None and ins.mnemonic == 'jmp':
            v, _ = t.ea_target(ins)
            tgt = v if v is not None else a
        where = [k for k, v in sorted(runs.items()) if tgt in v]
        print(f'  {n:18s} {a:06X} -> {tgt:06X}: {", ".join(where) or "-"}')


if __name__ == '__main__':
    main()
