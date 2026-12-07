# MicroPetal Uno Rev R3 — JLCPCB Upload Checklist

Step-by-step checklist for uploading **MicroPetal Uno Rev R3** to [JLCPCB](https://cart.jlcpcb.com/quote) for 2-layer PCB fabrication and single-sided Top SMT assembly (PCBA).

---

## 1. Pre-Upload Local Verification

- [ ] **Run local verification checks** from the repository root (`make check && make test`) to confirm clean ERC, DRC (`--schematic-parity`), silkscreen clearances, and all `17` tooling/layout regression tests (`test_r3_tooling.py` — including power trunks, `U3` thermal pour keepout, THT pad thermal reliefs, and perimeter GND stitching vias):
  ```bash
  make check && make test
  ```
- [ ] **Confirm production outputs are up to date** (regenerate with `make production` if any source file changed):
  - Gerbers + Excellon drills: [`production/MicroPetal_Uno_R3_gerbers.zip`](../production/MicroPetal_Uno_R3_gerbers.zip) (`14` files: 9 Protel layers, PTH/NPTH drills + maps, `.gbrjob`)
  - JLCPCB BOM: [`production/bom.csv`](../production/bom.csv) (`30` rows, `28` unique LCSC part numbers, `55` Top-side SMT placements across `70` total footprints)
  - JLCPCB CPL: [`production/cpl.csv`](../production/cpl.csv) (`55/55` strict BOM parity, `0` Bottom-side SMT)
- [ ] **Do a final visual sanity check** against [`docs/images/top-populated.png`](images/top-populated.png), [`docs/images/top-unpopulated.png`](images/top-unpopulated.png), [`docs/images/bottom.png`](images/bottom.png), and [`micropetal_uno_r3.pdf`](../micropetal_uno_r3.pdf).

---

## 2. Upload Gerbers & Configure PCB Settings

Go to [cart.jlcpcb.com/quote](https://cart.jlcpcb.com/quote) and upload [`production/MicroPetal_Uno_R3_gerbers.zip`](../production/MicroPetal_Uno_R3_gerbers.zip).

- [ ] **Verify detected board geometry** matches [`production/gerbers/micropetal_uno_r3-job.gbrjob`](../production/gerbers/micropetal_uno_r3-job.gbrjob):
  - **Layers:** `2`
  - **Dimensions:** `68.93 × 53.69 mm` (Arduino Uno R3 notched outline)
  - **PCB Thickness:** `1.6 mm`
  - **Outer Copper Weight:** `1 oz`
- [ ] **Select Surface Finish & Color** (matching `B.Fab` notes in [`micropetal_uno_r3_pcb.py`](../micropetal_uno_r3_pcb.py#L3385-L3392)):
  - **Surface Finish:** `ENIG-RoHS` (recommended for flat pads on the `0.4 mm` pitch QFN-48 `U1` and `0.5 mm` pitch USB-C `J2`)
  - **PCB Color / Silkscreen:** `Green` / `White` (or your preferred mask color—check whether your color choice affects PCBA tier)
- [ ] **Confirm Via Covering:** `Tented` (`262` total through vias / `163` GND vias, including `U1` Pad 49's `3×3` array of `0.55 mm` / `0.25 mm` tented thermal vias and targeted perimeter GND stitching vias; `(tenting (front yes) (back yes))` is already set in the PCB).
- [ ] **Set "Mark on PCB" (Order Number):** `B.SilkS` includes a **5×5 mm solid white QR/label placeholder box** at `(45.0, 4.0)–(50.0, 9.0)` mm, without a `JLCJLCJLCJLC` text marker—select **Remove Order Number** or check where JLCPCB places the order number in the Gerber viewer so it does not collide with silkscreen labels.
- [ ] **Inspect the JLCPCB Gerber Viewer** (top/bottom copper, solder mask, silkscreen, and drill alignment—especially `U1` QFN-48 solder mask dams, `J2` USB-C NPTH/PTH mounting slots, the `U3` `154.04 mm²` `F.Cu` `LDO_5V` thermal pour free of intruding traces/vias, and clean thermal reliefs on THT pads `A1`, `J1`, `TP1`–`TP4`, `J4`).

---

## 3. Enable PCBA & Upload BOM + CPL

- [ ] **Toggle "PCB Assembly" ON:**
  - **PCBA Type:** Expect **Standard** (check if JLCPCB allows Economic—`U1` is a `0.4 mm` pitch QFN-48 and finish is `ENIG`, which typically requires Standard PCBA).
  - **Assembly Side:** **Top Side** only (`B_Paste.gbp` is empty; all `55` populated SMD parts are on `F.Cu`).
  - **PCBA Qty:** Select your order quantity (minimum `2` or `5` depending on tier).
  - **Tooling Holes:** `Added by JLCPCB` (board has `4×` `FID1`–`FID4` fiducials on `F.Cu`).
  - **Confirm Parts Placement:** Recommended **Yes** (adds a pre-assembly placement review).
- [ ] **Upload BOM:** [`production/bom.csv`](../production/bom.csv)
- [ ] **Upload CPL:** [`production/cpl.csv`](../production/cpl.csv)

---

## 4. Review BOM Matching, Stock & Extended Part Fees

- [ ] **Confirm all 30 BOM rows (55 placements) match with zero unmatched parts** (`28` unique LCSC part numbers total).
- [ ] **Verify live stock and feeder fees for non-Basic parts** *(part tiers and LCSC stock verified `2026-12-07`; re-check JLCPCB assembly stock at checkout)*:
  - **Extended (`7` parts, ~$3 feeder fee each on Economic; ~$1.50/line on Standard):**
    - `F1` — `C561575` (`JK-NSMD050`, `500 mA` polyfuse 1206; LCSC stock `1,700` — tightest stock of the Extended parts, confirm JLCPCB assembly stock at checkout)
    - `U1` — `C7434410` (`PY32F071C1BU6TR`, QFN-48 `0.4 mm`; LCSC stock `3,990`)
    - `U2` — `C3021093` (`TPMIC5504-3.3YM5`, SOT-23-5; LCSC stock `4,480`)
    - `U3` — `C970558` (`LDL1117S50R`, SOT-223-3 `5 V` `1.2 A` LDO; LCSC stock `10,660`)
    - `J2` — `C2894897` (`HC-TYPE-C-16P-01A`, USB-C 16P; LCSC stock `29,135`)
    - `U7` — `C3235557` (`TPS2116DRLR`, SOT-583-8 `VIN`-priority seamless power mux; LCSC stock `46,152`)
    - `Y1` — `C70590` (`X322524MOB4SI`, `24 MHz` 3225 crystal; LCSC stock `234,785`)
  - **Preferred Extended (`3` parts — check whether JLCPCB currently waives/discounts the feeder fee):**
    - `D5` — `C22466350` (`BAT54C`, SOT-23)
    - `U5` — `C20615829` (`SRV05-4A`, SOT-23-6)
    - `R16, R17` — `C25118` (`47R` 0402)
  - **Basic (`18` unique LCSC parts, $0 feeder fee on Economic):** `C1`–`C5`, `C9`–`C14` (`C14` is non-polarized `4.7 µF` `0603` ceramic `C19666`), `C16`–`C22` (`C28323` `"C11, C12, C18, C20, C22"` `1 µF` `0805` ceramic; `C21` is `100 nF` `0402` `C307331`), `D1`–`D4`, `FB1` (`C1002` `GZ1608D601TF` — confirmed JLCPCB Basic in `jlcsearch` but absent from LCSC's public retail detail endpoint, so verify JLCPCB's separate assembly stock during BOM matching), `R2`–`R7` (`R7` is `100 kΩ` `0402` `C25741`), `R9`, `R12`–`R15`, `R18`–`R23` (`R20` is `4.7 Ω` `0603` `C23164`, marked `4R7` on `F.SilkS`), `SW1`–`SW3`, `U6`.
- [ ] **Confirm intentional exclusions are NOT populated:**
  - Manual THT headers: `A1` (Uno headers), `J1` (`SWD`)
  - DNP footprints (`9` total): `TP1`–`TP4` (`VBUS`, `LDO_5V`, `GND`, `VCCA` `1.0 mm` PTH validation test points, `RH-5001` / `C5199801`), `J4` (optional `VIN` barrel jack, Manual THT), `Y2`, `C7`, `C8` (optional `32.768 kHz` LSE), `R1` (`C6` deleted; `C22` populated on `LDO_5V` = `5.7 µF`, `25.0 µF` total populated power-rail decoupling across 14 caps plus `0.2 µF` switch debounce `C16`/`C21`, `9.3 µF < 10.0 µF` USB-side capacitance)
  - Fiducials (`FID1`–`FID4`)

---

## 5. Inspect Component Orientations in JLCPCB's 3D / 2D Placement Viewer

[`export_jlcpcb_cpl.py`](../export_jlcpcb_cpl.py#L16-L36) applies EasyEDA/JLCPCB-verified per-LCSC rotation and centroid corrections (`U1`: `0°`, `D5`/`U5`/`U7`: `+270°`, `U2`/`U3`/`U6`: `+180°`, `J2`: `0°` with `-1.335 mm` local Y origin shift to `Mid X = 63.9430`, `D1`/`D2`–`D4`/`Y1`/`SW1`–`SW3`: `0°`). **Inspect every polarized or asymmetric part carefully** in JLCPCB's preview before checkout:

- [ ] **`U1` (`PY32F071`, QFN-48, `C7434410`):** Pin 1 dot aligns with the silkscreen Pin 1 dot (`0°` offset → `270°` CPL, matching EasyEDA `-TL`).
- [ ] **`J2` (`USB-C 16P`, `C2894897`):** Receptacle opening faces outward over the board edge and all 16 SMD pins + 4 shield legs align with pads (`0°` offset + `-1.335 mm` local Y centroid shift → `Mid X = 63.9430`).
- [ ] **`D1` (`1N4007` SMA, `C95872`):** Verify the diode cathode band aligns with the left-side silkscreen cathode bar (`0°` offset → `0°` CPL; pad 1 = cathode).
- [ ] **`D2` (Green 0805 LED, `C2297`) and `D3`, `D4` (Red 0805 LEDs, `C84256`):** Verify the LED cathode mark matches the PCB silkscreen cathode bar (`0°` offset verified against EasyEDA `-RD` footprints).
- [ ] **`D5` (`BAT54C` SOT-23, `C22466350`), `U2` (`MIC5504` SOT-23-5, `C3021093`), `U3` (`LDL1117S50R` SOT-223, `C970558`), `U5` (`SRV05-4` SOT-23-6, `C20615829`), `U6` (`CJ431` SOT-23, `C3113`), `U7` (`TPS2116DRLR` SOT-583-8, `C3235557`):** Verify Pin 1 / tab alignment against silkscreen Pin 1 dots (`+270°` applied to `-BL` parts `D5`/`U5`/`U7`; `+180°` applied to `-BR` parts `U2`/`U3`/`U6`, giving `U3`/`U6` `0°` CPL and `U7` `180°` CPL with Pin 1 dot matching silkscreen). Note `C14` (`4.7 µF` `0603` ceramic `C19666`) is non-polarized.
- [ ] **`Y1` (`24 MHz` 3225 crystal, `C70590`):** Verify Pin 1 dot alignment (`0°` offset; pins 1 & 3 are crystal, 2 & 4 are GND).
- [ ] **`SW1` (`BTN`), `SW2` (`RST`), `SW3` (`BOOT`, `C318884`):** Verify switch body and pad alignment match the silkscreen outline (`0°` offset).
- [ ] **If any rotation or offset is off in the viewer:** Adjust it directly in JLCPCB's placement editor *and* update `LCSC_CORRECTIONS` in [`export_jlcpcb_cpl.py`](../export_jlcpcb_cpl.py) so future exports match.

---

## 6. Order, Source Manual Parts & Post-Delivery Assembly

- [ ] **Review total quote breakdown** (PCB fab + ENIG + PCBA setup + Extended feeder fees + component cost + shipping) and place the order.
- [ ] **Source manual THT parts separately** (not included in JLCPCB PCBA — see [`THT-PARTS-TODO.md`](THT-PARTS-TODO.md)):
  - `A1`: Arduino Uno R3 `2.54 mm` female header set (1×10, 2×8, 1×6)
  - `J1`: 1×4 `2.54 mm` right-angle (horizontal) male pin header (`SWD`, recessed left edge, `+5.96 mm` clearance under Uno shield mating plane, `5 V` logic)
  - *(Optional, Unit #1 bench validation only)*: `TP1`–`TP4` (`RH-5001` / `C5199801` `1.0 mm` PTH test loops or single `2.54 mm` pin pegs — leave unpopulated on Units #2–#N for `0 mm` height under Uno shields)
  - *(Optional, only if using 7–12 V barrel jack power)*: `J4` (barrel jack — `D1`, `U3` `LDL1117S50R`, `C13`, `C14`, `C22`, and `U7` `TPS2116DRLR` auto priority mux are already SMT-populated and active when `7–12 V` `VIN` is supplied; keep `VIN` load within the conservative SOT-223 `25 °C` thermal limits with the `154.04 mm²` filled `F.Cu` `LDO_5V` thermal pour (`95.6%` of `161.10 mm²` outline, `≥ 120 mm²` gate, zero intruding traces/vias, intact `B.Cu` GND underneath): **`~500 mA` @ `7 V`, `~250 mA` @ `9 V`, `~145 mA` @ `12 V`**, calibrated in Bring-Up Block 3.2 at `≤ 85 °C` pass / `> 95 °C` abort).
- [ ] **No jumpers to configure on arrival:** Board operates automatically at `5 V` logic (`IOREF=+5V`, `3V3` active on `A1.4` for shields up to `≤ 150 mA @ 25 °C` / `≤ 100 mA @ 40 °C`), with seamless `TPS2116DRLR` `VIN`-priority switching (`5.7 µF` on `LDO_5V`, `9.3 µF < 10.0 µF` USB-side capacitance, `25.0 µF` total populated power-rail decoupling) and `SW3` (`BOOT`) for USB-HID ROM bootloader entry.
- [ ] **Execute first-article bench bring-up:** Follow [`BRINGUP-TEST-PLAN.md`](BRINGUP-TEST-PLAN.md) — run the **Unit #1 Bare-SMT Gate *before* hand-soldering `A1` and `J1`**, then solder `A1`/`J1` and complete the post-THT 5-block electrical & mechanical verification (and run the batch smoke subset on Units #2–#N).
