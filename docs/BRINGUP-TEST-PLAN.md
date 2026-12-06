# MicroPetal Uno Rev R3 — First-Article Bench Bring-Up Test Plan

Standalone, printable bench bring-up and verification checklist for **MicroPetal Uno Rev R3** (`PY32F071C1BU6` QFN-48, zero-jumper fixed-`5 V` architecture).

| Field | Value |
| :--- | :--- |
| **Board / Unit S/N** | `______________________________` |
| **Stage** | `[ ]` Unit #1 Bare-SMT Gate &nbsp;&nbsp; `[ ]` Unit #1 Post-THT Full (Blocks 1–5) &nbsp;&nbsp; `[ ]` Batch Smoke (Unit #`___`) |
| **Operator / Date** | `________________________` / `____-__-__` |
| **Ambient Temp** | `________ °C` (nominal `25 °C`) |
| **Overall Result** | `[ ] PASS` &nbsp;&nbsp; `[ ] FAIL (see notes)` |

---

## Architecture Under Test & Safety Warnings

Rev R3 removes all solder jumpers (`JP1`, `JP3`–`JP6`, `JP8`) and the `2×3` `J3` header:
- **Fixed `5 V` MCU & `IOREF` (`U1`, `A1.2`):** `PY32F071C1BU6` (`U1`) runs at `+5V`, with `VCCA` filtered via `FB1` (`GZ1608D601TF`, `600 Ω @ 100 MHz`, `0.45 Ω` max DCR) + `C3` (`100 nF`, `|+5V − VCCA| ≤ 2.25 mV`, `< 1 mV` typ).
- **Active `+3V3` clamp (`U6`, `R18`–`R20`, `U2`, `D5`):** `U2` (`TPMIC5504-3.3YM5`, `RθJA = 380 °C/W`, `P_D(max) = 400 mW`) powers `A1.4` (`3V3`, continuous shield draw ceiling **`≤ 150 mA @ 25 °C` / `≤ 100 mA @ 40 °C`**) and `D5` (`BAT54C`), while `U6` (`CJ431`) + `R18`/`R19` on `CLAMP_K` + `R20 = 4.7 Ω` (within the `4.7–5.1 Ω` design window) clamps `+3V3` at `~3.48 V` nom (`3.44–3.53 V`) to absorb `5 V` USB `D+`/`D-` TX clamp current.
- **Automatic `VIN`-priority power mux (`U3`, `U7`, `R21`–`R23`):** `U3` (`LDL1117S50R`, with `137.77 mm²` filled `F.Cu` `LDO_5V` thermal pour, `≥ 120 mm²` gate) regulates `7–12 V` `VIN` to `LDO_5V` (`5.0 V`, stabilized by `C14` `4.7 µF` + `C22` `1 µF` beside `U7.3` = **`5.7 µF`**), and `U7` (`TPS2116DRLR`) selects `LDO_5V` over `VBUS_FUSED` (`4.13 V` rise / `4.03 V` fall) with true reverse-current blocking (`9.3 µF < 10.0 µF` total USB-side capacitance, `1.1 µF` ahead of `U7`, `21.1 µF` total populated decoupling; `C6` deleted; `70` footprints / `55` Top SMT / `30` BOM rows / `28` unique LCSC / `9` DNP).
- **`0.60 mm` power trunks & recessed `J1`:** `VBUS`, `VBUS_FUSED`, `VIN_RAW`, `VIN`, `LDO_5V`, and `+5V` trunks are routed at `0.60 mm` (`0.70/0.35 mm` vias); `J1` (`SWD`) is a recessed left-edge `1×4` `2.54 mm` right-angle male header; `SW3` (`BOOT`) + `SW2` (`RST`) enter the USB-HID ROM bootloader.

> **WARNING — `J1` SWD IS PERMANENTLY `5 V` LOGIC:** **Never** connect a `3.3 V`-only, non-`5 V`-tolerant SWD debugger to `J1` (`1: GND`, `2: SWCLK/PA14`, `3: SWDIO/PA13`, `4: +5V`).
>
> **WARNING — DIRECT `A1.8 (VIN)` FEED BYPASSES `D1`:** Applying PSU voltage directly to `A1.8 (VIN)` bypasses `D1` (`1N4007`, `~0.8 V` forward drop). Observe polarity and **never exceed `12.0 V`** on `A1.8 (VIN)`.
>
> **WARNING — `U3` THERMAL ABORT LIMIT:** During Block 3 continuous `5`-minute `U3` (`LDL1117S50R`) thermal soaks, **abort the soak immediately if `T_case > 95 °C`**.

---

## Execution Sequence & Multi-Unit Scope

### Unit #1 — Two-Stage Sequence (Pre-THT vs. Post-THT)

Do **not** hand-solder `A1` or `J1` until the bare-SMT gate passes, so PCBA defects are caught before rework becomes difficult.

