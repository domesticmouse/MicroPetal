# MicroPetal Uno Rev R3

Code-first SKiDL + KiCad 10 hardware revision of the **MicroPetal Uno** (`PY32F071C1BU6` ARM Cortex-M0+ MCU in the `68.834 × 53.594 mm` Arduino Uno R3 form factor), implementing the fixes from the [Rev R2 design review](../../docs/DESIGN-REVIEW.md).

- **Board**: 2-layer FR4, `1.6 mm`, `1 oz` copper, **ENIG** finish, green solder mask, white silkscreen
- **Assembly**: Single-sided Top SMT (`47` populated SMT parts across `28` LCSC BOM lines), `3` manual THT headers (`A1`, `J1`, `J3`), `10` jumpers/fiducials, and `6` DNP optional parts (`66` total components)

## Changes from Rev R2

- **MCU symbol (`U1`)**: Datasheet-accurate 49-pin `PY32F071C1xU6` (`QFN-48+EP`) — pin 1 = `PF9` (NC), pin 35 = `PF5` (NC, duplicate `VSS` removed), pin 49 = exposed pad `VSS_EP` (`GND`).
- **24 MHz HSE (`Y1`, `C4`, `C5`)**: Upgraded from `8 MHz` to `24 MHz` (`X322524MOB4SI`, `C70590`, `12 pF` CL, `<= 50 Ω` ESR) with `18 pF` C0G load capacitors (`C1549`) supporting PLL ×2 (`48 MHz` USB) and ×3 (`72 MHz` SYSCLK).
- **Local `VBUS` bypass (`C19`)**: Added `100 nF` 0402 bypass capacitor ahead of `F1` polyfuse and adjacent to `U5` (`SRV05-4`) pin 5.
- **Active 3.3 V shunt clamp (`U6`, `R18`–`R20`) & USB resistors (`R16`, `R17`)**: `JP3` defaults to `+5V` (`VCC`); added `CJ431` (`U6`, `C3113`) with `2 kΩ` / `5.1 kΩ` divider (`R18`/`R19`) and `10 Ω` cathode damping resistor (`R20`) clamping `+3V3` at ~`3.48 V` nom (`3.44–3.53 V`) so `D5` (`BAT54C`) 5 V USB TX clamping cannot pump `+3V3` above safe limits. `R16`/`R17` tuned from `68 Ω` to `47 Ω`.
- **Safe `VCCA` filtering (`FB1`, `C3`)**: Replaced Rev R2 `JP7` with `600 Ω @ 100 MHz` ferrite bead `FB1` (`C1002`) + `100 nF` `C3` fed from `VCC`, keeping `|VCC − VCCA| < 1 mV` (well within the `300 mV` datasheet limit).
- **CAN transceiver removed**: Deleted the DNP CAN block (`U4`, `C15`, `R8`, `R10`, `R11`, `J5`, `TP1`).
- **User LED `D2` (`PB13`/`D13`)**: Reduced `R9` from `22 kΩ` to `2.2 kΩ` for clear visibility at both `3.3 V` and `5 V`.
- **Reordered `J3` Boot/Power header**: Reordered 2×3 header (`1–2: BOOT`, `3–4: RUN`, `5: +3V3`, `6: +5V`) so `GND` (pin 4) is no longer opposite `+5V` (pin 6).
- **`VIN` LDO (`D1`, `C13`, `U3`, `C14`)**: SMT parts populated (`D1` `1N4007` `C95872`, `C13` `10 µF` `C13585`, `U3` `AMS1117-5.0` `C347223`, `C14` `22 µF 16 V` tantalum `TAJB226K016RNJ` `C8020`); `J4` barrel jack remains DNP / Manual THT and `JP6` stays open by default (`Cut JP1 & bridge JP6; 7-12V max VIN`).
- **Manufacturing metadata**: Complete `MPN`, `LCSC`, and `JLCPCB_Class` fields, automated BOM/CPL parity checks, and clean ERC/DRC (`--schematic-parity`).

## Files in This Directory

