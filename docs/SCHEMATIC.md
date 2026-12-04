# MicroPetal Uno Schematic Reference (Rev R2)

- **Source Schematic:** [`MicroPetal_Uno.kicad_sch`](../MicroPetal_Uno.kicad_sch)
- **Title / Revision:** MicroPetal Uno — Rev `R2`
- **Author:** Anders B. Nielsen
- **License:** [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/legalcode)
- **Target MCU:** Puya `PY32F071C1xU6` (`QFN-48-1EP_6x6mm_P0.4mm_EP4.4x4.4mm`) — hardware footprint/CAN transceiver also supports `PY32F072` assembly variant
- **Verification Basis:** Extracted directly from [`MicroPetal_Uno.kicad_sch`](../MicroPetal_Uno.kicad_sch) (71 non-power symbols: 54 populated, 17 DNP; 68 nets). `U1` QFN-48 pin 1 / pin 35 discrepancy cross-checked against [`PY32F071_Datasheet_V1.4.pdf`](../datasheets/PY32F071_Datasheet_V1.4.pdf) (p. 30, Fig. 3-6); other part numbers and pin mappings reflect schematic symbol definitions and [`datasheets/manifest.json`](../datasheets/manifest.json).

---

## 1. Power Architecture & Solder Jumpers

```mermaid
flowchart LR
    J2["J2 USB-C (VBUS)"] --> F1["F1 Polyfuse 500mA<br/>(JP8 bypass: OPEN)"]
    F1 --> JP1["JP1 (BRIDGED)<br/>Cut if using AMS1117"]
    JP1 --> P5V["+5V Rail"]

    J4["J4 Barrel Jack (DNP)"] --> D1["D1 1N4007 (DNP)"]
    D1 --> VIN["VIN Rail / A1.8"]
    VIN --> U3["U3 AMS1117-5.0 (DNP)"]
    U3 --> JP6["JP6 (OPEN)"]
    JP6 --> P5V

    P5V --> U2["U2 MIC5504-3.3YM5"]
    U2 --> P3V3["+3V3 Rail"]

    P5V -->|"JP3: 1-2 (DEFAULT)"| VCC["VCC Rail (MCU, IOREF, Pull-ups)"]
    P3V3 -->|"JP3: 2-3"| VCC

    VCC -->|"JP7: 1-2 (DEFAULT)"| VCCA["U1.9 VCCA (Analog Supply)"]
    P3V3 -->|"JP7: 2-3"| VCCA
```

### Solder Jumper Summary

| Ref | Schematic Value / Label | Default State | Nets Joined (Default / Closed) | Purpose |
|---|---|---|---|---|
| `JP1` | `Cut if using AMS1117` | **Bridged** | `__unnamed_10` ↔ `+5V` | Connects fused USB `VBUS` (`F1.2`) to `+5V`. Cut before using `U3` (`AMS1117-5.0`) on `VIN`. |
| `JP3` | `SolderJumper_3_Bridged12` | **1–2 Bridged** | `+5V` ↔ `VCC` (2–3 selects `+3V3`) | Selects `VCC` logic/I/O rail (`+5V` default or `+3V3`). Cut 1–2 before bridging 2–3. |
| `JP4` | `SolderJumper_2_Open` | **Open** | `PA4` ↔ `I2C2_SDA` (`PB14` / `D12`) | Optionally links Arduino `A4` (`PA4`/DAC1) to `D12` (`PB14`/`SW1`). |
| `JP5` | `SolderJumper_2_Open` | **Open** | `PA5` ↔ `I2C2_SCL` (`PB13` / `D13`) | Optionally links Arduino `A5` (`PA5`/DAC2) to `D13` (`PB13`/`D2`). |
| `JP6` | `SolderJumper_2_Open` | **Open** | `__unnamed_7` (`U3.VO`) ↔ `+5V` | Connects optional `U3` (`AMS1117-5.0`) output to `+5V`. |
| `JP7` | `SolderJumper_3_Bridged12` | **1–2 Bridged** | `VCC` ↔ `__unnamed_13` (`U1.VCCA`) (2–3 selects `+3V3`) | Selects `U1` analog supply `VCCA` (`VCC` default or `+3V3`). |
| `JP8` | `Tin foil in fuse socket` | **Open** | `__unnamed_10` (`F1.2`) ↔ `VBUS` | Bypasses polyfuse `F1` across `VBUS`. |

---

## 2. Functional Subcircuits

### 2.1 Power Regulation, Decoupling & Indicators
- **USB VBUS Input:** `J2` (`A4`, `A9`, `B4`, `B9`) → `VBUS` → `F1` (500 mA hold polyfuse, 1206; bypass `JP8` open) → `JP1` (bridged) → `+5V`.
- **Optional VIN / Barrel Regulator (DNP):** `J4` (Barrel jack, DNP) → `D1` (`1N4007`, DNP) → `VIN` (shared with `A1.8`, bulk cap `C13` 10 µF DNP) → `U3` (`AMS1117-5.0`, DNP, output cap `C14` 10 µF DNP) → `JP6` (open) → `+5V`.
- **3.3 V LDO (`U2`, `MIC5504-3.3YM5`):** `VIN` (`U2.1`) and `EN` (`U2.3`) tied to `+5V`; `GND` (`U2.2`); `NC` (`U2.4`, `__unnamed_4`); `VOUT` (`U2.5`) → `+3V3`.
  - `+5V` decoupling: `C11` (1 µF, 0805), `C10` (100 nF, 0402), `C9` (100 nF, 0402), `C6` (NC, 0805, DNP).
  - `+3V3` decoupling: `C12` (1 µF, 0805), `C18` (1 µF, 0805).
- **Power Indicators & `+3V3` Clamp Preload:**
  - `+5V` LED: `+5V` → `R12` (5.1 kΩ) → `D3` (Red LED) → `GND`.
  - `+3V3` LED: `+3V3` → `R14` (5.1 kΩ) ∥ `R20` (5.1 kΩ) [= 2.55 kΩ] → `D4` (Red LED) → `GND`.
  - `+3V3` preload: `R18` (5.1 kΩ) ∥ `R19` (5.1 kΩ) [= 2.55 kΩ] directly from `+3V3` to `GND` (schematic note: *"Clamping to 3v3 only works with load"*).

