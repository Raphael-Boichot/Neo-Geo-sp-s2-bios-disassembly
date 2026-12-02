# Backup RAM

The 64 KB backup RAM at `$D00000` (battery-backed on the MVS board) as SP-S2 uses it: the map, the
record layouts, the defaults written by a clear, and per variable the routines that wrote and read it
in 38 MAME runs. Tags as in [README.md](../README.md): **C** confirmed: read in the code or seen in MAME, the text says MAME when it ran, **I** inferred.

## Map

It holds the board's settings, its counters and up to 8 games (a game index per slot, `SlotTable`).
Names in `symbols/ram.csv`; the code reaches the upper half through a4 = `$D08000` (`BramA4Base`), written `(NAME-A4_BASE,a4)`.

| Address | Size | Content |
|---|---|---|
| `$D00000` | `$10` | start of the RAM test area (`BackupRamStart`) |
| `$D00010` | `$10` | `BackupRamSignature` (BACKUP RAM OK !): wrong at power-on = `ClearBackupRam`, which zeroes all 64 KB and writes the defaults |
| `$D00020-$D00035` | | coin inputs (previous, current, new), coins toward a credit, coin counter pulses, `Credits` (BCD), `Credits2` |
| `$D00036-$D00039` | | 2 bytes cleared with the coin block and never read, `CoinCounterPulse`, `CoinCounterIndex` |
| `$D0003A-$D0003D` | 4 | coin rates: `Coin1Coins`, `Coin1Credits`, `Coin2Coins`, `Coin2Credits` |
| `$D0003E-$D00041` | 4 | set to 1, 1, 1, 3 by `ClearBackupRam`, never read by SP-S2 (only US Ver. 2 points a3 at `$D0003E`, in its old-style cabinet page: maybe a third and fourth coin slot, I) |
| `$D00042-$D00047` | | cabinet settings: game select, start compulsion (flag, seconds, frames), `DemoSoundOff`; `SlotCount` |
| `$D00048-$D0005D` | | play time (seconds long, frames), `EyecatchSlot`, the software clock (hour x 4, minute, second, frames) |
| `$D0005E-$D00061` | 2 x 2 | `NeoClnSlot`, `SlotNumberMode` (words: cartridge ID cases) |
| `$D00104-$D00123` | | `LastBootDate` (year, month, day, weekday: BCD), `CurrentSlot`, `BookSlot`, book keeping pointers (today, month, game), day indexes |
| `$D00124` | 8 x 4 | `SlotTable`: per slot, the NGH (word) and the settings index (word); the date of each entry at +`$20` (year, month, day, weekday) |
| `$D00164` | 8 x 8 | `RemovedGames`: NGH, index, date of games no longer in a slot |
| `$D001A4-$D001B1` | | game book keeping pointers, `CodeNumber` (long), `CabinetNumber` (word) |
| `$D00200` | 8 x 4 | `BookGameDayCount`: days each game spent in a slot |
| `$D00220` | 8 x `$10` | `GameSoftDips`: soft DIP settings per game |
| `$D002A0` | 8 x `$10` | `GameNames`: game name per game |
| `$D00320` | 8 x `$1000` | `GameBackupData`: copy of each game's own backup area (`CART_BACKUP_PTR`) |
| `$D08320` | 8 x `$240` | `BookGameDays`: 36 daily records per game |
| `$D09520` | 8 x `$C0` | `BookGameMonths`: 12 monthly records per game |
| `$D09B20` | 8 x `$10` | `BookGameTotals` |
| `$D09BA0` | `$240` | `BookCoinDays`: CABINET/COIN, 36 days |
| `$D09DE0` | `$240` | `BookPlayDays`: CABINET/PLAY, 36 days |
| `$D0A020` | `$C0` | `BookCoinMonths`: 12 months |
| `$D0A0E0` | `$C0` | `BookPlayMonths`: 12 months |
| `$D0A1A0` | 8 x `$60` | `BookGameHours`: starts per hour of the day (24 longs), per game (not shown by the test mode) |
| `$D0A4A0-$D0FFFF` | | unused: no access in the code nor in the MAME logs (only the RAM test, the clear and the 1M card copy) |

## Unused bytes

Never read, in the code nor in the MAME access logs (the access table below), and written only by the
RAM test and the clear: `$D0003E-$D00041` (the clear writes defaults there), `$D0004D-$D00057`,
`$D00059`, `$D00062-$D00103`, `$D00123`, `$D001B2-$D001FF`, `$D0A4A0-$D0FFFF`. `$D00036-$D00037` is also cleared
with the coin block at power-on, and never read. `$D00000-$D0000F` is touched only by the RAM test and
the clear, `BackupRamSignature` is read only by `BackupRamTest`.

