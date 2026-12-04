# MicroPetal Uno (Rev R2) — Complete Circuit & PCB Design Review

**Project:** MicroPetal Uno Rev R2 ([MicroPetal_Uno.kicad_sch](../MicroPetal_Uno.kicad_sch), [MicroPetal_Uno.kicad_pcb](../MicroPetal_Uno.kicad_pcb), [MicroPetal_Uno.kicad_pro](../MicroPetal_Uno.kicad_pro)) — KiCad 10, single sheet, 2-layer 1.6 mm FR-4 PCB (68.83 × 53.59 mm)  
**Date:** 2026-12-04  
**Analyzers Run:** `analyze_schematic.py`, `analyze_pcb.py --full --proximity --schematic`, `cross_analysis.py`, `analyze_emc.py`, `analyze_thermal.py`, `analyze_gerbers.py` (on [MicroPetal_Uno_R2.zip](../production/MicroPetal_Uno_R2.zip)), plus native `kicad-cli sch erc` and `kicad-cli pcb drc`.  
**Datasheets:** 22 local PDFs in [datasheets/](../datasheets/manifest.json) (no `datasheets/extracted/` cache; critical ICs, diodes, crystal, fuse, LEDs, and switches verified directly against manufacturer PDFs).  
**Not Run (Disclosed):** SPICE simulation (no `ngspice`/`ltspice`/`xyce` installed) and distributor lifecycle audit (no network access in sandbox and schematic `MPN` fields are empty).

---

## Overview

The MicroPetal Uno R2 is an Arduino Uno R3-format development board built around a Puya **PY32F071C1xU6** (ARM Cortex-M0+, 72 MHz, 1.7–5.5 V, QFN-48 + EP; also footprint-compatible with PY32F072 for an optional DNP CAN transceiver `U4`). Primary power enters via USB-C (`J2`) through a 500 mA polyfuse (`F1`) and default-bridged jumper `JP1` to `+5V`, feeding an on-board 3.3 V / 300 mA LDO (`U2`, `MIC5504-3.3YM5`), with solder jumpers `JP3` (`+5V` default / `+3V3`) and `JP7` (`VCC` default / `+3V3`) selecting MCU digital and analog supplies. USB D+/D− route directly to `PA11`/`PA12` with `SRV05-4` ESD protection (`U5`), 68 Ω series resistors (`R16`/`R17`), and a `BAT54C` Schottky clamp (`D5`) to `+3V3` to limit 5 V USB signaling.

---

## Prior Documentation Delta

Comparing against [docs/SCHEMATIC.md](SCHEMATIC.md) and [software/docs/SCHEMATIC-ANALYSIS.md](../software/docs/SCHEMATIC-ANALYSIS.md):
- **Previously noted (still open):** `U1` symbol duplicate pin 35 (`PF5` + `VSS`) and missing pin 1 (`PF9`); wrong jumper names in schematic text note (`JP2`/`JP8` vs `JP1`/`JP6`); `U4` CAN unusable on `PY32F071`; `R10` wrong part code; missing `VBUS` cap; dim green LED `D2` (22 kΩ); `A1` `D0`/`D1` UART mismatch (`PB0`/`PB1` vs `PB0`/`PB2`).
- **New hardware/manufacturing findings uncovered in this review:**
  1. **Stale R1 PCBA files in `production/`** ([bom.csv](../production/bom.csv), [positions.csv](../production/positions.csv)) omit `F1`, `R16`, `R17`, `U5`, `D5`, `R18–R20`, and `C18` — ordering PCBA with them produces a board with open-circuit USB power and data.
  2. **`Y1` (8 MHz) violates PY32F071 PLL minimum input frequency (16 MHz)** — HSE cannot drive PLL to 48 MHz USB or 72 MHz SYSCLK.
  3. **`D5` (`BAT54C`) USB clamp injects ~10–15 mA into `+3V3` against only ~1.86 mA preload**, pumping `+3V3` above 3.3 V during 5 V USB transmit bursts.
  4. **`U4` (`SN65HVD230`, DNP) is a 3.3 V-only transceiver wired to `VCC` (default +5 V)**.
  5. **`JP7` 2–3 (`+3V3`) while `VCC = +5V` violates PY32F071 `|VCC − VCCA| ≤ 300 mV`**.
  6. **`B.SilkS` `"18V Max!"` exceeds `U3` (`AMS1117-5.0`) 12 V max recommended operating `VIN`**.
  7. **`U1` QFN-48 exposed pad (`Pad 49`) has 0 vias inside the pad**; **`SW1`/`SW2` sit 0.23 mm (courtyard) / 0.48 mm (copper) from board edge**.

---

## Critical Findings