### 2.2 USB-C Interface & Protection
- **Connector (`J2`, `USB_C_Receptacle_USB2.0_16P`):**
  - `CC1` (`A5`) → `R2` (5.1 kΩ) → `GND`; `CC2` (`B5`) → `R3` (5.1 kΩ) → `GND`.
  - `GND` (`A1`, `A12`, `B1`, `B12`) and `SHIELD` (`S1`) → `GND`. `SBU1` (`A8`) and `SBU2` (`B8`) unconnected.
- **Data Lines & Clamping:**
  - `D-` (`J2.A7/B7`) → `R16` (68 Ω) → `PA11` (`U1.32`).
  - `D+` (`J2.A6/B6`) → `R17` (68 Ω) → `PA12` (`U1.33`).
  - `R1` (1.5 kΩ, **DNP**) between `D+` and `+3V3` (optional external FS pull-up).
  - `D5` (`BAT54C`, dual common-cathode Schottky): pin 1 → `D-`, pin 2 → `D+`, pin 3 (common cathode) → `+3V3`.
  - `U5` (`SRV05-4`, TVS/ESD array): `IO1` (`U5.1`) → `D-`, `IO2` (`U5.3`) → `D+`, `VN` (`U5.2`) → `GND`, `VP` (`U5.5`) → `VBUS`; `IO3` (`U5.4`) and `IO4` (`U5.6`) unconnected.

### 2.3 MCU Core (`U1`: `PY32F071C1xU6`, QFN-48 + EP)
- **Supply & Decoupling:**
  - `VCC` on `U1.24`, `U1.48` with `C1` (100 nF), `C2` (100 nF), `C17` (4.7 µF) to `GND` (plus `C15` 100 nF DNP near `U4`).
  - `VCCA` (`U1.9`, via `JP7.2`) with `C3` (100 nF) to `GND`.
  - `GND` on `U1.8` (`VSSA`), `U1.23` (`VSS`), `U1.35` *(duplicated in symbol; see Section 6)*, `U1.47` (`VSS`), `U1.49` (EP `VSS`).
- **Oscillators:**
  - **HSE (Populated):** `Y1` (8 MHz, 4-pin SMD; pins 2 & 4 → `GND`) across `U1.5` (`PF0`) and `U1.6` (`PF1`) with `C4` (15 pF) and `C5` (15 pF) to `GND` (~10.5 pF effective load assuming ~3 pF stray).
  - **LSE (DNP):** `Y2` (32.768 kHz, DNP) across `U1.3` (`PC14`) and `U1.4` (`PC15`) with `C7` (15 pF, DNP) and `C8` (15 pF, DNP) to `GND`.
- **Reset (`RST`):** `U1.7` (`NRST`) and `A1.3` (`~{RESET}`) pulled up to `VCC` via `R13` (5.1 kΩ), decoupled to `GND` by `C16` (100 nF, τ ≈ 0.51 ms), and pulled to `GND` by `SW2` (`RST`).
- **Boot Mode (`PF8-BOOT0`):** `U1.44` → `R4` (5.1 kΩ) → `BOOT0` → `R15` (100 kΩ pull-down to `GND`) and `J3.3`.

### 2.4 Debug, Boot, I²C & User I/O
- **`J1` (1×4 SWD Header):** `1 = GND`, `2 = PA14` (`SWCLK`, `U1.37`), `3 = PA13` (`SWDIO`, `U1.34`), `4 = VCC`.
- **`J3` (2×3 Boot / Power Header):** `1 = VCC`, `2 = +3V3`, `3 = BOOT0`, `4 = VCC`, `5 = GND`, `6 = +5V`. (Shunt on `3–4` pulls `BOOT0` to `VCC` through `R4`.)
- **I²C1 (`I2C1_SCL` / `I2C1_SDA`):** `U1.21` (`PB10`) → `A1.32` (`SCL/A5`) with `R6` (5.1 kΩ to `VCC`); `U1.22` (`PB11`) → `A1.31` (`SDA/A4`) with `R5` (5.1 kΩ to `VCC`).
- **User LED & Button (shared with `D13` / `D12` / `I2C2_*`):**
  - `D2` (Green LED, active-low): `VCC` → `R9` (22 kΩ) → `D2.2` (`A`), `D2.1` (`K`) → `I2C2_SCL` (`U1.26 PB13` / `A1.28 D13`).
  - `SW1` (`BTN`): `I2C2_SDA` (`U1.27 PB14` / `A1.27 D12`) to `GND`, pulled up to `VCC` via `R7` (22 kΩ).

### 2.5 Optional CAN Transceiver (All DNP — for `PY32F072` Variant)
- **`U4` (`SN65HVD230`, SOIC-8, DNP):**
  - `D` (`U4.1`) ← `CAN_TX` (`U1.46 PB9` / `A1.24 D9`); `R` (`U4.4`) → `CAN_RX` (`U1.45 PB8` / `A1.23 D8`).
  - `VCC` (`U4.3`) ← `VCC` with `C15` (100 nF, DNP); `GND` (`U4.2`) → `GND`.
  - `Vref` (`U4.5`) → `TP1` (`VCC/2`, DNP).
  - `Rs` (`U4.8`) → `R10` (100 kΩ to `VCC`, DNP) and `R8` (5.1 kΩ to `U1.2 PC13`, DNP).
  - `CANH` (`U4.7`) / `CANL` (`U4.6`) → `J5` (`1×3` header, DNP: `1 = CAN_H`, `2 = GND`, `3 = CAN_L`) with termination resistor `R11` (`Rt`, 0805, DNP) across `CAN_H`–`CAN_L`.

---

## 3. Pin Mappings (`A1` & `U1`)

### 3.1 Arduino Uno R3 Header (`A1`)