| File | Purpose |
| :--- | :--- |
| [`micropetal_uno_r3.py`](micropetal_uno_r3.py) | SKiDL circuit definition; runs ERC and exports `.net`, `_bom.xml`, `jlcpcb_bom.csv`, `.kicad_sch`, and `.pdf` |
| [`micropetal_uno_r3_sch.py`](micropetal_uno_r3_sch.py) | Generates the clean, wired single-sheet A3 KiCad 10 schematic and PDF |
| [`micropetal_uno_r3_pcb.py`](micropetal_uno_r3_pcb.py) | Generates, places, routes, copper-pours, and silkscreen-annotates the KiCad 10 PCB and project file via `pcbnew` |
| [`sync_pcb_positions.py`](sync_pcb_positions.py) | Syncs repositioned footprints, QR box, and silkscreen from `micropetal_uno_r3.kicad_pcb` back into `micropetal_uno_r3_pcb.py` and `silk_layout.json` |
| [`silk_layout.json`](silk_layout.json) | Declarative board-local silkscreen layout applied by `micropetal_uno_r3_pcb.py` (`--regenerate-silk` rebuilds it) |
| [`export_jlcpcb_cpl.py`](export_jlcpcb_cpl.py) | Converts KiCad SMD position CSVs to JLCPCB CPL format with EasyEDA-verified per-LCSC rotation/centroid corrections and BOM parity checks |
| [`JLCPCB-CHECKLIST.md`](JLCPCB-CHECKLIST.md) | Step-by-step pre-upload verification, Gerber/PCBA ordering, BOM/CPL, and orientation checklist |
| [`Makefile`](Makefile) | Build, verification (`erc`, `drc`, `silk`, `check`), render, and JLCPCB export automation |
| [`micropetal_uno_r3.kicad_sch`](micropetal_uno_r3.kicad_sch) | Generated KiCad 10 schematic |
| [`micropetal_uno_r3.kicad_pcb`](micropetal_uno_r3.kicad_pcb) | Generated KiCad 10 PCB layout |
| [`micropetal_uno_r3.kicad_pro`](micropetal_uno_r3.kicad_pro) | KiCad 10 project file (includes DRC severity settings) |
| [`micropetal_uno_r3.net`](micropetal_uno_r3.net) | Generated SKiDL KiCad netlist |
| [`micropetal_uno_r3.pdf`](micropetal_uno_r3.pdf) | Exported schematic PDF |
| [`jlcpcb_bom.csv`](jlcpcb_bom.csv) | Generated JLCPCB SMT BOM source |
| [`production/MicroPetal_Uno_R3_gerbers.zip`](production/MicroPetal_Uno_R3_gerbers.zip) | Packaged Protel Gerbers + Excellon drill files and drill maps |
| [`production/bom.csv`](production/bom.csv) | JLCPCB SMT Bill of Materials (`28` lines) |
| [`production/cpl.csv`](production/cpl.csv) | JLCPCB Top-side Component Placement List (`47` parts) |
| [`production/netlist.ipc`](production/netlist.ipc) | IPC-D-356 electrical test netlist |

> Note: `production/gerbers/`, `production/erc.json`, `production/drc.json`, `*.log`, `*.erc`, and `*_sklib.py` are generated intermediates and are gitignored.

## Hardware Configuration

### Solder Jumpers

| Jumper | Default | Function |
| :--- | :--- | :--- |
| `JP1` | **Bridged** | Connects `VBUS_FUSED` to `+5V`. Cut when powering via optional `U3` (`AMS1117-5.0`). |
| `JP3` | **1–2 Bridged** | Selects MCU `VCC` logic rail: `1–2` = `+5V` (default); cut `1–2` and bridge `2–3` for `+3V3`. |
| `JP4` | Open | Connects `PA4` (`A4`) to `I2C2_SDA` (`PB14` / `D12` / `SW1`). |
| `JP5` | Open | Connects `PA5` (`A5`) to `I2C2_SCL` (`PB13` / `D13` / `D2`). |
| `JP6` | Open | Connects optional `U3` (`AMS1117-5.0`) output to `+5V` (cut `JP1` first). |
| `JP8` | Open | Bypasses `500 mA` polyfuse `F1` (`VBUS` directly to `VBUS_FUSED`). |

### Headers & Controls

- **`J1` (1×4, `2.54 mm`, Manual THT — SWD)**: `1: GND`, `2: SWCLK (PA14)`, `3: SWDIO (PA13)`, `4: VCC`.
- **`J3` (2×3, `2.54 mm`, Manual THT — Boot/Power)**: `1: BOOT0`, `2: VCC`, `3: BOOT0`, `4: GND`, `5: +3V3`, `6: +5V` (shunt `1–2` for ROM bootloader `BOOT0=HIGH`, shunt `3–4` for normal `RUN`).
- **`A1` (Arduino Uno R3 headers, Manual THT)**: Standard Uno R3 layout with `D0=PB0`, `D1=PB1`, `D2=PB2`, `A6=PA6` (pin 30), `A7=PA7` (pin 1), and `SDA/SCL` = `I2C1` (`PB11`/`PB10` with `5.1 kΩ` pull-ups `R5`/`R6`).
- **Buttons & LEDs**: `SW1` (`BTN`, active-low on `PB14`/`I2C2_SDA` with `22 kΩ` pull-up `R7`), `SW2` (`RST`, active-low `NRST`), `D2` (green user LED on `PB13`/`D13`), `D3` (`+5V` red power LED), `D4` (`+3V3` red power LED).

### Optional DNP Components

- **Optional `VIN` barrel jack (`7–12 V` max)**: `J4` barrel jack (Manual THT, DNP); `D1` `1N4007` (`C95872`), `C13` `10 µF` (`C13585`), `U3` `AMS1117-5.0` (`C347223`), and `C14` `22 µF 16 V` tantalum (`C8020`) are SMT-populated and isolated by open jumper `JP6`.
- **Optional `32.768 kHz` LSE crystal**: `Y2` (3215) with `C7`/`C8` (`15 pF` 0402).
- **Optional USB FS `D+` pull-up**: `R1` (`1.5 kΩ` 0402 — `PY32F071` integrates an internal `D+` pull-up).
- **Optional extra `+5V` bulk capacitor**: `C6` (`1 µF` 0805).

