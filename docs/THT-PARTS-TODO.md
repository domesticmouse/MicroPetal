# MicroPetal Uno Rev R3 — Manual THT Parts & Sourcing Todo List (5 Boards)

Through-hole (THT) bill of materials, confirmed LCSC availability and pricing for **5 boards**, Tayda Electronics alternatives, and an end-to-end sourcing and assembly checklist for [MicroPetal Uno Rev R3](../README.md).

**Pricing & Stock Snapshot:** Verified `2026-12-07` (USD, excluding shipping). Re-check live stock before checkout.

> [!NOTE]
> **`J2` (`USB2.0_16P`, `HC-TYPE-C-16P-01A`, LCSC `C2894897`) is excluded from this list.** Although its 4 shield legs are through-hole, `J2` is already populated by JLCPCB Top-side PCBA (`55` Top SMT placements across `30` BOM rows / `28` unique LCSC parts out of `70` total footprints and `9` DNP footprints [`TP1`–`TP4`, `J4`, `Y2`, `C7`, `C8`, `R1`; `C6` deleted, `C22` added on `LDO_5V` = `5.7 µF`, `25.0 µF` total populated power-rail decoupling, `9.3 µF < 10.0 µF` USB-side capacitance]; see [`production/bom.csv`](../production/bom.csv) / [`production/cpl.csv`](../production/cpl.csv)). Do **not** order `J2` separately.

---

## 1. THT Parts Inventory (5 Boards)

### Required Manual THT (All 5 Boards)

| Ref | Function | Mechanical / Footprint Spec | Qty / Board | Qty (5 Boards) | Notes |
| :--- | :--- | :--- | :---: | :---: | :--- |
| **`A1`** (pins 23–32) | Uno R3 Digital High / I2C1 header | `1×10`, `2.54 mm` pitch, vertical female header, `8.5 mm` insulator height, `1.0 mm` drill (`Module:Arduino_UNO_R3_WithMountingHoles`) | 1 | **5** | Match `8.5 mm` body height across all 4 `A1` strips |
| **`A1`** (pins 1–8 & 15–22) | Uno R3 Power + Digital Low headers | `1×8`, `2.54 mm` pitch, vertical female header, `8.5 mm` insulator height, `1.0 mm` drill | 2 | **10** | 2 strips per board (1× Power, 1× D0–D7) |
| **`A1`** (pins 9–14) | Uno R3 Analog A0–A5 header | `1×6`, `2.54 mm` pitch, vertical female header, `8.5 mm` insulator height, `1.0 mm` drill | 1 | **5** | Match `8.5 mm` body height |
| **`J1`** | SWD debug header (**5 V logic**) | `1×4`, `2.54 mm` pitch, right-angle (horizontal) male pin header, `1.0 mm` drill (`PinHeader_1x04_P2.54mm_Horizontal`) | 1 | **5** | Mounted recessed at `x = 10.800 mm`, pins pointing `-X` (`0 mm` overhang, `+5.96 mm` clearance under `8.50 mm` Uno shield plane) |

### Optional / DNP Manual THT