## Records

Every book keeping record is 16 bytes: a date (year, month, day, weekday, BCD; zero in the
month and total records), then three longs: COIN1, COIN2, SERVICE (cabinet coin records) or PLAY,
CONT., play time in seconds (game and cabinet play records). The day records are a 36-entry ring
(`BookDayIndex`, `$23` after a clear).

## Defaults

`ClearBackupRam` copies 13 bytes of `BackupRamDefaults` to `$D0003A-$D00046`: COIN1 1 coin =
1 credit, COIN2 1 coin = 2 credits, the four unread bytes 1, 1, 1, 3, GAME SELECT ONLY WHEN CREDITED,
START COMPULSION 30 s (frames `$3B`), DEMO SOUND WITH. The clear also sets `BookDayIndex` to `$23`,
the 8 `SlotTable` entries to `$0000FFFF`, `CodeNumber` to `$F0F0F0F0` and `CabinetNumber` to `$FFFF`.

## 1M card copy

The cabinet backup (`move.l #$10F0,d7` words) copies `$D08320-$D0A4FF`: all the
book keeping, plus `$60` bytes past `BookGameHours` (one more game's hour block, unused), then
`$D0011A-$D00163` and `$D00200-$D0031F`; `Card1MRestore` also writes `$D00104-$D0010B` and the slot
table fields.

## Games reading the backup RAM directly

Seen in the MAME logs, then read in the game code: DEMO SOUND (`$D00046`) by
Sengoku 2 (`tst.b`), League Bowling and Baseball Stars (`or.b`), Top Player's Golf (`move.b`);
`Credits` and `Credits2` by Sengoku 2. That is why only Magician Lord needs the DEMO SOUND patch of the
system ROM: the other games read the setting themselves (I for the reason).

## Tools

`tools/bram_dump.py SAVERAM` decodes MAME's `nvram/<system>/saveram` (16-bit words stored
little-endian; `--raw` for a big-endian dump, `--all` for the empty records). `tools/bram_access.py
LOGDIR` turns the access logs of `BRAMLOG_DIR` runs ([HOWTO.md](../HOWTO.md), section 8) into `symbols/bram_access.csv`:
per variable and unused range, the routines that wrote and read it.

## Access table

From `symbols/bram_access.csv` (`tools/bram_access.py`, then `tools/bram_access.py --md` for this
table). The runs: the test mode scenarios (`tools/test_mode_scenarios.py`), the card, eyecatcher and
credit scenarios of `tools/fault_scenarios.py`, the slot chain, two credits played with coins and the
service button, a Sengoku 2 credit played to game over (play time added by `BookAddPlayTime`) and the
hardware test. Left out: the RAM test (`MemTestBlock`), the clear (`ClearBackupRam`) and the 1M card
copies (`Card1MSaveWords`, `Card1MCopyWords`), which touch every byte. "game code" is an access from
the cartridge (pc below `$C00000`). The last column lists the routines that name the variable in the
code but did not touch it in the runs: most only take its address (a pointer set up for another
routine, or a range given to the card copy); the old-style cabinet page (`CabinetOld...`, unreachable,
[test_mode.md](test_mode.md)), `PreviousSlot` (MV-6 boards, run apart with `tools/mame_prev_slot.lua`)
and the hour change of `HourClockTick` (an hour of emulated time) did not run here.

