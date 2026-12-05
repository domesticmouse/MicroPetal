# MicroPetal Uno Rev R3 (TPS2116 / LDL1117 Revision, `f990b10`) — Design Review

**Project:** MicroPetal Uno Rev R3 ([micropetal_uno_r3.kicad_sch](micropetal_uno_r3.kicad_sch), [micropetal_uno_r3.kicad_pcb](micropetal_uno_r3.kicad_pcb), [micropetal_uno_r3.kicad_pro](micropetal_uno_r3.kicad_pro)) — KiCad 10, single sheet, 2-layer 1.6 mm FR-4 PCB (`68.834 × 53.594 mm`, `1 oz` Cu, **ENIG**, green solder mask, white silkscreen)  
**Date:** 2026-12-06 (commit `f990b10`)  
**Analyzers Run:** `analyze_schematic.py`, `analyze_pcb.py --full --proximity --schematic`, `cross_analysis.py`, `analyze_emc.py`, `analyze_thermal.py`, `analyze_gerbers.py` (on [production/gerbers/](production/gerbers/) and verified byte-identical to [MicroPetal_Uno_R3_gerbers.zip](production/MicroPetal_Uno_R3_gerbers.zip)), `diff_analysis.py` (vs. prior review commit `81ea221`), `silk_annotator.py --inspect`, [power_trunk_check.py](power_trunk_check.py), [test_r3_tooling.py](test_r3_tooling.py) (8/8 unit tests), native `kicad-cli sch erc`, native `kicad-cli pcb drc --severity-all --refill-zones --schematic-parity`, and targeted `ngspice` 47 verification benches (`R13/C16`, `U7` `PR1` hysteresis, `SW3` `BOOT0`, `U6` `CJ431` clamp transient).  
**Datasheets:** 30 local PDFs in [datasheets/](../../datasheets/manifest.json) (including archived `C3235557_TPS2116DRLR.pdf`, `C970558_LDL1117S50R.pdf`, `C3113_CJ431.pdf`, `C3021093_TPMIC5504-3.3YM5.pdf`, `C70590_X322524MOB4SI.pdf`, `C13585_CL31A106KBHNNNE.pdf`, and UNI-ROYAL resistor datasheet); only `FB1` (`GZ1608D601TF`, `C1002`) lacks a local PDF (`status: no_datasheet`).  
**Not Run (Disclosed):** Automated distributor lifecycle & temperature audit (`--lifecycle` skipped — no network access in sandbox) and automated `spice` skill batch runner (not installed; targeted manual `ngspice` benches were run instead).

---

## Overview

Commits `0924fa6`–`f990b10` (superseding the `81ea221` baseline) upgrade **MicroPetal Uno Rev R3** into a cleaner, safer zero-jumper fixed-`5 V` Arduino Uno R3 board (`69` total footprints: `53` Top-side SMT parts across `31` BOM rows / `29` unique LCSC parts, `2` manual THT headers `A1`/`J1`, `4` optical fiducials `FID1–FID4`, `4` DNP bench test points `TP1–TP4`, and `6` optional DNP parts `J4`/`R1`/`C6–C8`/`Y2`; `0` bottom-side SMD footprints, `0` solder jumpers).

Key architectural changes since `81ea221`:
- **Seamless `VIN`-Priority Power Mux & Ceramic-Stable LDO:** Replaced `AMS1117-5.0` + discrete `Q1`/`Q2`/`U7` P-MOSFET mux + `22 µF` tantalum `C14` with ceramic-stable `U3` (`LDL1117S50R`, `1.2 A` `5.0 V` LDO) + `4.7 µF` `0603` X5R `C14` on `LDO_5V` + `U7` (`TPS2116DRLR`, `2.5 A` priority power mux with true reverse-current blocking and `1.7 ms` soft-start) + `C20` (`1 µF` on `VBUS_FUSED`).
- **Stabilized `+3V3` USB Clamp:** Moved `R18` (`2 kΩ`) feedback sensing directly onto `U6.K` (`CLAMP_K`) inside `R20` (`4.7 Ω` `0603`, `0603WAF470KT5E`), eliminating the inside-loop RC pole that existed when `R18` sensed `+3V3` outside `R20 = 10 Ω`.
- **Widened Power Trunks & Recessed SWD:** Widened `VBUS`, `VBUS_FUSED`, `VIN`, `LDO_5V`, and `+5V` trunks from `0.25 mm` to **`0.60 mm`** (`0.70/0.35 mm` trunk vias), converted `J1` (SWD) to a recessed left-edge right-angle male header with dual-sided `5V!` silkscreen warnings, and added `TP1–TP4` (`VBUS`, `LDO_5V`, `GND`, `VCCA`) DNP test points.

---

## Previous Review Delta

Compared against commit `81ea221` (the prior [DESIGN-REVIEW.md](DESIGN-REVIEW.md)) via `diff_analysis.py` (`schematic`: `46` changes `+17/-14/~15`; `pcb`: `25` changes `+12/-6/~7`; `emc`: `49` changes `+20/-7/~22`):

| Status | Count | Summary |
|---|---:|---|
| **Fixed since `81ea221`** | 5 | (1) USB hot-plug capacitance cut from `30.3 µF` to **`9.3 µF`** total (`1.1 µF` immediate ahead of `U7`, `8.2 µF` soft-started over `1.7 ms` at `24.1 mA` — within USB 2.0 `10 µF` limit); (2) `AMS1117-5.0` USB reverse-feed to `A1.8 VIN` & `Q1` cold-start back-feed eliminated by `U7` (`TPS2116DRLR`) true RCB (`I_REV ≤ 0.05 µA` @ 85 °C, `t_RCB = 2 µs`); (3) `U6` (`CJ431`) inside-loop `R20 = 10 Ω` stability pole eliminated by sensing `R18` directly on `U6.K` inside `R20 = 4.7 Ω` (`0603`); (4) all high-current power trunks (`VBUS`, `VBUS_FUSED`, `VIN`, `LDO_5V`, `+5V`) widened to **`0.60 mm`** (`0.70/0.35 mm` vias) and gated by [power_trunk_check.py](power_trunk_check.py); (5) `U6`/`U7`/`U3` symbol `Datasheet` links corrected and R3 PDFs archived in `datasheets/`; USB `D+`/`D-` skew tightened from `3.43 mm` to **`1.63 mm`**; `TP1–TP4` added (`TE-001` improved `0% → 5%`). |
| **Still open (carry-over)** | 2 | (1) Fixed-`5 V` USB `V_OH` (~`3.86–3.93 V` vs `3.6 V` USB FS max) / `R16`/`R17 = 47 Ω` (`Z_DRV ≈ 72–82 Ω`) and permanent `5 V` logic on `J1` SWD (intentional trade-off; dual-sided `5V!` warnings now added); (2) `FB1` (`GZ1608D601TF`, `C1002`) still missing local PDF in [datasheets/manifest.json](../../datasheets/manifest.json). |
| **New findings from `f990b10`** | 4 | (1) `U3` (`LDL1117S50R`) un-poured SOT-223 tab thermal ceiling (`~0.83–1.05 W` → `~120–150 mA @ 12 V`, `~210–260 mA @ 9 V`, `~415–525 mA @ 7 V` per ST `DS12022` `θJ-A = 120 °C/W`) is tighter than the `~200 / 350 / 650 mA` figures cited in [README.md](README.md) and [JLCPCB-CHECKLIST.md](JLCPCB-CHECKLIST.md); (2) `U7` (`TPS2116DRLR`) cap distances (`C14` `7.51 mm` center / `6.28 mm` pad; `C20` `8.06 mm` / `6.71 mm`; nearest populated `+5V` output cap `C11` at `15.15 mm` because `C6` at `10.10 mm` is DNP); (3) `U2` (`TPMIC5504-3.3YM5`) datasheet `RθJA = 380 °C/W` (`P_D(max) = 400 mW`) sets a hard continuous ceiling at `150 mA` (`Tj ≈ 122 °C` @ `25 °C`), tighter than `analyze_thermal.py`'s generic `250 °C/W` model; (4) EMC `GP-001` regressions on `/PA14` (`47%` over `45.8 mm` from recessed `J1`) and `/PB5` (`49%` over `37.5 mm`), plus `RP-001` on `/PA5`. |

---

## Critical Findings

> **Zero CRITICAL / board-killing errors found.** The `U3` (`LDL1117S50R`) + `U7` (`TPS2116DRLR`) priority power architecture, stabilized `U6` (`CJ431`) clamp, `0.60 mm` power trunks, and recessed `J1` SWD header are electrically sound, datasheet pinout-verified, and pass native ERC, DRC (`--schematic-parity`), silkscreen inspection (`65/65`), `power_trunk_check.py`, `test_r3_tooling.py`, and Gerber/BOM/CPL/IPC parity with zero violations. The items below are **WARNING**-level engineering limits and bench verification checks.

