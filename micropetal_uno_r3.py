#!/usr/bin/env python3
"""MicroPetal Uno Rev R3 circuit definition in SKiDL.

Zero-jumper, 5 V-MCU MicroPetal Uno Rev R3 preserving full Arduino Uno R3
shield compatibility (+5V, +3V3, IOREF=5V, VIN, SDA/SCL, SPI, ADC/DAC) and
full native USB-C capability:
- MCU U1 (PY32F071C1xU6, QFN-48+EP): datasheet-accurate 49-pin symbol with
  Pin 1 = PF9, Pin 35 = PF5 only (duplicate VSS removed), Pin 49 = EP VSS.
- HSE Y1: 24 MHz (12 pF CL, <=50R ESR) with 18 pF C0G load capacitors (C4, C5)
  for PLL x2 (48 MHz USB) and x3 (72 MHz SYSCLK).
- USB-C VBUS: local 100 nF decoupling capacitor (C19) ahead of permanent
  500 mA polyfuse F1 (JP8 bypass removed) and U5 (SRV05-4) ESD protection.
- Fixed 5 V MCU & IOREF: VCC collapsed into +5V (JP3 removed), with active
  3.3 V shunt clamp (U6 CJ431 + R18/R19 + R20 4.7R damping) on +3V3 so D5
  (BAT54C) 5 V USB TX clamp current cannot pump +3V3 above 3.53 V. U2
  (MIC5504-3.3YM5) stays populated to power +3V3 for Uno shields (A1.4) and D5.
- Automatic USB / VIN power mux (JP1 & JP6 removed): U7 (TI TPS2116DRLR) +
  R21-R23 sense LDO_5V >= 4.13 V rise / 4.03 V fall in VIN-priority mode
  (MODE = LDO_5V) and cleanly isolate VBUS_FUSED (+ C20 1 uF 0805) from +5V
  when 7-12 V VIN feeds U3 (ST LDL1117S50R + D1 + C13 + 4.7 uF 0603 C14).
- VCCA safety: U1.9 (VCCA) fed from +5V via ferrite bead FB1 (600R@100MHz) +
  C3 (100 nF) so |VCC - VCCA| < 1 mV.
- Boot button SW3: replaces manual THT 2x3 J3 header + shunt (hold BOOT + tap
  RST, or hold BOOT while plugging USB-C, for Puya USB-HID ROM bootloader).
- A4/A5 contention jumpers (JP4, JP5) and CAN transceiver (U4) removed.
- Complete MPN, LCSC, JLCPCB_Class, and Silkscreen metadata on all parts.
"""

import builtins
import csv
import os
import re
from pathlib import Path

os.chdir(Path(__file__).resolve().parent)
os.environ.setdefault("XDG_DATA_HOME", "/tmp/xdg_data")
os.environ.setdefault("MPLCONFIGDIR", "/tmp/mpl_config")
if os.path.isdir("/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols"):
    _sym_dir = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols"
    os.environ.setdefault("KICAD_SYMBOL_DIR", _sym_dir)
    for _ver in (6, 7, 8, 9, 10):
        os.environ.setdefault(f"KICAD{_ver}_SYMBOL_DIR", _sym_dir)
if os.path.isdir("/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"):
    os.environ.setdefault(
        "KICAD10_FOOTPRINT_DIR",
        "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints",
    )

from skidl import (
    ERC,
    LIBRARY,
    POWER,
    SKIDL,
    TEMPLATE,
    Net,
    NetClass,
    Part,
    Pin,
    SchLib,
    SkidlPart,
    erc_assert,
    generate_netlist,
    generate_xml,
    subcircuit,
)
from skidl.pin import pin_types


def set_meta(
    part,
    *,
    mpn="",
    lcsc="",
    jlc_class="",
    silkscreen="",
    notes="",
    datasheet="",
    dnp=False,
    exclude_from_bom=False,
    exclude_from_pos=False,
):
    """Assign catalog, silkscreen, and assembly flags onto a SKiDL part."""
    if mpn:
        part.fields["MPN"] = mpn
    if lcsc:
        part.fields["LCSC"] = lcsc
    if jlc_class:
        part.fields["JLCPCB_Class"] = jlc_class
    if silkscreen:
        part.fields["Silkscreen"] = silkscreen
    if notes:
        part.fields["Notes"] = notes
    if datasheet:
        part.datasheet = datasheet

    if dnp:
        part.dnp = True
        part.exclude_from_bom = True
        part.exclude_from_pos_files = True
    else:
        if exclude_from_bom:
            part.exclude_from_bom = True
        if exclude_from_pos:
            part.exclude_from_pos_files = True
    return part


def make_py32f071_u1():
    """Build datasheet-verified 49-pin PY32F071C1xU6 QFN-48+EP MCU part."""
    mcu_lib = SchLib(name="MCU_Puya_PY32", tool=SKIDL)
    mcu_lib.filename = "MCU_Puya_PY32"

    tmpl = SkidlPart(
        name="PY32F071C1xU6",
        ref_prefix="U",
        dest=LIBRARY,
        value="PY32F071C1xU6",
        footprint="Package_DFN_QFN:QFN-48-1EP_6x6mm_P0.4mm_EP4.4x4.4mm",
        description="Puya PY32F071C1BU6 ARM Cortex-M0+ 72MHz USB MCU, QFN-48+EP",
    )

    # Pinout per PY32F071_Datasheet_V1.4.pdf p. 30 Fig. 3-6 (QFN-48 + EP).
    pin_defs = [
        (1, "PF9", pin_types.BIDIR),
        (2, "PC13", pin_types.BIDIR),
        (3, "PC14", pin_types.BIDIR),
        (4, "PC15", pin_types.BIDIR),
        (5, "PF0", pin_types.BIDIR),
        (6, "PF1", pin_types.BIDIR),
        (7, "NRST", pin_types.INPUT),
        (8, "VSSA", pin_types.PWRIN),
        (9, "VCCA", pin_types.PWRIN),
        (10, "PA0", pin_types.BIDIR),
        (11, "PA1", pin_types.BIDIR),
        (12, "PA2", pin_types.BIDIR),
        (13, "PA3", pin_types.BIDIR),
        (14, "PA4", pin_types.BIDIR),
        (15, "PA5", pin_types.BIDIR),
        (16, "PA6", pin_types.BIDIR),
        (17, "PA7", pin_types.BIDIR),
        (18, "PB0", pin_types.BIDIR),
        (19, "PB1", pin_types.BIDIR),
        (20, "PB2", pin_types.BIDIR),
        (21, "PB10", pin_types.BIDIR),
        (22, "PB11", pin_types.BIDIR),
        (23, "VSS", pin_types.PWRIN),
        (24, "VCC", pin_types.PWRIN),
        (25, "PB12", pin_types.BIDIR),
        (26, "PB13", pin_types.BIDIR),
        (27, "PB14", pin_types.BIDIR),
        (28, "PB15", pin_types.BIDIR),
        (29, "PA8", pin_types.BIDIR),
        (30, "PA9", pin_types.BIDIR),
        (31, "PA10", pin_types.BIDIR),
        (32, "PA11", pin_types.BIDIR),
        (33, "PA12", pin_types.BIDIR),
        (34, "PA13", pin_types.BIDIR),
        (35, "PF5", pin_types.BIDIR),
        (36, "PF6", pin_types.BIDIR),
        (37, "PA14", pin_types.BIDIR),
        (38, "PA15", pin_types.BIDIR),
        (39, "PB3", pin_types.BIDIR),
        (40, "PB4", pin_types.BIDIR),
        (41, "PB5", pin_types.BIDIR),
        (42, "PB6", pin_types.BIDIR),
        (43, "PB7", pin_types.BIDIR),
        (44, "PF8-BOOT0", pin_types.INPUT),
        (45, "PB8", pin_types.BIDIR),
        (46, "PB9", pin_types.BIDIR),
        (47, "VSS", pin_types.PWRIN),
        (48, "VCC", pin_types.PWRIN),
        (49, "VSS_EP", pin_types.PWRIN),
    ]
    for num, name, func in pin_defs:
        tmpl += Pin(num=num, name=name, func=func)

    mcu_lib += tmpl
    u1 = Part(mcu_lib, "PY32F071C1xU6", ref="U1", tag="u1_mcu")
    set_meta(
        u1,
        mpn="PY32F071C1BU6TR",
        lcsc="C7434410",
        jlc_class="Extended",
        notes=(
            "QFN-48+EP; place 4-9 tented 0.3mm GND thermal vias inside pad 49 "
            "during PCB layout"
        ),
    )
    return u1


