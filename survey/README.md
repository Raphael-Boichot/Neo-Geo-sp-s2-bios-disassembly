# Game survey logs

The raw results behind [docs/games.md](../docs/games.md): one log per game, made by
[`tools/survey.py`](../tools/survey.py). No game code is in them, only offsets, counts, frame numbers
and the SHA-1 of the program ROMs.

- [`games.csv`](games.csv): the sets. `runs` is `scan+mame`, `scan` (scanned only: The Irritating Maze runs on its own
  system ROM, as the three JAMMA boards do, and Pochi and Nyaa was not run in the first survey either) or `missing` (no log yet). `count` says which matches the
  table of docs/games.md states: `p1`, `both` banks, or `half` (a program held twice).
- `logs/SET.txt`: the program ROMs with size and SHA-1 (of the file as it is on disk, or of MAME's program region); the static scan with every offset; the MAME call log.

**Reading a log.** In the scan, an offset is the place of the 2 bytes before the 32-bit slot address (the opcode of
a `jsr` or `jmp`), counted in the program ROM file with its bytes swapped back; `p2:` is the second chip. An odd offset is data. In the
MAME part, `CREDIT_CHECK ret=00C4D4 frames 1176-5684 x28` is 28 calls of that slot between those frames, by the
code that continues at `$00C4D4`; `LSPCMODE` is a write that turns the timer interrupt on, with the value;
`SYSTEMINT2` would be a run of the system ROM's own timer handler.

**When and how.** Logs of 2026-12-22, MAME 0.264, SP-S2, 6,000 frames per game, the same inputs for all
(`KEYS` in `tools/survey.py`): 4 coins from frame 1,200, P1 START at 1,500, P2 START at 2,600, then A and B
tapped by both players. This is a second run, not the first one of November 2026, whose logs were not kept: frame
numbers differ from those quoted in docs/games.md, and so can what a game reaches (V-Liner only shows its GAME
CONFIG screen). A call that is not in a log was
not made in that run; it may be made elsewhere in the game.

**The missing set.** The King of Fighters 2000 was not at hand for the second run; docs/games.md keeps the counts
of the first. To add it: put `kof2000.zip` (MAME 0.264) and `neogeo.zip` in a folder, set its `runs` in `games.csv` to
`scan+mame`, and run

```
MAME=/usr/games/mame python3 tools/survey.py run FOLDER kof2000
```

**Encrypted sets.** `program` in `games.csv` says what is scanned: `files`, the program ROM files, or `mame`, the
program region as MAME holds it, unscrambled (`tools/mame_program.lua`); the SHA-1 in the log is then that of the
region. The three JAMMA boards run on their own system ROMs, so they are scanned only.