| `A1` Pin | `A1` Pin Name | Net | Connected To |
|---:|---|---|---|
| 1 | `A7` | `PA7` | `U1.17` (`PA7`) |
| 2 | `IOREF` | `VCC` | Power rail `VCC` |
| 3 | `~{RESET}` | `RST` | `U1.7` (`NRST`), `R13.1`, `C16.2`, `SW2.2` |
| 4 | `3V3` | `+3V3` | Power rail `+3V3` |
| 5 | `+5V` | `+5V` | Power rail `+5V` |
| 6 | `GND` | `GND` | Ground |
| 7 | `GND` | `GND` | Ground |
| 8 | `VIN` | `VIN` | `D1.1` (DNP), `U3.3` (DNP), `C13.1` (DNP) |
| 9 | `A0` | `PA0` | `U1.10` (`PA0`) |
| 10 | `A1` | `PA1` | `U1.11` (`PA1`) |
| 11 | `A2` | `PA2` | `U1.12` (`PA2`) |
| 12 | `A3` | `PA3` | `U1.13` (`PA3`) |
| 13 | `DAC_OUT1/A4` | `PA4` | `U1.14` (`PA4`), `JP4.1` (open) |
| 14 | `DAC_OUT2/A5` | `PA5` | `U1.15` (`PA5`), `JP5.1` (open) |
| 15 | `D0` | `PB0` | `U1.18` (`PB0`) |
| 16 | `D1` | `PB1` | `U1.19` (`PB1`) |
| 17 | `D2` | `PB2` | `U1.20` (`PB2`) |
| 18 | `D3` | `PB3` | `U1.39` (`PB3`) |
| 19 | `D4` | `PB4` | `U1.40` (`PB4`) |
| 20 | `D5` | `PB5` | `U1.41` (`PB5`) |
| 21 | `D6` | `PB6` | `U1.42` (`PB6`) |
| 22 | `D7` | `PB7` | `U1.43` (`PB7`) |
| 23 | `D8` | `CAN_RX` | `U1.45` (`PB8`), `U4.4` (DNP) |
| 24 | `D9` | `CAN_TX` | `U1.46` (`PB9`), `U4.1` (DNP) |
| 25 | `D10` | `PB12` | `U1.25` (`PB12`) |
| 26 | `D11` | `PB15` | `U1.28` (`PB15`) |
| 27 | `D12` | `I2C2_SDA` | `U1.27` (`PB14`), `SW1.1`, `R7.1`, `JP4.2` |
| 28 | `D13` | `I2C2_SCL` | `U1.26` (`PB13`), `D2.1`, `JP5.2` |
| 29 | `GND` | `GND` | Ground |
| 30 | `A6` | `PA6` | `U1.16` (`PA6`) |
| 31 | `SDA/A4` | `I2C1_SDA` | `U1.22` (`PB11`), `R5.1` |
| 32 | `SCL/A5` | `I2C1_SCL` | `U1.21` (`PB10`), `R6.1` |

### 3.2 MCU Pinout (`U1`: `PY32F071C1xU6`, QFN-48 + EP)

| `U1` Pin | Symbol Pin Name | Net | Destination / Notes |
|---:|---|---|---|
| 1 | *(omitted in symbol)* | — | Datasheet QFN-48 pin 1 is `PF9` ([`PY32F071_Datasheet_V1.4.pdf`](../datasheets/PY32F071_Datasheet_V1.4.pdf) p. 30) |
| 2 | `PC13` | `PC13` | `R8.1` (DNP, to `U4.Rs`) |
| 3 | `PC14` | `__unnamed_11` (`U1.PC14`) | `Y2.2` (DNP), `C7.1` (DNP) |
| 4 | `PC15` | `__unnamed_12` (`U1.PC15`) | `Y2.1` (DNP), `C8.1` (DNP) |
| 5 | `PF0` | `__unnamed_0` (`U1.PF0`) | `Y1.1`, `C4.1` (8 MHz HSE) |
| 6 | `PF1` | `__unnamed_1` (`U1.PF1`) | `Y1.3`, `C5.1` (8 MHz HSE) |
| 7 | `NRST` | `RST` | `A1.3`, `R13.1`, `C16.2`, `SW2.2` |
| 8 | `VSSA` | `GND` | Ground |
| 9 | `VCCA` | `__unnamed_13` (`U1.VCCA`) | `JP7.2`, `C3.2` |
| 10 | `PA0` | `PA0` | `A1.9` (`A0`) |
| 11 | `PA1` | `PA1` | `A1.10` (`A1`) |
| 12 | `PA2` | `PA2` | `A1.11` (`A2`) |
| 13 | `PA3` | `PA3` | `A1.12` (`A3`) |
| 14 | `PA4` | `PA4` | `A1.13` (`A4`/`DAC_OUT1`), `JP4.1` |
| 15 | `PA5` | `PA5` | `A1.14` (`A5`/`DAC_OUT2`), `JP5.1` |
| 16 | `PA6` | `PA6` | `A1.30` (`A6`) |
| 17 | `PA7` | `PA7` | `A1.1` (`A7`) |
| 18 | `PB0` | `PB0` | `A1.15` (`D0`) |
| 19 | `PB1` | `PB1` | `A1.16` (`D1`) |
| 20 | `PB2` | `PB2` | `A1.17` (`D2`) |
| 21 | `PB10` | `I2C1_SCL` | `A1.32` (`SCL/A5`), `R6.1` |
| 22 | `PB11` | `I2C1_SDA` | `A1.31` (`SDA/A4`), `R5.1` |
| 23 | `VSS` | `GND` | Ground |
| 24 | `VCC` | `VCC` | Digital supply `VCC` |
| 25 | `PB12` | `PB12` | `A1.25` (`D10`) |
| 26 | `PB13` | `I2C2_SCL` | `A1.28` (`D13`), `D2.1`, `JP5.2` |
| 27 | `PB14` | `I2C2_SDA` | `A1.27` (`D12`), `SW1.1`, `R7.1`, `JP4.2` |
| 28 | `PB15` | `PB15` | `A1.26` (`D11`) |
| 29 | `PA8` | `PA8` | Unconnected (single-pin net) |
| 30 | `PA9` | `PA9` | Unconnected (single-pin net) |
| 31 | `PA10` | `PA10` | Unconnected (single-pin net) |
| 32 | `PA11` | `PA11` | `R16.2` (USB `D-`) |
| 33 | `PA12` | `PA12` | `R17.2` (USB `D+`) |
| 34 | `PA13` | `PA13` | `J1.3` (`SWDIO`) |
| 35 | `PF5` / `VSS` *(dup)* | `PF5` / `GND` | Symbol has pin 35 twice (`PF5` single-pin net + `VSS` to `GND`); datasheet QFN-48 pin 35 is `PF5` |
| 36 | `PF6` | `PF6` | Unconnected (single-pin net) |
| 37 | `PA14` | `PA14` | `J1.2` (`SWCLK`) |
| 38 | `PA15` | `PA15` | Unconnected (single-pin net) |
| 39 | `PB3` | `PB3` | `A1.18` (`D3`) |
| 40 | `PB4` | `PB4` | `A1.19` (`D4`) |
| 41 | `PB5` | `PB5` | `A1.20` (`D5`) |
| 42 | `PB6` | `PB6` | `A1.21` (`D6`) |
| 43 | `PB7` | `PB7` | `A1.22` (`D7`) |
| 44 | `PF8-BOOT0` | `__unnamed_3` (`U1.PF8-BOOT0`) | `R4.1` (to `BOOT0` net) |
| 45 | `PB8` | `CAN_RX` | `A1.23` (`D8`), `U4.4` (DNP) |
| 46 | `PB9` | `CAN_TX` | `A1.24` (`D9`), `U4.1` (DNP) |
| 47 | `VSS` | `GND` | Ground |
| 48 | `VCC` | `VCC` | Digital supply `VCC` |
| 49 | `VSS` (EP) | `GND` | Exposed thermal pad → Ground |