@subcircuit
def usb_c_interface(vbus, vbus_fused, p3v3, pa11, pa12, gnd, usb_diff_cls):
    """USB-C 16-pin receptacle, CC pull-downs, ESD/VBUS bypass, clamp, and fuse."""
    d_pos = Net("D+")
    d_neg = Net("D-")
    d_pos.netclasses = usb_diff_cls
    d_neg.netclasses = usb_diff_cls

    cc1 = Net("USB_CC1")
    cc2 = Net("USB_CC2")

    j2 = Part(
        "Connector",
        "USB_C_Receptacle_USB2.0_16P",
        ref="J2",
        value="USB2.0_16P",
        footprint="Connector_USB:USB_C_Receptacle_HCTL_HC-TYPE-C-16P-01A",
        tag="j2_usbc",
    )
    set_meta(
        j2,
        mpn="HC-TYPE-C-16P-01A",
        lcsc="C2894897",
        jlc_class="Extended",
    )
    for pin_id in ("A4", "A9", "B4", "B9"):
        vbus += j2[pin_id]
    for pin_id in ("A1", "A12", "B1", "B12", "SH"):
        gnd += j2[pin_id]
    d_pos += j2["A6"], j2["B6"]
    d_neg += j2["A7"], j2["B7"]
    cc1 += j2["A5"]
    cc2 += j2["B5"]
    j2["A8"] += builtins.NC
    j2["B8"] += builtins.NC

    r_0402_5k1 = Part(
        "Device",
        "R_Small",
        dest=TEMPLATE,
        value="5k1",
        footprint="Resistor_SMD:R_0402_1005Metric",
    )
    set_meta(r_0402_5k1, mpn="0402WGF5101TCE", lcsc="C25905", jlc_class="Basic")

    r2 = r_0402_5k1(ref="R2", tag="r2_cc1")
    r3 = r_0402_5k1(ref="R3", tag="r3_cc2")
    cc1 & r2 & gnd
    cc2 & r3 & gnd

    # Local VBUS bypass right at J2/U5.5 ahead of F1 polyfuse.
    c19 = Part(
        "Device",
        "C_Small",
        ref="C19",
        value="100nF",
        footprint="Capacitor_SMD:C_0402_1005Metric",
        tag="c19_vbus",
    )
    set_meta(
        c19,
        mpn="CL05B104KB54PNC",
        lcsc="C307331",
        jlc_class="Basic",
        notes="Local VBUS decoupling ahead of F1 and adjacent to U5.5 (VP)",
    )
    vbus & c19 & gnd

    # SRV05-4 Option 1 flow-through: IO1/IO4 (1,6)=D+, VN (2)=GND, IO2/IO3 (3,4)=D-, VP (5)=VBUS.
    u5 = Part(
        "Power_Protection",
        "SRV05-4",
        ref="U5",
        value="SRV05-4",
        footprint="Package_TO_SOT_SMD:SOT-23-6",
        tag="u5_esd",
    )
    set_meta(u5, mpn="SRV05-4A", lcsc="C20615829", jlc_class="Preferred Extended")
    d_pos += u5[1], u5[6]
    gnd += u5[2]
    d_neg += u5[3], u5[4]
    vbus += u5[5]

    # Dual common-cathode Schottky diode clamping D+/D- to +3V3.
    d5 = Part(
        "Diode",
        "BAT54C",
        ref="D5",
        value="BAT54C",
        footprint="Package_TO_SOT_SMD:SOT-23",
        tag="d5_clamp",
    )
    set_meta(d5, mpn="BAT54C", lcsc="C22466350", jlc_class="Preferred Extended")
    d_neg += d5[1]
    d_pos += d5[2]
    p3v3 += d5[3]

    # USB series resistors (47R improves Z_DRV while bounding 5V TX clamp current).
    r_usb = Part(
        "Device",
        "R_Small",
        dest=TEMPLATE,
        value="47R",
        footprint="Resistor_SMD:R_0402_1005Metric",
    )
    set_meta(
        r_usb,
        mpn="0402WGF470JTCE",
        lcsc="C25118",
        jlc_class="Preferred Extended",
        notes=(
            "Tuned from Rev R2 68R for improved USB FS Z_DRV while limiting "
            "5V clamp current into U6"
        ),
    )
    r16 = r_usb(ref="R16", tag="r16_dm")
    r17 = r_usb(ref="R17", tag="r17_dp")
    d_neg & r16 & pa11
    d_pos & r17 & pa12

    # Optional external FS D+ pull-up (DNP; PY32F071 integrates D+ pull-up).
    r1 = Part(
        "Device",
        "R_Small",
        ref="R1",
        value="1k5",
        footprint="Resistor_SMD:R_0402_1005Metric",
        tag="r1_dp_pu",
    )
    set_meta(
        r1,
        mpn="0402WGF1501TCE",
        lcsc="C25867",
        jlc_class="Basic",
        dnp=True,
        notes="Optional external USB FS D+ pull-up (MCU has internal pull-up)",
    )
    d_pos & r1 & p3v3

    f1 = Part(
        "Device",
        "Polyfuse",
        ref="F1",
        value="500mA Hold",
        footprint="Fuse:Fuse_1206_3216Metric",
        tag="f1_polyfuse",
    )
    set_meta(f1, mpn="JK-NSMD050", lcsc="C561575", jlc_class="Extended")
    vbus & f1 & vbus_fused


