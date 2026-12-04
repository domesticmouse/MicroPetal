# MicroPetal Uno Rev R3 (Zero-Jumper Revision, `81ea221`) — Design Review

**Project:** MicroPetal Uno Rev R3 ([micropetal_uno_r3.kicad_sch](micropetal_uno_r3.kicad_sch), [micropetal_uno_r3.kicad_pcb](micropetal_uno_r3.kicad_pcb), [micropetal_uno_r3.kicad_pro](micropetal_uno_r3.kicad_pro)) — KiCad 10, single sheet, 2-layer 1.6 mm FR-4 PCB (`68.834 × 53.594 mm`)  
**Date:** 2026-12-05 (commit `81ea221`)  
**Analyzers Run:** `analyze_schematic.py`, `analyze_pcb.py --full --proximity --schematic`, `cross_analysis.py`, `analyze_emc.py`, `analyze_thermal.py`, `analyze_gerbers.py` (on [MicroPetal_Uno_R3_gerbers.zip](production/MicroPetal_Uno_R3_gerbers.zip)), `diff_analysis.py` (vs. prior Rev R3 run), `silk_annotator.py --inspect`, plus native `kicad-cli sch erc` and `kicad-cli pcb drc --severity-all --refill-zones --schematic-parity`.  
**Datasheets:** 22 local PDFs in [datasheets/manifest.json](../../datasheets/manifest.json) (still from Rev R2) + web-verified manufacturer specs for new R3 parts (`AO3401A`, `CJ431`, `X322524MOB4SI`, `TAJB226K016RNJ`, `GZ1608D601TF`, `CL31A106KBHNNNE`, `TPMIC5504-3.3YM5`).  
**Not Run (Disclosed):** SPICE simulation (no `ngspice`/`ltspice`/`xyce` installed) and automated distributor lifecycle/temperature audit (no network access to distributor APIs in sandbox).

---

## Overview

Commit `81ea221` simplifies Rev R3 into a **zero-jumper, fixed-5 V MCU** Arduino Uno R3 board (`67` total components: `55` Top-side SMT parts across `32` BOM lines, `2` manual THT headers `A1`/`J1`, `4` optical fiducials, `6` DNP optional parts, `0` solder jumpers, and `0` bottom-side SMD footprints). All six solder jumpers (`JP1`, `JP3–JP6`, `JP8`) and the 2×3 `J3` Boot/Power header were removed, replaced by an **automatic USB-C / `VIN` high-side P-MOSFET power mux** (`Q1`, `Q2` `AO3401A` + `U7` `CJ431` + `R21–R24`), a tactile SMT **`BOOT` push-button** (`SW3`), and a unified `+5V` MCU/IOREF rail (with `U2` `TPMIC5504-3.3YM5` + `U6` `CJ431` clamp retained for `A1.4` `3V3` and USB clamping).

---

## Previous Review Delta (vs. Earlier Rev R3 & Rev R2 [DESIGN-REVIEW.md](../../docs/DESIGN-REVIEW.md))

From `diff_analysis.py` (schematic: 67 changes, PCB: 22 changes) and raw checks against the initial Rev R3 baseline:

| Status | Count | Summary |
|---|---:|---|
| **Fixed since prior R3 review** | 4 | `SW1`/`SW2` silkscreen swap fixed (`SW1=BTN`, `SW2=RST`, plus `SW3=BOOT`); `make check` (`erc`, `drc --schematic-parity`, `silk`) now passes cleanly with **0 errors, 0 warnings, 0 parity issues**; `JP1`/`JP6` accidental backfeed hazard eliminated by auto power mux; `FD-001` bottom-side fiducial false positive eliminated (0 `B.Cu` SMD footprints). |
| **Still open (carry-over)** | 3 | `U6` (`CJ431`) `R20 = 10 Ω` loop stability + 5 V USB `V_OH` (~3.86 V) / `Z_DRV` (~77 Ω) trade-off; `0.25 mm` power trace widths on all rails; local [datasheets/](../../datasheets/manifest.json) not yet synced for new R3 parts (`AO3401A`, `CJ431`, etc.) and `U6`/`U7` still link TI `tl431.pdf`. |
| **New findings from `81ea221`** | 3 | USB hot-plug capacitance increased from `8.3 µF` to **`30.3 µF`** (because `C14` `22 µF` is now permanently on `+5V`); `U3` (`AMS1117-5.0`) reverse-feed biases `A1.8 VIN` to ~`4.0–4.3 V` during USB-only operation (no reverse protection diode); brief `Q1` startup back-feed window if `VIN` cold-starts while connected to an unpowered/shorted USB host port. |

