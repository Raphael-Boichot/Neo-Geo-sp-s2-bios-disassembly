# Games and the BIOS

A system ROM only shows what it is for when games use it. This page collects what 145 games
do with it on SP-S2 (all scanned, 144 run: Pochi and Nyaa was only scanned): which BIOS calls they reference, which ones they really make in MAME, who takes
credits without the BIOS, who programs the timer interrupt, and the habits that give away a studio's
shared code. Four more sets carry their own system ROM and were only scanned (The Irritating Maze and
the Metal Slug 5, SvC Chaos and KOF 2003 JAMMA boards, [versions.md](versions.md)).

Tags as in [README.md](../README.md): **C** confirmed: read in the code or seen in MAME, the text says MAME when it ran; **I** inferred.

**On this page:** [how the survey was done](#how-the-survey-was-done) ·
[who takes the credit](#who-takes-the-credit) · [the timer interrupt](#the-timer-interrupt) ·
[HOW_TO_PLAY](#how_to_play) · [other habits](#other-habits) · [the game list](#the-games) ·
[BIOS call references per game](#bios-call-references-raw-address-matches)

## How the survey was done

- **Static scan.** `tools/scan_bios_calls.py` counts, as raw byte matches, the 32-bit addresses of the BIOS call slots
  (`$C00402-$C004DA`) in each program ROM: P1 (`.p1`, `.ep1`, or a name such as `zin-p1.bin` or
  `243-pg1.bin`) and the second bank P2 (`.p2`, `.sp2`, `243-pg2.bin`). A count is a reference (a `jsr`, `jmp`, `lea` or a
  pointer), not a call that runs; a match at an odd offset cannot be code and is data.
- **Encrypted sets.** Garou, Metal Slug 3 and 5, Matrimelee, Samurai Shodown V and V Special, SvC
  Chaos and The King of Fighters '98 to 2003 keep their program scrambled in the chips. MAME
  unscrambles it at load; `tools/mame_program.lua` saves that region and the same scan runs on it
  (`program` = `mame` in `survey/games.csv`). The same goes for the three JAMMA boards.
- **MAME runs.** `tools/mame_bios_calls.sh` plays a game for 6,000 frames (4 coins, P1 START, a P2
  START at frame 2,600, buttons) with breakpoints on the call slots and `SystemInt2` and a watchpoint
  on the timer enable bit of `REG_LSPCMODE`; it prints each call with its return address, frames and
  count. Specific choices (a versus mode, a P2 join) were replayed where the code showed a credit path.

- **Logs.** The runs were repeated on 2026-12-22 with the same inputs for every game, and the logs kept: one file per
  game in [`survey/logs/`](../survey/README.md) with the ROM's SHA-1, every offset of the scan and every call of the MAME run
  (148 of the 149 sets; The King of Fighters 2000, marked `missing` in `survey/games.csv`, was not at hand). All
  counts below agree with them (`make consistency` checks it). The findings on this page come from both surveys.
- **Set versions.** Shock Troopers is MAME's `shocktroa` (program `238-p1.p1`), Pochi and Nyaa `pnyaaa` and V-Liner
  `vliner6e`, which stays on its GAME CONFIG screen in the repeated run. The King of Fighters '99 is `kof99h` in the
  repeated run (NGH-2510, program `251-p1.p1`, `kc.neo-sma`): its counts are those of the first survey.

## Who takes the credit

On an MVS the BIOS normally takes a credit at START (docs/credits.md). Some games take it themselves
with CREDIT_CHECK then CREDIT_DOWN, after setting the player's byte of `BIOS_CREDIT_DEC1-4`. The patterns
seen (C, MAME, with the credit counter checked on screen where it shows):

| Pattern | Games | Evidence |
|---|---|---|
| every START, P1's and a P2 join | Aero Fighters 2, Aero Fighters 3, Pop 'n Bounce | CREDIT_DOWN the frame after each START; credits 04 -> 02 after two starts |
| the P2 join only | Karnov's Revenge, Zupapa! | P1's START through the BIOS, CREDIT_DOWN when P2 presses START mid-game; credits 04 -> 02 |
| P1's START, and the title screen running out with credits in | the Oshidashi Zentrix bootleg | CREDIT_DOWN (return `$05F116`) in the frame of P1's START, at 1,500 or at 1,700, and again when the title's TIME runs out (`survey/logs/zintrckb.txt`); the first survey also saw it at a P2 join |
| a two-player or versus mode chosen after a one-player START | King of the Monsters, King of the Monsters 2 (PLAYER1 PLAYER2 vs COMPUTER), Football Frenzy (1P VS 2P), Soccer Brawl (VS MODE), Baseball Stars 2 (1P VS 2P GAME), Quiz King of Fighters (the versus quiz) | the second player's credit |
| the game type chosen | League Bowling (after SELECT PLAY MODE) | scenario `lbowling_credit_down` |
| only with the US country code | Top Player's Golf, Baseball Stars Professional | they copy the country code at boot (Top Player's Golf the word `$10FD82` to `$1001F0`, Baseball Stars `$10FD83` to `$100006`); never with SP-S2 (Europe); with the code forced (scenarios `tpgolf_us_credit_down`, `bstars_us_credit_down`), START takes no credit and the game takes it when play begins (credits 07 -> 06) |

![CREDIT_DOWN called by King of the Monsters 2](credit_down_kotm2.png)

Soccer Brawl and Baseball Stars 2 hold the same 162-byte helper (at `$1033E` and `$1A4FC`): on an MVS
(`BIOS_MVS_FLAG`) CREDIT_CHECK for one player, CREDIT_DOWN, then that player's byte of
`BIOS_PLAYER_MOD1-4` set to 1. Magical Drop II, Magical Drop III and Windjammers (all three published by
Data East) have a pair of helpers 68 bytes apart that work on both machines: on an MVS CREDIT_CHECK
and CREDIT_DOWN, on an AES (`BIOS_MVS_FLAG` 0) 1 subtracted from the game's own BCD credit counters
(`$100206` / `$100207` in the Magical Drops).

**Present but not reached in the runs** (code read): 2020 Super Baseball (the credits of the players
not yet in), Andro Dunos, Ganryu (`$22DE` / `$22E8`, called through `lea $C00456,a6`), Gururin (in its
mode `$101300` = 2), the Magical Drops and Windjammers, Minnasanno Okagesamadesu and Bakatonosama
Mahjong Manyuki (their wrappers; the runs used a joystick, not the mahjong panel), Ninja Commando,
Over Top, Pleasure Goal, Pochi and Nyaa (not run at all), Pulstar, Strikers 1945 Plus, Tecmo World Soccer '96, and the World Heroes
games. **A wrapper nothing calls:** Blue's Journey (`$9872`), Magician Lord, Thrash Rally (`$A204`).
**No CREDIT_DOWN at all:** most games, among them every King of Fighters, Samurai Shodown, Metal Slug,
Art of Fighting and Fatal Fury.

## The timer interrupt

The LSPC timer raises the level 2 interrupt at a chosen pixel count: games use it for raster effects
(changing scroll, sprites or palettes part way down the screen). 22 games turn it on, each with its
own handler (C, MAME watchpoint on `REG_LSPCMODE` bit 4):

| When | Games |
|---|---|
| every frame of play | Galaxy Fight (from its banked code at `$2D486C`), Karnov's Revenge, Metal Slug 2 (`$5383E`), Bang Beads (from `$56DE`, its handler at `$2A4`), World Heroes, World Heroes 2, World Heroes 2 Jet |
| from START on | Thrash Rally (`$0830`), Neo Turf Masters |
| in the race | Neo Drift Out, Riding Hero (`$00D0`) |
| in the match | Neo-Geo Cup '98 (`$0A90`), Samurai Shodown III (`$0790`, `$0390`: some scenes only) |
| from the attract on | Zed Blade |
| in the attract only | Eight Man, Ghostlop, Power Spikes II, Spin Master, Street Hoop |
| in play (first survey) | Sengoku 2 (`$08D0`), Viewpoint (`$00D8`), Top Player's Golf (`$0F50`) |

Thrash Rally, World Heroes and World Heroes 2 (all ADK) copy their HBL handler to work RAM at
`$10EA00` and point their level 2 vector there.
Riding Hero, Neo-Geo Cup '98 and Samurai Shodown III were missed by the first survey, whose runs did not get
that far; the second one (`survey/logs/`) shows them.
None of these games calls HOW_TO_PLAY, so the system ROM's own `SystemInt2` (which acknowledges the
interrupt and turns the timer off, README, SYSTEM_INT2) never runs in any of them: it stays a safety
net (I).

## HOW_TO_PLAY

Three games call it, after START and with the timer off: NAM-1975, Mahjong Kyoretsuden and Baseball
Stars Professional. The BIOS animates the joystick and buttons; the captions come from the game.

![HOW_TO_PLAY in NAM-1975](how_to_play_nam1975.png)

Garou's single HOW_TO_PLAY and CHECKSUM_LOOP "references" are data: a table of the consecutive
addresses `$C0046C-$C0047E` (from `$494D92`). Garou never calls either in MAME.

## Other habits

- **Vector tables.** Every game holds `ENTRY_RESET` (its reset vector) and `SYSTEM_INT1` (VBlank).
  Most point their unused exception vectors at the BIOS slot `ExceptionReset` (`$C00426`). Thrash
  Rally points them at its own code; Ninja Master's and Over Top point vectors 35-62 at `ENTRY_RESET`;
  Street Hoop points vectors 32-63 at `SYSTEM_INT1`; Ninja Combat leaves them at `$FFFFFFFF`. The two
  mahjong games below point their level 2 vector at `ExceptionReset`: a timer interrupt would reset
  the board, and they never turn the timer on. King of the Monsters, Football Frenzy, Breakers,
  Breakers Revenge, Ghostlop, Real Bout Fatal Fury, Spin Master and Top Hunter hold `SYSTEM_INT1`
  twice. No game references SYSTEM_INT2, SETUP_CALENDAR, CHECKSUM_LOOP or CONTROLLER_SETUP.
- **Studio code.**
  - ADK (World Heroes 1, 2, 2 Jet and Perfect, Ninja Commando, Thrash Rally) reaches CREDIT_CHECK,
    CREDIT_DOWN, READ_CALENDAR, CARD and CARD_ERROR through a table of wrappers 12 bytes apart.
  - Minnasanno Okagesamadesu and Bakatonosama Mahjong Manyuki share their first 4 KB at about 93 %:
    the same wrapper table at `$1000` and MESS_OUT every frame from `$5F8`.
  - Blue's Journey, written in C, has one wrapper per BIOS call.
- **MESS_OUT every frame.** The BIOS text engine (fix layer command lists) is called every frame by
  the two mahjong games, Chibi Maruko-chan Deluxe Quiz, Galaxy Fight, Goal! Goal! Goal!, Karnov's Revenge, Metal Slug, Magical Drop II
  and III, Neo Mr. Do!, Neo Turf Masters, Nightmare in the Dark, Panic Bomber, Power Spikes II, Quiz
  Daisousa Sen, Stakes Winner, Viewpoint, Waku Waku 7, Windjammers, Zed Blade and Zupapa!.
- **Scale and sine tables.** 69 of the 145 games load the BIOS tables `ScaleTableA`, `ScaleTableB`
  or `AbsSineTable` with `lea $C02000` / `$C03000` / `$C04000` (`$C04200` too); the system ROMs never
  read them themselves ([versions.md](versions.md)).
- **Second banks.** 32 sets have a second program bank with no BIOS call in its code (the matches in
  Ninja Master's and Samurai Shodown IV are at odd offsets: data; Real Bout Fatal Fury 2 and Special
  carry copies of a program start, vector table and call stubs, the Special's with a NEO-GEO header:
  another build left in the chip, never run since vectors are read at `$000000` only, I). **The Last
  Blade 2** is the one game that calls the BIOS from its second bank: a second set of memory card
  routines at the end of P2 (`$3FEBC0-$3FECD2` in the chip: five CARD calls and one CARD_ERROR,
  `jsr $C00468` at even offsets; not run in MAME).
- **Betting games.** Jockey Grand Prix and V-Liner never call CREDIT_CHECK or CARD.
- **Credit display.** Blue's Journey calls CREDIT_CHECK every frame to show which player can start;
  Legend of Success Joe never calls it.
- **Notes on the scan.** The Last Resort prototype (`lresortp`) gives the same counts as the release.
  A 2 MB P1 is loaded by MAME second half first, so its header is at `$100000` in the file (KOF '94's
  level 2 vector is `$32C3A`; an early version of the scan read the wrong half).

## The games

By NGH number (`CART_NGH`, the BCD word at `$108` of the cartridge program header), with their MAME
set names:

| NGH | Game | MAME set | Used for |
|---|---|---|---|
| 001 | NAM-1975 | `nam1975` | HOW_TO_PLAY (also with the timer IRQ forced on), SYSTEM_INT2 check |
| 002 | Baseball Stars Professional | `bstars` | BIOS call scan, HOW_TO_PLAY and timer IRQ check, CREDIT_DOWN with the US country code (forced) |
| 003 | Top Player's Golf | `tpgolf` | BIOS call scan, timer IRQ check, soft DIP time field (test mode), CREDIT_DOWN with the US country code (forced) |
| 004 | Mahjong Kyoretsuden | `mahretsu` | BIOS call scan, HOW_TO_PLAY and timer IRQ check |
| 005 | Magician Lord | `maglord` | game start, CREDIT_DOWN wrapper, timer IRQ check |
| 006 | Riding Hero | `ridhero` | BIOS call scan, timer IRQ check, soft DIP time fields (test mode) |
| 007 | Alpha Mission II | `alpham2` | BIOS call scan, timer IRQ check, soft DIP count fields (test mode) |
| 008 | Jockey Grand Prix | `jockeygp` | BIOS call scan, timer IRQ check (a betting game: no CREDIT_CHECK, no CARD) |
| 009 | Ninja Combat | `ncombat` | BIOS call scan, timer IRQ check |
| 010 | Cyber-Lip | `cyberlip` | BIOS call scan, timer IRQ check |
| 011 | The Super Spy | `superspy` | BIOS call scan, timer IRQ check |
| 014 | Mutation Nation | `mutnat` | BIOS call scan, timer IRQ check |
| 016 | King of the Monsters | `kotm` | co-op mode: CREDIT_DOWN, BIOS call scan, timer IRQ check |
| 017 | Sengoku | `sengoku` | BIOS call scan, timer IRQ check |
| 018 | Burning Fight | `burningf` | BIOS call scan, timer IRQ check |
| 019 | League Bowling | `lbowling` | game type choice: CREDIT_DOWN, blank and write-protected card (CARD_ERROR), BIOS call scan, timer IRQ check |
| 020 | Ghost Pilots | `gpilots` | BIOS call scan, timer IRQ check |
| 021 | Puzzled / Joy Joy Kid | `joyjoy` | BIOS call scan, timer IRQ check |
| 022 | Blue's Journey | `bjourney` | BIOS call scan, timer IRQ check, CREDIT_CHECK every frame, unused CREDIT_DOWN wrapper |
| 023 | Quiz Daisousa Sen | `quizdais` | BIOS call scan, timer IRQ check |
| 024 | Last Resort | `lresort` | BIOS call scan, timer IRQ check |
| 024 | Last Resort (prototype) | `lresortp` | prototype in the `lresort` set (P ROM in two byte halves): BIOS call scan, timer IRQ check |
| 025 | Eight Man | `eightman` | BIOS call scan, timer IRQ check |
| 027 | Minnasanno Okagesamadesu | `minasan` | BIOS call scan, timer IRQ check (P1 holds the same 256 KB twice), wrapper table at `$1000` |
| 029 | Legend of Success Joe | `legendos` | BIOS call scan, timer IRQ check, CARD at the title |
| 030 | 2020 Super Baseball | `2020bb` | BIOS call scan, timer IRQ check, two-player join tried (CREDIT_DOWN not reached) |
| 031 | Soccer Brawl | `socbrawl` | BIOS call scan, timer IRQ check, VS MODE: CREDIT_DOWN |
| 032 | Robo Army | `roboarmy` | BIOS call scan, timer IRQ check |
| 033 | Fatal Fury | `fatfury1` | BIOS call scan, timer IRQ check |
| 036 | Bakatonosama Mahjong Manyuki | `bakatono` | BIOS call scan, timer IRQ check, wrapper table at `$1000` |
| 034 | Football Frenzy | `fbfrenzy` | BIOS call scan, timer IRQ check, 1P VS 2P: CREDIT_DOWN |
| 037 | Crossed Swords | `crsword` | BIOS call scan, timer IRQ check |
| 038 | Thrash Rally | `trally` | BIOS call scan, timer IRQ check (turns the timer IRQ on) |
| 039 | King of the Monsters 2 | `kotm2` | P2 join, continue, CREDIT_DOWN, timer IRQ check |
| 040 | Sengoku 2 | `sengoku2` | boot, every test-mode screen, 1M card format and save, hardware test, card save/load/delete (bot), NEO-CLN and N0O0G0O0 IDs, boot errors and debug monitor (forced), card utility COPY and controller test (test build), timer IRQ check |
| 041 | Baseball Stars 2 | `bstars2` | BIOS call scan, timer IRQ check, 1P VS 2P GAME: CREDIT_DOWN |
| 042 | Quiz Meitantei Neo & Geo | `quizdai2` | BIOS call scan, timer IRQ check |
| 043 | 3 Count Bout | `3countb` | BIOS call scan, timer IRQ check |
| 044 | Art of Fighting | `aof` | BIOS call scan, timer IRQ check |
| 045 | Samurai Shodown | `samsho` | BIOS call scan, timer IRQ check |
| 046 | Top Hunter | `tophuntr` | BIOS call scan, timer IRQ check |
| 047 | Fatal Fury 2 | `fatfury2` | BIOS call scan, timer IRQ check |
| 048 | Janshin Densetsu | `janshin` | BIOS call scan, timer IRQ check |
| 049 | Andro Dunos | `androdun` | BIOS call scan, timer IRQ check |
| 050 | Ninja Commando | `ncommand` | BIOS call scan, timer IRQ check |
| 051 | Viewpoint | `viewpoin` | BIOS call scan, timer IRQ check |
| 053 | World Heroes | `wh1` | BIOS call scan (its 1 MB program in two halves, `053-epr.p1` and `.p2`), timer IRQ check |
| 055 | The King of Fighters '94 | `kof94` | BIOS call scan, timer IRQ check |
| 056 | Art of Fighting 2 | `aof2` | BIOS call scan, timer IRQ check |
| 057 | World Heroes 2 | `wh2` | BIOS call scan, timer IRQ check |
| 058 | Fatal Fury Special | `fatfursp` | BIOS call scan, timer IRQ check |
| 059 | Savage Reign | `savagere` | BIOS call scan, timer IRQ check |
| 060 | Fight Fever | `fightfev` | BIOS call scan, timer IRQ check |
| 062 | Spin Master | `spinmast` | BIOS call scan, timer IRQ check (timer IRQ on in attract) |
| 063 | Samurai Shodown II | `samsho2` | BIOS call scan, timer IRQ check |
| 064 | World Heroes 2 Jet | `wh2j` | BIOS call scan, timer IRQ check |
| 065 | Windjammers | `wjammers` | BIOS call scan, timer IRQ check |
| 066 | Karnov's Revenge | `karnovr` | BIOS call scan, timer IRQ check (its own timer IRQ, every frame of play), P2 join: CREDIT_DOWN |
| 067 | Gururin | `gururin` | BIOS call scan, timer IRQ check |
| 068 | Power Spikes II | `pspikes2` | BIOS call scan, timer IRQ check (timer IRQ on in attract) |
| 069 | Fatal Fury 3 | `fatfury3` | BIOS call scan, timer IRQ check |
| 070 | Zupapa! | `zupapa` | BIOS call scan, timer IRQ check, P2 join: CREDIT_DOWN |
| 073 | Panic Bomber | `panicbom` | BIOS call scan, timer IRQ check |
| 075 | Aero Fighters 2 | `sonicwi2` | BIOS call scan, timer IRQ check, START and P2 join: CREDIT_DOWN |
| 076 | Zed Blade | `zedblade` | BIOS call scan, timer IRQ check (its own timer IRQ, every frame from the attract on) |
| 078 | Galaxy Fight | `galaxyfg` | BIOS call scan, timer IRQ check (its own timer IRQ, every frame of play) |
| 079 | Street Hoop | `strhoop` | BIOS call scan, timer IRQ check (timer IRQ on in attract) |
| 080 | Quiz King of Fighters | `quizkof` | BIOS call scan, timer IRQ check, VS quiz mode: CREDIT_DOWN |
| 082 | Double Dragon | `doubledr` | BIOS call scan, timer IRQ check |
| 083 | Puzzle Bobble | `pbobblen` | BIOS call scan, timer IRQ check (P1 named `d96-07.ep1`) |
| 084 | The King of Fighters '95 | `kof95` | BIOS call scan, timer IRQ check |
| 086 | Tecmo World Soccer '96 | `twsoc96` | BIOS call scan, timer IRQ check (the zip came as `tws96.zip`) |
| 087 | Samurai Shodown III | `samsho3` | BIOS call scan, timer IRQ check |
| 088 | Stakes Winner | `stakwin` | BIOS call scan, timer IRQ check |
| 089 | Pulstar | `pulstar` | BIOS call scan, timer IRQ check |
| 090 | World Heroes Perfect | `whp` | BIOS call scan, timer IRQ check |
| 092 | Kabuki Klash | `kabukikl` | BIOS call scan, timer IRQ check |
| 093 | Neo Bomberman | `neobombe` | BIOS call scan, timer IRQ check |
| 094 | Voltage Fighter Gowcaizer | `gowcaizr` | BIOS call scan, timer IRQ check |
| 095 | Real Bout Fatal Fury | `rbff1` | BIOS call scan, timer IRQ check |
| 096 | Art of Fighting 3 | `aof3` | BIOS call scan, timer IRQ check (second bank named `096-p2.sp2`) |
| 097 | Aero Fighters 3 | `sonicwi3` | BIOS call scan, timer IRQ check, START and P2 join: CREDIT_DOWN |
| 200 | Neo Turf Masters | `turfmast` | BIOS call scan, timer IRQ check (its own timer IRQ, from START on) |
| 201 | Metal Slug | `mslug` | BIOS call scan, timer IRQ check |
| 202 | Puzzle De Pon! | `puzzledp` | BIOS call scan, timer IRQ check |
| 206 | Chibi Maruko-chan Deluxe Quiz | `marukodq` | BIOS call scan, timer IRQ check |
| 207 | Neo Mr. Do! | `neomrdo` | BIOS call scan, timer IRQ check |
| 209 | Goal! Goal! Goal! | `goalx3` | BIOS call scan, timer IRQ check |
| 211 | Oshidashi Zentrix (bootleg) | `zintrckb` | BIOS call scan (P1 named `zin-p1.bin`), timer IRQ check, P1's START: CREDIT_DOWN |
| 212 | Over Top | `overtop` | BIOS call scan, timer IRQ check |
| 213 | Neo Drift Out | `neodrift` | BIOS call scan, timer IRQ check (its own timer IRQ, in the race) |
| 214 | The King of Fighters '96 | `kof96` | BIOS call scan, timer IRQ check |
| 216 | Kizuna Encounter | `kizuna` | BIOS call scan, timer IRQ check |
| 217 | Ninja Master's | `ninjamas` | BIOS call scan, timer IRQ check |
| 218 | Ragnagard | `ragnagrd` | BIOS call scan, timer IRQ check |
| 219 | Pleasure Goal | `pgoal` | BIOS call scan, timer IRQ check (its HBL handler and much of its code in the banked area at `$200000`) |
| 220 | Ironclad (prototype) | `ironclad` | BIOS call scan, timer IRQ check |
| 221 | Magical Drop II | `magdrop2` | BIOS call scan, timer IRQ check |
| 222 | Samurai Shodown IV | `samsho4` | BIOS call scan, timer IRQ check |
| 223 | Real Bout Fatal Fury Special | `rbffspec` | BIOS call scan, timer IRQ check |
| 224 | Twinkle Star Sprites | `twinspri` | BIOS call scan, timer IRQ check |
| 225 | Waku Waku 7 | `wakuwak7` | BIOS call scan, timer IRQ check |
| 227 | Stakes Winner 2 | `stakwin2` | BIOS call scan, timer IRQ check |
| 228 | Ghostlop (prototype) | `ghostlop` | BIOS call scan, timer IRQ check (timer IRQ on in attract) |
| 230 | Breakers | `breakers` | BIOS call scan, timer IRQ check |
| 231 | Money Puzzle Exchanger | `miexchng` | BIOS call scan, timer IRQ check |
| 232 | The King of Fighters '97 | `kof97` | BIOS call scan, timer IRQ check |
| 233 | Magical Drop III | `magdrop3` | BIOS call scan, timer IRQ check |
| 234 | The Last Blade | `lastblad` | BIOS call scan, timer IRQ check |
| 237 | Pop 'n Bounce | `popbounc` | BIOS call scan, timer IRQ check, START and P2 join: CREDIT_DOWN |
| 238 | Shock Troopers | `shocktroa` | BIOS call scan, timer IRQ check |
| 239 | Blazing Star | `blazstar` | BIOS call scan, timer IRQ check |
| 240 | Real Bout Fatal Fury 2 | `rbff2` | BIOS call scan, timer IRQ check |
| 241 | Metal Slug 2 | `mslug2` | BIOS call scan, timer IRQ check (its own timer IRQ, every frame of play) |
| 242 | The King of Fighters '98 | `kof98` | BIOS call scan, timer IRQ check; encrypted, scanned from MAME's decrypted program region |
| 243 | The Last Blade 2 | `lastbld2` | BIOS call scan, timer IRQ check (card code in its second bank) |
| 244 | Neo-Geo Cup '98 | `neocup98` | BIOS call scan, timer IRQ check |
| 246 | Shock Troopers: 2nd Squad | `shocktr2` | BIOS call scan, timer IRQ check |
| 248 | Puzzle Bobble 2 | `pbobbl2n` | BIOS call scan, timer IRQ check |
| 245 | Breakers Revenge | `breakrev` | BIOS call scan, timer IRQ check |
| 247 | Battle Flip Shot | `flipshot` | BIOS call scan, timer IRQ check |
| 249 | Captain Tomaday | `ctomaday` | BIOS call scan, timer IRQ check |
| 250 | Metal Slug X | `mslugx` | BIOS call scan, timer IRQ check |
| 251 | The King of Fighters '99 | `kof99h` | BIOS call scan, timer IRQ check; NEO-SMA encrypted, scanned from MAME's decrypted program region |
| 252 | Ganryu | `ganryu` | BIOS call scan, timer IRQ check |
| 253 | Garou: Mark of the Wolves | `garou` | BIOS call scan, timer IRQ check; program ROMs encrypted (NEO-SMA): scanned from MAME's decrypted program region |
| 254 | Strikers 1945 Plus | `s1945p` | BIOS call scan, timer IRQ check |
| 255 | Prehistoric Isle 2 | `preisle2` | BIOS call scan, timer IRQ check |
| 256 | Metal Slug 3 | `mslug3` | BIOS call scan, timer IRQ check; NEO-SMA encrypted, scanned from MAME's decrypted program region |
| 257 | The King of Fighters 2000 | `kof2000` | BIOS call scan, timer IRQ check; NEO-SMA encrypted, scanned from MAME's decrypted program region |
| 259 | Bang Beads | `bangbead` | BIOS call scan, timer IRQ check (its own timer IRQ, every frame of play) |
| 260 | Nightmare in the Dark | `nitd` | BIOS call scan, timer IRQ check |
| 261 | Sengoku 3 | `sengoku3` | BIOS call scan, timer IRQ check |
| 262 | The King of Fighters 2001 | `kof2001` | BIOS call scan (from MAME's program region), timer IRQ check |
| 263 | Metal Slug 4 | `mslug4` | BIOS call scan, timer IRQ check |
| 264 | Rage of the Dragons | `rotd` | BIOS call scan, timer IRQ check |
| 265 | The King of Fighters 2002 | `kof2002` | BIOS call scan, timer IRQ check; encrypted, scanned from MAME's decrypted program region |
| 266 | Matrimelee | `matrim` | BIOS call scan, timer IRQ check; encrypted second bank, scanned from MAME's decrypted program region |
| 267 | Pochi and Nyaa | `pnyaaa` | BIOS call scan only (MAME's second set, program `267-p1.p1`) |
| 268 | Metal Slug 5 | `mslug5` | BIOS call scan, timer IRQ check; encrypted, scanned from MAME's decrypted program region |
| 270 | Samurai Shodown V | `samsho5` | BIOS call scan, timer IRQ check; encrypted, scanned from MAME's decrypted program region |
| 271 | The King of Fighters 2003 | `kof2003` | BIOS call scan, timer IRQ check; encrypted, scanned from MAME's decrypted program region |
| 271 | The King of Fighters 2003 (JAMMA PCB) | `kf2k3pcb` | BIOS call scan of the decrypted program only: the board runs its own encrypted system ROM `spj.sp1` (docs/versions.md) |
| 272 | Samurai Shodown V Special | `samsh5sp` | BIOS call scan, timer IRQ check; encrypted, scanned from MAME's decrypted program region |
| 268 | Metal Slug 5 (JAMMA PCB) | `ms5pcb` | BIOS call scan of the decrypted program only: the board runs its own system ROM `sp-4x.sp1` (docs/versions.md) |
| 269 | SvC Chaos | `svc` | BIOS call scan, timer IRQ check; encrypted, scanned from MAME's decrypted program region |
| 269 | SvC Chaos (JAMMA PCB) | `svcpcb` | BIOS call scan of the decrypted program only: the board runs the same `sp-4x.sp1` as the Metal Slug 5 PCB |
| 236 | The Irritating Maze | `irrmaze` | BIOS call scan only: it runs on its own system ROM `236-bios.sp1` (docs/versions.md) |
| - | (no cartridge) | `neogeo` | 1M card recovery (Service held at power-on), hardware test crosshatch |
| 3E7 | V-Liner (the header NGH is not BCD) | `vliner6e` | BIOS call scan, timer IRQ check (a betting game: no CREDIT_CHECK, no CARD) |

## BIOS call references (raw address matches)

Each number is how many times the 32-bit address of that call slot appears in the program ROM (P1,
plus P2 where the row says so; the decrypted region for the encrypted sets). It is a raw byte match,
not a decoded call: it counts `jsr`/`jmp`/`lea` operands, wrapper tables and pointers, and could count
an even-offset data constant that happens to hold the address; matches at odd offsets cannot be code
and are noted in the row. What really ran is the MAME evidence: the CREDIT_DOWN column says which ran,
and the sections above give the calls seen with `tools/mame_bios_calls.sh`.

| NGH | Game | SYSTEM_RETURN | SYSTEM_IO | CREDIT_CHECK | CREDIT_DOWN | READ_CALENDAR | CARD | CARD_ERROR | HOW_TO_PLAY | FIX_CLEAR | LSP_1ST | MESS_OUT |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 001 | NAM-1975 | 7 | 1 | 6 | 0 | 0 | 3 | 2 | 1 (ran in MAME) | 2 | 2 | 0 |
| 002 | Baseball Stars Professional | 6 | 1 | 3 | 1 | 0 | 7 | 1 | 1 (ran in MAME) | 0 | 0 | 0 |
| 003 | Top Player's Golf | 6 | 1 | 2 | 1 | 0 | 10 | 4 | 0 | 0 | 0 | 0 |
| 004 | Mahjong Kyoretsuden | 4 | 1 | 2 | 0 | 0 | 3 | 2 | 1 (ran in MAME) | 0 | 0 | 0 |
| 005 | Magician Lord | 5 | 3 | 1 | 1 (unused wrapper) | 1 | 1 | 1 | 0 | 0 | 0 | 0 |
| 006 | Riding Hero | 9 | 1 | 2 | 0 | 0 | 7 | 3 | 0 | 0 | 0 | 0 |
| 007 | Alpha Mission II | 4 | 1 | 4 | 0 | 0 | 4 | 2 | 0 | 0 | 6 | 0 |
| 008 | Jockey Grand Prix | 2 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 21 | 8 | 0 |
| 009 | Ninja Combat | 4 | 1 | 2 | 0 | 1 | 2 | 2 | 0 | 2 | 0 | 0 |
| 010 | Cyber-Lip | 4 | 1 | 1 | 0 | 0 | 3 | 1 | 0 | 0 | 0 | 0 |
| 011 | The Super Spy | 4 | 1 | 1 | 0 | 0 | 6 | 2 | 0 | 0 | 0 | 0 |
| 014 | Mutation Nation | 4 | 3 | 2 | 0 | 0 | 7 | 2 | 0 | 1 | 0 | 0 |
| 016 | King of the Monsters | 3 | 1 | 8 | 4 (ran in MAME) | 0 | 6 | 2 | 0 | 0 | 0 | 0 |
| 017 | Sengoku | 2 | 1 | 2 | 0 | 0 | 7 | 1 | 0 | 0 | 0 | 0 |
| 018 | Burning Fight | 3 | 1 | 2 | 0 | 0 | 6 | 5 | 0 | 3 | 2 | 0 |
| 019 | League Bowling | 2 | 1 | 3 | 1 (ran in MAME) | 0 | 7 | 3 | 0 | 13 | 0 | 0 |
| 020 | Ghost Pilots | 4 | 1 | 3 | 0 | 2 | 4 | 2 | 0 | 1 | 1 | 0 |
| 021 | Puzzled / Joy Joy Kid | 3 | 1 | 1 | 0 | 0 | 6 | 0 | 0 | 5 | 0 | 2 |
| 022 | Blue's Journey | 5 | 2 | 1 | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 0 |
| 023 | Quiz Daisousa Sen | 2 | 1 | 3 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 1 |
| 024 | Last Resort | 3 | 1 | 7 | 0 | 0 | 3 | 1 | 0 | 0 | 0 | 0 |
| 024 | Last Resort (prototype) | 3 | 1 | 7 | 0 | 0 | 3 | 1 | 0 | 0 | 0 | 0 |
| 025 | Eight Man | 4 | 1 | 3 | 0 | 0 | 3 | 1 | 0 | 0 | 1 | 0 |
| 027 | Minnasanno Okagesamadesu (one copy of its doubled P1) | 4 | 2 | 1 | 1 (through its wrapper) | 1 | 1 | 1 | 0 | 1 | 1 | 2 |
| 029 | Legend of Success Joe | 4 | 1 | 0 | 0 | 0 | 10 | 6 | 0 | 0 | 0 | 0 |
| 030 | 2020 Super Baseball | 6 | 1 | 4 | 1 | 0 | 2 | 1 | 0 | 1 | 0 | 0 |
| 031 | Soccer Brawl | 4 | 1 | 2 | 2 (ran in MAME) | 0 | 4 | 1 | 0 | 34 | 0 | 0 |
| 032 | Robo Army | 6 | 1 | 2 | 0 | 0 | 3 | 2 | 0 | 0 | 0 | 0 |
| 033 | Fatal Fury | 3 | 1 | 2 | 0 | 1 | 5 | 4 | 0 | 0 | 0 | 0 |
| 034 | Football Frenzy | 5 | 1 | 3 | 1 (ran in MAME) | 0 | 6 | 2 | 0 | 4 | 1 | 0 |
| 036 | Bakatonosama Mahjong Manyuki | 5 | 2 | 1 | 1 (through its wrapper) | 1 | 1 | 1 | 0 | 1 | 1 | 2 |
| 037 | Crossed Swords | 6 | 3 | 2 | 0 | 0 | 2 | 2 | 0 | 3 | 1 | 0 |
| 038 | Thrash Rally | 5 | 5 | 1 | 1 (unused wrapper) | 3 | 6 | 1 | 0 | 0 | 0 | 0 |
| 039 | King of the Monsters 2 | 2 | 1 | 7 | 1 (ran in MAME) | 0 | 6 | 1 | 0 | 0 | 14 | 0 |
| 040 | Sengoku 2 | 5 | 1 | 1 | 0 | 0 | 7 | 1 | 0 | 0 | 0 | 0 |
| 041 | Baseball Stars 2 | 4 | 1 | 6 | 2 (ran in MAME) | 0 | 3 | 1 | 0 | 1 | 0 | 0 |
| 042 | Quiz Meitantei Neo & Geo | 4 | 1 | 3 | 0 | 0 | 3 | 1 | 0 | 0 | 1 | 0 |
| 043 | 3 Count Bout | 2 | 1 | 4 | 0 | 0 | 4 | 1 | 0 | 0 | 0 | 0 |
| 044 | Art of Fighting | 4 | 1 | 2 | 0 | 2 | 3 | 1 | 0 | 0 | 0 | 0 |
| 045 | Samurai Shodown | 3 | 1 | 3 | 0 | 0 | 3 | 1 | 0 | 0 | 1 | 0 |
| 046 | Top Hunter | 5 | 1 | 6 | 0 | 0 | 8 | 1 | 0 | 1 | 0 | 1 |
| 047 | Fatal Fury 2 | 4 | 1 | 2 | 0 | 6 | 5 | 1 | 0 | 0 | 0 | 0 |
| 048 | Janshin Densetsu | 7 | 3 | 2 | 0 | 0 | 6 | 1 | 0 | 1 | 0 | 0 |
| 049 | Andro Dunos | 6 | 1 | 2 | 1 | 0 | 4 | 1 | 0 | 0 | 0 | 0 |
| 050 | Ninja Commando | 4 | 4 | 1 | 1 (not reached) | 1 | 1 | 1 | 0 | 0 | 0 | 0 |
| 051 | Viewpoint | 4 | 2 | 2 | 0 | 0 | 1 | 1 | 0 | 1 | 0 | 2 |
| 053 | World Heroes (both halves) | 3 | 4 | 1 | 1 (wrapper, not reached) | 1 | 1 | 1 | 0 | 0 | 0 | 0 |
| 055 | The King of Fighters '94 | 7 | 1 | 2 | 0 | 0 | 1 | 1 | 0 | 0 | 33 | 0 |
| 056 | Art of Fighting 2 | 4 | 1 | 2 | 0 | 2 | 4 | 1 | 0 | 0 | 0 | 0 |
| 057 | World Heroes 2 | 1 | 4 | 1 | 1 (wrapper, not reached) | 1 | 1 | 1 | 0 | 0 | 0 | 0 |
| 058 | Fatal Fury Special | 4 | 1 | 2 | 0 | 1 | 5 | 1 | 0 | 0 | 0 | 0 |
| 059 | Savage Reign | 4 | 1 | 3 | 0 | 0 | 7 | 1 | 0 | 0 | 6 | 0 |
| 060 | Fight Fever | 5 | 2 | 5 | 0 | 0 | 6 | 4 | 0 | 40 | 40 | 0 |
| 062 | Spin Master | 4 | 1 | 1 | 0 | 1 | 5 | 3 | 0 | 0 | 0 | 0 |
| 063 | Samurai Shodown II | 3 | 1 | 6 | 0 | 2 | 3 | 1 | 0 | 0 | 1 | 0 |
| 064 | World Heroes 2 Jet | 1 | 4 | 1 | 1 (wrapper, not reached) | 1 | 1 | 1 | 0 | 0 | 0 | 0 |
| 065 | Windjammers | 4 | 1 | 7 | 2 (not reached) | 2 | 8 | 6 | 0 | 10 | 3 | 4 |
| 066 | Karnov's Revenge | 4 | 1 | 3 | 1 (ran in MAME) | 0 | 6 | 4 | 0 | 13 | 2 | 1 |
| 067 | Gururin | 5 | 1 | 5 | 2 | 0 | 6 | 2 | 0 | 18 | 4 | 0 |
| 068 | Power Spikes II | 1 | 1 | 4 | 0 | 0 | 1 | 1 | 0 | 2 | 1 | 1 |
| 069 | Fatal Fury 3 | 4 | 1 | 1 | 0 | 1 | 5 | 1 | 0 | 0 | 0 | 0 |
| 070 | Zupapa! | 6 | 1 | 5 | 1 (ran in MAME) | 1 | 3 | 3 | 0 | 1 | 1 | 1 |
| 073 | Panic Bomber | 7 | 1 | 4 | 0 | 1 | 6 | 1 | 0 | 2 | 2 | 1 |
| 075 | Aero Fighters 2 | 4 | 1 | 18 | 9 (ran in MAME) | 0 | 8 | 3 | 0 | 1 | 0 | 0 |
| 076 | Zed Blade | 4 | 1 | 7 | 0 | 0 | 6 | 2 | 0 | 1 | 1 | 1 |
| 078 | Galaxy Fight | 2 | 1 | 1 | 0 | 1 | 1 | 1 | 0 | 0 | 0 | 1 |
| 079 | Street Hoop | 4 | 1 | 1 | 0 | 0 | 7 | 2 | 0 | 0 | 0 | 0 |
| 080 | Quiz King of Fighters | 6 | 1 | 6 | 1 (ran in MAME) | 2 | 4 | 2 | 0 | 37 | 33 | 0 |
| 082 | Double Dragon | 9 | 1 | 1 | 0 | 1 | 3 | 2 | 0 | 0 | 0 | 0 |
| 083 | Puzzle Bobble | 3 | 2 | 1 | 0 | 0 | 10 | 1 | 0 | 0 | 0 | 1 |
| 084 | The King of Fighters '95 | 7 | 1 | 2 | 0 | 0 | 1 | 1 | 0 | 0 | 25 | 0 |
| 086 | Tecmo World Soccer '96 | 2 | 1 | 4 | 1 (not reached) | 0 | 5 | 2 | 0 | 0 | 0 | 2 |
| 087 | Samurai Shodown III | 3 | 1 | 4 | 0 | 1 | 6 | 1 | 0 | 0 | 5 | 0 |
| 088 | Stakes Winner | 5 | 1 | 7 | 0 | 0 | 6 | 1 | 0 | 3 | 3 | 1 |
| 089 | Pulstar | 6 | 1 | 4 | 1 (not reached) | 0 | 10 | 9 | 0 | 0 | 1 | 0 |
| 090 | World Heroes Perfect | 1 | 1 | 1 | 1 (wrapper, not reached) | 1 | 1 | 1 | 0 | 0 | 0 | 0 |
| 092 | Kabuki Klash | 3 | 1 | 2 | 0 | 0 | 5 | 1 | 0 | 0 | 0 | 0 |
| 093 | Neo Bomberman | 16 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| 094 | Voltage Fighter Gowcaizer | 6 | 2 | 2 | 0 | 0 | 8 | 3 | 0 | 0 | 0 | 0 |
| 095 | Real Bout Fatal Fury | 4 | 1 | 1 | 0 | 0 | 5 | 1 | 0 | 0 | 0 | 0 |
| 096 | Art of Fighting 3 | 3 | 1 | 5 | 0 | 4 | 10 | 2 | 0 | 0 | 0 | 0 |
| 097 | Aero Fighters 3 | 4 | 1 | 19 | 9 (ran in MAME) | 2 | 8 | 3 | 0 | 1 | 0 | 0 |
| 200 | Neo Turf Masters | 4 | 1 | 3 | 0 | 0 | 3 | 1 | 0 | 1 | 0 | 1 |
| 201 | Metal Slug | 1 | 1 | 2 | 0 | 0 | 3 | 1 | 0 | 24 | 0 | 1 |
| 202 | Puzzle De Pon! | 6 | 1 | 1 | 0 | 0 | 4 | 1 | 0 | 17 | 8 | 0 |
| 206 | Chibi Maruko-chan Deluxe Quiz | 4 | 1 | 2 | 0 | 0 | 1 | 1 | 0 | 5 | 2 | 1 |
| 207 | Neo Mr. Do! | 4 | 1 | 4 | 0 | 0 | 1 | 1 | 0 | 1 | 1 | 1 |
| 209 | Goal! Goal! Goal! | 4 | 1 | 5 | 0 | 0 | 9 | 4 | 0 | 4 | 8 | 1 |
| 211 | Oshidashi Zentrix (bootleg; its wrapper table is there twice) | 2 | 2 | 8 | 5 (ran in MAME) | 2 | 10 | 4 | 0 | 0 | 0 | 0 |
| 212 | Over Top | 1 | 2 | 1 | 1 (not reached) | 3 | 1 | 1 | 0 | 0 | 0 | 0 |
| 213 | Neo Drift Out | 4 | 1 | 2 | 0 | 0 | 4 | 1 | 0 | 1 | 2 | 0 |
| 214 | The King of Fighters '96 | 8 | 1 | 2 | 0 | 0 | 1 | 1 | 0 | 2 | 33 | 0 |
| 216 | Kizuna Encounter | 4 | 1 | 3 | 0 | 0 | 7 | 1 | 0 | 0 | 5 | 0 |
| 217 | Ninja Master's | 4 | 2 | 1 | 0 | 0 | 4 | 1 | 0 | 0 | 0 | 0 |
| 218 | Ragnagard | 3 | 1 | 1 | 0 | 0 | 4 | 2 | 0 | 1 | 11 | 0 |
| 219 | Pleasure Goal | 8 | 1 | 6 | 1 (not reached) | 1 | 4 | 2 | 0 | 3 | 41 | 0 |
| 220 | Ironclad (prototype) | 3 | 1 | 3 | 0 | 1 | 4 | 2 | 0 | 1 | 12 | 0 |
| 221 | Magical Drop II | 4 | 1 | 7 | 2 | 0 | 8 | 6 | 0 | 7 | 3 | 2 |
| 222 | Samurai Shodown IV | 3 | 1 | 1 | 0 | 0 | 5 | 1 | 0 | 0 | 3 | 0 |
| 223 | Real Bout Fatal Fury Special | 4 | 1 | 1 | 0 | 0 | 5 | 1 | 0 | 0 | 0 | 0 |
| 224 | Twinkle Star Sprites | 4 | 2 | 1 | 0 | 2 | 6 | 2 | 0 | 0 | 0 | 0 |
| 225 | Waku Waku 7 | 2 | 1 | 1 | 0 | 1 | 1 | 1 | 0 | 0 | 0 | 1 |
| 227 | Stakes Winner 2 | 4 | 1 | 1 | 0 | 0 | 5 | 2 | 0 | 1 | 2 | 0 |
| 228 | Ghostlop (prototype) | 4 | 1 | 1 | 0 | 0 | 6 | 2 | 0 | 0 | 1 | 0 |
| 230 | Breakers | 3 | 3 | 1 | 0 | 0 | 4 | 1 | 0 | 0 | 0 | 3 |
| 231 | Money Puzzle Exchanger | 4 | 2 | 2 | 0 | 1 | 8 | 3 | 0 | 0 | 0 | 0 |
| 232 | The King of Fighters '97 | 8 | 1 | 2 | 0 | 0 | 1 | 1 | 0 | 2 | 33 | 0 |
| 233 | Magical Drop III | 4 | 1 | 7 | 2 | 1 | 8 | 6 | 0 | 5 | 2 | 2 |
| 234 | The Last Blade | 7 | 1 | 3 | 0 | 0 | 7 | 1 | 0 | 0 | 3 | 0 |
| 237 | Pop 'n Bounce | 6 | 1 | 11 | 7 (ran in MAME) | 0 | 0 | 0 | 0 | 3 | 0 | 0 |
| 238 | Shock Troopers | 3 | 1 | 3 | 0 | 1 | 0 | 0 | 0 | 1 | 13 | 0 |
| 239 | Blazing Star | 7 | 1 | 5 | 0 | 1 | 7 | 6 | 0 | 0 | 3 | 0 |
| 240 | Real Bout Fatal Fury 2 | 4 | 1 | 1 | 0 | 0 | 5 | 1 | 0 | 1 | 1 | 2 |
| 241 | Metal Slug 2 | 6 | 1 | 1 | 0 | 0 | 5 | 2 | 0 | 0 | 0 | 0 |
| 242 | The King of Fighters '98 (decrypted) | 7 | 1 | 2 | 0 | 1 | 1 | 1 | 0 | 4 | 33 | 2 |
| 243 | The Last Blade 2 (P1 + P2: CARD 5 + 5, CARD_ERROR 1 + 1) | 6 | 1 | 3 | 0 | 1 | 10 | 2 | 0 | 2 | 4 | 2 |
| 244 | Neo-Geo Cup '98 | 4 | 1 | 1 | 0 | 0 | 5 | 1 | 0 | 2 | 13 | 2 |
| 246 | Shock Troopers: 2nd Squad | 5 | 1 | 4 | 0 | 1 | 0 | 0 | 0 | 4 | 14 | 2 |
| 248 | Puzzle Bobble 2 | 4 | 2 | 6 | 0 | 0 | 0 | 0 | 0 | 6 | 1 | 2 |
| 245 | Breakers Revenge | 3 | 3 | 1 | 0 | 0 | 4 | 1 | 0 | 2 | 1 | 3 |
| 247 | Battle Flip Shot | 4 | 1 | 2 | 0 | 0 | 4 | 1 | 0 | 4 | 21 | 2 |
| 249 | Captain Tomaday | 5 | 1 | 3 | 0 | 0 | 5 | 1 | 0 | 3 | 10 | 2 |
| 250 | Metal Slug X | 7 | 1 | 1 | 0 | 0 | 8 | 1 | 0 | 2 | 1 | 2 |
| 251 | The King of Fighters '99 (decrypted) | 6 | 1 | 2 | 0 | 0 | 1 | 1 | 0 | 6 | 41 | 2 |
| 252 | Ganryu | 4 | 1 | 2 | 1 | 0 | 4 | 2 | 0 | 3 | 4 | 2 |
| 253 | Garou: Mark of the Wolves (decrypted) | 6 | 1 | 7 | 0 | 0 | 6 | 4 | 0 (1 in data) | 2 | 0 | 2 |
| 254 | Strikers 1945 Plus | 2 | 1 | 1 | 1 (not reached) | 0 | 1 | 1 | 0 | 2 | 1 | 0 |
| 255 | Prehistoric Isle 2 | 5 | 1 | 8 | 0 | 1 | 1 | 1 | 0 | 4 | 2 | 2 |
| 256 | Metal Slug 3 (decrypted; the region holds the vector table twice, so some counts include a copy) | 17 | 2 | 1 | 0 | 0 | 12 | 2 | 0 | 1 | 0 | 0 |
| 257 | The King of Fighters 2000 (decrypted) | 6 | 1 | 2 | 0 | 1 | 1 | 1 | 0 | 5 | 45 | 0 |
| 259 | Bang Beads | 5 | 1 | 3 | 0 | 0 | 5 | 1 | 0 | 3 | 2 | 2 |
| 260 | Nightmare in the Dark | 7 | 1 | 6 | 0 | 1 | 11 | 2 | 0 | 4 | 3 | 1 |
| 261 | Sengoku 3 | 3 | 1 | 1 | 0 | 1 | 6 | 2 | 0 | 1 | 0 | 0 |
| 262 | The King of Fighters 2001 (program region) | 6 | 1 | 2 | 0 | 2 | 1 | 1 | 0 | 12 | 47 | 2 |
| 263 | Metal Slug 4 | 11 | 1 | 1 | 0 | 1 | 8 | 1 | 0 | 1 | 0 | 0 |
| 264 | Rage of the Dragons | 6 | 1 | 1 | 0 | 1 | 0 | 0 | 0 | 1 | 0 | 0 |
| 265 | The King of Fighters 2002 (decrypted) | 5 | 1 | 2 | 0 | 2 | 1 | 1 | 0 | 4 | 47 | 2 |
| 266 | Matrimelee (decrypted) | 3 | 1 | 1 | 0 | 1 | 12 | 4 | 0 | 1 | 0 | 0 |
| 267 | Pochi and Nyaa | 4 | 1 | 9 | 3 (not run) | 0 | 0 | 0 | 0 | 19 | 20 | 0 |
| 268 | Metal Slug 5 (decrypted; the JAMMA PCB program gives the same counts) | 11 | 1 | 1 | 0 | 1 | 8 | 1 | 0 | 1 | 0 | 0 |
| 269 | SvC Chaos (decrypted; the JAMMA PCB program gives the same counts) | 6 | 1 | 2 | 0 | 0 | 1 | 1 | 0 | 3 | 38 | 2 |
| 270 | Samurai Shodown V (decrypted; 2 more CREDIT_CHECK matches at odd offsets, data) | 3 | 1 | 1 | 0 | 0 | 5 | 1 | 0 | 2 | 4 | 2 |
| 271 | The King of Fighters 2003 (decrypted; the JAMMA PCB program gives the same counts) | 4 | 1 | 1 | 0 | 0 | 4 | 1 | 0 | 0 | 5 | 0 |
| 272 | Samurai Shodown V Special (decrypted; 6 CHECKSUM_LOOP and 2 more CARD matches at odd offsets, data) | 3 | 1 | 1 | 0 | 0 | 5 | 1 | 0 | 2 | 4 | 2 |
| 236 | The Irritating Maze (its own system ROM) | 5 | 1 | 7 | 0 | 1 | 0 | 0 | 0 | 46 | 37 | 0 |
| 3E7 | V-Liner | 2 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |

## Sources

`tools/scan_bios_calls.py`, `tools/mame_bios_calls.sh`, `tools/mame_watch_irq2.lua`, the coverage
scenarios of `tools/fault_scenarios.py` (`lbowling_credit_down`, `kotm_coop_credit_down`,
`kotm2_coop_credit_down`, `tpgolf_us_credit_down`, `bstars_us_credit_down`); MAME 0.264 with SP-S2.
