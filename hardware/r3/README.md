# MicroPetal Uno Rev R3

Code-first SKiDL + KiCad 10 hardware revision of the **MicroPetal Uno** (`PY32F071C1BU6` ARM Cortex-M0+ MCU in the `68.834 × 53.594 mm` Arduino Uno R3 form factor), implementing the fixes from the [Rev R2 design review](../../docs/DESIGN-REVIEW.md).

- **Board**: 2-layer FR4, `1.6 mm`, `1 oz` copper, **ENIG** finish, green solder mask, white silkscreen
- **Assembly**: Single-sided Top SMT (`53` populated SMT parts across `31` LCSC BOM lines / `29` unique LCSC parts), `2` manual THT headers (`A1`, `J1`), `4` optical fiducials, and `6` DNP optional parts (`65` total components, `0` solder jumpers)

## Changes from Rev R2

- **MCU symbol (`U1`)**: Datasheet-accurate 49-pin `PY32F071C1xU6` (`QFN-48+EP`) — pin 1 = `PF9` (NC), pin 35 = `PF5` (NC, duplicate `VSS` removed), pin 49 = exposed pad `VSS_EP` (`GND`).
- **24 MHz HSE (`Y1`, `C4`, `C5`)**: Upgraded from `8 MHz` to `24 MHz` (`X322524MOB4SI`, `C70590`, `12 pF` CL, `<= 50 Ω` ESR) with `18 pF` C0G load capacitors (`C1549`) supporting PLL ×2 (`48 MHz` USB) and ×3 (`72 MHz` SYSCLK).
- **Local `VBUS` bypass (`C19`) & permanent polyfuse (`F1`)**: Added `100 nF` 0402 bypass capacitor ahead of `F1` (`500 mA` polyfuse, `JP8` bypass jumper removed) and adjacent to `U5` (`SRV05-4`) pin 5.
- **Zero-jumper fixed 5 V MCU + active 3.3 V USB clamp (`U6`, `R18`–`R20`) & shield rail (`U2`)**: Removed `JP3` (`VCC` collapsed into `+5V` for `U1`, `A1.2` `IOREF`, `I2C1`, and `J1` SWD) while keeping `U2` (`MIC5504-3.3YM5`, `C3021093`) populated for the Uno `A1.4` `3V3` shield pin and USB clamping. Added `CJ431` (`U6`, `C3113`) with `2 kΩ` / `5.1 kΩ` divider (`R18` on `CLAMP_K` cathode node `U6.2` + `R19`) and `4.7 Ω` `0603` cathode damping resistor (`R20`, `0603WAF470KT5E`, `C23164`) from `VIN` (phase-margin stable and clamping `+3V3` at ~`3.48 V` nom so `D5` `BAT54C` cannot pump `+3V3` above safe limits). `R16`/`R17` tuned from `68 Ω` to `47 Ω`.
- **Automatic USB / `VIN` priority power mux (`U3`, `U7`, `R21`–`R23`, `C14`, `C20`)**: Removed `JP1` and `JP6` cut/bridge jumpers and discrete PFET mux (`Q1`/`Q2`/old `U7`). `U3` is upgraded to ST `LDL1117S50R` (`C970558`, `1.2 A` SOT-223 `5 V` LDO, stabilized with `4.7 µF` `0603` ceramic `C14` `C19666` on `LDO_5V`, fed by `D1` `1N4007` `C95872` + `C13` `10 µF` `C13585`). `U7` TI `TPS2116DRLR` (`C3235557`, SOT-583-8, `4.5–5.5 V` / `2.5 A` seamless power mux in `VIN`-priority mode with `R21 = 10 kΩ`, `R22 = 3.3 kΩ`, `R23 = 100 kΩ` hysteresis and `1 µF` `0805` input cap `C20` `C28323` on `VBUS_FUSED`) switches `+5V` cleanly between `LDO_5V` (`VIN`) and `VBUS_FUSED` (`9.3 µF < 10 µF` USB-side total capacitance, zero reverse current). `J4` barrel jack remains DNP / Manual THT (`A1.8` `VIN` is always live).
- **High-current power trunks (`0.60 mm`)**: `VBUS`, `VBUS_FUSED`, `VIN_RAW`, `VIN`, `LDO_5V`, and `+5V` main trunks are routed at `0.60 mm` with `0.70/0.35 mm` vias (short `<= 1.8 mm` max / `<= 1.6 mm` actual `0.25 mm` neck-down stubs permitted only at fine-pitch `U7`/`J2` pads), enforced at build time by [`power_trunk_check.py`](power_trunk_check.py). Secondary/decoupling rails (`+3V3`) use `0.25 mm` and analog `VCCA` uses `0.16 mm`.
- **Recessed left-edge right-angle SWD header (`J1`)**: Converted to `1×4 2.54 mm` horizontal pin header on the left edge (`0 mm` overhang, `+5.96 mm` vertical clearance under the `8.50 mm` Arduino shield plane) with dual-sided `F.SilkS`/`B.SilkS` pinout and `5V!` logic warnings.
- **Safe `VCCA` filtering (`FB1`, `C3`)**: Replaced Rev R2 `JP7` with `600 Ω @ 100 MHz` ferrite bead `FB1` (`C1002`) + `100 nF` `C3` fed directly from `+5V`, keeping `|VCC − VCCA| < 1 mV` (well within the `300 mV` datasheet limit).
- **SMT `BOOT` button (`SW3`) & removed `JP4`/`JP5`**: Replaced the `2×3` `J3` Boot/Power header + loose shunt with tactile push-button `SW3` (`TS-1187A-B-A-B`, `C318884`), and removed `JP4`/`JP5` (`A4↔D12`, `A5↔D13` contention jumpers).
- **CAN transceiver removed**: Deleted the DNP CAN block (`U4`, `C15`, `R8`, `R10`, `R11`, `J5`, `TP1`).
- **User LED `D2` (`PB13`/`D13`)**: Reduced `R9` from `22 kΩ` to `2.2 kΩ` for clear visibility at `5 V`.
- **Manufacturing metadata**: Complete `MPN`, `LCSC`, and `JLCPCB_Class` fields, automated BOM/CPL parity checks, and clean ERC/DRC (`--schematic-parity`).