<!-- bram_access table: tools/bram_access.py --md -->
| Range | Bytes | Name | Tag | Written by (runs) | Read by (runs) | Also named in the code |
|---|---|---|---|---|---|---|
| `$D00000-$D0000F` | 16 | `BackupRamStart` | C | - | - | `PowerOnTest`, `WorkRamTestLoop` |
| `$D00010-$D0001F` | 16 | `BackupRamSignature` | C | - | `BackupRamTest` | - |
| `$D00020` | 1 | `CoinInputsPrevious` | C | `PowerOnSetup`, `SystemIoMvs` | `SystemIoMvs` | - |
| `$D00021` | 1 | `CoinInputs` | C | `PowerOnSetup`, `SystemIoMvs` | `IoCheckPutSystemBits`, `SystemIoMvs` | - |
| `$D00022-$D00023` | 2 | `CoinInputsNew` | C | `PowerOnSetup`, `SystemIoMvs` | `CountService` | - |
| `$D00024-$D0002B` | 8 | `CoinCounts` | C | `CountCoin`, `PowerOnSetup` | `CountCoin` | `SystemIoMvs` |
| `$D0002C-$D00033` | 8 | `CoinCounterPending` | C | `CountCoin`, `PowerOnSetup`, `SystemIoMvs` | `CountCoin`, `SystemIoMvs` | - |
| `$D00034` | 1 | `Credits` | C | `CountCoin`, `CountService`, `DeductPlayerCredit`, `PowerOnSetup` | `CheckPlayerStart`, `CheckSettingMode`, `CountCoin`, `CountService`, `CreditCheck`, `DeductPlayerCredit`, `DemoEndCheck`, `Eyecatcher`, `StartCreditCheck`, `SystemIoMvs`, `SystemMode2`, game code | - |
| `$D00035` | 1 | `Credits2` | C | `PowerOnSetup` | `CheckPlayerStart`, `CheckSettingMode`, `DemoEndCheck`, `Eyecatcher`, `SystemIoMvs`, `SystemMode2`, game code | - |
| `$D00036-$D00037` | 2 | (cleared with the coin block) | C | `PowerOnSetup` | - | - |
| `$D00038` | 1 | `CoinCounterPulse` | C | `PowerOnSetup`, `SystemIoMvs` | `SystemIoMvs` | - |
| `$D00039` | 1 | `CoinCounterIndex` | C | `PowerOnSetup`, `SystemIoMvs` | `SystemIoMvs` | - |
| `$D0003A` | 1 | `Coin1Coins` | C | `CabinetEditCoin` | `CabinetDrawCoinPart`, `CabinetEditCoin`, `CountCoin` | `CabinetDrawCoin1`, `CabinetOldDrawCoin`, `CabinetOldEditCoin`, `SystemIoMvs` |
| `$D0003B` | 1 | `Coin1Credits` | C | `CabinetEditCoin` | `CabinetDrawCoinPart`, `CabinetEditCoin`, `CountCoin` | - |
| `$D0003C` | 1 | `Coin2Coins` | C | `CabinetEditCoin` | `CabinetDrawCoinPart`, `CabinetEditCoin`, `CountCoin` | `CabinetDrawCoin2` |
| `$D0003D` | 1 | `Coin2Credits` | C | `CabinetEditCoin` | `CabinetDrawCoinPart`, `CabinetEditCoin`, `CountCoin` | - |
| `$D0003E-$D00041` | 4 | unused | C | - | - | - |
| `$D00042` | 1 | `GameSelectFree` | C | `CabinetEditGameSelect` | `CabinetEditGameSelect`, `DemoEndCheck` | `CabinetOldEditGameSelect` |
| `$D00043` | 1 | `NoStartCompulsion` | C | `CabinetEditCompulsion` | `CabinetEditCompulsion`, `CheckPlayerStart`, `CheckSettingMode`, `DemoEndCheck`, `SystemMode2` | `CabinetOldEditCompulsion` |
| `$D00044` | 1 | `StartCompulsionTime` | C | `CabinetEditCompulsion` | `CabinetEditCompulsion`, `SystemIoMvs` | `CabinetOldEditCompulsion`, `CheckSettingMode` |
| `$D00045` | 1 | `StartCompulsionFrames` | C | `CabinetEditCompulsion` | `SystemIoMvs` | `CabinetOldEditCompulsion` |
| `$D00046` | 1 | `DemoSoundOff` | C | `CabinetEditDemoSound` | `CabinetEditDemoSound`, `Eyecatcher`, game code | `CabinetOldEditDemoSound`, `NextSlot` |
| `$D00047` | 1 | `SlotCount` | C | `PowerOnSetup` | `BookNewDayPerGame`, `BootErrorMemCard`, `NextSlot`, `PowerOnSetup`, `TestSoftDip` | `PreviousSlot`, `RegisterNewGame`, `SystemIoMvs` |
| `$D00048-$D0004B` | 4 | `PlayTimeSeconds` | C | `BookAddPlayTime`, `PlayTimeCount`, `PowerOnSetup` | `BookAddPlayTime`, `PlayTimeCount` | - |
| `$D0004C` | 1 | `PlayTimeFrames` | C | `BookAddPlayTime`, `PlayTimeCount`, `PowerOnSetup` | `PlayTimeCount` | - |
| `$D0004D-$D00057` | 11 | unused | C | - | - | - |
| `$D00058` | 1 | `EyecatchSlot` | C | `ScanSlots` | `CheckSettingMode`, `ScanSlots` | - |
| `$D00059` | 1 | unused | C | - | - | - |
| `$D0005A` | 1 | `ClockHour4` | C | `PowerOnSetup` | `DeductPlayerCredit`, `PowerOnSetup` | `HourClockTick` |
| `$D0005B` | 1 | `ClockMinute` | C | `HourClockTick`, `PowerOnSetup` | `HourClockTick`, `PowerOnSetup` | - |
| `$D0005C` | 1 | `ClockSecond` | C | `HourClockTick`, `PowerOnSetup` | `HourClockTick`, `PowerOnSetup` | - |
| `$D0005D` | 1 | `ClockFrames` | C | `HourClockTick`, `PowerOnSetup` | `HourClockTick` | - |
| `$D0005E-$D0005F` | 2 | `NeoClnSlot` | C | `PowerOnSetup` | `HardwareTest` | - |
| `$D00060-$D00061` | 2 | `SlotNumberMode` | C | `PowerOnSetup` | `CheckSettingMode`, `DemoEndCheck`, `SlotClearDuplicates`, `SystemMode2` | - |
| `$D00062-$D00103` | 162 | unused | C | - | - | - |
| `$D00104` | 1 | `LastBootDate` | C | `Card1MRestore`, `PowerOnSetup` | `BookClearDatedRecord`, `PowerOnSetup`, `SlotDateNewGames` | - |
| `$D00105` | 1 | `LastBootMonth` | C | `Card1MRestore`, `PowerOnSetup` | `BookClearDatedRecord`, `NextSlot`, `PowerOnSetup`, `SlotDateNewGames` | - |
| `$D00106-$D00107` | 2 | (LastBootDate day, weekday) | C | `Card1MRestore`, `PowerOnSetup` | `BookClearDatedRecord`, `PowerOnSetup`, `SlotDateNewGames` | - |
| `$D00108` | 1 | `CurrentSlot` | C | `Card1MRestore`, `ScanSlots`, `SwitchSlot` | `CheckSettingMode`, `LoadCurrentSlot`, `NextSlot`, `SaveGameBackupData`, `SaveGameSoftDips` | `PreviousSlot`, `SystemMode2` |
| `$D00109` | 1 | `BookSlot` | C | `BookNewDayPerGame`, `Card1MRestore`, `LoadCurrentSlot`, `NextSlot`, `PowerOnSetup`, `RegisterNewGame`, `SystemReturn` | `BookNewDayPerGame`, `GetGameDayCountPtr`, `GetGameDaysPtr`, `GetGameHourCountsPtr`, `RegisterNewGame`, `SystemMode0`, `SystemReturn` | - |
| `$D0010A-$D0010D` | 4 | `BookGameTodayPtr` | C | `Card1MRestore`, `NextSlot` | `BookAddPlayTime`, `DeductPlayerCredit` | - |
| `$D0010E-$D00111` | 4 | `BookGameTotalPtr` | C | `NextSlot` | `BookAddPlayTime`, `DeductPlayerCredit` | - |
| `$D00112-$D00115` | 4 | `BookTodayPtr` | C | `PowerOnSetup` | `BookAddPlayTime`, `DeductPlayerCredit`, `SystemIoMvs` | - |
| `$D00116-$D00119` | 4 | `BookMonthPtr` | C | `PowerOnSetup` | `BookAddPlayTime`, `DeductPlayerCredit`, `SystemIoMvs` | - |
| `$D0011A-$D00121` | 8 | `BookGameDayIndex` | C | `BookNewDayPerGame`, `RegisterNewGame` | `BookGame`, `BookNewDayPerGame`, `NextSlot`, `RegisterNewGame` | `Card1MRestore`, `Card1MSaveCabinet` |
| `$D00122` | 1 | `BookDayIndex` | C | `PowerOnSetup` | `BookCabinetCoin`, `BookCabinetPlay`, `PowerOnSetup` | - |
| `$D00123` | 1 | unused | C | - | - | - |
| `$D00124-$D00163` | 64 | `SlotTable` | C | `Card1MRestore`, `RegisterNewGame`, `SlotDateNewGames`, `SlotTableStore` | `BookNewDayPerGame`, `BootErrorMemCard`, `Card1MRestore`, `GetGameDayCountPtr`, `GetGameDaysPtr`, `GetGameHourCountsPtr`, `NextSlot`, `RegisterNewGame`, `SaveGameBackupData`, `SaveGameSoftDips`, `SlotCopyMovedSettings`, `SlotDateNewGames`, `SlotKeepOuterEntries`, `SlotListRemoved`, `TestBookKeeping`, `TestSoftDip` | `LoadCurrentSlot`, `PowerOnSetup`, `PreviousSlot` |
| `$D00164-$D001A3` | 64 | `RemovedGames` | C | `SlotListRemoved` | `SlotListRemoved`, `SlotTableStore` | - |
| `$D001A4-$D001A7` | 4 | `BookGameMonthPtr` | C | `NextSlot` | `BookAddPlayTime`, `DeductPlayerCredit` | - |
| `$D001A8-$D001AB` | 4 | `BookGameHoursPtr` | C | `NextSlot` | `DeductPlayerCredit` | - |
| `$D001AC-$D001AF` | 4 | `CodeNumber` | C | `Card1MRestore`, `CodeNumberWrite` | `Card1MSaveCabinet`, `TestCodeNumber` | - |
| `$D001B0-$D001B1` | 2 | `CabinetNumber` | C | `Card1MRestore`, `Card1MSaveCabinet`, `CodeNumberWrite` | `Card1MSaveCabinet` | - |
| `$D001B2-$D001FF` | 78 | unused | C | - | - | - |
| `$D00200-$D0021F` | 32 | `BookGameDayCount` | C | `BookNewDayPerGame`, `RegisterNewGame` | `BookNewDayPerGame`, `RegisterNewGame` | `Card1MRestore`, `Card1MSaveCabinet`, `GetGameDayCountPtr` |
| `$D00220-$D0029F` | 128 | `GameSoftDips` | C | `SaveGameSoftDips`, `SoftDipSave` | `NextSlot`, `SoftDipEditor` | - |
| `$D002A0-$D0031F` | 128 | `GameNames` | C | `RegisterNewGame` | `TestBookKeeping`, `TestSoftDip` | - |
| `$D00320-$D0831F` | 32768 | `GameBackupData` | C | `SaveGameBackupData` | `NextSlot` | - |
| `$D08320-$D0951F` | 4608 | `BookGameDays` | C | `BookAddPlayTime`, `BookClearDatedRecord`, `BookClearRecord`, `BookKeepingCount`, `RegisterNewGame` | `BookAddPlayTime`, `BookCopyDays`, `BookKeepingCount` | `BookGame`, `Card1MRestore`, `Card1MSaveCabinet` |
| `$D09520-$D09B1F` | 1536 | `BookGameMonths` | C | `BookAddPlayTime`, `BookClearRecord`, `BookKeepingCount`, `RegisterNewGame` | `BookAddPlayTime`, `BookCopyMonths`, `BookKeepingCount` | `BookGame`, `PowerOnSetup` |
| `$D09B20-$D09B9F` | 128 | `BookGameTotals` | C | `BookAddPlayTime`, `BookClearRecord`, `BookKeepingCount` | `BookAddPlayTime`, `BookGame`, `BookKeepingCount` | `NextSlot`, `RegisterNewGame` |
| `$D09BA0-$D09DDF` | 576 | `BookCoinDays` | C | `BookClearDatedRecord`, `BookClearRecord`, `CountCoin`, `CountService` | `BookCopyDays`, `CountCoin`, `CountService` | `BookCabinetCoin`, `PowerOnSetup` |
| `$D09DE0-$D0A01F` | 576 | `BookPlayDays` | C | `BookAddPlayTime`, `BookClearDatedRecord`, `BookClearRecord`, `BookKeepingCount` | `BookAddPlayTime`, `BookCopyDays`, `BookKeepingCount` | `BookCabinetPlay`, `PowerOnSetup` |
| `$D0A020-$D0A0DF` | 192 | `BookCoinMonths` | C | `BookClearRecord`, `CountCoin`, `CountService` | `BookCopyMonths`, `CountCoin`, `CountService` | `BookCabinetCoin`, `PowerOnSetup` |
| `$D0A0E0-$D0A19F` | 192 | `BookPlayMonths` | C | `BookAddPlayTime`, `BookClearRecord`, `BookKeepingCount` | `BookAddPlayTime`, `BookCopyMonths`, `BookKeepingCount` | `BookCabinetPlay`, `PowerOnSetup` |
| `$D0A1A0-$D0A49F` | 768 | `BookGameHours` | C | `DeductPlayerCredit`, `RegisterNewGame` | `DeductPlayerCredit`, `RegisterNewGame` | - |
| `$D0A4A0-$D0FFFF` | 23392 | unused | C | - | - | - |
<!-- end of table -->

## Sources

`src/power_on.s`, `src/system.s`, `src/test_mode.s`, `src/card.s`, `src/data_end.s`, `symbols/ram.csv`,
`symbols/bram_access.csv`; MAME saveram files decoded with `tools/bram_dump.py`.