- **Stage 1: Bare-SMT Gate (BEFORE soldering `A1`, `J1`, and any optional `TP1`–`TP4` loops)**
  - [ ] **Visual inspection:** Check solder joints, tombstoning, and Pin 1 / polarity orientation on `U1` (`0.4 mm` QFN-48), `J2` (`0.5 mm` USB-C), `U2`, `U3`, `U5`, `U6`, `U7`, `D1`, `D5`, `D2`–`D4`, `Y1`, and `SW1`–`SW3`; confirm zero solder bridges on `U1` and `J2`.
  - [ ] **Unpowered continuity (SMD pads & DNP `TP1`–`TP4` ENIG pads):** Measure resistance to `GND` across `TP1` (`VBUS`), `C20` (`VBUS_FUSED`), `C13` (`VIN`), `TP2` (`LDO_5V`), `C11` (`+5V`), `C12` (`+3V3`), and `TP4` (`VCCA`) — all must read **`> 1 kΩ`**.
  - [ ] **First USB-C power-on (via inline USB current detector dongle):** Connect to Apple Silicon Mac USB-C port. Confirm `D3` (`+5V` red) and `D4` (`+3V3` red) illuminate, idle `I_VBUS` is **`11–18 mA`**, `+5V` (`C11`) is **`4.85–5.15 V`**, `+3V3` (`C12`) is **`3.23–3.37 V`**, and **`|+5V − VCCA| ≤ 10 mV`** (probe `C11` vs. `TP4` `VCCA` referenced to `TP3` `GND`).
  - [ ] **ROM bootloader probe:** Hold `SW3` (`BOOT`), tap `SW2` (`RST`), release `SW3`, and confirm USB-HID enumeration (`ffff:0448`) + chip info read via `puyaisp -t hid`.