## Files in This Directory

| File | Purpose |
| :--- | :--- |
| [`micropetal_uno_r3.py`](micropetal_uno_r3.py) | SKiDL circuit definition; runs ERC and exports `.net`, `_bom.xml`, `jlcpcb_bom.csv`, `.kicad_sch`, and `.pdf` |
| [`micropetal_uno_r3_sch.py`](micropetal_uno_r3_sch.py) | Generates the clean, wired single-sheet A3 KiCad 10 schematic and PDF |
| [`micropetal_uno_r3_pcb.py`](micropetal_uno_r3_pcb.py) | Generates, places, routes, copper-pours, and silkscreen-annotates the KiCad 10 PCB and project file via `pcbnew` |
| [`sync_pcb_positions.py`](sync_pcb_positions.py) | Syncs repositioned footprints, QR box, and silkscreen from `micropetal_uno_r3.kicad_pcb` back into `micropetal_uno_r3_pcb.py` and `silk_layout.json` |
| [`power_trunk_check.py`](power_trunk_check.py) | Pure-Python verifier enforcing `0.60 mm` high-current power trunks (`0.70/0.35 mm` vias, `<= 1.8 mm` fine-pitch stubs) and secondary rail minimum widths |
| [`test_r3_tooling.py`](test_r3_tooling.py) | Unit tests for `power_trunk_check.py`, CPL orientation offsets, and SKiDL datasheet netlist metadata extraction |
| [`silk_layout.json`](silk_layout.json) | Declarative board-local silkscreen layout applied by `micropetal_uno_r3_pcb.py` (`--regenerate-silk` rebuilds it) |
| [`export_jlcpcb_cpl.py`](export_jlcpcb_cpl.py) | Converts KiCad SMD position CSVs to JLCPCB CPL format with EasyEDA-verified per-LCSC rotation/centroid corrections and BOM parity checks |
| [`JLCPCB-CHECKLIST.md`](JLCPCB-CHECKLIST.md) | Step-by-step pre-upload verification, Gerber/PCBA ordering, BOM/CPL, and orientation checklist |
| [`BRINGUP-TEST-PLAN.md`](BRINGUP-TEST-PLAN.md) | Printable first-article bench bring-up test plan, probe points, pass/fail gates, and batch smoke checklist |
| [`Makefile`](Makefile) | Build, verification (`erc`, `drc`, `silk`, `check`), render, and JLCPCB export automation |
| [`micropetal_uno_r3.kicad_sch`](micropetal_uno_r3.kicad_sch) | Generated KiCad 10 schematic |
| [`micropetal_uno_r3.kicad_pcb`](micropetal_uno_r3.kicad_pcb) | Generated KiCad 10 PCB layout |
| [`micropetal_uno_r3.kicad_pro`](micropetal_uno_r3.kicad_pro) | KiCad 10 project file (includes DRC severity settings) |
| [`micropetal_uno_r3.net`](micropetal_uno_r3.net) | Generated SKiDL KiCad netlist |
| [`micropetal_uno_r3.pdf`](micropetal_uno_r3.pdf) | Exported schematic PDF |
| [`jlcpcb_bom.csv`](jlcpcb_bom.csv) | Generated JLCPCB SMT BOM source |
| [`production/MicroPetal_Uno_R3_gerbers.zip`](production/MicroPetal_Uno_R3_gerbers.zip) | Packaged Protel Gerbers + Excellon drill files and drill maps |
| [`production/bom.csv`](production/bom.csv) | JLCPCB SMT Bill of Materials (`31` lines, `29` unique LCSC parts) |
| [`production/cpl.csv`](production/cpl.csv) | JLCPCB Top-side Component Placement List (`53` parts) |
| [`production/netlist.ipc`](production/netlist.ipc) | IPC-D-356 electrical test netlist |

