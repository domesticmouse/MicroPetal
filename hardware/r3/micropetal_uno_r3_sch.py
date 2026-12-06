#!/usr/bin/env python3
"""Generate a clean, wired single-sheet A3 KiCad 10 schematic for MicroPetal Uno Rev R3."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
_SCH_SCRIPTS_DIR = (
    _REPO_ROOT / ".agents" / "skills" / "kicad-schematic-layout" / "scripts"
)
if str(_SCH_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCH_SCRIPTS_DIR))

import sch_builder as sb

_R3_DIR = Path(__file__).resolve().parent
_DEFAULT_NET_PATH = _R3_DIR / "micropetal_uno_r3.net"
_DEFAULT_SCH_PATH = _R3_DIR / "micropetal_uno_r3.kicad_sch"

_PY32_LIB_ID = "MCU_Puya_PY32:PY32F071C1xU6"
_UNO_LIB_ID = "MicroPetal:Arduino_UNO_R3"
_TPS2116_LIB_ID = "MicroPetal:TPS2116DRL"


def _build_py32f071_symbol() -> tuple[list[object], dict[int, list[sb.PinDef]]]:
    """Construct the 49-pin KiCad 10 embedded symbol for PY32F071C1xU6 (QFN-48+EP)."""
    # Pin coordinates are on the 2.54 mm grid in Y-up symbol space.
    # Rectangular body spans X=[-15.24, +15.24], Y=[-43.18, +43.18].
    pin_specs: list[tuple[int, str, str, float, float, int]] = [
        # Top power pins (angle=270, pointing down into body)
        (24, "VCC", "power_in", -7.62, 45.72, 270),
        (48, "VCC", "power_in", -2.54, 45.72, 270),
        (9, "VCCA", "power_in", 7.62, 45.72, 270),
        # Bottom ground pins (angle=90, pointing up into body)
        (8, "VSSA", "power_in", -7.62, -45.72, 90),
        (23, "VSS", "power_in", -2.54, -45.72, 90),
        (47, "VSS", "power_in", 2.54, -45.72, 90),
        (49, "VSS_EP", "power_in", 7.62, -45.72, 90),
        # Left pins (angle=0, pointing right into body)
        (7, "NRST", "input", -17.78, 40.64, 0),
        (44, "PF8-BOOT0", "input", -17.78, 35.56, 0),
        (5, "PF0", "bidirectional", -17.78, 27.94, 0),
        (6, "PF1", "bidirectional", -17.78, 22.86, 0),
        (3, "PC14", "bidirectional", -17.78, 0.00, 0),
        (4, "PC15", "bidirectional", -17.78, -5.08, 0),
        (32, "PA11", "bidirectional", -17.78, -11.43, 0),
        (33, "PA12", "bidirectional", -17.78, -13.97, 0),
        (34, "PA13", "bidirectional", -17.78, -16.51, 0),
        (37, "PA14", "bidirectional", -17.78, -19.05, 0),
        (1, "PF9", "bidirectional", -17.78, -22.86, 0),
        (2, "PC13", "bidirectional", -17.78, -25.40, 0),
        (29, "PA8", "bidirectional", -17.78, -27.94, 0),
        (30, "PA9", "bidirectional", -17.78, -30.48, 0),
        (31, "PA10", "bidirectional", -17.78, -33.02, 0),
        (35, "PF5", "bidirectional", -17.78, -35.56, 0),
        (36, "PF6", "bidirectional", -17.78, -38.10, 0),
        (38, "PA15", "bidirectional", -17.78, -40.64, 0),
        # Right pins (angle=180, pointing left into body)
        (10, "PA0", "bidirectional", 17.78, 40.64, 180),
        (11, "PA1", "bidirectional", 17.78, 38.10, 180),
        (12, "PA2", "bidirectional", 17.78, 35.56, 180),
        (13, "PA3", "bidirectional", 17.78, 33.02, 180),
        (14, "PA4", "bidirectional", 17.78, 30.48, 180),
        (15, "PA5", "bidirectional", 17.78, 27.94, 180),
        (16, "PA6", "bidirectional", 17.78, 25.40, 180),
        (17, "PA7", "bidirectional", 17.78, 22.86, 180),
        (18, "PB0", "bidirectional", 17.78, 15.24, 180),
        (19, "PB1", "bidirectional", 17.78, 12.70, 180),
        (20, "PB2", "bidirectional", 17.78, 10.16, 180),
        (39, "PB3", "bidirectional", 17.78, 7.62, 180),
        (40, "PB4", "bidirectional", 17.78, 5.08, 180),
        (41, "PB5", "bidirectional", 17.78, 2.54, 180),
        (42, "PB6", "bidirectional", 17.78, 0.00, 180),
        (43, "PB7", "bidirectional", 17.78, -2.54, 180),
        (45, "PB8", "bidirectional", 17.78, -5.08, 180),
        (46, "PB9", "bidirectional", 17.78, -7.62, 180),
        (25, "PB12", "bidirectional", 17.78, -10.16, 180),
        (28, "PB15", "bidirectional", 17.78, -12.70, 180),
        (21, "PB10", "bidirectional", 17.78, -20.32, 180),
        (22, "PB11", "bidirectional", 17.78, -22.86, 180),
        (26, "PB13", "bidirectional", 17.78, -25.40, 180),
        (27, "PB14", "bidirectional", 17.78, -27.94, 180),
    ]

    pin_nodes: list[object] = []
    pin_defs: list[sb.PinDef] = []
    for num, name, ptype, px, py, pang in pin_specs:
        pin_nodes.append(
            [
                "pin",
                ptype,
                "line",
                ["at", f"{px:g}", f"{py:g}", str(pang)],
                ["length", "2.54"],
                ["name", sb.Quoted(name), sb._make_effects(size=1.27)],
                ["number", sb.Quoted(str(num)), sb._make_effects(size=1.27)],
            ]
        )
        pin_defs.append(
            sb.PinDef(
                number=str(num),
                name=name,
                x=px,
                y=py,
                angle=float(pang),
                unit=1,
                pin_type=ptype,
            )
        )

    sym_sexp: list[object] = [
        "symbol",
        sb.Quoted(_PY32_LIB_ID),
        ["exclude_from_sim", "no"],
        ["in_bom", "yes"],
        ["on_board", "yes"],
        ["in_pos_files", "yes"],
        ["duplicate_pin_numbers_are_jumpers", "no"],
        sb._prop_sexp("Reference", "U", -15.24, 44.45, justify="left"),
        sb._prop_sexp("Value", "PY32F071C1xU6", 15.24, 44.45, justify="right"),
        sb._prop_sexp(
            "Footprint",
            "Package_DFN_QFN:QFN-48-1EP_6x6mm_P0.4mm_EP4.4x4.4mm",
            0,
            0,
            hide=True,
        ),
        sb._prop_sexp("Datasheet", "", 0, 0, hide=True),
        sb._prop_sexp(
            "Description",
            "Puya PY32F071C1BU6 ARM Cortex-M0+ 72MHz USB MCU, QFN-48+EP",
            0,
            0,
            hide=True,
        ),
        [
            "symbol",
            sb.Quoted("PY32F071C1xU6_0_1"),
            [
                "rectangle",
                ["start", "-15.24", "-43.18"],
                ["end", "15.24", "43.18"],
                ["stroke", ["width", "0.254"], ["type", "default"]],
                ["fill", ["type", "background"]],
            ],
        ],
        [
            "symbol",
            sb.Quoted("PY32F071C1xU6_1_1"),
            *pin_nodes,
        ],
        ["embedded_fonts", "no"],
    ]
    return sym_sexp, {1: pin_defs}


def _build_arduino_uno_symbol(
    symbol_dir: Path,
) -> tuple[list[object], dict[int, list[sb.PinDef]]]:
    """Customize stock `Arduino_UNO_R3` with passive power headers and active A6/A7."""
    raw_sym, _ = sb.load_kicad10_symbol(
        "MCU_Module", "Arduino_UNO_R3", symbol_dir=symbol_dir
    )
    sym = sb._deep_copy_sexp(raw_sym)
    sym[1] = sb.Quoted(_UNO_LIB_ID)

    pin_defs: list[sb.PinDef] = []
    for sub in sb._find_children(sym, "symbol"):
        for pin_node in sb._find_children(sub, "pin"):
            num_n = sb._find_child(pin_node, "number")
            name_n = sb._find_child(pin_node, "name")
            at_n = sb._find_child(pin_node, "at")
            if not num_n or not name_n or not at_n:
                continue
            pnum = str(num_n[1])
            if pnum == "1":
                pin_node[1] = "bidirectional"
                at_n[1] = "-12.7"
                at_n[2] = "-20.32"
                at_n[3] = "0"
                name_n[1] = sb.Quoted("A7")
                pin_node[:] = [
                    item
                    for item in pin_node
                    if not (isinstance(item, list) and item and item[0] == "hide")
                ]
            elif pnum in ("2", "4", "5"):
                pin_node[1] = "passive"
            elif pnum == "30":
                pin_node[1] = "bidirectional"
                name_n[1] = sb.Quoted("A6/AREF")

            pin_defs.append(
                sb.PinDef(
                    number=pnum,
                    name=str(name_n[1]),
                    x=float(at_n[1]),
                    y=float(at_n[2]),
                    angle=float(at_n[3]),
                    unit=1,
                    pin_type=str(pin_node[1]),
                )
            )
    return sym, {1: pin_defs}


def _build_tps2116_symbol(
    symbol_dir: Path,
) -> tuple[list[object], dict[int, list[sb.PinDef]]]:
    """Customize stock `TPS2116DRL` so stacked VOUT pin 7 is passive for clean ERC."""
    raw_sym, _ = sb.load_kicad10_symbol(
        "Power_Management", "TPS2116DRL", symbol_dir=symbol_dir
    )
    sym = sb._deep_copy_sexp(raw_sym)
    sym[1] = sb.Quoted(_TPS2116_LIB_ID)

    pin_defs: list[sb.PinDef] = []
    for sub in sb._find_children(sym, "symbol"):
        for pin_node in sb._find_children(sub, "pin"):
            num_n = sb._find_child(pin_node, "number")
            name_n = sb._find_child(pin_node, "name")
            at_n = sb._find_child(pin_node, "at")
            if not num_n or not name_n or not at_n:
                continue
            pnum = str(num_n[1])
            if pnum == "7":
                pin_node[1] = "passive"
            pin_defs.append(
                sb.PinDef(
                    number=pnum,
                    name=str(name_n[1]),
                    x=float(at_n[1]),
                    y=float(at_n[2]),
                    angle=float(at_n[3]),
                    unit=1,
                    pin_type=str(pin_node[1]),
                )
            )
    return sym, {1: pin_defs}


def _place_usb_c_zone(b: sb.SchematicBuilder) -> None:
    """Zone 1 (Top-Left): USB-C receptacle, CC pull-downs, ESD, 3.3V clamp, polyfuse."""
    b.section_box(
        "1. USB-C INTERFACE, ESD & POLY-FUSE",
        17.78,
        17.78,
        165.10,
        114.30,
    )

    b.place(
        "J2",
        33.02,
        58.42,
        ref_offset=(-7.62, -20.32),
        val_offset=(0.0, -20.32),
    )
    # J2 GND & Shield
    j2_gnd = b.pin("J2", "A1")
    j2_sh = b.pin("J2", "SH")
    b.wire(j2_sh, (j2_sh[0], 83.82), (j2_gnd[0], 83.82), j2_gnd)
    b.wire((j2_gnd[0], 83.82), (j2_gnd[0], 88.90))
    b.power("GND", j2_gnd[0], 88.90)

    b.no_connect(b.pin("J2", "A8"))
    b.no_connect(b.pin("J2", "B8"))

    # VBUS bus + PWR_FLAG + C19 + F1 -> VBUS_FUSED
    j2_vbus = b.pin("J2", "A4")
    b.wire(j2_vbus, (j2_vbus[0], 33.02), (96.52, 33.02))
    b.power("VBUS", 55.88, 27.94, pwr_flag=True, pwr_flag_offset=(7.62, 0.0))
    b.wire((55.88, 27.94), (55.88, 33.02))

    b.place(
        "C19",
        78.74,
        38.10,
        ref_offset=(2.54, -1.27),
        val_offset=(2.54, 1.27),
    )
    b.wire(b.pin("C19", 1), (78.74, 33.02))
    b.wire(b.pin("C19", 2), (78.74, 45.72))
    b.power("GND", 78.74, 45.72)

    b.place(
        "TP1",
        88.90,
        30.48,
        ref_offset=(0.0, -7.62),
        val_offset=(0.0, -5.59),
        ref_justify="center",
        val_justify="center",
    )
    b.wire(b.pin("TP1", 1), (88.90, 33.02))

    b.place(
        "F1",
        100.33,
        33.02,
        angle=90,
        ref_offset=(-2.54, -3.81),
        val_offset=(1.27, -3.81),
        ref_justify="right",
        val_justify="left",
    )
    b.wire(b.pin("F1", 2), (127.00, 33.02))
    b.label("VBUS_FUSED", 127.00, 33.02, justify="right bottom")

    # CC1 & CC2 5k1 pull-downs (below J2/D+/D- without overlapping)
    b.place(
        "R2",
        55.88,
        93.98,
        ref_offset=(-2.54, -1.27),
        val_offset=(-2.54, 1.27),
        ref_justify="right",
        val_justify="right",
    )
    b.place(
        "R3",
        66.04,
        93.98,
        ref_offset=(2.54, -1.27),
        val_offset=(2.54, 1.27),
    )
    b.wire_hv(b.pin("J2", "A5"), (55.88, 48.26))
    b.wire((55.88, 48.26), b.pin("R2", 1))
    b.wire(b.pin("R2", 2), (55.88, 101.60))
    b.power("GND", 55.88, 101.60)

    b.wire_hv(b.pin("J2", "B5"), (66.04, 50.80))
    b.wire((66.04, 50.80), b.pin("R3", 1))
    b.wire(b.pin("R3", 2), (66.04, 101.60))
    b.power("GND", 66.04, 101.60)

    # Differential D- and D+ lines
    dm_y = 58.42
    dp_y = 63.50
    b.wire(b.pin("J2", "A7"), b.pin("J2", "B7"))
    b.wire(b.pin("J2", "A6"), b.pin("J2", "B6"))

    # U5 SRV05-4 ESD array (flow-through: 1,6=D+, 3,4=D-, 2=GND, 5=VBUS)
    b.place(
        "U5",
        96.52,
        86.36,
        ref_offset=(-2.54, -10.16),
        val_offset=(-2.54, -7.62),
        ref_justify="right",
        val_justify="right",
    )
    b.wire(b.pin("U5", 5), (96.52, 71.12))
    b.power("VBUS", 96.52, 71.12)
    b.wire(b.pin("U5", 2), (96.52, 104.14))
    b.power("GND", 96.52, 104.14)

    b.wire_vh((73.66, dp_y), b.pin("U5", 1))
    b.wire_vh((78.74, dm_y), b.pin("U5", 3))
    b.wire(b.pin("U5", 4), (114.30, 83.82))
    b.wire(b.pin("U5", 6), (111.76, 88.90), (111.76, dp_y))

    # D5 BAT54C dual Schottky clamp to +3V3
    b.place(
        "D5",
        124.46,
        86.36,
        mirror="x",
        ref_offset=(0.0, 3.81),
        val_offset=(0.0, 6.35),
        ref_justify="center",
        val_justify="center",
    )
    b.wire(b.pin("D5", 3), (124.46, 76.20))
    b.power("+3V3", 124.46, 76.20)
    b.wire(b.pin("D5", 1), (114.30, 86.36), (114.30, dm_y))
    b.wire(b.pin("D5", 2), (132.08, dp_y))

    # Optional external D+ 1k5 pull-up (DNP)
    b.place(
        "R1",
        144.78,
        86.36,
        angle=180,
        ref_offset=(2.54, -1.27),
        val_offset=(2.54, 1.27),
    )
    b.wire(b.pin("R1", 2), (144.78, 78.74))
    b.power("+3V3", 144.78, 78.74)
    b.wire(b.pin("R1", 1), (144.78, 91.44), (132.08, 91.44), b.pin("D5", 2))

    # R16 / R17 47R USB series termination -> PA11 / PA12
    b.place(
        "R16",
        144.78,
        dm_y,
        angle=90,
        ref_offset=(-1.27, -2.54),
        val_offset=(1.27, -2.54),
        ref_justify="right",
        val_justify="left",
    )
    b.place(
        "R17",
        144.78,
        dp_y,
        angle=90,
        ref_offset=(-1.27, 2.54),
        val_offset=(1.27, 2.54),
        ref_justify="right",
        val_justify="left",
    )
    b.wire(b.pin("J2", "B7"), b.pin("R16", 1))
    b.wire(b.pin("J2", "B6"), b.pin("R17", 1))
    b.wire(b.pin("R16", 2), (160.02, dm_y))
    b.wire(b.pin("R17", 2), (160.02, dp_y))
    b.label("PA11", 160.02, dm_y, justify="right bottom")
    b.label("PA12", 160.02, dp_y, justify="right bottom")


def _place_power_tree_zone(b: sb.SchematicBuilder) -> None:
    """Zone 2 (Middle-Left): TPS2116DRLR USB/VIN mux, +5V rail, +3V3 LDO, CJ431 clamp, VCCA."""
    b.section_box(
        "2. POWER TREE (TPS2116DRLR MUX, +5V, +3V3 LDO, CLAMP & VCCA)",
        17.78,
        119.38,
        165.10,
        215.90,
    )

    # Row 2A: LDO_5V + VBUS_FUSED -> U7 (TPS2116DRLR) + C20 + R21-R23 -> +5V rail, caps, LED
    # Note: +5V is driven by U7.2 (power_out), so do NOT place PWR_FLAG on +5V.
    # VBUS_FUSED enters U7.6 (power_in) behind passive F1, so VBUS_FUSED carries PWR_FLAG.
    b.place(
        "U7",
        50.80,
        142.24,
        ref_offset=(0.0, -11.43),
        val_offset=(0.0, -8.89),
        ref_justify="center",
        val_justify="center",
    )
    # LDO_5V -> U7.3 (VIN1), U7.5 (MODE), R21.1, C22
    b.wire((20.32, 137.16), b.pin("U7", 3))
    b.label("LDO_5V", 20.32, 137.16, justify="left bottom")
    b.wire((29.21, 137.16), (29.21, 144.78), b.pin("U7", 5))
    b.place(
        "C22",
        25.40,
        129.54,
        angle=180,
        ref_offset=(2.54, -1.27),
        val_offset=(2.54, 1.27),
    )
    b.wire(b.pin("C22", 1), (25.40, 137.16))
    b.wire(b.pin("C22", 2), (27.94, 127.00))
    b.power("GND", 27.94, 127.00, angle=90, val_offset=(3.81, 0.0), val_justify="left")

    b.place(
        "R21",
        33.02,
        134.62,
        angle=90,
        ref_offset=(0.0, -2.54),
        val_offset=(0.0, 2.54),
        ref_justify="center",
        val_justify="center",
    )
    b.wire(b.pin("R21", 1), (29.21, 134.62), (29.21, 137.16))
    b.wire(b.pin("R21", 2), (38.10, 134.62), (38.10, 139.70), b.pin("U7", 4))

    b.place(
        "R22",
        38.10,
        154.94,
        ref_offset=(-2.54, -1.27),
        val_offset=(-2.54, 1.27),
        ref_justify="right",
        val_justify="right",
    )
    b.wire((38.10, 139.70), b.pin("R22", 1))
    b.wire(b.pin("R22", 2), (38.10, 161.29))
    b.power("GND", 38.10, 161.29)

    b.place(
        "R23",
        60.96,
        156.21,
        angle=270,
        ref_offset=(0.0, -2.54),
        val_offset=(0.0, 2.54),
        ref_justify="center",
        val_justify="center",
    )
    b.wire(b.pin("U7", 8), (64.77, 147.32), (64.77, 156.21), b.pin("R23", 1))
    b.wire(b.pin("R23", 2), (57.15, 156.21), (57.15, 151.13), (38.10, 151.13))

    # VBUS_FUSED -> PWR_FLAG + C20 + U7.6 (VIN2)
    b.wire((21.59, 147.32), b.pin("U7", 6))
    b.label("VBUS_FUSED", 21.59, 147.32, justify="left bottom")
    b.pwr_flag(25.40, 152.40)
    b.wire((25.40, 147.32), (25.40, 152.40))
    b.place(
        "C20",
        30.48,
        154.94,
        ref_offset=(-2.54, -1.27),
        val_offset=(-2.54, 1.27),
        ref_justify="right",
        val_justify="right",
    )
    b.wire(b.pin("C20", 1), (30.48, 147.32))
    b.wire(b.pin("C20", 2), (30.48, 161.29))
    b.power("GND", 30.48, 161.29)

    # U7.1 GND & U7.2/7 VOUT -> +5V rail
    b.wire(b.pin("U7", 1), (50.80, 156.21))
    b.power("GND", 50.80, 156.21)
    b.wire(b.pin("U7", 2), (66.04, 137.16), (66.04, 134.62), (124.46, 134.62))
    b.power("+5V", 66.04, 129.54)
    b.wire((66.04, 129.54), (66.04, 134.62))

    cap_5v_x = (76.20, 86.36, 96.52)
    for ref, cx in zip(("C9", "C10", "C11"), cap_5v_x, strict=True):
        b.place(
            ref,
            cx,
            142.24,
            ref_offset=(2.54, -1.27),
            val_offset=(2.54, 1.27),
        )
        b.wire(b.pin(ref, 1), (cx, 134.62))
        b.wire(b.pin(ref, 2), (cx, 147.32))
    b.wire((76.20, 147.32), (96.52, 147.32))
    b.wire((86.36, 147.32), (86.36, 152.40))
    b.power("GND", 86.36, 152.40)

    b.place("R12", 124.46, 139.70, ref_offset=(2.54, -1.27), val_offset=(2.54, 1.27))
    b.place(
        "D3",
        124.46,
        149.86,
        angle=90,
        ref_offset=(2.54, -1.27),
        val_offset=(2.54, 1.27),
    )
    b.wire(b.pin("R12", 1), (124.46, 134.62))
    b.wire(b.pin("R12", 2), b.pin("D3", 2))
    b.wire(b.pin("D3", 1), (124.46, 156.21))
    b.power("GND", 124.46, 156.21)

    # Row 2B: U2 MIC5504-3.3YM5, +3V3 caps, LED, and CJ431 active clamp
    b.place(
        "U2",
        48.26,
        172.72,
        ref_offset=(0.0, -10.16),
        val_offset=(0.0, -7.62),
        ref_justify="center",
        val_justify="center",
    )
    b.wire(b.pin("U2", 1), (33.02, 170.18), (33.02, 175.26), b.pin("U2", 3))
    b.wire((33.02, 170.18), (33.02, 165.10))
    b.power("+5V", 33.02, 165.10)
    b.wire(b.pin("U2", 2), (48.26, 185.42))
    b.power("GND", 48.26, 185.42)
    b.no_connect(b.pin("U2", 4))

    b.wire(b.pin("U2", 5), (144.78, 170.18))
    b.power("+3V3", 66.04, 165.10)
    b.wire((66.04, 165.10), (66.04, 170.18))

    for ref, cx in (("C12", 76.20), ("C18", 86.36)):
        b.place(ref, cx, 177.80, ref_offset=(1.27, -1.27), val_offset=(1.27, 1.27))
        b.wire(b.pin(ref, 1), (cx, 170.18))
        b.wire(b.pin(ref, 2), (cx, 185.42))
    b.wire((76.20, 185.42), (86.36, 185.42))
    b.wire((81.28, 185.42), (81.28, 189.23))
    b.power("GND", 81.28, 189.23)

    b.place("R14", 101.60, 175.26, ref_offset=(2.54, -1.27), val_offset=(2.54, 1.27))
    b.place(
        "D4",
        101.60,
        185.42,
        angle=90,
        ref_offset=(2.54, -1.27),
        val_offset=(2.54, 1.27),
    )
    b.wire(b.pin("R14", 1), (101.60, 170.18))
    b.wire(b.pin("R14", 2), b.pin("D4", 2))
    b.wire(b.pin("D4", 1), (101.60, 191.77))
    b.power("GND", 101.60, 191.77)

    # CJ431 Active 3.3V Shunt Clamp (R18, R19, R20, U6) — R18 senses CLAMP_K outside R20
    b.place(
        "R18",
        124.46,
        180.34,
        ref_offset=(-2.54, -1.27),
        val_offset=(-2.54, 1.27),
        ref_justify="right",
        val_justify="right",
    )
    b.place(
        "R19",
        124.46,
        190.50,
        ref_offset=(-2.54, -1.27),
        val_offset=(-2.54, 1.27),
        ref_justify="right",
        val_justify="right",
    )
    b.place("R20", 144.78, 173.99, ref_offset=(2.54, -1.27), val_offset=(2.54, 1.27))
    b.place(
        "U6",
        144.78,
        184.15,
        angle=90,
        ref_offset=(3.81, -1.27),
        val_offset=(3.81, 1.27),
    )
    b.wire(b.pin("R20", 1), (144.78, 170.18))
    b.wire(b.pin("R20", 2), b.pin("U6", 2))
    b.wire(b.pin("R18", 1), (124.46, 176.53), (144.78, 176.53))
    b.wire(b.pin("R18", 2), b.pin("R19", 1))
    b.wire(b.pin("R19", 2), (124.46, 195.58))
    b.power("GND", 124.46, 195.58)

    b.wire(b.pin("U6", 3), (144.78, 195.58))
    b.power("GND", 144.78, 195.58)
    b.wire(b.pin("U6", 1), (133.35, 184.15), (133.35, 185.42), (124.46, 185.42))

    # Row 2C: +5V -> FB1 -> VCCA + C3
    b.power("+5V", 25.40, 195.58)
    b.wire((25.40, 195.58), (25.40, 200.66), (33.02, 200.66))

    b.place(
        "FB1",
        35.56,
        200.66,
        angle=90,
        ref_offset=(0.0, -3.81),
        val_offset=(0.0, 2.54),
        ref_justify="center",
        val_justify="center",
    )
    b.wire(b.pin("FB1", 2), (81.28, 200.66))
    b.label("VCCA", 81.28, 200.66, justify="right bottom")
    b.pwr_flag(53.34, 195.58)
    b.wire((53.34, 195.58), (53.34, 200.66))

    b.place("C3", 66.04, 204.47, ref_offset=(2.54, -1.27), val_offset=(2.54, 1.27))
    b.wire(b.pin("C3", 1), (66.04, 200.66))
    b.wire(b.pin("C3", 2), (66.04, 208.28))
    b.power("GND", 66.04, 208.28)

    b.place(
        "TP4",
        73.66,
        198.12,
        ref_offset=(0.0, -7.62),
        val_offset=(0.0, -5.59),
        ref_justify="center",
        val_justify="center",
    )
    b.wire(b.pin("TP4", 1), (73.66, 200.66))


def _place_vin_ldo_zone(b: sb.SchematicBuilder) -> None:
    """Zone 3 (Bottom-Left): VIN barrel jack (J4 DNP), reverse diode, and LDL1117S50R (SMT populated)."""
    b.section_box(
        "3. VIN BARREL JACK (J4 DNP) & 5V LDO (LDL1117S50R -> LDO_5V)",
        17.78,
        219.71,
        165.10,
        276.86,
    )
    b.text(
        "TPS2116DRLR auto USB/VIN mux (LDO_5V >= 4.13V rise / 4.03V fall); 7-12V max VIN, 4.7uF 0603 C14",
        20.32,
        228.60,
        size=1.20,
    )

    b.place(
        "J4",
        30.48,
        251.46,
        ref_offset=(-5.08, -7.62),
        val_offset=(0.0, 6.35),
        ref_justify="left",
        val_justify="center",
    )
    b.wire(b.pin("J4", 3), (43.18, 251.46), (43.18, 254.00), b.pin("J4", 2))
    b.wire((43.18, 254.00), (43.18, 261.62))
    b.power("GND", 43.18, 261.62)

    b.place(
        "D1",
        53.34,
        248.92,
        angle=180,
        ref_offset=(0.0, -3.81),
        val_offset=(0.0, 2.54),
        ref_justify="center",
        val_justify="center",
    )
    b.wire(b.pin("J4", 1), b.pin("D1", 2))
    b.wire(b.pin("D1", 1), (88.90, 248.92))

    b.wire((60.96, 248.92), (60.96, 240.03))
    b.label("VIN", 60.96, 240.03, justify="left bottom")
    b.pwr_flag(68.58, 241.30)
    b.wire((68.58, 241.30), (68.58, 248.92))

    b.place("C13", 76.20, 256.54, ref_offset=(2.54, -1.27), val_offset=(2.54, 1.27))
    b.wire(b.pin("C13", 1), (76.20, 248.92))
    b.wire(b.pin("C13", 2), (76.20, 264.16))
    b.power("GND", 76.20, 264.16)

    b.place(
        "U3",
        96.52,
        248.92,
        ref_offset=(0.0, -6.35),
        val_offset=(0.0, -3.81),
        ref_justify="center",
        val_justify="center",
    )
    b.wire(b.pin("U3", 1), (96.52, 264.16))
    b.power("GND", 96.52, 264.16)

    b.place("C14", 116.84, 256.54, ref_offset=(2.54, -1.27), val_offset=(2.54, 1.27))
    b.wire(b.pin("C14", 1), (116.84, 248.92))
    b.wire(b.pin("C14", 2), (116.84, 264.16))
    b.power("GND", 116.84, 264.16)

    b.wire(b.pin("U3", 2), (144.78, 248.92))
    b.label("LDO_5V", 144.78, 248.92, justify="right bottom")

    b.place(
        "TP2",
        129.54,
        246.38,
        ref_offset=(0.0, -7.62),
        val_offset=(0.0, -5.59),
        ref_justify="center",
        val_justify="center",
    )
    b.wire(b.pin("TP2", 1), (129.54, 248.92))

    b.place(
        "TP3",
        132.08,
        259.08,
        ref_offset=(2.54, -3.81),
        val_offset=(2.54, -1.78),
        ref_justify="left",
        val_justify="left",
    )
    b.wire(b.pin("TP3", 1), (132.08, 264.16))
    b.power("GND", 132.08, 264.16)


def _place_mcu_zone(b: sb.SchematicBuilder) -> None:
    """Zone 4 (Top-Center): PY32F071 MCU core, decoupling, 24 MHz HSE & 32.768 kHz LSE."""
    b.section_box(
        "4. PY32F071 MCU CORE, CLOCKS & DECOUPLING",
        170.18,
        17.78,
        297.18,
        175.26,
    )

    b.place(
        "U1",
        241.30,
        99.06,
        ref_offset=(-16.51, -45.72),
        val_offset=(-16.51, -48.26),
        ref_justify="right",
        val_justify="right",
    )

    # Top +5V decoupling bank (C1, C2, C17) + U1.24/48 + VCCA (U1.9)
    b.wire((203.20, 33.02), (238.76, 33.02))
    b.power("+5V", 236.22, 27.94)
    b.wire((236.22, 27.94), (236.22, 33.02))
    b.wire(b.pin("U1", 24), (233.68, 33.02))
    b.wire(b.pin("U1", 48), (238.76, 33.02))

    for ref, cx in (("C1", 203.20), ("C2", 213.36), ("C17", 223.52)):
        b.place(ref, cx, 38.10, ref_offset=(2.54, -1.27), val_offset=(2.54, 1.27))
        b.wire(b.pin(ref, 1), (cx, 33.02))
        b.wire(b.pin(ref, 2), (cx, 44.45))
    b.wire((203.20, 44.45), (223.52, 44.45))
    b.wire((203.20, 44.45), (203.20, 48.26))
    b.power("GND", 203.20, 48.26)

    b.wire(b.pin("U1", 9), (248.92, 43.18))
    b.label("VCCA", 248.92, 43.18, justify="left bottom")

    # Bottom GND bus (U1.8, U1.23, U1.47, U1.49) + PWR_FLAG
    for pnum in (8, 23, 47, 49):
        px, py = b.pin("U1", pnum)
        b.wire((px, py), (px, 149.86))
    b.wire((233.68, 149.86), (248.92, 149.86))
    b.wire((241.30, 149.86), (241.30, 154.94))
    b.power("GND", 241.30, 154.94, pwr_flag=True, pwr_flag_offset=(7.62, 0.0))

    # Left side: NRST & BOOT0 labels
    for pnum, net in ((7, "RST"), (44, "PF8_BOOT0")):
        px, py = b.pin("U1", pnum)
        b.wire((px, py), (205.74, py))
        b.label(net, 205.74, py, justify="left bottom")

    # 24 MHz HSE crystal (Y1 + C4 + C5) directly wired to PF0/PF1
    b.place(
        "Y1",
        200.66,
        73.66,
        angle=270,
        ref_offset=(3.81, -3.81),
        val_offset=(3.81, 3.81),
    )
    b.wire(b.pin("Y1", 1), b.pin("U1", 5))
    b.wire(b.pin("Y1", 3), b.pin("U1", 6))

    b.place(
        "C4",
        187.96,
        68.58,
        angle=180,
        ref_offset=(-2.54, -1.27),
        val_offset=(-2.54, 1.27),
        ref_justify="right",
        val_justify="right",
    )
    b.wire(b.pin("C4", 1), (187.96, 71.12), b.pin("Y1", 1))
    b.wire(b.pin("C4", 2), (187.96, 62.23))
    b.power("GND", 187.96, 62.23, angle=180)

    b.place(
        "C5",
        187.96,
        78.74,
        ref_offset=(-2.54, -1.27),
        val_offset=(-2.54, 1.27),
        ref_justify="right",
        val_justify="right",
    )
    b.wire(b.pin("C5", 1), (187.96, 76.20), b.pin("Y1", 3))
    b.wire(b.pin("C5", 2), (187.96, 82.55), (194.31, 82.55))
    b.wire(b.pin("Y1", 2), (194.31, 73.66), (194.31, 85.09))
    b.power("GND", 194.31, 85.09)

    # Optional 32.768 kHz LSE crystal (Y2 + C7 + C8, DNP) directly wired to PC14/PC15
    b.place(
        "Y2",
        200.66,
        101.60,
        angle=90,
        ref_offset=(3.81, -3.81),
        val_offset=(3.81, 3.81),
    )
    b.wire(b.pin("Y2", 2), b.pin("U1", 3))
    b.wire(b.pin("Y2", 1), b.pin("U1", 4))

    b.place(
        "C7",
        187.96,
        96.52,
        angle=180,
        ref_offset=(-2.54, -1.27),
        val_offset=(-2.54, 1.27),
        ref_justify="right",
        val_justify="right",
    )
    b.wire(b.pin("C7", 1), (187.96, 99.06), b.pin("Y2", 2))
    b.wire(b.pin("C7", 2), (182.88, 93.98))
    b.power(
        "GND", 182.88, 93.98, angle=270, val_offset=(-3.81, 0.0), val_justify="right"
    )

    b.place(
        "C8",
        187.96,
        106.68,
        ref_offset=(-2.54, -1.27),
        val_offset=(-2.54, 1.27),
        ref_justify="right",
        val_justify="right",
    )
    b.wire(b.pin("C8", 1), (187.96, 104.14), b.pin("Y2", 1))
    b.wire(b.pin("C8", 2), (187.96, 111.76))
    b.power("GND", 187.96, 111.76)

    # USB / SWD / User Button left labels
    for pnum, net in ((32, "PA11"), (33, "PA12"), (34, "PA13"), (37, "PA14"), (29, "PA8")):
        px, py = b.pin("U1", pnum)
        b.wire((px, py), (208.28, py))
        b.label(net, 208.28, py, justify="left bottom")

    # Unused pins NC
    for pnum in (1, 2, 30, 31, 35, 36, 38):
        b.no_connect(b.pin("U1", pnum))

    # Right GPIO & I2C fan-out stubs
    right_labels = (
        (10, "PA0"),
        (11, "PA1"),
        (12, "PA2"),
        (13, "PA3"),
        (14, "PA4"),
        (15, "PA5"),
        (16, "PA6"),
        (17, "PA7"),
        (18, "PB0"),
        (19, "PB1"),
        (20, "PB2"),
        (39, "PB3"),
        (40, "PB4"),
        (41, "PB5"),
        (42, "PB6"),
        (43, "PB7"),
        (45, "PB8"),
        (46, "PB9"),
        (25, "PB12"),
        (28, "PB15"),
        (21, "I2C1_SCL"),
        (22, "I2C1_SDA"),
        (26, "I2C2_SCL"),
        (27, "I2C2_SDA"),
    )
    for pnum, net in right_labels:
        px, py = b.pin("U1", pnum)
        end_x = 274.32
        b.wire((px, py), (end_x, py))
        b.label(net, end_x, py, justify="right bottom")


def _place_debug_and_io_zone(b: sb.SchematicBuilder) -> None:
    """Zone 5 (Bottom-Center): SWD, BOOT button, reset circuit, user button & LED."""
    b.section_box(
        "5. SWD DEBUG, BOOT BUTTON, RESET & USER IO",
        170.18,
        180.34,
        294.64,
        276.86,
    )

    # J1 SWD header (pins exit right)
    b.place(
        "J1",
        187.96,
        205.74,
        angle=180,
        ref_offset=(-1.27, -7.62),
        val_offset=(5.08, -7.62),
        ref_justify="right",
        val_justify="left",
    )
    b.wire(b.pin("J1", 4), (200.66, 200.66), (200.66, 195.58))
    b.power("+5V", 200.66, 195.58)
    b.wire(b.pin("J1", 3), (208.28, 203.20))
    b.label("PA13", 208.28, 203.20, justify="right bottom")
    b.wire(b.pin("J1", 2), (208.28, 205.74))
    b.label("PA14", 208.28, 205.74, justify="right bottom")
    b.wire(b.pin("J1", 1), (200.66, 208.28), (200.66, 213.36))
    b.power("GND", 200.66, 213.36)

    # SW3 BOOT tactile button + BOOT0 R4/R15 network
    b.text(
        "Hold BOOT + tap RST for USB-HID ISP",
        175.26,
        231.14,
        size=1.15,
    )
    b.place(
        "SW3",
        193.04,
        246.38,
        ref_offset=(0.0, -5.08),
        val_offset=(0.0, 2.54),
        ref_justify="center",
        val_justify="center",
    )
    b.wire(b.pin("SW3", 1), (180.34, 246.38), (180.34, 240.03))
    b.power("+5V", 180.34, 240.03)

    b.place(
        "R15",
        180.34,
        265.43,
        ref_offset=(-2.54, -1.27),
        val_offset=(-2.54, 1.27),
        ref_justify="right",
        val_justify="right",
    )
    b.place(
        "R4",
        195.58,
        261.62,
        angle=270,
        ref_offset=(0.0, -2.54),
        val_offset=(0.0, 2.54),
        ref_justify="center",
        val_justify="center",
    )
    b.wire(
        b.pin("SW3", 2),
        (198.12, 254.00),
        (182.88, 254.00),
        (182.88, 261.62),
        b.pin("R4", 2),
    )
    b.wire((182.88, 261.62), (180.34, 261.62), b.pin("R15", 1))
    b.wire(b.pin("R15", 2), (180.34, 270.51))
    b.power("GND", 180.34, 270.51)
    b.wire(b.pin("R4", 1), (213.36, 261.62))
    b.label("PF8_BOOT0", 213.36, 261.62, justify="right bottom")

    # NRST: R13 pull-up, C16 debounce, SW2 reset switch
    b.place("R13", 242.57, 198.12, ref_offset=(2.54, -1.27), val_offset=(2.54, 1.27))
    b.wire(b.pin("R13", 1), (242.57, 190.50))
    b.power("+5V", 242.57, 190.50)
    b.wire(b.pin("R13", 2), (242.57, 205.74), (259.08, 205.74))
    b.label("RST", 259.08, 205.74, justify="right bottom")

    b.place(
        "SW2",
        237.49,
        213.36,
        ref_offset=(0.0, -5.08),
        val_offset=(0.0, 2.54),
        ref_justify="center",
        val_justify="center",
    )
    b.wire(b.pin("SW2", 2), (242.57, 205.74))
    b.place("C16", 252.73, 213.36, ref_offset=(2.54, -1.27), val_offset=(2.54, 1.27))
    b.wire(b.pin("C16", 1), (252.73, 205.74))
    b.wire(b.pin("SW2", 1), (232.41, 220.98), (252.73, 220.98), b.pin("C16", 2))
    b.wire((232.41, 220.98), (232.41, 224.79))
    b.power("GND", 232.41, 224.79)

    # User Button SW1 (PA8): R7 pull-up, C21 debounce
    b.place("R7", 242.57, 243.84, ref_offset=(2.54, -1.27), val_offset=(2.54, 1.27))
    b.wire(b.pin("R7", 1), (242.57, 236.22))
    b.power("+5V", 242.57, 236.22)
    b.wire(b.pin("R7", 2), (242.57, 251.46), (259.08, 251.46))
    b.label("PA8", 259.08, 251.46, justify="right bottom")

    b.place(
        "SW1",
        237.49,
        259.08,
        ref_offset=(0.0, -5.08),
        val_offset=(0.0, 2.54),
        ref_justify="center",
        val_justify="center",
    )
    b.wire(b.pin("SW1", 2), (242.57, 251.46))
    b.place("C21", 252.73, 259.08, ref_offset=(2.54, -1.27), val_offset=(2.54, 1.27))
    b.wire(b.pin("C21", 1), (252.73, 251.46))
    b.wire(b.pin("SW1", 1), (232.41, 266.70), (252.73, 266.70), b.pin("C21", 2))
    b.wire((232.41, 266.70), (232.41, 270.51))
    b.power("GND", 232.41, 270.51)

    # User LED D2 (D13 GREEN LED) + R9 (I2C2_SCL)
    b.place("R9", 274.32, 243.84, ref_offset=(2.54, -1.27), val_offset=(2.54, 1.27))
    b.place(
        "D2",
        274.32,
        254.00,
        angle=90,
        ref_offset=(2.54, -1.27),
        val_offset=(2.54, 1.27),
    )
    b.wire(b.pin("R9", 1), (274.32, 236.22))
    b.power("+5V", 274.32, 236.22)
    b.wire(b.pin("R9", 2), b.pin("D2", 2))
    b.wire(b.pin("D2", 1), (274.32, 264.16), (289.56, 264.16))
    b.label("I2C2_SCL", 289.56, 264.16, justify="right bottom")


def _place_arduino_zone(b: sb.SchematicBuilder) -> None:
    """Zone 6 (Top-Right): Arduino Uno R3 shield headers."""
    b.section_box(
        "6. ARDUINO UNO R3 SHIELD HEADERS",
        302.26,
        17.78,
        403.86,
        185.42,
    )

    b.place(
        "A1",
        353.06,
        99.06,
        ref_offset=(-10.16, -24.13),
        val_offset=(6.35, 27.94),
        ref_justify="left",
        val_justify="left",
    )

    # Top power pins: VIN (8), 3V3 (4), +5V (5)
    vin_pt = b.pin("A1", 8)
    b.wire(vin_pt, (vin_pt[0], 66.04), (337.82, 66.04))
    b.label("VIN", 337.82, 66.04, justify="left bottom")

    p3v3_pt = b.pin("A1", 4)
    b.wire(p3v3_pt, (p3v3_pt[0], 60.96), (347.98, 60.96), (347.98, 55.88))
    b.power("+3V3", 347.98, 55.88)

    p5v_pt = b.pin("A1", 5)
    b.wire(p5v_pt, (p5v_pt[0], 60.96), (363.22, 60.96), (363.22, 55.88))
    b.power("+5V", 363.22, 55.88)

    # Bottom GND pins: 29, 6, 7
    for pnum in (29, 6, 7):
        gx, gy = b.pin("A1", pnum)
        b.wire((gx, gy), (gx, 129.54))
    b.wire((350.52, 129.54), (355.60, 129.54))
    b.wire((353.06, 129.54), (353.06, 134.62))
    b.power("GND", 353.06, 134.62)

    # Left digital & A7 header pins
    left_map = (
        (15, "PB0"),
        (16, "PB1"),
        (17, "PB2"),
        (18, "PB3"),
        (19, "PB4"),
        (20, "PB5"),
        (21, "PB6"),
        (22, "PB7"),
        (23, "PB8"),
        (24, "PB9"),
        (25, "PB12"),
        (26, "PB15"),
        (27, "I2C2_SDA"),
        (28, "I2C2_SCL"),
        (1, "PA7"),
    )
    for pnum, net in left_map:
        px, py = b.pin("A1", pnum)
        b.wire((px, py), (320.04, py))
        b.label(net, 320.04, py, justify="left bottom")

    # Right analog, reset, IOREF & I2C1 header pins
    rst_pt = b.pin("A1", 3)
    b.wire(rst_pt, (381.00, rst_pt[1]))
    b.label("RST", 381.00, rst_pt[1], justify="right bottom")

    ioref_pt = b.pin("A1", 2)
    b.wire(ioref_pt, (388.62, ioref_pt[1]), (388.62, 83.82))
    b.power("+5V", 388.62, 83.82)

    right_map = (
        (30, "PA6"),
        (9, "PA0"),
        (10, "PA1"),
        (11, "PA2"),
        (12, "PA3"),
        (13, "PA4"),
        (14, "PA5"),
        (31, "I2C1_SDA"),
        (32, "I2C1_SCL"),
    )
    for pnum, net in right_map:
        px, py = b.pin("A1", pnum)
        b.wire((px, py), (381.00, py))
        b.label(net, 381.00, py, justify="right bottom")


def _place_i2c_and_fiducials_zone(b: sb.SchematicBuilder) -> None:
    """Zone 7 (Mid-Right, above title block): I2C1 pull-ups & fiducials."""
    b.section_box(
        "7. I2C1 PULL-UPS & FIDUCIALS",
        302.26,
        190.50,
        403.86,
        241.30,
    )

    # I2C1 pull-ups (R5, R6)
    b.place("R5", 314.96, 212.09, ref_offset=(2.54, -1.27), val_offset=(2.54, 1.27))
    b.wire(b.pin("R5", 1), (314.96, 204.47))
    b.power("+5V", 314.96, 204.47)
    b.wire(b.pin("R5", 2), (314.96, 219.71), (326.39, 219.71))
    b.label("I2C1_SDA", 326.39, 219.71, justify="right bottom")

    b.place("R6", 335.28, 212.09, ref_offset=(2.54, -1.27), val_offset=(2.54, 1.27))
    b.wire(b.pin("R6", 1), (335.28, 204.47))
    b.power("+5V", 335.28, 204.47)
    b.wire(b.pin("R6", 2), (335.28, 219.71), (346.71, 219.71))
    b.label("I2C1_SCL", 346.71, 219.71, justify="right bottom")

    # Optical PCB fiducials (FID1..FID4)
    for idx, fx in enumerate((320.04, 340.36, 360.68, 381.00), start=1):
        b.place(
            f"FID{idx}",
            fx,
            231.14,
            ref_offset=(0.0, -3.81),
            val_offset=(0.0, 3.81),
            ref_justify="center",
            val_justify="center",
            val_size=1.016,
        )


def export_schematic_pdf(
    sch_path: Path,
    pdf_path: Path | None = None,
    *,
    kicad_cli: str | Path | None = None,
) -> Path:
    """Export a `.kicad_sch` file to PDF using `kicad-cli`."""
    sch = Path(sch_path).resolve()
    out_pdf = Path(pdf_path).resolve() if pdf_path else sch.with_suffix(".pdf")
    cli = Path(kicad_cli) if kicad_cli else sb._default_kicad_cli()
    env = os.environ.copy()
    env.setdefault("XDG_DATA_HOME", "/tmp/xdg_data")

    res = subprocess.run(
        [str(cli), "sch", "export", "pdf", "-o", str(out_pdf), str(sch)],
        capture_output=True,
        text=True,
        check=False,
        env=env,
    )
    if res.returncode != 0:
        raise RuntimeError(
            f"kicad-cli sch export pdf failed (rc={res.returncode}): {res.stderr}"
        )
    return out_pdf


def generate_r3_schematic(
    output_path: Path | None = None,
    parts_meta: dict[str, sb.PartMetadata] | None = None,
    net_path: Path = _DEFAULT_NET_PATH,
    *,
    export_pdf: bool = True,
) -> Path:
    """Build and write `micropetal_uno_r3.kicad_sch` (and optionally `.pdf`) on A3 paper."""
    out_sch = Path(output_path) if output_path else _DEFAULT_SCH_PATH
    meta = dict(
        parts_meta
        if parts_meta is not None
        else sb.load_netlist_parts_metadata(net_path)
    )

    if "A1" not in meta or "U1" not in meta:
        raise KeyError("Expected both A1 and U1 in MicroPetal Uno R3 parts metadata")

    # Route A1 and U7 to customized embedded symbols; U1 uses datasheet-accurate 49-pin symbol.
    meta["A1"].lib_id = _UNO_LIB_ID
    meta["U1"].lib_id = _PY32_LIB_ID
    meta["U7"].lib_id = _TPS2116_LIB_ID

    b = sb.SchematicBuilder(
        project_name="",
        parts_meta=meta,
        paper="A3",
        title="MicroPetal Uno Rev R3",
        date="2026-12-05",
        rev="R3",
        company="MicroPetal",
        comments={
            1: "MCU: PY32F071C1BU6 (QFN-48+EP), 24 MHz HSE, Active 3.3V Shunt Clamp",
            2: "Zero-jumper 5V system: TPS2116DRLR USB/VIN mux, LDL1117S50R (7-12V VIN), BOOT button",
        },
    )
    b._lib_symbols[_PY32_LIB_ID] = _build_py32f071_symbol()
    b._lib_symbols[_UNO_LIB_ID] = _build_arduino_uno_symbol(b.symbol_dir)
    b._lib_symbols[_TPS2116_LIB_ID] = _build_tps2116_symbol(b.symbol_dir)

    _place_usb_c_zone(b)
    _place_power_tree_zone(b)
    _place_vin_ldo_zone(b)
    _place_mcu_zone(b)
    _place_debug_and_io_zone(b)
    _place_arduino_zone(b)
    _place_i2c_and_fiducials_zone(b)

    written = b.write(out_sch)
    if export_pdf:
        export_schematic_pdf(written)
    return written


def main() -> int:
    """Generate and verify `micropetal_uno_r3.kicad_sch` against `micropetal_uno_r3.net`."""
    os.environ.setdefault("XDG_DATA_HOME", "/tmp/xdg_data")
    sch_path = generate_r3_schematic()
    sb.verify_schematic(sch_path, _DEFAULT_NET_PATH)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
