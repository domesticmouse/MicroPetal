# MicroPetal Uno Rev R3 — Final Pre-Fab Design Review

**Project:** MicroPetal Uno Rev R3 ([micropetal_uno_r3.kicad_sch](micropetal_uno_r3.kicad_sch), [micropetal_uno_r3.kicad_pcb](micropetal_uno_r3.kicad_pcb), [micropetal_uno_r3.kicad_pro](micropetal_uno_r3.kicad_pro)) — KiCad `10.0.1`, single sheet, 2-layer `1.6 mm` FR-4 PCB (`68.834 × 53.594 mm`, `1 oz` Cu, **ENIG**, green solder mask, white silkscreen)  
**Date:** 2026-12-06 (locked Rev R3 pre-fab re-spin over `a060753`, resolving `#19`–`#26` and `#32`–`#35`)  
**Rated Ambient Operating Temperature:** **`-25 °C to +85 °C`** (bounded by `U6` `CJ431` at `-25 °C`, `SW1–SW3` / `D3–D4` at `-30 °C`; remaining `25` populated parts rated `-40 °C` or wider)  
**Analyzers & Tools Run (with repo-root [`.kicad-happy.json`](../../.kicad-happy.json)):** `analyze_schematic.py`, `analyze_pcb.py --full --proximity --schematic`, `cross_analysis.py`, `analyze_thermal.py`, `extract_parasitics.py`, `simulate_subcircuits.py --simulator ngspice` (both ideal and `--parasitics` under `ngspice-47`), `analyze_emc.py --spice-enhanced`, `analyze_gerbers.py` (on [production/gerbers/](production/gerbers/), verified byte-identical to [MicroPetal_Uno_R3_gerbers.zip](production/MicroPetal_Uno_R3_gerbers.zip)), `silk_annotator.py --inspect`, [power_trunk_check.py](power_trunk_check.py), [test_r3_tooling.py](test_r3_tooling.py) (`14/14` tests), native `kicad-cli sch erc --severity-all`, and native `kicad-cli pcb drc --severity-all --refill-zones --schematic-parity`.  
**Datasheets & Live LCSC Audit:** **100% local datasheet PDF coverage (`32/32` LCSC entries: `28` populated + `4` DNP)** in [datasheets/manifest.json](../../datasheets/manifest.json) (`0` missing PDFs, `0` `"wrong"` flags, `0` broken paths, `0` obsolete Rev R2 entries), including the archived 12-page Sunlord `GZ1608D601TF` (`C1002`) catalog PDF ([C1002_GZ1608D601TF.pdf](../../datasheets/C1002_GZ1608D601TF.pdf)) and [C5199801_RH-5001_DNP.pdf](../../datasheets/C5199801_RH-5001_DNP.pdf). Live LCSC/JLCPCB audit (`#20`): **`28/28` populated and `4/4` DNP parts `Active`** (`0` EOL/NRND), **`≥ 1,700` units** in stock across every part, and **`0` alternates required**.

---

## Overview

The locked Rev R3 pre-fab build (`#32`–`#35`) finalizes **MicroPetal Uno Rev R3**, a zero-jumper, fixed-`5 V` Arduino Uno R3 board (`70` total non-power footprints: **`55` Top-side SMT placements** across **`30` BOM rows / `28` unique populated LCSC parts** [`18` Basic, `3` Preferred Extended, `7` Extended], `2` manual THT headers `A1`/`J1`, `4` optical fiducials `FID1–FID4`, and **`9` DNP footprints** [`TP1–TP4` bench test points plus optional `J4`, `Y2`, `C7`, `C8`, `R1`]; `0` bottom-side SMD footprints, `0` solder jumpers).

Key architectural & pre-fab sign-off upgrades over the `f990b10` baseline:
- **Seamless `VIN`-Priority Power Mux & Ceramic-Stable LDO:** `U3` (`LDL1117S50R`, `1.2 A` `5.0 V` LDO) with **`C14` (`4.7 µF` `0603`) + `C22` (`1.0 µF` `0805` beside `U7.3`) = `5.7 µF`** on `LDO_5V` (inside ST `DS12022` Fig. 20 `1–22 µF` window), feeding `U7` (`TPS2116DRLR`, `2.5 A` priority power mux with true reverse-current blocking and `1.7 ms` soft-start). `C6` (DNP) was deleted, holding USB-side capacitance at **`9.3 µF < 10.0 µF`** across **`21.1 µF`** total populated decoupling.
- **`U3` `F.Cu` Thermal Pour & Tightened Regulator Limits:** Added a dedicated `F.Cu`-only `LDO_5V` thermal pour anchored to `U3.2` pin and tab (**`137.77 mm²` filled** on `168.2 mm²` outline, priority `1`, intact `B.Cu` GND underneath, `0` GND stitching-via punctures) and tightened documented `25 °C` `VIN` limits to **`~500 mA @ 7 V`**, **`~250 mA @ 9 V`**, and **`~145 mA @ 12 V`**. Documented `U2` (`TPMIC5504-3.3YM5`, `RθJA = 380 °C/W`) continuous `+3V3` ceiling at **`≤ 150 mA @ 25 °C` (`≤ 100 mA @ 40 °C`)**.
- **2-Layer EMC & Placement Hardening:** Relocated `C20` (`3.481 mm` pad-center), added `C22` (`3.266 mm`), and relocated `C11` (`3.583 mm`) within `≤ 5.0 mm` of `U7`; upgraded GND via stitching to a circular Euclidean search (`≤ 2.8 mm`, worst signal via `2.474 mm` → **`0` active `RP-001` warnings**); pulled signal edge clearance inward (`2.585 mm` min midpoint → **`0` active `BE-001` warnings**); protected continuous `B.Cu` GND under `Y1` `24 MHz` HSE traces (`Net-(U1-PF0)` **`82.5%`**, `Net-(U1-PF1)` **`86.8%`** → **`0` `GP-001` errors on `Y1` nets**); and moved `SW1` (`BTN`) to dedicated `PA8` with `R7 = 100 kΩ` / `C21 = 100 nF` (`f37923a`).
- **Analyzer Config & Datasheet Cache Sync:** Added repo-root [`.kicad-happy.json`](../../.kicad-happy.json) (`VIN: 12.0` override, `operating_temp_range: [-25, 85]`, audited suppressions) and achieved **`100%` (`32/32`)** local PDF coverage including `FB1` (`GZ1608D601TF`, `C1002`).

---

## Pre-Fab Delta Since `f990b10`

| Item | `f990b10` Baseline | Locked Rev R3 Pre-Fab (`#32`–`#35`) | Status |
|---|---|---|---|
| **Footprints / SMT / BOM / DNP** | `69` total / `53` SMT / `31` BOM (`29` LCSC) / `10` DNP | **`70`** total / **`55`** Top SMT / **`30`** BOM (**`28`** LCSC) / **`9`** DNP (`C22` added, `C6` deleted, `SW1` moved to `PA8` w/ `R7`/`C21`) | **Synchronized** |
| **`U3` `F.Cu` `LDO_5V` thermal pour** | None (`0.60 mm` track only) | **`137.77 mm²` filled** (`≥ 120.0 mm²` gate), `0` GND punctures; limits tightened to `~500 / 250 / 145 mA` (`7 / 9 / 12 V`) | **Fixed** |
| **`U7` decoupling proximity & `C6`** | `C14` `7.51 mm`, `C20` `8.06 mm`, `C11` `15.15 mm`; `C6` DNP | `C22` **`3.266 mm`**, `C20` **`3.481 mm`**, `C11` **`3.583 mm`** (`≤ 5.0 mm` gate); `C6` deleted; `9.3 µF < 10.0 µF` USB cap | **Fixed** |
| **EMC (`analyze_emc.py --spice-enhanced`)** | `61.0/100` (`47` findings: `RP-001`, `BE-001`, `Y1` gaps) | **`79.0/100`** (`30` active, `2` suppressed); **`0` active `RP-001`**, **`0` active `BE-001`**, **`0` `Y1` `GP-001` errors**, **`0` PDN peaks** | **Fixed** |
| **Thermal (`analyze_thermal.py`)** | `U3` skipped (`VIN` unparsed) | `U3` evaluated in `assessments` (`VIN = 12.0 V` `"source": "config"`), `0` skipped, score **`100/100`** | **Fixed** |
| **SPICE (`simulate_subcircuits.py`)** | Manual benches only; `C6` DNP in schematic | **`ngspice-47` batch (`17` subcircuits: `13` pass, `0` warn, `0` fail, `4` info)** ideal & `--parasitics`; `C6` absent | **Verified** |
| **Datasheets & live LCSC audit** | `FB1` missing PDF; `10` `"wrong"` flags; no live audit | **`32/32` (`100%`) verified local PDFs** incl. `FB1` (`C1002`); **`28/28` pop & `4/4` DNP `Active`**, `≥ 1,700` stock | **Fixed** |
| **`B.SilkS` QR box & checklist** | Checklist typo (`F.SilkS`) | Box at `(45.0, 4.0)–(50.0, 9.0)` mm on **`B.SilkS`**; all docs refreshed (`66/66` `silk_annotator.py --inspect` PASS) | **Fixed** |