> Note: `production/gerbers/`, `production/erc.json`, `production/drc.json`, `*.log`, `*.erc`, and `*_sklib.py` are generated intermediates and are gitignored.

## Hardware Configuration

### Power & Boot Architecture (Zero Jumpers)

- **Fixed `5 V` MCU & `IOREF`:** `PY32F071` (`U1`), `VCCA` (via `FB1` + `C3`), `A1.2` (`IOREF`), `I2C1` pull-ups (`R5`/`R6`), and `J1` SWD run at `+5V`. Because `VIH ≥ 0.7 × VCC = 3.5 V` at `5.0 V`, external `3.3 V` logic inputs require level shifting, and `J1` SWD requires a `5 V`-compatible probe (or use USB-HID ROM flashing).
- **Full Uno R3 `3V3` shield rail & native USB-C:** `U2` (`MIC5504-3.3YM5`) remains populated to supply `+3V3` on Uno header pin `A1.4` and clamp `D+`/`D-` via `D5` (`BAT54C`) + `U6` (`CJ431` active shunt clamp).
- **Automatic USB / `VIN` priority power mux (`U7` TPS2116DRLR, `U3` LDL1117S50R, `R21`–`R23`):**
  - When `VIN` is absent (`LDO_5V < 1.07 V` threshold at `MUX_PR1`), `U7` (`TPS2116DRLR`) seamlessly conducts `VBUS_FUSED` (protected by `500 mA` polyfuse `F1`, `9.3 µF` total USB capacitance) to `+5V`.
  - When `7–12 V` is applied via `A1.8` (`VIN`) or optional barrel jack `J4`, `U3` (`LDL1117S50R`) drives `LDO_5V` at `5.0 V`, pulling `MUX_PR1` (`R21 = 10 kΩ`, `R22 = 3.3 kΩ`) above the `1.00 V` `VREF` threshold (`~1.24 V`) with `100 kΩ` `ST` hysteresis (`R23`) so `U7` automatically switches `+5V` to `LDO_5V` with zero USB backfeed even while USB-C is connected.
  - **`U3` SOT-223 continuous `VIN` thermal load limits (at `25 °C` ambient, no custom `F.Cu` thermal pour):** ~`650 mA` @ `7 V`, ~`350 mA` @ `9 V`, and ~`200 mA` @ `12 V`.
- **`BOOT` button (`SW3`):** Hold `SW3` (`BOOT`) and tap `SW2` (`RST`) — or hold `SW3` while plugging USB-C — to pull `PF8-BOOT0` high via `R4`/`R15` and enter Puya's factory USB-HID ROM bootloader (`puyaisp -t hid`).