@subcircuit
def power_supply(vbus_fused, vin, ldo_5v, p5v, p3v3, vcca, gnd):
    """5V/3.3V power tree, TPS2116DRLR USB/VIN mux, active 3.3V shunt clamp, VCCA filter."""
    c_0402_100n = Part(
        "Device",
        "C_Small",
        dest=TEMPLATE,
        value="100nF",
        footprint="Capacitor_SMD:C_0402_1005Metric",
    )
    set_meta(c_0402_100n, mpn="CL05B104KB54PNC", lcsc="C307331", jlc_class="Basic")

    c_0805_1u = Part(
        "Device",
        "C_Small",
        dest=TEMPLATE,
        value="1uF",
        footprint="Capacitor_SMD:C_0805_2012Metric",
    )
    set_meta(c_0805_1u, mpn="CL21B105KBFNNNE", lcsc="C28323", jlc_class="Basic")

    # Automatic USB/VIN priority power mux (TI TPS2116DRLR, VIN1=LDO_5V, VIN2=VBUS_FUSED):
    # - MODE = LDO_5V ensures VIN1 priority whenever PR1 >= VREF (1.0 V).
    # - R21 (10k), R22 (3k3), and R23 (100k ST->PR1) set 4.13 V rise / 4.03 V fall
    #   switching on LDO_5V, with true reverse-current blocking on both channels.
    mux_pr1 = Net("MUX_PR1")
    mux_st = Net("MUX_ST")

    u7 = Part(
        "Power_Management",
        "TPS2116DRL",
        ref="U7",
        value="TPS2116DRLR",
        footprint="Package_TO_SOT_SMD:SOT-583-8",
        tag="u7_pwr_mux",
    )
    set_meta(
        u7,
        mpn="TPS2116DRLR",
        lcsc="C3235557",
        jlc_class="Extended",
        notes=(
            "VIN-priority power mux (MODE=LDO_5V, PR1=4.13V rise / 4.03V fall); "
            "true reverse-current blocking"
        ),
    )
    # KiCad stock TPS2116DRL marks both VOUT pins (2 & 7) as PWROUT; keep pin 7 passive for ERC.
    u7[7].func = pin_types.PASSIVE
    gnd += u7[1]
    p5v += u7[2], u7[7]
    ldo_5v += u7[3], u7[5]
    mux_pr1 += u7[4]
    vbus_fused += u7[6]
    mux_st += u7[8]

    r21 = Part(
        "Device",
        "R_Small",
        ref="R21",
        value="10k",
        footprint="Resistor_SMD:R_0402_1005Metric",
        tag="r21_pr1_top",
    )
    set_meta(r21, mpn="0402WGF1002TCE", lcsc="C25744", jlc_class="Basic")
    ldo_5v & r21 & mux_pr1

    r22 = Part(
        "Device",
        "R_Small",
        ref="R22",
        value="3k3",
        footprint="Resistor_SMD:R_0402_1005Metric",
        tag="r22_pr1_bot",
    )
    set_meta(r22, mpn="0402WGF3301TCE", lcsc="C25890", jlc_class="Basic")
    mux_pr1 & r22 & gnd

    r23 = Part(
        "Device",
        "R_Small",
        ref="R23",
        value="100k",
        footprint="Resistor_SMD:R_0402_1005Metric",
        tag="r23_st_hyst",
    )
    set_meta(r23, mpn="0402WGF1003TCE", lcsc="C25741", jlc_class="Basic")
    mux_st & r23 & mux_pr1

    c20 = c_0805_1u(ref="C20", tag="c20_vbus_fused")
    set_meta(
        c20,
        notes="1uF 50V 0805 VBUS_FUSED input cap adjacent to U7.6 (VIN2)",
    )
    vbus_fused & c20 & gnd

    c22 = c_0805_1u(ref="C22", tag="c22_ldo_5v")
    set_meta(
        c22,
        notes="1uF 50V X7R 0805 LDO_5V input cap beside U7.3 (VIN1)",
    )
    ldo_5v & c22 & gnd

    # VIN barrel jack (J4 DNP/THT) & populated LDL1117S50R SMT LDO driving LDO_5V.
    vin_raw = Net("VIN_RAW")

    j4 = Part(
        "Connector",
        "Barrel_Jack_Switch",
        ref="J4",
        value="Barrel 7-12V",
        footprint="Connector_BarrelJack:BarrelJack_Horizontal",
        tag="j4_barrel",
    )
    set_meta(
        j4,
        jlc_class="Manual THT",
        silkscreen="7-12V MAX",
        notes="Auto USB/VIN switch (trips @ LDO_5V >= 4.13V); 7-12V max VIN",
        dnp=True,
    )
    vin_raw += j4[1]
    gnd += j4[2], j4[3]

    d1 = Part(
        "Diode",
        "1N4007",
        ref="D1",
        value="1N4007",
        footprint="Diode_SMD:D_SMA",
        tag="d1_vin_prot",
    )
    set_meta(d1, mpn="M7", lcsc="C95872", jlc_class="Basic")
    vin_raw & d1["A K"] & vin

    c13 = Part(
        "Device",
        "C_Small",
        ref="C13",
        value="10uF",
        footprint="Capacitor_SMD:C_1206_3216Metric",
        tag="c13_vin",
    )
    set_meta(c13, mpn="CL31A106KBHNNNE", lcsc="C13585", jlc_class="Basic")
    vin & c13 & gnd

    u3 = Part(
        "Regulator_Linear",
        "AMS1117-5.0",
        ref="U3",
        value="LDL1117S50R",
        footprint="Package_TO_SOT_SMD:SOT-223-3_TabPin2",
        tag="u3_ldo5v",
    )
    set_meta(
        u3,
        mpn="LDL1117S50R",
        lcsc="C970558",
        jlc_class="Extended",
        datasheet="https://datasheet.lcsc.com/datasheet/pdf/a589b115309d7d996b31faa71e6a252c.pdf?productCode=C970558",
        notes=(
            "5V 1.2A ceramic-stable LDO driving isolated LDO_5V rail; 7-12V max VIN; "
            "thermal limit ~500mA@7V / ~250mA@9V / ~145mA@12V"
        ),
    )
    vin += u3["VI"]
    gnd += u3["GND"]
    ldo_5v += u3["VO"]

    c14 = Part(
        "Device",
        "C_Small",
        ref="C14",
        value="4.7uF",
        footprint="Capacitor_SMD:C_0603_1608Metric",
        tag="c14_u3_out",
    )
    set_meta(
        c14,
        mpn="CL10A475KO8NNNC",
        lcsc="C19666",
        jlc_class="Basic",
        notes="4.7uF 16V X5R 0603 ceramic output cap on isolated LDO_5V",
    )
    ldo_5v & c14 & gnd

    # +5V decoupling and indicator LED.

    c9 = c_0402_100n(ref="C9", tag="c9_5v")
    c10 = c_0402_100n(ref="C10", tag="c10_5v")
    c11 = c_0805_1u(ref="C11", tag="c11_5v")
    p5v & (c9 | c10 | c11) & gnd

    r12 = Part(
        "Device",
        "R_Small",
        ref="R12",
        value="5k1",
        footprint="Resistor_SMD:R_0402_1005Metric",
        tag="r12_led5v",
    )
    set_meta(r12, mpn="0402WGF5101TCE", lcsc="C25905", jlc_class="Basic")

    d3 = Part(
        "Device",
        "LED",
        ref="D3",
        value="RED LED",
        footprint="LED_SMD:LED_0805_2012Metric",
        tag="d3_led5v",
    )
    set_meta(d3, mpn="NCD0805R1", lcsc="C84256", jlc_class="Basic", silkscreen="5V")
    p5v & r12 & d3["A K"] & gnd

    # 3.3 V LDO (MIC5504-3.3YM5) and +3V3 decoupling / indicator.
    u2 = Part(
        "Regulator_Linear",
        "MIC5504-3.3YM5",
        ref="U2",
        value="MIC5504-3.3YM5",
        footprint="Package_TO_SOT_SMD:SOT-23-5",
        tag="u2_ldo3v3",
    )
    set_meta(
        u2,
        mpn="TPMIC5504-3.3YM5",
        lcsc="C3021093",
        jlc_class="Extended",
        datasheet="https://datasheet.lcsc.com/datasheet/pdf/8107a61d4df8eddded04ee10f90958e9.pdf?productCode=C3021093",
    )
    p5v += u2["VIN"], u2["EN"]
    gnd += u2["GND"]
    u2["NC"] += builtins.NC
    p3v3 += u2["VOUT"]

    c12 = c_0805_1u(ref="C12", tag="c12_3v3")
    c18 = c_0805_1u(ref="C18", tag="c18_3v3")
    p3v3 & (c12 | c18) & gnd

    r14 = Part(
        "Device",
        "R_Small",
        ref="R14",
        value="2k",
        footprint="Resistor_SMD:R_0402_1005Metric",
        tag="r14_led3v3",
    )
    set_meta(r14, mpn="0402WGF2001TCE", lcsc="C4109", jlc_class="Basic")

    d4 = Part(
        "Device",
        "LED",
        ref="D4",
        value="RED LED",
        footprint="LED_SMD:LED_0805_2012Metric",
        tag="d4_led3v3",
    )
    set_meta(d4, mpn="NCD0805R1", lcsc="C84256", jlc_class="Basic", silkscreen="3V3")
    p3v3 & r14 & d4["A K"] & gnd

    # Active 3.3 V shunt clamp (CJ431) at 3.48 V nom to sink 5 V USB TX clamp current.
    clamp_k = Net("CLAMP_K")
    clamp_ref = Net("CLAMP_REF")

    u6 = Part(
        "Reference_Voltage",
        "TL432DBZ",
        ref="U6",
        value="CJ431",
        footprint="Package_TO_SOT_SMD:SOT-23",
        tag="u6_clamp431",
    )
    set_meta(
        u6,
        mpn="CJ431",
        lcsc="C3113",
        jlc_class="Basic",
        datasheet="https://datasheet.lcsc.com/datasheet/pdf/dca1b312f3e4467c9202db2f691d7926.pdf?productCode=C3113",
        notes=(
            "Active +3V3 shunt clamp @ 3.48V nom (3.44-3.53V) sinks 5V USB TX "
            "clamp current via D5; CJ431 SOT-23 pinout: 1=REF, 2=K, 3=A"
        ),
    )
    clamp_ref += u6[1]
    clamp_k += u6[2]
    gnd += u6[3]

    r20 = Part(
        "Device",
        "R_Small",
        ref="R20",
        value="4.7R",
        footprint="Resistor_SMD:R_0603_1608Metric",
        tag="r20_clamp_damp",
    )
    set_meta(
        r20,
        mpn="0603WAF470KT5E",
        lcsc="C23164",
        jlc_class="Basic",
        notes=(
            "Outside-the-loop cathode damping resistor (4.7R 0603 Basic) keeps "
            "U6 CJ431 unconditionally stable"
        ),
    )
    p3v3 & r20 & clamp_k

    r18 = Part(
        "Device",
        "R_Small",
        ref="R18",
        value="2k",
        footprint="Resistor_SMD:R_0402_1005Metric",
        tag="r18_clamp_top",
    )
    set_meta(r18, mpn="0402WGF2001TCE", lcsc="C4109", jlc_class="Basic")

    r19 = Part(
        "Device",
        "R_Small",
        ref="R19",
        value="5k1",
        footprint="Resistor_SMD:R_0402_1005Metric",
        tag="r19_clamp_bot",
    )
    set_meta(r19, mpn="0402WGF5101TCE", lcsc="C25905", jlc_class="Basic")

    clamp_k & r18 & clamp_ref & r19 & gnd

    # Feed VCCA directly from +5V through a ferrite bead so |VCC - VCCA| << 300 mV.
    fb1 = Part(
        "Device",
        "FerriteBead_Small",
        ref="FB1",
        value="600R@100MHz",
        footprint="Inductor_SMD:L_0603_1608Metric",
        tag="fb1_vcca",
    )
    set_meta(
        fb1,
        mpn="GZ1608D601TF",
        lcsc="C1002",
        jlc_class="Basic",
        notes=(
            "600R+-25%@100MHz, 0.45R max DCR, 200mA rated, ~80MHz R=X crossover, "
            "<=2.25mV VCCA drop; |VCC-VCCA| < 50mV"
        ),
    )
    p5v & fb1 & vcca


