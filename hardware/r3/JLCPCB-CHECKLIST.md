# MicroPetal Uno Rev R3 — JLCPCB Upload Checklist

Step-by-step checklist for uploading **MicroPetal Uno Rev R3** to [JLCPCB](https://cart.jlcpcb.com/quote) for 2-layer PCB fabrication and single-sided Top SMT assembly (PCBA).

---

## 1. Pre-Upload Local Verification

- [ ] **Run local verification checks** from the repository root (`make check`) or `hardware/r3/` (`make check`) to confirm clean ERC, DRC (`--schematic-parity`), and silkscreen clearances:
  ```bash
  make check
  ```
- [ ] **Confirm production outputs are up to date** (regenerate with `make production` if any source file changed):
  - Gerbers + Excellon drills: [`production/MicroPetal_Uno_R3_gerbers.zip`](production/MicroPetal_Uno_R3_gerbers.zip) (`14` files: 9 Protel layers, PTH/NPTH drills + maps, `.gbrjob`)
  - JLCPCB BOM: [`production/bom.csv`](production/bom.csv) (`28` rows, `27` unique LCSC part numbers, `47` Top-side SMT placements)
  - JLCPCB CPL: [`production/cpl.csv`](production/cpl.csv) (`47/47` strict BOM parity, `0` Bottom-side SMT)
- [ ] **Do a final visual sanity check** against [`analysis/r3_top.png`](../../analysis/r3_top.png), [`analysis/r3_bottom.png`](../../analysis/r3_bottom.png), and [`micropetal_uno_r3.pdf`](micropetal_uno_r3.pdf).

---

## 2. Upload Gerbers & Configure PCB Settings

Go to [cart.jlcpcb.com/quote](https://cart.jlcpcb.com/quote) and upload [`production/MicroPetal_Uno_R3_gerbers.zip`](production/MicroPetal_Uno_R3_gerbers.zip).

- [ ] **Verify detected board geometry** matches [`production/gerbers/micropetal_uno_r3-job.gbrjob`](production/gerbers/micropetal_uno_r3-job.gbrjob):
  - **Layers:** `2`
  - **Dimensions:** `68.93 × 53.69 mm` (Arduino Uno R3 notched outline)
  - **PCB Thickness:** `1.6 mm`
  - **Outer Copper Weight:** `1 oz`
- [ ] **Select Surface Finish & Color** (matching `B.Fab` notes in [`micropetal_uno_r3_pcb.py`](micropetal_uno_r3_pcb.py#L2005-L2008)):
  - **Surface Finish:** `ENIG-RoHS` (recommended for flat pads on the `0.4 mm` pitch QFN-48 `U1` and `0.5 mm` pitch USB-C `J2`)
  - **PCB Color / Silkscreen:** `Green` / `White` (or your preferred mask color—check whether your color choice affects PCBA tier)
- [ ] **Confirm Via Covering:** `Tented` (`U1` Pad 49 has a 3×3 array of `0.55 mm` / `0.25 mm` tented GND thermal vias; `tent_vias yes` is already set in the PCB).
- [ ] **Set "Mark on PCB" (Order Number):** `F.SilkS` includes a **5×5 mm solid white QR/label placeholder box** at `(8.5, 13.5)–(13.5, 18.5)` mm, without a `JLCJLCJLCJLC` text marker—select **Remove Order Number** or check where JLCPCB places the order number in the Gerber viewer so it does not collide with silkscreen labels.
- [ ] **Inspect the JLCPCB Gerber Viewer** (top/bottom copper, solder mask, silkscreen, and drill alignment—especially `U1` QFN-48 solder mask dams and `J2` USB-C NPTH/PTH mounting slots).

---

## 3. Enable PCBA & Upload BOM + CPL

- [ ] **Toggle "PCB Assembly" ON:**
  - **PCBA Type:** Expect **Standard** (check if JLCPCB allows Economic—`U1` is a `0.4 mm` pitch QFN-48 and finish is `ENIG`, which typically requires Standard PCBA).
  - **Assembly Side:** **Top Side** only (`B_Paste.gbp` is empty; all `47` populated SMD parts are on `F.Cu`).
  - **PCBA Qty:** Select your order quantity (minimum `2` or `5` depending on tier).
  - **Tooling Holes:** `Added by JLCPCB` (board has `4×` `FID1`–`FID4` fiducials on `F.Cu`).
  - **Confirm Parts Placement:** Recommended **Yes** (adds a pre-assembly placement review).
- [ ] **Upload BOM:** [`production/bom.csv`](production/bom.csv)
- [ ] **Upload CPL:** [`production/cpl.csv`](production/cpl.csv)

---

## 4. Review BOM Matching, Stock & Extended Part Fees

- [ ] **Confirm all 28 BOM rows (47 placements) match with zero unmatched parts** (`SW1` and `SW2` share `C318884`, so `27` unique LCSC part numbers total).
- [ ] **Verify live stock and feeder fees for non-Basic parts:**
  - **Extended (`7` parts, ~$3 feeder fee each on Economic; ~$1.50/line on Standard):**
    - `U1` — `C7434410` (`PY32F071C1BU6TR`, QFN-48 `0.4 mm`)
    - `J2` — `C2894897` (`HC-TYPE-C-16P-01A`, USB-C 16P)
    - `U2` — `C3021093` (`TPMIC5504-3.3YM5`, SOT-23-5)
    - `U3` — `C347223` (`AMS1117-5.0`, SOT-223 `5 V` LDO; Basic alt for Economic PCBA: `C6187`)
    - `C14` — `C8020` (`TAJB226K016RNJ`, `22 µF 16 V` tantalum Case-B; budget alt: `C129568`)
    - `F1` — `C561575` (`JK-NSMD050`, `500 mA` polyfuse 1206)
    - `Y1` — `C70590` (`X322524MOB4SI`, `24 MHz` 3225 crystal)
  - **Preferred Extended (`3` parts — check whether JLCPCB currently waives/discounts the feeder fee):**
    - `D5` — `C22466350` (`BAT54C`, SOT-23)
    - `U5` — `C20615829` (`SRV05-4A`, SOT-23-6)
    - `R16, R17` — `C25118` (`47R` 0402)
  - **Basic (`17` unique LCSC parts, $0 feeder fee on Economic):** `C1`–`C5`, `C9`–`C13`, `C16`–`C19`, `D1`–`D4`, `FB1`, `R2`–`R7`, `R9`, `R12`–`R15`, `R18`–`R20`, `SW1`, `SW2`, `U6`.
- [ ] **Confirm intentional exclusions are NOT populated:**
  - Manual THT headers: `A1` (Uno headers), `J1` (`SWD`), `J3` (`Boot/Pwr`)
  - DNP footprints: `J4` (optional `VIN` barrel jack, Manual THT), `Y2`, `C7`, `C8` (optional `32.768 kHz` LSE), `R1`, `C6`
  - Copper solder jumpers (`JP1`, `JP3`–`JP6`, `JP8`) and fiducials (`FID1`–`FID4`)

---

## 5. Inspect Component Orientations in JLCPCB's 3D / 2D Placement Viewer

[`export_jlcpcb_cpl.py`](export_jlcpcb_cpl.py#L13-L30) applies EasyEDA/JLCPCB-verified per-LCSC rotation and centroid corrections (`U1`: `0°`, `D5`/`U5`: `+270°`, `U2`/`U3`/`U6`: `+180°`, `J2`: `0°` with `-1.335 mm` local Y origin shift to `Mid X = 63.9430`, `D1`/`C14`/`D2`–`D4`/`Y1`/`SW1`–`SW2`: `0°`). **Inspect every polarized or asymmetric part carefully** in JLCPCB's preview before checkout:

- [ ] **`U1` (`PY32F071`, QFN-48, `C7434410`):** Pin 1 dot aligns with the silkscreen Pin 1 dot (`0°` offset → `270°` CPL, matching EasyEDA `-TL`).
- [ ] **`J2` (`USB-C 16P`, `C2894897`):** Receptacle opening faces outward over the board edge and all 16 SMD pins + 4 shield legs align with pads (`0°` offset + `-1.335 mm` local Y centroid shift → `Mid X = 63.9430`).
- [ ] **`D1` (`1N4007` SMA, `C95872`):** Verify the diode cathode band aligns with the left-side silkscreen cathode bar (`0°` offset → `0°` CPL; pad 1 = cathode).
- [ ] **`C14` (`22 µF` tantalum Case-B, `C8020`):** Verify the polarized anode (`+`) band aligns with the right-side silkscreen `+` mark (`0°` offset → `180°` CPL; pad 1 = anode).
- [ ] **`D2` (Green 0805 LED, `C2297`) and `D3`, `D4` (Red 0805 LEDs, `C84256`):** Verify the LED cathode mark matches the PCB silkscreen cathode bar (`0°` offset verified against EasyEDA `-RD` footprints).
- [ ] **`D5` (`BAT54C` SOT-23, `C22466350`), `U2` (`MIC5504` SOT-23-5, `C3021093`), `U3` (`AMS1117-5.0` SOT-223, `C347223`), `U5` (`SRV05-4` SOT-23-6, `C20615829`), `U6` (`CJ431` SOT-23, `C3113`):** Verify Pin 1 / tab alignment against silkscreen Pin 1 dots (`+270°` applied to `-BL` parts `D5`/`U5`; `+180°` applied to `-BR` parts `U2`/`U3`/`U6`, giving `U3` `0°` CPL with tab on the left and Pin 1 dot bottom-right).
- [ ] **`Y1` (`24 MHz` 3225 crystal, `C70590`):** Verify Pin 1 dot alignment (`0°` offset; pins 1 & 3 are crystal, 2 & 4 are GND).
- [ ] **`SW1` (`BTN`) and `SW2` (`RST`, `C318884`):** Verify switch body and pad alignment match the silkscreen outline (`0°` offset).
- [ ] **If any rotation or offset is off in the viewer:** Adjust it directly in JLCPCB's placement editor *and* update `LCSC_CORRECTIONS` in [`export_jlcpcb_cpl.py`](export_jlcpcb_cpl.py) so future exports match.

---

## 6. Order, Source Manual Parts & Post-Delivery Assembly

- [ ] **Review total quote breakdown** (PCB fab + ENIG + PCBA setup + Extended feeder fees + component cost + shipping) and place the order.
- [ ] **Source manual THT parts separately** (not included in JLCPCB PCBA):
  - `A1`: Arduino Uno R3 `2.54 mm` female header set (1×10, 2×8, 1×6)
  - `J1`: 1×4 `2.54 mm` vertical pin header (`SWD`)
  - `J3`: 2×3 `2.54 mm` vertical pin header (`Boot/Pwr`)
  - *(Optional, only if using 7–12 V barrel jack power)*: `J4` (barrel jack — `D1`, `U3`, `C13`, `C14` are already SMT-populated on the board; cut `JP1` and bridge `JP6` to enable `U3` instead of USB `VBUS`).
- [ ] **Verify default jumper configuration on arrival:** `JP1` (`USB→5V`) and `JP3` (`VCC` pins 1–2 = `+5V`) are copper-bridged by default; cut `JP3` 1–2 and bridge 2–3 only if you want `3.3 V` logic.