### Headers & Controls

- **`J1` (1×4, `2.54 mm` right-angle male header, Manual THT — SWD):** Recessed along the left board edge (`0 mm` `Edge.Cuts` overhang, `+5.96 mm` vertical clearance under the `8.50 mm` Uno shield mating plane), with dual-sided `F.SilkS`/`B.SilkS` pinout (`1: GND`, `2: SWCLK (PA14)`, `3: SWDIO (PA13)`, `4: 5V`) and `5V!` logic warnings.
- **`A1` (Arduino Uno R3 headers, Manual THT):** Standard Uno R3 layout with `IOREF=+5V`, `3V3` (`U2`), `5V`, `VIN` (`7–12 V` max), `D0=PB0`, `D1=PB1`, `D2=PB2`, `A6=PA6` (pin 30), `A7=PA7` (pin 1), and `SDA/SCL` = `I2C1` (`PB11`/`PB10` with `5.1 kΩ` pull-ups `R5`/`R6`).
- **Buttons & LEDs:** `SW1` (`BTN`, active-low on `PB14`/`I2C2_SDA` with `22 kΩ` pull-up `R7`), `SW2` (`RST`, active-low `NRST`), `SW3` (`BOOT`, active-high `BOOT0` to `+5V`), `D2` (green user LED on `PB13`/`D13`), `D3` (`+5V` red power LED), `D4` (`+3V3` red power LED).

### Optional DNP Components

- **Optional `VIN` barrel jack (`7–12 V` max):** `J4` barrel jack (Manual THT, DNP); `D1` `1N4007` (`C95872`), `C13` `10 µF` (`C13585`), `U3` `LDL1117S50R` (`C970558`), `C14` `4.7 µF` `0603` ceramic (`C19666`), and `U7` (`TPS2116DRLR`, `C3235557`) priority mux are SMT-populated and active whenever `7–12 V` `VIN` is supplied.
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

Follow the full step-by-step **[JLCPCB Upload Checklist](JLCPCB-CHECKLIST.md)** when preparing and submitting an order. Once boards arrive, run the **[First-Article Bench Bring-Up Test Plan](BRINGUP-TEST-PLAN.md)** (bare-SMT gate before hand-soldering `A1`/`J1`, then full 5-block post-THT verification).

- **PCB specification** (matches `B.Fab` notes): 2-layer FR4, `1.6 mm` thickness, `1 oz` copper, **ENIG** finish, green solder mask, white silkscreen, IPC-6012 Class 2, `5 × 5 mm` JLCPCB QR placeholder on `F.SilkS`.
- **Upload files from `production/`**:
  1. Gerber archive: [`production/MicroPetal_Uno_R3_gerbers.zip`](production/MicroPetal_Uno_R3_gerbers.zip)
  2. SMT BOM: [`production/bom.csv`](production/bom.csv) (`31` lines, `29` unique LCSC part numbers)
  3. SMT CPL: [`production/cpl.csv`](production/cpl.csv) (`53` Top-side placements)
- **Assembly notes**:
  - Select **Top side only** SMT assembly; through-hole headers (`A1`, `J1`) are excluded from the BOM/CPL for manual soldering.
  - [`export_jlcpcb_cpl.py`](export_jlcpcb_cpl.py) applies EasyEDA-verified per-LCSC rotation and centroid corrections (`U1`: `0°`, `D5`/`U5`/`U7`: `+270°`, `U2`/`U3`/`U6`: `+180°`, `J2`: `-1.335 mm` local Y centroid shift, `D1`/`D2`–`D4`/`Y1`/`SW1`–`SW3`: `0°`). Always verify component orientation in JLCPCB's 3D assembly preview before checkout (especially `U1`, `U2`, `U3`, `U5`, `U6`, `U7`, `D1`, `D5`, `J2`, and `D2`–`D4`).

## Related Documentation

- [Repository README](../../README.md)
- [Design review (Rev R2)](../../docs/DESIGN-REVIEW.md)
- [Schematic reference](../../docs/SCHEMATIC.md)
- [Component datasheets](../../datasheets/manifest.json)
- [First-article bring-up test plan](BRINGUP-TEST-PLAN.md)
- [Software & firmware guide](../../software/README.md)