@subcircuit
def mcu_core(
    p5v,
    vcca,
    gnd,
    rst,
    boot0,
    pa_nets,
    pb_nets,
    i2c1_scl,
    i2c1_sda,
    i2c2_scl,
    i2c2_sda,
):
    """PY32F071 MCU, decoupling, 24 MHz HSE, optional 32.768 kHz LSE (DNP), reset, boot."""
    u1 = make_py32f071_u1()

    p5v += u1[24], u1[48]
    vcca += u1[9]
    gnd += u1[8], u1[23], u1[47], u1[49]

    c_0402_100n = Part(
        "Device",
        "C_Small",
        dest=TEMPLATE,
        value="100nF",
        footprint="Capacitor_SMD:C_0402_1005Metric",
    )
    set_meta(c_0402_100n, mpn="CL05B104KB54PNC", lcsc="C307331", jlc_class="Basic")

    c1 = c_0402_100n(ref="C1", tag="c1_vcc")
    c2 = c_0402_100n(ref="C2", tag="c2_vcc")
    c17 = Part(
        "Device",
        "C_Small",
        ref="C17",
        value="4.7uF",
        footprint="Capacitor_SMD:C_0603_1608Metric",
        tag="c17_vcc_bulk",
    )
    set_meta(c17, mpn="CL10A475KO8NNNC", lcsc="C19666", jlc_class="Basic")
    p5v & (c1 | c2 | c17) & gnd

    c3 = c_0402_100n(ref="C3", tag="c3_vcca")
    vcca & c3 & gnd

    # 24 MHz HSE crystal (<=50R ESR, 12 pF CL) + 18 pF C0G load caps.
    hse_in = Net("HSE_IN")
    hse_out = Net("HSE_OUT")
    hse_in += u1[5]
    hse_out += u1[6]

    y1 = Part(
        "Device",
        "Crystal_GND24_Small",
        ref="Y1",
        value="24MHz",
        footprint="Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
        tag="y1_hse",
    )
    set_meta(
        y1,
        mpn="X322524MOB4SI",
        lcsc="C70590",
        jlc_class="Extended",
        notes="24MHz 12pF 50R max ESR +-10ppm; PLL x2=48MHz USB, x3=72MHz SYSCLK",
    )
    hse_in += y1[1]
    hse_out += y1[3]
    gnd += y1[2], y1[4]

    c_hse = Part(
        "Device",
        "C_Small",
        dest=TEMPLATE,
        value="18pF",
        footprint="Capacitor_SMD:C_0402_1005Metric",
    )
    set_meta(
        c_hse,
        mpn="0402CG180J500NT",
        lcsc="C1549",
        jlc_class="Basic",
        notes="Matched to 12pF CL crystal (~3pF stray -> 12pF eff)",
    )
    c4 = c_hse(ref="C4", tag="c4_hse")
    c5 = c_hse(ref="C5", tag="c5_hse")
    hse_in & c4 & gnd
    hse_out & c5 & gnd

    # Optional 32.768 kHz LSE crystal (DNP).
    lse_in = Net("LSE_IN")
    lse_out = Net("LSE_OUT")
    lse_in += u1[3]
    lse_out += u1[4]

    y2 = Part(
        "Device",
        "Crystal_Small",
        ref="Y2",
        value="32.768kHz",
        footprint="Crystal:Crystal_SMD_3215-2Pin_3.2x1.5mm",
        tag="y2_lse",
    )
    set_meta(y2, mpn="Q13FC13500004", lcsc="C32346", jlc_class="Basic", dnp=True)
    lse_out += y2[1]
    lse_in += y2[2]

    c_lse = Part(
        "Device",
        "C_Small",
        dest=TEMPLATE,
        value="15pF",
        footprint="Capacitor_SMD:C_0402_1005Metric",
    )
    set_meta(c_lse, mpn="0402CG150J500NT", lcsc="C1548", jlc_class="Basic", dnp=True)
    c7 = c_lse(ref="C7", tag="c7_lse")
    c8 = c_lse(ref="C8", tag="c8_lse")
    lse_in & c7 & gnd
    lse_out & c8 & gnd

    # NRST pull-up & RC debounce.
    rst += u1[7]
    r13 = Part(
        "Device",
        "R_Small",
        ref="R13",
        value="5k1",
        footprint="Resistor_SMD:R_0402_1005Metric",
        tag="r13_nrst",
    )
    set_meta(r13, mpn="0402WGF5101TCE", lcsc="C25905", jlc_class="Basic")
    c16 = c_0402_100n(ref="C16", tag="c16_nrst")
    p5v & r13 & rst & c16 & gnd

    # BOOT0 series resistor & pull-down.
    pf8_boot0 = Net("PF8_BOOT0")
    pf8_boot0.drive = POWER
    pf8_boot0 += u1[44]
    r4 = Part(
        "Device",
        "R_Small",
        ref="R4",
        value="5k1",
        footprint="Resistor_SMD:R_0402_1005Metric",
        tag="r4_boot0",
    )
    set_meta(r4, mpn="0402WGF5101TCE", lcsc="C25905", jlc_class="Basic")

    r15 = Part(
        "Device",
        "R_Small",
        ref="R15",
        value="100k",
        footprint="Resistor_SMD:R_0402_1005Metric",
        tag="r15_boot0_pd",
    )
    set_meta(r15, mpn="0402WGF1003TCE", lcsc="C25741", jlc_class="Basic")
    pf8_boot0 & r4 & boot0 & r15 & gnd

    # Active GPIO connections.
    pa_pin_map = {
        0: 10,
        1: 11,
        2: 12,
        3: 13,
        4: 14,
        5: 15,
        6: 16,
        7: 17,
        8: 29,
        11: 32,
        12: 33,
        13: 34,
        14: 37,
    }
    for idx, pin_num in pa_pin_map.items():
        pa_nets[idx] += u1[pin_num]

    pb_pin_map = {
        0: 18,
        1: 19,
        2: 20,
        3: 39,
        4: 40,
        5: 41,
        6: 42,
        7: 43,
        8: 45,
        9: 46,
        12: 25,
        15: 28,
    }
    for idx, pin_num in pb_pin_map.items():
        pb_nets[idx] += u1[pin_num]

    i2c1_scl += u1[21]
    i2c1_sda += u1[22]
    i2c2_scl += u1[26]
    i2c2_sda += u1[27]

    # Intentionally unused pins: PF9(1), PC13(2), PA9(30), PA10(31),
    # PF5(35), PF6(36), PA15(38).
    for unused_pin in (1, 2, 30, 31, 35, 36, 38):
        u1[unused_pin] += builtins.NC

    return u1


