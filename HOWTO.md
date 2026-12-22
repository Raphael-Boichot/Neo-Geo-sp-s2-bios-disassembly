# How to build, regenerate and modify the SP-S2 system ROM

## 1. Requirements

- Python 3 with Capstone and Pillow: `pip install -r requirements.txt` (the versions this was last checked with)
- GNU binutils for the 68000: `sudo apt install binutils-m68k-linux-gnu`
  (provides `m68k-linux-gnu-as`, `-ld`, `-objdump`)
- z80asm for the board sound program `sm1.sm1`: `sudo apt install z80asm`
- `make` (optional: the commands below can be typed by hand)
- For running a build: MAME (`neogeo` driver). For hardware: a 27C1024 EPROM or a flash adapter.

## 2. Check the build (no ROM needed)

```
make check
```

This assembles `src/sp-s2.s`, links it at `$C00000`, swaps the bytes into MAME order
(`build/sp-s2.sp1`) and prints `OK sha1 4f5ed7105b7128794654ce82b51723e16e389543`, then the
boot checksum (`stored $4D $4D, computed $4D`). It also builds the board fix ROM from its tile sheets
(`tools/sfix.py build gfx/sfix build/sfix.sfix`) and prints
`OK sha1 fd4a618cdcdbf849374f0a50dd8efe9dbab706c3`, and the sprite shrink table from its rule
(`tools/lo_rom.py build build/000-lo.lo`): `OK sha1 5992277debadeb64d1c1c64b0a92d9293eaf7e4a`.

By hand:

```
mkdir -p build
m68k-linux-gnu-as -m68000 --register-prefix-optional -I src -o build/sp-s2.o src/sp-s2.s
m68k-linux-gnu-ld -Ttext=0xC00000 -e 0xC00402 --oformat binary -o build/sp-s2.bin build/sp-s2.o
python3 tools/romtool.py swap build/sp-s2.bin build/sp-s2.sp1
python3 tools/romtool.py check build/sp-s2.sp1 4f5ed7105b7128794654ce82b51723e16e389543
```

`build/sp-s2.lst` is the assembler listing (address and bytes of every line).

## 3. Regenerate the source from the ROM

Put your own dump, MAME order, in `roms/sp-s2.sp1` (the folder is git-ignored), then:

```
make source        # OVERWRITES src/sp-s2.s and src/neogeo.inc
python3 tools/stats.py roms/sp-s2.sp1
```

`make source` first checks that the dump is SP-S2. `gen_source.py` traces the code, writes the source and loops (assemble, compare) until the image is
identical; it prints the instructions it had to keep as raw words. It works in a temporary folder and only
replaces `src/` when the result rebuilds the ROM: after an error `src/` is untouched. `stats.py` prints the counts used in
the README level table.