---

## 4. Complete Component Inventory (71 Non-Power Symbols)

| Ref | Value | Type | Footprint | Status | LCSC | Datasheet |
|---|---|---|---|---|---|---|
| `A1` | `NC/Arduino Footprint` | ic | `Arduino_UNO_R3_WithMountingHoles` | Populated | — | — |
| `C1` | `100nF` | capacitor | `C_0402_1005Metric` | Populated | `C307331` | [CL05B104KB54PNC_100nF_±10%_50V_Ceramic_Capacitor_X7R_0402.pdf](../datasheets/CL05B104KB54PNC_100nF_%C2%B110%25_50V_Ceramic_Capacitor_X7R_0402.pdf) |
| `C2` | `100nF` | capacitor | `C_0402_1005Metric` | Populated | `C307331` | [CL05B104KB54PNC_100nF_±10%_50V_Ceramic_Capacitor_X7R_0402.pdf](../datasheets/CL05B104KB54PNC_100nF_%C2%B110%25_50V_Ceramic_Capacitor_X7R_0402.pdf) |
| `C3` | `100nF` | capacitor | `C_0402_1005Metric` | Populated | `C307331` | [CL05B104KB54PNC_100nF_±10%_50V_Ceramic_Capacitor_X7R_0402.pdf](../datasheets/CL05B104KB54PNC_100nF_%C2%B110%25_50V_Ceramic_Capacitor_X7R_0402.pdf) |
| `C4` | `15pF` | capacitor | `C_0402_1005Metric` | Populated | `C1548` | [0402CG150J500NT_15pF_±5%_50V_Ceramic_Capacitor_C0G_0402.pdf](../datasheets/0402CG150J500NT_15pF_%C2%B15%25_50V_Ceramic_Capacitor_C0G_0402.pdf) |
| `C5` | `15pF` | capacitor | `C_0402_1005Metric` | Populated | `C1548` | [0402CG150J500NT_15pF_±5%_50V_Ceramic_Capacitor_C0G_0402.pdf](../datasheets/0402CG150J500NT_15pF_%C2%B15%25_50V_Ceramic_Capacitor_C0G_0402.pdf) |
| `C6` | `NC` | capacitor | `C_0805_2012Metric` | DNP | — | — |
| `C7` | `15pF` | capacitor | `C_0402_1005Metric` | DNP | `C1548` | [0402CG150J500NT_15pF_±5%_50V_Ceramic_Capacitor_C0G_0402.pdf](../datasheets/0402CG150J500NT_15pF_%C2%B15%25_50V_Ceramic_Capacitor_C0G_0402.pdf) |
| `C8` | `15pF` | capacitor | `C_0402_1005Metric` | DNP | `C1548` | [0402CG150J500NT_15pF_±5%_50V_Ceramic_Capacitor_C0G_0402.pdf](../datasheets/0402CG150J500NT_15pF_%C2%B15%25_50V_Ceramic_Capacitor_C0G_0402.pdf) |
| `C9` | `100nF` | capacitor | `C_0402_1005Metric` | Populated | `C307331` | [CL05B104KB54PNC_100nF_±10%_50V_Ceramic_Capacitor_X7R_0402.pdf](../datasheets/CL05B104KB54PNC_100nF_%C2%B110%25_50V_Ceramic_Capacitor_X7R_0402.pdf) |
| `C10` | `100nF` | capacitor | `C_0402_1005Metric` | Populated | `C307331` | [CL05B104KB54PNC_100nF_±10%_50V_Ceramic_Capacitor_X7R_0402.pdf](../datasheets/CL05B104KB54PNC_100nF_%C2%B110%25_50V_Ceramic_Capacitor_X7R_0402.pdf) |
| `C11` | `1uF` | capacitor | `C_0805_2012Metric` | Populated | `C28323` | [CL21B105KBFNNNE_1uF_±10%_50V_Ceramic_Capacitor_X7R_0805.pdf](../datasheets/CL21B105KBFNNNE_1uF_%C2%B110%25_50V_Ceramic_Capacitor_X7R_0805.pdf) |
| `C12` | `1uF` | capacitor | `C_0805_2012Metric` | Populated | `C28323` | [CL21B105KBFNNNE_1uF_±10%_50V_Ceramic_Capacitor_X7R_0805.pdf](../datasheets/CL21B105KBFNNNE_1uF_%C2%B110%25_50V_Ceramic_Capacitor_X7R_0805.pdf) |
| `C13` | `10uF` | capacitor | `C_1206_3216Metric` | DNP | `C13585` | — |
| `C14` | `10uF` | capacitor | `C_1206_3216Metric` | DNP | `C13585` | — |
| `C15` | `100nF` | capacitor | `C_0402_1005Metric` | DNP | `C307331` | [CL05B104KB54PNC_100nF_±10%_50V_Ceramic_Capacitor_X7R_0402.pdf](../datasheets/CL05B104KB54PNC_100nF_%C2%B110%25_50V_Ceramic_Capacitor_X7R_0402.pdf) |
| `C16` | `100nF` | capacitor | `C_0402_1005Metric` | Populated | `C307331` | [CL05B104KB54PNC_100nF_±10%_50V_Ceramic_Capacitor_X7R_0402.pdf](../datasheets/CL05B104KB54PNC_100nF_%C2%B110%25_50V_Ceramic_Capacitor_X7R_0402.pdf) |
| `C17` | `4.7uF` | capacitor | `C_0603_1608Metric` | Populated | `C19666` | [CL10A475KO8NNNC_4.7uF_±10%_16V_Ceramic_Capacitor_X5R_0603.pdf](../datasheets/CL10A475KO8NNNC_4.7uF_%C2%B110%25_16V_Ceramic_Capacitor_X5R_0603.pdf) |
| `C18` | `1uF` | capacitor | `C_0805_2012Metric` | Populated | `C28323` | [CL21B105KBFNNNE_1uF_±10%_50V_Ceramic_Capacitor_X7R_0805.pdf](../datasheets/CL21B105KBFNNNE_1uF_%C2%B110%25_50V_Ceramic_Capacitor_X7R_0805.pdf) |
| `D1` | `1N4007` | diode | `D_SMA` | DNP | `C95872` | [C95872_1N4007_DNP.pdf](../datasheets/C95872_1N4007_DNP.pdf) |
| `D2` | `GREEN LED` | led | `LED_0805_2012Metric` | Populated | `C2297` | [KT-0805G_Emerald_Green_525nm_LED_Indication_-_Discrete_2.6V~3.1V_0805.pdf](../datasheets/KT-0805G_Emerald_Green_525nm_LED_Indication_-_Discrete_2.6V~3.1V_0805.pdf) |
| `D3` | `RED LED` | led | `LED_0805_2012Metric` | Populated | `C84256` | [NCD0805R1_Red_630nm_LED_Indication_-_Discrete_1.6V~2.6V_0805.pdf](../datasheets/NCD0805R1_Red_630nm_LED_Indication_-_Discrete_1.6V~2.6V_0805.pdf) |
| `D4` | `RED LED` | led | `LED_0805_2012Metric` | Populated | `C84256` | [NCD0805R1_Red_630nm_LED_Indication_-_Discrete_1.6V~2.6V_0805.pdf](../datasheets/NCD0805R1_Red_630nm_LED_Indication_-_Discrete_1.6V~2.6V_0805.pdf) |
| `D5` | `BAT54C` | diode | `SOT-23` | Populated | `C22466350` | [C22466350_dual_schottky_barrier_diode_common_cathode.pdf](../datasheets/C22466350_dual_schottky_barrier_diode_common_cathode.pdf) |
| `F1` | `500mA Hold` | fuse | `Fuse_1206_3216Metric` | Populated | `C561575` | [JK-NSMD050_Polymeric_PTC_Resettable_Fuse_6V_500mA_Surface_Mount_1206.pdf](../datasheets/JK-NSMD050_Polymeric_PTC_Resettable_Fuse_6V_500mA_Surface_Mount_1206.pdf) |
| `FID1` | `Fiducial` | fiducial | `Fiducial_1mm_Mask2mm` | Populated | — | — |
| `FID2` | `Fiducial` | fiducial | `Fiducial_1mm_Mask2mm` | Populated | — | — |
| `FID3` | `Fiducial` | fiducial | `Fiducial_1mm_Mask2mm` | Populated | — | — |
| `FID4` | `Fiducial` | fiducial | `Fiducial_1mm_Mask2mm` | Populated | — | — |
| `J1` | `NC` | connector | `PinHeader_1x04_P2.54mm_Vertical` | Populated | — | — |
| `J2` | `USB2.0_16P` | connector | `USB_C_Receptacle_HCTL_HC-TYPE-C-16P-01A` | Populated | `C2894897` | [HC-TYPE-C-16P-01A_USB-C_(USB_TYPE-C)_Receptacle_Connector_16_Position_Surface_Mount_Right_Angle.pdf](../datasheets/HC-TYPE-C-16P-01A_USB-C_%28USB_TYPE-C%29_Receptacle_Connector_16_Position_Surface_Mount_Right_Angle.pdf) |
| `J3` | `Boot` | connector | `PinHeader_2x03_P2.54mm_Vertical` | Populated | — | — |
| `J4` | `Barrel` | connector | `BarrelJack_Horizontal` | DNP | — | — |
| `J5` | `CAN` | connector | `PinHeader_1x03_P2.54mm_Vertical` | DNP | — | — |
| `JP1` | `Cut if using AMS1117` | jumper | `SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm` | Populated | — | — |
| `JP3` | `SolderJumper_3_Bridged12` | jumper | `SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm` | Populated | — | — |
| `JP4` | `SolderJumper_2_Open` | jumper | `SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm` | Populated | — | — |
| `JP5` | `SolderJumper_2_Open` | jumper | `SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm` | Populated | — | — |
| `JP6` | `SolderJumper_2_Open` | jumper | `SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm` | Populated | — | — |
| `JP7` | `SolderJumper_3_Bridged12` | jumper | `SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm` | Populated | — | — |
| `JP8` | `Tin foil in fuse socket` | jumper | `SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm` | Populated | — | — |
| `R1` | `1k5` | resistor | `R_0402_1005Metric` | DNP | `C25867` | — |
| `R2` | `5k1` | resistor | `R_0402_1005Metric` | Populated | `C25905` | [0402WGF5101TCE_5.1kΩ_±1%_62.5mW_0402_Thick_Film_Resistor.pdf](../datasheets/0402WGF5101TCE_5.1k%CE%A9_%C2%B11%25_62.5mW_0402_Thick_Film_Resistor.pdf) |
| `R3` | `5k1` | resistor | `R_0402_1005Metric` | Populated | `C25905` | [0402WGF5101TCE_5.1kΩ_±1%_62.5mW_0402_Thick_Film_Resistor.pdf](../datasheets/0402WGF5101TCE_5.1k%CE%A9_%C2%B11%25_62.5mW_0402_Thick_Film_Resistor.pdf) |
| `R4` | `5k1` | resistor | `R_0402_1005Metric` | Populated | `C25905` | [0402WGF5101TCE_5.1kΩ_±1%_62.5mW_0402_Thick_Film_Resistor.pdf](../datasheets/0402WGF5101TCE_5.1k%CE%A9_%C2%B11%25_62.5mW_0402_Thick_Film_Resistor.pdf) |
| `R5` | `5k1` | resistor | `R_0402_1005Metric` | Populated | `C25905` | [0402WGF5101TCE_5.1kΩ_±1%_62.5mW_0402_Thick_Film_Resistor.pdf](../datasheets/0402WGF5101TCE_5.1k%CE%A9_%C2%B11%25_62.5mW_0402_Thick_Film_Resistor.pdf) |
| `R6` | `5k1` | resistor | `R_0402_1005Metric` | Populated | `C25905` | [0402WGF5101TCE_5.1kΩ_±1%_62.5mW_0402_Thick_Film_Resistor.pdf](../datasheets/0402WGF5101TCE_5.1k%CE%A9_%C2%B11%25_62.5mW_0402_Thick_Film_Resistor.pdf) |
| `R7` | `22k` | resistor | `R_0805_2012Metric` | Populated | `C17560` | [0805W8F2202T5E_22kΩ_±1%_125mW_0805_Thick_Film_Resistor.pdf](../datasheets/0805W8F2202T5E_22k%CE%A9_%C2%B11%25_125mW_0805_Thick_Film_Resistor.pdf) |
| `R8` | `5k1` | resistor | `R_0402_1005Metric` | DNP | `C25905` | [0402WGF5101TCE_5.1kΩ_±1%_62.5mW_0402_Thick_Film_Resistor.pdf](../datasheets/0402WGF5101TCE_5.1k%CE%A9_%C2%B11%25_62.5mW_0402_Thick_Film_Resistor.pdf) |
| `R9` | `22k` | resistor | `R_0805_2012Metric` | Populated | `C17560` | [0805W8F2202T5E_22kΩ_±1%_125mW_0805_Thick_Film_Resistor.pdf](../datasheets/0805W8F2202T5E_22k%CE%A9_%C2%B11%25_125mW_0805_Thick_Film_Resistor.pdf) |
| `R10` | `100k` | resistor | `R_0402_1005Metric` | DNP | `C25905` *(note: schematic LCSC property carries `C25905`)* | [0402WGF5101TCE_5.1kΩ_±1%_62.5mW_0402_Thick_Film_Resistor.pdf](../datasheets/0402WGF5101TCE_5.1k%CE%A9_%C2%B11%25_62.5mW_0402_Thick_Film_Resistor.pdf) |
| `R11` | `Rt` | resistor | `R_0805_2012Metric` | DNP | — | — |
| `R12` | `5k1` | resistor | `R_0402_1005Metric` | Populated | `C25905` | [0402WGF5101TCE_5.1kΩ_±1%_62.5mW_0402_Thick_Film_Resistor.pdf](../datasheets/0402WGF5101TCE_5.1k%CE%A9_%C2%B11%25_62.5mW_0402_Thick_Film_Resistor.pdf) |
| `R13` | `5k1` | resistor | `R_0402_1005Metric` | Populated | `C25905` | [0402WGF5101TCE_5.1kΩ_±1%_62.5mW_0402_Thick_Film_Resistor.pdf](../datasheets/0402WGF5101TCE_5.1k%CE%A9_%C2%B11%25_62.5mW_0402_Thick_Film_Resistor.pdf) |
| `R14` | `5k1` | resistor | `R_0402_1005Metric` | Populated | `C25905` | [0402WGF5101TCE_5.1kΩ_±1%_62.5mW_0402_Thick_Film_Resistor.pdf](../datasheets/0402WGF5101TCE_5.1k%CE%A9_%C2%B11%25_62.5mW_0402_Thick_Film_Resistor.pdf) |
| `R15` | `100k` | resistor | `R_0402_1005Metric` | Populated | `C25741` | [0402WGF1003TCE_100kΩ_±1%_62.5mW_0402_Thick_Film_Resistor.pdf](../datasheets/0402WGF1003TCE_100k%CE%A9_%C2%B11%25_62.5mW_0402_Thick_Film_Resistor.pdf) |
| `R16` | `68` | resistor | `R_0402_1005Metric` | Populated | — | — |
| `R17` | `68` | resistor | `R_0402_1005Metric` | Populated | — | — |
| `R18` | `5k1` | resistor | `R_0402_1005Metric` | Populated | `C25905` | [0402WGF5101TCE_5.1kΩ_±1%_62.5mW_0402_Thick_Film_Resistor.pdf](../datasheets/0402WGF5101TCE_5.1k%CE%A9_%C2%B11%25_62.5mW_0402_Thick_Film_Resistor.pdf) |
| `R19` | `5k1` | resistor | `R_0402_1005Metric` | Populated | `C25905` | [0402WGF5101TCE_5.1kΩ_±1%_62.5mW_0402_Thick_Film_Resistor.pdf](../datasheets/0402WGF5101TCE_5.1k%CE%A9_%C2%B11%25_62.5mW_0402_Thick_Film_Resistor.pdf) |
| `R20` | `5k1` | resistor | `R_0402_1005Metric` | Populated | `C25905` | [0402WGF5101TCE_5.1kΩ_±1%_62.5mW_0402_Thick_Film_Resistor.pdf](../datasheets/0402WGF5101TCE_5.1k%CE%A9_%C2%B11%25_62.5mW_0402_Thick_Film_Resistor.pdf) |
| `SW1` | `BTN` | switch | `SW_SPST_TL3342` | Populated | `C318884` | [TS-1187A-B-A-B_Tactile_Switch_SPST_160gf_1.5mm_5.1mm_x_5.1mm_Surface_Mount.pdf](../datasheets/TS-1187A-B-A-B_Tactile_Switch_SPST_160gf_1.5mm_5.1mm_x_5.1mm_Surface_Mount.pdf) |
| `SW2` | `RST` | switch | `SW_SPST_TL3342` | Populated | `C318884` | [TS-1187A-B-A-B_Tactile_Switch_SPST_160gf_1.5mm_5.1mm_x_5.1mm_Surface_Mount.pdf](../datasheets/TS-1187A-B-A-B_Tactile_Switch_SPST_160gf_1.5mm_5.1mm_x_5.1mm_Surface_Mount.pdf) |
| `TP1` | `VCC/2` | test_point | `TestPoint_Pad_D1.0mm` | DNP | — | — |
| `U1` | `PY32F071C1xU6` | ic | `QFN-48-1EP_6x6mm_P0.4mm_EP4.4x4.4mm` | Populated | `C7434410` | [PY32F071C1BU6TR_-40℃~+85℃_1.7V~5.5V_128KB_12bit_12bit_16KB_32_Bit_42_72MHz_ARM_Cortex-M0+.pdf](../datasheets/PY32F071C1BU6TR_-40%E2%84%83~%2B85%E2%84%83_1.7V~5.5V_128KB_12bit_12bit_16KB_32_Bit_42_72MHz_ARM_Cortex-M0%2B.pdf) ([V1.4](../datasheets/PY32F071_Datasheet_V1.4.pdf)) |
| `U2` | `MIC5504-3.3YM5` | ic | `SOT-23-5` | Populated | `C3021093` | [C3021093.pdf](../datasheets/C3021093.pdf) |
| `U3` | `AMS1117-5.0` | ic | `SOT-223-3_TabPin2` | DNP | `C347223` | [C347223_AMS1117-5.0_DNP.pdf](../datasheets/C347223_AMS1117-5.0_DNP.pdf) |
| `U4` | `SN65HVD230` | ic | `SOIC-8_3.9x4.9mm_P1.27mm` | DNP | `C12084` | [C12084_SN65HVD230_DNP.pdf](../datasheets/C12084_SN65HVD230_DNP.pdf) |
| `U5` | `SRV05-4` | ic | `SOT-23-6` | Populated | `C20615829` | [C20615829_ESD_Protection_Diodes_with_Low_Clamping_Voltage_SOT-23-6.pdf](../datasheets/C20615829_ESD_Protection_Diodes_with_Low_Clamping_Voltage_SOT-23-6.pdf) |
| `Y1` | `8MHz` | crystal | `Crystal_SMD_3225-4Pin_3.2x2.5mm` | Populated | `C5308002` | [TX32258M4DBDD2T_Crystal_8MHz_±10ppm_10pF_SMD3225-4P.pdf](../datasheets/TX32258M4DBDD2T_Crystal_8MHz_%C2%B110ppm_10pF_SMD3225-4P.pdf) |
| `Y2` | `32768Hz` | crystal | `Crystal_SMD_3215-2Pin_3.2x1.5mm` | DNP | `C32346` | [C32346_32768Hz_DNP.pdf](../datasheets/C32346_32768Hz_DNP.pdf) |