@subcircuit
def debug_and_user_io(
    p5v,
    gnd,
    rst,
    boot0,
    pa8,
    pa13,
    pa14,
    i2c1_scl,
    i2c1_sda,
    i2c2_scl,
):
    """SWD header, BOOT button, reset circuit, user button, LED, I2C1 pull-ups."""
    j1 = Part(
        "Connector_Generic",
        "Conn_01x04",
        ref="J1",
        value="SWD",
        footprint="Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Horizontal",
        tag="j1_swd",
    )
    set_meta(
        j1,
        jlc_class="Manual THT",
        silkscreen="SWD 5V! 1:GND 2:CLK 3:DIO 4:5V",
        notes="Recessed left-edge 5V SWD right-angle header; requires 5V-tolerant SWD probe",
    )
    gnd += j1[1]
    pa14 += j1[2]
    pa13 += j1[3]
    p5v += j1[4]

    sw_t = Part(
        "Switch",
        "SW_Push",
        dest=TEMPLATE,
        footprint="Button_Switch_SMD:SW_SPST_TL3342",
    )
    set_meta(
        sw_t,
        mpn="TS-1187A-B-A-B",
        lcsc="C318884",
        jlc_class="Basic",
        notes="Place >=1.0mm inward from board edge during PCB layout",
    )
    sw1 = sw_t(ref="SW1", value="BTN", tag="sw1_btn")
    set_meta(sw1, silkscreen="BTN")
    gnd & sw1 & pa8

    sw2 = sw_t(ref="SW2", value="RST", tag="sw2_rst")
    set_meta(sw2, silkscreen="RST")
    gnd & sw2 & rst

    sw3 = sw_t(ref="SW3", value="BOOT", tag="sw3_boot")
    set_meta(
        sw3,
        silkscreen="BOOT",
        notes="Hold BOOT + tap RST (or plug USB) to enter Puya ROM USB-HID bootloader",
    )
    p5v & sw3 & boot0

    r7 = Part(
        "Device",
        "R_Small",
        ref="R7",
        value="100k",
        footprint="Resistor_SMD:R_0402_1005Metric",
        tag="r7_btn_pu",
    )
    set_meta(r7, mpn="0402WGF1003TCE", lcsc="C25741", jlc_class="Basic")
    c21 = Part(
        "Device",
        "C_Small",
        ref="C21",
        value="100nF",
        footprint="Capacitor_SMD:C_0402_1005Metric",
        tag="c21_btn",
    )
    set_meta(
        c21,
        mpn="CL05B104KB54PNC",
        lcsc="C307331",
        jlc_class="Basic",
        notes="SW1 hardware debounce capacitor (100k x 100nF = 10ms tau)",
    )
    p5v & r7 & pa8 & c21 & gnd

    # User LED D2 on PB13/D13: R9 at 2k2 for crisp visibility at 5V.
    r9 = Part(
        "Device",
        "R_Small",
        ref="R9",
        value="2k2",
        footprint="Resistor_SMD:R_0805_2012Metric",
        tag="r9_d2_led",
    )
    set_meta(
        r9,
        mpn="0805W8F2201T5E",
        lcsc="C17520",
        jlc_class="Basic",
        notes="Reduced from Rev R2 22k for clear visibility at 5V",
    )
    d2 = Part(
        "Device",
        "LED",
        ref="D2",
        value="GREEN LED",
        footprint="LED_SMD:LED_0805_2012Metric",
        tag="d2_user_led",
    )
    set_meta(d2, mpn="KT-0805G", lcsc="C2297", jlc_class="Basic", silkscreen="D13")
    p5v & r9 & d2["A K"] & i2c2_scl

    r_i2c = Part(
        "Device",
        "R_Small",
        dest=TEMPLATE,
        value="5k1",
        footprint="Resistor_SMD:R_0402_1005Metric",
    )
    set_meta(r_i2c, mpn="0402WGF5101TCE", lcsc="C25905", jlc_class="Basic")
    r5 = r_i2c(ref="R5", tag="r5_i2c1_sda")
    r6 = r_i2c(ref="R6", tag="r6_i2c1_scl")
    p5v & r5 & i2c1_sda
    p5v & r6 & i2c1_scl