| Severity | Issue | Evidence Basis | Section |
|---|---|---|---|
| **WARNING** | **`U3` (`LDL1117S50R`) un-poured SOT-223 thermal ceiling is tighter than documented:** `U3`'s `VOUT` tab (`2` `2.0×3.8 mm` pad) has no dedicated `F.Cu` thermal pour (routed via `0.60 mm` track). Using ST `DS12022` `θJ-A = 120 °C/W` (p. 5) and `T_J-OP(max) = 125 °C`, continuous dissipation at `Ta = 25 °C` is `P_DMAX = 0.833 W` (`~417 mA @ 7 V`, `~208 mA @ 9 V`, `~119 mA @ 12 V`; even at `150 °C` abs max `P_D = 1.04 W` → `~520 / 260 / 149 mA`). This is below the `~650 / 350 / 200 mA` limits stated in [README.md](README.md) and [JLCPCB-CHECKLIST.md](JLCPCB-CHECKLIST.md). | Datasheet-verified (`LDL1117`, p. 5, Eq. 1) + Raw-file verified | [Thermal Analysis](#thermal-analysis) |
| **WARNING** | **`U7` (`TPS2116DRLR`) input/output cap spacing & `C6` DNP:** TI datasheet §10.1 (p. 17) requires input/output capacitors close to `VIN1`, `VIN2`, and `VOUT` to minimize parasitic inductance during switchover and reverse-current blocking (`t_RCB = 2 µs`). Populated caps sit at `7.51 mm` (`C14` center / `6.28 mm` pad) on `LDO_5V`, `8.06 mm` (`C20` / `6.71 mm` pad) on `VBUS_FUSED`, and `15.15 mm` (`C11`) on `+5V` because `C6` (`1 µF` at `10.10 mm`) is DNP. | Datasheet-verified (`TPS2116`, p. 11, 16–17) + Raw-file verified | [Deep Review](#deep-review) |
| **WARNING** | **Fixed-`5 V` USB `V_OH` / `Z_DRV` & permanent `5 V` `J1` SWD (carry-over):** `U1` runs permanently at `+5V`; `D+`/`D-` clamp to ~`3.86–3.93 V` (vs `3.6 V` USB FS `V_OH(max)`) and `R16`/`R17 = 47 Ω` yield `Z_DRV ≈ 72–82 Ω` (vs `28–44 Ω`). `J1` SWD is fixed `5 V` logic — never attach a `3.3 V`-only non-`5 V`-tolerant debugger directly. | Datasheet-verified (`BAT54C` p. 2, `PY32F071` p. 69) + `ngspice` | [Deep Review](#deep-review) |
| **WARNING** | **`U2` (`TPMIC5504-3.3YM5`) `RθJA = 380 °C/W` limits `+3V3` shield draw to `150 mA`:** Datasheet p. 2 specifies `RθJA = 380 °C/W` (`P_D(max) = 400 mW`, `T_J(max) = 125 °C`), tighter than `analyze_thermal.py`'s generic `250 °C/W`. At `5 V → 3.3 V`, `150 mA` gives `P_D = 255 mW` and `Tj = 121.9 °C` at `Ta = 25 °C` (leaves only `3.1 °C` margin; cap shield `+3V3` load at `≤ 150 mA`, `≤ 100 mA` above `40 °C` ambient). | Datasheet-verified (`TPMIC5504`, p. 2) | [Thermal Analysis](#thermal-analysis) |
| **WARNING** | **2-layer EMC `GP-001` & `RP-001` artifacts on `/PA14`, `/PB5`, `/PA5`:** `analyze_emc.py` scores `61.0/100` (`47` findings). Recessed `J1` routing drops `/PA14` (`SWCLK`) reference coverage to `47%` over `45.8 mm`, `/PB5` to `49%` over `37.5 mm`, and `/PA5` has 1 layer transition without a GND stitching via within `3.0 mm` (`RP-001`). Low-speed GPIO/SWD nets remain functional, but keep high-frequency SPI/clock slew moderate. | Analyzer-derived (`analyze_emc.py`) + Raw-file verified | [EMC / Cross-Domain Analysis](#emc--cross-domain-analysis) |

---

## Component Summary

| Component Type | Total | Populated SMT | Manual THT | Fiducial | DNP |
|---|---:|---:|---:|---:|---:|
| Resistors (`R1*`, `R2–R7`, `R9`, `R12–R23`) | 20 | 19 | 0 | 0 | 1 (`R1`) |
| Capacitors (`C1–C5`, `C6–C8*`, `C9–C14`, `C16–C20`) | 19 | 16 | 0 | 0 | 3 (`C6–C8`) |
| ICs / Modules (`U1–U3`, `U5–U7`, `A1`) | 7 | 6 | 1 (`A1`) | 0 | 0 |
| Test Points (`TP1–TP4*`) | 4 | 0 | 0 | 0 | 4 (`TP1–TP4`) |
| Fiducials (`FID1–FID4`) | 4 | 0 | 0 | 4 | 0 |
| Connectors (`J1`, `J2`, `J4*`) | 3 | 1 (`J2`) | 1 (`J1`) | 0 | 1 (`J4`) |
| LEDs (`D2–D4`) | 3 | 3 | 0 | 0 | 0 |
| Switches (`SW1–SW3`) | 3 | 3 | 0 | 0 | 0 |
| Diodes (`D1`, `D5`) | 2 | 2 | 0 | 0 | 0 |
| Crystals (`Y1`, `Y2*`) | 2 | 1 (`Y1`) | 0 | 0 | 1 (`Y2`) |
| Fuse (`F1`) & Ferrite Bead (`FB1`) | 2 | 2 | 0 | 0 | 0 |
| **Total non-power footprints** | **69** | **53** | **2** | **4** | **10** |

- **Schematic statistics (raw & analyzer):** `66` nets, `273` wires, `11` no-connect markers, `8` power rails (`VBUS`, `VBUS_FUSED`, `VIN`, `LDO_5V`, `+5V`, `+3V3`, `VCCA`, `GND`), `1` sheet, **`0` solder jumpers**.
- **Sourcing audit (neutral):** `31/33` unique parts (`93.9%`, `SS-003` info) carry explicit `MPN` properties — **100% of populated SMT parts** (`53/53` across `31` BOM rows / `29` unique LCSC codes) carry MPNs and LCSC part numbers; only generic manual THT headers `A1` and `J1` lack MPNs.

---

## Power Tree

```text
USB-C J2 (VBUS, 5V) ──┬── C19 (100nF 50V X7R, local VBUS bypass)
                      ├── TP1 (VBUS, DNP)
                      ├── U5.5 (SRV05-4 VP surge clamp to GND)
                      └── F1 (JK-nSMD050, 500mA hold / 1A trip)
                            └── VBUS_FUSED ── C20 (1µF 50V X7R) ── U7.6 (VIN2) ──┐
                                                                                 │
Barrel J4 (DNP) ── D1 (1N4007/M7, POP) ── VIN (A1.8, C13 10µF 50V X5R)           │
                                           └── U3 (LDL1117S50R, 5.0V / 1.2A)     │
                                                 │  [vref_source: fixed_suffix]  │
                                                 ▼                               │
                                               LDO_5V (C14 4.7µF 16V X5R, TP2)   │
                                                 ├── U7.3 (VIN1) & U7.5 (MODE)   │
                                                 └── R21(10k)/R22(3.3k)/R23(100k→ST) → U7.4 (PR1)
                                                       [4.13V rise / 4.03V fall] │
                                                                                 ▼
                                                                           U7.2,7 (VOUT) ──► +5V
  +5V (U1.24/48, A1.2 IOREF, A1.5, J1.4, SW3.1, R5/R6/R7/R9/R12/R13, D2, D3)
   │   Decoupling: C17 4.7µF + C11 1µF + C1,C2,C9,C10 100nF (+ C6 1µF DNP)
   ├── FB1 (GZ1608D601TF, 600Ω@100MHz) ──► VCCA (U1.9, C3 100nF, TP4) [|+5V − VCCA| < 1 mV]
   └── U2 (TPMIC5504-3.3YM5, LDO, EN=+5V, fixed 3.3V / 300mA) [vref_source: fixed_suffix]
         └── +3V3 (A1.4, C12/C18 1µF, D4/R14 2k, R1 1.5k DNP, D5.3 clamp)
               └── R20 (4.7Ω 0603) ──► CLAMP_K ──┬── U6.2 (CJ431 K, U6.3 A=GND)
                                                 └── R18(2k)/R19(5.1k) → U6.1 (REF, V_KA = 3.483V)
```

---

## Analyzer Verification

### Component Count & Schematic ↔ PCB Cross-Reference
- **Count:** `69` schematic = `69` PCB (**100% exact match**).
- **Footprints:** **69/69 exact match** (`0` mismatches).
- **Multi-pin nets:** **55/55 exact pin-set match** across schematic and PCB (`11` expected single-pin `NO_CONNECT` / `unconnected-*` nets on `J2.A8/B8`, `U2.4`, and `U1` unused GPIOs).
- **BOM / CPL Parity:** `31` BOM lines (`53` SMT placements) = `53/53` Top-side CPL placements (`0` bottom SMT; `A1` and `J1` excluded as manual THT; `10` DNP parts excluded).

### Component Pinout Verification

| Ref | Value / MPN | Package / Footprint | Datasheet Verified (File & Page/Table) | Verification Status | Match |
|---|---|---|---|---|---|
| `U7` | `TPS2116DRLR` | `SOT-583-8` | [C3235557_TPS2116DRLR.pdf](../../datasheets/C3235557_TPS2116DRLR.pdf) Table 5-1 (p. 3), Fig 5-1 & `DRL0008A` (pp. 3, 22–23) | **Verified (datasheet)** | **Match** (`1=GND, 2/7=VOUT(+5V), 3=VIN1(LDO_5V), 4=PR1, 5=MODE(LDO_5V), 6=VIN2(VBUS_FUSED), 8=ST`) |
| `U3` | `LDL1117S50R` | `SOT-223-3_TabPin2` | [C970558_LDL1117S50R.pdf](../../datasheets/C970558_LDL1117S50R.pdf) Fig 2 & Table 1 (p. 3) | **Verified (datasheet)** | **Match** (`1=GND, 2/Tab=VOUT(LDO_5V), 3=VIN(VIN)`) |
| `U6` | `CJ431` | `SOT-23` | [C3113_CJ431.pdf](../../datasheets/C3113_CJ431.pdf) Pin Connections (p. 1) | **Verified (datasheet)** | **Match** (`1=REF, 2=K(CLAMP_K), 3=A(GND)`) |
| `U2` | `TPMIC5504-3.3YM5` | `SOT-23-5` | [C3021093_TPMIC5504-3.3YM5.pdf](../../datasheets/C3021093_TPMIC5504-3.3YM5.pdf) SOT23-5 Pin Config (p. 2) | **Verified (datasheet)** | **Match** (`1=VIN(+5V), 2=GND, 3=EN(+5V), 4=NC, 5=VOUT(+3V3)`) |
| `U1` | `PY32F071C1BU6TR` | `QFN-48-1EP_6x6mm_P0.4mm` | [PY32F071_Datasheet_V1.4.pdf](../../datasheets/PY32F071_Datasheet_V1.4.pdf) Fig 3-6 & Table 3-2 (pp. 30, 32–52) | **Verified (datasheet)** | **Match** (`49/49` pins incl. `24/48=VCC`, `23/47/49=VSS`, `8=VSSA`, `9=VCCA`, `32=PA11`, `33=PA12`, `34=PA13`, `37=PA14`, `44=PF8-BOOT0`) |
| `U5` | `SRV05-4A` | `SOT-23-6` | [C20615829_...pdf](../../datasheets/C20615829_ESD_Protection_Diodes_with_Low_Clamping_Voltage_SOT-23-6.pdf) Pin Config (p. 1) & Option 1 (p. 5) | **Verified (datasheet)** | **Match** (`1,6=D+`, `3,4=D-`, `2=VN(GND)`, `5=VP(VBUS)`) |
| `D5` | `BAT54C` | `SOT-23` | [C22466350_...pdf](../../datasheets/C22466350_dual_schottky_barrier_diode_common_cathode.pdf) Pinout (p. 1) | **Verified (datasheet)** | **Match** (`1=A1(D-)`, `2=A2(D+)`, `3=Common K(+3V3)`) |
| `D1` | `1N4007` (`M7`) | `D_SMA` | [C95872_1N4007_DNP.pdf](../../datasheets/C95872_1N4007_DNP.pdf) Mechanical Data (p. 1) | **Verified (datasheet)** | **Match** (`1=K(VIN)`, `2=A(J4.1)`) |
| `F1` | `JK-nSMD050` | `Fuse_1206_3216Metric` | [JK-NSMD050_...pdf](../../datasheets/JK-NSMD050_Polymeric_PTC_Resettable_Fuse_6V_500mA_Surface_Mount_1206.pdf) Table (p. 3) | **Verified (datasheet)** | **Match** (non-polarized PTC between `VBUS` and `VBUS_FUSED`) |
| `Y1` | `X322524MOB4SI` (`24 MHz`) | `Crystal_SMD_3225-4Pin` | [C70590_X322524MOB4SI.pdf](../../datasheets/C70590_X322524MOB4SI.pdf) Top View Connection (p. 1) | **Verified (datasheet)** | **Match** (`1=PF0`, `3=PF1`, `2,4=GND`) |
| `J2` | `HC-TYPE-C-16P-01A` | `USB_C_Receptacle_HCTL...` | [HC-TYPE-C-16P-01A_...pdf](../../datasheets/HC-TYPE-C-16P-01A_USB-C_(USB_TYPE-C)_Receptacle_Connector_16_Position_Surface_Mount_Right_Angle.pdf) Pin Assignments (p. 1) | **Verified (datasheet)** | **Match** (`A4/B4/A9/B9=VBUS`, `A5/B5=CC1/CC2`, `A6/B6=D+`, `A7/B7=D-`, `A1/B1/A12/B12/SH=GND`) |
| `SW1–SW3` | `TS-1187A-B-A-B` | `SW_SPST_TL3342` | [TS-1187A-B-A-B_...pdf](../../datasheets/TS-1187A-B-A-B_Tactile_Switch_SPST_160gf_1.5mm_5.1mm_x_5.1mm_Surface_Mount.pdf) Schematic/PCB Layout (p. 1) | **Verified (datasheet)** | **Match** (internal bridge A–B / C–D matches TL3342 pins `1` & `2`) |
| `R16,R17,R20` | `0402WGF470JTCE`, `0603WAF470KT5E` | `R_0402`, `R_0603` | [0402WGF5101TCE_...pdf](../../datasheets/0402WGF5101TCE_5.1kΩ_±1%_62.5mW_0402_Thick_Film_Resistor.pdf) Part Code §2.4.3 (`J=10⁻¹`, `K=10⁻²`, p. 2) | **Verified (datasheet)** | **Match** (`470J = 47.0 Ω`, `470K = 4.70 Ω`) |
| `FB1` | `GZ1608D601TF` | `L_0603_1608Metric` | No local PDF (`status: no_datasheet` in manifest) | **Unverified** (2-pin passive ferrite bead) | **Plausible** (0603 series bead `+5V → VCCA`) |
| `J1`, `A1`, `J4`, `TP1–4` | Headers / Barrel / Loops | THT footprints | Standard KiCad footprints; raw Sch + PCB | **Raw-file verified** | **Match** |
| `R*`, `C*`, `D2–D4`, `Y2`, `FID*` | Passives / LEDs / DNP / Fiducials | Standard SMD | Raw Sch + PCB (`D2–D4` `1=K, 2=A`) | **Skipped / Raw-file verified** | **Match** |

### Pinout Ambiguity & Plausibility
- **`U7` (`TPS2116DRLR`, `SOT-583-8`):** Raw PCB pad coordinates match TI `DRL0008A` (`C3235557_TPS2116DRLR.pdf`, p. 23) to the micron: `0.67 × 0.30 mm` pads, `0.50 mm` pitch, `1.48 mm` horizontal pad-center spacing (`x = ±0.74 mm`). [export_jlcpcb_cpl.py](export_jlcpcb_cpl.py) applies `+270°` for EasyEDA `-BL` (`-90° + 270° = 180°` CPL).
- **`U3` (`LDL1117S50R`, `SOT-223-3_TabPin2`):** Matches ST `DS12022` Table 1 (p. 3): `1=GND`, `2/Tab=VOUT`, `3=VIN` (same pinout as `AMS1117-5.0`, **different** from some regulators where pin 1 is `IN` or `ADJ`). CPL applies `+180°` (`180° + 180° = 0°` CPL).
- **`U6` (`CJ431`, `SOT-23`):** Wires `1=REF, 2=K, 3=A`, matching JSCJ `CJ431` (`C3113_CJ431.pdf`, p. 1 — opposite of `CD431` / TI `TL431DBZ`). Symbol `Datasheet` property now correctly points to LCSC `C3113` PDF.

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
| **`TP1`–`TP4`** (DNP) | `1` | `VBUS`, `LDO_5V`, `GND`, `VCCA` | Bench test points | `1.0 mm` PTH (`RH-5001` on Unit #1 only) |
| **`A1`** (Uno R3) | `1–32` | `A7, +5V(IOREF), RST, +3V3, +5V, GND×3, VIN, A0–A5, D0–D13, A6, SDA, SCL` | Shield headers | `A1.2 IOREF = +5V`; `A1.4 3V3 = +3V3` (`U2`); `A1.8 VIN = VIN` |

### Net Tracing
- **`VBUS → VBUS_FUSED → +5V`:** `J2 (A4/A9/B4/B9)` → `C19 (100 nF)` + `TP1` + `U5.5` + `F1.1` → `F1.2` (`VBUS_FUSED`) → `C20 (1 µF)` → `U7.6 (VIN2)` → `U7.2,7 (+5V)`.
- **`VIN → LDO_5V → +5V`:** `J4.1` → `D1 (1N4007)` → `VIN` (`A1.8`, `C13 10 µF`) → `U3.3 (VI)` → `U3.2/Tab (LDO_5V)` → `C14 (4.7 µF)` + `TP2` + `U7.3 (VIN1)` + `U7.5 (MODE)` + `R21 (10 kΩ)` → `U7.4 (PR1)` / `R22 (3.3 kΩ)` / `R23 (100 kΩ → U7.8 ST)` → `U7.2,7 (+5V)`.
- **`+5V → VCCA`:** `+5V` → `FB1` → `VCCA` (`C3 100 nF`, `TP4`, `U1.9`).
- **`+5V → +3V3 → CLAMP_K`:** `+5V` → `U2.1 (VIN)` & `U2.3 (EN)` → `U2.5 (+3V3)` (`C12/C18 1 µF`, `D4/R14`, `A1.4`, `D5.3`) → `R20 (4.7 Ω)` → `CLAMP_K` (`U6.2 K`, `R18 2 kΩ` → `U6.1 REF` / `R19 5.1 kΩ → GND`).
- **USB `D+`/`D-`:** `J2 (A6/B6)` → `U5.1,6` → `D5.2` → `R17 (47 Ω)` → `U1.33 (PA12)`; `J2 (A7/B7)` → `U5.3,4` → `D5.1` → `R16 (47 Ω)` → `U1.32 (PA11)`.

---

## Deep Review

### 1. `U7` (`TPS2116DRLR`) + `U3` (`LDL1117S50R`) Priority Power Mux
- **Mode & Truth Table Check (`C3235557_TPS2116DRLR.pdf`, Table 7.3.1, p. 10 & §7.6.1, p. 12):**
  - **`VIN` (`7–12 V`) Present (USB absent or simultaneous):** `U3` regulates `LDO_5V` to `5.0 V` (`±2%`, `4.90–5.10 V`). `MODE` (`U7.5`) is tied to `VIN1` (`LDO_5V`), placing `U7` in **Priority Mode** (`V_IH,MODE = 1.0 V min`, p. 6). With `ST` open-drain Hi-Z, `V_PR1 = 5.0 × 3.3 / 13.3 = 1.241 V > V_REF (1.00 V typ, 1.08 V max)`, selecting `VIN1` (`LDO_5V`) and pulling `ST` Hi-Z.
  - **USB-Only (`VIN` absent):** `LDO_5V = 0 V`, so `MODE = 0 V ≤ 0.35 V` (`V_IL,MODE` max, p. 6) and `PR1 = 0 V`. Per Table 7.3.1 row 6 (`External Bias ≤ 0.35 V`, `PR1 = Low`), `U7` selects the higher supply (`VIN2 > VIN1` → `VOUT = VIN2 = VBUS_FUSED`) and pulls `ST` low. During `LDO_5V` ramp-down across the `0.35 V..1.0 V` `MODE` transition band, `PR1 < 0.25 V << V_REF (0.92 V min)` and `VIN2 > VIN1`, so both truth-table paths select `VIN2` without glitching.
  - **Hysteresis & Worst-Case Stackup (`R21 = 10 kΩ ±1%`, `R22 = 3.3 kΩ ±1%`, `R23 = 100 kΩ ±1%`, `V_REF = 0.92–1.08 V`):**
    - When `VIN2` is active (`ST = LOW`, `R22 || R23 = 3.195 kΩ`), nominal rising trip is **`4.130 V`** (`3.740–4.529 V` worst-case across `±8%` `V_REF` + `±1%` resistors) — `+306 mV` below `LDL1117S50R` worst-case minimum (`4.835 V` at `125 °C` + `15 mV` load reg).
    - When `VIN1` is active (`ST = Hi-Z`, `R22 = 3.30 kΩ`), nominal falling trip is **`4.030 V`** (`3.653–4.412 V` worst-case), providing `100 mV` (`87–117 mV`) clean hysteresis above `U2` dropout.
  - **True Reverse-Current Blocking (RCB) & Unpowered USB Host:** Unlike the `81ea221` discrete `Q1`/`Q2` circuit, `TPS2116` enforces bidirectional RCB on both `VIN1` and `VIN2` (`V_RCB,R = 42–70 mV`, `t_RCB = 2 µs`, `I_REV ≤ 0.05 µA` @ 85 °C, p. 6). Applying `VIN` with an unpowered/shorted USB host (`VBUS = 0 V`) or applying USB-only power with `VIN` open produces **zero back-feed** (`LDO_5V = 0 V` on USB-only, satisfying `LDL1117` `V_OUT ≤ V_IN + 0.3 V` abs max on p. 5).
  - **Switchover Droop (`t_SW = 8 µs` break-before-make, p. 7 & §7.5, p. 12):** With `~4.0 µF` effective `+5V` capacitance (`C17` 4.7 µF + `C11` 1 µF + `0.4 µF` 100 nF caps, DC-biased at `5 V`), `ΔV ≈ I_load × 8 µs / 4.0 µF` gives `~30 mV` at `15 mA` idle, `~0.40 V` at `200 mA`, and `~1.0 V` at `500 mA` (approaching `U1` POR at `~1.6 V` only above ~`1.5 A`).
  - **Layout Gap (WARNING):** `C14` (`7.51 mm` center / `6.28 mm` pad) on `LDO_5V`, `C20` (`8.06 mm` / `6.71 mm` pad) on `VBUS_FUSED`, and `C11` (`15.15 mm`) on `+5V` are farther than TI §10.1's "as close as possible" guidance (`C6` at `10.10 mm` is DNP). Verify switchover ringing/overshoot during Bring-Up Block 4.

### 2. `U3` (`LDL1117S50R`) Ceramic Stability & Thermal Limit
- `C13 = 10 µF` `50 V` X5R (`1206`) satisfies the `≥ 1 µF` input cap requirement (`DS12022` §6.2, p. 7); `C14 = 4.7 µF` `16 V` X5R (`0603`, ~`2.5–3.2 µF` effective @ `5 V`, ESR `~5–20 mΩ` @ `100 kHz`) sits squarely inside Figure 20's `1–22 µF` / `0.01–10 Ω` stability window (p. 12).
- **Thermal Limit Discrepancy (WARNING):** `U3` tab (`pad 2`) has no custom `F.Cu` thermal pour (`0.60 mm` track only). Using `DS12022` `θJ-A = 120 °C/W` (p. 5), `T_J-OP(max) = 125 °C` yields `P_DMAX = 0.833 W` @ `Ta = 25 °C` (`~417 mA @ 7 V`, `~208 mA @ 9 V`, `~119 mA @ 12 V`), vs. `~650 / 350 / 200 mA` documented in [README.md](README.md) and [JLCPCB-CHECKLIST.md](JLCPCB-CHECKLIST.md).

### 3. `U6` (`CJ431`) Stabilized Active `+3V3` USB Clamp & `U2` (`TPMIC5504-3.3YM5`)
- **Clamp Threshold & Loop Stability:** Moving `R18` (`2.0 kΩ`) to `CLAMP_K` (`U6.2`) inside `R20 = 4.7 Ω` (`0603WAF470KT5E`, `100 mW`) gives `V_KA = 2.495 × (1 + 2.0/5.1) = 3.483 V` nom (`3.43–3.54 V` across `±1%` tolerances, strictly above `U2` `3.366 V` max so `U6` is off at idle). Because `U6`'s feedback loop now closes around `CLAMP_K` with zero `10 Ω × 2 µF` pole inside the loop, crossover sees resistive `4.7 Ω`. During a `13–14 mA` `5 V` USB TX clamp injection, `CLAMP_K` sits at `3.481 V` and `+3V3` rises by `13 mA × 4.7 Ω ≈ 62 mV` to **`3.543 V`** (`< 3.63 V` abs max on `3.3 V` shields).
- **Carry-Over USB Signaling:** Because `U1` is fixed `5 V`, `D+`/`D-` clamp via `D5` (`BAT54C`, `V_F ≈ 0.35–0.42 V` @ `10 mA`, `C22466350` p. 2) to `~3.86–3.93 V` (vs `3.6 V` USB FS `V_OH(max)`) and `R16`/`R17 = 47 Ω` + `~25–35 Ω` PHY output impedance yields `Z_DRV ≈ 72–82 Ω` (vs `28–44 Ω` USB FS). Test across the 3-port USB host/hub matrix in [BRINGUP-TEST-PLAN.md](BRINGUP-TEST-PLAN.md).
- **`U2` (`TPMIC5504-3.3YM5`):** `C12` + `C18` (`2 × 1 µF` `50 V` X7R `0805`) meet the `1–10 µF` ceramic spec (`C3021093` p. 2). Note `RθJA = 380 °C/W` (p. 2) limits continuous `+3V3` shield load to **`≤ 150 mA`** at `Ta = 25 °C` (`Tj = 121.9 °C`).

### 4. `U1` (`PY32F071`), `Y1` (`24 MHz`), and `SW3` (`BOOT`)
- `Y1` (`X322524MOB4SI`, `C70590`, `C_L = 12 pF` typical, ESR `≤ 50 Ω`, p. 1) paired with `C4`/`C5 = 18 pF` (`C_pin ≈ 5 pF` or `~3 pF` stray → `C_eff ≈ 12.0–14.0 pF`) — clean match.
- `SW3` (`+5V` → `R15 100 kΩ` / `R4 5.1 kΩ` → `U1.44` `PF8-BOOT0`): `0 V` released, `4.997 V` pressed (`> 0.7 × 5 V = 3.5 V` `V_IH`, `PY32F071` Table 5-22 p. 69).

---

## Signal Analysis Review

### Power Regulators
- **`U3` (`LDL1117S50R`, `VIN → LDO_5V`):** `LDO`, `vref_source = fixed_suffix`, `estimated_vout = 5.0 V`, `vout_net_mismatch = false`. Verified against `C970558_LDL1117S50R.pdf`.
- **`U2` (`TPMIC5504-3.3YM5`, `+5V → +3V3`):** `LDO`, `vref_source = fixed_suffix`, `estimated_vout = 3.3 V`, `vout_net_mismatch = false`. Verified against `C3021093_TPMIC5504-3.3YM5.pdf`.

### Voltage Dividers & Feedback Networks

| Divider | Top / Bottom | Ratio | Voltage / Purpose | Status |
|---|---|---|---|---|
| `R21 / R22 (+ R23)` | `10 kΩ / 3.3 kΩ` (`|| 100 kΩ` when `ST=LOW`) | `0.2481` (`0.2421` with `R23`) | `LDO_5V` → `U7.4 PR1` (`4.13 V` rise / `4.03 V` fall) | **Datasheet-verified (`TPS2116`)** |
| `R18 / R19` | `2.0 kΩ / 5.1 kΩ` | `0.7183` | `CLAMP_K` → `U6.1 REF` (`V_KA = 3.483 V` nom) | **Datasheet-verified (`CJ431`)** |
| `R4 / R15` | `5.1 kΩ / 100 kΩ` | `0.9515` | `SW3` (`BOOT0`) series + pull-down (`4.997 V` when pressed) | **Raw-file + `ngspice` verified** |

### RC/LC Filters
- **`R13` (`5.1 kΩ`) / `C16` (`100 nF`):** Reset low-pass debounce on `NRST` (`fc = 312.07 Hz`, `τ = 510 µs`), verified by `analyze_schematic.py` and `ngspice` (`312.069 Hz`).

### Protection Devices
- **`F1` (`JK-nSMD050`):** `1206` PPTC polyfuse on `VBUS → VBUS_FUSED` (`I_hold = 500 mA`, `I_trip = 1.0 A`, `V_max = 6.0 V`, `R1_max = 0.70 Ω`, `JK-NSMD050` p. 3).
- **`U5` (`SRV05-4A`):** Low-capacitance (`1.5 pF` I/O–I/O, `3.0 pF` I/O–GND) ESD array on USB `D+`/`D-` and `VBUS` (`VP = VBUS`, `VN = GND`, `C20615829` p. 1–2).
- **`D1` (`1N4007`/`M7`):** Reverse-polarity protection between `J4.1` and `VIN` (`1 kV / 1 A`, `C95872` p. 1). *(Note: `A1.8 VIN` bypasses `D1`.)*
- **`D5` (`BAT54C`):** Common-cathode dual Schottky (`30 V / 200 mA`, `C22466350` p. 1) clamping `D+`/`D-` to `+3V3` / `U6`.

### LED Circuits

| Ref | Color / MPN | Rail | Resistor | `V_f` Range (Datasheet) | `I_LED` Estimate | Rating Margin |
|---|---|---|---|---|---|---|
| `D2` | Green (`KT-0805G`) | `+5V` (active-low `PB13`) | `R9 = 2.2 kΩ` | `2.6–3.1 V` | `~0.86–1.09 mA` | **PASS** |
| `D3` | Red (`NCD0805R1`) | `+5V` | `R12 = 5.1 kΩ` | `1.6–2.6 V` | `~0.47–0.67 mA` | **PASS** |
| `D4` | Red (`NCD0805R1`) | `+3V3` | `R14 = 2.0 kΩ` | `1.6–2.6 V` | `~0.35–0.85 mA` | **PASS** |

### Crystal Circuits
- **`Y1` (`X322524MOB4SI`, `24 MHz`):** `C4 = C5 = 18 pF` `0402` C0G (`C_eff = 9 pF + ~3–5 pF` stray = `12–14 pF` vs `12 pF` `C_L`) — **PASS**.
- **`Y2` (`32.768 kHz`):** DNP (`C7`/`C8` `15 pF` DNP).

### Decoupling Analysis
- Populated decoupling totals **`20.1 µF`** across 13 caps (`VBUS`: `0.1 µF`, `VBUS_FUSED`: `1.0 µF`, `VIN`: `10.0 µF`, `LDO_5V`: `4.7 µF`, `+5V`: `6.1 µF` across 6 caps, `VCCA`: `0.1 µF`, `+3V3`: `2.0 µF`), plus `0.1 µF` reset debounce `C16` and `36 pF` crystal load `C4`/`C5`. See [PDN Impedance](#pdn-impedance) for rail-by-rail impedance points.

### Bus Topology
- **`I2C1` (`I2C1_SCL` = `PB10` / `A1.32`, `I2C1_SDA` = `PB11` / `A1.31`):** `5.1 kΩ` pull-ups `R6`/`R5` to `+5V` (`~10 pF` est. bus cap, `5.0 V` standard/fast-mode compatible; shields sharing `I2C1` must be `5 V`-tolerant).
- **`I2C2` (`I2C2_SCL` = `PB13` / `A1.28 D13`, `I2C2_SDA` = `PB14` / `A1.27 D12`):** Shared with `D2` (`GREEN LED` via `R9 2.2 kΩ` to `+5V`) and `SW1` (`BTN` via `R7 22 kΩ` pull-up to `+5V`) — expected Uno R3 multiplexing; no external `I2C2` pull-up conflicts if used as SPI/GPIO.

### USB Compliance
- **Connector & CC:** USB-C 16P (`J2`) with `5.1 kΩ` pull-downs `R2` (`CC1`) and `R3` (`CC2`) — **PASS** (UFP sink).
- **ESD & VBUS:** `U5` (`SRV05-4A`) on `D+`/`D-` and `VBUS`; `F1` (`500 mA` PTC) + `C19` (`100 nF`) + `C20` (`1 µF`) = `1.1 µF` ahead of `U7` (with `9.3 µF` total USB-side capacitance < `10 µF` USB 2.0 spec).
- **Differential Pair:** `D+` (`J2 → U5 → R17 → PA12`) = `28.32 + 10.36 = 38.68 mm`; `D-` (`J2 → U5 → R16 → PA11`) = `24.18 + 12.87 = 37.05 mm`; **delta = `1.63 mm`** (well within USB 2.0 FS `±25 mm`).
- **Fixed-5 V Caveat:** `V_OH` clamps to `~3.86–3.93 V` and `Z_DRV ≈ 72–82 Ω` (see [Critical Findings](#critical-findings)).

### Simulation Verification (`ngspice` 47)
*The `spice` skill batch runner is not installed in this repo; 4 targeted `ngspice` 47 verification benches were executed instead:*
- **Pass — `R13/C16` Reset Low-Pass Filter (AC):** `fc = 312.069 Hz` (matches analyzer `312.07 Hz`, `< 0.01%` error).
- **Pass — `U7` `PR1` Priority Divider & `ST` Hysteresis (DC Sweep):** Rising switchover (`ST = 0 V`) = **`4.1303 V`**, falling switchover (`ST = Hi-Z`) = **`4.0304 V`** (`100 mV` hysteresis confirmed).
- **Pass — `SW3` `BOOT0` Divider (`R4/R15`) (DC):** `boot0_pin = 4.99745 V` with `10 MΩ` input load (`> 3.5 V` `V_IH`).
- **Info (Behavioral Model) — `U6` (`CJ431`) + `R20 = 4.7 Ω` Clamp Transient:** Behavioral `CJ431` macro (`V_ref = 2.5 V`, `f_p = 1.5 kHz`, `Z_KA ≈ 0.2 Ω`) with `U2` sourcing-only `3.3 V` LDO + `2 µF` (`10 mΩ` ESR) settles cleanly under a `14 mA` USB TX burst (`v33_idle = 3.2998 V`, `v33_peak = 3.864 V` during macro slew, `v33_steady = 3.5431 V`, `vk_steady = 3.4808 V`, zero sustained oscillation). *Model caveat: uses a generic behavioral `CJ431` macro rather than a vendor transistor-level SPICE subcircuit — confirm experimentally with a short-ground-spring scope check in Bring-Up Block 2.*

---

## Power Analysis

### PDN Impedance

Analyzer PDN impedance profile (`1 kHz – 100 MHz`, MLCC parasitics):

| Rail | Caps | Total µF | `1 kHz` | `100 kHz` | `1 MHz` | `10 MHz` | `100 MHz` |
|---|---:|---:|---:|---:|---:|---:|---:|
| `VBUS` | 1 (`C19` 100 nF) | `0.1` | `1591.5 Ω` | `15.94 Ω` | `1.850 Ω` | `0.957 Ω` | `0.995 Ω` |
| `VBUS_FUSED` | 1 (`C20` 1 µF) | `1.0` | `159.2 Ω` | `1.592 Ω` | `0.161 Ω` | `0.064 Ω` | `0.566 Ω` |
| `VIN` | 1 (`C13` 10 µF) | `10.0` | `15.92 Ω` | `0.159 Ω` | `0.013 Ω` | `0.068 Ω` | `0.691 Ω` |
| `LDO_5V` | 1 (`C14` 4.7 µF) | `4.7` | `0.050 Ω` | `0.079 Ω` | `0.057 Ω` | `0.061 Ω` | `0.438 Ω` |
| `+5V` | 6 (`C1,C2,C9,C10,C11,C17`) | `6.1` | `26.09 Ω` | `0.263 Ω` | `0.039 Ω` | `0.029 Ω` | `0.149 Ω` |
| `VCCA` | 1 (`C3` 100 nF) | `0.1` | `1591.5 Ω` | `15.94 Ω` | `1.850 Ω` | `0.957 Ω` | `0.995 Ω` |
| `+3V3` | 2 (`C12,C18` 1 µF) | `2.0` | `0.050 Ω` | `0.075 Ω` | `0.094 Ω` | `0.032 Ω` | `0.282 Ω` |

### Power Budget
- **USB-C Idle (`5.0 V`):** `~11–15 mA` total (`U1` `8.4–12.7 mA` @ `72 MHz` per `PY32F071` Table 5-7 p. 63; `D3` `~0.59 mA`; `D4` `~0.65 mA`; `R18/R19` `~0.46 mA`; `U2` `Iq = 15 µA`; `U7` `Iq = 1.35 µA`).
- **`VIN` (`7–12 V`) Idle:** Add `U3` `Iq` (`250 µA` typ, `500 µA` max, `DS12022` p. 6) + `R21/R22` (`376 µA`) + `U7` `Iq` (`1.32 µA`) ≈ `+0.63 mA` (`~12–16 mA` total — **`~7 mA` lower** than `81ea221`'s `AMS1117` + `CJ431` divider).
- **Available Headroom:** USB-C `500 mA` polyfuse (`F1`); `+3V3` (`U2`) `≤ 150 mA` thermal ceiling; `VIN` (`U3`) `≤ 417 mA @ 7 V`, `≤ 208 mA @ 9 V`, `≤ 119 mA @ 12 V` continuous at `Ta = 25 °C` without custom `F.Cu` thermal pour.

### Power Sequencing
- `U7` turns on `VOUT` (`+5V`) with `t_D = 1.0 ms` delay and `t_SS = 1.7 ms` linear soft-start (`TPS2116` §6.6, p. 7). `U2` (`EN = +5V`) tracks `+5V` monotonically above `V_IH(EN) = 1.0 V` (`TPMIC5504` p. 3) with zero sequencing hazards.

### Sleep Current Audit
- `analyze_schematic.py` reports `total_estimated_sleep_uA = 8.08 mA` and `realistic_total_uA = 10.84 mA`, which over-counts DNP `R1` (`1.5 kΩ`, `2.20 mA`) and assumes `5 mA` generic LED currents. Realistic always-on static board overhead in MCU `Stop` mode (`~5–130 µA`, `PY32F071` Table 5-9 p. 64) is **`~1.72 mA` on USB** (`D3` `0.59 mA` + `D4` `0.65 mA` + `R18/R19` `0.46 mA` + `U2` `15 µA` + `U7` `1.35 µA`) and **`~2.35 mA` on `VIN`** (adding `R21/R22` `0.38 mA` + `U3` `0.25 mA`).

### Inrush Analysis
- **Total USB hot-plug capacitance = `9.3 µF`** (`C19` `0.1 µF` + `C20` `1.0 µF` = **`1.1 µF`** immediate ahead of `U7`, plus `8.2 µF` downstream on `+5V`/`+3V3`/`VCCA` soft-started by `U7` over `1.7 ms` at `I_INRUSH = 8.2 µF × 5 V / 1.7 ms = 24.1 mA` per `TPS2116` Eq. 1, p. 15) — well within USB 2.0's `10 µF` hot-plug limit (**PASS**).
- On `LDO_5V`, `U3` charges `C14` (`4.7 µF`) smoothly during `VIN` ramp; `U7` soft-starts downstream `+5V` (`24.1 mA`).

### Voltage Derating
- All populated capacitors maintain **`≥ 3×` voltage margin**: `C13` (`50 V` X5R on `7–12 V` = `4.2×`), `C14` & `C17` (`16 V` X5R on `5 V` = `3.2×`), and all other ceramics (`C1–C5`, `C9–C12`, `C16`, `C18–C20`) rated `50 V` on `≤ 5 V` (`≥ 10×`).

---

## Standards Compliance (IPC-2221A / Class 2)

- **Product Classification:** IPC-2221A Class 2 (general-purpose USB/shield development board).
- **Conductor Spacing (IPC-2221A Table 6-1):** Max `12 V` (`VIN`), actual minimum spacing `0.18 mm` (`≥ 0.10 mm` required) — **PASS**.
- **Current Capacity (IPC-2221A / IPC-2152):** All high-current trunks (`VBUS`, `VBUS_FUSED`, `VIN`, `LDO_5V`, `+5V`) use **`0.60 mm`** external `1 oz` copper traces (`~1.66 A` at `ΔT = 10 °C`, `> 3×` margin at `500 mA` USB and `> 2×` margin on `VIN`/`LDO_5V`). Secondary `+3V3` uses `0.25 mm` (`~0.87 A` >> `150 mA` `U2` thermal ceiling) and `VCCA` uses `0.16 mm` (`~0.64 A` >> `< 5 mA` analog draw). Trunk transitions use `4×` `0.70/0.35 mm` vias; short `0.16–0.25 mm` pad entry stubs are verified by [power_trunk_check.py](power_trunk_check.py) — **PASS**.
- **Annular Ring & Via-in-Pad:** `242×` `0.55/0.25 mm` (`0.15 mm` annular ring) and `4×` `0.70/0.35 mm` (`0.175 mm` annular ring) vias exceed `0.125 mm` fab & `0.05 mm` IPC Class 2 minimums. `U1` Pad 49 (`VSS_EP`) has a 3×3 grid of `9` tented `0.55/0.25 mm` GND thermal vias in-pad plus `1` adjacent (`10/9` `TV-001` adequate).

---

## Design Analysis (Native ERC, DRC, Silkscreen & Tooling)

- **Native `kicad-cli sch erc --severity-all`:** **0 errors, 0 warnings** (`3` expected embedded custom-library notices for `MicroPetal` and `MCU_Puya_PY32`) — **PASS**.
- **Native `kicad-cli pcb drc --severity-all --refill-zones --schematic-parity`:** **0 violations, 0 unconnected items, 0 schematic parity issues** — **PASS**.
- **Silkscreen (`silk_annotator.py --inspect`):** **65/65** non-fiducial footprints labeled (`25` REF, `39` value-only passives, `1` value-only other), `0` text/shape overlaps, `0` keepout/pad hits, `0` out-of-bounds, `0` QR hits, `0` tether drift, `0` split pairs — **`RESULT: PASS`**. Verified `J1` dual-sided `"5V!"` warnings, `U7 = "U7 TPS2116"`, `U3 = "U3 LDL1117"`, `U6 = "U6 CJ431"`, `SW1 = "BTN"`, `SW2 = "RST"`, `SW3 = "BOOT"`, and `B.SilkS` `5 × 5 mm` QR placeholder box + GitHub URL.
- **Custom R3 Checks:** `python3 hardware/r3/power_trunk_check.py` passes with exit code `0`; `test_r3_tooling.py` passes **8/8** unit tests (`0.001 s`).

---

## PCB Layout Analysis

- **Board Overview:** `68.834 × 53.594 mm`, 2 layers (`F.Cu`, `B.Cu`), `1.6 mm` FR-4, `1 oz` Cu, **ENIG** finish, `69` footprints (`68` Front / `1` Back — only `A1` THT; **`0` bottom SMD**), `817` track segments (`1861.21 mm` total track length), `246` through vias (`242×` `0.55/0.25 mm`, `4×` `0.70/0.35 mm`), `2` filled GND copper zones (`F.Cu` `68.2%` / `2417.62 mm²`, `B.Cu` `78.1%` / `2770.96 mm²`), `0` unrouted nets, Standard DFM tier (`0` violations; min track `0.16 mm`, min spacing `0.18 mm`, min drill `0.25 mm`).
- **Footprint Placement & Mechanical Clearance:** `J1` (`1×4` horizontal male header) is recessed at `X = 110.8 mm` (`10.8 mm` from left `Edge.Cuts` at `100.0 mm`, `0 mm` overhang; pins point `-X`, giving `+5.96 mm` clearance under the `8.50 mm` Uno shield plane). `TP1–TP4` (`1.0 mm` PTH, DNP) sit clear of SMD bodies.
- **USB Differential Pair (`D+`/`D-`):** `D+` = `38.68 mm` (`Net-(U5-IO1)` `28.32 mm` + `/PA12` `10.36 mm`), `D-` = `37.05 mm` (`Net-(U5-IO2)` `24.18 mm` + `/PA11` `12.87 mm`), **delta = `1.63 mm`**, `0` vias, all `F.Cu` — well within USB 2.0 FS `±25 mm`.
- **Decoupling Placement:** `U1` closest populated cap `C1` at `5.06 mm` (`C2` `5.12 mm`, `C3` `6.50 mm`); `U2` `C12` (`+3V3`) at `3.12 mm` and `C11` (`+5V` populated) at `5.51 mm` (`C6` DNP at `4.05 mm`); `U3` `C14` at `4.40 mm` and `C13` at `4.45 mm`; `U5` `C19` at `4.32 mm`; `U7` `C14` at `7.51 mm` (`6.28 mm` pad), `C20` at `8.06 mm` (`6.71 mm` pad), and populated `+5V` cap `C11` at `15.15 mm`.

---

## Thermal Analysis

- **`analyze_thermal.py`:** Score **100/100**, `0` findings (`U2` generic `Tj = 33.5 °C` at `0.034 W`; `U3` skipped because `VIN` voltage is unparsed).
- **Datasheet-Verified Thermal Table (`Ta = 25 °C`):**

| Ref | Part | Datasheet `RθJA` / Limit | Operating / Worst-Case `P_D` & `Tj` | Assessment |
|---|---|---|---|---|
| `U3` | `LDL1117S50R` (`SOT-223`) | `120 °C/W`, `T_J-OP = 125 °C` (`DS12022` p. 5) | `P_DMAX = 0.833 W` (`~417 mA @ 7 V`, `~208 mA @ 9 V`, `~119 mA @ 12 V` un-poured) | **WARNING** — tighter than `650/350/200 mA` in docs |
| `U2` | `TPMIC5504-3.3YM5` (`SOT-23-5`) | `380 °C/W`, `P_D(max) = 400 mW` (`C3021093` p. 2) | `~1.7 mW` idle (`26 °C`); `255 mW` @ `150 mA` (`121.9 °C`) | **WARNING** — hard `150 mA` ceiling at `25 °C` |
| `U7` | `TPS2116DRLR` (`SOT-583-8`) | `111.5 °C/W`, `T_SD = 170 °C` (`C3235557` pp. 4, 6) | `R_ON = 46–55 mΩ` → `14 mW` @ `500 mA` (`Tj = 26.6 °C`) | **PASS** |
| `U6` | `CJ431` (`SOT-23`) | `417 °C/W`, `P_D = 300 mW` (`C3113` p. 2) | `~45 mW` during `13 mA` USB TX burst (`ΔT = 18.8 °C`) | **PASS** |
| `R20` | `4.7 Ω` (`0603WAF470KT5E`) | `100 mW` @ `70 °C` (UNI-ROYAL p. 4–5) | `0.8 mW` @ `13 mA` TX burst (`47 mW` @ `100 mA` fault) | **PASS** |

---

## EMC / Cross-Domain Analysis

- **`cross_analysis.py`:** `4` informational findings (`EG-001` on `J2`/`J4`, `DA-001` on `VIN`/`LDO_5V`), **0 errors, 0 warnings**.
- **`analyze_emc.py`:** Pre-compliance screening score **61.0/100** (`47` findings: `10` errors, `28` warnings, `9` info):
  - **`GP-001` (9 errors, 23 warnings):** Most severe gaps are `/PA14` (`SWCLK`, `47%` over `45.8 mm` from recessed `J1` routing), `/PB5` (`49%` over `37.5 mm`), `Net-(R15-Pad1)` (`70%` over `32.6 mm`, static `BOOT` button), `/PA3` (`72%`), `/PA1` (`76%`), `/PB8` (`77%`), `/PA6` (`78%`), `/PA0` (`79%`), `/PB4` (`79%`). Typical 2-layer F.Cu/B.Cu crossover artifacts, but keep fast SPI (`PB3–PB5`) edge rates/slew reasonable.
  - **`DC-001` (2 warnings):** `U1` (`C1` `5.1 mm`) and `U7` (`C14` `6.3 mm` pad / `7.51 mm` center).
  - **`DC-002` (1 error):** `U6` (`CJ431`) has no MLCC within `10 mm` (intentional — see [False Positives](#false-positives--reviewer-overrides)).
  - **`BE-001` (2 warnings):** `/PB3` (`1.29 mm` from edge) and `/PB8` (`1.39 mm` from edge).
  - **`RP-001` (1 warning, 4 info):** `/PA5` has 1 layer transition without a GND stitching via within `3.0 mm`.

---

## Gerber Verification & Production Sync

- **`analyze_gerbers.py` (on [production/gerbers/](production/gerbers/)):**
  - All 9 Protel layers (`F.Cu`, `B.Cu`, `F.Mask`, `B.Mask`, `F.Paste`, `B.Paste` empty, `F.SilkS`, `B.SilkS`, `Edge.Cuts`) + `PTH.drl` + `NPTH.drl` + drill maps + `.gbrjob` (`14` files total) present and aligned (`68.93 × 53.69 mm` outer bounds).
  - **Drill count (`299` total):** `246` vias (`242×` `0.25 mm` + `4×` `0.35 mm`), `49` component holes (`43×` `1.0 mm` PTH + `4×` `0.6 mm` PTH + `2×` `0.65 mm` NPTH), `4×` `3.2 mm` NPTH mounting holes.
  - **Zip & File Parity:** [MicroPetal_Uno_R3_gerbers.zip](production/MicroPetal_Uno_R3_gerbers.zip) is byte-for-byte identical to [production/gerbers/](production/gerbers/) (`14/14` files); [production/bom.csv](production/bom.csv) is identical to [jlcpcb_bom.csv](jlcpcb_bom.csv) (`31` rows, `53` SMT parts) and matches [production/cpl.csv](production/cpl.csv) (`53/53` Top placements, `0` Bottom); [production/netlist.ipc](production/netlist.ipc) contains `U7`, `C20`, `TP1–TP4` and excludes removed `Q1`, `Q2`, `JP1`, `J3`.

---

## Quality, Manufacturing & Ordering Notes

### Assembly Complexity
Score `54/100` (single-sided Top SMT; `29` fine-pitch/small parts including `0.4 mm` QFN-48 `U1`, `0.5 mm` `J2` & `U7`, and `0402` passives).

### BOM Optimization
`31` BOM rows across `29` unique LCSC part numbers (`19` Basic, `3` Preferred Extended, `7` Extended; `7` single-use passive values — acceptable for prototype run).

### Test Coverage
`4` DNP bench test points (`TP1` `VBUS`, `TP2` `LDO_5V`, `TP3` `GND`, `TP4` `VCCA`) + `J1` SWD (`GND`, `PA14`, `PA13`, `+5V`); `A1` exposes all analog/digital/power rails.

### Component Lifecycle Status
*Lifecycle audit not performed — no distributor API network access in sandbox.*

### Ordering Notes
`2` layers, `1.6 mm` FR-4, `1 oz` Cu, **ENIG-RoHS**, green solder mask, white silkscreen, Standard DFM tier (`0` violations), tented vias (`tent_vias yes`), Top-side only PCBA (`53` parts, frameless/laser stencil recommended for `0.4 mm` QFN-48 `U1` and `0.5 mm` `U7`/`J2`), QR placeholder box is on **`B.SilkS`** (note: [JLCPCB-CHECKLIST.md](JLCPCB-CHECKLIST.md) line 34 currently says `F.SilkS`).

---

## False Positives / Reviewer Overrides

| Rule / Check | Analyzer Output | Reviewer Triage & Rationale |
|---|---|---|
| `VM-001` (Schematic, 25× error) | `5.0V / 3.3V domain crossing without level shifter` on `A1` ↔ `U1` nets | **False Positive (Raw-file verified):** Artifact of `A1` (`Arduino_UNO_R3`) carrying both `+5V` and `+3V3` supply pins; `U1` and `A1.2 (IOREF)` are both `5 V`, and signal pins are passive Uno headers, not a `3.3 V` IC. |
| `PM-002` (PCB, error) | `J1 is 0.26 mm from board edge` | **False Positive (Raw-file verified):** Intentional recessed right-angle header placement (`J1` courtyard edge at `X = 100.26 mm` so pins end flush at `Edge.Cuts = 100.0 mm` with `0 mm` overhang; `1.0 mm` PTH pads sit `10.8 mm` inside the board). |
| `GR-004` (Gerber, warning) | `F paste layer: 210 flashes vs 499 copper (42%)` | **False Positive (Raw-file verified):** `53/53` populated SMT parts have 100% `F.Paste` coverage; extra copper flashes are `246` vias, `43` THT pads, and `4` fiducials. |
| `DC-002` (EMC, error) | `No decoupling cap found near U6` | **Downgraded / Benign:** `U6` (`CJ431`) is a shunt reference behind `R20 = 4.7 Ω`; adding a local MLCC directly across `U6.K–A` degrades shunt stability (`C_L` stability boundary). |
| `UC-002`, `UC-004` (Schematic, 2× warning) | `No ESD/TVS protection on VBUS at J2` & `VBUS decoupling 0.1 µF` | **False Positive / Intentional:** `U5.5` (`SRV05-4A` `VP`) protects `VBUS` at `J2`; `C19` (`100 nF`) + `C20` (`1 µF`) behind `F1` provides `1.1 µF` ahead of `U7` while keeping total USB-side capacitance `< 10 µF`. |
| `DA-001`, `EG-001` (Cross, 4× info) | `VIN`/`LDO_5V` 1 cap for 2 ICs; `J2`/`J4` unprotected pins | **Benign:** `C13` (`10 µF`) and `C14` (`4.7 µF`) meet `LDL1117` & `TPS2116` specs; `J2` `CC1`/`CC2` and `J4` (DNP behind `D1`) are expected. |
| `GP-001` on `Net-(R15-Pad1)` (EMC, error) | `70% reference plane coverage over 32.6 mm` | **Downgraded / Benign:** Static DC `SW3` (`BOOT`) push-button net (`R15 = 100 kΩ` pull-down), not a switching or clock signal. |
| `DI-DET` (Schematic, info) | `Debug interface J1 (swd): incomplete` | **Benign:** `J1` is intentionally 4-pin (`GND`, `SWCLK`, `SWDIO`, `+5V`), omitting `NRST` (available on `SW2` / `A1.3`). |

---

## All Issues & Suggestions

| Severity | Issue | Detail |
|---|---|---|
| **WARNING** | **`U3` (`LDL1117S50R`) un-poured thermal ceiling vs. docs** | `U3` tab (`pad 2`) has no custom `F.Cu` thermal pour (`0.60 mm` track). ST `DS12022` `θJ-A = 120 °C/W` limits continuous dissipation at `Ta = 25 °C` (`T_J-OP ≤ 125 °C`) to `0.833 W` (`~417 mA @ 7 V`, `~208 mA @ 9 V`, `~119 mA @ 12 V`), lower than `650 / 350 / 200 mA` in [README.md](README.md) & [JLCPCB-CHECKLIST.md](JLCPCB-CHECKLIST.md). Calibrate during Bring-Up Block 3 (`95 °C` abort) and consider adding an `F.Cu` thermal pour on `LDO_5V` in any future spin. |
| **WARNING** | **`U7` (`TPS2116DRLR`) cap distance & `C6` DNP** | Populated input/output caps sit `7.51 mm` (`C14`), `8.06 mm` (`C20`), and `15.15 mm` (`C11`) from `U7` (`C6` at `10.10 mm` is DNP). Verify `U7` switchover droop/overshoot under load in Bring-Up Block 4; populate `C6` or move `C14`/`C20`/`C11` closer in a future layout spin. |
| **WARNING** | **Fixed-`5 V` USB `V_OH`/`Z_DRV` & permanent `5 V` `J1` SWD** | `D+`/`D-` clamp to `~3.86–3.93 V` (vs `3.6 V` USB FS max) and `R16`/`R17 = 47 Ω` yield `Z_DRV ≈ 72–82 Ω`. `J1` SWD is permanently `5 V` logic — only use `5 V`-tolerant SWD probes or `SW3` (`BOOT`) + USB-HID flashing. |
| **WARNING** | **`U2` (`TPMIC5504-3.3YM5`) `380 °C/W` thermal ceiling** | Datasheet `RθJA = 380 °C/W` (`P_D(max) = 400 mW`) caps continuous `+3V3` shield draw at `150 mA` (`Tj = 121.9 °C` @ `25 °C` ambient; `≤ 100 mA` above `40 °C`). |
| **WARNING** | **2-layer EMC `GP-001` & `RP-001` on `/PA14`, `/PB5`, `/PA5`** | `/PA14` (`47%` over `45.8 mm`), `/PB5` (`49%` over `37.5 mm`), and `/PA5` (1 layer transition without nearby GND stitching via) are 2-layer routing compromises; add a stitching via near `/PA5` and tighten `B.Cu` ground continuity if revising layout. |
| **SUGGESTION** | **`JLCPCB-CHECKLIST.md` QR placeholder layer typo** | [JLCPCB-CHECKLIST.md](JLCPCB-CHECKLIST.md) line 34 states the `5 × 5 mm` QR placeholder box is on `F.SilkS`; in commit `a08bd70` it was placed on **`B.SilkS`** (confirmed in [analysis/r3_bottom.png](../../analysis/r3_bottom.png)). Update the checklist text to match. |
| **SUGGESTION** | **Sync `datasheets/manifest.json` for `FB1` & R3 cleanup** | [datasheets/manifest.json](../../datasheets/manifest.json) still lacks a local PDF for `FB1` (`GZ1608D601TF`, `C1002`), lists `C1548` (`15 pF` DNP `C7/C8`) without `C1549` (`18 pF` `C4/C5`), and retains unused `C15127`/`C8020` entries from `81ea221`. |
| **SUGGESTION** | **Consolidate single-use passive values** | `7` single-use passive values (`analyze_schematic.py` `bom_optimization`) exist; harmless for JLCPCB Basic parts, optional cost/BOM trim for volume runs. |

---

## Positive Findings

1. **Major power architecture upgrade:** Replacing `AMS1117-5.0` + discrete P-MOSFET mux + `22 µF` tantalum with `LDL1117S50R` + `TPS2116DRLR` eliminates USB reverse-feed to `A1.8 VIN`, eliminates `VIN` cold-start back-feed into unpowered USB hosts, cuts USB hot-plug capacitance from `30.3 µF` to **`9.3 µF < 10 µF`**, and cuts `VIN` idle overhead by ~`7 mA`.
2. **Stabilized `U6` (`CJ431`) active clamp:** Moving `R18` sensing inside `R20 = 4.7 Ω` (`0603`) removes the kHz feedback pole from the `+3V3` clamp loop while maintaining `V_KA = 3.483 V` above `U2` (`3.366 V` max).
3. **`0.60 mm` power trunks & automated gating:** All high-current trunks (`VBUS`, `VBUS_FUSED`, `VIN`, `LDO_5V`, `+5V`) are `0.60 mm` wide with `0.70/0.35 mm` vias, enforced by [power_trunk_check.py](power_trunk_check.py) and [test_r3_tooling.py](test_r3_tooling.py) (`8/8` passing).
4. **Spotless verification sweep:** **0 ERC errors/warnings**, **0 DRC violations/unconnected/parity issues**, **`65/65` silkscreen `PASS`**, **`0` bottom-side SMD parts**, **`1.63 mm` USB `D+`/`D-` skew**, and **100% (`53/53`) BOM/CPL/IPC/Gerber parity**.
5. **Improved bring-up ergonomics:** Recessed left-edge `J1` (`+5.96 mm` shield clearance, dual-sided `5V!` warnings) and `TP1–TP4` (`VBUS`, `LDO_5V`, `GND`, `VCCA`) directly support [BRINGUP-TEST-PLAN.md](BRINGUP-TEST-PLAN.md).

---

## Analyzer Gaps

1. **`statistics.dnp_parts` undercount:** `analyze_schematic.py` reports `dnp_parts: 0` in `statistics` even though `10` components (`C6–C8`, `J4`, `R1`, `TP1–TP4`, `Y2`) are properly flagged `dnp: true` and `in_bom: false` in `components[]`.
2. **Generic thermal model limits:** `analyze_thermal.py` skipped `U3` (`LDL1117S50R`) because `VIN` voltage is unparsed (`null`) and assumed `RθJA = 250 °C/W` for `U2` (`TPMIC5504-3.3YM5`) instead of its datasheet `380 °C/W`.
3. **Sleep & assembly overcounts:** `analyze_schematic.py` `sleep_current_audit` included DNP `R1` (`2.20 mA`) in its total, and `assembly_complexity` classified all `69` footprints as `smd_count: 69` despite `7` THT/loop parts (`A1`, `J1`, `J4`, `TP1–TP4`).

---

## Not Performed / Review Limits

- **Automated lifecycle & temperature audit not performed:** `analyze_schematic.py --lifecycle` / `lifecycle_audit.py` skipped (no network access to distributor APIs in sandbox).
- **Automated `spice` skill batch suite not run:** Skill not installed in this repo; targeted manual `ngspice` 47 benches were run instead, with `U6` modeled behaviorally rather than from a vendor transistor-level SPICE subcircuit.
- **`FB1` (`GZ1608D601TF`, `C1002`) local datasheet missing:** Verified mechanically as a 2-pin `0603` bead; DCR/impedance curve was not cross-checked against a local PDF.
- **Physical 3D shield mechanical stack:** Verify clearance of `A1` (`8.5 mm` female headers), `J1` DuPont plug, and `SW1–SW3` under a mated Uno shield on Unit #1 per [BRINGUP-TEST-PLAN.md](BRINGUP-TEST-PLAN.md) Block 5.

---

## Final Verdict

**READY FOR PROTOTYPE FAB / PCBA.**  
Commit `f990b10` resolves every major electrical risk from `81ea221` (USB inrush, `VIN` reverse-feed, `U6` inside-loop stability, and `0.25 mm` power trunk width) with **0 ERC errors/warnings**, **0 DRC violations**, **0 schematic-parity issues**, **`65/65` clean silkscreen**, and **100% synchronized Gerbers/BOM/CPL/IPC**.

**Key first-article bring-up checks ([BRINGUP-TEST-PLAN.md](BRINGUP-TEST-PLAN.md)):**
1. Run the `U3` (`LDL1117S50R`) `5`-minute `T_case` thermal soak (`≤ 95 °C` abort) to empirically characterize the un-poured SOT-223 limits before relying on `> 200 mA @ 9 V` or `> 120 mA @ 12 V`.
2. Scope `+3V3` (`A1.4` / `C12`) with a short ground spring during sustained `5 V` USB-HID TX bursts (`puyaisp -t hid` readback) and sweep the 3-port USB host/hub matrix.
3. Verify `U7` (`TPS2116DRLR`) `VIN ↔ USB` switchover droop under load (`≤ 150 mA` on `+3V3`, `≤ 400 mA` on `+5V`) and reverse-current blocking with `100 Ω` across `TP1`/`TP3`.
4. Visually confirm `U7` (`180°` CPL), `U3` (`0°` CPL), `U6`, `U2`, `U5`, `D5`, `D1`, `D2–D4`, `U1`, and `J2` orientations in JLCPCB's 3D placement viewer before checkout.