---

## 5. Complete Netlist (68 Nets)

| Net Name | Connected Pins |
|---|---|
| `+3V3` | `A1.4` (3V3), `C12.1`, `C18.1`, `D5.3`, `J3.2` (Pin_2), `JP3.3` (B), `JP7.3` (B), `R1.2`, `R14.2`, `R18.2`, `R19.2`, `R20.2`, `U2.5` (VOUT) |
| `+5V` | `A1.5` (+5V), `C6.1`, `C9.1`, `C10.1`, `C11.1`, `J3.6` (Pin_6), `JP1.2` (B), `JP3.1` (A), `JP6.2` (B), `R12.2`, `U2.1` (VIN), `U2.3` (EN) |
| `BOOT0` | `J3.3` (Pin_3), `R4.2`, `R15.2` |
| `CAN_H` | `J5.1` (Pin_1), `R11.1`, `U4.7` (CANH) |
| `CAN_L` | `J5.3` (Pin_3), `R11.2`, `U4.6` (CANL) |
| `CAN_RX` | `A1.23` (D8), `U1.45` (PB8), `U4.4` (R) |
| `CAN_TX` | `A1.24` (D9), `U1.46` (PB9), `U4.1` (D) |
| `D+` | `D5.2`, `J2.A6` (D+), `J2.B6` (D+), `R1.1`, `R17.1`, `U5.3` (IO2) |
| `D-` | `D5.1`, `J2.A7` (D-), `J2.B7` (D-), `R16.1`, `U5.1` (IO1) |
| `GND` | `A1.29` (GND), `A1.6` (GND), `A1.7` (GND), `C1.2`, `C2.2`, `C3.1`, `C4.2`, `C5.2`, `C6.2`, `C7.2`, `C8.2`, `C9.2`, `C10.2`, `C11.2`, `C12.2`, `C13.2`, `C14.2`, `C15.2`, `C16.1`, `C17.2`, `C18.2`, `D3.1` (K), `D4.1` (K), `J1.1` (Pin_1), `J2.A1` (GND), `J2.A12` (GND), `J2.B1` (GND), `J2.B12` (GND), `J2.S1` (SHIELD), `J3.5` (Pin_5), `J4.2`, `J4.MP` (MountPin), `J5.2` (Pin_2), `R2.2`, `R3.2`, `R15.1`, `R18.1`, `R19.1`, `SW1.2` (2), `SW2.1` (1), `U1.23` (VSS), `U1.35` (VSS), `U1.47` (VSS), `U1.49` (VSS), `U1.8` (VSSA), `U2.2` (GND), `U3.1` (GND), `U4.2` (GND), `U5.2` (VN), `Y1.2` (2), `Y1.4` (4) |
| `I2C1_SCL` | `A1.32` (SCL/A5), `R6.1`, `U1.21` (PB10) |
| `I2C1_SDA` | `A1.31` (SDA/A4), `R5.1`, `U1.22` (PB11) |
| `I2C2_SCL` | `A1.28` (D13), `D2.1` (K), `JP5.2` (B), `U1.26` (PB13) |
| `I2C2_SDA` | `A1.27` (D12), `JP4.2` (B), `R7.1`, `SW1.1` (1), `U1.27` (PB14) |
| `PA0` | `A1.9` (A0), `U1.10` (PA0) |
| `PA1` | `A1.10` (A1), `U1.11` (PA1) |
| `PA10` | `U1.31` (PA10) |
| `PA11` | `R16.2`, `U1.32` (PA11) |
| `PA12` | `R17.2`, `U1.33` (PA12) |
| `PA13` | `J1.3` (Pin_3), `U1.34` (PA13) |
| `PA14` | `J1.2` (Pin_2), `U1.37` (PA14) |
| `PA15` | `U1.38` (PA15) |
| `PA2` | `A1.11` (A2), `U1.12` (PA2) |
| `PA3` | `A1.12` (A3), `U1.13` (PA3) |
| `PA4` | `A1.13` (DAC_OUT1/A4), `JP4.1` (A), `U1.14` (PA4) |
| `PA5` | `A1.14` (DAC_OUT2/A5), `JP5.1` (A), `U1.15` (PA5) |
| `PA6` | `A1.30` (A6), `U1.16` (PA6) |
| `PA7` | `A1.1` (A7), `U1.17` (PA7) |
| `PA8` | `U1.29` (PA8) |
| `PA9` | `U1.30` (PA9) |
| `PB0` | `A1.15` (D0), `U1.18` (PB0) |
| `PB1` | `A1.16` (D1), `U1.19` (PB1) |
| `PB12` | `A1.25` (D10), `U1.25` (PB12) |
| `PB15` | `A1.26` (D11), `U1.28` (PB15) |
| `PB2` | `A1.17` (D2), `U1.20` (PB2) |
| `PB3` | `A1.18` (D3), `U1.39` (PB3) |
| `PB4` | `A1.19` (D4), `U1.40` (PB4) |
| `PB5` | `A1.20` (D5), `U1.41` (PB5) |
| `PB6` | `A1.21` (D6), `U1.42` (PB6) |
| `PB7` | `A1.22` (D7), `U1.43` (PB7) |
| `PC13` | `R8.1`, `U1.2` (PC13) |
| `PF5` | `U1.35` (PF5) |
| `PF6` | `U1.36` (PF6) |
| `RST` | `A1.3` (~{RESET}), `C16.2`, `R13.1`, `SW2.2` (2), `U1.7` (NRST) |
| `VBUS` | `F1.1`, `J2.A4` (VBUS), `J2.A9` (VBUS), `J2.B4` (VBUS), `J2.B9` (VBUS), `JP8.2` (B), `U5.5` (VP) |
| `VCC` | `A1.2` (IOREF), `C1.1`, `C2.1`, `C15.1`, `C17.1`, `J1.4` (Pin_4), `J3.1` (Pin_1), `J3.4` (Pin_4), `JP3.2` (C), `JP7.1` (A), `R5.2`, `R6.2`, `R7.2`, `R9.2`, `R10.2`, `R13.2`, `U1.24` (VCC), `U1.48` (VCC), `U4.3` (VCC) |
| `VIN` | `A1.8` (VIN), `C13.1`, `D1.1` (K), `U3.3` (VI) |
| `__unnamed_0` (`U1.PF0`) | `C4.1`, `U1.5` (PF0), `Y1.1` (1) |
| `__unnamed_1` (`U1.PF1`) | `C5.1`, `U1.6` (PF1), `Y1.3` (3) |
| `__unnamed_10` | `F1.2`, `JP1.1` (A), `JP8.1` (A) |
| `__unnamed_11` (`U1.PC14`) | `C7.1`, `U1.3` (PC14), `Y2.2` (2) |
| `__unnamed_12` (`U1.PC15`) | `C8.1`, `U1.4` (PC15), `Y2.1` (1) |
| `__unnamed_13` (`U1.VCCA`) | `C3.2`, `JP7.2` (C), `U1.9` (VCCA) |
| `__unnamed_14` | `D2.2` (A), `R9.1` |
| `__unnamed_15` | `D1.2` (A), `J4.1` |
| `__unnamed_16` (`U4.Vref`) | `TP1.1` (1), `U4.5` (Vref) |
| `__unnamed_17` (`U4.Rs`) | `R8.2`, `R10.1`, `U4.8` (Rs) |
| `__unnamed_18` | `J2.A5` (CC1), `R2.1` |
| `__unnamed_19` | `J2.A8` (SBU1) |
| `__unnamed_2` | `D4.2` (A), `R14.1`, `R20.1` |
| `__unnamed_20` | `J2.B8` (SBU2) |
| `__unnamed_3` (`U1.PF8-BOOT0`) | `R4.1`, `U1.44` (PF8-BOOT0) |
| `__unnamed_4` | `U2.4` (NC) |
| `__unnamed_5` | `J2.B5` (CC2), `R3.1` |
| `__unnamed_6` | `D3.2` (A), `R12.1` |
| `__unnamed_7` (`U3.VO`) | `C14.1`, `JP6.1` (A), `U3.2` (VO) |
| `__unnamed_8` (`U5.IO3`) | `U5.4` (IO3) |
| `__unnamed_9` (`U5.IO4`) | `U5.6` (IO4) |

