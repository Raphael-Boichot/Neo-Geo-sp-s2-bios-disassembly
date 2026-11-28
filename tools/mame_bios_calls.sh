#!/bin/bash
# Which BIOS calls a game makes, and when: a MAME run with a debugger breakpoint on the BIOS call slots
# (CREDIT_CHECK, CREDIT_DOWN, READ_CALENDAR, CARD, CARD_ERROR, HOW_TO_PLAY, MESS_OUT), on SystemInt2 and
# a watchpoint on the timer IRQ enable (REG_LSPCMODE bit 4). Prints, per call and return address, the
# first and last frame and the count.
# usage: tools/mame_bios_calls.sh GAME LAST [KEYS] [SHOTS]   (KEYS as in tools/mame_inputs.lua,
#        SHOTS a frame list for screenshots, kept with error.log in the work folder it prints)
# MAME binary: MAME (default mame). ROMs: MAME_ROMS (default mame/roms).
set -e
R=$(cd "$(dirname "$0")/.." && pwd)
game=$1; last=$2; keys=$3; shots=$4
W=$(mktemp -d); cd "$W"
cmds=""
for a in c00450:CREDIT_CHECK c00456:CREDIT_DOWN c0045c:READ_CALENDAR c00468:CARD c0046e:CARD_ERROR \
         c00474:HOW_TO_PLAY c004ce:MESS_OUT c118ca:SYSTEMINT2; do
  cmds="$cmds||bpset ${a%%:*},1,{logerror \"F%d ${a##*:} ret=%06X;\",frame,d@sp; g}"
done
cmds="$cmds||wpset 3c0006,2,w,(wpdata&10)!=0,{logerror \"F%d LSPCMODE %04X;\",frame,wpdata; g}"
env MODE=boot STEP=1000000 SHOTS="$shots" LAST="$last" KEYS="$keys" DEBUG_CMDS="$cmds" \
  ${MAME:-mame} "$game" -bios euro -rompath "${MAME_ROMS:-$R/mame/roms}" -cfg_directory cfg \
  -nvram_directory nv -snapshot_directory snap -video none -sound none -nothrottle -skip_gameinfo \
  -debug -debugger none -log -autoboot_script "$R/tools/mame_run.lua" >out.txt 2>&1
python3 -I - error.log <<'EOF'
import collections, re, sys
first, last, n = {}, {}, collections.Counter()
for m in re.finditer(r'F(\d+) (\w+) ([^;]+);', open(sys.argv[1], errors='replace').read()):
    f, k = int(m.group(1)), (m.group(2), m.group(3))
    first.setdefault(k, f); last[k] = f; n[k] += 1
for k in sorted(first, key=first.get):
    print(f'{k[0]:14s} {k[1]:12s} frames {first[k]}-{last[k]} x{n[k]}')
EOF
echo "work folder: $W"