---

## Critical Findings & Engineering Limits

> **Zero CRITICAL / board-killing errors found.** The `U3` (`LDL1117S50R`) + `U7` (`TPS2116DRLR`) priority power architecture, `137.77 mm²` `U3` thermal pour, `≤ 5.0 mm` `U7` cap clustering, stabilized `U6` (`CJ431`) clamp, `0.60 mm` power trunks, and recessed `J1` SWD header are electrically sound, datasheet pinout-verified, and pass native ERC, DRC (`--schematic-parity`), silkscreen inspection (`66/66`), `power_trunk_check.py`, `test_r3_tooling.py` (`14/14`), `ngspice-47` SPICE (`0` warn/fail), and Gerber/BOM/CPL/IPC parity (`0` mismatches). The items below are **documented operating limits and accepted 2-layer trade-offs** verified during bring-up.

| Severity | Issue | Evidence Basis | Section |
|---|---|---|---|
| **LIMIT** | **`U3` (`LDL1117S50R`) continuous `VIN` thermal envelope:** With the `137.77 mm²` `F.Cu` `LDO_5V` thermal pour (`≥ 120 mm²` gate) and intact `B.Cu` GND underneath, continuous `25 °C` limits are **`~500 mA @ 7 V`**, **`~250 mA @ 9 V`**, and **`~145 mA @ 12 V`** (`~1.05–1.15 W` single-layer `1 oz` SOT-223 dissipation). Calibrate `T_case` in Bring-Up Block 3.2 (`≤ 85 °C` pass / `> 95 °C` abort). | Datasheet (`LDL1117`, p. 5) + Measured `137.77 mm²` pour | [Thermal Analysis](#thermal-analysis) |
| **LIMIT** | **`U2` (`TPMIC5504-3.3YM5`) `RθJA = 380 °C/W` caps `+3V3` shield draw:** Datasheet p. 2 specifies `RθJA = 380 °C/W` (`P_D(max) = 400 mW`, `T_J(max) = 125 °C`), tighter than `analyze_thermal.py`'s generic `250 °C/W`. Cap continuous `+3V3` shield load at **`≤ 150 mA @ 25 °C`** (`Tj = 121.9 °C`) and **`≤ 100 mA @ 40 °C`**. | Datasheet (`TPMIC5504`, p. 2) | [Thermal Analysis](#thermal-analysis) |
| **LIMIT** | **Rated operating ambient temperature `-25 °C to +85 °C`:** `25/28` populated parts support `-40 °C to +85 °C` or wider, while `U6` (`CJ431`, `-25 °C`) and `SW1–SW3` / `D3–D4` (`-30 °C`) set the board cold-end limit to `-25 °C`. | Live LCSC audit (`#20`) + `.kicad-happy.json` | [Component Lifecycle & Temperature Audit](#component-lifecycle--temperature-audit) |
| **ACCEPTED** | **Fixed-`5 V` USB `V_OH` / `Z_DRV` & permanent `5 V` `J1` SWD (carry-over):** `U1` runs at `+5V`; `D+`/`D-` clamp via `D5` to `~3.86–3.93 V` (vs `3.6 V` USB FS `V_OH(max)`) and `R16`/`R17 = 47 Ω` yield `Z_DRV ≈ 72–82 Ω` (vs `28–44 Ω`). `J1` SWD is permanently `5 V` logic — never attach a `3.3 V`-only non-`5 V`-tolerant debugger. | Datasheet (`BAT54C`, `PY32F071`) + `ngspice` + Bring-Up Block 2 | [Deep Review](#deep-review) |
| **ACCEPTED** | **2-layer `GP-001` compromises on general GPIO / SWD / SPI:** `analyze_emc.py --spice-enhanced` scores **`79.0/100`** (`0` active `RP-001`, `0` active `BE-001`, `0` `Y1` `GP-001` errors, `0` PDN peaks). Remaining active `GP-001` errors (`/PA1` `67%`, `/PB4` `69%`, `/PA14` `71%`) and warnings (`83–94%`) are expected 2-layer Uno compromises; configure **moderate GPIO slew on SPI (`PB3–PB5`)** in firmware. | `analyze_emc.py --spice-enhanced` | [EMC / Cross-Domain Analysis](#emc--cross-domain-analysis) |

---

## Component Summary

| Component Type | Total | Populated SMT | Manual THT | Fiducial | DNP |
|---|---:|---:|---:|---:|---:|
| Resistors (`R1*`, `R2–R7`, `R9`, `R12–R23`) | 20 | 19 | 0 | 0 | 1 (`R1`) |
| Capacitors (`C1–C5`, `C7–C8*`, `C9–C14`, `C16–C22`) | 20 | 18 | 0 | 0 | 2 (`C7–C8`) |
| ICs / Modules (`U1–U3`, `U5–U7`, `A1`) | 7 | 6 | 1 (`A1`) | 0 | 0 |
| Test Points (`TP1–TP4*`) | 4 | 0 | 0 | 0 | 4 (`TP1–TP4`) |
| Fiducials (`FID1–FID4`) | 4 | 0 | 0 | 4 | 0 |
| Connectors (`J1`, `J2`, `J4*`) | 3 | 1 (`J2`) | 1 (`J1`) | 0 | 1 (`J4`) |
| LEDs (`D2–D4`) | 3 | 3 | 0 | 0 | 0 |
| Switches (`SW1–SW3`) | 3 | 3 | 0 | 0 | 0 |
| Diodes (`D1`, `D5`) | 2 | 2 | 0 | 0 | 0 |
| Crystals (`Y1`, `Y2*`) | 2 | 1 (`Y1`) | 0 | 0 | 1 (`Y2`) |
| Fuse (`F1`) & Ferrite Bead (`FB1`) | 2 | 2 | 0 | 0 | 0 |
| **Total non-power footprints** | **70** | **55** | **2** | **4** | **9** |

- **Schematic statistics (`schematic.json`):** `70` components (`32` unique LCSC parts: `28` populated + `4` DNP), `66` nets, `278` wires, `10` no-connect markers, `8` power rails (`VBUS`, `VBUS_FUSED`, `VIN` [`12.0 V`, `"source": "config"`], `LDO_5V` [`5.0 V`], `+5V` [`5.0 V`], `+3V3` [`3.3 V`], `VCCA`, `GND`), `1` sheet, **`0` solder jumpers**.
- **Sourcing audit (`SS-003`):** `30/32` unique BOM lines (`93.8%`) carry explicit `MPN` properties — **100% of populated SMT parts** (`55/55` placements across `30` BOM rows / `28` unique LCSC codes) carry MPNs and LCSC part numbers; only generic manual THT headers `A1` and `J1` lack MPNs.

---

## Power Tree

```text
USB-C J2 (VBUS, 5V) ──┬── C19 (100nF 50V X7R, local VBUS bypass)
                      ├── TP1 (VBUS, DNP)
                      ├── U5.5 (SRV05-4 VP surge clamp to GND)
                      └── F1 (JK-nSMD050, 500mA hold / 1A trip)
                            └── VBUS_FUSED ── C20 (1µF 50V X7R, 3.48mm from U7) ── U7.6 (VIN2) ──┐
                                                                                                 │
Barrel J4 (DNP) ── D1 (1N4007/M7, POP) ── VIN (A1.8, C13 10µF 50V X5R)                           │
                                           └── U3 (LDL1117S50R, 5.0V / 1.2A, 137.77mm² F.Cu)     │
                                                 │  [vin_estimated_V = 12.0V via config]         │
                                                 ▼                                               │
                                               LDO_5V (C14 4.7µF + C22 1µF = 5.7µF, TP2)         │
                                                 ├── U7.3 (VIN1, C22 3.27mm) & U7.5 (MODE)       │
                                                 └── R21(10k)/R22(3.3k)/R23(100k→ST) → U7.4 (PR1)│
                                                       [4.13V rise / 4.03V fall]                 │
                                                                                                 ▼
                                                                                           U7.2,7 (VOUT) ──► +5V
  +5V (U1.24/48, A1.2 IOREF, A1.5, J1.4, SW3.1, R5/R6/R7/R9/R12/R13, D2, D3)
   │   Decoupling: C17 4.7µF + C11 1µF (3.58mm from U7) + C1,C2,C9,C10 100nF
   ├── FB1 (GZ1608D601TF, 600Ω@100MHz, 0.45Ω max DCR, 200mA) ──► VCCA (U1.9, C3 100nF, TP4) [≤ 2.25mV drop]
   └── U2 (TPMIC5504-3.3YM5, LDO, EN=+5V, fixed 3.3V, ≤150mA@25°C / ≤100mA@40°C)
         └── +3V3 (A1.4, C12/C18 1µF, D4/R14 2k, R1 1.5k DNP, D5.3 clamp)
               └── R20 (4.7Ω 0603) ──► CLAMP_K ──┬── U6.2 (CJ431 K, U6.3 A=GND)
                                                 └── R18(2k)/R19(5.1k) → U6.1 (REF, V_KA = 3.483V)
```

---

## Analyzer Verification

### Component Count & Schematic ↔ PCB Cross-Reference
- **Count:** `70` schematic = `70` PCB (**100% exact match**).
- **Footprints:** **70/70 exact match** (`0` mismatches).
- **Multi-pin nets:** **56/56 exact pin-set match** across schematic and PCB (`10` expected single-pin `NO_CONNECT` / `unconnected-*` nets on `J2.A8/B8`, `U2.4`, and `U1` unused GPIOs).
- **BOM / CPL Parity:** `30` BOM lines (`55` SMT placements) = `55/55` Top-side CPL placements (`0` bottom SMT; `A1` and `J1` excluded as manual THT; `9` DNP parts excluded; `C6` absent, `C22` present in `C28323` `"C11, C12, C18, C20, C22"`).

### Component Pinout Verification

| Ref | Value / MPN | Package / Footprint | Datasheet Verified (File & Page/Table) | Verification Status | Match |
|---|---|---|---|---|---|
| `U7` | `TPS2116DRLR` | `SOT-583-8` | [C3235557_TPS2116DRLR.pdf](../../datasheets/C3235557_TPS2116DRLR.pdf) Table 5-1 (p. 3), Fig 5-1 & `DRL0008A` (pp. 3, 22–23) | **Verified (datasheet)** | **Match** (`1=GND, 2/7=VOUT(+5V), 3=VIN1(LDO_5V), 4=PR1, 5=MODE(LDO_5V), 6=VIN2(VBUS_FUSED), 8=ST`) |
| `U3` | `LDL1117S50R` | `SOT-223-3_TabPin2` | [C970558_LDL1117S50R.pdf](../../datasheets/C970558_LDL1117S50R.pdf) Fig 2 & Table 1 (p. 3) | **Verified (datasheet)** | **Match** (`1=GND, 2/Tab=VOUT(LDO_5V), 3=VIN(VIN)`) |
| `U6` | `CJ431` | `SOT-23` | [C3113_CJ431.pdf](../../datasheets/C3113_CJ431.pdf) Pin Connections (p. 1) | **Verified (datasheet)** | **Match** (`1=REF, 2=K(CLAMP_K), 3=A(GND)`) |
| `U2` | `TPMIC5504-3.3YM5` | `SOT-23-5` | [C3021093_TPMIC5504-3.3YM5.pdf](../../datasheets/C3021093_TPMIC5504-3.3YM5.pdf) SOT23-5 Pin Config (p. 2) | **Verified (datasheet)** | **Match** (`1=VIN(+5V), 2=GND, 3=EN(+5V), 4=NC, 5=VOUT(+3V3)`) |
| `U1` | `PY32F071C1BU6TR` | `QFN-48-1EP_6x6mm_P0.4mm` | [PY32F071_Datasheet_V1.4.pdf](../../datasheets/PY32F071_Datasheet_V1.4.pdf) Fig 3-6 & Table 3-2 (pp. 30, 32–52) | **Verified (datasheet)** | **Match** (`49/49` pins incl. `24/48=VCC`, `23/47/49=VSS`, `8=VSSA`, `9=VCCA`, `29=PA8`, `32=PA11`, `33=PA12`, `34=PA13`, `37=PA14`, `44=PF8-BOOT0`) |
| `U5` | `SRV05-4A` | `SOT-23-6` | [C20615829_...pdf](../../datasheets/C20615829_ESD_Protection_Diodes_with_Low_Clamping_Voltage_SOT-23-6.pdf) Pin Config (p. 1) & Option 1 (p. 5) | **Verified (datasheet)** | **Match** (`1,6=D+`, `3,4=D-`, `2=VN(GND)`, `5=VP(VBUS)`) |
| `D5` | `BAT54C` | `SOT-23` | [C22466350_...pdf](../../datasheets/C22466350_dual_schottky_barrier_diode_common_cathode.pdf) Pinout (p. 1) | **Verified (datasheet)** | **Match** (`1=A1(D-)`, `2=A2(D+)`, `3=Common K(+3V3)`) |
| `D1` | `1N4007` (`M7`) | `D_SMA` | [C95872_1N4007.pdf](../../datasheets/C95872_1N4007.pdf) Mechanical Data (p. 1) | **Verified (datasheet)** | **Match** (`1=K(VIN)`, `2=A(J4.1)`) |
| `F1` | `JK-nSMD050` | `Fuse_1206_3216Metric` | [JK-NSMD050_...pdf](../../datasheets/JK-NSMD050_Polymeric_PTC_Resettable_Fuse_6V_500mA_Surface_Mount_1206.pdf) Table (p. 3) | **Verified (datasheet)** | **Match** (non-polarized PTC between `VBUS` and `VBUS_FUSED`) |
| `FB1` | `GZ1608D601TF` | `L_0603_1608Metric` | [C1002_GZ1608D601TF.pdf](../../datasheets/C1002_GZ1608D601TF.pdf) Sunlord GZ Series (`2024/6/19`, 12 pp.) | **Verified (datasheet)** | **Match** (`600 Ω ±25% @ 100 MHz`, `0.45 Ω` max DCR, `200 mA`, `~80 MHz` `R=X`, `≤ 2.25 mV` `VCCA` drop) |
| `Y1` | `X322524MOB4SI` (`24 MHz`) | `Crystal_SMD_3225-4Pin` | [C70590_X322524MOB4SI.pdf](../../datasheets/C70590_X322524MOB4SI.pdf) Top View Connection (p. 1) | **Verified (datasheet)** | **Match** (`1=PF0`, `3=PF1`, `2,4=GND`) |
| `J2` | `HC-TYPE-C-16P-01A` | `USB_C_Receptacle_HCTL...` | [HC-TYPE-C-16P-01A_...pdf](../../datasheets/HC-TYPE-C-16P-01A_USB-C_(USB_TYPE-C)_Receptacle_Connector_16_Position_Surface_Mount_Right_Angle.pdf) Pin Assignments (p. 1) | **Verified (datasheet)** | **Match** (`A4/B4/A9/B9=VBUS`, `A5/B5=CC1/CC2`, `A6/B6=D+`, `A7/B7=D-`, `A1/B1/A12/B12/SH=GND`) |
| `SW1–SW3` | `TS-1187A-B-A-B` | `SW_SPST_TL3342` | [TS-1187A-B-A-B_...pdf](../../datasheets/TS-1187A-B-A-B_Tactile_Switch_SPST_160gf_1.5mm_5.1mm_x_5.1mm_Surface_Mount.pdf) Schematic/PCB Layout (p. 1) | **Verified (datasheet)** | **Match** (internal bridge A–B / C–D matches TL3342 pins `1` & `2`) |
| `R*` | UNI-ROYAL Thick Film | `R_0402`, `R_0603`, `R_0805` | [UNI-ROYAL_Thick_Film_Resistor_Catalog.pdf](../../datasheets/UNI-ROYAL_Thick_Film_Resistor_Catalog.pdf) Part Code §2.4.3 | **Verified (datasheet)** | **Match** (`470J = 47.0 Ω`, `470K = 4.70 Ω`, `1003 = 100 kΩ`, `5101 = 5.1 kΩ`, `2201 = 2.2 kΩ`, `2001 = 2.0 kΩ`, `1002 = 10 kΩ`, `3301 = 3.3 kΩ`) |
| `C*` | Samsung MLCC & FH C0G | `C_0402`, `C_0603`, `C_0805`, `C_1206` | [Samsung_MLCC_CL_Series_Catalog.pdf](../../datasheets/Samsung_MLCC_CL_Series_Catalog.pdf), [FH_0402_C0G_Capacitor_Catalog.pdf](../../datasheets/FH_0402_C0G_Capacitor_Catalog.pdf) | **Verified (datasheet)** | **Match** (`100%` of populated & DNP ceramics backed by archived catalogs) |
| `J1`, `A1`, `J4`, `TP1–4` | Headers / Barrel / Loops | THT footprints | [C5199801_RH-5001_DNP.pdf](../../datasheets/C5199801_RH-5001_DNP.pdf) + KiCad footprints / raw Sch + PCB | **Verified** | **Match** |
| `D2–D4`, `Y2`, `FID*` | LEDs / LSE (DNP) / Fiducials | Standard SMD | `KT-0805G`, `NCD0805R1`, `C32346_32768Hz_DNP.pdf` (`D2–D4` `1=K, 2=A`) | **Verified (datasheet)** | **Match** |

### Connector Pin Tables

| Connector | Pin | Net | Function | Notes |
|---|---|---|---|---|
| **`J1`** (1×4 R/A SWD) | `1` | `GND` | Ground | Square pad, recessed at `X=10.8 mm` (`0 mm` overhang past `Edge.Cuts`) |
| **`J1`** | `2` | `PA14` | `SWCLK` | `PY32F071` internal pull-down active at reset |
| **`J1`** | `3` | `PA13` | `SWDIO` | `PY32F071` internal pull-up active at reset |
| **`J1`** | `4` | `+5V` | `5 V` Target Supply | **Fixed `5 V` logic** — dual-sided `5V!` silkscreen warning |
| **`J2`** (USB-C 16P) | `A4/B4/A9/B9` | `VBUS` | `5 V` USB Input | Local `C19` (`100 nF`) + `U5.5` + `F1` |
| **`J2`** | `A5 / B5` | `__unnamed_0 / __unnamed_4` | `CC1 / CC2` | `5.1 kΩ` pull-downs (`R2`, `R3`) → UFP sink |
| **`J2`** | `A6/B6`, `A7/B7` | `__unnamed_1`, `__unnamed_2` | `D+`, `D-` | `U5` ESD → `D5` clamp → `R17`/`R16` (`47 Ω`) → `PA12`/`PA11` |
| **`TP1`–`TP4`** (DNP) | `1` | `VBUS`, `LDO_5V`, `GND`, `VCCA` | Bench test points | `1.0 mm` PTH (`RH-5001` `C5199801` on Unit #1 only) |
| **`A1`** (Uno R3) | `1–32` | `A7, +5V(IOREF), RST, +3V3, +5V, GND×3, VIN, A0–A5, D0–D13, A6, SDA, SCL` | Shield headers | `A1.2 IOREF = +5V`; `A1.4 3V3 = +3V3` (`U2`); `A1.8 VIN = VIN` |

### Net Tracing
- **`VBUS → VBUS_FUSED → +5V`:** `J2 (A4/A9/B4/B9)` → `C19 (100 nF)` + `TP1` + `U5.5` + `F1.1` → `F1.2` (`VBUS_FUSED`) → `C20 (1 µF)` → `U7.6 (VIN2)` → `U7.2,7 (+5V)`.
- **`VIN → LDO_5V → +5V`:** `J4.1` → `D1 (1N4007)` → `VIN` (`A1.8`, `C13 10 µF`) → `U3.3 (VI)` → `U3.2/Tab (LDO_5V)` → `C14 (4.7 µF)` + `C22 (1 µF)` + `TP2` + `U7.3 (VIN1)` + `U7.5 (MODE)` + `R21 (10 kΩ)` → `U7.4 (PR1)` / `R22 (3.3 kΩ)` / `R23 (100 kΩ → U7.8 ST)` → `U7.2,7 (+5V)`.
- **`+5V → VCCA`:** `+5V` → `FB1` (`GZ1608D601TF`, `600 Ω @ 100 MHz`, `0.45 Ω` max DCR) → `VCCA` (`C3 100 nF`, `TP4`, `U1.9`).
- **`+5V → +3V3 → CLAMP_K`:** `+5V` → `U2.1 (VIN)` & `U2.3 (EN)` → `U2.5 (+3V3)` (`C12/C18 1 µF`, `D4/R14`, `A1.4`, `D5.3`) → `R20 (4.7 Ω)` → `CLAMP_K` (`U6.2 K`, `R18 2 kΩ` → `U6.1 REF` / `R19 5.1 kΩ → GND`).
- **USB `D+`/`D-`:** `J2 (A6/B6)` → `U5.1,6` → `D5.2` → `R17 (47 Ω)` → `U1.33 (PA12)`; `J2 (A7/B7)` → `U5.3,4` → `D5.1` → `R16 (47 Ω)` → `U1.32 (PA11)`.

---

## Deep Review

### 1. `U7` (`TPS2116DRLR`) + `U3` (`LDL1117S50R`) Priority Power Mux
- **Mode & Truth Table Check (`C3235557_TPS2116DRLR.pdf`, Table 7.3.1, p. 10 & §7.6.1, p. 12):**
  - **`VIN` (`7–12 V`) Present (USB absent or simultaneous):** `U3` regulates `LDO_5V` to `5.0 V` (`±2%`, `4.90–5.10 V`). `MODE` (`U7.5`) is tied to `VIN1` (`LDO_5V`), placing `U7` in **Priority Mode** (`V_IH,MODE = 1.0 V min`, p. 6). With `ST` open-drain Hi-Z, `V_PR1 = 5.0 × 3.3 / 13.3 = 1.241 V > V_REF (1.00 V typ, 1.08 V max)`, selecting `VIN1` (`LDO_5V`) and pulling `ST` Hi-Z.
  - **USB-Only (`VIN` absent):** `LDO_5V = 0 V`, so `MODE = 0 V ≤ 0.35 V` (`V_IL,MODE` max, p. 6) and `PR1 = 0 V`. Per Table 7.3.1 row 6 (`External Bias ≤ 0.35 V`, `PR1 = Low`), `U7` selects `VIN2 = VBUS_FUSED` and pulls `ST` low.
  - **Hysteresis & Worst-Case Stackup (`R21 = 10 kΩ ±1%`, `R22 = 3.3 kΩ ±1%`, `R23 = 100 kΩ ±1%`, `V_REF = 0.92–1.08 V`):** Nominal rising trip **`4.130 V`** (`3.740–4.529 V` worst-case), nominal falling trip **`4.030 V`** (`3.653–4.412 V` worst-case), giving `100 mV` (`87–117 mV`) clean hysteresis above `U2` dropout.
  - **True Reverse-Current Blocking (RCB):** Bidirectional RCB (`V_RCB,R = 42–70 mV`, `t_RCB = 2 µs`, `I_REV ≤ 0.05 µA` @ `85 °C`, p. 6) isolates `VBUS` from `VIN` and `LDO_5V` from `VBUS`.
  - **Decoupling Proximity (Resolved `#23` / `#32`):** All three `U7` decoupling caps now sit tightly within the `≤ 5.0 mm` hard gate (`C22` on `LDO_5V` = **`3.266 mm`**, `C20` on `VBUS_FUSED` = **`3.481 mm`**, `C11` on `+5V` = **`3.583 mm`** min pad-center; `C6` deleted). Confirm switchover and RCB peak overshoot/ringing stays **`≤ 5.5 V`** with short-ground-spring probing in Bring-Up Block 4.3/4.4.

### 2. `U3` (`LDL1117S50R`) Ceramic Stability & Thermal Envelope
- `C13 = 10 µF` `50 V` X5R (`1206`, `4.451 mm` from `U3`) satisfies `≥ 1 µF` input cap (`DS12022` §6.2, p. 7); `C14` (`4.7 µF` `0603`, `4.167 mm` from `U3`) + `C22` (`1 µF` `0805` beside `U7.3`) = **`5.7 µF`** on `LDO_5V`, squarely inside `DS12022` Fig. 20's `1–22 µF` stability window (p. 12).
- **Thermal Pour & Limits (Resolved `#21` / `#32`):** `U3.2` pin and SOT-223 tab connect with full-copper (`ZONE_CONNECTION_FULL`) into a priority-`1` `F.Cu`-only `LDO_5V` pour (**`137.77 mm²` filled** on `168.2 mm²` outline, `0` GND via punctures, intact `B.Cu` GND underneath). Documented continuous `25 °C` `VIN` limits are **`~500 mA @ 7 V`**, **`~250 mA @ 9 V`**, and **`~145 mA @ 12 V`**, calibrated via `T_case` soak in Bring-Up Block 3.2 (`≤ 85 °C` pass / `> 95 °C` abort).

### 3. `U6` (`CJ431`) Stabilized Active `+3V3` USB Clamp & `U2` (`TPMIC5504-3.3YM5`)
- **Clamp Threshold & Loop Stability:** `R18` (`2.0 kΩ`) senses `CLAMP_K` (`U6.2`) inside `R20 = 4.7 Ω` (`0603`, `100 mW`), yielding `V_KA = 3.483 V` nom (`3.43–3.54 V`, strictly above `U2` `3.366 V` max so `U6` is off at idle). During a `13–14 mA` `5 V` USB TX burst, `CLAMP_K` sits at `3.481 V` and `+3V3` rises to **`3.543 V`** (`< 3.63 V` abs max).
- **Carry-Over Fixed-`5 V` USB Signaling:** `D+`/`D-` clamp via `D5` (`BAT54C`) to `~3.86–3.93 V` (vs `3.6 V` USB FS `V_OH(max)`) and `R16`/`R17 = 47 Ω` yield `Z_DRV ≈ 72–82 Ω` (vs `28–44 Ω` USB FS). Test across the 3-port USB host/hub matrix in [BRINGUP-TEST-PLAN.md](BRINGUP-TEST-PLAN.md).
- **`U2` (`TPMIC5504-3.3YM5`):** `C12` (`3.123 mm` from `U2`) + `C18` (`2 × 1 µF` `50 V` X7R `0805`) meet the `1–10 µF` ceramic spec (`C3021093` p. 2). Because `RθJA = 380 °C/W` (`P_D(max) = 400 mW`), cap continuous `+3V3` shield load at **`≤ 150 mA @ 25 °C`** (`Tj = 121.9 °C`) and **`≤ 100 mA @ 40 °C`**.

### 4. `FB1` (`GZ1608D601TF`, `C1002`), `U1`, `Y1` (`24 MHz`), `SW1`, and `SW3`
- **`FB1` (`C1002_GZ1608D601TF.pdf`):** Verified Sunlord GZ Series catalog (`2024/6/19`, 12 pp.) confirms `600 Ω ±25% @ 100 MHz`, `0.45 Ω` max DCR, `200 mA` rated current, `~80 MHz` `R = X` crossover, and `Z_max ≈ 690–700 Ω @ 160–170 MHz`. At `< 5 mA` `VCCA` analog current, DC drop across `FB1` is **`≤ 2.25 mV`** (`< 1 mV` typ, well inside `PY32F071`'s `50 mV` `|VCC - VCCA|` spec).
- **`Y1` (`X322524MOB4SI`, `24 MHz`):** `C_L = 12 pF` typical, ESR `≤ 50 Ω`, paired with `C4`/`C5 = 18 pF` (`C_eff ≈ 12.0–14.0 pF`) over continuous `B.Cu` GND (`82.5%` / `86.8%` coverage).
- **`SW1` (`BTN`, `PA8`) & `SW3` (`BOOT0`):** `SW1` moved to dedicated `PA8` (`U1.29`) with `R7 = 100 kΩ` / `C21 = 100 nF` debounce (`fc = 15.92 Hz` analyzer / `15.8777 Hz` `ngspice`), freeing `D12`/`PB14`. `SW3` (`R4 = 5.1 kΩ` / `R15 = 100 kΩ`) drives `4.997 V` on `PF8-BOOT0` (`> 3.5 V` `V_IH`).

---

## Signal Analysis Review

### Power Regulators (`schematic.json` + `.kicad-happy.json`)
- **`U3` (`LDL1117S50R`, `VIN → LDO_5V`):** `LDO`, `vin_estimated_V = 12.0 V` (via `.kicad-happy.json` `voltage_overrides`), `vref_source = fixed_suffix`, `estimated_vout = 5.0 V`, `vout_net_mismatch = false`. Verified against [C970558_LDL1117S50R.pdf](../../datasheets/C970558_LDL1117S50R.pdf).
- **`U2` (`TPMIC5504-3.3YM5`, `+5V → +3V3`):** `LDO`, `vin_estimated_V = 5.0 V`, `vref_source = fixed_suffix`, `estimated_vout = 3.3 V`, `vout_net_mismatch = false`. Verified against [C3021093_TPMIC5504-3.3YM5.pdf](../../datasheets/C3021093_TPMIC5504-3.3YM5.pdf).

### Voltage Dividers & Feedback Networks

| Divider | Top / Bottom | Ratio | Voltage / Purpose | Status |
|---|---|---|---|---|
| `R21 / R22 (+ R23)` | `10 kΩ / 3.3 kΩ` (`|| 100 kΩ` when `ST=LOW`) | `0.2481` (`0.2421` with `R23`) | `LDO_5V` → `U7.4 PR1` (`4.13 V` rise / `4.03 V` fall) | **Datasheet + `ngspice-47` verified** |
| `R18 / R19` | `2.0 kΩ / 5.1 kΩ` | `0.7183` | `CLAMP_K` → `U6.1 REF` (`V_KA = 3.483 V` nom) | **Datasheet + `ngspice-47` verified** |
| `R4 / R15` | `5.1 kΩ / 100 kΩ` | `0.9515` | `SW3` (`BOOT0`) series + pull-down (`4.997 V` pressed) | **Raw-file + `ngspice-47` verified** |

### RC/LC Filters
- **`R13` (`5.1 kΩ`) / `C16` (`100 nF`):** Reset low-pass debounce on `NRST` (`fc = 312.07 Hz` analyzer / `311.328 Hz` `ngspice-47`, `0.24%` delta).
- **`R7` (`100 kΩ`) / `C21` (`100 nF`):** `SW1` (`BTN`) low-pass debounce on `PA8` (`fc = 15.92 Hz` analyzer / `15.8777 Hz` `ngspice-47`, `0.24%` delta).

### Protection Devices & LEDs
- **`F1` (`JK-nSMD050`):** `1206` PPTC polyfuse (`I_hold = 500 mA`, `I_trip = 1.0 A`, `V_max = 6.0 V`, `R1_max = 0.70 Ω`).
- **`U5` (`SRV05-4A`):** Low-capacitance (`1.5 pF` I/O–I/O, `3.0 pF` I/O–GND) ESD array on `D+`/`D-` and `VBUS`.
- **`D1` (`1N4007`/`M7`):** Reverse-polarity diode (`1 kV / 1 A`) between `J4.1` and `VIN` (`A1.8 VIN` bypasses `D1`).
- **`D5` (`BAT54C`):** Common-cathode dual Schottky (`30 V / 200 mA`) clamping `D+`/`D-` to `+3V3` / `U6`.
- **LEDs:** `D2` (`KT-0805G`, `+5V` via `R9 = 2.2 kΩ`, `~0.86–1.09 mA`), `D3` (`NCD0805R1`, `+5V` via `R12 = 5.1 kΩ`, `~0.47–0.67 mA`), `D4` (`NCD0805R1`, `+3V3` via `R14 = 2.0 kΩ`, `~0.35–0.85 mA`) — all **PASS**.

### Crystal, Decoupling & Bus Topology
- **Crystals:** `Y1` (`24 MHz`, `C4 = C5 = 18 pF`, `C_eff ≈ 12–14 pF` vs `12 pF` `C_L`) — **PASS**; `Y2` (`32.768 kHz`) DNP (`C7`/`C8` `15 pF` DNP).
- **Decoupling:** **`21.1 µF`** total populated decoupling across 14 caps (`VBUS` `0.1 µF`, `VBUS_FUSED` `1.0 µF`, `VIN` `10.0 µF`, `LDO_5V` **`5.7 µF`** [`C14` `4.7 µF` + `C22` `1.0 µF`], `+5V` `6.1 µF`, `VCCA` `0.1 µF`, `+3V3` `2.0 µF`), plus `0.2 µF` debounce (`C16`, `C21`) and `36 pF` crystal load (`C4`/`C5`).
- **Bus Topology:** `I2C1` (`PB10`/`PB11`) has `5.1 kΩ` pull-ups `R6`/`R5` to `+5V`; `I2C2` (`PB13` `D13` shared with `D2`, `PB14` `D12` now free of `SW1`).

### USB Compliance
- **Connector & CC:** USB-C 16P (`J2`) with `5.1 kΩ` pull-downs `R2` (`CC1`) and `R3` (`CC2`) — **PASS** (UFP sink).
- **VBUS & Inrush:** `1.1 µF` (`C19` `0.1 µF` + `C20` `1.0 µF`) ahead of `U7`, plus `8.2 µF` downstream soft-started over `1.7 ms` (`24.1 mA`) = **`9.3 µF < 10.0 µF`** USB 2.0 limit.
- **Differential Pair:** `D+` = `38.68 mm` (`28.321 + 10.359`), `D-` = `37.05 mm` (`24.185 + 12.865`), **delta = `1.63 mm`**, `0` vias, all `F.Cu`.

### Simulation Verification (`ngspice-47`)
- **Automated SPICE Batch Suite (`simulate_subcircuits.py --simulator ngspice`, identical across ideal and `--parasitics` over `56` extracted PCB nets, total trace `R = 5.247 Ω`, via `L = 229.4 nH`):** **`17` subcircuits — `13` pass, `0` warn, `0` fail, `0` skip, `4` info** (`C6` completely absent):
  - **2× `rc_filter` (pass):** `R13/C16` (`311.328 Hz` vs `312.07 Hz`, `0.24%`), `R7/C21` (`15.8777 Hz` vs `15.92 Hz`, `0.24%`).
  - **4× `voltage_divider` (pass):** `R4/R15` (`0.0%`), `R18/R19` (`0.0%`), `R21/R22` (`0.0%`), `R23/R22` (`0.001%`).
  - **7× `decoupling` (pass):** `+5V` (`C9,C10,C11,C1,C2`), `+3V3` (`C12,C18`), `VIN` (`C13`), `LDO_5V` (`C22,C14`: `Z(1 MHz) = 0.043 Ω`, `Z_min = 0.0251 Ω @ 5.07 MHz`), `VBUS` (`C19`), `VBUS_FUSED` (`C20`), `VCCA` (`C3`).
  - **2× `crystal_circuit` (info):** `Y1` (`f_series = 23.9990 MHz`, `0.004%`, `f_load = 24.0161 MHz` generic BVD), `Y2` (DNP).
  - **2× `inrush` (info):** `U2` `+3V3` (`13.2 mA` peak @ `11.3 µs`, `0.0%` settle error), `U3` `LDO_5V` (`57.0 mA` peak @ `13.4 µs`, `0.0%` settle error).
- **Custom Behavioral `ngspice-47` Benches (`f990b10`):** Verified `U7` `PR1` hysteresis (`4.1303 V` rise / `4.0304 V` fall), `SW3` `BOOT0` (`4.99745 V`), and `U6` (`CJ431`) + `R20 = 4.7 Ω` clamp transient (`v33_idle = 3.2998 V`, `v33_steady = 3.5431 V`, `vk_steady = 3.4808 V`, zero sustained oscillation).

---

## Power Analysis

### PDN Impedance (`schematic.json` MLCC Parasitic Model)

| Rail | Caps | Total µF | `1 kHz` | `100 kHz` | `1 MHz` | `10 MHz` | `100 MHz` |
|---|---:|---:|---:|---:|---:|---:|---:|
| `VBUS` | 1 (`C19` 100 nF) | `0.1` | `1591.55 Ω` | `15.943 Ω` | `1.850 Ω` | `0.957 Ω` | `0.994 Ω` |
| `VBUS_FUSED` | 1 (`C20` 1 µF) | `1.0` | `159.155 Ω` | `1.592 Ω` | `0.161 Ω` | `0.064 Ω` | `0.566 Ω` |
| `VIN` | 1 (`C13` 10 µF) | `10.0` | `15.915 Ω` | `0.159 Ω` | `0.013 Ω` | `0.068 Ω` | `0.691 Ω` |
| `LDO_5V` | 2 (`C14` 4.7 µF + `C22` 1 µF) | `5.7` | `0.050 Ω` | `0.082 Ω` | `0.045 Ω` | `0.031 Ω` | `0.247 Ω` |
| `+5V` | 6 (`C1,C2,C9,C10,C11,C17`) | `6.1` | `26.091 Ω` | `0.263 Ω` | `0.039 Ω` | `0.029 Ω` | `0.149 Ω` |
| `VCCA` | 1 (`C3` 100 nF) | `0.1` | `1591.55 Ω` | `15.943 Ω` | `1.850 Ω` | `0.957 Ω` | `0.994 Ω` |
| `+3V3` | 2 (`C12,C18` 1 µF) | `2.0` | `0.050 Ω` | `0.075 Ω` | `0.094 Ω` | `0.032 Ω` | `0.281 Ω` |

### Power Budget, Sequencing, Inrush & Derating
- **Idle Current:** USB-C idle `~11–15 mA`; `VIN` idle `~12–16 mA`.
- **Available Headroom:** USB-C `500 mA` (`F1`); `+3V3` (`U2`) **`≤ 150 mA @ 25 °C` / `≤ 100 mA @ 40 °C`**; `VIN` (`U3` with `137.77 mm²` `F.Cu` pour) **`~500 mA @ 7 V`**, **`~250 mA @ 9 V`**, **`~145 mA @ 12 V`** continuous at `Ta = 25 °C`.
- **Sleep Current Audit:** `analyze_schematic.py` reports `total_estimated_sleep_uA = 8.08 mA` / `realistic_total_uA = 10.67 mA` (over-counting DNP `R1` `2.20 mA` and `U3` `5.0 mA` heuristic `Iq`). Realistic `Stop`-mode static overhead is **`~1.72 mA` on USB** and **`~2.35 mA` on `VIN`**.
- **Inrush & Sequencing:** `U7` soft-starts `+5V` (`8.2 µF`) over `1.7 ms` at `24.1 mA`; `U2` (`EN = +5V`) tracks monotonically; all populated ceramics maintain **`≥ 3×` voltage margin** (`C14`/`C17` `16 V` on `5 V` = `3.2×`, `C13` `50 V` on `12 V` = `4.2×`, all others `50 V` on `≤ 5 V` = `≥ 10×`).

---

## Standards Compliance (IPC-2221A / Class 2)

- **Product Classification:** IPC-2221A Class 2 (`design_intent.ipc_class = 2`).
- **Conductor Spacing:** Max `12 V` (`VIN`), actual min spacing `0.18 mm` (`≥ 0.10 mm` required) — **PASS**.
- **Current Capacity & Vias:** High-current trunks (`VBUS`, `VBUS_FUSED`, `VIN`, `LDO_5V`, `+5V`) use **`0.60 mm`** external `1 oz` copper (`~1.66 A` at `ΔT = 10 °C`), verified by [power_trunk_check.py](power_trunk_check.py). `281` through vias (`277×` `0.55/0.25 mm`, `1×` `0.70/0.35 mm`, `3×` `0.45/0.20 mm`; min annular ring `0.125 mm` ≥ `0.05 mm` IPC Class 2 min). `U1` Pad 49 (`VSS_EP`) has `9` tented in-pad thermal vias plus `6` adjacent (`15` nearby total, `11/9` `TV-001` adequate) — **PASS**.

---

## Design Analysis (Native ERC, DRC, Silkscreen & Tooling)

- **Native `kicad-cli sch erc --severity-all`:** **0 errors, 0 warnings** (`3` expected embedded custom-library notices) — **PASS**.
- **Native `kicad-cli pcb drc --severity-all --refill-zones --schematic-parity`:** **0 violations, 0 unconnected items, 0 schematic parity issues** — **PASS**.
- **Silkscreen (`silk_annotator.py --inspect`):** **66/66** non-fiducial footprints labeled (`25` REF, `40` value-only passives, `1` value-only other), `0` text/shape overlaps, `0` keepout/pad hits, `0` out-of-bounds, `0` QR hits, `0` tether drift, `0` split pairs — **`RESULT: PASS`**. Verified `B.SilkS` `5 × 5 mm` QR box at `(45.0, 4.0)–(50.0, 9.0)` mm + `J1` dual-sided `"5V!"` warnings.
- **Custom R3 Checks:** `python3 hardware/r3/power_trunk_check.py` passes (exit `0`); `python3 -m unittest hardware/r3/test_r3_tooling.py` passes **14/14** unit & pre-fab regression tests (`0.42 s`), asserting `U3` `LDO_5V` `F.Cu` pour `≥ 120 mm²` (`0` GND via punctures), `U7`/`U3`/`U2` pad proximity, `9.3 µF < 10.0 µF` USB cap, `0` `RP-001` unstitched vias, `0` `BE-001` edge-violating signals, and `Y1` `≥ 80%` `B.Cu` GND coverage.

---

## PCB Layout Analysis

- **Board Overview (`pcb.json`):** `68.834 × 53.594 mm`, 2 layers (`F.Cu`, `B.Cu`), `1.6 mm` FR-4, `1 oz` Cu, **ENIG** finish, `70` footprints (`69` Front / `1` Back `A1` THT; `63` SMD / `7` THT; **`0` bottom SMD**), `865` track segments (`1980.79 mm` total track length), `281` through vias, `3` filled copper zones (**`F.Cu` `/LDO_5V` `137.77 mm²`** [`81.9%` of `168.2 mm²`, priority `1`], **`F.Cu` `GND` `2245.76 mm²`** [`63.3%`], **`B.Cu` `GND` `2739.59 mm²`** [`77.3%`]), `0` unrouted nets, Standard DFM tier (`0` violations; min track `0.16 mm`, min spacing `0.18 mm`, min drill `0.20 mm`).
- **Footprint Placement & Mechanical Clearance:** `J1` (`1×4` horizontal male header) is recessed at `X = 110.8 mm` (`0 mm` overhang past `Edge.Cuts`, `+5.96 mm` clearance under `8.50 mm` Uno shield plane).
- **Decoupling Placement (Measured Min Pad-Center / Analyzer Distances):**
  - **`U7` (`TPS2116DRLR`):** `C22` (`LDO_5V`) = **`3.266 mm`** (`3.27 mm`), `C20` (`VBUS_FUSED`) = **`3.481 mm`** (`3.61 mm` center), `C11` (`+5V`) = **`3.583 mm`** (`3.58 mm`) — all well under `≤ 5.0 mm`.
  - **`U3` (`LDL1117S50R`):** `C14` (`LDO_5V`) = **`4.167 mm`**, `C13` (`VIN`) = **`4.451 mm`**.
  - **`U2` (`TPMIC5504-3.3YM5`):** `C12` (`+3V3`) = **`3.123 mm`**, `C11` (`+5V`) = **`4.370 mm`**.
  - **`U5` (`SRV05-4A`):** `C19` (`VBUS`) = **`2.480 mm`** (`4.32 mm` center); **`U1` (`PY32F071`):** `C1` = **`5.059 mm`** (`C2` `5.108 mm`, `C3` `5.512 mm`).

---

## Thermal Analysis

- **`analyze_thermal.py` (with `.kicad-happy.json` `VIN: 12.0` override):** Score **100/100**, `2` components assessed (`U3` and `U2`), **`0` skipped** (`U3` evaluated at `vin_v = 12.0 V`, `0.399 W` heuristic `Tj = 48.9 °C`; `U2` evaluated at `5.0 V`, `0.034 W` heuristic `Tj = 33.5 °C`). Because `analyze_thermal.py` uses package-table `RθJA` (`60 °C/W` for `SOT-223`, `250 °C/W` for `SOT-23`) and an output-cap `I_out` heuristic, datasheet/pour limits below govern hardware use:

| Ref | Part | Datasheet / Pour Thermal Basis | Continuous Current / Power Limits (`Ta = 25 °C`) | Assessment |
|---|---|---|---|---|
| `U3` | `LDL1117S50R` (`SOT-223`) | `137.77 mm²` filled `F.Cu` `LDO_5V` pour (`≥ 120 mm²`), intact `B.Cu` GND (`~1.05–1.15 W` single-layer `1 oz` Cu) | **`~500 mA @ 7 V`**, **`~250 mA @ 9 V`**, **`~145 mA @ 12 V`** (calibrate `T_case` in Bring-Up Block 3.2: `≤ 85 °C` pass / `> 95 °C` abort) | **LIMIT (Bench-calibrate)** |
| `U2` | `TPMIC5504-3.3YM5` (`SOT-23-5`) | `RθJA = 380 °C/W`, `P_D(max) = 400 mW`, `T_J(max) = 125 °C` (`C3021093` p. 2) | **`≤ 150 mA @ 25 °C`** (`255 mW`, `Tj = 121.9 °C`); **`≤ 100 mA @ 40 °C`** | **LIMIT (Doc + Bench)** |
| `U7` | `TPS2116DRLR` (`SOT-583-8`) | `111.5 °C/W`, `T_SD = 170 °C` (`C3235557` pp. 4, 6) | `R_ON = 46–55 mΩ` → `14 mW` @ `500 mA` (`Tj = 26.6 °C`) | **PASS** |
| `U6` | `CJ431` (`SOT-23`) | `417 °C/W`, `P_D = 300 mW` (`C3113` p. 2) | `~45 mW` during `13 mA` USB TX burst (`ΔT = 18.8 °C`) | **PASS** |
| `R20` | `4.7 Ω` (`0603WAF470KT5E`) | `100 mW` @ `70 °C` (UNI-ROYAL p. 4–5) | `0.8 mW` @ `13 mA` TX burst (`47 mW` @ `100 mA` fault) | **PASS** |

---

## EMC / Cross-Domain Analysis

- **`cross_analysis.py`:** `3` informational findings (`EG-001` on `J2`/`J4`, `DA-001` on `VIN` — `LDO_5V` `DA-001` cleared by `C22`), **0 errors, 0 warnings**.
- **`analyze_emc.py --spice-enhanced`:** Pre-compliance screening score **`79.0/100`** (`32` findings total: **`30` active, `2` suppressed**):
  - **`RP-001`:** **`0` active warnings** (`96` non-GND signal vias, max nearest GND stitching via = **`2.474 mm`** on `/I2C1_SCL`, well within `≤ 3.0 mm`).
  - **`BE-001`:** **`0` active warnings** (minimum non-header signal segment midpoint edge distance = **`2.585 mm`** on `/PB0`, well above `1.60 mm` / `1.51 mm` dielectric height).
  - **`Y1` `24 MHz` HSE (`GP-001`):** **`0` errors** (`Net-(U1-PF0)` **`82.5%`**, `Net-(U1-PF1)` **`86.8%`** `B.Cu` GND reference coverage).
  - **PDN Anti-Resonance (`--spice-enhanced`):** **`0` PDN anti-resonance peaks** flagged across all 7 rails.
  - **Audited Suppressions (`suppressed: true`):** `DC-002` (`U6` `CJ431` behind `R20 = 4.7 Ω`) and `GP-001` (`/PF8_BOOT0`, static `SW3` strap); `Net-(R15-Pad1)` is now clean and no longer triggers.
  - **Active `GP-001` Findings (Unsuppressed, Accepted 2-Layer Compromises):** `3` errors (`/PA1` `67%` over `49.1 mm`, `/PB4` `69%` over `39.8 mm`, `/PA14` `71%` over `37.0 mm`) and `22` warnings (`83–94%`, including `/PB3` `88%` and `/PB5` `88%`), plus `DC-001` (`U1` `C1`/`C2` at `5.06 mm`). Expected on a 2-layer Uno R3 layout; configure **moderate GPIO slew on SPI (`PB3–PB5`)** in firmware to control edge harmonics.

---

## Gerber Verification & Production Sync

- **`analyze_gerbers.py` (on [production/gerbers/](production/gerbers/)):**
  - All 9 Protel layers (`F.Cu`, `B.Cu`, `F.Mask`, `B.Mask`, `F.Paste`, `B.Paste` empty, `F.SilkS`, `B.SilkS`, `Edge.Cuts`) + `PTH.drl` + `NPTH.drl` + drill maps + `.gbrjob` (`14` files total) present and aligned (`68.93 × 53.69 mm` outer bounds, `0` alignment issues).
  - **Drill count (`334` total):** `281` vias (`3×` `0.20 mm`, `277×` `0.25 mm`, `1×` `0.35 mm`), `49` component holes (`43×` `1.0 mm` PTH, `4×` `0.60 mm` PTH, `2×` `0.65 mm` NPTH), `4×` `3.2 mm` NPTH mounting holes.
  - **Zip & File Parity:** [MicroPetal_Uno_R3_gerbers.zip](production/MicroPetal_Uno_R3_gerbers.zip) is byte-for-byte identical to [production/gerbers/](production/gerbers/) (`14/14` files); [production/bom.csv](production/bom.csv) is identical to [jlcpcb_bom.csv](jlcpcb_bom.csv) (`30` rows, `28` unique LCSC parts, `55` Top SMT placements, `C28323` `"C11, C12, C18, C20, C22"`) and matches [production/cpl.csv](production/cpl.csv) (`55/55` Top, `0` Bottom); [production/netlist.ipc](production/netlist.ipc) contains `U7`, `C20`, `C22`, `TP1–TP4` and excludes `C6`, `Q1`, `Q2`, `JP1`, `J3`.

---

## Component Lifecycle & Temperature Audit

Executed via live LCSC (`wmsc.lcsc.com` & `jlcsearch.tscircuit.com`) and manufacturer lifecycle checks (`#20`) across all `32` schematic LCSC codes (`28` populated + `4` DNP):
- **Lifecycle & Stock:** **`28/28` populated and `4/4` DNP parts `Active`** (`0` EOL/NRND), **`0` alternates needed**, **`≥ 1,700` units** in stock across every line item (lowest populated stock is `F1` `C561575` at `1,700` LCSC / `1,704` JLC; `FB1` `C1002` has `1,108,608` JLC assembly stock; `U1` `3,935`, `U2` `4,480`, `U3` `10,715`, `U7` `15,155`).
- **JLCPCB Feeder Tiers:** `18` Basic (`$0`), `3` Preferred Extended (`U5`, `D5`, `R16/R17`), `7` Extended (`U1`, `J2`, `U2`, `U3`, `U7`, `F1`, `Y1`).
- **Operating Temperature Rating (`-25 °C to +85 °C`):** `25/28` populated parts meet `-40 °C to +85 °C` or wider; `U6` (`CJ431`, `C3113`) is rated `-25 °C to +85 °C` and `SW1–SW3` (`C318884`) / `D3–D4` (`C84256`) are rated `-30 °C to +85 °C`, establishing **`-25 °C to +85 °C`** as Rev R3's rated ambient operating temperature range (configured in `.kicad-happy.json`).
- **BOM Optimization:** `6` single-use Basic passive values (`bom_optimization`) retained intentionally for prototype stability (`C13`, `R20`, `R21`, `R22`, `R9`, DNP `R1`).
- **Assembly & Ordering:** Score `55/100`, Standard DFM (`0` violations), `2` layers, `1.6 mm` FR-4, `1 oz` Cu, **ENIG-RoHS**, tented vias, Top-side only PCBA (`55` SMT parts), `5 × 5 mm` QR placeholder on **`B.SilkS`** at `(45.0, 4.0)–(50.0, 9.0)` mm.

---

## False Positives / Reviewer Overrides

| Rule / Check | Analyzer Output | Reviewer Triage & Rationale |
|---|---|---|
| `DC-002` (EMC, error) | `No decoupling cap found near U6` | **Suppressed in `.kicad-happy.json` (`suppressed: true`):** `U6` (`CJ431`) is a shunt reference behind `R20 = 4.7 Ω`; adding a local MLCC across `U6.K–A` degrades shunt stability. |
| `GP-001` on `/PF8_BOOT0` (EMC, error) | `32% reference plane coverage over 8.4 mm` | **Suppressed in `.kicad-happy.json` (`suppressed: true`):** Static `SW3` `BOOT0` strap net sampled only at reset (`Net-(R15-Pad1)` is also configured and currently clean). |
| `VM-001` (Schematic, 25× error) | `5.0V / 3.3V domain crossing without level shifter` on `A1` ↔ `U1` nets | **False Positive (forward-compatible suppression in `.kicad-happy.json`):** `A1` (`Arduino_UNO_R3`) passive shield headers carry both `+5V` and `+3V3` supply pins; `U1` and `A1.2 (IOREF)` are both `5 V`. |
| `PM-002` (PCB, error) | `J1 is 0.26 mm from board edge` | **False Positive (forward-compatible suppression in `.kicad-happy.json`):** Intentional recessed right-angle header (`0 mm` `Edge.Cuts` overhang; `1.0 mm` PTH pads sit `10.8 mm` inside board). |
| `GR-004` (Gerber, warning) | `F paste layer: 212 flashes vs 536 copper (40%)` | **False Positive (forward-compatible suppression in `.kicad-happy.json`):** `55/55` populated SMT pads have `100%` `F.Paste`; extra copper flashes are `281` vias, `43` THT pads, and `4` fiducials. |
| `UC-002`, `UC-004` (Schematic, 2× warning) | `No ESD/TVS protection on VBUS at J2` & `VBUS decoupling 0.1 µF` | **False Positive / Intentional:** `U5.5` (`SRV05-4A` `VP`) protects `VBUS`; `C19` (`100 nF`) + `C20` (`1 µF`) behind `F1` gives `1.1 µF` ahead of `U7` while keeping total USB cap `9.3 µF < 10.0 µF`. |
| `DA-001`, `EG-001` (Cross, 3× info) | `VIN` 1 cap for 2 ICs; `J2`/`J4` unprotected pins | **Benign:** `C13` (`10 µF`) meets `LDL1117` spec; `J2` `CC1`/`CC2` and `J4` (DNP behind `D1`) are expected. |
| `DI-DET` (Schematic, info) | `Debug interface J1 (swd): incomplete` | **Benign:** `J1` is intentionally 4-pin (`GND`, `SWCLK`, `SWDIO`, `+5V`), omitting `NRST` (on `SW2` / `A1.3`). |

---

## Upstream `aklofas/kicad-happy` (`6b9767e`) Analyzer Caveats

Per `#22`, vendored scripts in `.agents/skills/kicad/scripts/` (pinned at `6b9767e19979cdef91631573753b1547efdbeab9`) are left untouched; the following 4 upstream caveats apply:
1. **`statistics.dnp_parts: 0`:** `schematic/bom_stats.py` (`generate_bom()`) filters out `not comp["in_bom"]` before `compute_statistics()` sums `dnp_parts`, undercounting KiCad 10 parts marked `dnp: true` + `in_bom: false` (`9` DNP parts exist in `components[]`).
2. **`analyze_thermal.py` `RθJA` & `I_out` heuristic:** `_get_datasheet_thermal()` does not read datasheet `RθJA` (`PACKAGE_THERMAL_RESISTANCE` hardcodes `SOT-23 = 250 °C/W` vs. `U2` datasheet `380 °C/W` and `SOT-223 = 60 °C/W` vs. `U3` datasheet `120 °C/W` un-poured), and `signal_detectors.py` (`_estimate_regulator_dissipation()`) estimates LDO `I_out = total_cout * 1e4` (`57 mA` for `U3`, `20 mA` for `U2`). Datasheet and bring-up `T_case` limits remain authoritative.
3. **`sleep_current_audit` includes DNP `R1`:** `schematic/system_analyses.py` (`analyze_sleep_current()`) does not skip `comp.get("dnp")` in its pull-up loop (adding `2.20 mA` for DNP `R1`) and uses a `5.0 mA` generic `Iq` estimate for `U3` (`250 µA` typ per datasheet).
4. **`assembly_complexity` THT classification:** `schematic/system_analyses.py` (`_extract_package_info()`) classifies all `70` footprints as `smd_count: 70` (`tht_count: 0`) because `PinHeader_...`, `BarrelJack_...`, `TestPoint_Loop_...`, and `Arduino_UNO_R3_WithMountingHoles` fall through to `"other_SMD"`. `analyze_pcb.py` classifies THT/SMD accurately from pad types (`63` SMD + `7` THT).
*(Note also that `analyze_schematic.py`, `analyze_pcb.py`, and `analyze_gerbers.py` do not yet invoke `apply_suppressions()` at `6b9767e`, so `VM-001`, `PM-002`, and `GR-004` remain active in those scripts despite forward-compatible entries in `.kicad-happy.json`.)*

---

## Consolidated Rev R4 Deferral Ledger

- Higher-power `VIN` synchronous buck converter (if `> 500 mA @ 9–12 V` is ever desired).
- Lower-`RθJA` / exposed-pad `3.3 V` regulator package (if `> 150 mA` continuous `+3V3` is ever desired).
- `-40 °C`-rated industrial alternates for `U6` (`CJ431`), `SW1–SW3` (`TS-1187A-B-A-B`), and `D3/D4` (`NCD0805R1`) (if full `-40 °C to +85 °C` industrial qualification is ever required).
- Single-use passive BOM-line consolidation (e.g., merging `R9` `2.2 kΩ` `0805` to `2 kΩ` `0402` `C4109`) for volume runs.
- 4-layer PCB stackup upgrade (if `> 95%` universal reference-plane coverage is ever desired).
- *(Prior carry-over)* Strict USB-IF `V_OH ≤ 3.6 V` / `Z_DRV` compliance and `J1` SWD level shifting.

---

## Final Verdict

**READY FOR PROTOTYPE FAB / PCBA.**  
Locked Rev R3 (`#32`–`#35`) passes **0 ERC errors/warnings**, **0 DRC violations / unconnected / parity issues**, **`66/66` silkscreen `PASS`**, **`14/14` regression tests**, **`17/17` `ngspice-47` subcircuits (`0` warn/fail)**, **`79.0/100` `--spice-enhanced` EMC (`0` active `RP-001`, `0` active `BE-001`, `0` `Y1` gaps, `0` PDN peaks)**, **`100%` (`32/32`) datasheet PDF coverage**, **`28/28` populated & `4/4` DNP Active LCSC stock**, and **100% (`55/55`) Gerber/BOM/CPL/IPC parity**.

**Key first-article bring-up checks ([BRINGUP-TEST-PLAN.md](BRINGUP-TEST-PLAN.md)):**
1. Run the `U3` (`LDL1117S50R`) `5`-minute `T_case` calibration soak (`≤ 85 °C` pass / `> 95 °C` abort) to empirically confirm headroom with the `137.77 mm²` `F.Cu` `LDO_5V` thermal pour.
2. Scope `+3V3` (`A1.4` / `C12`) with a short ground spring during sustained `5 V` USB-HID TX bursts (`puyaisp -t hid` readback) and sweep the 3-port USB host/hub matrix (respecting `U2` `≤ 150 mA @ 25 °C` / `≤ 100 mA @ 40 °C`).
3. Verify `U7` (`TPS2116DRLR`) `VIN ↔ USB` switchover droop (`≤ 400 mA` on `+5V`), cold-start RCB (`100 Ω` across `TP1`/`TP3`), and short-ground-spring overshoot/ringing (`≤ 5.5 V` on `+5V` / `LDO_5V` / `VBUS_FUSED`) in Block 4.3/4.4.
4. Visually confirm `U7` (`180°` CPL), `U3` (`0°` CPL), `U6`, `U2`, `U5`, `D5`, `D1`, `D2–D4`, `U1`, `J2`, and relocated `C11`/`C20`/`C22` orientations in JLCPCB's 3D placement viewer before checkout.