The board fix ROM: put `sfix.sfix` (from MAME's `neogeo.zip`) in `roms/`, then `make sfix-source`
rewrites `gfx/sfix/bank_0.png` .. `bank_F.png`. The sheets can be edited with any editor that keeps
indexed colour (16 colours, values 0-15); `make` turns them back into `build/sfix.sfix`.

`src/` is always regenerated: names, notes and module boundaries come from `symbols/*.csv`, so never
edit `src/` by hand for these (a hand edit is lost at the next `make source`). Code changes for a
modified BIOS go in a copy of `src/`, as `tools/relocation_test.py` and `tools/hidden_programs_test.py` do.

## 4. Correct the trace

Add lines to `tools/hints.txt`, each with the reason in a comment:

```
entry     $C1xxxx   ; reached through a RAM pointer set at $C1yyyy
noreturn  $C1xxxx   ; ends with jmp to the reset code
longtable $C1xxxx   ; 6 code pointers read by movea.l at $C1yyyy
operand   $C1xxxx #SystemRomEnd-SystemRomChecksum-2,d7   ; a number that depends on the layout, as an expression
```

Then `make source` and `make check`.

## 5. Names

- All names are in `symbols/*.csv` (`addr,name,tag,note`, address in hex): `rom_names.csv` (ROM labels),
  `ram.csv` (work and backup RAM), `registers.csv`, `cart_header.csv` (cartridge program header fields).
  Tags: W (NeoGeoDev wiki), C (confirmed: read in the code or seen in MAME; the docs say MAME when it
  ran), I (inferred), ? (doubt). The same definition holds in every file (`tools/check_repo.py` checks it).
  `tools/symbols.py` refuses duplicate addresses or names and unknown tags.
- `symbols/modules.csv` lists the module files of `src/` by start address; `src/sp-s2.s` includes them
  in order. A boundary must be an instruction or data start (`make source` stops otherwise).
- `make source` applies them: `src/neogeo.inc` (registers, header, `A5_BASE`) and `src/ram.inc`
  (every RAM address used; unnamed ones as `ram_XXXXXX` / `bram_XXXXXX`) are generated.
- Everything else keeps an automatic label: `sub_` (called), `loc_` (jumped to), `dat_` (data),
  `tbl_` (pointer table read through `x(pc,dN.w)`), followed by the address.
- Line comments are in `symbols/comments.csv` (`addr,comment`), and for `sm1.sm1` in `sm1/comments.csv`
  (`make sm1-source`, the same rules): `make source` writes each one after the
  address comment of the instruction at that address. It stops when an address is not the start of an
  instruction; a comment may not contain `|`. Comments change no byte. They describe the code and use the
  register meanings of the NeoGeoDev wiki; claims about behaviour follow the tags of the names and docs.
- A name is added only from reading the code, from a public document or from an emulator run, tagged
  C / I / ?. Names for reused routines can be ported from the other SNK system ROMs where the bytes match.

## 6. Modify the BIOS

1. In a copy of `src/`, put new code in a free block, e.g. just before `.org 0x11000,0xFF` (the 52,480-byte gap at
   `$C04300`). Free space is written as `.org <next block>,0xFF`, so added code uses it up and the
   next block stays in place; the assembler stops if a block overflows. Put large additions there and
   call them with `jsr (Label).l`. Code can also be inserted in the middle of the main code: everything is
   symbolic, and `tools/relocation_test.py` shows a build where 38,961 bytes moved and everything still
   runs in MAME (C). There are 14,226 free bytes behind it (`$C1B86E-$C1EFFF`). A call written `(Label,pc)`
   reaches 32 KB only, so with more than about 1 KB added some calls no longer reach their routine, and
   GNU as 2.42 says nothing when the routine is too far ahead: it wraps the distance and the BIOS crashes
   (C: MAME). `make custom` measures every such line, makes the ones that do not reach long in its own copy
   (`(Label).l`, 2 bytes more each) and prints them; use it, not a bare assembler run. It
   cannot do that for a table read with `(Table,pc,d0.w)`: see "Tables next to their code" below. The boot checksum loops take their range from the
   labels `SystemRomChecksum` and `SystemRomEnd`, so added code is covered wherever it is. Checked in MAME
   (C): 14,080 bytes added before `Card`, `MessOut` or `TestMenu`, and 256 before `SystemIdText`: Sengoku 2
   starts with the same screens as on the original.
2. Hook it: change a `jmp` in the BIOS call table or a `jsr` in the code to your label. Keep every
   BIOS call slot at its address: games call `$C00402-$C004DA` directly.
3. `make custom SRC=mysrc` assembles your copy (`tools/custom_build.py`; `mysrc` itself is never changed),
   checks the size (128 KB) and that the BIOS call slots and the scale and sine tables are still where games
   expect them, and rewrites the checksum bytes
   `$C00080/$C00081`, without which the BIOS stops at boot with "SYSTEM ROM ERROR". The result is
   `build/custom/sp-s2.sp1`. (`make fixsum` does the same to `build/sp-s2.sp1`, built from `src/`, and the
   next `make` after a change in `src/` rebuilds it without the fix.)
4. Run it in MAME: replace `sp-s2.sp1` in a copy of `neogeo.zip` and start a game with `-bios euro`.
   MAME prints `sp-s2.sp1 WRONG CHECKSUMS` and still runs it (C: MAME 0.264). Example:
   `python3 tools/relocation_test.py build/reloc` builds `build/reloc/sp-s2.sp1`.
5. Hardware: program `build/custom/sp-s2.sp1` into a 27C1024 (byte order as on disk, already MAME/EPROM order)
   for socketed boards, or a flash adapter. Use a fast part (100 ns or better advised).

### Tables next to their code

**The limit.** Code added between a table and the instruction that reads it can put the table out of reach. The
source has 47 such reads, in the form `(Table,pc,d0.w)`. The 68000 keeps the distance of this form in one signed byte,
so the table must start at most 127 bytes after, or 128 before, the instruction's second word. `make custom`
stops with "out of reach, and this form has no longer one" and names the line.

**A few bytes fit.** What is left depends on the read: from 35 bytes (`MonitorModifyVramSteps`, `src/card.s`) to 123.
For example, 122 bytes just before `SystemModeTable` (`src/boot.s`) build and boot in MAME; 124 stop the
build (C).

**Why the tool does not repair it.** `(Label,pc)` has a longer form, `(Label).l`, but the 68000 has none for an
indexed read. It takes one more instruction and an address register that is free at that point, which
only the code around it tells.

**What to do instead:**

- Put the new code before or after the table and its reader together, or in the 52,480-byte gap at `$C04300`,
  called with `jsr (Label).l`. There is plenty of empty space, so this is rarely a problem.
- Or change the read by hand. When it loads an address register, that register can serve, and no other is needed:

  ```
  movea.l (SystemModeTable,pc,d0.w),a0   ->   lea     (SystemModeTable).l,a0
                                              movea.l (a0,d0.w),a0
  ```

  Otherwise take a register whose value is no longer needed: `lea (Table).l,a1`, then `move.b (a1,d0.w),d1`. With the
  first change and 4,096 bytes added before `SystemModeTable`, the BIOS starts Sengoku 2 with the same screens as the
  original (C: MAME, six pictures over 1,500 frames).

## 7. Screenshots in MAME (headless)

MAME 0.264 runs the BIOS without a screen; `tools/mame_run.lua` saves PNG frames. The BIOS set
(`neogeo.zip`, with a rebuilt `sp-s2.sp1` in it to test a build) and a game set you own go in a
ROM folder outside the repository:

```
mame <game> -bios euro -rompath mame/roms -cfg_directory mame/cfg_run1 -nvram_directory mame/nv_run1 \
     -snapshot_directory mame/snap -video none -sound none -nothrottle -skip_gameinfo \
     -autoboot_script tools/mame_run.lua
```

with, in the environment:

| Variables | Result |
|---|---|
| `MODE=boot LAST=1500 STEP=30` | boot sequence (`docs/boot_sequence.png`) |
| `MODE=dip LAST=800 STEP=40` | test mode main menu ("Setting Mode" DIP on) |
| `MODE=dip KEYS="420:P1 Down,440:P1 Down,460:P1 A"` | opens the third menu item (`docs/test_mode.png`) |
| `MODE=dip LAST=2400 KEYS="440:P1 A,600:1 Player Start,900:1 Player Start,..."` | hardware test, START steps to the next screen (`docs/hardware_test.png`) |

Give every run its own `-cfg_directory`: MAME saves the DIP switches there, and a later "normal" run
would start in test mode again. Without a cartridge, SP-S2 stops on a crosshatch after the boot tests
(C: seen in MAME); the boot animation and test mode need a game set.

### Memory card and hidden programs

- A blank card: the Lua line `manager.machine.images[":memcard"]:create("card.neo")` at the start of
  the autoboot script (the hardware test then shows MEMORY CARD TEST OK).
- `python3 tools/hidden_programs_test.py build/hidden` builds a BIOS where test-menu item 5 opens the
  unreferenced controller test and item 7 the memory card utility (MAME only).

### Card save and load with a game (Sengoku 2)

`tools/mame_bot_sengoku2.lua` plays: walk right, mash A towards both sides, continues with coins and
START, a MAME state every 1,200 frames. From a state in the second area, run it with `IDLE=1 NOCONT=1`
and tap `P1 Left` then `P1 A` while the SAVE prompt shows (`KEYS=` as in `mame_run.lua`): the game
saves SENGOKU2 SAVE DATA through CARD function 3. A new game with that card offers LOAD (YES is the
default, A loads). Load states with `-state_directory DIR -state NAME`.

### BIOS calls of a game (`tools/mame_bios_calls.sh`)

`tools/mame_bios_calls.sh GAME LAST [KEYS] [SHOTS]` runs a game under the debugger with breakpoints on
the BIOS call slots and SystemInt2 and a watchpoint on the timer IRQ enable, then prints each call
with its return address, first and last frame and count. Example, Football Frenzy taking the second
player's credit at 1P VS 2P:

```
MAME=/usr/games/mame MAME_ROMS=mame/roms tools/mame_bios_calls.sh fbfrenzy 2100 \
  "1500:Coin 1,1520:Coin 1,1700:1 Player Start,1900:P1 Down,2000:P1 A"
```

### Game survey (`tools/survey.py`)

`tools/survey.py run FOLDER [SET ...]` scans and runs the games of `survey/games.csv` found as `SET.zip` in
FOLDER (with `neogeo.zip`) and writes one log per game in `survey/logs/`; `tools/survey.py check` compares
the logs with the tables of `docs/games.md` (`make consistency` does it too). See `survey/README.md`.

```
MAME=/usr/games/mame python3 tools/survey.py run mame/roms garou kof98
```

### Smoke test (`make smoke`)

`make smoke` puts the four built ROMs into a temporary copy of `neogeo.zip` (under `build/`), runs
Sengoku 2 twice headless (boot, then the test mode with A on HARDWARE TEST) with `SHOTS=` frame lists
of `mame_run.lua`, and compares six screens with the pixel SHA-1 in `tests/smoke.csv`. The test menu
shows today's date, so that line is blacked out before hashing (the `mask` column). Same
`MAME` and `MAME_ROMS` as above; needs Pillow. After a deliberate change to what the screens show, look
at the pictures and run `python3 tools/smoke_test.py --update`.

## 8. Code coverage in MAME

```
MAME=/usr/games/mame MAME_ROMS=mame/roms tools/mame_coverage.sh boot sengoku2 LAST=1500
MAME=/usr/games/mame MAME_ROMS=mame/roms tools/mame_coverage.sh hw sengoku2 MODE=dip LAST=2300 \
     KEYS="440:P1 A,600:1 Player Start,900:1 Player Start,1200:1 Player Start"
python3 tools/coverage.py roms/sp-s2.sp1 coverage/*.txt
```

Each run writes the executed system ROM addresses to `coverage/NAME.txt` (a few KB; the full trace,
about 20,000 lines per frame, only passes through a pipe). `coverage.py` prints the share of traced code
that ran, executed addresses the tracer missed (add them to `tools/hints.txt` with the scenario as the
reason), the speculative entries that ran, and which scenarios use each BIOS call.

### Inputs (`tools/mame_inputs.lua`, used by `mame_run.lua` and `mame_trace.lua`)

| Variable | Meaning |
|---|---|
| `KEYS="420:P1 Down,600-700:P1 A"` | `F:` one-frame tap, `F-G:` held (A/B repeat), any MAME input name; `P1 Select` / `P2 Select` are emulated (MAME has no MVS SELECT input) |
| `DIPS="900:Free Play=0"` | set a DIP switch field at a frame (values as MAME lists them: 0 = on) |
| `MEMCARD=<file> MEMCARD_AT=<frame>` | insert a 2 KB memory card (created blank, or `MEMCARD_FROM=<file>` copied first) |
| `MEMCARD2=<file> MEMCARD2_AT=<frame>` | insert a second card later (after `MEMCARD_OUT`), e.g. for the card utility COPY |
| `MEMCARD_WP=1` | the card reads as write-protected (`REG_STATUS_B` bit 6 set through a read tap) |
| `CARD1M=<file>` | emulate a 1 Mbit 16-bit RAM card at `$800000` with memory taps (keep a `MEMCARD` inserted too) |
| `CARD1M_SPARSE=1` | the same card without address line A1 (`$800000` and `$800002` are one word): card type `$80` of `CardDetect` |
| `CARD1M_AT=<frame>` | install the emulated card only from that frame (a blank type `$80` card at power-on fails the boot card test) |
| `NVRAM_DIR=<dir>` (environment of `mame_coverage.sh`) | keep the backup RAM between runs |
| `BRAMLOG_DIR=<dir>` (environment of `mame_coverage.sh`) | no coverage: log every backup RAM read and write to `<dir>/NAME.csv` (address, r/w, pc, count; `BRAMLOG` of `mame_inputs.lua`); then `python3 tools/bram_access.py <dir>` writes `symbols/bram_access.csv` and `--md` the table of `docs/backup_ram.md` |

### Test mode scenarios

`tools/test_mode_scenarios.py list` shows the scenarios, `keys NAME` their inputs, `run NAME...` runs them
through `mame_coverage.sh`. `CARD_DIR` holds the card images and chained backup RAM;
`FORMATTED_CARD` is a card formatted by a game (the Sengoku 2 save of section 7) and
`PLAYED_NVRAM` a MAME nvram folder after a few played credits. The `card1m_*` scenarios pass their
backup RAM and 1M card from one to the next: run them in order.

### Faults, card errors and the debug monitor

`tools/fault_scenarios.py list | run NAME | shot NAME OUT.png`: boot errors faked by a breakpoint at
the compare that detects them, the all-DIPs RAM test loop, card errors (League Bowling) and the card
utility COPY (`HIDDEN_ROMS`: a ROM folder with the `hidden_programs_test.py` build; `SAVED_CARD`,
`FORMATTED_CARD`: card images). `tools/monitor_test.py OUT [illegal|address|privilege|trace|zerodiv|checksum|cardfill]`
builds a BIOS whose exception slots jump to the debug monitor (`checksum`: test-menu item 4 calls the
CHECKSUM_LOOP slot instead; `cardfill`: it jumps to CardFillTest, with a formatted card in the slot); put each `sp-s2.sp1` in a copy of `neogeo.zip` in `$MONITOR_ROMS/<name>/`
(with the game zip) for the `monitor_*` and `checksum_loop` scenarios. The `*_us_credit_down` scenarios
write 1 (USA) into BIOS_COUNTRY_CODE when the game copies it.

Two runs outside the coverage scripts: `tools/mame_prev_slot.lua` (MAME's `neogeo` MV-6 driver with three
cartridges, `-cart1 sengoku2 -cart2 lbowling -cart3 ridhero`: SELECT P2 on the title goes to the previous slot,
`PreviousSlot`) and `tools/mame_mahjong.lua` (`-cart1 mahretsu -ctrl1 mahjong`, hard DIP 3 on: the mahjong
key code of `ReadControllers` runs); the command lines are at the top of each file.

`DEBUG_CMDS` adds MAME debugger commands to a coverage run (several separated by `||`), for example a
breakpoint that changes a register to reach a path no game takes (README, SYSTEM_INT2), separated by
`||` (a single `|` is the OR operator inside a command). The program counter cannot be written (`pc` is
not a symbol): change a register or the flags (`sr=sr|4` sets Z) instead. To see what
games do with the timer interrupt and the vector switches, run a game with
`-debug -debugger none -log -autoboot_script tools/mame_watch_irq2.lua` and read `error.log`.

## 9. Commit

```
make source && make check && python3 tools/stats.py roms/sp-s2.sp1
git add -A && git commit
```

Update the README level table with the new counts in the same commit.