| Severity | Issue | Evidence Basis | Section |
|---|---|---|---|
| **CRITICAL** | **Stale R1 PCBA files in `production/`**: [bom.csv](../production/bom.csv) and [positions.csv](../production/positions.csv) omit `F1`, `R16`, `R17`, `U5`, `D5`, `R18–R20`, `C18` and still include DNP `R1`. Fabricating/assembling from `production/` leaves `VBUS` (`F1`) and `D+`/`D-` (`R16`/`R17`) open-circuit. | Raw-file verified | [Gerber & Production Sync](#gerber-analysis--production-sync) |
| **CRITICAL** | **`Y1` (8 MHz HSE) cannot feed PY32F071 PLL**: PY32F071 PLL only supports ×2 (`fPLL_IN` 16–24 MHz) and ×3 (`fPLL_IN` 22.12–24 MHz), and USB 48 MHz comes from PLL. An 8 MHz crystal cannot generate 48 MHz USB or 72 MHz CPU clocks. | Datasheet-verified ([`PY32F071_Datasheet_V1.4.pdf`](../datasheets/PY32F071_Datasheet_V1.4.pdf) pp. 12, 68) | [Deep Review](#deep-review-per-ic-datasheet-audit) |
| **CRITICAL** | **`U1` symbol bug (Native ERC Error `duplicate_pins`)**: Embedded `STM32F071CBUx` symbol omits pin 1 (`PF9`) and maps pin 35 to both `PF5` and hidden `VSS`/`GND`. Current PCB pad 35 is `/PF5`, so any Schematic→PCB update risks shorting `PF5` to `GND`. | Datasheet-verified ([`PY32F071_Datasheet_V1.4.pdf`](../datasheets/PY32F071_Datasheet_V1.4.pdf) p. 30) + Raw-file verified | [Analyzer Verification](#analyzer-verification) |
| **WARNING** | **USB 5 V clamp (`D5` + `R16`/`R17` + `R18‖R19`) under-preloaded & high-Z**: At `VCC = 5 V`, USB TX injects ~10–15 mA through `R16`/`R17` (68 Ω) + `D5` (`BAT54C`) into `+3V3`, while `+3V3` preload (`R18‖R19` + `D4`) sinks only ~1.86 mA and `U2` (`MIC5504`) cannot sink current — risking `+3V3` rail pump-up above 3.6 V. Also 68 Ω series + driver R exceeds USB 2.0 FS `Z_DRV` (28–44 Ω). | Datasheet-verified ([`C22466350_dual_schottky_barrier_diode_common_cathode.pdf`](../datasheets/C22466350_dual_schottky_barrier_diode_common_cathode.pdf) p. 2, [`C3021093.pdf`](../datasheets/C3021093.pdf) p. 9) + Engineering calculation | [Deep Review](#deep-review-per-ic-datasheet-audit) |
| **WARNING** | **`U4` (`SN65HVD230`, DNP) is 3.3 V-only (3.0–3.6 V) but tied to `VCC` (+5 V default)**: Populating `U4` for a PY32F072 build without moving `JP3` to `+3V3` operates `U4` 39% over max recommended `VCC`. | Datasheet-verified ([`C12084_SN65HVD230_DNP.pdf`](../datasheets/C12084_SN65HVD230_DNP.pdf) p. 6) | [Deep Review](#deep-review-per-ic-datasheet-audit) |
| **WARNING** | **`JP7` allows invalid `VCC`/`VCCA` split**: PY32F071 requires `|VCC − VCCA| ≤ 300 mV`. Default `JP7` 1–2 (`VCC`) is safe, but bridging `JP7` 2–3 (`+3V3`) with `JP3` at `+5V` creates a 1.7 V violation. | Datasheet-verified ([`PY32F071_Datasheet_V1.4.pdf`](../datasheets/PY32F071_Datasheet_V1.4.pdf) p. 61 Table 5-4) | [Power Tree](#power-tree) |
| **WARNING** | **Silkscreen `"18V Max!"` vs `U3` (`AMS1117-5.0`, DNP) 12 V operating max & wrong jumper note**: 18 V is `U3` absolute maximum (recommended operating `VIN` ≤ 12 V); at 18 V, SOT-223 hits `Tj = 125 °C` at only 64 mA. Schematic note also says *"Cut JP2 and short JP8"* instead of `JP1` and `JP6` (shorting `JP8` bypasses fuse `F1`). | Datasheet-verified ([`C347223_AMS1117-5.0_DNP.pdf`](../datasheets/C347223_AMS1117-5.0_DNP.pdf) p. 3) + Raw-file verified | [Power Analysis](#power-analysis) |
| **WARNING** | **`U1` QFN-48 exposed pad (`Pad 49`) has 0 vias inside the pad**: Pad 49 (`4.4×4.4 mm`) relies solely on thin `0.127–0.254 mm` `F.Cu` traces to reach `GND`, with nearest via 4.12 mm from center (`TV-001`). | Raw-file verified + Analyzer-derived | [PCB Layout Analysis](#pcb-layout-analysis) |
| **WARNING** | **`SW1` and `SW2` very close to bottom board edge**: Pads sit 0.48 mm (courtyard 0.23 mm) from the bottom `Edge.Cuts` line (`PM-002`), risking mechanical shear/cracking during V-score or routing depaneling. | Raw-file verified + Analyzer-derived | [PCB Layout Analysis](#pcb-layout-analysis) |
| **WARNING** | **No local capacitor on `VBUS` ahead of `F1`/`U5`**: `U5.5 (VP)` clamps `VBUS` ESD surges without a nearby `VBUS` bypass cap (`UC-001`); first `+5V` cap (`C9`/`C11`) sits downstream of `F1` and `JP1`. | Raw-file verified + Analyzer-derived | [Signal Analysis Review](#signal-analysis-review) |
| **WARNING** | **0% explicit `MPN` property coverage (`SS-001`) & `R10` part-code typo**: Schematic uses a custom `LCSC` field instead of standard `MPN` fields (`0/22` unique parts have `MPN`), `R16`/`R17` have no part code at all, and DNP `R10` (100 kΩ) carries `C25905` (5.1 kΩ). | Raw-file verified + Analyzer-derived | [Quality & Manufacturing](#quality--manufacturing) |
| **WARNING** | **Native PCB DRC has 13 `starved_thermal` warnings, 1 `copper_sliver`, 1 `silk_overlap` (`R17`), and 2 `text_height` warnings (`R12`/`R14`)** (plus `J3` pins 5–6 place `GND` directly next to `+5V` with no keying). | Raw-file verified (`kicad-cli pcb drc`) | [PCB Layout Analysis](#pcb-layout-analysis) |

---

## Component Summary

| Component Type | Count (Total / Populated / DNP) |
|---|---:|
| Resistors (`R1–R20`) | 20 (16 pop / 4 DNP) |
| Capacitors (`C1–C18`) | 18 (12 pop / 6 DNP) |
| Solder Jumpers (`JP1`, `JP3–JP8`) | 7 (7 pop) |
| ICs / Modules (`U1–U5`, `A1`) | 6 (4 pop / 2 DNP) |
| Connectors (`J1–J5`) | 5 (3 pop / 2 DNP) |
| Fiducials (`FID1–FID4`) | 4 (4 pop, all on F.Cu) |
| LEDs (`D2–D4`) | 3 (3 pop) |
| Crystals (`Y1–Y2`) | 2 (1 pop / 1 DNP) |
| Switches (`SW1–SW2`) | 2 (2 pop) |
| Diodes (`D1`, `D5`) | 2 (1 pop / 1 DNP) |
| Fuse (`F1`) | 1 (1 pop) |
| Test Points (`TP1`) | 1 (0 pop / 1 DNP) |
| **Total non-power symbols** | **71 (54 populated, 17 DNP)** |

- **Schematic statistics:** 68 nets, 290 wires, 4 no-connect markers, 6 power rails (`VBUS`, `VIN`, `+5V`, `+3V3`, `VCC`, `GND`), 1 sheet.
- **Sourcing audit:** `0/22` unique parts carry a standard `MPN` property (`SS-001` error). Most populated passives/ICs carry distributor part numbers in a custom field, except `R16`/`R17` (68 Ω, populated), `J1`, `J3`, `A1`, and `FID1–4` which have neither MPN nor distributor part number.

---

## Power Tree

```
USB-C J2 (VBUS, 5V) ──┬── U5.5 (SRV05-4 VP internal TVS clamp to GND) [NO VBUS cap]
                      └── F1 (JK-nSMD050, 500mA hold / 1A trip, R1max=0.70Ω) [JP8 bypass: OPEN]
                            └── JP1 (BRIDGED, "Cut if using AMS1117")
                                  │
Barrel J4 (DNP) ── D1 (1N4007, DNP) ── VIN (A1.8, C13 10µF DNP)
                                         └── U3 (AMS1117-5.0, DNP, C14 10µF DNP)
                                               └── JP6 (OPEN) ──┐
                                                                ▼
                                                               +5V (A1.5, J3.6; C11 1µF + C9,C10 100nF; D3/R12 5.1k)
                                                                ├── U2 (MIC5504-3.3YM5, LDO, EN=VIN, fixed 3.3V, 300mA)
                                                                │     └── +3V3 (A1.4, J3.2; C12,C18 1µF; D4/2.55k; R18‖R19 2.55k; D5.3 clamp)
                                                                └── JP3 (1–2 BRIDGED = +5V default; 2–3 = +3V3)
                                                                      └── VCC (U1.24/48, A1.2 IOREF, J1.4, J3.1/4, pull-ups, U4.3 DNP)
                                                                            │  Decoupling: C17 4.7µF + C1,C2 100nF (+ C15 100nF DNP)
                                                                            └── JP7 (1–2 BRIDGED = VCC default; 2–3 = +3V3)
                                                                                  └── U1.9 VCCA (C3 100nF)
```

- **Regulator Vref provenance:** Both `U2` (`MIC5504-3.3YM5`, fixed 3.3 V ±2% per [`C3021093.pdf`](../datasheets/C3021093.pdf) p. 4) and `U3` (`AMS1117-5.0`, fixed 5.0 V ±2% per [`C347223_AMS1117-5.0_DNP.pdf`](../datasheets/C347223_AMS1117-5.0_DNP.pdf) p. 4) are fixed-output LDOs (`vref_source`: fixed suffix, datasheet-verified).
- **`JP7` constraint (Datasheet-verified):** [`PY32F071_Datasheet_V1.4.pdf`](../datasheets/PY32F071_Datasheet_V1.4.pdf) p. 61 Table 5-4 Footnote 1 requires `|VCC − VCCA| ≤ 300 mV` during power-up and operation. Bridging `JP7` 2–3 (`+3V3`) while `JP3` is at `+5V` violates this by 1.7 V.
- **No reverse-feed protection between `JP1` and `JP6`:** Closing `JP6` without cutting `JP1` connects `U3` output directly to USB `VBUS` through `F1`.

---

## Analyzer Verification

### Component Count
- **Raw `.kicad_sch`:** 71 non-power symbols + 43 power symbols — **71/71 exact match** with `analyze_schematic.py` and **71/71 exact match** with raw `.kicad_pcb` (`analyze_pcb.py`).

### Component Pinout Verification (All Non-Trivial Components)

| Ref | Value | Package / Footprint | Datasheet Verified (PDF & Page) | Verification Status | Match |
|---|---|---|---|---|---|
| `U1` | `PY32F071C1xU6` | `QFN-48-1EP_6x6mm_P0.4mm_EP4.4x4.4mm` | [`PY32F071_Datasheet_V1.4.pdf`](../datasheets/PY32F071_Datasheet_V1.4.pdf) p. 30 Fig. 3-6, pp. 32–52, p. 83 | **Verified (datasheet)** | **MISMATCH on Sch pins 1 & 35** (pin 1 `PF9` omitted; pin 35 duplicated as `PF5` + `VSS`/GND; PCB pad 35 = `/PF5`, all other 47 pins + EP 49 match) |
| `U2` | `MIC5504-3.3YM5` | `SOT-23-5` | [`C3021093.pdf`](../datasheets/C3021093.pdf) p. 3 Pin Description, p. 14 | **Verified (datasheet)** | **Match** (`1=+5V, 2=GND, 3=+5V, 4=NC, 5=+3V3`) |
| `U3` | `AMS1117-5.0` (DNP) | `SOT-223-3_TabPin2` | [`C347223_AMS1117-5.0_DNP.pdf`](../datasheets/C347223_AMS1117-5.0_DNP.pdf) p. 1 Sec. 4 | **Verified (datasheet)** | **Match** (`1=GND, 2/Tab=VOUT, 3=VIN`) |
| `U4` | `SN65HVD230` (DNP) | `SOIC-8` | [`C12084_SN65HVD230_DNP.pdf`](../datasheets/C12084_SN65HVD230_DNP.pdf) pp. 1, 4 | **Verified (datasheet)** | **Pinout match; SUPPLY MISMATCH** (`VCC` defaults to +5 V vs 3.0–3.6 V spec) |
| `U5` | `SRV05-4` | `SOT-23-6` | [`C20615829_ESD_Protection_Diodes_with_Low_Clamping_Voltage_SOT-23-6.pdf`](../datasheets/C20615829_ESD_Protection_Diodes_with_Low_Clamping_Voltage_SOT-23-6.pdf) pp. 1, 5 Option 1, p. 7 Fig. 9 | **Verified (datasheet)** | **Match** (`1=D-, 2=GND, 3=D+, 5=VBUS, 4/6=NC`) |
| `D5` | `BAT54C` | `SOT-23` | [`C22466350_dual_schottky_barrier_diode_common_cathode.pdf`](../datasheets/C22466350_dual_schottky_barrier_diode_common_cathode.pdf) p. 1 SOT23 Top View | **Verified (datasheet)** | **Match** (`1=A1(D-), 2=A2(D+), 3=K(+3V3)`) |
| `J2` | `HC-TYPE-C-16P-01A` | `USB_C_Receptacle_HCTL_HC-TYPE-C-16P-01A` | [`HC-TYPE-C-16P-01A_USB-C_(USB_TYPE-C)_Receptacle_Connector_16_Position_Surface_Mount_Right_Angle.pdf`](../datasheets/HC-TYPE-C-16P-01A_USB-C_%28USB_TYPE-C%29_Receptacle_Connector_16_Position_Surface_Mount_Right_Angle.pdf) p. 1 Pin Table | **Verified (datasheet)** | **Match** (all 16 pins + shield) |
| `Y1` | `TX32258M4DBDD2T` (8 MHz) | `Crystal_SMD_3225-4Pin` | [`TX32258M4DBDD2T_Crystal_8MHz_±10ppm_10pF_SMD3225-4P.pdf`](../datasheets/TX32258M4DBDD2T_Crystal_8MHz_%C2%B110ppm_10pF_SMD3225-4P.pdf) p. 2 | **Verified (datasheet)** | **Pinout match** (`1/3=XTAL, 2/4=GND`); **Freq incompatible with PLL** |
| `F1` | `JK-nSMD050` | `Fuse_1206` | [`JK-NSMD050_Polymeric_PTC_Resettable_Fuse_6V_500mA_Surface_Mount_1206.pdf`](../datasheets/JK-NSMD050_Polymeric_PTC_Resettable_Fuse_6V_500mA_Surface_Mount_1206.pdf) pp. 1, 3 | **Verified (datasheet)** | **Match** (2-pin non-polarized, 6 V / 500 mA hold) |
| `SW1`, `SW2` | `TS-1187A-B-A-B` | `SW_SPST_TL3342` | [`TS-1187A-B-A-B_Tactile_Switch_SPST_160gf_1.5mm_5.1mm_x_5.1mm_Surface_Mount.pdf`](../datasheets/TS-1187A-B-A-B_Tactile_Switch_SPST_160gf_1.5mm_5.1mm_x_5.1mm_Surface_Mount.pdf) p. 1 | **Verified (datasheet)** | **Match** (A–B / C–D pairing and pad envelope compatible) |
| `D2` | `KT-0805G` (Green) | `LED_0805` | [`KT-0805G_Emerald_Green_525nm_LED_Indication_-_Discrete_2.6V~3.1V_0805.pdf`](../datasheets/KT-0805G_Emerald_Green_525nm_LED_Indication_-_Discrete_2.6V~3.1V_0805.pdf) pp. 2–3 | **Verified (datasheet)** | **Match** (anode to `R9`, cathode to `PB13`/`D13`, active-low) |
| `D3`, `D4` | `NCD0805R1` (Red) | `LED_0805` | [`NCD0805R1_Red_630nm_LED_Indication_-_Discrete_1.6V~2.6V_0805.pdf`](../datasheets/NCD0805R1_Red_630nm_LED_Indication_-_Discrete_1.6V~2.6V_0805.pdf) pp. 1–2 | **Verified (datasheet)** | **Match** (cathodes to `GND`) |
| `D1`, `Y2` | `1N4007`, `32768Hz` (DNP) | `D_SMA`, `SMD_3215-2P` | [`C95872_1N4007_DNP.pdf`](../datasheets/C95872_1N4007_DNP.pdf), [`C32346_32768Hz_DNP.pdf`](../datasheets/C32346_32768Hz_DNP.pdf) | **Raw-file verified** | **Match** (`D1` cathode to `VIN`; `Y2` across `PC14`/`PC15`) |
| `R*`, `C*`, `JP*`, `FID*`, `TP1`, `J1`, `J3–J5`, `A1` | Passives / Headers | Standard | — | **Skipped / Raw-file verified** | All 71 footprints match schematic 1-to-1 |

### Pinout Ambiguity & Plausibility
- Only `D5` (`BAT54C`, SOT-23) has package-dependent pinout variants (`BAT54`, `BAT54A`, `BAT54C`, `BAT54S`). Confirmed against [`C22466350_dual_schottky_barrier_diode_common_cathode.pdf`](../datasheets/C22466350_dual_schottky_barrier_diode_common_cathode.pdf) p. 1: `BAT54C` is common-cathode on pin 3 (`+3V3`), anodes on pins 1 (`D-`) and 2 (`D+`), matching both the schematic symbol and PCB `SOT-23` pad coordinates (`1=(-0.94,-0.95)`, `2=(-0.94,+0.95)`, `3=(+0.94,0)`).

### Connector Pinout Tables (Raw-file verified on both Schematic & PCB)

| Connector | Pin | Net | Function / Note |
|---|---:|---|---|
| `J1` (1×4 SWD) | 1 / 2 / 3 / 4 | `GND` / `PA14` / `PA13` / `VCC` | `SWCLK` = pin 2, `SWDIO` = pin 3, target ref = pin 4 (`VCC`). No `NRST` on `J1`. |
| `J3` (2×3 Boot/Power) | 1 / 2 / 3 / 4 / 5 / 6 | `VCC` / `+3V3` / `BOOT0` / `VCC` / `GND` / `+5V` | Shunt **3–4** pulls `BOOT0` high via `R4`. **Caution:** pins **5 (`GND`) & 6 (`+5V`)** are adjacent — a misplaced shunt dead-shorts `+5V` to `GND`. |
| `J5` (1×3 CAN, DNP) | 1 / 2 / 3 | `CAN_H` / `GND` / `CAN_L` | Standard 3-pin CAN breakout (unusable with PY32F071). |
| `A1` (Arduino Uno R3) | 1..32 | `PA0–PA7`, `PB0–PB15`, `RST`, `VCC`, `+3V3`, `+5V`, `GND`, `VIN` | Note: `D0=PB0`, `D1=PB1` (no USART TX on `PB1`; USART3 TX is `D2=PB2`), `SDA/SCL=PB11/PB10` (separate from `A4/A5=PA4/PA5` DACs). |

### Schematic ↔ PCB Cross-Reference
- **Component count:** 71 schematic = 71 PCB (**100% match**).
- **Footprints:** 71/71 exact match.
- **Pin-net vs pad-net (all 71 components checked):** **70/71 exact match**; the sole discrepancy is `U1` pin 35 (`sch=['GND', 'PF5']` vs `pcb='/PF5'`) caused by the duplicate pin 35 in `U1`'s embedded symbol.
- **DNP routing:** DNP parts (`U3`, `U4`, `D1`, `J4`, `J5`, `Y2`, `C6–C8`, `C13–C15`, `R1`, `R8`, `R10`, `R11`, `TP1`) are intentionally routed as optional assembly footprints on the PCB (expected for multi-variant / user-populated options).

---

## Deep Review (Per-IC Datasheet Audit)

### 1. `U1` — Puya `PY32F071C1xU6` (`PY32F071_Datasheet_V1.4.pdf`)
- **CRITICAL — `Y1` (8 MHz) incompatible with PLL (`fPLL_IN` & USB 48 MHz):** Per Fig. 2-1 (p. 12) and Table 5-17 (p. 68), the PLL has only ×2 (`fPLL_IN` 16–24 MHz) and ×3 (`fPLL_IN` 22.12–24 MHz) multipliers (`fPLL_OUT` 32–72 MHz), and the USB 48 MHz clock is fed from the PLL. With `Y1 = 8 MHz`, HSE cannot drive the PLL to 48 MHz (USB FS) or 72 MHz (max SYSCLK). Recommend changing `Y1` to **24 MHz** (`×2 = 48 MHz` USB, `×3 = 72 MHz` SYSCLK) or **16 MHz** (`×3 = 48 MHz`).
- **CRITICAL — Symbol Pin 1 / Pin 35 defect:** QFN-48 Fig. 3-6 (p. 30) and Table 3-2 (pp. 32, 46) define Pin 1 = `PF9` and Pin 35 = `PF5` (not `VSS`). Fix the embedded symbol before regenerating netlists.
- **WARNING — `VCCA`/`VCC` tracking limit:** Table 5-4 Footnote 1 (p. 61) limits `|VCC − VCCA| ≤ 300 mV`. Keep `JP7` in 1–2 (`VCC`) unless `JP3` is also moved to `+3V3` (2–3).
- **WARNING — USB 5 V clamping (`D5` + `R16`/`R17` + `R18‖R19`):** `PA11`/`PA12` are `COM_U` (5 V-tolerant USB PHY I/O, p. 31 Table 3-1) powered from `VCCIO`/`VCC` (Fig. 2-2 p. 13). At `VCC = 5.0 V`, driving `D+` or `D-` high through `R16`/`R17` (68 Ω) + ~25–35 Ω driver `R_DS(on)` into `D5` (`BAT54C`, `VF ≈ 0.35–0.40 V` at 10–15 mA per `C22466350...pdf` p. 2) injects:
  $$I_{\text{clamp}} \approx \frac{5.0\text{ V} - (3.3\text{ V} + 0.35\text{ V})}{68\ \Omega + 27\ \Omega} \approx 14.2\text{ mA}$$
  However, total idle sink current on `+3V3` is only `3.3 V / (5.1k ‖ 5.1k) + (3.3 - 1.85) / 2.55k = 1.29 + 0.57 = 1.86 mA`. Because `U2` (`MIC5504-3.3YM5`) cannot sink current when enabled, sustained USB TX bursts will pump `+3V3` upward toward ~4.4–4.6 V (`C12+C18 = 2 µF` rises by 0.3 V in ~60 µs), pushing `D+`/`D-` above USB 2.0 FS `VOH(max) = 3.6 V` and stressing 3.3 V peripherals on `A1.4`. Additionally, `R16 = R17 = 68 Ω` yields ~95 Ω total output impedance (~2× USB 2.0 FS `Z_DRV = 28–44 Ω`). **Recommendation:** Run `JP3` at `+3V3` for compliant USB operation, or if 5 V USB clamping is retained, add an active 3.3 V shunt clamp (e.g., TLV431) and evaluate lower series resistance (22–33 Ω if 3.3 V-powered).
- **PASS — `NRST` & `BOOT0`:** `NRST` (`U1.7`) has 5.1 kΩ pull-up (`R13`, in parallel with internal 30–70 kΩ `RPU`, p. 70 Table 5-24) + 100 nF (`C16`, τ = 0.51 ms) + `SW2` — clean. `PF8-BOOT0` (`U1.44`, internal pull-down enabled by default per p. 52 Footnote 3) has `R4` (5.1 kΩ) + `R15` (100 kΩ pull-down); shorting `J3` 3–4 drives `BOOT0` to `0.95 × VCC` (> `0.7 VCC` `VIH`, p. 69 Table 5-22) — clean.
- **PASS — Decoupling & Operating Current:** `C1`/`C2` (100 nF, 1.76/2.22 mm from `U1`), `C17` (4.7 µF, 3.74 mm), and `C3` (100 nF on `VCCA`, 3.17 mm) provide solid supply bypassing for `IDD(run)` = 8.4 mA typ / 12.7 mA max @ 72 MHz (p. 63 Table 5-7; `IVCC`/`IVSS` abs max 150 mA, p. 60 Table 5-2).
- **INFO — No CAN on PY32F071:** Confirmed in Table 1-1 (p. 7) — no CAN controller on `PY32F071`; `U4` footprint applies only to `PY32F072` builds.

### 2. `U2` — Micrel/Microchip `MIC5504-3.3YM5` (`C3021093.pdf`)
- **PASS — Topology & Caps:** `VIN = EN = +5V` (within 2.5–5.5 V operating range, p. 4), `CIN = 1 µF X7R` (`C11`, 2.18 mm) + `100 nF` (`C9`, 1.38 mm), `COUT = 2 × 1 µF X7R` (`C12` 2.04 mm, `C18`). Meets ≥1 µF low-ESR X5R/X7R ceramic requirement (p. 9).
- **NOTE — Thermal current limit in SOT-23-5:** Datasheet `θJA = 253 °C/W`, `Tj(max) = 125 °C` (p. 4). At 5.0 V → 3.3 V (`1.7 V` drop), continuous output current before hitting `Tj = 125 °C` is `(125 − 25) / (253 × 1.7) ≈ 232 mA` at 25 °C ambient (~151 mA at 60 °C), below the 300 mA electrical rating. Fine for on-board loads (~2 mA at 5 V `VCC`, or ~15 mA at 3.3 V `VCC`), but keep shield loads on `3V3` under ~150 mA.

### 3. `U5` — onsemi `SRV05-4` (`C20615829...pdf`)
- **PASS — Pinout & USB Protection:** Wired per **Option 1** (p. 5) and Fig. 9 (p. 7): `IO1 = D-`, `IO2 = D+`, `VN = GND`, `VP = VBUS`. Provides ±30 kV IEC 61000-4-2 air/contact ESD protection on `D+`/`D-` (3.0 pF typ / 5.0 pF max, p. 2) **and** 300 W (8×20 µs) surge clamping on `VBUS` (`VRWM = 5.0 V`, `VBR ≥ 6.0 V`).
- **NOTE:** `VBUS` lacks a local bypass cap right at `U5.5` (first cap is on `+5V` after `F1`/`JP1`). Adding a 100 nF–1 µF cap on `VBUS` near `J2`/`U5.5` lowers ESD clamping inductance.

### 4. `U3` (`AMS1117-5.0`, DNP) & `U4` (`SN65HVD230`, DNP)
- **`U4` (`SN65HVD230`, `C12084_SN65HVD230_DNP.pdf` p. 6):** **WARNING** — Recommended operating `VCC = 3.0–3.6 V` (abs max 6 V). Tied to `VCC` (default +5 V). Must either rewire `U4.3` to `+3V3` (and run `U1` at 3.3 V so `CAN_TX` doesn't exceed `VCC + 0.5 V`), or specify a 5 V-capable transceiver for 5 V `VCC` builds. `Rs` (`U4.8`) pull-up `R10` (100 kΩ, defaults to standby > 0.75 VCC) + `R8` (5.1 kΩ to `PC13`, pulls `Rs` low to ~0.05 VCC / ~5 kΩ slope control per p. 21 Fig. 33) is electrically sound, though `R10` has wrong part code `C25905` (5.1 kΩ) and `R11` value is `"Rt"` instead of `"120"`.
- **`U3` (`AMS1117-5.0`, `C347223_AMS1117-5.0_DNP.pdf` pp. 3–6):** **WARNING** — Recommended `VIN` ≤ 12 V (18 V is abs max; update `B.SilkS` `"18V Max!"` to `"7–12V"`). Also datasheet specifies 22 µF tantalum output cap for full-load stability (p. 5–6); `C14` is 10 µF ceramic MLCC (low ESR can cause light/heavy-load ringing on classic 1117 LDOs).

---

## Signal Analysis Review

- **USB-C & Protection (`J2`, `R2`/`R3`, `F1`, `U5`, `D5`, `R16`/`R17`):**
  - `CC1`/`CC2` have separate 5.1 kΩ ±1% pull-downs (`R2`, `R3`) to `GND` — **PASS** (USB-C sink compliant).
  - `R1` (1.5 kΩ to `+3V3`) is DNP (correct if relying on PY32F071 internal USB FS D+ pull-up, though verify against PY32F071 ROM USB-HID bootloader behavior!).
  - `F1` (`JK-nSMD050`, [`JK-NSMD050_Polymeric_PTC_Resettable_Fuse_6V_500mA_Surface_Mount_1206.pdf`](../datasheets/JK-NSMD050_Polymeric_PTC_Resettable_Fuse_6V_500mA_Surface_Mount_1206.pdf) p. 3): `Vmax = 6.0 V`, `Ihold = 0.50 A` (0.35 A @ 60 °C), `Itrip = 1.0 A`, `R1max = 0.70 Ω` (up to 0.35 V drop at 500 mA).
- **Crystal (`Y1`, `C4`/`C5`):**
  - `TX32258M4DBDD2T` (`CL = 10 pF`, `ESR = 250 Ω max`, `DL = 100 µW max`, `±10 ppm`) with `C4 = C5 = 15 pF` C0G → `C_eff = 7.5 + C_stray(3–5 pF) = 10.5–12.5 pF` (well matched to 10 pF, though `ESR = 250 Ω` is higher than the 30 Ω test condition in `PY32F071` Table 5-13 p. 66 — verify startup margin or pick ≤80 Ω ESR when changing to 16/24 MHz).
- **LED Circuits (Datasheet-verified):**
  - `D2` (`KT-0805G`, green, `VF = 2.6–3.1 V @ 5 mA`, `IFmax = 30 mA`): `R9 = 22 kΩ` → **~0.11 mA at 5 V**, **~0.03 mA at 3.3 V** (very dim / barely visible at 3.3 V; consider 1.5–4.7 kΩ).
  - `D3` (`NCD0805R1`, red, `VF = 2.0 V typ`, `IFmax = 25 mA`): `R12 = 5.1 kΩ` on `+5V` → **~0.59 mA** (good).
  - `D4` (`NCD0805R1`, red): `R14‖R20 = 2.55 kΩ` on `+3V3` → **~0.51 mA** (good).
- **I²C Buses:**
  - `I2C1` (`PB10`/`PB11` → `A1.32`/`A1.31`): `R5 = R6 = 5.1 kΩ` pull-ups to `VCC` — standard for 100–400 kHz.
  - `I2C2` (`PB13`/`PB14` → `D13`/`D12`): shared with `D2` (active-low LED via 22 kΩ to `VCC`), `SW1` (pull-up `R7 = 22 kΩ` to `VCC`), and SPI2 SCK/MISO. Note pressing `SW1` shorts `D12`/`SPI2_MISO` to `GND`.
- **RC Reset (`R13`/`C16`):** 5.1 kΩ × 100 nF → `τ = 0.51 ms` (`fc = 312 Hz`). Clean.
- **Voltage Divider (`R4`/`R15` on `BOOT0`):** 5.1 kΩ series / 100 kΩ pull-down → 0.952 ratio when `J3` 3–4 is bridged. Clean.
- **Decoupling Summary (Analyzer + Raw-file verified):**

| Rail | Populated Caps | Total µF | Closest to Primary IC | Notes |
|---|---:|---:|---:|---|
| `VBUS` | 0 | 0.0 µF | — | **WARNING (`UC-001`):** No cap ahead of `F1`/`U5.5` |
| `+5V` | 3 (`C11` 1 µF, `C9`/`C10` 100 nF) | 1.2 µF | 1.38 mm (`C9`→`U2`) | Adequate (`C6` DNP) |
| `+3V3` | 2 (`C12`, `C18` 1 µF) | 2.0 µF | 2.04 mm (`C12`→`U2`) | Meets `MIC5504` ≥1 µF spec |
| `VCC` | 3 (`C17` 4.7 µF, `C1`/`C2` 100 nF) | 4.9 µF | 1.76 mm (`C1`→`U1`) | Good (`C15` DNP for `U4`) |
| `VCCA` | 1 (`C3` 100 nF) | 0.1 µF | 3.17 mm (`C3`→`U1`) | Good |
| `VIN` | 0 (`C13` 10 µF DNP) | 0.0 µF | 3.75 mm (`C13`→`U3`) | Populate `C13`/`C14` if `U3` mounted |

---

## Power Analysis

- **Power Budget:** Typical active load on USB (`VCC = +5V`) is ~12–16 mA (`U1` 8.4–12.7 mA @ 72 MHz + `D3` 0.6 mA + `D4` 0.5 mA + `R18‖R19` 1.3 mA + `U2` Iq 0.04 mA) — well within USB 500 mA and `F1` 500 mA hold current, leaving ~450+ mA headroom for shields.
- **Inrush Current:** Total populated board capacitance behind `F1` is `1.2 + 2.0 + 4.9 + 0.1 = 8.2 µF`, well under USB 2.0 max `10 µF` inrush limit (and naturally limited by `F1` `Rmin = 0.15 Ω` + USB cable impedance). Note: populating optional `C6`/`C14` could push total hot-plug capacitance over 10 µF.
- **Voltage Derating:** All populated ceramic caps (`C1–C3`, `C9–C10`, `C16`: 50 V X7R; `C11–C12`, `C18`: 50 V X7R; `C4–C5`: 50 V C0G; `C17`: 16 V X5R) have ≥3× voltage derating on 3.3–5 V rails.
- **Sleep Current (Analyzer-derived):** Continuous board quiescent draw is dominated by power indicators and `+3V3` preload (`D3` ~0.59 mA + `D4` ~0.51 mA + `R18‖R19` ~1.29 mA ≈ **2.4 mA** baseline, vs `U1` Stop current of ~5–130 µA). Not intended for coin-cell/deep-sleep battery operation without removing LEDs/preload.

---

## Standards Compliance (IPC-2221A / Class 2 General Electronics)

- **Conductor Spacing:** Max populated voltage is 5 V (≤15 V; IPC-2221A Table 6-1 requires ≥0.10 mm external). Actual min spacing is `0.1295 mm` (min rule `0.127 mm`) — **PASS**.
- **Current Capacity (1 oz / 35 µm external copper, ΔT = 10 °C):**
  - Main trunks for `VBUS` (0.5 mm, ~1.2 A), `+5V` (0.5–1.0 mm, ~1.2–2.0 A), `+3V3` (0.25–1.0 mm, ~0.7–2.0 A), `VCC` (0.5–1.0 mm) are adequate.
  - **Minor bottleneck:** `/VIN` has a `1.29 mm` segment at `0.127 mm` (~0.45–0.5 A @ ΔT = 10 °C) near DNP `D1` — widen to ≥0.5 mm if `U3` (1 A LDO) will be populated. The `0.127 mm` segments on `+5V` (1.39 mm to `C9`), `/VBUS` (0.25 mm stub), and `VCC` (18.87 mm to pull-ups and DNP `U4`) carry low current and are electrically safe.
- **Annular Ring:** All 149 vias are `0.8 mm` pad / `0.4 mm` drill → `0.20 mm` annular ring (exceeds IPC-2221A Class 2 0.05 mm and fab standard 0.125 mm) — **PASS**.

---

## Design Analysis (Native ERC & Schematic Quality)

- **Native `kicad-cli sch erc` (excluding library-path warnings):**
  - **1× `duplicate_pins` ERROR:** `U1` pin 35 (`PF5` vs hidden `VSS`/`GND`) — **Real bug, must fix.**
  - **1× `pin_to_pin` ERROR:** `A1.4 (3V3, power_out)` connected to `U2.5 (VOUT, power_out)` — benign symbol pin-type collision.
  - **3× `power_pin_not_driven` ERRORs:** `#PWR01 (+3V3)`, `U1.9 (VCCA)`, `A1.8 (VIN)` — add `PWR_FLAG` on `VBUS`, `VIN`, and `VCCA` (also clears analyzer `RS-001` warnings).
  - **2× `unconnected_wire_endpoint` WARNINGs:** Two 8.89 mm dangling horizontal wires at `(90.17, 142.24)` and `(90.17, 144.78)` — cosmetic cleanup.
  - **6× `isolated_pin_label` / `NT-001` WARNINGs:** Unused MCU GPIOs `PA8`, `PA9`, `PA10`, `PA15`, `PF5`, `PF6` have net labels without no-connect flags — benign if intentional, recommend no-connect markers or breakout pads.
  - **18× `multiple_net_names` WARNINGs:** Dual functional labels attached to the same wires (e.g., `PA13`/`SWDIO`, `PB15`/`SPI2_MOSI`) — benign documentation habit, though KiCad picks one alphabetically for the netlist.

---

## PCB Layout Analysis

- **Board Overview:** 68.834 × 53.594 mm (Arduino Uno R3 outline), 2 copper layers (`F.Cu`, `B.Cu`, 1 oz / 0.035 mm Cu, 1.51 mm FR-4 core, 1.6 mm total thickness), 71 footprints (63 front, 8 back — all 8 back footprints are copper-only solder jumpers `JP1/JP3–JP7`, `TP1`, and THT Arduino header `A1`), 807 track segments, 149 through-hole vias (`0.8/0.4 mm`), 2 filled GND zones (`USB_GND` on F.Cu priority 1 + full-board `GND` on F.Cu/B.Cu priority 0), **0 unrouted nets** (100% routed, 1 single unified `GND` island).
- **USB Differential Pair (`D+`/`D-`):**
  - Total length: `D+` (`28.60 mm`) + `PA12` (`1.55 mm`) = **30.15 mm**; `D-` (`30.06 mm`) + `PA11` (`1.55 mm`) = **31.61 mm**; **delta = 1.46 mm** (0 vias, all `F.Cu`, `0.3 mm` width) — **well within USB 2.0 FS ±25 mm spec**.
  - On 2-layer 1.51 mm FR-4, 0.3 mm trace / 0.15 mm gap is above 90 Ω (~105–130 Ω depending on coplanar `USB_GND` coupling), which is acceptable at 12 Mbps FS over 31 mm.
- **Thermal / Ground Pad Vias (`U1`):**
  - `U1` pad 49 (`GND`, 4.4×4.4 mm exposed pad) is connected through **0 thermal vias** (analyzer `TV-001` flagged 1/9 min via proximity heuristic; raw PCB inspection confirms 0 vias physically inside the 4.4×4.4 mm pad, nearest via is 4.12 mm from U1 center). Add at least 4–9 tented/plugged ground vias (`0.3 mm` drill) inside pad 49 for low-inductance grounding and reflow reliability.
- **Edge Clearances (`PM-002`):**
  - `SW1` and `SW2` (`TS-1187A` on `SW_SPST_TL3342`): pad copper is **0.48 mm** and courtyard **0.23 mm** from bottom board edge (`y = 105.41 mm`) — **WARNING**; nudge inward by ≥0.5–1.0 mm if V-scored/routed panelized.
  - `D1` (0.66 mm, DNP) and `J5` (0.67 mm, DNP): acceptable for hand-soldering, marginal for V-score depaneling.
  - `J2` (USB-C), `J4` (Barrel), and `A1` courtyard overhangs are **intentional edge-mount / board-outline geometry**.
- **Native `kicad-cli pcb drc` (excluding library-path warnings and 4 intentional `J2` exclusions in `.kicad_pro`):**
  - **0 errors**, **0 unconnected items**.
  - **13× `starved_thermal` warnings** (1 spoke instead of 2 on GND pads of `R18`, `R19`, `J1.1`, `C2`, `C5`, `C7`, `C8`, `Y1.2/4`, `J2.A12/B1/S1`) — verify/reduce zone thermal gap (`0.508 mm` is quite wide for 0402/QFN/USB-C pads; `0.25 mm` gap / `0.25–0.3 mm` spokes will resolve nearly all 13 warnings and improve `Y1`/`C2`/`J2` ground return!).
  - **1× `copper_sliver`** on `F.Cu` — clean up by increasing zone `min_thickness` or tweaking trace spacing.
  - **1× `silk_overlap`** (`R17` refdes overlaps `R17` silkscreen) and **2× `text_height`** (`R12`, `R14` refdes 0.70 mm vs 0.80 mm rule).
- **DFM Assessment:** Standard capability tier (`min_track = 0.127 mm`, `min_spacing = 0.1295 mm`, `min_drill = 0.40 mm`, `min_annular = 0.20 mm`, 0 DFM violations).

---

## Thermal Analysis

- **`analyze_thermal.py`:** Score **100/100**, 0 findings, estimated `U2` (`MIC5504-3.3YM5`) `Tj = 33.5 °C` (`P_diss = 0.034 W` at 20 mA, margin `91.5 °C` to `125 °C`).
- **Manual Worst-Case Checks (Datasheet-verified):**
  - `U2` (`θJA = 253 °C/W`, [`C3021093.pdf`](../datasheets/C3021093.pdf) p. 4) at 200 mA external `3V3` shield load from 5 V: `P_diss = 0.34 W` → `Tj = 25 + 86 = 111 °C` (safe at 25 °C ambient, exceeds `125 °C` above 39 °C ambient).
  - `U3` (`AMS1117-5.0`, DNP, `θJA = 120 °C/W`, [`C347223_AMS1117-5.0_DNP.pdf`](../datasheets/C347223_AMS1117-5.0_DNP.pdf) p. 3) at `VIN = 12 V` and 150 mA: `P_diss = 1.05 W` → `ΔT = 126 °C` → `Tj = 151 °C` (thermal shutdown!). Keep `VIN` to 7–9 V if `U3` is mounted for >100 mA loads.

---

## EMC & Cross-Domain Analysis

- **`analyze_emc.py`:** Risk score **64/100** (15 error, 31 warning, 20 info — all `GP-001` are heuristic pre-compliance screening on a 2-layer board).
  - **Root cause of `GP-001` / `RP-001`:** On a 2-layer board with `B.Cu` routing (242 segments), traces on `B.Cu` naturally cut slots in the `B.Cu` ground pour, causing reference-plane gaps under `F.Cu` traces (including `/PA13` SWDIO 44% coverage, `/PA14` SWCLK 25%, `/PA11` 75%, `/PA12` 88%, `PF1` crystal 92%) and 10 layer-transition vias lacking a nearby GND stitching via within 3 mm.
  - **`BE-001`:** `/PA6` (1.27 mm from edge) and `/I2C1_SCL` (1.40 mm from edge) run close to the board perimeter — low-speed signals, low practical risk, though keeping traces ≥1.5 mm inside a perimeter GND pour is cleaner.
  - **96 GND stitching vias** across the board (`TS-DET`) — strong baseline for a 2-layer board.
- **`cross_analysis.py`:** 2 informational `EG-001` items (`J4` barrel jack and `J2` USB-C `CC`/`VBUS` lines). No `CC-001` connector current violations and no `DA-001` decoupling errors.

---

## Gerber Analysis & Production Sync

- **`analyze_gerbers.py` on [production/MicroPetal_Uno_R2.zip](../production/MicroPetal_Uno_R2.zip):**
  - **0 findings** (`GR-001`–`GR-005` all pass). Generator: `KiCad,Pcbnew,10.0.5`.
  - **Layer completeness:** All 9 layers (`F.Cu`, `B.Cu`, `F.Mask`, `B.Mask`, `F.Paste`, `B.Paste` [empty — 0 bottom SMD parts], `F.SilkS`, `B.SilkS`, `Edge.Cuts`) + `PTH.drl` + `NPTH.drl` present and aligned.
  - **Dimensions & Drills:** `68.83 × 53.59 mm` (exact match to `.kicad_pcb`); 207 total holes = 149 vias (`0.4 mm`, exact match to `.kicad_pcb`), 54 component holes (`4× 0.6 mm`, `2× 0.65 mm` NPTH, `48× 1.0 mm`), 4 mounting holes (`3.2 mm` NPTH).
  - **Gerbers & [netlist.ipc](../production/netlist.ipc) ARE Rev R2** (confirmed `U5`, `D5`, `F1`, `R16–R20`, `C18`, `JP1/6/7/8` present in `netlist.ipc` and via count 149 matches `.kicad_pcb`).
- **CRITICAL SYNC FAILURE — [production/bom.csv](../production/bom.csv), [production/positions.csv](../production/positions.csv), and [production/designators.csv](../production/designators.csv) are STALE (Rev R1):**
  - Missing from `bom.csv` & `positions.csv`: **`F1`, `U5`, `D5`, `R16`, `R17`, `R18`, `R19`, `R20`, `C18`** (and `JP1`/`JP6–JP8` from `positions.csv`).
  - Incorrectly included as populated in `bom.csv`: **`R1` (`1k5`, marked DNP in R2 schematic)** and `C6` (`NC`).
  - **Must regenerate `bom.csv`, `positions.csv`, and `designators.csv` directly from Rev R2 `.kicad_sch`/`.kicad_pcb` before any PCBA order!**

---

## Quality & Manufacturing

- **Assembly Complexity:** Single-sided SMD reflow (`F.Cu` only; `B.Paste` empty — 0 bottom pick-and-place parts!), 0.4 mm fine-pitch QFN-48 (`U1`) + 0402 passives (`C1–C5`, `C9–C10`, `C16`, `R2–R6`, `R12–R20`).
- **Test Coverage (`TE-001`):** Only 1 dedicated test point (`TP1`, DNP), though `A1`, `J1`, and `J3` headers expose nearly all power and I/O rails for probing.
- **Component Lifecycle Status:** Not performed (no network access in sandbox and schematic `MPN` fields are empty).
- **Ordering Notes (from `.kicad_pcb` stackup & DFM):**
  - **Layers / Thickness / Copper:** 2-layer, `1.6 mm` FR-4, `1 oz` (`0.035 mm`) outer copper, standard DFM tier (`≥0.127 mm` trace/space, `≥0.4 mm` drill).
  - **Surface Finish:** Stackup currently lists `copper_finish: "None"` — specify **ENIG** (recommended for 0.4 mm pitch QFN-48 `U1` planarity) or lead-free HASL at order time.
  - **Stencil:** Recommend **0.10–0.12 mm stainless stencil** for `F.Paste` (`U1` 0.4 mm QFN-48 + 0402 passives; `B.Paste` not needed).
  - **Assembly:** Single-side SMD reflow on top; THT headers (`A1`, `J1`, `J3`) wave/hand-soldered after reflow.

---

## False Positives / Reviewer Overrides

| Rule / Check | Analyzer Output | Reviewer Triage & Rationale |
|---|---|---|
| `UC-002` (Schematic USB) | "No ESD/TVS protection on VBUS at J2" | **False Positive (Datasheet-verified):** `U5` (`SRV05-4`) pin 5 (`VP`) connects directly to `VBUS`; per `C20615829...pdf` p. 5 Option 1, its internal 300 W surge diode protects `VBUS` to `GND`. |
| `PM-001` (PCB, 7× error) | Courtyard overlaps between `A1` and `JP1`, `JP3–JP7`, `TP1` | **False Positive (Raw-file verified):** `A1` (`Arduino_UNO_R3_WithMountingHoles`) has a board-spanning courtyard on `B.Cu` that intentionally encloses bottom solder jumpers/test points. |
| `FD-001` (PCB, warning) | "No fiducials on B.Cu (7 SMD components)" | **False Positive (Raw-file verified):** All 7 `B.Cu` "SMD" footprints are bare-copper solder jumpers (`JP1`, `JP3–JP7`) and `TP1` (`B.Paste` is empty); no bottom-side pick-and-place assembly exists. |
| `XT-001` (EMC, info) | Close trace spacing between `/D+` and `/D-` | **False Positive:** Intentional USB differential pair. |
| `GP-004` (EMC, warning) | "Low ground plane fill ratio (49%)" | **Partial False Positive:** The 49% ratio is only on the small `101.9 mm²` `USB_GND` F.Cu keep-in zone; the main `GND` zone fills `2705 mm²` on `B.Cu` (~77% of `3505 mm²` outline) and `2211 mm²` on `F.Cu` (~63%). |
| `CC-002` (PCB, 20× warning) | Narrow signal traces at `0.127 mm` | **Downgraded to Benign / Suggestion:** 0.127 mm (5 mil) is standard for low-current GPIO/I²C/crystal signals on a 0.4 mm QFN fanout and passes standard fab DFM. |
| `PR-003` (Schematic, warning) | "CAN transceiver U4: no 120R termination" | **Downgraded to Suggestion:** `R11` is present across `CAN_H`/`CAN_L` (DNP with `U4`), just labeled `"Rt"` instead of `"120"`. |
| `ERC pin_to_pin` (Native) | `A1.4 (3V3)` vs `U2.5 (VOUT)` | **False Positive:** Artifact of Arduino header symbol declaring `3V3` as `power_out`. |

---

## All Issues & Suggestions

| Severity | Issue | Detail & Actionable Fix |
|---|---|---|
| **CRITICAL** | Stale R1 PCBA files (`production/bom.csv`, `positions.csv`, `designators.csv`) | Missing `F1`, `U5`, `D5`, `R16–R20`, `C18`; includes DNP `R1`. Re-export BOM/CPL from Rev R2 KiCad files before PCBA ordering. |
| **CRITICAL** | `Y1` (8 MHz) incompatible with PY32F071 PLL (`fPLL_IN ≥ 16 MHz`) | `PY32F071_Datasheet_V1.4.pdf` pp. 12, 68: PLL only multiplies ×2 (16–24 MHz in) or ×3 (22.12–24 MHz in). Replace `Y1` with **24 MHz** (for 48 MHz USB & 72 MHz CPU) or **16 MHz** crystal (≤80 Ω ESR) with matching load caps. |
| **CRITICAL** | `U1` symbol duplicate pin 35 & missing pin 1 | Fix embedded symbol: add pin 1 = `PF9`, remove hidden pin 35 = `VSS` (keep pin 35 = `PF5` and pin 49 = `VSS`). |
| **WARNING** | `D5` (`BAT54C`) 5 V USB clamp overdrives `+3V3` preload & `R16`/`R17` 68 Ω high-Z | ~14 mA clamp current vs 1.86 mA `+3V3` preload pumps `+3V3` rail during 5 V USB TX; 68 Ω exceeds USB FS 28–44 Ω `Z_DRV`. Prefer 3.3 V `VCC` for USB, or add active 3.3 V shunt clamp + review series resistance. |
| **WARNING** | `U4` (`SN65HVD230`, DNP) 3.3 V-only IC on 5 V default `VCC` | `C12084_SN65HVD230_DNP.pdf` p. 6: max operating `VCC = 3.6 V`. Rewire `U4.3` to `+3V3` (or document mandatory `JP3 = 2–3` / use 5 V transceiver). |
| **WARNING** | `JP7` allows `|VCC − VCCA| = 1.7 V` (limit 300 mV) | `PY32F071_Datasheet_V1.4.pdf` p. 61 Table 5-4. Add silkscreen/doc warning never to set `JP7 = 2–3` while `JP3 = 1–2`, or remove `JP7` and feed `VCCA` from `VCC` via ferrite bead. |
| **WARNING** | `B.SilkS` `"18V Max!"` & wrong schematic jumper note (`JP2`/`JP8`) | Change silkscreen to `"7–12V Max"` (per `AMS1117` p. 3 operating max) and fix schematic note to `"Cut JP1 and short JP6"`. |
| **WARNING** | `U1` QFN-48 exposed pad (`Pad 49`) has 0 thermal/ground vias | Add 4–9 tented vias (`0.3 mm` drill) inside pad 49 connecting directly to `B.Cu` `GND` plane. |
| **WARNING** | `SW1` / `SW2` edge clearance (0.48 mm copper / 0.23 mm courtyard) | Shift `SW1`/`SW2` inward by ≥0.5–1.0 mm away from bottom `Edge.Cuts`. |
| **WARNING** | No bypass capacitor on `VBUS` ahead of `F1`/`U5.5` | Add `100 nF`–`1 µF` ceramic cap on `VBUS` adjacent to `J2`/`U5.5`. |
| **WARNING** | 0% standard `MPN` fields & `R10` wrong part code (`C25905`) | Populate `MPN` properties (including `R16`/`R17`), fix `R10` part code to `C25741` (100 kΩ), and rename `R11` value to `120`. |
| **WARNING** | 13 native DRC `starved_thermal` warnings + `copper_sliver` + `R17` silk overlap | Reduce GND zone thermal relief gap (`0.508 mm` → `0.25 mm`) and spoke width (`0.508 mm` → `0.25–0.3 mm`), fix `R17` refdes overlap and `R12`/`R14` 0.7 mm text height. |
| **SUGGESTION** | `D2` green LED very dim with `R9 = 22 kΩ` | At 5 V `I ≈ 0.11 mA`; at 3.3 V `I ≈ 0.03 mA`. Reduce `R9` to `2.2 kΩ`–`4.7 kΩ`. |
| **SUGGESTION** | `J3` pin 5 (`GND`) adjacent to pin 6 (`+5V`) | High accidental short hazard when placing a `BOOT0` shunt on `J3`; add clear silkscreen box around pins `3–4` (`BOOT`) or separate `GND`/`+5V`. |
| **SUGGESTION** | Widen `/VIN` 0.127 mm stub near `D1` & add `C14` ESR note | Widen `/VIN` stub to ≥0.5 mm for `U3` 1 A capability; note `AMS1117` prefers tantalum or 0.5–1 Ω series ESR on `C14`. |
| **SUGGESTION** | Clean up schematic ERC cosmetics & add GND vias near `B.Cu` transitions | Remove 2 dangling wires at `(90.17, 142.24/144.78)`, add `PWR_FLAG`s, place no-connects on unused MCU pins, and add GND stitching vias near `RP-001` layer transitions (especially SWD/I²C/CAN). |

---

## Positive Findings

1. **Clean USB-C physical layer fundamentals:** Separate 5.1 kΩ `CC1`/`CC2` pull-downs (`R2`/`R3`), proper `SRV05-4` Option 1 ESD protection (`U5`), and `F1` 500 mA resettable polyfuse on `VBUS`.
2. **Tightly matched, single-layer USB routing:** `D+`/`D-` stay entirely on `F.Cu` with 0 vias, length-matched within `1.46 mm` (vs ±25 mm USB 2.0 FS budget), with `U5` placed immediately downstream of `J2`.
3. **Excellent local decoupling placement:** All populated ICs (`U1`, `U2`) have bypass capacitors within `1.38–3.74 mm` on the same side, meeting `MIC5504` X7R ceramic stability requirements.
4. **Single-sided SMD assembly & strong grounding baseline:** All populated SMD parts are on `F.Cu` (cutting assembly cost), with 96 GND stitching vias and 0 unrouted nets / 1 unified `GND` island.
5. **High-quality local datasheet hygiene:** 22 manufacturer PDFs already archived in `datasheets/`, enabling direct pin- and spec-level verification.

---

## Not Performed / Review Limits

- **SPICE simulation not performed:** No SPICE simulator (`ngspice`, `ltspice`, `xyce`) is installed in this environment; RC reset (`R13`/`C16`), `BOOT0` divider (`R4`/`R15`), and `D5` USB clamp transient behavior were evaluated analytically rather than simulated.
- **Component lifecycle & temperature audit not performed:** Sandbox has no network access to distributor APIs and schematic `MPN` fields are blank (`0/22` parts).
- **Datasheet extraction cache (`datasheets/extracted/`) not present:** All datasheet checks above were performed directly against the local manufacturer PDFs in `datasheets/` (cited by filename and page/table).
- **Mechanical/3D shield clearance not checked:** Physical clearance of `SW1`/`SW2` and `J1`/`J3` under stacked Arduino Uno shields should be confirmed visually in KiCad 3D viewer.

---

## Final Verdict

**NOT READY FOR PCBA AS-IS (Revisions Required Before Ordering).**  
While the bare R2 Gerbers (`production/MicroPetal_Uno_R2.zip`) pass all Gerber/DRC connectivity checks and a hand-assembled R2 board will power up and boot on internal HSI, **three critical blockers** must be addressed before fabrication/PCBA:
1. **Regenerate `production/bom.csv` and `production/positions.csv`** from Rev R2 (current files are stale R1 and leave `F1` and `R16`/`R17` unpopulated, making USB power and data open-circuit).
2. **Change `Y1` from 8 MHz to 24 MHz (or 16 MHz)** if crystal-clocked USB 48 MHz or 72 MHz PLL operation is required.
3. **Fix `U1`'s embedded symbol** (missing pin 1 `PF9` and duplicate pin 35 `PF5`/`VSS`) before any schematic-to-PCB update.

Before spinning R3, also address the **high-value warnings**: add thermal/ground vias inside `U1` pad 49, resolve the `D5` 5 V USB clamp preload / `R16`/`R17` impedance trade-off, move `SW1`/`SW2` further from the board edge, fix `U4` 3.3 V supply compatibility and `"18V Max!"` silkscreen/jumper notes, and relax the GND zone thermal relief gap to clear the 13 `starved_thermal` DRC warnings.