---

## Critical Findings

> **Zero CRITICAL / board-killing errors found.** The new auto USB/`VIN` power mux (`Q1`, `Q2`, `U7`, `R21–R24`) and `SW3` (`BOOT`) are electrically sound, pinout-verified, and pass native ERC, DRC (`--schematic-parity`), silkscreen inspection, and Gerber/BOM/CPL parity with zero violations. The items below are **WARNING**-level engineering trade-offs and bench verification checks.

| Severity | Issue | Evidence Basis | Section |
|---|---|---|---|
| **WARNING** | **USB hot-plug capacitance is now `30.3 µF` (exceeds USB 2.0 `10 µF` limit):** Removing `JP6` places `C14` (`22 µF` tantalum) permanently on `+5V`, raising total capacitance behind `F1`/`Q1` from `8.3 µF` to `30.3 µF` (`C19` 0.1 + `+5V` 28.1 + `+3V3` 2.0 + `VCCA` 0.1 µF). Bounded by `C14` ESR (`≤ 2.3 Ω`) and `F1` (`R_min = 0.15 Ω`) to ~`2–4 A` peak for ~`50 µs` (unlikely to trip `F1`), but exceeds USB 2.0 inrush spec and may cause momentary `VBUS` droop on sensitive hubs. | Raw-file verified + Engineering calculation | [Power Analysis](#power-analysis) |
| **WARNING** | **`U3` (`AMS1117-5.0`) reverse-feed on USB-only & `VIN` cold-start into unpowered USB host:** (1) Under USB-only power (`+5V = 5.0 V`, `VIN` open), `AMS1117-5.0`'s internal `VO→VI` path back-feeds `A1.8 (VIN)` and `C13` (`10 µF`) to ~`4.0–4.3 V` (`VIN_SENSE ≈ 1.74 V < 2.495 V`, so `U7` will **not** false-trigger, but avoid shorting/loading `A1.8 VIN` when USB-powered since there is no external `VO→VI` bypass diode across `U3`). (2) During `VIN` cold-start (`+5V` ramping `1.3 V → 3.3 V`), `Q2` cannot turn on until `+5V > V_KA(sat) + \|V_GS(th)\| ≈ 2.8–3.3 V`, briefly turning `Q1` ON; if connected to an unpowered/loaded USB host holding `VBUS ≈ 0 V`, `U3` briefly pushes reverse current through `Q1` until `F1` breaks the stall. | Datasheet-verified (`AMS1117`, `AO3401A`) + Web-verified (`CJ431`) + Engineering analysis | [Deep Review](#deep-review-auto-usbvin-power-mux--key-ics) |
| **WARNING** | **`U6` (`CJ431`) loop stability & fixed-5 V USB `V_OH` / `Z_DRV` (carry-over):** `R20 = 10 Ω` between `U6.K` and `+3V3` with `R18` sensing `+3V3` places an `~8 kHz` pole inside the `CJ431` feedback loop (scope-check `+3V3` during 5 V USB TX bursts). Because `JP3` was removed, the MCU is permanently 5 V: `D+`/`D-` clamp to ~`3.86 V` (vs 3.6 V USB FS `V_OH(max)`) and `R16`/`R17 = 47 Ω` gives `Z_DRV ≈ 72–82 Ω` (vs 28–44 Ω); also note `J1` SWD is now permanently **5 V logic** (do not attach 3.3 V-only non-5V-tolerant debuggers directly). | Datasheet-verified (`BAT54C`, `PY32F071`) + Web-verified (`CJ431`) | [Deep Review](#deep-review-auto-usbvin-power-mux--key-ics) |
| **WARNING** | **All power rails remain `0.25 mm` wide (carry-over):** `+5V` (now `218.7 mm` total length across the board), `+3V3`, `/VIN`, and `/VBUS_FUSED` are all routed at `0.25 mm` (`~0.87 A` IPC-2221A external `1 oz` @ `ΔT = 10 °C`, ~42% margin at `500 mA` USB, tight for `>500 mA` `U3`/shield loads). | Raw-file verified + IPC-2221A calculation | [Standards Compliance](#standards-compliance-ipc-2221a--class-2) |
| **WARNING** | **`U6`/`U7` (`CJ431`) `Datasheet` links point to TI `tl431.pdf` & local `datasheets/` unsynced (carry-over):** Both `U6` and `U7` correctly use `TL432DBZ` (`1=REF, 2=K, 3=A`) matching JSCJ `CJ431` (`C3113`), but their symbol `Datasheet` property points to TI's `tl431.pdf` (whose SOT-23 `DBZ` swaps pins 1 & 2). Local [datasheets/](../../datasheets/manifest.json) is still missing PDFs for `AO3401A`, `CJ431`, `X322524MOB4SI`, `TAJB226K016RNJ`, `GZ1608D601TF`, `CL31A106KBHNNNE`. | Raw-file verified + Web-verified | [Analyzer Verification](#analyzer-verification) |

---

## Component Summary

| Component Type | Total | Populated SMT | Manual THT | Fiducial | DNP |
|---|---:|---:|---:|---:|---:|
| Resistors (`R1*`, `R2–R7`, `R9`, `R12–R24`) | 21 | 20 | 0 | 0 | 1 (`R1`) |
| Capacitors (`C1–C5`, `C6–C8*`, `C9–C14`, `C16–C19`) | 18 | 15 | 0 | 0 | 3 (`C6–C8`) |
| ICs / Modules (`U1–U3`, `U5–U7`, `A1`) | 7 | 6 | 1 (`A1`) | 0 | 0 |
| Fiducials (`FID1–FID4`) | 4 | 0 | 0 | 4 | 0 |
| Connectors (`J1`, `J2`, `J4*`) | 3 | 1 (`J2`) | 1 (`J1`) | 0 | 1 (`J4`) |
| LEDs (`D2–D4`) | 3 | 3 | 0 | 0 | 0 |
| Switches (`SW1–SW3`) | 3 | 3 | 0 | 0 | 0 |
| Diodes (`D1`, `D5`) | 2 | 2 | 0 | 0 | 0 |
| Transistors (`Q1`, `Q2` `AO3401A`) | 2 | 2 | 0 | 0 | 0 |
| Crystals (`Y1`, `Y2*`) | 2 | 1 | 0 | 0 | 1 (`Y2`) |
| Fuse (`F1`) & Ferrite Bead (`FB1`) | 2 | 2 | 0 | 0 | 0 |
| **Total non-power symbols** | **67** | **55** | **2** | **4** | **6** |

- **Schematic statistics:** 66 nets, 264 wires, 11 no-connect markers, 7 power nets (`VBUS`, `VBUS_FUSED`, `VIN`, `+5V`, `+3V3`, `VCCA`, `GND`), 1 sheet, **0 solder jumpers**.
- **Sourcing audit (neutral):** `32/34` unique parts (`94.1%`, `SS-003` info) carry explicit `MPN` properties — 100% of populated SMT parts carry MPNs; only generic manual THT headers `A1` and `J1` lack MPNs.

---

## Power Tree

```text
USB-C J2 (VBUS, 5V) ──┬── C19 (100nF 50V X7R, local VBUS bypass)
                      ├── U5.5 (SRV05-4 VP internal 300W surge clamp to GND)
                      └── F1 (JK-nSMD050, 500mA hold / 1A trip, permanent)
                            └── VBUS_FUSED ── Q1.3(D) [AO3401A P-MOSFET, body diode D→S] Q1.2(S) ──┐
                                              Q1.1(G)=USB_PWR_GATE (R24 10k to GND; Q2 pulls to +5V)│
                                                                                                    │
Barrel J4 (DNP) ── D1 (1N4007, POP) ── VIN (A1.8, C13 10µF 50V POP)                                 │
                                         ├── R21(10k)/R22(6.8k) → U7.1(CJ431 REF, trip ≥ 6.16V)     │
                                         │     └── U7.2(K) → Q2.1(G) [R23 2k to +5V] → Q2 turns Q1 OFF
                                         └── U3 (AMS1117-5.0, POP, fixed 5.0V) ─────────────────────┤
                                                                                                    ▼
                                                                                                   +5V (U1.24/48, A1.2 IOREF, A1.5, J1.4, SW3.1, pull-ups, D2/R9 2.2k, D3/R12 5.1k)
                                                                                                    │   Decoupling: C14 22µF Tant + C17 4.7µF + C11 1µF + C1,C2,C9,C10 100nF (+ C6 1µF DNP)
                                                                                                    ├── FB1 (GZ1608D601TF, 600Ω@100MHz, DCR≤0.45Ω)
                                                                                                    │     └── VCCA (U1.9, C3 100nF) [|+5V − VCCA| < 1 mV]
                                                                                                    └── U2 (TPMIC5504-3.3YM5, LDO, EN=+5V, fixed 3.3V / 300mA)
                                                                                                          └── +3V3 (A1.4, C12/C18 1µF, D4/R14 2k, R1 1.5k DNP, D5.3 clamp)
                                                                                                                ├── R18(2k)/R19(5.1k) → U6.1(CJ431 REF, Vclamp ≈ 3.48V)
                                                                                                                └── R20(10Ω) → U6.2(CJ431 K, U6.3 A=GND)
```

---

## Analyzer Verification

### Component Count & Schematic ↔ PCB Cross-Reference
- **Count:** 67 schematic = 67 PCB (**100% exact match**).
- **Footprints:** **67/67 exact match** (`0` mismatches).
- **Pin-to-pad net assignments (all 67 components verified, including new `Q1`, `Q2`, `U7`, `R21–R24`, `SW3`):** **67/67 exact functional match**.

### Pinout Verification of New / Modified Components (All Other Components Unchanged from Prior Review)

| Ref | Value / MPN | Package / Footprint | Datasheet / Evidence Source | Verification Status | Match |
|---|---|---|---|---|---|
| `Q1` | `AO3401A` | `SOT-23` | Web-verified AOS `AO3401A` (`C15127`): `1=G, 2=S, 3=D` (body diode `D→S`); **no local PDF** | **Unverified (local PDF missing; web-confirmed)** | **Match** (`1=USB_PWR_GATE, 2=+5V(S), 3=VBUS_FUSED(D)` — correctly blocks `+5V→VBUS`) |
| `Q2` | `AO3401A` | `SOT-23` | Web-verified AOS `AO3401A` (`C15127`): `1=G, 2=S, 3=D` | **Unverified (local PDF missing; web-confirmed)** | **Match** (`1=Net-(Q2-G), 2=+5V(S), 3=USB_PWR_GATE(D)`) |
| `U7` | `CJ431` | `SOT-23` | Web-verified JSCJ `CJ431` (`C3113`): `1=REF, 2=K, 3=A`; **no local PDF** (links TI `tl431.pdf`) | **Unverified (local PDF missing; web-confirmed)** | **Match for JSCJ `CJ431`** (`1=Net-(U7-REF), 2=Net-(Q2-G), 3=GND`) |
| `SW3` | `TS-1187A-B-A-B` (`BOOT`) | `SW_SPST_TL3342` | [TS-1187A-B-A-B...pdf](../../datasheets/TS-1187A-B-A-B_Tactile_Switch_SPST_160gf_1.5mm_5.1mm_x_5.1mm_Surface_Mount.pdf) p. 1 | **Verified (datasheet)** | **Match** (`1=+5V, 2=Net-(R15-Pad1)→R4/R15/PF8_BOOT0`) |
| `R21–R24` | `10k, 6k8, 2k, 10k` | `R_0402_1005Metric` | Raw Sch + PCB | **Raw-file verified** | **Match** |

### Pinout Ambiguity & Plausibility
- **`Q1`, `Q2` (`AO3401A`, SOT-23):** Standard SOT-23 MOSFET pinout (`1=G, 2=S, 3=D`) matches KiCad `Package_TO_SOT_SMD:SOT-23` pad coordinates (`1=(-0.9375,-0.95)`, `2=(-0.9375,+0.95)`, `3=(+0.9375,0)`). [export_jlcpcb_cpl.py](export_jlcpcb_cpl.py) applies `+180°` for EasyEDA `-BR` (`C15127`), yielding `0°` CPL rotation (same as `U6`/`U7`).
- **`U6`, `U7` (`CJ431`, SOT-23):** Both wire `1=REF, 2=K, 3=A` (correct for JSCJ `CJ431` `C3113`, opposite of TI `TL431DBZ`). Update `Datasheet` property away from `tl431.pdf` to avoid accidental substitution.

### Connector Pinout Tables (Updated)
- **`J1` (1×4 SWD):** `1=GND`, `2=PA14 (SWCLK)`, `3=PA13 (SWDIO)`, `4=+5V` (`B.SilkS` updated cleanly from `"VCC"` to `"5V"`).
- **`A1` (Arduino Uno R3):** Unchanged except `A1.2 (IOREF)` is now permanently `+5V` (matching standard 5 V Arduino Uno R3 shields).
- **`J3`:** Removed (replaced by `SW3` `BOOT` button).

---

## Deep Review (Auto USB/`VIN` Power Mux & Key ICs)

### 1. Auto USB / `VIN` Power Mux (`Q1`, `Q2`, `U7`, `R21–R24`, `U3`)
- **Trip Threshold (`R21 = 10 kΩ`, `R22 = 6.8 kΩ`, `U7` `CJ431` `V_ref = 2.495 V`):**
  $$V_{\text{VIN,trip}} = 2.495 \times \left(1 + \frac{10.0}{6.8}\right) = \mathbf{6.164\text{ V}}\quad(\text{6.03–6.30 V over ±1\% tolerances})$$
  This aligns cleanly with `U3` (`AMS1117-5.0`) dropout (`5.0 V + ~1.15 V = 6.15 V`), ensuring handoff occurs right as `U3` enters regulation.
- **Mode 1 — USB-C Only (`VBUS = 5.0 V`, `VIN` open):**
  - `U7` is OFF (`I_off < 1 µA` → `R23` drop `< 2 mV`) → `Q2` is OFF → `R24` pulls `Q1.G` to `GND` → `V_GS(Q1) = -5.0 V` (`R_DS(on) ≈ 55 mΩ` → `27.5 mV` drop / `13.8 mW` at `500 mA`).
  - **Check on `U3` back-feed:** `AMS1117-5.0` back-feeds `VIN` (`C13` + `A1.8`) to ~`4.0–4.3 V`, giving `VIN_SENSE ≈ 1.74 V < 2.495 V` (even at `5.0 V`, `2.02 V < 2.495 V`), so **`U7` cannot false-trip or oscillate**. Still, `A1.8 (VIN)` will read ~`4.0–4.3 V` on USB; do not short `A1.8` to `GND` while USB-powered (no external reverse protection diode across `U3`).
- **Mode 2 — `VIN = 7–12 V` Only (No USB):**
  - `VIN_SENSE = 2.83–4.86 V` (`I_REF < 1 mA`, safe vs `10 mA` max) → `U7` turns ON, clamping `VIN_DET_K` to `V_KA(sat) ≈ 1.8–2.0 V` (`I_K = (5.0 - 2.0)/2k = 1.5 mA > 1.0 mA I_K(min)`).
  - `V_GS(Q2) ≈ 2.0 − 5.0 = -3.0 V` (well beyond `AO3401A` `V_GS(th) = -0.5 to -1.3 V`) → `Q2` turns HARD ON, pulling `Q1.G` to `+5V` (`0.5 mA` into `R24`).
  - `V_GS(Q1) = 0 V` → `Q1` is HARD OFF, and `Q1`'s body diode (`D=VBUS_FUSED → S=+5V`) blocks reverse current.
- **Mode 3 — Both USB (`4.75–5.25 V`) & `VIN` (`7–12 V`) Connected:**
  - `Q1` is HARD OFF (`V_GS = 0 V`). Even at `VBUS = 5.25 V` and `U3 = 4.90 V`, `V_D - V_S = 0.35 V < 0.7 V` (body diode stays OFF); at `U3 = 5.10 V` and `VBUS = 4.75 V`, body diode is reverse-biased by `0.35 V` (**zero back-feed into USB `VBUS`**).
- **Mode 4 — `VIN` Cold-Start with Unpowered/Shorted USB Host (`VBUS = 0 V`):**
  - While `U3` ramps `+5V` through `1.3 V..3.3 V`, `Q2` is not yet hard ON (`+5V - V_KA(sat) < 1.3 V`), so `Q1` briefly conducts backward from `+5V` into `VBUS`. Under a heavy unpowered USB host load holding `+5V < 3.0 V`, `F1` (`500 mA` polyfuse) trips to break the stall and lets `+5V` finish ramping so `Q2` shuts `Q1` off. (Same classic startup window as standard Arduino Uno R3; harmless with open USB or powered USB hosts.)
- **Ratings Check:** `AO3401A` `V_GS` stays within `[-5 V, 0 V]` (`Q1`) and `[-3 V, 0 V]` (`Q2`) vs `±12 V` abs max; `V_DS ≤ 5.25 V` vs `-30 V` max; `I_D ≤ 500 mA` vs `-4.0 A` max — generous margins.

### 2. `SW3` (`BOOT` Push-Button)
- **PASS:** `SW3.1` (`+5V`) → `SW3.2` (`Net-(R15-Pad1)`) → `R15` (`100 kΩ` pull-down) + `R4` (`5.1 kΩ`) → `U1.44` (`PF8-BOOT0`). Released: `0 V` (normal RUN); pressed: `+5V` (`50 µA` through `R15`, `> 0.7 × 5 V = 3.5 V` `V_IH`). Clean single-handed `Hold BOOT + tap RST` ROM bootloader entry.

### 3. `U6` (`CJ431` Clamp), `U1`, `U2`, `U5`, `Y1`, `FB1`
- Unchanged electrically from the prior R3 review; carry-over warnings on `U6`/`R20` loop stability (`~8 kHz` pole inside loop) and 5 V USB `V_OH` (~`3.86 V`) / `Z_DRV` (~`72–82 Ω`) still apply. `C1`, `C2`, `C17` (`U1` decoupling) now sit directly on `+5V` (along with `C14` `22 µF` tantalum and `C11`/`C9`/`C10`), giving strong `+5V` bulk decoupling.

---

## Power Analysis

- **Power Budget:** Typical active USB idle draw is ~`11–15 mA` (`U1` 8.4–12.7 mA + `D3` 0.59 mA + `D4` 0.65 mA + `R18/R19` 0.46 mA + `U2` Iq ~0.04 mA). On `VIN = 9 V`, add `U3` Iq (~5 mA) + `R21/R22` (`0.54 mA`) + `U7`/`R23` (`1.5 mA`) + `Q2`/`R24` (`0.5 mA`) ≈ `+7.5 mA` (~`20–23 mA` total).
- **Inrush Current (WARNING):** Total USB hot-plug capacitance is now **`30.3 µF`** (`C19` 0.1 + `C14` 22 + `C17` 4.7 + `C11` 1 + `C1/C2/C9/C10` 0.4 + `C12/C18` 2.0 + `C3` 0.1 µF), up from `8.3 µF` because `C14` is permanently on `+5V`. Exceeds USB 2.0's `10 µF` inrush spec; `C14`'s `1–2.3 Ω` ESR + `F1` (`0.15 Ω`) naturally limit peak surge to ~`2–4 A`, so it will work on standard ports/chargers but is worth knowing if plugging into strict/low-capacitance USB hubs.
- **Voltage Derating:** All populated capacitors maintain `≥ 3×` rating margin (`C13` 50 V on 7–12 V; `C14` 16 V tantalum on 5 V = `3.2×`; `C17` 16 V on 5 V = `3.2×`; all other ceramic caps 50 V).

---

## Standards Compliance (IPC-2221A / Class 2)

- **Conductor Spacing:** Max `12 V` (`VIN`), actual min spacing `0.18 mm` (≥0.10 mm IPC-2221A Table 6-1) — **PASS**.
- **Current Capacity (WARNING — carry-over):** `+5V` (`218.7 mm`), `+3V3` (`98.2 mm`), `/VIN` (`72.5 mm`), and `/VBUS_FUSED` (`3.45 mm`) all use `0.25 mm` traces (`~0.87 A` IPC-2221A external `1 oz` @ `ΔT = 10 °C`, `~20 mΩ/cm`). Workable for `≤ 500 mA` USB (~42% margin), but widening main `VBUS` → `F1` → `Q1` → `+5V` and `VIN` → `U3` → `+5V` trunks to `0.5–0.8 mm` is recommended if running higher-current shields.
- **Annular Ring & Via-in-Pad:** All 264 vias are `0.55/0.25 mm` (`0.15 mm` annular ring, exceeds `0.125 mm` fab & `0.05 mm` IPC Class 2). `U1` Pad 49 retains its 3×3 grid of 9 tented GND thermal vias (`TV-001` pass).

---

## Design Analysis (Native ERC & DRC)

- **Native `kicad-cli sch erc`:** **0 errors, 0 warnings** (`2` expected embedded custom-library notices for `MCU_Puya_PY32` and `MicroPetal`) — **PASS**.
- **Native `kicad-cli pcb drc --severity-all --refill-zones --schematic-parity`:** **0 violations, 0 unconnected items, 0 schematic parity issues** — **PASS**.
- **Silkscreen (`silk_annotator.py --inspect`):** **63/63** non-fiducial footprints labeled, `0` overlaps, `0` keepout/pad hits, `0` out-of-bounds, `0` QR hits, `0` tether drift, `0` split pairs — **`RESULT: PASS`**. Verified `SW1 = "BTN"`, `SW2 = "RST"`, `SW3 = "BOOT"`, `Q1/Q2 = "3401"`, `U6/U7 = "CJ431"`, and `J1` `B.SilkS` pin 4 updated to `"5V"`.

---

## PCB Layout, Thermal, EMC & Gerber / Production Sync

- **Board Overview:** `68.834 × 53.594 mm`, 2 layers, `1.6 mm` FR-4, `1 oz` Cu, **ENIG**, 67 footprints (`66` front, `1` back — **only `A1` THT**, zero bottom SMD!), 813 track segments, 264 vias (`0.55/0.25 mm`), 0 unrouted nets, Standard DFM tier (`0` violations).
- **USB Differential Pair (`D+`/`D-`):** `D-` = `36.25 mm`, `D+` = `39.68 mm`, **delta = `3.43 mm`**, 0 vias, all `F.Cu` — well within USB 2.0 FS `±25 mm`.
- **Thermal (`analyze_thermal.py`):** Score **100/100**, `0` findings (`U2` `Tj = 33.5 °C`). Manual checks: `Q1` dissipates `14 mW` @ `500 mA` (cool); `U6` `~49 mW`; `U7` `~3 mW`; keep `U2` `+3V3` shield loads `≤ 150 mA` and `U3` `VIN` to `7–9 V` for `> 100 mA` loads.
- **EMC (`analyze_emc.py`):** Pre-compliance screening score **61.0/100** (35 findings, down from 40). Remaining `GP-001` errors (`/PB2` 72%, `/I2C1_SCL` 76%, `/PB12` 77%, `/USB_PWR_GATE` 82%) and `BE-001` warnings (`/PB3` 0.99 mm, `/PB7` 1.39 mm) are typical 2-layer GPIO/DC routing artifacts; `/PA14` (`SWCLK`) reference coverage improved out of `GP-001` error range.
- **Gerbers & Production Sync (`analyze_gerbers.py` on [MicroPetal_Uno_R3_gerbers.zip](production/MicroPetal_Uno_R3_gerbers.zip)):**
  - All 9 Protel layers + `PTH.drl` + `NPTH.drl` + `.gbrjob` present and aligned (`B.Paste` empty; `313` drills = `264` vias + `45` component holes + `4` mounting holes).
  - **[production/bom.csv](production/bom.csv) (`32` rows, `55` parts) ↔ [production/cpl.csv](production/cpl.csv) (`55` Top placements):** **55/55 exact parity**, `0` bottom SMT, `0` BOM parts missing `F.Paste`.
  - **[production/netlist.ipc](production/netlist.ipc):** Confirmed all new refs (`Q1`, `Q2`, `U7`, `R21–R24`, `SW3`) present and all removed refs (`JP1`, `JP3–JP6`, `JP8`, `J3`) gone.

---

## False Positives / Reviewer Overrides

| Rule / Check | Analyzer Output | Reviewer Triage & Rationale |
|---|---|---|
| `VM-001` (Schematic, 25× error) | `5.0V / 3.3V domain crossing without level shifter` on `A1` ↔ `U1` nets (`PA0–PA7`, `PB0–PB15`, `RST`, `I2C1/2`) | **False Positive (Raw-file verified):** Artifact of `A1` (`Arduino_UNO_R3` header) carrying both `+5V` and `+3V3` supply pins; `U1` and `A1.2 (IOREF)` are both 5 V, and the pins are passive Arduino headers, not a 3.3 V IC. |
| `RS-001` (Schematic, warning) | `VBUS_FUSED has no declared source` | **False Positive:** `VBUS_FUSED` is sourced from `VBUS` through `F1` (`Polyfuse`) and passes through `Q1` (`AO3401A`) to `+5V`. |
| `GR-004` (Gerber, warning) | `F paste layer: 211 flashes vs 514 copper (41%)` | **False Positive (Raw-file verified):** `55/55` populated BOM SMT parts have 100% `F.Paste` coverage; extra copper flashes are `264` vias, `39` THT pads, and `4` fiducials. |
| `DC-002` (EMC, 2× error) | `No decoupling cap found near U6 / U7` | **Downgraded / Benign:** `U6` and `U7` are `CJ431` shunt references, not CMOS logic ICs; adding a local MLCC directly to `U6.K` would worsen shunt stability. |
| `GP-001` on `/USB_PWR_GATE` (EMC, error) | `82% reference plane coverage over 54.6 mm` | **Downgraded / Benign:** `/USB_PWR_GATE` is a static DC MOSFET gate control net (`R24 = 10 kΩ`), not a switching/high-speed signal. |
| `UC-002`, `UC-004`, `XT-001`, `PM-002`, `EG-001` | Same as prior R3 review | **False Positive / Benign** (`U5.5` protects `VBUS`, `PA11/PA12` is USB diff pair, `J2`/`J4`/`A1` are edge-mount). |

---

## Positive Findings

1. **Major usability & safety upgrade:** Eliminating all 6 solder jumpers (`JP1`, `JP3–JP6`, `JP8`) and the unkeyed `J3` header removes manual cut/bridge error modes (including the `JP1`+`JP6` USB back-feed hazard) while adding single-button `SW3` (`BOOT`) ROM flashing.
2. **Textbook `6.16 V` auto-mux trip point:** `R21/R22` (`10 kΩ / 6.8 kΩ`) + `U7` (`CJ431`) trips right at `AMS1117-5.0`'s dropout knee (`~6.15 V`), with `Q1` (`AO3401A`) oriented correctly (`S = +5V`, `D = VBUS_FUSED`) to block `+5V → VBUS` back-feed even when USB and `VIN` are plugged in simultaneously.
3. **Spotless verification sweep:** **0 ERC errors/warnings**, **0 DRC violations/unconnected/parity issues**, **`63/63` silkscreen `PASS`**, **0 bottom-side SMD parts** (only `A1` THT on `B.Cu`), and **55/55 BOM/CPL/IPC/Gerber parity**.
4. **Zero extra Extended feeder fees:** All 8 new SMT components (`Q1`, `Q2`, `U7`, `R21–R24`, `SW3`) reuse **Basic** parts already in the library (`C15127`, `C3113`, `C25744`, `C25917`, `C4109`, `C318884`).

---

## Not Performed / Review Limits

- **SPICE simulation not performed:** No SPICE simulator installed (`U6` shunt clamp stability, `Q1`/`Q2`/`U7` hot-swap transition, and `C14` hot-plug inrush were evaluated analytically).
- **Automated lifecycle & temperature audit not performed:** No distributor API network access in sandbox.
- **Local `datasheets/` still Rev R2:** New R3 parts (`AO3401A`, `CJ431`, `X322524MOB4SI`, `TAJB226K016RNJ`, `GZ1608D601TF`, `CL31A106KBHNNNE`) were cross-checked via web specs rather than archived local PDFs.
- **3D shield clearance not checked:** Verify clearance of `SW1–SW3`, `C14`, and `J1` under stacked Uno shields visually in KiCad 3D viewer.

---

## Final Verdict

**READY FOR PROTOTYPE FAB / PCBA.**  
The zero-jumper cleanup (`81ea221`) is a genuine engineering upgrade: **0 ERC errors/warnings**, **0 DRC violations**, **0 schematic-parity issues**, **`63/63` clean silkscreen**, and **100% synchronized Gerbers/BOM/CPL/IPC**.

**Bring-up checks to perform on the first assembled board:**
1. Scope `+3V3` during sustained 5 V USB TX bursts to verify `U6` (`CJ431`) + `R20` (`10 Ω`) stays free of kHz oscillation.
2. Test USB hot-plugging (confirm `30.3 µF` total capacitance causes no hub port brownout) and simultaneous USB + `7–12 V` `VIN` switching (verify zero back-feed onto `VBUS`, and remember `A1.8 VIN` floats to ~`4.2 V` on USB-only power).
3. Remember `J1` SWD is now fixed **5 V logic** — use a 5 V-tolerant SWD probe or `SW3` (`BOOT`) + USB-HID flashing.
4. Visually confirm `Q1`, `Q2`, `U6`, `U7`, `U2`, `U3`, `U5`, `D5`, `D1`, `C14`, `D2–D4`, `U1`, and `J2` orientations in the assembler's 3D viewer before checkout.