---

## 6. Schematic Notes & Known Discrepancies

1. **`U1` Embedded Symbol Pin Numbering:** The embedded `MCU_ST_STM32F0:STM32F071CBUx` library symbol omits pin `1` (`PF9` per [`PY32F071_Datasheet_V1.4.pdf`](../datasheets/PY32F071_Datasheet_V1.4.pdf) p. 30, Fig. 3-6) and defines pin `35` twice (`35: PF5` on net `PF5`, and `35: VSS` on net `GND`). Per the datasheet QFN-48 pinout, pin `35` is `PF5` and the exposed thermal pad (`49`) is `VSS`/`GND`.
2. **Schematic Text Note vs. Jumper Refdes:** A schematic text note reads *"Cut JP2 and short JP8 if mounting and using AMS1117. USB VBUS and barrel jack are exclusive"*, whereas the actual schematic jumpers are `JP1` (value `"Cut if using AMS1117"`, bridged from `F1.2` to `+5V`) and `JP6` (open from `U3.VO` to `+5V`). There is no `JP2`, and `JP8` (value `"Tin foil in fuse socket"`) bypasses `F1`.
3. **Power Symbol Reuse:** `VCC` power symbols in the schematic instantiate `power:+3V3` with the `Value` property overridden to `VCC` (`VCC` is a separate net from `+3V3`, selected by `JP3`).
4. **No Local `VBUS` Decoupling:** `VBUS` feeds `F1` and `JP1` without a capacitor before `+5V` (`C9`/`C10`/`C11`).
5. **`R10` LCSC Property Mismatch:** `R10` (100 kΩ, DNP) carries `LCSC = C25905` (the 5.1 kΩ part code) in the schematic symbol properties.