| Ref | Function | Mechanical / Footprint Spec | Qty / Board | Qty (5 Boards) | Notes |
| :--- | :--- | :--- | :---: | :---: | :--- |
| **`TP1`–`TP4`** | Bench test points (`VBUS`, `LDO_5V`, `GND`, `VCCA`) | `1.0 mm` PTH loop (`TestPoint_Loop_D2.50mm_Drill1.0mm`, DNP) | 4 *(Unit #1 only)* | **4** *(or 20 for all 5)* | Per [`BRINGUP-TEST-PLAN.md`](BRINGUP-TEST-PLAN.md), populate **Unit #1 only** (`RH-5001` loops or single `2.54 mm` pin pegs); leave unpopulated on Units #2–#5 for `0 mm` shield clearance |
| **`J4`** | `Barrel 7-12V` | Horizontal THT DC barrel jack (`BarrelJack_Horizontal`, DNP; DC-005 `2.0 mm` center pin / `5.5 mm` barrel, `1.0 × 3.0 mm` oval slots at `0`, `-6.0 mm`, and `(-3.0, +4.7 mm)`) | 0–1 | **0–5** | Only needed if powering via barrel plug (`A1.8` `VIN` and SMT `D1`/`U3`/`C13`/`C14`/`C22`/`U7` are already populated; `U3` has a `154.04 mm²` filled `F.Cu` `LDO_5V` thermal pour, `≥ 120 mm²` gate, zero intruding traces/vias, and conservative `25 °C` limits of `~500 mA @ 7 V`, `~250 mA @ 9 V`, `~145 mA @ 12 V`) |

---

## 2. Confirmed LCSC Availability & Pricing (5 Boards)

### Required THT at LCSC

Primary selection uses the matched **XFCN `PM254V-11-xx-H85`** `8.5 mm` female header family for uniform `A1` shield seating height, plus **HCTL `PZ254-1-04-W-8.5`** for `J1` (verified `2026-12-07`).

| Ref | LCSC # | MPN / Manufacturer | Stock | MOQ | Order Qty | Unit Price | Subtotal | High-Stock Alternative |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **`A1` (1×10)** | **`C46595975`** | `PM254V-11-10-H85` (XFCN) | 335 | 5 | 5 | `$0.1347` | `$0.67` (`$0.6735`) | `C2897373` — HCTL `PM254-1-10-Z-8.5` (stock `11,610`, MOQ `5`, `$0.1774`, 5 pcs = `$0.89`) |
| **`A1` (1×8)** | **`C46595973`** | `PM254V-11-08-H85` (XFCN) | 8,460 | 5 | 10 | `$0.1047` | `$1.05` (`$1.0470`) | `C27438` — BOOMELE `2.54-1*8P` (stock `62,485`, MOQ `5`, `$0.1223`, 10 pcs = `$1.22`) |
| **`A1` (1×6)** | **`C2832269`** | `PM254V-11-06-H85` (XFCN) | 40,580 | 5 | 5 | `$0.0765` | `$0.38` (`$0.3825`) | `C40877` — BOOMELE `2.54-1*6P` (stock `91,300`, MOQ `5`, `$0.0929`, 5 pcs = `$0.46`) |
| **`J1` (1×4 R/A)** | **`C2894946`** | `PZ254-1-04-W-8.5` (HCTL) | **110** *(low)* | 10 | 10 *(5 + 5 spares)* | `$0.0497` | `$0.50` (`$0.4970`) | Cut from Tayda `A-8309` 40-pin strip if `C2894946` sells out |
| **Subtotal** | | **Required THT (LCSC)** | | | | | **`$2.60`** (`$2.6000`) | **`$2.81`** (`$2.8135`) if swapping `1×10` to `C2897373` (before shipping) |

### Optional / DNP THT at LCSC

| Ref | LCSC # | MPN / Manufacturer | Stock | MOQ | Order Qty | Unit Price | Subtotal | Notes |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **`TP1`–`TP4`** | **`C5199801`** | `RH-5001` (ronghe) | 203,985 | 5 | 5 *(Unit #1: 4 + 1 spare)* | `$0.0808` | `$0.40` (`$0.4040`) | For all 5 boards (20 pcs): `20 × $0.0808 = $1.62` (`$1.6160`) |
| **`J4`** | **`C720557`** | `DC-005-A200` (XUNPU, `30 V / 3 A`) | 110,850 | 5 | 5 | `$0.1431` | `$0.72` (`$0.7155`) | Alt: `C130239` (Korean Hroparts `DC-005-20A`, stock `23,775`, `$0.1543`, rated `500 mA` — prefer `C720557` `3 A` since `U3` conservative `25 °C` limits with the `154.04 mm²` filled `F.Cu` `LDO_5V` thermal pour are `~500 mA @ 7 V`, `~250 mA @ 9 V`, `~145 mA @ 12 V`, calibrated in Bring-Up Block 3.2 at `≤ 85 °C` pass / `> 95 °C` abort). `C381116` (XKB `DC-005-5A-2.0`) is back in stock (`19,775` pcs, `$0.2290`), though `C720557` remains cheaper and higher-stock. |
| **Subtotal** | | **Optional THT (LCSC)** | | | | | **`$1.12`** (`$1.1195`) | Unit #1 TPs + 5× `J4` (before shipping) |

- **Combined LCSC Total (Required + Optional with Unit #1 TPs):** **`$3.72`** (`$3.7195`) before shipping (or **`$4.93`** (`$4.9315`) if ordering `20` pcs of `C5199801` for all 5 boards).

---

## 3. Tayda Electronics Alternative / Hybrid Options

Tayda helps in three places:
1. **No MOQ-10 or low-stock risk on `J1`** — LCSC `C2894946` only has `110` pcs in stock (MOQ `10`). A single Tayda `A-8309` 40-pin right-angle strip cuts cleanly into up to 10× `1×4` headers (`5` needed + `5` spares).
2. **Single-piece ordering** on `A1` female headers and `J4` barrel jacks if you already have an active Tayda cart.
3. **Important caveats:** Tayda enforces a **`$5.00` minimum order** and does **not** stock wire-loop test points (`RH-5001`). For `TP1`–`TP4` on Unit #1, either keep `C5199801` in your LCSC order (`$0.40` for 5 pcs) or snap 4 single pins from Tayda `A-197` (`2.54 mm` header pegs, explicitly supported in [`BRINGUP-TEST-PLAN.md`](BRINGUP-TEST-PLAN.md)).

| Ref | Tayda SKU | Description | Order Qty | Unit Price | Subtotal | Notes |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| **`A1` (1×10)** | **`A-1306`** | 10 Pin 2.54 mm Single Row Female Pin Header | 5 | `$0.09` | `$0.45` | In stock (~3.9M) |
| **`A1` (1×8)** | **`A-1305`** | 8 Pin 2.54 mm Single Row Female Pin Header | 10 | `$0.08` | `$0.80` | 2 per board |
| **`A1` (1×6)** | **`A-1389`** | 6 Pin 2.54 mm Single Row Female Pin Header | 5 | `$0.07` | `$0.35` | 1 per board |
| **`J1` (1×4 R/A)** | **`A-8309`** | 40 Pin 2.54 mm Right Angle Pin Header Gold Plated (`PH417G`) | 1 strip | `$0.80` | `$0.80` | Cut into 1×4 sections (yields up to 10 headers) |
| **`J4` *(optional)*** | **`A-4118`** | DC Power Jack 2.1 mm Barrel-Type PCB Mount | 5 | `$0.16` | `$0.80` | Standard DC-005 PCB footprint |
| **`TP1`–`TP4` *(optional)*** | **`A-197`** | 40 Pin 2.54 mm Single Row Pin Header Strip (male pegs) | 1 strip | `$0.15` | `$0.15` | Alternative to LCSC `C5199801` wire loops on Unit #1 |
| **Subtotals** | | **Tayda (before shipping)** | | | **`$2.40`** req / **`$3.35`** all | Pad cart to **`$5.00` minimum** (or combine with another order) |

---

## 4. Actionable Todo List

### Phase A — Decide Sourcing & Options
- [ ] Choose supplier strategy:
  - **LCSC-only** (`$2.60` required / `$3.72` with Unit #1 TPs + 5× `J4`) — easiest if bundling with JLCPCB/LCSC order.
  - **Tayda-only** (`$2.40` required / `$3.35` with `A-4118` + `A-197`, pad to `$5.00` minimum) — avoids `C2894946` low stock.
  - **Hybrid** (Tayda headers/`J4` + LCSC `C5199801` `RH-5001` wire loops, or LCSC `A1`/`TP`/`J4` + Tayda `A-8309` for `J1` if `C2894946` runs out).
- [ ] Decide whether to populate optional `J4` barrel jacks (`0` if powering only via USB-C or `A1.8` `VIN`; `5` if bench/wall-wart barrel power is needed).
- [ ] Decide test-point option for **Unit #1 only**: `RH-5001` wire loops (`C5199801`) vs. single `2.54 mm` male header pegs (`A-197`), keeping Units #2–#5 unpopulated (`0 mm` height).
- [ ] Decide spare buffer (e.g., `+1` extra set of `A1` headers if hand-soldering rework is a concern).

### Phase B — Order Checklist
- **If ordering from LCSC:**
  - [ ] Add `5×` `C46595975` (`PM254V-11-10-H85`, 1×10 female `8.5 mm`) — or swap to `C2897373` if stock drops.
  - [ ] Add `10×` `C46595973` (`PM254V-11-08-H85`, 1×8 female `8.5 mm`).
  - [ ] Add `5×` `C2832269` (`PM254V-11-06-H85`, 1×6 female `8.5 mm`).
  - [ ] Check live stock on `C2894946` (`PZ254-1-04-W-8.5`, 1×4 right-angle male, stock `110` at check time); add `10×` (MOQ 10) or source `A-8309` from Tayda.
  - [ ] *(Optional, Unit #1)* Add `5×` `C5199801` (`RH-5001` black test loops) — or `20×` if equipping all 5 boards.
  - [ ] *(Optional, `J4`)* Add `5×` `C720557` (`DC-005-A200`, `3 A` rated).
- **If ordering from Tayda:**
  - [ ] Add `5×` `A-1306` (1×10 female header), `10×` `A-1305` (1×8 female header), `5×` `A-1389` (1×6 female header).
  - [ ] Verify `A-1306` / `A-1305` / `A-1389` insulator height (`~8.5 mm`) matches across all three SKUs before checkout.
  - [ ] Add `1×` `A-8309` (40-pin right-angle male strip; check pin length fits comfortably in `1.6 mm` PCB + `J1` clearance).
  - [ ] *(Optional, `J4`)* Add `5×` `A-4118` (`2.1 mm` PCB barrel jack).
  - [ ] *(Optional, Unit #1 TPs)* Add `1×` `A-197` (40-pin straight male strip for `2.54 mm` test pegs) if not using LCSC `C5199801`.
  - [ ] Confirm cart total meets Tayda's **`$5.00` minimum order** (top up with spare headers, jumper wires, or unrelated project parts if needed).

### Phase C — Receiving & Pre-Solder Gate
- [ ] Count and inspect received THT parts against the quantities above (`5×` 1×10, `10×` 1×8, `5×` 1×6, `5×` 1×4 R/A, plus optional `TP1`–`TP4` / `J4`).
- [ ] If using Tayda `A-8309` (or `A-197`), cut cleanly into `5×` `1×4` segments (and `4×` single pegs if applicable) and trim any rough plastic burrs.
- [ ] Dry-fit `J1` in its recessed left-edge footprint (`0 mm` overhang past `Edge.Cuts`, pins facing `-X`) and verify `A1` headers seat squarely in `1.0 mm` drills (plus `J4` oval slots if populating `J4`).
- [ ] **Complete the Unit #1 Bare-SMT Gate in [`BRINGUP-TEST-PLAN.md`](BRINGUP-TEST-PLAN.md) *before* soldering any THT parts** (also ensure JLCPCB PCBA order followed [`JLCPCB-CHECKLIST.md`](JLCPCB-CHECKLIST.md)).

### Phase D — Hand-Soldering & Post-THT Verification
- [ ] Note: all Rev R3 THT pads (`A1`, `J1`, `TP1`–`TP4`, `J4`) use clean thermal reliefs with zero direct zone connections or track bridges across relief gaps, so `GND` and `LDO_5V` pins hand-solder cleanly without excessive iron heat.
- [ ] Seat `A1` headers (`1×10`, `2×` `1×8`, `1×6`) using an Arduino Uno R3 shield (or sacrificial pin alignment jig) so all four strips sit perpendicular and coplanar before soldering remaining pins.
- [ ] Solder `J1` (`1×4` right-angle male header) with pins pointing **`-X` toward the recessed left board edge**; verify `0 mm` overhang and clean clearance under a mated Uno shield.
- [ ] Solder `TP1`–`TP4` (`RH-5001` or single `2.54 mm` pegs) on **Unit #1 only**; leave `TP1`–`TP4` unpopulated on Units #2–#5.
- [ ] *(Optional)* Solder `J4` barrel jack only on boards requiring direct `7–12 V` barrel input.
- [ ] Clean flux residue around `A1`, `J1`, and adjacent SMD components and visually inspect for bridges or cold joints.
- [ ] Execute **Stage 2: Post-THT Blocks 1–5** on Unit #1 and the **Units #2–#5 Batch Smoke Checklist** in [`BRINGUP-TEST-PLAN.md`](BRINGUP-TEST-PLAN.md) (remembering `J1` SWD is permanently **`5 V` logic**).