@subcircuit
def arduino_headers(
    p3v3,
    p5v,
    vin,
    gnd,
    rst,
    pa_nets,
    pb_nets,
    i2c1_scl,
    i2c1_sda,
    i2c2_scl,
    i2c2_sda,
):
    """Arduino Uno R3 shield headers and optical PCB fiducials."""
    a1 = Part(
        "MCU_Module",
        "Arduino_UNO_R3",
        ref="A1",
        value="Arduino_UNO_R3",
        footprint="Module:Arduino_UNO_R3_WithMountingHoles",
        tag="a1_arduino",
    )
    set_meta(
        a1,
        jlc_class="Manual THT",
        notes=(
            "Rev R3 Uno R3 headers; IOREF=+5V, D0=PB0, D1=PB1, D2=PB2, "
            "A6=PA6 (pin 30), A7=PA7 (pin 1)"
        ),
    )

    # Align header electrical pin types with passive shield header behavior.
    a1[1].func = pin_types.BIDIR
    a1[2].func = pin_types.PASSIVE
    a1[4].func = pin_types.PASSIVE
    a1[5].func = pin_types.PASSIVE
    a1[30].func = pin_types.BIDIR

    a1_connections = {
        1: pa_nets[7],
        2: p5v,
        3: rst,
        4: p3v3,
        5: p5v,
        6: gnd,
        7: gnd,
        8: vin,
        9: pa_nets[0],
        10: pa_nets[1],
        11: pa_nets[2],
        12: pa_nets[3],
        13: pa_nets[4],
        14: pa_nets[5],
        15: pb_nets[0],
        16: pb_nets[1],
        17: pb_nets[2],
        18: pb_nets[3],
        19: pb_nets[4],
        20: pb_nets[5],
        21: pb_nets[6],
        22: pb_nets[7],
        23: pb_nets[8],
        24: pb_nets[9],
        25: pb_nets[12],
        26: pb_nets[15],
        27: i2c2_sda,
        28: i2c2_scl,
        29: gnd,
        30: pa_nets[6],
        31: i2c1_sda,
        32: i2c1_scl,
    }
    for pin_num, net in a1_connections.items():
        net += a1[pin_num]

    fid_t = Part(
        "Mechanical",
        "Fiducial",
        dest=TEMPLATE,
        value="Fiducial",
        footprint="Fiducial:Fiducial_1mm_Mask2mm",
    )
    for idx in range(1, 5):
        fid = fid_t(ref=f"FID{idx}", tag=f"fid{idx}")
        set_meta(
            fid,
            jlc_class="Fiducial",
            exclude_from_bom=True,
            exclude_from_pos=True,
        )


@subcircuit
def test_points(vbus, ldo_5v, gnd, vcca):
    """DNP 1.0 mm PTH validation test points (compatible with hand-soldered RH-5001 loops)."""
    tp_t = Part(
        "Connector",
        "TestPoint",
        dest=TEMPLATE,
        footprint="TestPoint:TestPoint_Loop_D2.50mm_Drill1.0mm",
    )
    set_meta(
        tp_t,
        mpn="RH-5001",
        lcsc="C5199801",
        jlc_class="Manual THT",
        notes="DNP 1.0mm PTH bench validation test point (optional RH-5001 loop on Unit #1 only)",
        dnp=True,
    )
    for ref, net, label, tag in (
        ("TP1", vbus, "VBUS", "tp1_vbus"),
        ("TP2", ldo_5v, "LDO_5V", "tp2_ldo_5v"),
        ("TP3", gnd, "GND", "tp3_gnd"),
        ("TP4", vcca, "VCCA", "tp4_vcca"),
    ):
        tp = tp_t(ref=ref, value=label, tag=tag)
        tp.fields["Silkscreen"] = label
        net += tp[1]


def _cap_uf(value_str: str) -> float:
    """Convert capacitor value string like '100nF' or '4.7uF' into uF."""
    val = value_str.strip().lower()
    if val.endswith("uf"):
        return float(val[:-2])
    if val.endswith("nf"):
        return float(val[:-2]) * 1e-3
    if val.endswith("pf"):
        return float(val[:-2]) * 1e-6
    raise ValueError(f"Unsupported capacitor value: {value_str!r}")


