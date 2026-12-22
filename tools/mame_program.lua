-- MAME autoboot script: saves the game's program region to the file PROGRAM_OUT, as MAME holds it (for a set whose
-- program is encrypted in its chips: unscrambled), in the byte order of the P ROM files; then stops MAME.
-- The region is :cslot1:maincpu on a cartridge machine, :maincpu on the JAMMA boards.
local regions = manager.machine.memory.regions
local r = regions[":cslot1:maincpu"] or regions[":maincpu"]
local out = assert(io.open(os.getenv("PROGRAM_OUT"), "wb"))
local part = {}
for a = 0, r.size - 2, 2 do
  part[#part + 1] = string.pack("<I2", r:read_u16(a))
  if #part == 65536 then out:write(table.concat(part)); part = {} end
end
out:write(table.concat(part))
out:close()
manager.machine:exit()
