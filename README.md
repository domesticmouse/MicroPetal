# Py32 Uno Rev R3

**Py32 Uno Rev R3** is an Arduino Uno R3 form-factor (`68.834 × 53.594 mm`) development board built around the Puya `PY32F071C1BU6` ARM Cortex-M0+ microcontroller (`72 MHz`, native Full-Speed USB-C). It uses a zero-jumper, fixed `5 V` MCU architecture with automatic `VIN`-priority USB-C power switching and a regulated `3.3 V` shield rail.

**Note:** This is derived from [AndersBNielsen/MicroPetal](https://github.com/AndersBNielsen/MicroPetal), re-implemented in SKiDL and iteratively improved. It is in no way associated with Anders B Nielsen.

## Board Views

![MicroPetal Uno Rev R3 top view, populated](docs/images/top-populated.png)
*Populated top view showing Top-side SMT assembly (`55` parts) and the recessed left-edge `J1` SWD header (`A1` Uno headers, optional `J4`/`Y2`/`C7`/`C8`/`R1` DNP footprints, and `TP1`–`TP4` bench test points are left unpopulated).*

| Unpopulated Top | Bottom |
| :---: | :---: |
| ![MicroPetal Uno Rev R3 top view, unpopulated](docs/images/top-unpopulated.png) | ![MicroPetal Uno Rev R3 bottom view](docs/images/bottom.png) |

*Unpopulated top view (`F.Cu`/`F.SilkS`: 2-layer ENIG PCB, `0.60 mm` power trunks, optical fiducials, and white silkscreen) and bottom view (`B.Cu`/`B.SilkS`: ground pour, dual-sided `A1`/`J1`/`TP1`–`TP4` labels, project URL, and `5 × 5 mm` JLCPCB QR placeholder).*

## Board Specifications

| Subsystem | Specification |
| :--- | :--- |
| **MCU** | Puya `PY32F071C1BU6` (`QFN-48+EP`), ARM Cortex-M0+ up to `72 MHz`, native Full-Speed USB (`U1`) |
| **Clocks** | `24 MHz` HSE crystal (`Y1`, `±10 ppm`, `18 pF` C0G load caps `C4`/`C5`, PLL `×2 = 48 MHz` USB / `×3 = 72 MHz` SYSCLK); optional `32.768 kHz` LSE (`Y2`, DNP) |
| **Form Factor** | Arduino Uno R3 (`68.834 × 53.594 mm`, `4` mounting holes) |
| **Operating Voltage** | Fixed `+5V` MCU, `VCCA` (filtered via `FB1` `600 Ω @ 100 MHz` + `C3`), `IOREF`, `I2C1` pull-ups, and `J1` SWD; regulated `+3V3` shield rail (`U2`, `TPMIC5504-3.3YM5`, `≤ 150 mA @ 25 °C` / `≤ 100 mA @ 40 °C`) |
| **Power Inputs** | USB-C (`J2`, `500 mA` polyfuse `F1` + `SRV05-4` ESD `U5`) or `7–12 V` `VIN` (`A1.8` or optional barrel jack `J4` DNP) with automatic `VIN`-priority mux (`U7` `TPS2116DRLR` + `U3` `LDL1117S50R`) |
| **Operating Temp** | **`-25 °C to +85 °C`** ambient (`U6` `CJ431` `-25 °C`; `SW1–SW3` / `D3–D4` `-30 °C`; remaining populated parts `-40 °C` or wider) |
| **Programming & Debug** | Native USB-C factory ROM bootloader (`SW3` `BOOT` + `SW2` `RST`) and recessed left-edge `5 V` right-angle SWD header (`J1`) |
| **Controls & Indicators** | `SW1` (`BTN`), `SW2` (`RST`), `SW3` (`BOOT`); `D2` (`D13` green user LED), `D3` (`+5V` red), `D4` (`+3V3` red) |
| **PCB & Assembly** | 2-layer `1.6 mm` FR4, `1 oz` copper, **ENIG** finish, green solder mask, white silkscreen (`5 × 5 mm` JLCPCB QR placeholder on `B.SilkS`); single-sided Top SMT (`55` parts across `30` BOM lines / `28` unique LCSC parts: `18` Basic, `3` Preferred Extended, `7` Extended), `2` manual THT headers (`A1`, `J1`), `4` optical fiducials, `4` bench test points (`TP1`–`TP4`, DNP), and `5` optional DNP parts (`9` DNP total, `70` footprints total, `0` solder jumpers) |

## Power Architecture

### Fixed `5 V` Logic & `3.3 V` Shield Rail

- **`+5V` MCU, `IOREF`, and peripherals:** `U1` (`PY32F071C1BU6`), `VCCA` (fed from `+5V` through `FB1` `GZ1608D601TF` `600 Ω @ 100 MHz` / `0.45 Ω` max DCR + `C3` `100 nF`, keeping `|VCC − VCCA| ≤ 2.25 mV`, `< 1 mV` typ), `A1.2` (`IOREF`), `I2C1` pull-ups (`R5`/`R6`, `5.1 kΩ`), and `J1` SWD operate at `+5V`. Because `VIH ≥ 0.7 × VCC = 3.5 V` at `5.0 V`, external `3.3 V` logic inputs require level shifting, and `J1` requires a `5 V`-compatible SWD probe.
- **`+3V3` shield rail & active USB clamp:** `U2` (`TPMIC5504-3.3YM5`, `RθJA = 380 °C/W`, `P_D(max) = 400 mW`) supplies `+3V3` to Uno header pin `A1.4` and USB data-line clamping (`D5` `BAT54C` + `U6` `CJ431` active shunt clamp set to `~3.48 V` nom via `R18`/`R19` with `R20 = 4.7 Ω` cathode damping; `R16`/`R17 = 47 Ω`). Keep continuous `+3V3` shield load **`≤ 150 mA` at `25 °C` ambient (`≤ 100 mA` at `40 °C` ambient)**.

### Automatic USB-C / `VIN` Switching

- **USB-only (`VIN` absent):** `U7` (`TPS2116DRLR`) seamlessly conducts `VBUS_FUSED` (protected by `500 mA` polyfuse `F1`, with `9.3 µF < 10.0 µF` total USB-side capacitance across `21.1 µF` total populated decoupling) to `+5V`.
- **`VIN` priority (`7–12 V` on `A1.8` or optional `J4`):** Reverse-polarity diode `D1` (`1N4007`) and `C13` (`10 µF`) feed `U3` (`LDL1117S50R`, `1.2 A` `5 V` LDO stabilized by `C14` `4.7 µF` + `C22` `1 µF` beside `U7.3` = **`5.7 µF`** on `LDO_5V`). `U7` senses `LDO_5V` via `R21` (`10 kΩ`), `R22` (`3.3 kΩ`), and `R23` (`100 kΩ` hysteresis), switching `+5V` to `LDO_5V` at `≥ 4.13 V` rising (`4.03 V` falling) with zero reverse current back into USB `VBUS` even when USB-C is connected.
- **`U3` thermal load limits (`25 °C` ambient, with `137.77 mm²` filled `F.Cu` `LDO_5V` thermal pour, `≥ 120 mm²` gate):** **`~500 mA` @ `7 V`**, **`~250 mA` @ `9 V`**, and **`~145 mA` @ `12 V`** continuous (calibrated via `T_case` soak in Bring-Up Block 3.2: `≤ 85 °C` pass / `> 95 °C` abort).
- **Power routing:** High-current trunks (`VBUS`, `VBUS_FUSED`, `VIN_RAW`, `VIN`, `LDO_5V`, and `+5V`) are routed at `0.60 mm` with `0.70/0.35 mm` vias; secondary `+3V3` rails use `0.25 mm` and `VCCA` uses `0.16 mm`.

## Pinout, Headers, Controls & Test Points

### Arduino Uno R3 Header (`A1`, Manual THT)

| Header Group | Pin | Signal | MCU / Net | Notes |
| :--- | :--- | :--- | :--- | :--- |
| **Power & Analog** | `A1.1` | `A7` | `PA7` | Analog / GPIO |
| | `A1.2` | `IOREF` | `+5V` | Fixed `5 V` I/O reference |
| | `A1.3` | `RST` | `NRST` | Active-low reset |
| | `A1.4` | `3V3` | `+3V3` | Regulated `3.3 V` output (`U2`) |
| | `A1.5` | `5V` | `+5V` | Regulated/muxed `5 V` rail |
| | `A1.6`, `A1.7`, `A1.29` | `GND` | `GND` | Ground |
| | `A1.8` | `VIN` | `VIN` | `7–12 V` max input (always live to `U3`/`U7`) |
| | `A1.9`–`A1.14` | `A0`–`A5` | `PA0`–`PA5` | Analog / GPIO |
| **Digital & I2C** | `A1.15`–`A1.22` | `D0`–`D7` | `PB0`–`PB7` | Digital GPIO |
| | `A1.23`–`A1.24` | `D8`–`D9` | `PB8`–`PB9` | Digital GPIO |
| | `A1.25` | `D10` | `PB12` | Digital GPIO |
| | `A1.26` | `D11` | `PB15` | Digital GPIO |
| | `A1.27` | `D12` | `PB14` | Digital GPIO / `SPI2` `MISO` / `I2C2_SDA` |
| | `A1.28` | `D13` | `PB13` | Shared with `D2` (`GREEN LED`) / `I2C2_SCL` |
| | `A1.30` | `A6` | `PA6` | Analog / GPIO |
| | `A1.31` | `SDA` | `PB11` | `I2C1_SDA` (`5.1 kΩ` pull-up `R5` to `+5V`) |
| | `A1.32` | `SCL` | `PB10` | `I2C1_SCL` (`5.1 kΩ` pull-up `R6` to `+5V`) |

### SWD Header (`J1`, Manual THT)

Recessed along the left board edge (`0 mm` `Edge.Cuts` overhang, `+5.96 mm` vertical clearance under the `8.50 mm` Arduino shield mating plane), with dual-sided `F.SilkS`/`B.SilkS` pin labels and `5V!` logic warnings:

- `1: GND` · `2: SWCLK (PA14)` · `3: SWDIO (PA13)` · `4: 5V`

### Buttons & LEDs

- **`SW1` (`BTN`):** User push-button, active-low on dedicated `PA8` (`U1.29`) with `100 kΩ` pull-up (`R7`) and `100 nF` debounce capacitor (`C21`, `τ = 10 ms`).
- **`SW2` (`RST`):** Active-low reset on `NRST` (`5.1 kΩ` pull-up `R13` + `100 nF` debounce `C16`).
- **`SW3` (`BOOT`):** Active-high `PF8-BOOT0` to `+5V` (via `R4`/`R15`). Hold `BOOT` and tap `RST` — or hold `BOOT` while plugging USB-C — to enter Puya's factory USB-HID ROM bootloader (`puyaisp -t hid`).
- **`D2` (`D13`):** Green user LED on `PB13` (`D13`), driven active-low through `2.2 kΩ` (`R9`) from `+5V`.
- **`D3` (`5V`) / `D4` (`3V3`):** Red power indicator LEDs on `+5V` and `+3V3`.

### Bench Test Points & Optional DNP Footprints

- **Validation test points (`1.0 mm` PTH, DNP):** `TP1` (`VBUS`), `TP2` (`LDO_5V`), `TP3` (`GND`), `TP4` (`VCCA`) — compatible with hand-soldered `RH-5001` test loops for bench bring-up.
- **Optional `VIN` barrel jack (`J4`, Manual THT, DNP):** `7–12 V` max input; `D1`, `C13`, `U3`, `C14`, and `U7` are already SMT-populated so `A1.8` (`VIN`) operates without installing `J4`.
- **Optional `32.768 kHz` LSE crystal:** `Y2` (`3215`) with `15 pF` load capacitors `C7`/`C8`.
- **Optional USB `D+` pull-up:** `R1` (`1.5 kΩ` `0402` — `PY32F071` integrates an internal `D+` pull-up).

## Manufacturing, Bring-Up & Design Files

- **Production files ([`production/`](production/)):** [`MicroPetal_Uno_R3_gerbers.zip`](production/MicroPetal_Uno_R3_gerbers.zip), [`bom.csv`](production/bom.csv), [`cpl.csv`](production/cpl.csv), and [`netlist.ipc`](production/netlist.ipc).
- **Ordering & assembly:** Follow the **[JLCPCB Upload Checklist](docs/JLCPCB-CHECKLIST.md)** (select **Top side only** SMT assembly; `A1` and `J1` are hand-soldered THT).
- **Manual THT sourcing:** Use the **[Manual THT Parts & Sourcing Todo List](docs/THT-PARTS-TODO.md)** for `A1`, `J1`, and optional `TP1`–`TP4` / `J4` (LCSC and Tayda options for 5 boards).
- **Bench bring-up:** Follow the **[First-Article Bench Bring-Up Test Plan](docs/BRINGUP-TEST-PLAN.md)**.
- **Design sources & automation:** [`micropetal_uno_r3.kicad_sch`](micropetal_uno_r3.kicad_sch), [`micropetal_uno_r3.kicad_pcb`](micropetal_uno_r3.kicad_pcb), [`micropetal_uno_r3.pdf`](micropetal_uno_r3.pdf), [`micropetal_uno_r3.net`](micropetal_uno_r3.net), [`jlcpcb_bom.csv`](jlcpcb_bom.csv), SKiDL/KiCad generators ([`micropetal_uno_r3.py`](micropetal_uno_r3.py), [`micropetal_uno_r3_sch.py`](micropetal_uno_r3_sch.py), [`micropetal_uno_r3_pcb.py`](micropetal_uno_r3_pcb.py)), and [`Makefile`](Makefile) (`make help` lists `production`, `check`, `test`, `images`, `renders`, and `rebuild` targets).

## Software

The experimental Arduino core, PlatformIO platform, tools, and examples live in [`software/`](software/README.md).

- [Arduino beginner guide](software/docs/ARDUINO-START.md)
- [PlatformIO beginner guide](software/docs/PLATFORMIO-START.md)
- [Schematic analysis and power architecture](software/docs/SCHEMATIC-ANALYSIS.md)
- [Pinout and API status](software/docs/PINOUT.md)
- [Verification results](software/docs/VERIFICATION.md)

The Arduino core and PlatformIO platform default to `micropetal_uno_r3` (`48 MHz` via `24 MHz` `Y1` HSE × `PLL ×2`, with `72 MHz`/`24 MHz`/`8 MHz` options, dedicated `SW1` on `PA8`, freed `D8`/`D9`/`D12`, `D8` `TIM16_CH1` PWM, `ClockCheck`, and legacy `micropetal_uno` R1 preserved) and pass `24/24` compile and KiCad XML netlist checks via `software/tools/verify.py`; physical Rev R3 bench bring-up is pending first-article PCBA. Run software commands from `software/`, e.g. `cd software` before following either guide.

## Documentation & Revision History

- [Pre-fab design review (Rev R3)](docs/DESIGN-REVIEW.md)
- [JLCPCB upload checklist](docs/JLCPCB-CHECKLIST.md)
- [Manual THT parts & sourcing todo](docs/THT-PARTS-TODO.md)
- [First-article bench bring-up test plan](docs/BRINGUP-TEST-PLAN.md)
- [Component datasheets](datasheets/manifest.json)
- **Legacy Rev R1/R2:** Replaced at the repository top level by Rev R3; prior Rev R1/R2 KiCad sources and production files remain accessible in git history (through commit `f0d6651`).