def _total_cap_uf(parts, target_nets) -> float:
    """Sum populated capacitor values (in uF) attached to any net in `target_nets`."""
    net_names = {n.name for n in target_nets}
    return sum(
        _cap_uf(p.value)
        for p in parts
        if p.ref.startswith("C")
        and not getattr(p, "dnp", False)
        and any(getattr(pin.net, "name", None) in net_names for pin in p.pins)
    )


def _natural_ref_key(ref: str) -> tuple[tuple[int, int | str], ...]:
    """Sort designators naturally (e.g., R1, R2, R10 instead of R1, R10, R2)."""
    return tuple(
        (0, int(tok)) if tok.isdigit() else (1, tok)
        for tok in re.split(r"(\d+)", ref.strip())
        if tok
    )


def generate_jlcpcb_bom(file_="jlcpcb_bom.csv", include_tht=False):
    """Export grouped JLCPCB PCBA BOM CSV (Comment,Designator,Footprint,LCSC Part #)."""
    groups = {}
    for part in builtins.default_circuit.parts:
        lcsc = part.fields.get("LCSC", "")
        jlc_class = part.fields.get("JLCPCB_Class", "")
        if (
            not lcsc
            or getattr(part, "dnp", False)
            or getattr(part, "exclude_from_bom", False)
        ):
            continue
        if not include_tht and "THT" in jlc_class:
            continue

        comment = part.value_to_str()
        footprint = getattr(part, "footprint", "").split(":")[-1]
        key = (comment, footprint, lcsc)
        groups.setdefault(key, []).append(part.ref)

    with open(file_, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.writer(csvfile, lineterminator="\n")
        writer.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (comment, footprint, lcsc), refs in sorted(
            groups.items(), key=lambda item: _natural_ref_key(item[1][0])
        ):
            sorted_refs = sorted(refs, key=_natural_ref_key)
            writer.writerow([comment, ", ".join(sorted_refs), footprint, lcsc])

    return len(groups)


def build_circuit():
    """Construct, check, and export the MicroPetal Uno Rev R3 circuit."""
    power_cls = NetClass("Power", priority=1, trace_width=0.5, clearance=0.2)
    usb_diff_cls = NetClass("USB_Diff", priority=2, trace_width=0.3, clearance=0.15)

    vbus = Net("VBUS")
    vbus_fused = Net("VBUS_FUSED")
    vin = Net("VIN")
    ldo_5v = Net("LDO_5V")
    p5v = Net("+5V")
    p3v3 = Net("+3V3")
    vcca = Net("VCCA")
    gnd = Net("GND")
    rst = Net("RST")
    boot0 = Net("BOOT0")

    for pwr_net in (vbus, vbus_fused, vin, ldo_5v, p5v, p3v3, vcca, gnd):
        pwr_net.netclasses = power_cls

    for drv_net in (vbus, vbus_fused, vin, ldo_5v, p5v, vcca, gnd, rst):
        drv_net.drive = POWER

    pa_nets = {idx: Net(f"PA{idx}") for idx in (0, 1, 2, 3, 4, 5, 6, 7, 8, 11, 12, 13, 14)}
    pb_nets = {idx: Net(f"PB{idx}") for idx in (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 12, 15)}

    i2c1_scl = Net("I2C1_SCL")
    i2c1_sda = Net("I2C1_SDA")
    i2c2_scl = Net("I2C2_SCL")
    i2c2_sda = Net("I2C2_SDA")

    usb_c_interface(
        vbus, vbus_fused, p3v3, pa_nets[11], pa_nets[12], gnd, usb_diff_cls, tag="usb"
    )
    power_supply(vbus_fused, vin, ldo_5v, p5v, p3v3, vcca, gnd, tag="pwr")
    u1 = mcu_core(
        p5v,
        vcca,
        gnd,
        rst,
        boot0,
        pa_nets,
        pb_nets,
        i2c1_scl,
        i2c1_sda,
        i2c2_scl,
        i2c2_sda,
        tag="mcu",
    )
    debug_and_user_io(
        p5v,
        gnd,
        rst,
        boot0,
        pa_nets[8],
        pa_nets[13],
        pa_nets[14],
        i2c1_scl,
        i2c1_sda,
        i2c2_scl,
        tag="io",
    )
    arduino_headers(
        p3v3,
        p5v,
        vin,
        gnd,
        rst,
        pa_nets,
        pb_nets,
        i2c1_scl,
        i2c1_sda,
        i2c2_scl,
        i2c2_sda,
        tag="hdr",
    )
    test_points(vbus, ldo_5v, gnd, vcca, tag="tp")

    u3 = next(p for p in builtins.default_circuit.parts if p.ref == "U3")
    u6 = next(p for p in builtins.default_circuit.parts if p.ref == "U6")
    u7 = next(p for p in builtins.default_circuit.parts if p.ref == "U7")
    c14 = next(p for p in builtins.default_circuit.parts if p.ref == "C14")
    c20 = next(p for p in builtins.default_circuit.parts if p.ref == "C20")
    c22 = next(p for p in builtins.default_circuit.parts if p.ref == "C22")
    r21 = next(p for p in builtins.default_circuit.parts if p.ref == "R21")
    r22 = next(p for p in builtins.default_circuit.parts if p.ref == "R22")
    r23 = next(p for p in builtins.default_circuit.parts if p.ref == "R23")
    r18 = next(p for p in builtins.default_circuit.parts if p.ref == "R18")
    r20 = next(p for p in builtins.default_circuit.parts if p.ref == "R20")
    sw1 = next(p for p in builtins.default_circuit.parts if p.ref == "SW1")
    r7 = next(p for p in builtins.default_circuit.parts if p.ref == "R7")
    c21 = next(p for p in builtins.default_circuit.parts if p.ref == "C21")
    # Sanity assertions verified during ERC().
    erc_assert("len(u1.pins) == 49", "U1 must have all 49 datasheet pins!")
    erc_assert("u1[1].net == builtins.NC", "U1 pin 1 (PF9) must be NC!")
    erc_assert("u1[35].net == builtins.NC", "U1 pin 35 (PF5) must be NC, not GND!")
    erc_assert("u1[49].net == gnd", "U1 pin 49 (exposed pad) must connect to GND!")
    erc_assert("len(vbus) == 8", "VBUS must include J2(x4), C19, U5.5, F1, TP1!")
    erc_assert("u1[9].net == vcca and len(vcca) == 4", "VCCA must feed U1.9+FB1+C3+TP4!")
    erc_assert(
        "all(any(p.ref == r and getattr(p, 'dnp', False) for p in builtins.default_circuit.parts) for r in ('TP1', 'TP2', 'TP3', 'TP4'))",
        "TP1-TP4 DNP validation test points must all be present!",
    )
    erc_assert(
        "next(p for p in builtins.default_circuit.parts if p.ref == 'TP1')[1].net == vbus "
        "and next(p for p in builtins.default_circuit.parts if p.ref == 'TP2')[1].net == ldo_5v "
        "and next(p for p in builtins.default_circuit.parts if p.ref == 'TP3')[1].net == gnd "
        "and next(p for p in builtins.default_circuit.parts if p.ref == 'TP4')[1].net == vcca",
        "TP1-TP4 must connect to VBUS, LDO_5V, GND, and VCCA respectively!",
    )
    erc_assert(
        "u6[2].net != p3v3 and u6[3].net == gnd",
        "U6 cathode must go through R20 and anode to GND!",
    )
    erc_assert(
        "r18[1].net == u6[2].net and r18[1].net != p3v3",
        "R18 pin 1 must sense CLAMP_K (U6.2), not +3V3, placing R20 outside U6 loop!",
    )
    erc_assert(
        "r20.value == '4.7R' and '0603' in r20.footprint",
        "R20 must be 4.7R 0603 (C23164)!",
    )
    erc_assert(
        "not any(p.ref in {'Q1', 'Q2', 'R24'} for p in builtins.default_circuit.parts)",
        "Discrete Q1/Q2/R24 mux parts must be removed in favor of TPS2116DRLR!",
    )
    erc_assert(
        "u3['VO'].net == ldo_5v and c14[1].net == ldo_5v",
        "U3 output and C14 must sit on isolated LDO_5V rail!",
    )
    erc_assert(
        "u7[1].net == gnd and u7[2].net == p5v and u7[7].net == p5v",
        "U7 GND (pin 1) must connect to GND and both VOUT pins (2, 7) to +5V!",
    )
    erc_assert(
        "u7[3].net == ldo_5v and u7[5].net == ldo_5v and u7[6].net == vbus_fused",
        "U7 must wire VIN1/MODE to LDO_5V and VIN2 to VBUS_FUSED!",
    )
    erc_assert("c20[1].net == vbus_fused", "C20 must decouple VBUS_FUSED near U7.6!")
    erc_assert(
        "not getattr(c22, 'dnp', False) and c22[1].net == ldo_5v and c22[2].net == gnd "
        "and c22.value == '1uF' and '0805' in c22.footprint",
        "C22 must be a populated 1uF 0805 capacitor on LDO_5V and GND beside U7.3!",
    )
    erc_assert(
        "not any(p.ref == 'C6' for p in builtins.default_circuit.parts)",
        "DNP C6 must be deleted in favor of populated C22 on LDO_5V!",
    )
    erc_assert(
        "_total_cap_uf(builtins.default_circuit.parts, (vbus, vbus_fused, p5v, vcca, p3v3)) < 10.0 "
        "and abs(_total_cap_uf(builtins.default_circuit.parts, (vbus, vbus_fused, p5v, vcca, p3v3)) - 9.3) < 1e-6",
        "Total populated USB-side capacitance must equal 9.3 uF (< 10.0 uF USB inrush limit)!",
    )
    erc_assert(
        "1.0 <= _total_cap_uf(builtins.default_circuit.parts, (ldo_5v,)) <= 22.0 "
        "and abs(_total_cap_uf(builtins.default_circuit.parts, (ldo_5v,)) - 5.7) < 1e-6",
        "Populated LDO_5V capacitance must equal 5.7 uF (within [1.0, 22.0] uF)!",
    )
    erc_assert(
        "u7[4].net == r21[2].net and u7[4].net == r22[1].net and u7[4].net == r23[2].net and u7[8].net == r23[1].net",
        "R21/R22/R23 hysteresis divider must connect to U7.4 (PR1) and U7.8 (ST)!",
    )
    erc_assert(
        "not any(p.ref in {'JP1', 'JP3', 'JP4', 'JP5', 'JP6', 'JP8', 'J3'} for p in builtins.default_circuit.parts)",
        "All solder jumpers and J3 header must be removed in zero-jumper Rev R3!",
    )
    erc_assert(
        "any(p.ref == 'SW3' for p in builtins.default_circuit.parts)",
        "BOOT button SW3 must be present!",
    )
    erc_assert(
        "not any(p.ref == 'U4' for p in builtins.default_circuit.parts)",
        "U4 CAN transceiver must be removed in Rev R3!",
    )
    erc_assert(
        "u1[29].net == pa_nets[8] and sw1[2].net == pa_nets[8] and r7[2].net == pa_nets[8] and c21[1].net == pa_nets[8] and c21[2].net == gnd",
        "SW1, R7, and C21 must wire to dedicated PA8 (U1.29) and GND!",
    )
    erc_assert(
        "r7.value == '100k' and '0402' in r7.footprint and c21.value == '100nF' and '0402' in c21.footprint",
        "R7 must be 100k 0402 and C21 must be 100nF 0402!",
    )
    erc_assert(
        "len(i2c2_sda) == 2",
        "I2C2_SDA must only connect U1.27 and A1.27!",
    )

    ERC()
    generate_netlist(file_="micropetal_uno_r3.net")
    generate_xml(file_="micropetal_uno_r3_bom.xml")
    bom_rows = generate_jlcpcb_bom(file_="jlcpcb_bom.csv", include_tht=False)

    from micropetal_uno_r3_sch import generate_r3_schematic, sb

    sch_path = generate_r3_schematic(
        parts_meta=sb.load_skidl_parts_metadata(), export_pdf=True
    )
    print(f"Generated schematic: {sch_path} & {sch_path.with_suffix('.pdf')}")

    parts = builtins.default_circuit.parts
    dnp_parts = [p for p in parts if getattr(p, "dnp", False)]
    tht_parts = [
        p
        for p in parts
        if not getattr(p, "dnp", False) and "THT" in p.fields.get("JLCPCB_Class", "")
    ]
    smt_parts = [
        p
        for p in parts
        if not getattr(p, "dnp", False)
        and not getattr(p, "exclude_from_bom", False)
        and "THT" not in p.fields.get("JLCPCB_Class", "")
    ]
    other_parts = [
        p
        for p in parts
        if not getattr(p, "dnp", False) and getattr(p, "exclude_from_bom", False)
    ]

    print(
        f"Rev R3 Summary: {len(parts)} total parts "
        f"({len(smt_parts)} populated SMT, {len(tht_parts)} Manual THT, "
        f"{len(other_parts)} jumpers/fiducials, {len(dnp_parts)} DNP), "
        f"{len(builtins.default_circuit.nets)} nets, {bom_rows} JLCPCB BOM rows."
    )
    # Keep locals referenced for static checkers while evaluating erc_assert strings.
    _ = (u1, u3, u6, u7, c14, c20, c22, r21, r22, r23, r18, r20, sw1, r7, c21)


if __name__ == "__main__":
    build_circuit()