- **Stage 2: Full 5-Block Characterization (AFTER soldering `A1` and `J1`, plus optional `TP1`–`TP4` loops on Unit #1)**
  - [ ] Hand-solder `A1` (`1×10`, `2×8`, `1×6` Uno R3 `2.54 mm` female headers) and `J1` (`1×4` `2.54 mm` **right-angle / horizontal** male header, pins pointing `-X` toward the recessed left board edge). On **Unit #1 only**, you may also hand-solder `RH-5001` (`C5199801`) wire-loop test points (or single `2.54 mm` header pins) into DNP pads `TP1` (`VBUS`), `TP2` (`LDO_5V`), `TP3` (`GND`), and `TP4` (`VCCA`) for hands-free probe clips; leave `TP1`–`TP4` unpopulated (`0 mm` height) on Units #2–#N for full Uno shield clearance.
  - [ ] Clean flux residue around `A1` and `J1` and re-check adjacent SMD parts visually.
  - [ ] Execute **Blocks 1–5** in full (including the Unit #1 Block 5 mechanical Uno shield + `1×4` DuPont plug clearance check), using soldered headers for solid PSU, DMM, scope, and DC-load connections.

### Units #2–#N — Batch Smoke Subset

For additional boards in the same PCBA batch (after soldering `A1`/`J1` or pre-THT as desired), run the condensed smoke table in [Units #2–#N Batch Smoke Checklist](#4-units-2n-batch-smoke-checklist) instead of repeating full thermal soaks and hub sweeps.

---

## 1. Required Bench Equipment & Instrumentation

- [ ] **Oscilloscope:** `≥ 100 MHz`, `≥ 2-channel` DSO with `10×` probes and **short ground springs** (do **not** use long alligator ground leads for `+3V3` clamp stability or `D+`/`D-` signaling).
- [ ] **DC Power Supply:** `0–12 V` current-limited bench PSU (capable of `≥ 600 mA` for sweeps and `50 mA` current limit for smoke check).
- [ ] **Digital Multimeter (DMM):** True-RMS DMM for unpowered resistance/continuity, DC rail accuracy, isolation leakage, and differential IR drop.
- [ ] **Inline USB Power Meter:** **USB current detector dongle** showing inline `VBUS` voltage and `I_VBUS` current.
- [ ] **Loads & Dummy Load:**
  - Electronic DC load (or discrete power resistors) for `A1.5 (+5V)` (`120 mA`–`500 mA`) and `A1.4 (+3V3)` (`≤ 150 mA` at `25 °C` / `≤ 100 mA` at `40 °C`).
  - Passive **`100 Ω` (`≥ 0.5 W`) `VBUS–GND` dummy load** (clipped across `TP1` (`VBUS`) and `TP3` (`GND`) / `C19`, or fitted on a USB-C breakout cable, with `J2` unplugged) for `VIN` cold-start reverse-current blocking (RCB) testing.
- [ ] **Thermal Sensor:** IR thermometer, thermal camera, or surface thermocouple for `U3`, `U7`, and `U2` package `T_case` monitoring (`≤ 85 °C` pass / `> 95 °C` abort).
- [ ] **Flashing Host:** macOS host with `puyaisp -t hid` installed in `software/tools/.venv` (via [software/tools/install.py](../software/tools/install.py), as used by [software/scripts/hw-test.sh](../software/scripts/hw-test.sh) and [software/scripts/hw_isp.py](../software/scripts/hw_isp.py)). *No active `5 V`-tolerant SWD debugger is required; `J1` is checked via DMM/scope `5 V` safety checks only.*
- [ ] **Mechanical Fit Gear (Unit #1 Block 5):** Standard Arduino Uno R3 shield (for `8.50 mm` `A1` header seating check) and a `1×4` `2.54 mm` female DuPont cable/plug.

---

## 2. USB Host/Hub Matrix & Sustained TX Burst Stimulus

### 3-Port USB Host/Hub Matrix (Run All Ports with Inline USB Current Detector)

- [ ] **Port A1 — Direct Apple Silicon Mac USB-C (Orientation 1):** Verifies baseline enumeration, `CC1`/`CC2` `5.1 kΩ` pull-downs (`R2`/`R3`), and `D+`/`D-` (`A6`/`A7`) routing.
- [ ] **Port A2 — Direct Apple Silicon Mac USB-C (Orientation 2, plug flipped 180°):** Verifies `J2` reversible `CC` and `B6`/`B7` `D+`/`D-` routing.
- [ ] **Port B — Bus-powered (unpowered) USB-C hub:** Stress-tests hot-plug inrush (`9.3 µF` total USB capacitance, `1.1 µF` ahead of `U7` soft-start: `C19` `100 nF` + `C20` `1 µF`) against a tighter downstream port power budget.
- [ ] **Port C — Self-powered USB hub (or secondary USB-A-to-C host port):** Tests a second USB PHY against fixed-`5 V` clamped `V_OH` (`~3.93 V`) / `R16`/`R17 = 47 Ω` (`Z_DRV ≈ 72–82 Ω`), and provides higher `VBUS` (`~5.1–5.25 V`) for Block 4 `VIN` priority switchover verification.

### Sustained `5 V` USB TX Burst Stimulus (No Custom Bring-Up Firmware Needed)

1. **Enter Puya factory USB-HID ROM bootloader (`VID:PID = ffff:0448`):** Hold **`SW3` (`BOOT`)**, tap **`SW2` (`RST`)**, then release `SW3` (or hold `SW3` while plugging USB-C).
2. **Wait / verify HID device & run full `128 KiB` dual readback (`software/scripts/hw_isp.py`):**
   ```sh
   cd software
   tools/.venv/bin/python scripts/hw_isp.py wait --timeout 15
   mkdir -p build/r3-bringup
   # Use a unique output directory per matrix port (backup refuses to overwrite existing files)
   tools/.venv/bin/python scripts/hw_isp.py backup build/r3-bringup/port-a1
   ```
   *(Each `backup` executes two consecutive full `128 KiB` USB-HID flash readbacks, producing sustained `5 V` `D+`/`D-` TX bursts from `U1` into `D5`/`U6`.)*
3. **Compile & upload `Blink` ([software/examples/Blink/Blink.ino](../software/examples/Blink/Blink.ino)) write/verify:**
   - Flash and readback-verify the `1 Hz` `Blink` binary directly via `tools/.venv/bin/puyaisp -t hid -f <Blink.ino.bin>` (leaving `1 Hz` `Blink` resident in flash for Blocks 4.3 and 5.3; do not run `scripts/hw-test.sh` here because it restores a pre-test/Firestarter image at completion).
   - Tap `SW2` (`RST`) after upload to confirm `Blink` boots and toggles `D2` (green `D13` LED, active-low, `1 Hz`).

---

## 3. Five Electrical & Mechanical Test Blocks

### Block 1 — Unpowered Continuity & First Power-On Smoke Check

**Probe points (referenced to `GND` at `TP3`, `A1.6`/`A1.7`, or `J1.1`):** `VBUS` (`TP1` / `C19`), `VBUS_FUSED` (`C20`), `VIN` (`A1.8`), `LDO_5V` (`TP2` / `U3.2` tab), `+5V` (`A1.5`), `+3V3` (`A1.4`), `VCCA` (`TP4` / `C3`).

- [ ] **1.1 Unpowered continuity:** With USB and PSU disconnected, verify all 7 rails measure **`> 1 kΩ`** to `GND`.
- [ ] **1.2 Current-limited `VIN` smoke check:** With USB unplugged, set bench PSU to **`7.0 V`**, **`I_limit = 50 mA`**, and apply to `A1.8 (VIN)`. Confirm `D3` (`+5V`) and `D4` (`+3V3`) light without current-limiting, `I_VIN` is **`11–18 mA`**, `+5V` is **`4.85–5.15 V`**, `+3V3` is **`3.23–3.37 V`**, and `|+5V − VCCA| ≤ 10 mV`.
- [ ] **1.3 USB-C smoke check:** Disconnect PSU, wait for rails to discharge, and plug USB-C via inline current detector. Confirm `D3`/`D4` lit, idle `I_VBUS` **`11–18 mA`**, `+3V3` **`3.23–3.37 V`**, and `|+5V − VCCA| ≤ 10 mV`.

| Gate | Expected / Limit | Measured | Pass / Fail |
| :--- | :--- | :--- | :--- |
| Unpowered `R_to_GND` (7 rails) | `> 1 kΩ` on all rails | min: `_______` (`______`) | `[ ] P  [ ] F` |
| `D3` (`+5V`) & `D4` (`+3V3`) LEDs | Both lit cleanly | `D3: ___  D4: ___` | `[ ] P  [ ] F` |
| Idle current (`VIN = 7.0 V` / USB) | `11–18 mA` | `_____ mA` / `_____ mA` | `[ ] P  [ ] F` |
| `+5V` at `A1.5` (on `VIN = 7.0 V`) | `4.85–5.15 V` | `_____ V` | `[ ] P  [ ] F` |
| `+3V3` at `A1.4` (`VIN` / USB) | `3.23–3.37 V` | `_____ V` / `_____ V` | `[ ] P  [ ] F` |
| `\|+5V (A1.5) − VCCA (TP4)\|` | `≤ 10 mV` (`< 1 mV` typ) | `_____ mV` | `[ ] P  [ ] F` |

---

### Block 2 — `U6` (`CJ431` + `R18` on `CLAMP_K` + `R20 = 4.7 Ω`) Clamp Stability & Fixed-5 V USB Signaling

**Probe points:** `+3V3` at `A1.4` (or `C12`/`C18`) with `10×` probe + **short ground spring**; `D+`/`D-` at `R17`/`R16` USB-side pads. *(Probe `CLAMP_K` at `U6.2` only if `+3V3` shows oscillation or overshoot.)*

- [ ] **2.1 `+3V3` clamp stability under TX bursts:** Run `SW3` + `SW2` → `puyaisp -t hid` full `128 KiB` readback + `Blink` write/verify while triggering scope on `+3V3`. Verify zero kHz oscillation (`< 50 mV_pp` noise floor outside TX steps) and peak **`+3V3 ≤ 3.60 V`** (`~3.53–3.57 V` expected).
- [ ] **2.2 `D+`/`D-` fixed-5 V signaling:** Capture `D+`/`D-` waveforms at `R17`/`R16` USB-side pads during enumeration and TX bursts; verify `V_OH ≤ 4.10 V` peak (`~3.93 V` expected) with clean monotonic edges.
- [ ] **2.3 Full 3-port matrix + `5×` hot-plug stress:** Run `128 KiB` readback + `Blink` write/verify on all 3 matrix ports (both Mac USB-C orientations), plus **`5` hot-plugs per port** watching `VBUS` (`TP1`) and `+5V` (`A1.5`) startup. Verify **`0` enumeration failures/retries**, **`VBUS ≥ 4.50 V`**, monotonic **`~1.3–1.7 ms`** `+5V` soft-start, and `F1` never trips.

| Gate | Expected / Limit | Measured | Pass / Fail |
| :--- | :--- | :--- | :--- |
| `+3V3` idle noise floor | `< 50 mV_pp`, zero kHz oscillation | `_____ mV_pp` | `[ ] P  [ ] F` |
| `+3V3` peak during USB TX bursts | `≤ 3.60 V` (`~3.53–3.57 V` typ) | `_____ V` | `[ ] P  [ ] F` |
| `D+` / `D-` peak `V_OH` (USB side) | `≤ 4.10 V` (`~3.93 V` typ), clean edges | `_____ V` | `[ ] P  [ ] F` |
| Port A1 (Mac USB-C Orient. 1) | `128 KiB` + `Blink` OK; `5/5` hot-plugs | `___/5`, `VBUS ___ V` | `[ ] P  [ ] F` |
| Port A2 (Mac USB-C Orient. 2) | `128 KiB` + `Blink` OK; `5/5` hot-plugs | `___/5`, `VBUS ___ V` | `[ ] P  [ ] F` |
| Port B (Bus-powered USB-C hub) | `128 KiB` + `Blink` OK; `5/5` hot-plugs, `+5V` `~1.3–1.7 ms` | `___/5`, `t_ss ___ ms` | `[ ] P  [ ] F` |
| Port C (Self-powered hub / USB-A→C) | `128 KiB` + `Blink` OK; `5/5` hot-plugs, `VBUS ≥ 4.50 V` | `___/5`, `VBUS ___ V` | `[ ] P  [ ] F` |

---

### Block 3 — `U3` (`LDL1117S50R`) `LDO_5V` Regulation & Thermal Envelope (USB Unplugged)

*Note: Feeding `A1.8 (VIN)` directly bypasses `D1` (`1N4007`, `~0.8 V` drop). With the `137.77 mm²` filled `F.Cu` `LDO_5V` thermal pour (`≥ 120 mm²` gate), tightened SOT-223 continuous `25 °C` `VIN` design limits are **`~500 mA @ 7 V`**, **`~250 mA @ 9 V`**, and **`~145 mA @ 12 V`** (empirically calibrated via `T_case` below). `U2` (`TPMIC5504-3.3YM5`, `RθJA = 380 °C/W`) continuous `+3V3` shield draw ceiling is **`≤ 150 mA @ 25 °C` (`≤ 100 mA @ 40 °C`)**.*

**Probe points:** `LDO_5V` (`TP2` / `U3.2` tab), `+5V` (`A1.5`), `+3V3` (`A1.4`), thermal sensor on `U3`, `U7`, and `U2`.

- [ ] **3.1 Short regulation sweeps (`< 10 s` per load step, USB unplugged):**
  - `A1.8 VIN = 7.0 V`, load on `A1.5 (+5V)`: `0 mA` / `250 mA` / `500 mA`.
  - `A1.8 VIN = 9.0 V`, load on `A1.5 (+5V)`: `0 mA` / `250 mA`.
  - `A1.8 VIN = 12.0 V`, load on `A1.5 (+5V)`: `0 mA` / `150 mA`.
  - `A1.8 VIN = 7.0 V`, load step on `A1.4 (+3V3)`: `0 → 150 mA` (`≤ 150 mA @ 25 °C` / `≤ 100 mA @ 40 °C` continuous ceiling).
- [ ] **3.2 Continuous 5-minute thermal soak & `T_case` calibration (USB unplugged, PSU on `A1.8 VIN`, DC load on `A1.5`):**
  - **Abort immediately if `T_case > 95 °C` on any part.**
  - Run `5 min` at **`7.0 V @ 350 mA`** (`0.70 W` in `U3`), allow board to cool, then **`9.0 V @ 200 mA`** (`0.80 W`), cool, then **`12.0 V @ 120 mA`** (`0.84 W`). At minute `5` of each soak, verify `U3`/`U7`/`U2` **`T_case ≤ 85 °C`** (calibrate `U3` actual `F.Cu` pour headroom against `≤ 85 °C` pass / `> 95 °C` abort), `LDO_5V` **`4.90–5.10 V`** (`< 50 mV_pp` ripple, zero oscillation), and `+3V3` **`3.23–3.37 V`**.

| Gate / Step | Expected / Limit | Measured (`LDO_5V` / `+3V3` / `T_case`) | Pass / Fail |
| :--- | :--- | :--- | :--- |
| `VIN = 7.0 V` @ `0 / 250 / 500 mA` (`< 10 s`) | `LDO_5V` `4.90–5.10 V`, `< 50 mV_pp`, `+3V3` `3.23–3.37 V` | `____ / ____ / ____ V`, `___ mV_pp`, `3V3: ___ V` | `[ ] P  [ ] F` |
| `VIN = 9.0 V` @ `0 / 250 mA` (`< 10 s`) | `LDO_5V` `4.90–5.10 V`, `< 50 mV_pp`, `+3V3` `3.23–3.37 V` | `____ / ____ V`, `___ mV_pp`, `3V3: ___ V` | `[ ] P  [ ] F` |
| `VIN = 12.0 V` @ `0 / 150 mA` (`< 10 s`) | `LDO_5V` `4.90–5.10 V`, `< 50 mV_pp`, `+3V3` `3.23–3.37 V` | `____ / ____ V`, `___ mV_pp`, `3V3: ___ V` | `[ ] P  [ ] F` |
| `+3V3` step `0 → 150 mA` (`A1.4`) | `+3V3` `3.23–3.37 V`, zero oscillation | `____ → ____ V` | `[ ] P  [ ] F` |
| `5 min` soak `7.0 V @ 350 mA` (`0.70 W`) | `T_case ≤ 85 °C` (`> 95 °C` abort); `LDO_5V` `4.90–5.10 V` (`< 50 mV_pp`, 0 osc); `+3V3` `3.23–3.37 V` | `LDO: ___V (___mV_pp) 3V3: ___V; T: U3 ___ U7 ___ U2 ___°C` | `[ ] P  [ ] F` |
| `5 min` soak `9.0 V @ 200 mA` (`0.80 W`) | `T_case ≤ 85 °C` (`> 95 °C` abort); `LDO_5V` `4.90–5.10 V` (`< 50 mV_pp`, 0 osc); `+3V3` `3.23–3.37 V` | `LDO: ___V (___mV_pp) 3V3: ___V; T: U3 ___ U7 ___ U2 ___°C` | `[ ] P  [ ] F` |
| `5 min` soak `12.0 V @ 120 mA` (`0.84 W`) | `T_case ≤ 85 °C` (`> 95 °C` abort); `LDO_5V` `4.90–5.10 V` (`< 50 mV_pp`, 0 osc); `+3V3` `3.23–3.37 V` | `LDO: ___V (___mV_pp) 3V3: ___V; T: U3 ___ U7 ___ U2 ___°C` | `[ ] P  [ ] F` |

---

### Block 4 — `U7` (`TPS2116DRLR`) Priority Switchover, USB-Only Isolation & Cold-Start RCB

**Probe points:** `+5V` (`A1.5` / `C11`), `LDO_5V` (`TP2` / `C22` / `U3.2` tab), `VIN` (`A1.8`), `VBUS` (`TP1` + inline USB current detector), `VBUS_FUSED` (`C20`), `GND` (`TP3`); use `10×` scope probes with **short ground springs** for switchover and RCB overshoot/ringing captures.

- [ ] **4.1 USB-only isolation:** Power from USB-C only (`VIN` open). Measure `A1.8 (VIN)` and `LDO_5V` (`TP2`) — both must be **`≤ 0.05 V`**.
- [ ] **4.2 Threshold & hysteresis sweep:** Connect USB-C via inline current detector to the high-`VBUS` self-powered hub (**Port C**, `~5.1–5.25 V`). Ramp `A1.8 (VIN)` slowly **`0 → 7.5 → 0 V`** while monitoring `LDO_5V` (`TP2`), `+5V` (`A1.5`), and `I_VBUS`:
  - `USB → LDO_5V` cutover occurs at `LDO_5V = 3.75–4.55 V` (nom **`4.13 V`**) with `I_VBUS` dropping to **`0 mA`**.
  - `LDO_5V → USB` switchback occurs **`~80–120 mV` lower** (nom **`4.03 V`**) in a single, chatter-free transition.
- [ ] **4.3 Dynamic hot-swap droop & switchover ringing (`Blink` running):** With `Blink` running on USB (Port A1 or C), plug and unplug `VIN = 9.0 V` at idle (`0 mA` external) and at `250 mA` load on `A1.5` (and optionally `500 mA` short check). Verify clean `~8 µs` switchover, **`+5V ≥ 4.50 V`** (`≥ 4.00 V` if tested at `500 mA`), and **zero MCU resets** (no LED glitch). Using a **short ground spring** on `10×` probes (`200 MHz` / full bandwidth), capture both `VIN` plug-in and unplug edges across **`+5V` (`C11`)**, **`LDO_5V` (`C22` / `TP2`)**, and **`VBUS_FUSED` (`C20`)** and verify peak overshoot/ringing stays **`≤ 5.5 V`** with clean damping.
- [ ] **4.4 `VIN` cold-start reverse-current blocking (RCB) & transient overshoot:** Unplug `J2`, fit the **`100 Ω` dummy load across `TP1` (`VBUS`)–`TP3` (`GND`)** (or on a USB-C breakout), and step bench PSU **`0 → 9.0 V`** on `A1.8 (VIN)` while capturing `VBUS` (`TP1`), `VBUS_FUSED` (`C20`), `LDO_5V` (`C22` / `TP2`), and `+5V` (`C11`) with **short ground springs**. Verify **`VBUS` peak `≤ 0.10 V`** throughout ramp and steady state, and confirm RCB transient overshoot/ringing on **`+5V`, `LDO_5V`, and `VBUS_FUSED` stays `≤ 5.5 V`** with clean damping.

| Gate | Expected / Limit | Measured | Pass / Fail |
| :--- | :--- | :--- | :--- |
| USB-only `A1.8 (VIN)` & `LDO_5V` | `≤ 0.05 V` on both | `VIN: _____ V  LDO_5V: _____ V` | `[ ] P  [ ] F` |
| `USB → LDO_5V` rise threshold (`LDO_5V`) | `3.75–4.55 V` (`4.13 V` nom), `I_VBUS → 0 mA` | `_____ V`, `I_VBUS = ___ mA` | `[ ] P  [ ] F` |
| `LDO_5V → USB` fall hysteresis | `~80–120 mV` below rise (`4.03 V` nom), no chatter | `_____ V` (`Δ = ____ mV`) | `[ ] P  [ ] F` |
| Hot-swap `+5V` droop (`9 V` plug/unplug, `250 mA`) | `~8 µs`, `+5V ≥ 4.50 V` (`≥ 4.00 V` @ `500 mA`), 0 resets | `min ___ V`, `___ µs`, resets: `___` | `[ ] P  [ ] F` |
| Switchover & RCB peak overshoot/ringing (short ground spring) | `+5V`, `LDO_5V`, `VBUS_FUSED` all **`≤ 5.5 V`**, clean damping | `+5V: ___V  LDO: ___V  VBF: ___V` | `[ ] P  [ ] F` |
| `VIN` cold-start RCB (`100 Ω` `VBUS–GND`) | `VBUS` peak `≤ 0.10 V` (ramp + steady state) | `_____ V` peak | `[ ] P  [ ] F` |

---

### Block 5 — `0.60 mm` Power-Rail IR Drop, `J1` 5 V SWD Safety, Core Controls & Mechanical Clearance

- [ ] **5.1 `0.60 mm` power-rail IR drop (`500 mA` load on `A1.5`):**
  - On USB power (`< 10 s` if on `500 mA` limit): measure `VBUS` at `TP1` (`C19` tap) and `+5V` at `A1.5`; verify `ΔV(VBUS@TP1 → +5V@A1.5) ≤ 250 mV` (`F1` + `U7` + `0.60 mm` trunk).
  - On `VIN = 7.0 V` (`< 10 s`, USB unplugged): measure `LDO_5V` at `U3.2` tab (`TP2`) and `+5V` at `A1.5`; verify `ΔV(LDO_5V → +5V@A1.5) ≤ 80 mV` (`U7` + `0.60 mm` trunk).
- [ ] **5.2 `J1` `5 V` SWD safety & silkscreen check:**
  - Verify `F.SilkS` (`"SWD 5V!"` + inboard `5V`, `DIO`, `CLK`, `GND`) and `B.SilkS` (`"J1 SWD 5V!"` + matching pinout) are crisp and legible.
  - With board unpowered, verify `J1.1` to `A1.6 (GND)` **`< 0.5 Ω`**, `J1.4` to `A1.5 (+5V)` **`< 0.5 Ω`**, and no shorts between adjacent `J1` pins (`1–2`, `2–3`, `3–4` all `> 1 kΩ`); powered, verify `J1.4` is `+5V` and `J1.2`/`J1.3` (`PA14`/`PA13`) are on the `5 V` domain.
- [ ] **5.3 Core controls (`SW1`–`SW3`, `D2`):**
  - `SW3` (`BOOT`) + `SW2` (`RST`) enters ROM USB-HID (`ffff:0448`) reliably (`3/3` attempts).
  - `SW2` (`RST`) alone reboots into `Blink` (`D2` green `1 Hz` blinking clearly through `R9 = 2.2 kΩ`).
  - `SW1` (`BTN`) pulls dedicated `PA8` (`U1.29`, `100 kΩ` pull-up `R7` + `100 nF` debounce `C21`) cleanly low (`< 0.1 V` pressed, `~5 V` released; `D12`/`PB14` is free of `SW1`, and [software/examples/Button/Button.ino](../software/examples/Button/Button.ino) uses `pinMode(BUTTON_BUILTIN, INPUT)` targeting `PA8` pin `24` on `micropetal_uno_r3` and `D12` on `micropetal_uno`).
- [ ] **5.4 Unit #1 Mechanical Uno shield & side-entry `1×4` DuPont plug clearance:**
  - Confirm `J1` (recessed left edge, `1×4` `2.54 mm` horizontal male header) has **`0 mm` `Edge.Cuts` overhang** (pin tips stay inside the `68.834 mm` board outline for Uno enclosure compatibility).
  - Seat a standard Arduino Uno R3 shield onto `A1` (`8.50 mm` header plane) and verify **`J1` (`2.54 mm` max height)** clears the shield PCB underside and all underside THT solder tails (`+5.96 mm` nominal clearance) with zero contact.
  - With the shield seated (and checking clearance beside the bottom-left M3 mounting hole/standoff at `(2.67, 35.69)`), mate and unmate a **`1×4` `2.54 mm` female DuPont plug** laterally onto `J1` and confirm unobstructed entry and legible `B.SilkS` `"J1 SWD 5V!"` on the underside.

| Gate | Expected / Limit | Measured / Observation | Pass / Fail |
| :--- | :--- | :--- | :--- |
| USB IR drop `ΔV(TP1 → A1.5)` @ `500 mA` | `≤ 250 mV` | `_____ mV` | `[ ] P  [ ] F` |
| `VIN` IR drop `ΔV(U3.2/TP2 → A1.5)` @ `500 mA` | `≤ 80 mV` | `_____ mV` | `[ ] P  [ ] F` |
| `J1` silkscreen (`F.SilkS` & `B.SilkS`) | `"SWD 5V!"` / `"J1 SWD 5V!"` + pinout legible | `________________` | `[ ] P  [ ] F` |
| `J1` pin continuity & safety | `1=GND (<0.5 Ω)`, `4=+5V`, `2/3` no shorts, `5 V` | `1:__Ω 4:__V shorts:__` | `[ ] P  [ ] F` |
| `SW3`+`SW2`, `SW2` (`Blink`), `SW1` (`PA8`) | ROM HID `3/3`, `D2` `1 Hz`, `SW1 < 0.1 V` pressed | `HID:_/3 D2:__ SW1:__V` | `[ ] P  [ ] F` |
| `J1` edge overhang & Uno shield clearance | `0 mm` overhang; clears stacked Uno shield (`+5.96 mm` nom) | `overhang:___mm clear:___` | `[ ] P  [ ] F` |
| Side-entry `1×4` DuPont plug w/ shield + M3 | Smooth plug mate/unmate; clears M3 standoff | `________________` | `[ ] P  [ ] F` |

---

## 4. Units #2–#N Batch Smoke Checklist

Run this subset on every subsequent board in the batch (record per-unit results below):

1. [ ] **Visual:** Solder joints and IC/diode/LED/connector polarity clean; zero bridges on `U1`/`J2`.
2. [ ] **Continuity:** All power rails (`VBUS`, `VBUS_FUSED`, `VIN`, `LDO_5V`, `+5V`, `+3V3`, `VCCA`) `> 1 kΩ` to `GND`.
3. [ ] **USB-C power-on (inline current detector):** `D3`/`D4` lit, `I_VBUS = 11–18 mA`, `+5V = 4.85–5.15 V`, `+3V3 = 3.23–3.37 V`.
4. [ ] **USB-only isolation:** `A1.8 (VIN) ≤ 0.05 V`.
5. [ ] **Controls & upload:** `SW3` + `SW2` enters ROM HID; `puyaisp -t hid` writes & verifies `Blink` (`D2` `1 Hz`); `SW1` (`BTN`) pulls `PA8` (`U1.29`) low.
6. [ ] **`J1` `5 V` safety:** `1=GND (< 0.5 Ω)`, `4=+5V`, no shorts on `2`/`3`, `"SWD 5V!"` warnings legible.

| Unit S/N | Visual + `>1kΩ` | `I_VBUS` (`11–18 mA`) | `+5V` / `+3V3` | `A1.8 VIN ≤ 0.05 V` | `SW3/2/1` + `Blink` | `J1` 5V Safe | Result |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `#2 _______` | `[ ]` | `____ mA` | `___ / ___ V` | `____ V` | `[ ]` | `[ ]` | `[ ] P  [ ] F` |
| `#3 _______` | `[ ]` | `____ mA` | `___ / ___ V` | `____ V` | `[ ]` | `[ ]` | `[ ] P  [ ] F` |
| `#4 _______` | `[ ]` | `____ mA` | `___ / ___ V` | `____ V` | `[ ]` | `[ ]` | `[ ] P  [ ] F` |
| `#5 _______` | `[ ]` | `____ mA` | `___ / ___ V` | `____ V` | `[ ]` | `[ ]` | `[ ] P  [ ] F` |

---

## 5. `Y1` (`24 MHz` HSE) Firmware Verification (`ClockCheck`)

> **IMPORTANT:** Puya's factory USB-HID ROM bootloader runs from internal `HSI48` (`16 MHz` HSI × `3`), so **Blocks 1–4 (`puyaisp` ROM flashing and `Blink` if built for `8 MHz` HSI) do not exercise `Y1` (`24 MHz` `X322524MOB4SI` + `C4`/`C5` `18 pF`)**.
>
> `micropetal_uno_r3` in [software/](../software/README.md) defaults to **`48 MHz` (`24 MHz` HSE × `PLL ×2`, USB-ready)** and offers `72 MHz` (`PLL ×3`), `24 MHz` (`HSE` direct), and `8 MHz` (`HSI`) clock options, falling back to `8 MHz` HSI if `Y1` fails to lock. Flash [software/examples/ClockCheck/ClockCheck.ino](../software/examples/ClockCheck/ClockCheck.ino) (or run [software/scripts/hw-test.sh](../software/scripts/hw-test.sh)) to verify `Y1` startup and steady-state lock: `D2` shows a double-blink heartbeat for `PASS_HSE` (`10 Hz` flutter indicates `FALLBACK_HSI`), and optional `115200` 8N1 UART on `D2`/`PB2` TX prints `status=PASS_HSE sysclk=PLL pllsrc=HSE pllmul=2 hse_rdy=1 core_hz=48000000` (and repeat at `72 MHz` / `24 MHz` if desired).

---

## Related Documents

- [Rev R3 Hardware Overview (`README.md`)](../README.md)
- [JLCPCB Upload Checklist (`docs/JLCPCB-CHECKLIST.md`)](JLCPCB-CHECKLIST.md)
- [Rev R3 Schematic PDF (`micropetal_uno_r3.pdf`)](../micropetal_uno_r3.pdf)
- [Hardware Upload Test Script (`software/scripts/hw-test.sh`)](../software/scripts/hw-test.sh)