## Building & Verification

Prerequisites: **KiCad 10** (`kicad-cli` and KiCad's bundled Python `pcbnew`), **Python 3**, and the repository `.venv` (for SKiDL netlist and schematic generation).

Run from `hardware/r3/` (or use the matching `r3-*` targets from the [root Makefile](../../Makefile), such as `make production`, `make check`, `make renders`, `make r3-rebuild`):

| Target | Action |
| :--- | :--- |
| `make` / `make production` | Build Gerbers zip, BOM, CPL, and IPC-D-356 netlist in `production/` |
| `make gerbers` / `bom` / `cpl` / `ipc` | Build individual manufacturing outputs |
| `make check` | Run `erc`, `drc` (`--severity-all --refill-zones --schematic-parity`), and `silk` (`silk_annotator.py --inspect`) |
| `make renders` | Export 3D top/bottom PNGs to `../../analysis/` and schematic PDF |
| `make netlist` / `schematic` / `pcb` | Regenerate SKiDL netlist + BOM, KiCad schematic, or routed KiCad PCB from Python sources (`pcb` uses `silk_layout.json`) |
| `make sync` / `make sync-diff` | Sync moved footprint positions, QR box, and silkscreen from KiCad PCB back into `micropetal_uno_r3_pcb.py` and `silk_layout.json` (`sync-diff` is dry-run) |
| `make sync-pcb` | Run `sync` then `pcb` to re-route copper and re-pour GND zones around the new positions |
| `make pcb-regen-silk` | Regenerate PCB and rebuild `silk_layout.json` procedurally (`--regenerate-silk`) |
| `make rebuild` | Run `netlist` → `pcb` → `production` end-to-end |
| `make clean` | Remove `production/` outputs |

### Repositioning Components & Silkscreen in KiCad

1. Move/rotate footprints, silkscreen labels, or the `5 × 5 mm` QR square in KiCad PCB Editor and save (`Cmd+S`).
2. Preview or sync changes back into Python and `silk_layout.json`:
   - `make sync-diff` — inspect footprint, QR box, and silkscreen diffs without writing files.
   - `make sync` — update `build_placements()` / `QR_BOX_LOCAL` in [`micropetal_uno_r3_pcb.py`](micropetal_uno_r3_pcb.py) and update [`silk_layout.json`](silk_layout.json). (Pass `--auto-silk-moved` to `sync_pcb_positions.py` if you want moved footprints' labels auto-placed around their new locations instead of keeping old label coordinates.)
3. Re-route copper, re-pour `GND` zones, and re-stamp silkscreen:
   - `make pcb` (or `make sync-pcb` in one step), or `make pcb-regen-silk` after major component moves where board-level Pin-1 dots/pinouts also need repositioning.
4. If the board is open in KiCad PCB Editor, run **File → Revert** in KiCad to reload the newly routed board from disk, then run `make check` and `make production`.

## Ordering from JLCPCB

Follow the full step-by-step **[JLCPCB Upload Checklist](JLCPCB-CHECKLIST.md)** when preparing and submitting an order.

- **PCB specification** (matches `B.Fab` notes): 2-layer FR4, `1.6 mm` thickness, `1 oz` copper, **ENIG** finish, green solder mask, white silkscreen, IPC-6012 Class 2, `5 × 5 mm` JLCPCB QR placeholder on `F.SilkS`.
- **Upload files from `production/`**:
  1. Gerber archive: [`production/MicroPetal_Uno_R3_gerbers.zip`](production/MicroPetal_Uno_R3_gerbers.zip)
  2. SMT BOM: [`production/bom.csv`](production/bom.csv) (`28` lines, `27` unique LCSC part numbers)
  3. SMT CPL: [`production/cpl.csv`](production/cpl.csv) (`47` Top-side placements)
- **Assembly notes**:
  - Select **Top side only** SMT assembly; through-hole headers (`A1`, `J1`, `J3`) are excluded from the BOM/CPL for manual soldering.
  - [`export_jlcpcb_cpl.py`](export_jlcpcb_cpl.py) applies EasyEDA-verified per-LCSC rotation and centroid corrections (`U1`: `0°`, `D5`/`U5`: `+270°`, `U2`/`U3`/`U6`: `+180°`, `J2`: `-1.335 mm` local Y centroid shift, `D1`/`C14`/`D2`–`D4`/`Y1`/`SW1`–`SW2`: `0°`). Always verify component orientation in JLCPCB's 3D assembly preview before checkout (especially `U1`, `U2`, `U3`, `U5`, `U6`, `D1`, `D5`, `C14`, `J2`, and `D2`–`D4`).

## Related Documentation

- [Repository README](../../README.md)
- [Design review (Rev R2)](../../docs/DESIGN-REVIEW.md)
- [Schematic reference](../../docs/SCHEMATIC.md)
- [Component datasheets](../../datasheets/manifest.json)
- [Software & firmware guide](../../software/README.md)
