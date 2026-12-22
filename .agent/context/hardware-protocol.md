# Cytomat 2 Lin — serial / telegram notes relevant to this codebase

Tags: `[manual]` from the Cytomat 2 Lin software documentation,
`[session-verified]` observed on the lab unit during this session,
`[unverified]` plausible but not confirmed.

## Physical layer / framing
- RS-232, 9600 baud, 8 data bits, no parity, 1 stop bit, no hardware
  handshake. `[manual]`
- ASCII telegrams; every command and every response is terminated by a single
  `<CR>` (0x0D). The library writes `cmd.encode("ascii") + b"\r"` and reads
  until `\r`. `[manual + session-verified]`
- The firmware supports an optional checksum (BCC) telegram structure, but it
  is switched off by default and the library does not use it. Responses seen
  in this session contained no checksum. `[manual]` / checksum state on the
  lab unit `[unverified]`
- Status queries are answered immediately even while the device is busy
  (e.g. `ch:bs` during a move). `[manual + session-verified]`

## Overview status `ch:bs` → `bs XX` (one hex byte)
| bit | meaning |
| --- | --- |
| 0x01 | command in process / ready |
| 0x02 | device busy |
| 0x04 | warning pending |
| 0x08 | error pending |
| 0x10 | shovel occupied |
| 0x20 | automatic lift door open |
| 0x40 | device door open |
| 0x80 | transfer station occupied |

Bit mapping from `cytomat/status.py` (`OverviewStatus`). `[session-verified]`
values seen: `00` idle, `02` busy, `08` error latched, `0A` busy+error,
`80` plate on transfer station, `81` command accepted and moving.

## Action telegram responses
`ok XX` (accepted, XX = status byte) or `er XX` (rejected). `[manual]`
Command error codes: `01` busy, `02` unknown command, `03` telegram structure,
`04` wrong parameters, `05` unknown slot number, `11` wrong handler position,
`12` shovel extended, `21` handler occupied, `22` handler empty, `31` transfer
station empty, `32` transfer station occupied, `41`/`42` lift door,
`51` internal memory, `52` unauthorized. `[manual]`

## Commands used by the codebase
| telegram | meaning |
| --- | --- |
| `mv:tw` / `mv:wt` | transfer station ↔ shovel |
| `mv:ws NNN` / `mv:sw NNN` | shovel → slot / slot → shovel |
| `mv:ts NNN` / `mv:st NNN` | transfer station → slot / slot → transfer station (auto sequence incl. lift door) |
| `ll:in` | (re-)initialize plate handler |
| `ll:wp` | move handler to neutral position |
| `ll:sp 001/002` | retract / extend shovel |
| `ll:gp 001/002` | close / open transfer door |
| `ch:be` / `ch:bw` | error / warning register (hex code byte) |
| `ch:ba` | action register |
| `ch:sc NNN` / `ch:sd NNN` | read barcode at slot (20 / 30 chars), `sc -` = nothing read |
| `ch:it` / `ch:ic` | temperature / CO2: `Sollwert Istwert` in one answer |
| `ll:it XX.X`, `ll:ic XX.X` | set temperature / CO2 setpoint |
| `rs:be` | clear error bit and error code (maintenance) |
| `se:c2` | enable permanent link to the heating/CO2 (HERAcell) controller |

## Error register `ch:be` (error codes)
`00` none, `01` motor comm, `02` plate not mounted on shovel, `03` plate not
dropped from shovel, `04` shovel not extended, `05` procedure timeout,
`06`/`07` transfer door, `08` shovel not retracted, `0A` stepper temperature,
`0B` other stepper, `0C` transfer station not rotated, `0D` heating/CO2 comm
disrupted, `0E`-`0F` shaker comm/config, `10` shaker not started,
`13`/`14` shaker clamp, `FF` **critical**. `[manual]`; `FF` was latched once
on the lab unit after an aborted double-store and cleared with `rs:be` —
root cause not identified. `[session-verified]`

## Device behaviors that matter for software design
1. **`er 01` if commands follow too closely.** A new action sent immediately
   after a completed one is rejected with `er 01 DeviceBusy`; ~3 s settle time
   plus polling `ch:bs` before sending fixed it. `[session-verified]`
2. **`ll:in` while busy is answered with `er 01`** — the library's error path
   (`CytomatPlus.execute` calls `initialize()` on failure) can therefore raise
   `DeviceBusy` itself and abort. `[session-verified]`
3. **No "storage slot occupied" error exists.** The PSS accepts `mv:ws`/`mv:ts`
   into an occupied slot and will physically force the plate in. The database
   (or another bookkeeping layer) MUST prevent targeting occupied slots.
   `[manual + session-verified]`
4. **`ch:sc NNN` does not report stored plates on this unit** — it returned
   `sc -` for slots that physically contained plates. Do not use it to decide
   occupancy; use the shovel sensor (0x10) or the DB ledger.
   `[session-verified]`
5. **Shovel sensor is the reliable occupancy oracle**: `mv:sw NNN` on an
   occupied slot ends with `ch:bs` bit 0x10 set; on an empty slot the move
   completes without the bit. `[session-verified; basis of test/inventory.py]`
6. **Status bits can lag right after a move.** A single `ch:bs` read right
   after completion may still show the old transfer-station state; poll until
   idle and the transfer bit clears. `[session-verified]`
7. **Only one program can hold the COM port**; a force-killed process can
   leave the FTDI adapter locked until re-plugged. `[session-verified]`
8. **Slot numbering**: 001-021 (stacker 1 bottom→top), 022-042 (stacker 2) per
   manual; the lab unit only accepts up to 021 (`er 05` for 022+), storage
   range in use = 002-011, camera station = 001. `[manual]` + user-confirmed
   layout `[session-verified]`
