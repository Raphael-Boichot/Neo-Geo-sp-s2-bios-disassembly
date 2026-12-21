#!/bin/bash
# Traced MAME run of SP-S2: writes the unique executed addresses to coverage/NAME.txt
# usage: tools/mame_coverage.sh NAME GAME [VAR=value ...]   (variables as in tools/mame_trace.lua)
# MAME binary: MAME (default mame). ROMs: MAME_ROMS (default mame/roms) must hold neogeo.zip and the game set.
# NVRAM_DIR: keep the backup RAM between runs (default: a fresh one per run).
# BRAMLOG_DIR: instead of coverage, log the backup RAM accesses to BRAMLOG_DIR/NAME.csv (faster, no trace).
set -e
R=$(cd "$(dirname "$0")/.." && pwd)
name=$1; game=$2; shift 2
ROMS=${MAME_ROMS:-$R/mame/roms}
W=$(mktemp -d)
if [ -n "$BRAMLOG_DIR" ]; then
  # backup RAM log instead of coverage (tools/mame_inputs.lua, BRAMLOG): no trace, coverage/ untouched;
  # the debugger only when the scenario has DEBUG_CMDS
  dbgopt=""; for a in "$@"; do case "$a" in DEBUG_CMDS=*) dbgopt="-debug -debugger none";; esac; done
  mkdir -p "$BRAMLOG_DIR"
  rc=0
  env STEP=1000000 BRAMLOG="$BRAMLOG_DIR/$name.csv" "$@" ${MAME:-mame} "$game" -bios euro -rompath "$ROMS" \
    -cfg_directory "$W/cfg" -nvram_directory "${NVRAM_DIR:-$W/nvram}" -snapshot_directory "$W/snap" \
    -video none -sound none -nothrottle $dbgopt -autoboot_script "$R/tools/mame_run.lua" -skip_gameinfo \
    >"$W/log" 2>&1 || rc=$?
  if [ "$rc" -ne 0 ] || [ ! -s "$BRAMLOG_DIR/$name.csv" ]; then
    echo "backup RAM run $name FAILED: MAME exit status $rc" >&2; tail -5 "$W/log" >&2; rm -rf "$W"; exit 1
  fi
  rm -rf "$W"; echo "$(wc -l <"$BRAMLOG_DIR/$name.csv") $BRAMLOG_DIR/$name.csv"; exit 0
fi
mkfifo "$W/trace"
mkdir -p "$R/coverage"
OUT="$R/coverage/$name.new"             # becomes NAME.txt only when the run succeeds
python3 -I -c '
import sys
seen = set()
for line in open(sys.argv[1], "rb"):
    if line[6:7] == b":":
        seen.add(line[:6].decode())
open(sys.argv[2], "w").write("".join(a + "\n" for a in sorted(seen) if a.startswith(("C0", "C1"))))
' "$W/trace" "$OUT" &
AGG=$!
mkdir -p "$R/coverage"
LOG="$R/coverage/$name.log"               # MAME's output, kept when the run fails
rc=0
env TRACEFILE="$W/trace" "$@" ${MAME:-mame} "$game" -bios euro -rompath "$ROMS" \
  -cfg_directory "$W/cfg" -nvram_directory "${NVRAM_DIR:-$W/nvram}" -video none -sound none -nothrottle \
  -debug -debugger none -autoboot_script "$R/tools/mame_trace.lua" -skip_gameinfo >"$LOG" 2>&1 || rc=$?
( exec 3>"$W/trace" ) >/dev/null 2>&1 &   # unblock the reader if MAME never opened the pipe
UNBLOCK=$!
wait $AGG
kill $UNBLOCK 2>/dev/null || true          # otherwise it waits forever for a reader and holds our output
rm -rf "$W"
# fail closed: MAME must exit normally (the trace script ends it with machine:exit()) and the trace
# must hold system ROM addresses; otherwise the previous coverage file stays and the log is kept
n=$(wc -l <"$OUT")
if [ "$rc" -ne 0 ] || [ "$n" -lt ${MIN_ADDRESSES:-20} ]; then
  echo "coverage run $name FAILED: MAME exit status $rc, $n addresses; log in coverage/$name.log" >&2
  tail -5 "$LOG" >&2
  rm -f "$OUT"
  exit 1
fi
mv "$OUT" "$R/coverage/$name.txt"
rm -f "$LOG"
echo "$n $R/coverage/$name.txt"
