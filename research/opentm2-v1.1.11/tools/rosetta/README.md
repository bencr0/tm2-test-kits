# Rosetta tools: static helpers for locating PS1 knowledge in the 1997 PC exe

Small Python scripts used by the [car stats pilot](../../ROSETTA_PILOT.md). They read an exe from disk and print what
they find. They never run the exe and never write to it.

Set up a virtual environment with `pefile` and `capstone`. Run each script with `python -I`, from a folder that does
not contain the exe.

| Script | What it does |
|---|---|
| `dis.py EXE VA LEN` | Disassembles `LEN` bytes from virtual address `VA` (hex) |
| `xref.py EXE VA...` | Lists direct `call`/`jmp` (rel32) references to the given addresses in every code section |
| `dataref.py EXE VA...` | Lists 32-bit little-endian copies of the given addresses in every section (pointer tables) |
| `carstats.py EXE OUT.json` | Follows the car stats function's compare tree for each type code `0x00`-`0xF0` and collects every `mov [reg+offset], value`. Assumes the x97n layout: compare tree at `0x438502`, shared tail at `0x438547` |
| `scanfuncs.py EXE` | Finds per-car stats setter functions by their prologue (`push edx; mov word ptr [eax+0x5c], imm`) |
| `modjumps.py EXE LO HI` | Lists calls and jumps from a code range into the mod's added sections (`>= 0xE10000`) |

Never commit the exe or other game files next to these scripts. Record the facts the scripts find (addresses,
offsets, values) in the research notes instead.
