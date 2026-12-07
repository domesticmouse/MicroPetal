#!/usr/bin/env python3
"""Generate the KiCad 10 PCB for MicroPetal Uno Rev R3 from micropetal_uno_r3.net."""

from __future__ import annotations

import argparse
import json
import math
import os
import pathlib
import subprocess
import sys
import tempfile
from collections.abc import Sequence
from dataclasses import dataclass

KICAD_PYTHON = pathlib.Path(
    "/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3"
)

try:
    import pcbnew
except ModuleNotFoundError:
    if KICAD_PYTHON.exists():
        os.execv(str(KICAD_PYTHON), [str(KICAD_PYTHON), *sys.argv])
    raise

_R3_DIR = pathlib.Path(__file__).resolve().parent
_REPO_ROOT = _R3_DIR
_PCB_SCRIPTS = _REPO_ROOT / ".agents" / "skills" / "kicad-pcbnew-layout" / "scripts"
_SILK_SCRIPTS = (
    _REPO_ROOT / ".agents" / "skills" / "kicad-silkscreen-markup" / "scripts"
)
for _p in (_R3_DIR, _PCB_SCRIPTS, _SILK_SCRIPTS):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import pcbnew_layout_template as plt
import power_trunk_check as ptc
import silk_annotator as sa
import silk_layout as sl

NET_PATH = _R3_DIR / "micropetal_uno_r3.net"
SCH_PATH = _R3_DIR / "micropetal_uno_r3.kicad_sch"
PCB_PATH = _R3_DIR / "micropetal_uno_r3.kicad_pcb"
PRO_PATH = _R3_DIR / "micropetal_uno_r3.kicad_pro"
SILK_LAYOUT_PATH = _R3_DIR / "silk_layout.json"

# Sheet origin for board-local (0..68.834, 0..53.594) coordinates.
X0 = 100.0
Y0 = 50.0
BW = 68.834
BH = 53.594

# Exact 9-vertex Arduino Uno R3 Edge.Cuts polygon in board-local mm.
UNO_POLYGON_LOCAL: tuple[tuple[float, float], ...] = (
    (2.540, 0.000),
    (68.834, 0.000),
    (68.834, 53.594),
    (4.166, 53.594),
    (2.540, 51.943),
    (2.540, 40.513),
    (0.000, 37.973),
    (0.000, 5.207),
    (2.540, 2.667),
)

POWER_NETS: tuple[str, ...] = (
    "VBUS",
    "VBUS_FUSED",
    "VIN_RAW",
    "VIN",
    "LDO_5V",
    "+5V",
    "+3V3",
)

HIGH_CURRENT_NETS: tuple[str, ...] = (
    "VBUS",
    "VBUS_FUSED",
    "VIN_RAW",
    "VIN",
    "LDO_5V",
    "+5V",
)

# 5x5 mm JLCPCB QR placeholder on B.SilkS between A7 and top mounting hole.
QR_BOX_LOCAL: tuple[float, float, float, float] = (45.0, 4.0, 50.0, 9.0)

SILK_VALUE_OVERRIDES: dict[str, str] = {
    "U1": "PY32F071",
    "U2": "3V3 LDO",
    "U3": "LDL1117",
    "U5": "ESD",
    "U6": "CJ431",
    "U7": "TPS2116",
    "D1": "VIN",
    "D2": "D13",
    "D3": "5V",
    "D4": "3V3",
    "D5": "CLAMP",
    "SW1": "BTN",
    "SW2": "RST",
    "SW3": "BOOT",
    "J2": "USB-C",
    "J4": "7-12V",
    "F1": "500mA",
    "FB1": "600R",
    "Y1": "24M",
    "Y2": "32k",
    "J1": "SWD 5V!",
    "TP1": "VBUS",
    "TP2": "LDO_5V",
    "TP3": "GND",
    "TP4": "VCCA",
    "R20": "4R7",
}


def B(lx: float, ly: float) -> tuple[float, float]:
    """Convert board-local mm (lx, ly) to KiCad sheet mm."""
    return (X0 + lx, Y0 + ly)


def _point_in_polygon(
    x: float, y: float, poly: tuple[tuple[float, float], ...]
) -> bool:
    """Return True if (x, y) is inside or on the boundary of `poly`."""
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            x_int = (x2 - x1) * (y - y1) / (y2 - y1) + x1
            if x < x_int:
                inside = not inside
    return inside


def _dist_point_to_segment(
    px: float, py: float, ax: float, ay: float, bx: float, by: float
) -> float:
    vx, vy = bx - ax, by - ay
    len2 = vx * vx + vy * vy
    if len2 == 0.0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / len2))
    return math.hypot(px - (ax + t * vx), py - (ay + t * vy))


def _in_or_near_poly(
    x_mm: float,
    y_mm: float,
    poly: tuple[tuple[float, float], ...],
    margin_mm: float = 0.0,
) -> bool:
    """Return True if `(x_mm, y_mm)` lies inside `poly` or within `margin_mm` of an edge."""
    if _point_in_polygon(x_mm, y_mm, poly):
        return True
    if margin_mm <= 0.0:
        return False
    n = len(poly)
    for i in range(n):
        ax, ay = poly[i]
        bx, by = poly[(i + 1) % n]
        if _dist_point_to_segment(x_mm, y_mm, ax, ay, bx, by) <= margin_mm:
            return True
    return False


@dataclass(frozen=True)
class _ViaObstacles:
    """Copper obstacle primitives used for GND stitching via clearance checks."""

    segments: list[tuple[float, float, float, float, float]]
    vias: list[tuple[float, float, float]]
    pads: list[tuple[float, float, float, float]]


def _circular_offsets(
    grid_step_mm: float, min_mm: float, max_mm: float
) -> list[tuple[float, int, int]]:
    """Return Euclidean-distance-sorted `(dist_mm, dx, dy)` grid offsets in `[min_mm, max_mm]`."""
    radius_cells = math.ceil(max_mm / grid_step_mm)
    return sorted(
        (
            (math.hypot(dx * grid_step_mm, dy * grid_step_mm), dx, dy)
            for dy in range(-radius_cells, radius_cells + 1)
            for dx in range(-radius_cells, radius_cells + 1)
            if min_mm <= math.hypot(dx * grid_step_mm, dy * grid_step_mm) <= max_mm
        ),
        key=lambda item: item[0],
    )


def _filter_local_obstacles(
    obstacles: _ViaObstacles,
    win_x0: float,
    win_y0: float,
    win_x1: float,
    win_y1: float,
) -> _ViaObstacles:
    """Slice global copper obstacles to those intersecting `[win_x0..win_x1, win_y0..win_y1]`."""
    local_segments = [
        seg
        for seg in obstacles.segments
        if max(seg[0], seg[2]) + seg[4] >= win_x0
        and min(seg[0], seg[2]) - seg[4] <= win_x1
        and max(seg[1], seg[3]) + seg[4] >= win_y0
        and min(seg[1], seg[3]) - seg[4] <= win_y1
    ]
    local_vias = [
        via
        for via in obstacles.vias
        if via[0] + via[2] >= win_x0
        and via[0] - via[2] <= win_x1
        and via[1] + via[2] >= win_y0
        and via[1] - via[2] <= win_y1
    ]
    local_pads = [
        pad
        for pad in obstacles.pads
        if pad[2] >= win_x0 and pad[0] <= win_x1 and pad[3] >= win_y0 and pad[1] <= win_y1
    ]
    return _ViaObstacles(segments=local_segments, vias=local_vias, pads=local_pads)


def _inset_uno_polygon(inset: float) -> list[tuple[float, float]]:
    """Compute an inset Uno polygon for GND copper zones (all edges axis/45-deg)."""
    d45 = inset * math.sqrt(2.0)
    # Vertex offsets inward along the 9 Uno corners.
    return (
        [
            B(2.540 + inset, 0.000 + inset),
            B(68.834 - inset, 0.000 + inset),
            B(68.834 - inset, 53.594 - inset),
            B(4.166 + inset * 0.414, 53.594 - inset),
            B(2.540 + inset, 51.943 - inset * 0.414),
            B(2.540 + inset, 40.513 + inset * 0.414),
            B(0.000 + inset, 37.973 - inset * 0.414),
            B(0.000 + inset, 5.207 + inset * 0.414),
            B(2.540 + inset, 2.667 + inset * 0.414),
        ]
        if d45 > 0
        else [B(x, y) for x, y in UNO_POLYGON_LOCAL]
    )


def create_r3_board(out_path: pathlib.Path) -> pcbnew.BOARD:
    """Create a KiCad 10 PCB with 2-layer ENIG stackup and Arduino Uno R3 Edge.Cuts."""
    minimal_pcb = """(kicad_pcb
\t(version 20240108)
\t(generator "pcbnew")
\t(generator_version "10.0")
\t(general
\t\t(thickness 1.6)
\t\t(legacy_teardrops no)
\t)
\t(paper "A4")
\t(layers
\t\t(0 "F.Cu" signal)
\t\t(2 "B.Cu" signal)
\t\t(9 "F.Adhes" user "F.Adhesive")
\t\t(11 "B.Adhes" user "B.Adhesive")
\t\t(13 "F.Paste" user)
\t\t(15 "B.Paste" user)
\t\t(5 "F.SilkS" user "F.Silkscreen")
\t\t(7 "B.SilkS" user "B.Silkscreen")
\t\t(1 "F.Mask" user)
\t\t(3 "B.Mask" user)
\t\t(17 "Dwgs.User" user "User.Drawings")
\t\t(19 "Cmts.User" user "User.Comments")
\t\t(21 "Eco1.User" user "User.Eco1")
\t\t(23 "Eco2.User" user "User.Eco2")
\t\t(25 "Edge.Cuts" user)
\t\t(27 "Margin" user)
\t\t(31 "F.CrtYd" user "F.Courtyard")
\t\t(29 "B.CrtYd" user "B.Courtyard")
\t\t(35 "F.Fab" user)
\t\t(33 "B.Fab" user)
\t)
\t(setup
\t\t(stackup
\t\t\t(layer "F.SilkS"
\t\t\t\t(type "Top Silk Screen")
\t\t\t)
\t\t\t(layer "F.Paste"
\t\t\t\t(type "Top Solder Paste")
\t\t\t)
\t\t\t(layer "F.Mask"
\t\t\t\t(type "Top Solder Mask")
\t\t\t\t(thickness 0.01)
\t\t\t)
\t\t\t(layer "F.Cu"
\t\t\t\t(type "copper")
\t\t\t\t(thickness 0.035)
\t\t\t)
\t\t\t(layer "dielectric 1"
\t\t\t\t(type "core")
\t\t\t\t(thickness 1.51)
\t\t\t\t(material "FR4")
\t\t\t\t(epsilon_r 4.5)
\t\t\t\t(loss_tangent 0.02)
\t\t\t)
\t\t\t(layer "B.Cu"
\t\t\t\t(type "copper")
\t\t\t\t(thickness 0.035)
\t\t\t)
\t\t\t(layer "B.Mask"
\t\t\t\t(type "Bottom Solder Mask")
\t\t\t\t(thickness 0.01)
\t\t\t)
\t\t\t(layer "B.Paste"
\t\t\t\t(type "Bottom Solder Paste")
\t\t\t)
\t\t\t(layer "B.SilkS"
\t\t\t\t(type "Bottom Silk Screen")
\t\t\t)
\t\t\t(copper_finish "ENIG")
\t\t\t(dielectric_constraints no)
\t\t)
\t\t(pad_to_mask_clearance 0.05)
\t\t(allow_soldermask_bridges_in_footprints no)
\t\t(tenting
\t\t\t(front yes)
\t\t\t(back yes)
\t\t)
\t\t(pcbplotparams
\t\t\t(layerselection 0x00010fc_ffffffff)
\t\t\t(plot_on_all_layers_selection 0x0000000_00000000)
\t\t\t(tent_vias yes)
\t\t)
\t)
\t(net 0 "")
)
"""
    with tempfile.NamedTemporaryFile("w", suffix=".kicad_pcb", delete=False) as tf:
        tf.write(minimal_pcb)
        tmp_path = tf.name
    try:
        board = pcbnew.LoadBoard(tmp_path)
    finally:
        pathlib.Path(tmp_path).unlink(missing_ok=True)

    board.SetFileName(str(out_path))
    tb = board.GetTitleBlock()
    tb.SetTitle("MicroPetal Uno R3")
    tb.SetRevision("Rev R3")
    tb.SetDate("2026-12")

    ds = board.GetDesignSettings()
    origin = pcbnew.VECTOR2I(pcbnew.FromMM(X0), pcbnew.FromMM(Y0))
    ds.SetGridOrigin(origin)
    ds.SetAuxOrigin(origin)
    ds.SetTrackWidthIndex(0)
    ds.m_TrackMinWidth = pcbnew.FromMM(0.127)
    ds.m_ViasMinSize = pcbnew.FromMM(0.45)
    ds.m_ViasMinAnnularWidth = pcbnew.FromMM(0.125)
    ds.m_MinThroughDrill = pcbnew.FromMM(0.20)
    ds.m_CopperEdgeClearance = pcbnew.FromMM(0.40)
    ds.m_HoleClearance = pcbnew.FromMM(0.15)
    ds.m_SilkClearance = pcbnew.FromMM(0.15)
    ds.m_MinSilkTextHeight = pcbnew.FromMM(0.80)
    ds.m_MinSilkTextThickness = pcbnew.FromMM(0.15)
    ds.m_TentViasFront = True
    ds.m_TentViasBack = True

    netclass = ds.m_NetSettings.GetDefaultNetclass()
    netclass.SetClearance(pcbnew.FromMM(0.127))
    netclass.SetTrackWidth(pcbnew.FromMM(0.18))
    netclass.SetViaDiameter(pcbnew.FromMM(0.60))
    netclass.SetViaDrill(pcbnew.FromMM(0.30))

    n_verts = len(UNO_POLYGON_LOCAL)
    for i in range(n_verts):
        ax, ay = B(*UNO_POLYGON_LOCAL[i])
        bx, by = B(*UNO_POLYGON_LOCAL[(i + 1) % n_verts])
        seg = pcbnew.PCB_SHAPE(board)
        seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
        seg.SetLayer(pcbnew.Edge_Cuts)
        seg.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(ax), pcbnew.FromMM(ay)))
        seg.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(bx), pcbnew.FromMM(by)))
        seg.SetWidth(pcbnew.FromMM(0.10))
        board.Add(seg)

    return board


def build_placements() -> dict[str, tuple[float, float, float, bool]]:
    """Return exact (x, y, rot_deg, is_back) placements for all 70 R3 components."""
    local: dict[str, tuple[float, float, float, bool]] = {
        # Mechanical / Edge-mount Arduino headers, USB-C, optional Barrel Jack
        "A1": (40.767, 2.667, 180.0, True),
        "J2": (65.278, 36.800, 90.0, False),
        "J4": (58.849, 7.790, 180.0, False),
        # Three tactile switches grouped between J1 and U1
        "SW2": (20.000, 21.000, 0.0, False),  # RST tactile button
        "SW3": (20.000, 30.500, 0.0, False),  # BOOT tactile button
        "SW1": (20.000, 40.000, 0.0, False),  # BTN user tactile button
        # 4x F.Cu Optical Fiducials (asymmetric locations clear of headers & holes)
        "FID1": (5.500, 14.500, 0.0, False),
        "FID2": (66.000, 29.800, 0.0, False),
        "FID3": (15.500, 44.500, 0.0, False),
        "FID4": (5.500, 41.500, 0.0, False),
        # Grouped LED bank (top-left) + current-limiting resistors underneath
        "D4": (9.000, 9.800, 180.0, False),    # +3V3 RED LED
        "R14": (9.000, 12.800, 0.0, False),    # +3V3 2k
        "D3": (15.000, 9.800, 180.0, False),   # +5V RED LED
        "R12": (15.000, 12.800, 0.0, False),   # +5V 5k1
        "D2": (21.000, 9.800, 180.0, False),   # D13 GREEN LED
        "R9": (21.000, 12.800, 0.0, False),    # D13 2k2
        # MCU Core (U1 at 270 deg, orthogonal Uno flow) + Crystal + Local Decoupling
        "U1": (33.400, 28.400, 270.0, False),
        "Y1": (34.000, 18.200, 90.0, False),   # Pad 1 HSE_IN bot-right, Pad 3 HSE_OUT top-left
        "C4": (38.000, 19.000, 0.0, False),    # 18pF HSE_IN load cap right of Y1.1
        "C5": (29.800, 17.000, 180.0, False),  # 18pF HSE_OUT load cap left of Y1.3
        "Y2": (42.200, 19.600, 0.0, False),    # DNP 32.768 kHz LSE
        "C7": (39.200, 14.600, 0.0, False),    # DNP LSE cap
        "C8": (46.200, 19.200, 0.0, False),    # DNP LSE cap
        "C1": (41.800, 25.400, 0.0, False),    # +5V 100nF right-above U1.48
        "C2": (26.800, 34.600, 180.0, False),  # +5V 100nF below-left U1.24
        "C17": (26.800, 39.200, 180.0, False), # +5V 4.7uF bulk
        "C3": (27.800, 20.800, 0.0, False),    # VCCA 100nF above-left of U1.9
        "FB1": (27.400, 15.200, 0.0, False),   # VCCA ferrite bead
        "C16": (31.200, 11.800, 0.0, False),   # NRST debounce 100nF
        "R13": (35.600, 11.200, 0.0, False),   # NRST 5k1 pull-up
        "C10": (30.800, 7.600, 0.0, False),    # +5V 100nF near A1.5
        # Debug header (recessed left-edge right-angle, 0mm overhang) + BOOT0 divider
        "J1": (10.800, 29.620, 180.0, False),
        "R4": (41.800, 30.200, 0.0, False),    # BOOT0 5k1 series
        "R15": (46.200, 30.200, 0.0, False),   # BOOT0 100k pull-down
        # USB-C ESD, Clamping, CC, Fuse, and Series Resistors
        "C19": (58.200, 33.400, 180.0, False), # Local VBUS 100nF near J2/U5.5
        "U5": (56.200, 36.800, 0.0, False),    # SRV05-4 ESD (0 deg flow-through)
        "D5": (49.000, 36.800, 180.0, False),  # BAT54C USB clamp
        "R1": (48.400, 33.600, 0.0, False),    # DNP 1k5 D+ PU (above D5.2)
        "R17": (40.500, 35.600, 180.0, False), # 47R D+ -> PA12
        "R16": (40.500, 38.200, 180.0, False), # 47R D- -> PA11
        "R3": (63.400, 30.800, 0.0, False),    # 5k1 CC2
        "R2": (56.500, 42.400, 0.0, False),    # 5k1 CC1
        "F1": (58.600, 27.600, 0.0, False),    # 500mA Polyfuse
        # TPS2116DRLR USB/VIN Priority Power Mux (U7, C20, C22, R21-R23)
        "U7": (59.200, 21.200, 270.0, False),  # TPS2116DRLR SOT-583-8 (1-4 top, 5-8 bot)
        "C20": (61.600, 25.350, 0.0, False),   # 1uF 0805 VBUS_FUSED input cap beside U7.6
        "C22": (59.200, 17.200, 0.0, False),   # 1uF 0805 LDO_5V input cap beside U7.3
        "R21": (55.000, 20.300, 0.0, False),   # 10k LDO_5V -> MUX_PR1
        "R22": (55.000, 18.300, 180.0, False), # 3k3 MUX_PR1 -> GND
        "R23": (62.800, 18.200, 0.0, False),   # 100k MUX_ST -> MUX_PR1
        # 3.3V LDO (U2) + Active Shunt Clamp (U6, moved to bottom-right)
        "U2": (50.800, 21.800, 180.0, False),  # MIC5504-3.3YM5
        "C9": (39.600, 7.000, 0.0, False),     # +5V 100nF
        "C11": (56.400, 25.350, 180.0, False), # +5V 1uF in U7.2/7-U2.1/3 corridor
        "C12": (45.600, 23.000, 0.0, False),   # +3V3 1uF
        "C18": (50.800, 30.800, 0.0, False),   # +3V3 1uF
        "U6": (64.800, 47.600, 180.0, False),  # CJ431 Active 3.3V Shunt Clamp
        "R20": (58.500, 46.400, 0.0, False),   # 4.7R 0603 cathode damping
        "R18": (58.500, 50.200, 0.0, False),   # 2k divider top
        "R19": (64.800, 50.800, 0.0, False),   # 5k1 divider bottom
        # VIN Barrel Jack LDO (J4 DNP; D1, U3, C13, C14 SMT populated)
        "D1": (47.500, 3.000, 0.0, False),     # 1N4007 SMA
        "U3": (46.800, 10.600, 180.0, False),  # LDL1117S50R
        "C13": (54.400, 9.200, 270.0, False),  # 10uF 1206
        "C14": (54.200, 15.200, 180.0, False), # 4.7uF 0603 LDO_5V output cap
        # I2C / Button Pull-ups & Debounce (spread horizontally above bottom header)
        "R7": (27.800, 43.800, 0.0, False),    # BTN 100k 0402 pull-up
        "C21": (24.000, 43.800, 0.0, False),   # BTN debounce 100nF 0402
        "R5": (43.500, 43.800, 0.0, False),    # I2C1_SDA 5k1
        "R6": (48.500, 43.800, 0.0, False),    # I2C1_SCL 5k1
        # DNP 1.0 mm PTH validation test points (optional RH-5001 loops on Unit #1)
        "TP1": (54.400, 32.200, 0.0, False),   # VBUS
        "TP2": (57.600, 14.400, 0.0, False),   # LDO_5V
        "TP3": (66.000, 20.200, 0.0, False),   # GND
        "TP4": (27.000, 8.500, 0.0, False),   # VCCA
    }
    return {
        ref: (*B(lx, ly), rot, is_back) for ref, (lx, ly, rot, is_back) in local.items()
    }


def cleanup_a1_graphics(a1: pcbnew.FOOTPRINT) -> None:
    """Replace A1's giant Uno shield outline with tight B.Fab/B.CrtYd boxes over the 4 pin strips."""
    for gi in list(a1.GraphicalItems()):
        if hasattr(gi, "GetText"):
            continue
        if gi.GetLayer() in (
            pcbnew.B_SilkS,
            pcbnew.B_CrtYd,
            pcbnew.B_Fab,
            pcbnew.F_SilkS,
            pcbnew.F_CrtYd,
            pcbnew.F_Fab,
        ):
            a1.Delete(gi)

    # Four pin-header strips in board-local mm (all on B.Cu side of board).
    strip_rects_local = (
        (21.687, 1.367, 42.067, 3.967),  # Power/A7 pins 1..8
        (3.907, 1.367, 19.207, 3.967),  # Analog A0..A5 pins 9..14
        (3.907, 49.627, 24.287, 52.227),  # Digital D0..D7 pins 15..22
        (25.747, 49.627, 51.207, 52.227),  # Digital D8..SCL pins 23..32
    )
    for lx0, ly0, lx1, ly1 in strip_rects_local:
        x0, y0 = B(lx0, ly0)
        x1, y1 = B(lx1, ly1)
        # Put strip outlines on B.CrtYd only (leaving B.Fab empty prevents SilkGrid's
        # single-bbox THT .Fab keepout from spanning the entire back side of the board).
        rect = pcbnew.PCB_SHAPE(a1)
        rect.SetShape(pcbnew.SHAPE_T_RECT)
        rect.SetLayer(pcbnew.B_CrtYd)
        rect.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(x0), pcbnew.FromMM(y0)))
        rect.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(x1), pcbnew.FromMM(y1)))
        rect.SetWidth(pcbnew.FromMM(0.05))
        rect.SetFilled(False)
        a1.Add(rect)


def cleanup_j4_silkscreen(j4: pcbnew.FOOTPRINT) -> None:
    """Move J4 F.SilkS primitives that clip Edge.Cuts to F.Fab so silk_edge_clearance stays clean."""
    edge_y_min = Y0 + 0.25
    edge_x_max = X0 + BW - 0.25
    for gi in list(j4.GraphicalItems()):
        if hasattr(gi, "GetText") or gi.GetLayer() != pcbnew.F_SilkS:
            continue
        bb = gi.GetBoundingBox()
        if (
            pcbnew.ToMM(bb.GetTop()) < edge_y_min
            or pcbnew.ToMM(bb.GetRight()) > edge_x_max
        ):
            gi.SetLayer(pcbnew.F_Fab)


def load_canonical_sch_net_map(
    sch_path: pathlib.Path, skidl_nets: list[dict]
) -> tuple[dict[str, str], list[dict]]:
    """Export netlist from KiCad schematic and return SKiDL->KiCad net map + single-pin unconnected nets."""
    with tempfile.NamedTemporaryFile("w", suffix=".net", delete=False) as tf:
        tmp_net = pathlib.Path(tf.name)
    try:
        subprocess.run(
            [
                "kicad-cli",
                "sch",
                "export",
                "netlist",
                "--format",
                "kicadsexpr",
                "--output",
                str(tmp_net),
                str(sch_path),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        _, sch_nets = plt.parse_netlist(tmp_net)
    finally:
        tmp_net.unlink(missing_ok=True)

    skidl_by_nodes = {
        frozenset(n["nodes"]): n["name"] for n in skidl_nets if len(n["nodes"]) >= 2
    }
    sch_by_nodes = {
        frozenset(n["nodes"]): n["name"] for n in sch_nets if len(n["nodes"]) >= 2
    }
    if set(skidl_by_nodes) != set(sch_by_nodes):
        raise RuntimeError(
            f"Schematic/SKiDL net mismatch: "
            f"only_skidl={len(set(skidl_by_nodes) - set(sch_by_nodes))}, "
            f"only_sch={len(set(sch_by_nodes) - set(skidl_by_nodes))}"
        )
    skidl_to_canon = {skidl_by_nodes[k]: sch_by_nodes[k] for k in skidl_by_nodes}
    sch_unconnected = [
        n
        for n in sch_nets
        if len(n["nodes"]) == 1 and n["name"].startswith("unconnected-")
    ]
    return skidl_to_canon, sch_unconnected


def configure_assembly_flags(
    footprints: dict[str, pcbnew.FOOTPRINT], components: dict[str, dict]
) -> None:
    """Ensure BOM/POS/DNP flags and library-qualified FPIDs match JLCPCB & schematic parity rules."""
    for ref, fp in footprints.items():
        comp = components[ref]
        lib, fp_name = comp["footprint"].split(":", 1)
        fp.SetFPID(pcbnew.LIB_ID(lib, fp_name))
        if ref.startswith("FID"):
            # Fiducials are in schematic with (dnp no) and excluded from BOM/POS.
            fp.SetDNP(False)
            fp.SetExcludedFromBOM(True)
            fp.SetExcludedFromPosFiles(True)
        elif ref.startswith("JP"):
            fp.SetDNP(False)
            fp.SetExcludedFromBOM(True)
            fp.SetExcludedFromPosFiles(True)
        elif comp["dnp"]:
            fp.SetDNP(True)
            fp.SetExcludedFromBOM(True)
            fp.SetExcludedFromPosFiles(True)
        else:
            fp.SetDNP(False)
            fp.SetExcludedFromBOM(bool(comp.get("exclude_from_bom")))
            fp.SetExcludedFromPosFiles(bool(comp.get("exclude_from_pos_files")))


FALLBACK_3D_MODELS: dict[str, str] = {
    # KiCad 10's QFN-48-1EP_6x6mm_P0.4mm_EP4.4x4.4mm footprint references a .step
    # file not shipped in KiCad 10's 3dmodels; use the matching 6x6mm 0.4mm-pitch
    # 48-pin UQFN STEP model (pin-1 origin within 0.0125 mm).
    "U1": "${KICAD10_3DMODEL_DIR}/Package_DFN_QFN.3dshapes/UQFN-48-1EP_6x6mm_P0.4mm_EP4.45x4.45mm.step",
    # KiCad 10's HCTL HC-TYPE-C-16P-01A footprint references a .step file not
    # shipped in KiCad 10's 3dmodels; use the matching 16-pin horizontal top-mount
    # USB-C STEP model (pad origin within 0.065 mm).
    "J2": "${KICAD10_3DMODEL_DIR}/Connector_USB.3dshapes/USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal.step",
}


def configure_3d_models(footprints: dict[str, pcbnew.FOOTPRINT]) -> None:
    """Attach shipped KiCad 10 STEP models for footprints whose default .step file is missing."""
    for ref, model_path in FALLBACK_3D_MODELS.items():
        fp = footprints.get(ref)
        if fp is None:
            continue
        fp.Models().clear()
        model = pcbnew.FP_3DMODEL()
        model.m_Filename = model_path
        model.m_Show = True
        model.m_Scale = pcbnew.VECTOR3D(1.0, 1.0, 1.0)
        fp.Add3DModel(model)


def _pad_xy(fp: pcbnew.FOOTPRINT, pad_num: str) -> tuple[float, float]:
    for pad in fp.Pads():
        if pad.GetNumber() == pad_num:
            pos = pad.GetPosition()
            return (pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y))
    raise KeyError(f"Pad {pad_num!r} not found on {fp.GetReference()}")


def _pads_xy(fp: pcbnew.FOOTPRINT, pad_num: str) -> list[tuple[float, float]]:
    return [
        (pcbnew.ToMM(pad.GetPosition().x), pcbnew.ToMM(pad.GetPosition().y))
        for pad in fp.Pads()
        if pad.GetNumber() == pad_num
    ]


def _emit_poly_tracks(
    board: pcbnew.BOARD,
    router: plt.GridRouter,
    layer: int,
    pts: list[tuple[float, float]],
    width: float,
    net_item: pcbnew.NETINFO_ITEM,
) -> None:
    layer_id = pcbnew.B_Cu if layer == 1 else pcbnew.F_Cu
    ncode = net_item.GetNetCode()
    for i in range(len(pts) - 1):
        ax, ay = pts[i]
        bx, by = pts[i + 1]
        plt.add_track(board, layer_id, ax, ay, bx, by, width, net_item)
        router.mark_segment(layer, ax, ay, bx, by, width, ncode)


def route_r3_board(
    board: pcbnew.BOARD,
    footprints: dict[str, pcbnew.FOOTPRINT],
    net_items: dict[str, pcbnew.NETINFO_ITEM],
    skidl_to_canon: dict[str, str],
) -> None:
    """Route all R3 nets with pre-routed USB/HSE/QFN-fanout/thermal vias, then pour GND."""

    def canon(name: str) -> str:
        return skidl_to_canon.get(name, name)

    power_net_set = {canon(n) for n in POWER_NETS}
    high_current_net_set = {canon(n) for n in HIGH_CURRENT_NETS}

    x0, y0 = X0, Y0
    x1, y1 = X0 + BW, Y0 + BH
    step = 0.20
    edge_clr = 0.40
    sig_w = 0.16
    lc_pwr_w = 0.25
    lc_via_diam = 0.55
    lc_via_drill = 0.25
    hc_pwr_w = 0.60
    hc_via_diam = 0.70
    hc_via_drill = 0.35
    via_obs_r = 0.53

    router = plt.GridRouter(
        x0,
        y0,
        x1,
        y1,
        step=step,
        edge_clearance=edge_clr,
        track_width=sig_w,
        clearance=0.15,
        via_diam=lc_via_diam,
    )

    def _mark_via(
        vx_mm: float, vy_mm: float, ncode: int, via_diam: float = lc_via_diam
    ) -> None:
        router.mark_via_obstacle(vx_mm, vy_mm, via_obs_r, ncode, via_diam=via_diam)
        router.mark_via_block_circle(vx_mm, vy_mm, 0.68, via_diam=via_diam)

    # Block outside of the 9-vertex Arduino Uno R3 polygon + edge clearance for widest tracks.
    margin_edge = edge_clr + hc_pwr_w * 0.5 + 0.10
    n_verts = len(UNO_POLYGON_LOCAL)
    for gy in range(router.ny):
        py = router.y0 + gy * step - Y0
        for gx in range(router.nx):
            px = router.x0 + gx * step - X0
            idx = gy * router.nx + gx
            if not _point_in_polygon(px, py, UNO_POLYGON_LOCAL):
                router.static_block[0][idx] = 1
                router.static_block[1][idx] = 1
                router.via_block[idx] = 1
                continue
            for i in range(n_verts):
                ax, ay = UNO_POLYGON_LOCAL[i]
                bx, by = UNO_POLYGON_LOCAL[(i + 1) % n_verts]
                if _dist_point_to_segment(px, py, ax, ay, bx, by) < margin_edge:
                    router.static_block[0][idx] = 1
                    router.static_block[1][idx] = 1
                    router.via_block[idx] = 1
                    break

    # Block QR placeholder on B.Cu (tracks and vias) since QR sits on B.SilkS.
    qx0, qy0, qx1, qy1 = QR_BOX_LOCAL
    router.mark_static_rect(1, *B(qx0, qy0), *B(qx1, qy1), margin=0.50, block_via=True)
    # Keep F.Cu clear immediately south of A1.6/A1.7 (GND) so F.Cu tracks cannot pinch
    # off their thermal reliefs into a 1-spoke isolated island when VIN passes north.
    router.mark_static_rect(0, *B(24.8, 3.5), *B(28.8, 4.6))
    # Keep SW quadrant of B.Cu clear around J1.1 (GND) so B.Cu tracks preserve >= 3
    # thermal relief spokes without deflecting PA14's NE diagonal or needing ZONE_CONNECTION_FULL.
    j1_p1 = _pad_xy(footprints["J1"], "1")
    router.mark_static_rect(
        1, j1_p1[0] - 1.55, j1_p1[1] - 0.60, j1_p1[0] + 0.60, j1_p1[1] + 1.55
    )

    # Register all copper pads, fiducial keepouts, and NPTH holes.
    net_pads: dict[str, list[tuple[str, str, float, float, set[int]]]] = {}
    gnd_smd_pads: list[tuple[int, int, float, float]] = []

    for ref, fp in footprints.items():
        if ref.startswith("FID"):
            fpos = fp.GetPosition()
            router.mark_static_circle(
                0,
                pcbnew.ToMM(fpos.x),
                pcbnew.ToMM(fpos.y),
                1.35,
                block_via=True,
            )
            router.mark_via_block_circle(
                pcbnew.ToMM(fpos.x),
                pcbnew.ToMM(fpos.y),
                1.35,
            )
            continue

        for pad in fp.Pads():
            ncode = pad.GetNetCode()
            nname = pad.GetNetname()
            cx, cy, px0, py0, px1, py1, layers = plt.extract_pad_geometry(pad)
            if pad.GetShape() == pcbnew.PAD_SHAPE_CUSTOM:
                bb = pad.GetBoundingBox()
                px0 = min(px0, pcbnew.ToMM(bb.GetLeft()))
                py0 = min(py0, pcbnew.ToMM(bb.GetTop()))
                px1 = max(px1, pcbnew.ToMM(bb.GetRight()))
                py1 = max(py1, pcbnew.ToMM(bb.GetBottom()))
            if not layers:
                # Skip F.Paste-only stencil pads; block NPTH drills.
                dr = pcbnew.ToMM(pad.GetDrillSize().x)
                if dr > 0:
                    r_blk = dr * 0.5 + 0.30
                    router.mark_static_circle(0, cx, cy, r_blk, block_via=True)
                    router.mark_static_circle(1, cx, cy, r_blk, block_via=True)
                continue

            is_tht = (0 in layers) and (1 in layers)
            margin = 0.30 if (nname or is_tht) else 0.25
            # Tighter pad-box margin on 0.4mm-pitch QFN / 0.5mm USB-C & TPS2116 pins.
            if ref == "U1" and pad.GetNumber() != "49":
                margin = 0.16
            elif ref in ("J2", "U7") and pad.GetNumber() != "SH":
                margin = 0.18

            for layer in layers:
                router.mark_pad_box(layer, px0, py0, px1, py1, margin, ncode)

            if is_tht:
                gx, gy = router.to_grid(cx, cy)
                router.mark_via_block_circle(
                    cx, cy, max(px1 - px0, py1 - py0) * 0.5 + 0.50
                )
                if ncode > 0:
                    router.tht_pad_grid[(gx, gy)] = ncode
                else:
                    r_np = max(px1 - px0, py1 - py0) * 0.5 + 0.30
                    router.mark_static_circle(0, cx, cy, r_np, block_via=True)
                    router.mark_static_circle(1, cx, cy, r_np, block_via=True)
            else:
                router.mark_smd_via_block(
                    px0, py0, px1, py1, margin=(0.35 if ref in ("U1", "U7") else 0.45)
                )
                if (
                    nname == "GND"
                    and len(layers) == 1
                    and not (ref == "U1" and pad.GetNumber() in ("8", "23", "47", "49"))
                    and not (ref == "U7" and pad.GetNumber() == "1")
                ):
                    gnd_smd_pads.append((ncode, next(iter(layers)), cx, cy))

            if nname and nname != "GND" and not nname.startswith("unconnected-"):
                net_pads.setdefault(nname, []).append(
                    (ref, pad.GetNumber(), cx, cy, layers)
                )

    # 1. Add 3x3 (9) tented GND thermal vias inside U1 Pad 49 (full copper pour connection).
    u1 = footprints["U1"]
    for p_ep in u1.Pads():
        if p_ep.GetNumber() == "49":
            p_ep.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
            break
    u1_cx, u1_cy = _pad_xy(u1, "49")
    gnd_net = net_items[canon("GND")]
    gnd_code = gnd_net.GetNetCode()
    for dx in (-1.2, 0.0, 1.2):
        for dy in (-1.2, 0.0, 1.2):
            vx, vy = u1_cx + dx, u1_cy + dy
            plt.add_via(board, vx, vy, gnd_net, diam=0.55, drill=0.25)
            _mark_via(vx, vy, gnd_code)
    # Connect perimeter U1 GND pads (8, 23, 47) straight inward into U1.49 (EP).
    for g_pnum in ("8", "23", "47"):
        gx_p, gy_p = _pad_xy(u1, g_pnum)
        dx_g, dy_g = gx_p - u1_cx, gy_p - u1_cy
        if abs(dx_g) >= abs(dy_g):
            tx_g = gx_p - math.copysign(0.95, dx_g)
            ty_g = gy_p
        else:
            tx_g = gx_p
            ty_g = gy_p - math.copysign(0.95, dy_g)
        plt.add_track(board, pcbnew.F_Cu, gx_p, gy_p, tx_g, ty_g, 0.20, gnd_net)

    # Block B.Cu under Y1 body and along full HSE_IN/HSE_OUT corridors so B.Cu GND stays solid.
    y1 = footprints["Y1"]
    y1_pos = y1.GetPosition()
    y1x, y1y = pcbnew.ToMM(y1_pos.x), pcbnew.ToMM(y1_pos.y)
    router.mark_static_rect(
        1, y1x - 1.5, y1y - 1.5, y1x + 1.5, y1y + 1.5, margin=0.2, block_via=True
    )

    # 2. Pre-route 24 MHz HSE crystal (Y1 <-> U1.5/6 <-> C4/C5) on F.Cu (0 vias).
    c4 = footprints["C4"]
    c5 = footprints["C5"]
    u1_p5 = _pad_xy(u1, "5")
    u1_p6 = _pad_xy(u1, "6")
    y1_p1 = _pad_xy(y1, "1")
    y1_p3 = _pad_xy(y1, "3")
    c4_p1 = _pad_xy(c4, "1")
    c5_p1 = _pad_xy(c5, "1")

    hse_in = canon("HSE_IN")
    hse_out = canon("HSE_OUT")
    hse_in_paths = [
        [u1_p5, (u1_p5[0], u1_p5[1] - 2.5), (y1_p1[0], u1_p5[1] - 2.5), y1_p1],
        [y1_p1, (y1_p1[0], c4_p1[1]), c4_p1],
    ]
    hse_out_paths = [
        [
            u1_p6,
            (u1_p6[0], u1_p6[1] - 2.875),
            (u1_cx - 1.00, u1_p6[1] - 2.875),
            (y1_p3[0] - 1.55, y1y + 2.2),
            (y1_p3[0] - 1.55, y1_p3[1]),
            y1_p3,
        ],
        [y1_p3, (y1_p3[0], c5_p1[1]), c5_p1],
    ]

    def _mark_bcu_corridor(pts: list[tuple[float, float]], half_w: float) -> None:
        r2 = half_w * half_w
        for idx_s in range(len(pts) - 1):
            ax, ay = pts[idx_s]
            bx, by = pts[idx_s + 1]
            gx0 = max(0, math.floor((min(ax, bx) - half_w - router.x0) / step))
            gx1 = min(router.nx - 1, math.ceil((max(ax, bx) + half_w - router.x0) / step))
            gy0 = max(0, math.floor((min(ay, by) - half_w - router.y0) / step))
            gy1 = min(router.ny - 1, math.ceil((max(ay, by) + half_w - router.y0) / step))
            for gy in range(gy0, gy1 + 1):
                py = router.y0 + gy * step
                row = gy * router.nx
                for gx in range(gx0, gx1 + 1):
                    px = router.x0 + gx * step
                    if (
                        py <= Y0 + 23.3
                        and not (px <= X0 + 33.4 and py >= Y0 + 21.8)
                        and _dist_point_to_segment(px, py, ax, ay, bx, by) ** 2 <= r2
                    ):
                        idx_c = row + gx
                        router.static_block[1][idx_c] = 1
                        router.via_block[idx_c] = 1

    for pts_in in hse_in_paths:
        _emit_poly_tracks(board, router, 0, pts_in, 0.20, net_items[hse_in])
        _mark_bcu_corridor(pts_in, 0.90)
    for pts_out in hse_out_paths:
        _emit_poly_tracks(
            board,
            router,
            0,
            pts_out,
            0.16 if pts_out is hse_out_paths[0] else 0.20,
            net_items[hse_out],
        )
        _mark_bcu_corridor(pts_out, 0.70)
    net_pads.pop(hse_in, None)
    net_pads.pop(hse_out, None)

    # 3. Pre-route USB-C D+/D- differential pair entirely on F.Cu (0 vias).
    j2 = footprints["J2"]
    u5 = footprints["U5"]
    d5 = footprints["D5"]
    r16 = footprints["R16"]
    r17 = footprints["R17"]

    j2_a6 = _pad_xy(j2, "A6")
    j2_b6 = _pad_xy(j2, "B6")
    j2_a7 = _pad_xy(j2, "A7")
    j2_b7 = _pad_xy(j2, "B7")
    u5_p6 = _pad_xy(u5, "6")
    u5_p1 = _pad_xy(u5, "1")
    u5_p4 = _pad_xy(u5, "4")
    u5_p3 = _pad_xy(u5, "3")
    d5_p2 = _pad_xy(d5, "2")
    d5_p1 = _pad_xy(d5, "1")
    r17_p1 = _pad_xy(r17, "1")
    r17_p2 = _pad_xy(r17, "2")
    r16_p1 = _pad_xy(r16, "1")
    r16_p2 = _pad_xy(r16, "2")
    u1_p33 = _pad_xy(u1, "33")
    u1_p32 = _pad_xy(u1, "32")

    d_plus = canon("D+")
    d_minus = canon("D-")
    pa12 = canon("PA12")
    pa11 = canon("PA11")

    # Join J2 dual D+ (A6<->B6) on right side of pins; pass straight through U5.6 -> U5.1 -> D5.2 -> R17.1.
    _emit_poly_tracks(
        board,
        router,
        0,
        [j2_a6, (j2_a6[0] + 1.12, j2_a6[1]), (j2_b6[0] + 1.12, j2_b6[1]), j2_b6],
        0.20,
        net_items[d_plus],
    )
    _emit_poly_tracks(
        board,
        router,
        0,
        [
            j2_b6,
            (j2_b6[0] - 1.10, j2_b6[1]),
            (u5_p6[0] + 1.20, u5_p6[1]),
            u5_p6,
            u5_p1,
            d5_p2,
            (r17_p1[0] + 1.5, d5_p2[1]),
            (r17_p1[0] + 1.5, r17_p1[1]),
            r17_p1,
        ],
        0.25,
        net_items[d_plus],
    )
    # Join J2 dual D- (A7<->B7) on left side of pins; pass straight through U5.4 -> U5.3 -> D5.1 -> R16.1.
    _emit_poly_tracks(
        board,
        router,
        0,
        [j2_a7, (j2_a7[0] - 1.10, j2_a7[1]), (j2_b7[0] - 1.10, j2_b7[1]), j2_b7],
        0.20,
        net_items[d_minus],
    )
    _emit_poly_tracks(
        board,
        router,
        0,
        [
            j2_b7,
            (j2_b7[0] - 1.30, j2_b7[1]),
            (u5_p4[0] + 1.20, u5_p4[1]),
            u5_p4,
            u5_p3,
            d5_p1,
            (r16_p1[0] + 1.5, d5_p1[1]),
            (r16_p1[0] + 1.5, r16_p1[1]),
            r16_p1,
        ],
        0.25,
        net_items[d_minus],
    )
    # Connect DNP R1.1 (above D5.2) straight down to D5.2 on F.Cu.
    r1 = footprints["R1"]
    r1_p1 = _pad_xy(r1, "1")
    _emit_poly_tracks(
        board,
        router,
        0,
        [r1_p1, (r1_p1[0], d5_p2[1]), d5_p2],
        0.18,
        net_items[d_plus],
    )
    net_pads.pop(d_plus, None)
    net_pads.pop(d_minus, None)

    # Pre-route PA12 (U1.33 bottom -> R17.2) and PA11 (U1.32 bottom -> R16.2) on F.Cu (0 vias).
    _emit_poly_tracks(
        board,
        router,
        0,
        [
            u1_p33,
            (u1_p33[0], r17_p2[1] + 0.4),
            (r17_p2[0] - 0.8, r17_p2[1] + 0.4),
            r17_p2,
        ],
        0.22,
        net_items[pa12],
    )
    _emit_poly_tracks(
        board,
        router,
        0,
        [
            u1_p32,
            (u1_p32[0], r16_p2[1]),
            r16_p2,
        ],
        0.22,
        net_items[pa11],
    )
    net_pads.pop(pa12, None)
    net_pads.pop(pa11, None)

    # 4. Pre-route J2 VBUS pads (A4/B9 <-> A9/B4) -> C19.1 -> U5.5 -> F1.1.
    vbus_net = canon("VBUS")
    c19 = footprints["C19"]
    f1 = footprints["F1"]
    j2_vbus_pts = _pads_xy(j2, "A4") + _pads_xy(j2, "A9")
    j2_vb_bot = max(j2_vbus_pts, key=lambda pt: pt[1])
    j2_vb_top = min(j2_vbus_pts, key=lambda pt: pt[1])
    c19_p1 = _pad_xy(c19, "1")
    u5_p5 = _pad_xy(u5, "5")
    f1_p1 = _pad_xy(f1, "1")

    _emit_poly_tracks(
        board,
        router,
        0,
        [
            j2_vb_bot,
            (j2_vb_bot[0] + 0.67, j2_vb_bot[1] - 0.18),
            (j2_vb_bot[0] + 2.12, j2_vb_bot[1] - 0.18),
            (j2_vb_top[0] + 2.12, j2_vb_top[1] + 0.20),
            (j2_vb_top[0], j2_vb_top[1] + 0.20),
            j2_vb_top,
        ],
        0.25,
        net_items[vbus_net],
    )
    _emit_poly_tracks(
        board,
        router,
        0,
        [
            j2_vb_top,
            (j2_vb_top[0] - 0.80, j2_vb_top[1]),
        ],
        lc_pwr_w,
        net_items[vbus_net],
    )
    _emit_poly_tracks(
        board,
        router,
        0,
        [
            (j2_vb_top[0] - 0.80, j2_vb_top[1]),
            (c19_p1[0] + 0.8, j2_vb_top[1]),
            c19_p1,
        ],
        hc_pwr_w,
        net_items[vbus_net],
    )
    vbus_v1 = (c19_p1[0] + 0.8, j2_vb_top[1])
    vbus_v2 = (c19_p1[0] + 0.8, u5_p5[1])
    vbus_code = net_items[vbus_net].GetNetCode()
    plt.add_via(
        board,
        vbus_v1[0],
        vbus_v1[1],
        net_items[vbus_net],
        diam=lc_via_diam,
        drill=lc_via_drill,
    )
    _mark_via(vbus_v1[0], vbus_v1[1], vbus_code)
    _emit_poly_tracks(
        board,
        router,
        1,
        [vbus_v1, vbus_v2],
        0.32,
        net_items[vbus_net],
    )
    plt.add_via(
        board,
        vbus_v2[0],
        vbus_v2[1],
        net_items[vbus_net],
        diam=lc_via_diam,
        drill=lc_via_drill,
    )
    _mark_via(vbus_v2[0], vbus_v2[1], vbus_code)
    _emit_poly_tracks(board, router, 0, [vbus_v2, u5_p5], 0.32, net_items[vbus_net])
    if "TP1" in footprints:
        tp1_p1 = _pad_xy(footprints["TP1"], "1")
        if f1_p1[1] < tp1_p1[1] < c19_p1[1] - 1.6:
            _emit_poly_tracks(
                board,
                router,
                0,
                [
                    c19_p1,
                    (c19_p1[0], c19_p1[1] - 1.6),
                    (f1_p1[0], c19_p1[1] - 1.6),
                    (f1_p1[0], tp1_p1[1]),
                    f1_p1,
                ],
                hc_pwr_w,
                net_items[vbus_net],
            )
            _emit_poly_tracks(
                board,
                router,
                0,
                [(f1_p1[0], tp1_p1[1]), tp1_p1],
                hc_pwr_w,
                net_items[vbus_net],
            )
        else:
            _emit_poly_tracks(
                board,
                router,
                0,
                [
                    c19_p1,
                    (c19_p1[0], c19_p1[1] - 1.6),
                    (f1_p1[0], c19_p1[1] - 1.6),
                    f1_p1,
                ],
                hc_pwr_w,
                net_items[vbus_net],
            )
            _emit_poly_tracks(
                board,
                router,
                0,
                [
                    (f1_p1[0], c19_p1[1] - 1.6),
                    (tp1_p1[0], c19_p1[1] - 1.6),
                    tp1_p1,
                ],
                hc_pwr_w,
                net_items[vbus_net],
            )
    else:
        _emit_poly_tracks(
            board,
            router,
            0,
            [
                c19_p1,
                (c19_p1[0], c19_p1[1] - 1.6),
                (f1_p1[0], c19_p1[1] - 1.6),
                f1_p1,
            ],
            hc_pwr_w,
            net_items[vbus_net],
        )
    net_pads.pop(vbus_net, None)

    # 4b. Pre-emit flared perpendicular F.Cu escapes from 0.50mm-pitch U7 (TPS2116DRLR)
    # so 0.25mm stubs (<= 1.6mm) fan out cleanly, GND/ST escape cleanly east inside a C-bar
    # tie of U7.2+U7.7, and no route ever enters U7's internal pad corridor.
    u7_fp = footprints["U7"]
    u7_cx = pcbnew.ToMM(u7_fp.GetPosition().x)
    u7_cy = pcbnew.ToMM(u7_fp.GetPosition().y)
    u7_pad_pts: dict[str, tuple[float, float]] = {}
    u7_escape_pts: dict[str, tuple[float, float]] = {}
    u7_escape_plan = (
        ("2", "+5V", 0.55, -0.86, -1.26),
        ("3", "LDO_5V", -0.55, -0.86, -1.26),
        ("5", "LDO_5V", -0.85, 0.66, 0.66),
        ("6", "VBUS_FUSED", -0.35, 0.86, 1.26),
        ("7", "+5V", 0.55, 0.86, 1.26),
    )
    for pnum, net_raw, dx_flare, dy_mid, dy_end in u7_escape_plan:
        px, py = _pad_xy(u7_fp, pnum)
        u7_pad_pts[pnum] = (px, py)
        nname = canon(net_raw)
        ex, ey = router.to_mm(*router.to_grid(px + dx_flare, py + dy_end))
        u7_escape_pts[pnum] = (ex, ey)
        _emit_poly_tracks(
            board,
            router,
            0,
            [(px, py), (px, py + dy_mid), (ex, ey)],
            lc_pwr_w,
            net_items[nname],
        )
        if pnum not in ("2", "7"):
            net_pads[nname] = [
                ("U7", pnum, ex, ey, {0})
                if (it[0] == "U7" and it[1] == pnum)
                else it
                for it in net_pads[nname]
            ]

    # Pre-tie U7.2 and U7.7 (+5V VOUT) at 0.60 mm east of U7 and anchor as U7.2_7.
    vcc_net = canon("+5V")
    u7_e2 = u7_escape_pts["2"]
    u7_e7 = u7_escape_pts["7"]
    u7_bar_x, u7_bar_y = router.to_mm(*router.to_grid(u7_cx + 2.80, u7_cy))
    _emit_poly_tracks(
        board,
        router,
        0,
        [u7_e2, (u7_bar_x, u7_e2[1]), (u7_bar_x, u7_bar_y), (u7_bar_x, u7_e7[1]), u7_e7],
        hc_pwr_w,
        net_items[vcc_net],
    )
    net_pads[vcc_net] = [
        it for it in net_pads[vcc_net] if not (it[0] == "U7" and it[1] in ("2", "7"))
    ] + [("U7", "2_7", u7_bar_x, u7_bar_y, {0})]

    # Pre-connect F1.2 -> C20.1 -> U7.6 escape (VBUS_FUSED) at 0.60 mm on F.Cu.
    f1_p2 = _pad_xy(f1, "2")
    c20_p1 = _pad_xy(footprints["C20"], "1")
    u7_e6 = u7_escape_pts["6"]
    vbus_fused_net = canon("VBUS_FUSED")
    _emit_poly_tracks(
        board,
        router,
        0,
        [
            f1_p2,
            (c20_p1[0], f1_p2[1] - 1.0),
            c20_p1,
            (u7_e6[0], c20_p1[1]),
            u7_e6,
        ],
        hc_pwr_w,
        net_items[vbus_fused_net],
    )
    net_pads.pop(vbus_fused_net, None)

    # Pre-connect C14.1 -> C22.1 -> U7.3 escape (LDO_5V) at 0.60 mm on F.Cu,
    # routing south of TP2.1 so TP2 connects strictly via its 4 thermal relief spokes.
    c14_p1 = _pad_xy(footprints["C14"], "1")
    c22_p1 = _pad_xy(footprints["C22"], "1")
    u7_e3 = u7_escape_pts["3"]
    ldo_net_name = canon("LDO_5V")
    _emit_poly_tracks(
        board,
        router,
        0,
        [
            c14_p1,
            (c14_p1[0], c14_p1[1] + 1.2),
            (c14_p1[0] + 0.8, c22_p1[1]),
            c22_p1,
            (u7_e3[0], c22_p1[1]),
            u7_e3,
        ],
        hc_pwr_w,
        net_items[ldo_net_name],
    )
    net_pads[ldo_net_name] = [
        it
        for it in net_pads[ldo_net_name]
        if not (
            (it[0] == "U7" and it[1] == "3")
            or (it[0] == "C22" and it[1] == "1")
            or (it[0] == "TP2" and it[1] == "1")
        )
    ]

    # Pre-escape U7.1 (GND) east to a dedicated B.Cu GND via inside the U7.2_7 bracket,
    # U7.8 (ST) east to a B.Cu via just below it, and U7.4 (PR1) west toward R21/R22.
    u7_p1 = _pad_xy(u7_fp, "1")
    u7_gnd_vx, u7_gnd_vy = router.to_mm(*router.to_grid(u7_p1[0] + 0.85, u7_p1[1]))
    _emit_poly_tracks(
        board, router, 0, [u7_p1, (u7_gnd_vx, u7_gnd_vy)], lc_pwr_w, gnd_net
    )
    plt.add_via(
        board, u7_gnd_vx, u7_gnd_vy, gnd_net, diam=lc_via_diam, drill=lc_via_drill
    )
    _mark_via(u7_gnd_vx, u7_gnd_vy, gnd_code)

    u7_pad_nets = {p.GetNumber(): p.GetNetname() for p in u7_fp.Pads()}
    u7_p8 = _pad_xy(u7_fp, "8")
    u7_st_net = u7_pad_nets["8"]
    u7_st_vx, u7_st_vy = router.to_mm(*router.to_grid(u7_p8[0] + 0.85, u7_p8[1]))
    _emit_poly_tracks(
        board, router, 0, [u7_p8, (u7_st_vx, u7_st_vy)], sig_w, net_items[u7_st_net]
    )
    plt.add_via(
        board,
        u7_st_vx,
        u7_st_vy,
        net_items[u7_st_net],
        diam=lc_via_diam,
        drill=lc_via_drill,
    )
    _mark_via(u7_st_vx, u7_st_vy, net_items[u7_st_net].GetNetCode())
    net_pads[u7_st_net] = [
        ("U7", "8", u7_st_vx, u7_st_vy, {1})
        if (it[0] == "U7" and it[1] == "8")
        else it
        for it in net_pads[u7_st_net]
    ]

    u7_p4 = _pad_xy(u7_fp, "4")
    u7_pr1_net = u7_pad_nets["4"]
    u7_pr1_ex, u7_pr1_ey = router.to_mm(*router.to_grid(u7_p4[0] - 0.85, u7_p4[1]))
    _emit_poly_tracks(
        board,
        router,
        0,
        [u7_p4, (u7_pr1_ex, u7_pr1_ey)],
        sig_w,
        net_items[u7_pr1_net],
    )
    net_pads[u7_pr1_net] = [
        ("U7", "4", u7_pr1_ex, u7_pr1_ey, {0})
        if (it[0] == "U7" and it[1] == "4")
        else it
        for it in net_pads[u7_pr1_net]
    ]
    # Keep general routing & vias out of U7's 0.50 mm pitch internal pad courtyard.
    router.mark_static_rect(
        0, u7_cx - 1.2, u7_cy - 1.4, u7_cx + 1.2, u7_cy + 1.4, block_via=True
    )

    # 5. Pre-route 45-deg grid-aligned decoupling paths U1.48 <-> C1.1 and U1.24 <-> C2.1 <-> C17.1
    # when those parts are in their nominal positions; otherwise fall back to normal fanout + Steiner routing.
    u1_p48 = _pad_xy(u1, "48")
    u1_p24 = _pad_xy(u1, "24")
    c1_p1 = _pad_xy(footprints["C1"], "1")
    c2_p1 = _pad_xy(footprints["C2"], "1")
    c17_p1 = _pad_xy(footprints["C17"], "1")

    use_pre_c1 = (
        math.hypot(u1_p48[0] - (X0 + 36.325), u1_p48[1] - (Y0 + 26.200)) < 0.05
        and math.hypot(c1_p1[0] - (X0 + 40.800), c1_p1[1] - (Y0 + 24.080)) < 0.25
    )
    use_pre_c2_c17 = (
        math.hypot(u1_p24[0] - (X0 + 30.475), u1_p24[1] - (Y0 + 30.600)) < 0.05
        and math.hypot(c2_p1[0] - (X0 + 26.080), c2_p1[1] - (Y0 + 33.400)) < 0.25
        and math.hypot(c17_p1[0] - (X0 + 26.375), c17_p1[1] - (Y0 + 36.200)) < 0.25
    )

    def _grid_poly_path(
        layer: int, waypoints_mm: list[tuple[float, float]]
    ) -> list[tuple[int, int, int]]:
        pts: list[tuple[int, int, int]] = []
        for idx_w in range(len(waypoints_mm) - 1):
            gx0, gy0 = router.to_grid(*waypoints_mm[idx_w])
            gx1, gy1 = router.to_grid(*waypoints_mm[idx_w + 1])
            steps = max(abs(gx1 - gx0), abs(gy1 - gy0))
            if steps == 0:
                st = (layer, gx0, gy0)
                if not pts or pts[-1] != st:
                    pts.append(st)
                continue
            dx = (gx1 - gx0) // steps
            dy = (gy1 - gy0) // steps
            for k in range(steps + 1):
                st = (layer, gx0 + dx * k, gy0 + dy * k)
                if not pts or pts[-1] != st:
                    pts.append(st)
        return pts

    vcc_code = net_items[vcc_net].GetNetCode()
    vcc_c1_path: list[tuple[int, int, int]] = []
    if use_pre_c1:
        vcc_c1_path = _grid_poly_path(
            0,
            [
                (X0 + 37.00, Y0 + 26.20),
                (X0 + 39.20, Y0 + 24.00),
                (X0 + 40.80, Y0 + 24.00),
            ],
        )
        _emit_poly_tracks(
            board,
            router,
            0,
            [u1_p48, (X0 + 37.00, Y0 + 26.20)],
            0.25,
            net_items[vcc_net],
        )
        for idx_s in range(len(vcc_c1_path) - 1):
            l1, gx1, gy1 = vcc_c1_path[idx_s]
            _, gx2, gy2 = vcc_c1_path[idx_s + 1]
            router.mark_segment(
                l1,
                *router.to_mm(gx1, gy1),
                *router.to_mm(gx2, gy2),
                0.25,
                vcc_code,
            )

    vcc_c2_path: list[tuple[int, int, int]] = []
    vcc_c17_path: list[tuple[int, int, int]] = []
    if use_pre_c2_c17:
        vcc_c2_path = _grid_poly_path(
            0,
            [
                (X0 + 29.80, Y0 + 30.60),
                (X0 + 27.00, Y0 + 33.40),
                (X0 + 26.00, Y0 + 33.40),
            ],
        )
        vcc_c17_path = _grid_poly_path(
            0,
            [
                (X0 + 27.00, Y0 + 33.40),
                (X0 + 27.00, Y0 + 35.60),
                (X0 + 26.40, Y0 + 36.20),
            ],
        )
        _emit_poly_tracks(
            board,
            router,
            0,
            [u1_p24, (X0 + 29.80, Y0 + 30.60)],
            0.25,
            net_items[vcc_net],
        )
        for pre_p in (vcc_c2_path, vcc_c17_path):
            for idx_s in range(len(pre_p) - 1):
                l1, gx1, gy1 = pre_p[idx_s]
                _, gx2, gy2 = pre_p[idx_s + 1]
                router.mark_segment(
                    l1,
                    *router.to_mm(gx1, gy1),
                    *router.to_mm(gx2, gy2),
                    0.25,
                    vcc_code,
                )

    skip_u1_vcc: set[str] = set()
    if use_pre_c1:
        skip_u1_vcc.add("48")
    if use_pre_c2_c17:
        skip_u1_vcc.add("24")
    if skip_u1_vcc:
        net_pads[vcc_net] = [
            it
            for it in net_pads[vcc_net]
            if not (it[0] == "U1" and it[1] in skip_u1_vcc)
        ]

    rst_net = canon("RST")
    u1_p7 = _pad_xy(u1, "7")
    rst_ax, rst_ay = router.to_mm(*router.to_grid(u1_p7[0] - 0.40, u1_p7[1] - 1.875))
    _emit_poly_tracks(
        board,
        router,
        0,
        [
            u1_p7,
            (u1_p7[0], u1_p7[1] - 0.55),
            (rst_ax, u1_p7[1] - 0.95),
            (rst_ax, rst_ay),
        ],
        0.16,
        net_items[rst_net],
    )
    plt.add_via(board, rst_ax, rst_ay, net_items[rst_net], diam=0.55, drill=0.25)
    _mark_via(rst_ax, rst_ay, net_items[rst_net].GetNetCode())
    net_pads[rst_net] = [
        ("U1", "7", rst_ax, rst_ay, {1}) if (it[0] == "U1" and it[1] == "7") else it
        for it in net_pads[rst_net]
    ]

    local_only_nets = {
        canon(n) for n in ("LSE_IN", "LSE_OUT", "VCCA", "PA14")
    }
    u1_row2_vias: list[pcbnew.PCB_VIA] = []
    u1_handled = {"5", "6", "7", "32", "33", "49"} | skip_u1_vcc
    for pad in u1.Pads():
        pnum = pad.GetNumber()
        nname = pad.GetNetname()
        if (
            not nname
            or nname == "GND"
            or nname.startswith("unconnected-")
            or pnum in u1_handled
        ):
            continue
        cx, cy, px0, py0, px1, py1, layers = plt.extract_pad_geometry(pad)
        if not layers:
            continue
        dx_c = cx - u1_cx
        dy_c = cy - u1_cy
        # Rotation-independent staggered fanout at 0.80 mm pitch (even: ext=2.0, odd: ext=3.2).
        if abs(dx_c) >= abs(dy_c):
            side_sign = -1.0 if dx_c < 0 else 1.0
            slot = round((cy - u1_cy + 2.20) / 0.40)
            is_odd = slot % 2 == 1
            ex1 = (px0 - 2.0) if side_sign < 0 else (px1 + 2.0)
            ex = (
                (px0 - 3.2)
                if (side_sign < 0 and is_odd)
                else ((px1 + 3.2) if is_odd else ex1)
            )
            ey = u1_cy + (slot - 5) * 0.80
        else:
            side_sign = -1.0 if dy_c < 0 else 1.0
            slot = round((cx - u1_cx + 2.20) / 0.40)
            is_odd = (slot % 2 == 1) or (pnum == "25")
            ey1 = (py0 - 2.0) if side_sign < 0 else (py1 + 2.0)
            ey = (
                (py0 - 3.2)
                if (side_sign < 0 and is_odd)
                else ((py1 + 3.2) if is_odd else ey1)
            )
            ex = u1_cx + (slot - 5) * 0.80

        egx, egy = router.to_grid(ex, ey)
        sx, sy = router.to_mm(egx, egy)
        mid_x = (
            (px0 - 0.55)
            if (abs(dx_c) >= abs(dy_c) and dx_c < 0)
            else ((px1 + 0.55) if abs(dx_c) >= abs(dy_c) else cx)
        )
        mid_y = (
            (py0 - 0.55)
            if (abs(dy_c) > abs(dx_c) and dy_c < 0)
            else ((py1 + 0.55) if abs(dy_c) > abs(dx_c) else cy)
        )
        if abs(dx_c) >= abs(dy_c):
            r1x = router.to_mm(*router.to_grid(ex1, ey))[0]
            pts_stub = [(cx, cy), (mid_x, mid_y), (r1x, sy)] + (
                [(sx, sy)] if abs(sx - r1x) > 0.05 else []
            )
        else:
            r1y = router.to_mm(*router.to_grid(ex, ey1))[1]
            pts_stub = [(cx, cy), (mid_x, mid_y), (sx, r1y)] + (
                [(sx, sy)] if abs(sy - r1y) > 0.05 else []
            )
        _emit_poly_tracks(
            board,
            router,
            0,
            pts_stub,
            0.16,
            net_items[nname],
        )
        anchor_layers = {0}
        if (
            is_odd
            and nname not in local_only_nets
            and router.can_place_via(egx, egy, net_items[nname].GetNetCode())
        ):
            nc_u1 = net_items[nname].GetNetCode()
            via_obj = plt.add_via(
                board, sx, sy, net_items[nname], diam=0.55, drill=0.25
            )
            u1_row2_vias.append(via_obj)
            _mark_via(sx, sy, nc_u1)
            anchor_layers = {0, 1}

        net_pads[nname] = [
            ("U1", pnum, sx, sy, anchor_layers)
            if (it[0] == "U1" and it[1] == pnum)
            else it
            for it in net_pads[nname]
        ]

    # Anchor U3's F.Cu-only LDO_5V thermal pour polygon relative to U3 placement/orientation.
    u3_fp = footprints["U3"]
    for p_u3 in u3_fp.Pads():
        if p_u3.GetNumber() == "2":
            p_u3.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    u3_pos = u3_fp.GetPosition()
    u3_x, u3_y = pcbnew.ToMM(u3_pos.x), pcbnew.ToMM(u3_pos.y)
    u3_rad = math.radians(-u3_fp.GetOrientationDegrees())
    u3_cos, u3_sin = math.cos(u3_rad), math.sin(u3_rad)
    # Local polygon in U3 frame (at nominal pos=(46.8, 10.6), rot=180 -> board = u3 - local).
    ldo_pour_local_u3: tuple[tuple[float, float], ...] = (
        (6.1, 5.0),
        (-1.6, 5.0),
        (-1.6, 0.9),
        (-5.4, 0.9),
        (-5.4, -1.6),
        (-20.4, -1.6),
        (-20.4, -5.2),
        (-12.1, -5.2),
        (-12.1, -7.2),
        (-10.0, -7.2),
        (-10.0, -6.6),
        (-7.7, -6.6),
        (-7.7, -3.4),
        (-4.8, -3.4),
        (-4.8, -0.9),
        (-1.6, -0.9),
        (-1.6, -7.4),
        (6.1, -7.4),
    )
    ldo_pour_poly: tuple[tuple[float, float], ...] = tuple(
        (
            u3_x + lx * u3_cos - ly * u3_sin,
            u3_y + lx * u3_sin + ly * u3_cos,
        )
        for lx, ly in ldo_pour_local_u3
    )

    def _in_ldo_pour(x_mm: float, y_mm: float) -> bool:
        return _point_in_polygon(x_mm, y_mm, ldo_pour_poly)

    # 6. Pre-place immediate SMD GND stitching vias on F.Cu (and B.Cu if any),
    # excluding U3's LDO_5V F.Cu thermal pour polygon so 0 GND vias puncture LDO_5V.
    for _, gnd_layer, px, py in gnd_smd_pads:
        gnd_cu = pcbnew.B_Cu if gnd_layer == 1 else pcbnew.F_Cu
        pgx, pgy = router.to_grid(px, py)
        placed = False
        for r in range(3, 18):
            for dx, dy in (
                (0, r),
                (0, -r),
                (r, 0),
                (-r, 0),
                (r, r),
                (-r, r),
                (r, -r),
                (-r, -r),
            ):
                vgx, vgy = pgx + dx, pgy + dy
                if (
                    2 <= vgx < router.nx - 2
                    and 2 <= vgy < router.ny - 2
                    and router.can_place_via(vgx, vgy, gnd_code)
                    and router.line_passable(gnd_layer, pgx, pgy, vgx, vgy, gnd_code)
                ):
                    vx, vy = router.to_mm(vgx, vgy)
                    if _in_ldo_pour(vx, vy):
                        continue
                    plt.add_via(board, vx, vy, gnd_net, diam=0.55, drill=0.25)
                    plt.add_track(board, gnd_cu, px, py, vx, vy, sig_w, gnd_net)
                    _mark_via(vx, vy, gnd_code)
                    router.mark_segment(gnd_layer, px, py, vx, vy, sig_w, gnd_code)
                    placed = True
                    break
            if placed:
                break

    # 7. Route all remaining nets with retry-promotion BEFORE emitting tracks/vias to board.
    # Power nets use 0.80 mm edge clearance; signal nets enforce >= 1.65 mm edge clearance (BE-001).
    # Enforce U3's LDO_5V heat-dispersal pour as a keepout for non-LDO_5V F.Cu traces,
    # all B.Cu traces (preserving solid B.Cu GND under U3), and all new vias.
    ldo_static_block = [
        bytearray(router.static_block[0]),
        bytearray(router.static_block[1]),
    ]
    power_static_block = [
        bytearray(router.static_block[0]),
        bytearray(router.static_block[1]),
    ]
    sig_static_block = [
        bytearray(router.static_block[0]),
        bytearray(router.static_block[1]),
    ]
    ldo_xs = [pt[0] for pt in ldo_pour_poly]
    ldo_ys = [pt[1] for pt in ldo_pour_poly]
    ldo_x0, ldo_x1 = min(ldo_xs) - 0.50, max(ldo_xs) + 0.50
    ldo_y0, ldo_y1 = min(ldo_ys) - 0.50, max(ldo_ys) + 0.50
    for gy in range(router.ny):
        py_mm = router.y0 + gy * step
        if not (ldo_y0 <= py_mm <= ldo_y1):
            continue
        row = gy * router.nx
        for gx in range(router.nx):
            px_mm = router.x0 + gx * step
            if not (ldo_x0 <= px_mm <= ldo_x1):
                continue
            idx_c = row + gx
            if _in_or_near_poly(px_mm, py_mm, ldo_pour_poly, 0.25):
                power_static_block[0][idx_c] = 1
                sig_static_block[0][idx_c] = 1
            if (u3_x - 6.3 <= px_mm <= u3_x + 3.8) and (u3_y - 5.2 <= py_mm <= u3_y + 3.9):
                ldo_static_block[1][idx_c] = 1
                power_static_block[1][idx_c] = 1
                sig_static_block[1][idx_c] = 1
            if _in_or_near_poly(px_mm, py_mm, ldo_pour_poly, 0.35):
                router.via_block[idx_c] = 1

    sig_edge_margin = 1.65
    for gy in range(router.ny):
        py_loc = router.y0 + gy * step - Y0
        row = gy * router.nx
        for gx in range(router.nx):
            idx_c = row + gx
            if sig_static_block[0][idx_c] and sig_static_block[1][idx_c]:
                continue
            px_loc = router.x0 + gx * step - X0
            for i in range(n_verts):
                ax, ay = UNO_POLYGON_LOCAL[i]
                bx, by = UNO_POLYGON_LOCAL[(i + 1) % n_verts]
                if _dist_point_to_segment(px_loc, py_loc, ax, ay, bx, by) < sig_edge_margin:
                    sig_static_block[0][idx_c] = 1
                    sig_static_block[1][idx_c] = 1
                    break

    snapshot_owner = [list(router.owner[0]), list(router.owner[1])]
    snapshot_via = bytearray(router.via_block)
    priority_sigs = {canon("VCCA"), canon("PA13"), canon("PA14")}
    mandatory_trunk_pins: dict[str, set[tuple[str, str]]] = {
        canon("VBUS_FUSED"): {("F1", "2"), ("C20", "1"), ("U7", "6")},
        canon("VIN_RAW"): {("J4", "1"), ("D1", "2")},
        canon("VIN"): {("D1", "1"), ("A1", "8"), ("C13", "1"), ("U3", "3")},
        canon("LDO_5V"): {("U3", "2"), ("C14", "1"), ("C22", "1"), ("U7", "3")},
        canon("+5V"): {("U7", "2_7"), ("A1", "5")},
    }

    @dataclass(frozen=True)
    class _RouteStyle:
        width: float
        via_diam: float
        via_drill: float

    hc_style = _RouteStyle(hc_pwr_w, hc_via_diam, hc_via_drill)
    lc_pwr_style = _RouteStyle(lc_pwr_w, lc_via_diam, lc_via_drill)
    sig_style = _RouteStyle(sig_w, lc_via_diam, lc_via_drill)

    @dataclass(frozen=True)
    class _MstEdge:
        u: int
        v: int
        is_trunk: bool

    be001_guarded: set[str] = {
        canon(n)
        for n in (
            "PB3",
            "PB6",
            "PB7",
            "PB8",
            "PB12",
            "I2C1_SDA",
            "I2C2_SCL",
            "PA4",
            "PA6",
        )
    }

    def _run_general_routing(
        promoted: list[str],
    ) -> tuple[str | None, str, list[tuple]]:
        router.owner = [list(snapshot_owner[0]), list(snapshot_owner[1])]
        router.via_block = bytearray(snapshot_via)
        payloads: list[tuple] = []

        promoted_rank = {name: idx for idx, name in enumerate(promoted)}

        def _sort_key(name: str) -> tuple[int, float, str]:
            pts = net_pads[name]
            xs = [pt[2] for pt in pts]
            ys = [pt[3] for pt in pts]
            span = (max(xs) - min(xs)) + (max(ys) - min(ys))
            if name in priority_sigs:
                return (-5, span, name)
            if name in promoted_rank:
                return (-4, float(promoted_rank[name]), name)
            has_u1_fcu = any(pt[0] == "U1" and pt[4] == {0} for pt in pts)
            if has_u1_fcu and name not in power_net_set:
                return (-3, span, name)
            if name in high_current_net_set:
                return (-2, span, name)
            has_u1 = any(pt[0] == "U1" for pt in pts)
            if has_u1 and name not in power_net_set:
                return (-1, span, name)
            if name in power_net_set:
                return (0, span, name)
            return (1, span, name)

        for net_name in sorted(net_pads, key=_sort_key):
            if net_name == canon("LDO_5V"):
                router.static_block = ldo_static_block
            elif net_name not in power_net_set and net_name in be001_guarded:
                router.static_block = sig_static_block
            else:
                router.static_block = power_static_block
            pads = net_pads[net_name]
            if len(pads) < 2:
                continue
            net_item = net_items[net_name]
            ncode = net_item.GetNetCode()
            is_hc_net = net_name in high_current_net_set
            trunk_pin_set = mandatory_trunk_pins.get(net_name, set())
            trunk_index_set = {
                idx_p_t
                for idx_p_t, (ref_t, pin_t, *_) in enumerate(pads)
                if (ref_t, pin_t) in trunk_pin_set
            }
            base_w = lc_pwr_w if net_name in power_net_set else sig_w

            anchors: list[tuple[float, float, set[int], tuple[int, int]]] = []
            for _, _, cx, cy, layers in pads:
                gx, gy = router.to_grid(cx, cy)
                anchors.append((cx, cy, layers, (gx, gy)))

            n_pts = len(anchors)
            parent_uf = list(range(n_pts))

            def _uf_find(idx: int, par: list[int] = parent_uf) -> int:
                while par[idx] != idx:
                    par[idx] = par[par[idx]]
                    idx = par[idx]
                return idx

            def _uf_union(a: int, b: int, par: list[int] = parent_uf) -> None:
                ra, rb = _uf_find(a, par), _uf_find(b, par)
                if ra != rb:
                    par[rb] = ra

            grid_to_idx: dict[tuple[int, int], list[int]] = {}
            for idx_a, (_, _, _, gp) in enumerate(anchors):
                grid_to_idx.setdefault(gp, []).append(idx_a)
            for idxs in grid_to_idx.values():
                for i_pos, ia in enumerate(idxs):
                    for ib in idxs[i_pos + 1 :]:
                        if anchors[ia][2] & anchors[ib][2]:
                            _uf_union(ia, ib)

            vcc_c1_idx: int | None = None
            vcc_c2_idx: int | None = None
            vcc_c17_idx: int | None = None
            if net_name == vcc_net and (use_pre_c1 or use_pre_c2_c17):
                for idx_p_a, pad_info in enumerate(pads):
                    if use_pre_c1 and pad_info[0] == "C1" and pad_info[1] == "1":
                        vcc_c1_idx = idx_p_a
                    elif use_pre_c2_c17 and pad_info[0] == "C2" and pad_info[1] == "1":
                        vcc_c2_idx = idx_p_a
                    elif use_pre_c2_c17 and pad_info[0] == "C17" and pad_info[1] == "1":
                        vcc_c17_idx = idx_p_a
                if (
                    use_pre_c2_c17
                    and vcc_c2_idx is not None
                    and vcc_c17_idx is not None
                ):
                    _uf_union(vcc_c2_idx, vcc_c17_idx)

            edges: list[_MstEdge] = []

            def _append_mst_edges(
                candidates: Sequence[int],
                is_trunk: bool,
                pts: Sequence[tuple[float, float, set[int], tuple[int, int]]] = anchors,
                out_edges: list[_MstEdge] = edges,
            ) -> None:
                if len(candidates) < 2:
                    return
                while len({_uf_find(i) for i in candidates}) > 1:
                    best_d = 1e18
                    best_pair = (candidates[0], candidates[1])
                    for pos_u, u in enumerate(candidates):
                        ru = _uf_find(u)
                        for v in candidates[pos_u + 1 :]:
                            if _uf_find(v) == ru:
                                continue
                            d = math.hypot(
                                pts[u][0] - pts[v][0],
                                pts[u][1] - pts[v][1],
                            )
                            if d < best_d:
                                best_d = d
                                best_pair = (u, v)
                    _uf_union(best_pair[0], best_pair[1])
                    out_edges.append(_MstEdge(best_pair[0], best_pair[1], is_trunk))

            _append_mst_edges(sorted(trunk_index_set), True)
            _append_mst_edges(list(range(n_pts)), False)

            comp_par = list(range(n_pts))
            comp_states: dict[int, set[tuple[int, int, int]]] = {
                i: {(ly, anchors[i][3][0], anchors[i][3][1]) for ly in anchors[i][2]}
                for i in range(n_pts)
            }
            comp_members: dict[int, set[int]] = {i: {i} for i in range(n_pts)}

            def _cfind(idx: int, par: list[int] = comp_par) -> int:
                while par[idx] != idx:
                    par[idx] = par[par[idx]]
                    idx = par[idx]
                return idx

            def _cunion(
                a: int,
                b: int,
                extra: set[tuple[int, int, int]],
                cpar: list[int] = comp_par,
                cstates: dict[int, set[tuple[int, int, int]]] = comp_states,
                cmembers: dict[int, set[int]] = comp_members,
            ) -> None:
                ra, rb = _uf_find(a, cpar), _uf_find(b, cpar)
                if ra != rb:
                    cpar[rb] = ra
                    cstates[ra] = cstates[ra] | cstates[rb] | extra
                    cmembers[ra] = cmembers[ra] | cmembers[rb]
                else:
                    cstates[ra] = cstates[ra] | extra

            for idxs in grid_to_idx.values():
                for i_pos, ia in enumerate(idxs):
                    for ib in idxs[i_pos + 1 :]:
                        if anchors[ia][2] & anchors[ib][2]:
                            _cunion(ia, ib, set())

            all_paths: list[tuple[list[tuple[int, int, int]], _RouteStyle]] = []
            junctions: set[tuple[int, int, int]] = set()
            anchor_used_layers: dict[int, set[int]] = {}

            if net_name == vcc_net and (use_pre_c1 or use_pre_c2_c17):
                if use_pre_c1 and vcc_c1_idx is not None:
                    comp_states[_cfind(vcc_c1_idx)] |= set(vcc_c1_path)
                    all_paths.append((vcc_c1_path, lc_pwr_style))
                    junctions.add(vcc_c1_path[0])
                    junctions.add(vcc_c1_path[-1])
                    anchor_used_layers.setdefault(vcc_c1_idx, set()).add(0)
                if (
                    use_pre_c2_c17
                    and vcc_c2_idx is not None
                    and vcc_c17_idx is not None
                ):
                    _cunion(
                        vcc_c2_idx,
                        vcc_c17_idx,
                        set(vcc_c2_path) | set(vcc_c17_path),
                    )
                    all_paths.append((vcc_c2_path, lc_pwr_style))
                    all_paths.append((vcc_c17_path, lc_pwr_style))
                    junctions.add(vcc_c2_path[0])
                    junctions.add(vcc_c2_path[-1])
                    junctions.add(vcc_c17_path[0])
                    junctions.add(vcc_c17_path[-1])
                    anchor_used_layers.setdefault(vcc_c2_idx, set()).add(0)
                    anchor_used_layers.setdefault(vcc_c17_idx, set()).add(0)

            for edge in edges:
                u, v, is_trunk_edge = edge.u, edge.v, edge.is_trunk
                ru, rv = _cfind(u), _cfind(v)
                if ru == rv:
                    continue
                su = comp_states[ru]
                sv = comp_states[rv]
                shared = sorted(su & sv)
                if shared:
                    sh = shared[0]
                    merged_members = comp_members[ru] | comp_members[rv]
                    for idx_m in grid_to_idx.get((sh[1], sh[2]), ()):
                        if sh[0] in anchors[idx_m][2] and idx_m in merged_members:
                            anchor_used_layers.setdefault(idx_m, set()).add(sh[0])
                    junctions.add(sh)
                    _cunion(ru, rv, set())
                    continue

                if len(su) >= len(sv):
                    starts = sorted(su)
                    targets = set(sv)
                else:
                    starts = sorted(sv)
                    targets = set(su)

                if is_trunk_edge:
                    style = hc_style
                elif is_hc_net or net_name in power_net_set:
                    style = lc_pwr_style
                else:
                    style = sig_style

                dist_uv = math.hypot(
                    anchors[u][0] - anchors[v][0], anchors[u][1] - anchors[v][1]
                )
                has_fcu_s = any(s[0] == 0 for s in starts)
                has_fcu_t = any(t[0] == 0 for t in targets)
                if is_trunk_edge:
                    pref = 0 if (has_fcu_s and has_fcu_t) else None
                else:
                    pref = 0 if (has_fcu_s and has_fcu_t and dist_uv <= 14.0) else None
                path = router.route(
                    starts,
                    targets,
                    ncode,
                    preferred_layer=pref,
                    track_width=style.width,
                    via_diam=style.via_diam,
                )
                if path is None:
                    path = router.route(
                        starts,
                        targets,
                        ncode,
                        preferred_layer=None,
                        track_width=style.width,
                        via_diam=style.via_diam,
                    )
                if path is None:
                    return (
                        net_name,
                        f"Failed to route net {net_name}: {anchors[u]} -> {anchors[v]}",
                        [],
                    )

                junctions.add(path[0])
                junctions.add(path[-1])
                merged_members = comp_members[ru] | comp_members[rv]
                for end_st in (path[0], path[-1]):
                    for idx_m in grid_to_idx.get((end_st[1], end_st[2]), ()):
                        if end_st[0] in anchors[idx_m][2] and idx_m in merged_members:
                            anchor_used_layers.setdefault(idx_m, set()).add(end_st[0])
                all_paths.append((path, style))
                _cunion(ru, rv, set(path))

                for idx_p in range(len(path) - 1):
                    l1, gx1, gy1 = path[idx_p]
                    l2, gx2, gy2 = path[idx_p + 1]
                    ax, ay = router.to_mm(gx1, gy1)
                    bx, by = router.to_mm(gx2, gy2)
                    if l1 != l2:
                        if router.tht_pad_grid.get((gx1, gy1)) != ncode:
                            _mark_via(ax, ay, ncode, via_diam=style.via_diam)
                    else:
                        router.mark_segment(l1, ax, ay, bx, by, style.width, ncode)

            payloads.append(
                (
                    net_item,
                    ncode,
                    base_w,
                    trunk_index_set,
                    anchors,
                    anchor_used_layers,
                    grid_to_idx,
                    all_paths,
                    junctions,
                )
            )

        return (None, "", payloads)

    promoted_nets: list[str] = []
    seen_states: set[tuple[tuple[str, ...], frozenset[str]]] = set()
    failed_net: str | None = None
    last_err = ""
    routed_payloads: list[tuple] = []
    last_be001: set[str] = set()
    for _ in range(50):
        state_key = (tuple(promoted_nets), frozenset(be001_guarded))
        if state_key in seen_states:
            break
        seen_states.add(state_key)
        failed_net, last_err, routed_payloads = _run_general_routing(promoted_nets)
        if failed_net is None:
            bad_be001: set[str] = set()
            for net_item_r, _, _, _, _, _, _, all_paths_r, junctions_r in routed_payloads:
                nm_r = net_item_r.GetNetname()
                if nm_r in power_net_set or nm_r == "GND":
                    continue
                for path_r, _ in all_paths_r:
                    merged_r = plt._merge_collinear_path(path_r, junctions_r)
                    for idx_r in range(len(merged_r) - 1):
                        l1, gx1, gy1 = merged_r[idx_r]
                        l2, gx2, gy2 = merged_r[idx_r + 1]
                        if l1 != l2:
                            continue
                        ax, ay = router.to_mm(gx1, gy1)
                        bx, by = router.to_mm(gx2, gy2)
                        mx = 0.5 * (ax + bx) - X0
                        my = 0.5 * (ay + by) - Y0
                        d_e = min(
                            _dist_point_to_segment(
                                mx,
                                my,
                                *UNO_POLYGON_LOCAL[i],
                                *UNO_POLYGON_LOCAL[(i + 1) % n_verts],
                            )
                            for i in range(n_verts)
                        )
                        if d_e < 1.62:
                            bad_be001.add(nm_r)
            last_be001 = bad_be001
            new_bad = bad_be001 - be001_guarded
            if new_bad:
                be001_guarded |= new_bad
                continue
            break
        if failed_net not in promoted_nets:
            promoted_nets.append(failed_net)
        else:
            idx_f = promoted_nets.index(failed_net)
            if idx_f == 0:
                break
            cand = list(promoted_nets)
            cand.insert(max(0, idx_f - 2), cand.pop(idx_f))
            if (tuple(cand), frozenset(be001_guarded)) in seen_states:
                cand = list(promoted_nets)
                cand.insert(max(0, idx_f - 3), cand.pop(idx_f))
            if (tuple(cand), frozenset(be001_guarded)) in seen_states:
                cand = list(promoted_nets)
                cand.insert(0, cand.pop(idx_f))
            promoted_nets = cand

    if failed_net is not None:
        raise RuntimeError(last_err)
    if last_be001:
        raise RuntimeError(f"BE-001 edge clearance guard exhausted on nets: {sorted(last_be001)}")
    router.static_block = power_static_block

    for (
        net_item,
        ncode,
        base_w,
        trunk_index_set,
        anchors,
        anchor_used_layers,
        grid_to_idx,
        all_paths,
        junctions,
    ) in routed_payloads:
        for idx_a, (cx, cy, layers, gp) in enumerate(anchors):
            used_ly = anchor_used_layers.get(idx_a)
            if used_ly is None:
                partner_layers: set[int] = set()
                for co_i in grid_to_idx.get(gp, ()):
                    if co_i != idx_a and co_i in anchor_used_layers:
                        partner_layers |= anchor_used_layers[co_i]
                if not partner_layers:
                    continue
                common = layers & partner_layers
                used_ly = common if common else {min(layers)}
            sx, sy = router.to_mm(gp[0], gp[1])
            if math.hypot(cx - sx, cy - sy) > 0.01:
                stub_w = (
                    hc_pwr_w if idx_a in trunk_index_set else min(base_w, 0.25)
                )
                for ly in sorted(used_ly & layers):
                    ly_id = pcbnew.B_Cu if ly == 1 else pcbnew.F_Cu
                    plt.add_track(board, ly_id, cx, cy, sx, sy, stub_w, net_item)

        emitted_vias: set[tuple[int, int]] = set()
        for path, style in all_paths:
            merged = plt._merge_collinear_path(path, junctions)
            for idx_p in range(len(merged) - 1):
                l1, gx1, gy1 = merged[idx_p]
                l2, gx2, gy2 = merged[idx_p + 1]
                ax, ay = router.to_mm(gx1, gy1)
                bx, by = router.to_mm(gx2, gy2)
                if l1 != l2:
                    if (
                        router.tht_pad_grid.get((gx1, gy1)) != ncode
                        and (gx1, gy1) not in emitted_vias
                    ):
                        plt.add_via(
                            board,
                            ax,
                            ay,
                            net_item,
                            diam=style.via_diam,
                            drill=style.via_drill,
                        )
                        emitted_vias.add((gx1, gy1))
                else:
                    ly_id = pcbnew.F_Cu if l1 == 0 else pcbnew.B_Cu
                    plt.add_track(board, ly_id, ax, ay, bx, by, style.width, net_item)

    # Prune any pre-placed U1 row2 escape via if no B.Cu track touches it (avoids via_dangling).
    bcu_endpoints: set[tuple[int, int]] = set()
    for trk in board.GetTracks():
        if not isinstance(trk, pcbnew.PCB_VIA) and trk.GetLayer() == pcbnew.B_Cu:
            s_p = trk.GetStart()
            e_p = trk.GetEnd()
            bcu_endpoints.add((s_p.x, s_p.y))
            bcu_endpoints.add((e_p.x, e_p.y))
    for via_obj in u1_row2_vias:
        vp = via_obj.GetPosition()
        if (vp.x, vp.y) not in bcu_endpoints:
            board.Delete(via_obj)

    # 8. Pour F.Cu LDO_5V thermal zone (priority 1) and F.Cu/B.Cu GND zones (priority 0)
    # FIRST so stitching vias only land in filled dual-layer GND outside LDO_5V.
    ldo_net = net_items[canon("LDO_5V")]
    ldo_zone = pcbnew.ZONE(board)
    ldo_zone.SetLayer(pcbnew.F_Cu)
    ldo_zone.SetNet(ldo_net)
    ldo_zone.SetAssignedPriority(1)
    ldo_zone.SetLocalClearance(pcbnew.FromMM(0.20))
    ldo_zone.SetMinThickness(pcbnew.FromMM(0.15))
    ldo_zone.SetThermalReliefGap(pcbnew.FromMM(0.25))
    ldo_zone.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.25))
    if hasattr(pcbnew, "ISLAND_REMOVAL_MODE_ALWAYS"):
        ldo_zone.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    ldo_outline = ldo_zone.Outline()
    ldo_outline.NewOutline()
    for px, py in ldo_pour_poly:
        ldo_outline.Append(pcbnew.VECTOR2I(pcbnew.FromMM(px), pcbnew.FromMM(py)))
    board.Add(ldo_zone)

    zone_poly = _inset_uno_polygon(edge_clr)
    zones_by_layer: dict[int, pcbnew.ZONE] = {}
    for layer_id in (pcbnew.F_Cu, pcbnew.B_Cu):
        zone = pcbnew.ZONE(board)
        zone.SetLayer(layer_id)
        zone.SetNet(gnd_net)
        zone.SetAssignedPriority(0)
        zone.SetLocalClearance(pcbnew.FromMM(0.20))
        zone.SetMinThickness(pcbnew.FromMM(0.15))
        zone.SetThermalReliefGap(pcbnew.FromMM(0.25))
        zone.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.25))
        if hasattr(pcbnew, "ISLAND_REMOVAL_MODE_ALWAYS"):
            zone.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        outline = zone.Outline()
        outline.NewOutline()
        for px, py in zone_poly:
            outline.Append(pcbnew.VECTOR2I(pcbnew.FromMM(px), pcbnew.FromMM(py)))
        board.Add(zone)
        zones_by_layer[layer_id] = zone

    board.BuildConnectivity()
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())

    # 9. Place GND stitching vias around every non-GND signal via (RP-001 <= 2.8 mm)
    # strictly outside U3's LDO_5V F.Cu thermal pour.
    f_zone = zones_by_layer[pcbnew.F_Cu]
    b_zone = zones_by_layer[pcbnew.B_Cu]

    def _dual_gnd_filled(vx_mm: float, vy_mm: float) -> bool:
        if _in_ldo_pour(vx_mm, vy_mm):
            return False
        pt = pcbnew.VECTOR2I(pcbnew.FromMM(vx_mm), pcbnew.FromMM(vy_mm))
        return bool(
            f_zone.HitTestFilledArea(pcbnew.F_Cu, pt)
            and b_zone.HitTestFilledArea(pcbnew.B_Cu, pt)
        )

    def _bcu_gnd_filled(vx_mm: float, vy_mm: float) -> bool:
        if _in_ldo_pour(vx_mm, vy_mm):
            return False
        pt = pcbnew.VECTOR2I(pcbnew.FromMM(vx_mm), pcbnew.FromMM(vy_mm))
        return bool(b_zone.HitTestFilledArea(pcbnew.B_Cu, pt))

    all_obstacles = _ViaObstacles(segments=[], vias=[], pads=[])
    for trk in board.GetTracks():
        if isinstance(trk, pcbnew.PCB_VIA):
            via_pos = trk.GetPosition()
            all_obstacles.vias.append(
                (
                    pcbnew.ToMM(via_pos.x),
                    pcbnew.ToMM(via_pos.y),
                    pcbnew.ToMM(trk.GetWidth(pcbnew.F_Cu)) * 0.5,
                )
            )
        elif trk.GetNetCode() != gnd_code:
            start_pt = trk.GetStart()
            end_pt = trk.GetEnd()
            all_obstacles.segments.append(
                (
                    pcbnew.ToMM(start_pt.x),
                    pcbnew.ToMM(start_pt.y),
                    pcbnew.ToMM(end_pt.x),
                    pcbnew.ToMM(end_pt.y),
                    pcbnew.ToMM(trk.GetWidth()) * 0.5,
                )
            )
    fid_pts: list[tuple[float, float]] = []
    for ref, fp in footprints.items():
        if ref.startswith("FID"):
            fid_pos = fp.GetPosition()
            fid_pts.append((pcbnew.ToMM(fid_pos.x), pcbnew.ToMM(fid_pos.y)))
            continue
        for pad in fp.Pads():
            _, _, _, _, _, _, pad_layers = plt.extract_pad_geometry(pad)
            drill_mm = pcbnew.ToMM(pad.GetDrillSize().x)
            if not pad_layers and drill_mm <= 0.0:
                continue
            pad_bbox = pad.GetBoundingBox()
            pad_x0 = pcbnew.ToMM(pad_bbox.GetLeft())
            pad_y0 = pcbnew.ToMM(pad_bbox.GetTop())
            pad_x1 = pcbnew.ToMM(pad_bbox.GetRight())
            pad_y1 = pcbnew.ToMM(pad_bbox.GetBottom())
            if not pad_layers and drill_mm > 0.0:
                pad_x0 -= 0.15
                pad_y0 -= 0.15
                pad_x1 += 0.15
                pad_y1 += 0.15
            all_obstacles.pads.append((pad_x0, pad_y0, pad_x1, pad_y1))

    qr_x0, qr_y0 = B(qx0 - 0.50, qy0 - 0.50)
    qr_x1, qr_y1 = B(qx1 + 0.50, qy1 + 0.50)
    poly_edges = [
        (UNO_POLYGON_LOCAL[i], UNO_POLYGON_LOCAL[(i + 1) % n_verts])
        for i in range(n_verts)
    ]

    def _via_min_clr(
        xm: float,
        ym: float,
        local_obstacles: _ViaObstacles,
        via_radius_mm: float = 0.275,
        min_clr_mm: float = 0.18,
    ) -> float:
        if _in_ldo_pour(xm, ym):
            return -1.0
        lx_m, ly_m = xm - X0, ym - Y0
        if not _point_in_polygon(lx_m, ly_m, UNO_POLYGON_LOCAL):
            return -1.0
        if qr_x0 <= xm <= qr_x1 and qr_y0 <= ym <= qr_y1:
            return -1.0
        if abs(xm - y1x) < 1.80 and abs(ym - y1y) < 1.80:
            return -1.0
        for fx, fy in fid_pts:
            if math.hypot(xm - fx, ym - fy) < 1.40:
                return -1.0
        min_clearance = 1e9
        for (edge_ax, edge_ay), (edge_bx, edge_by) in poly_edges:
            edge_clr = (
                _dist_point_to_segment(lx_m, ly_m, edge_ax, edge_ay, edge_bx, edge_by)
                - via_radius_mm
            )
            if edge_clr < 0.45:
                return -1.0
            min_clearance = min(min_clearance, edge_clr)
        for seg_ax, seg_ay, seg_bx, seg_by, half_width in local_obstacles.segments:
            seg_clr = (
                _dist_point_to_segment(xm, ym, seg_ax, seg_ay, seg_bx, seg_by)
                - half_width
                - via_radius_mm
            )
            if seg_clr < min_clr_mm:
                return seg_clr
            min_clearance = min(min_clearance, seg_clr)
        for via_x, via_y, via_obs_radius in local_obstacles.vias:
            via_clr = math.hypot(xm - via_x, ym - via_y) - via_obs_radius - via_radius_mm
            if via_clr < min_clr_mm:
                return via_clr
            min_clearance = min(min_clearance, via_clr)
        for pad_x0, pad_y0, pad_x1, pad_y1 in local_obstacles.pads:
            pad_dx = max(0.0, pad_x0 - xm, xm - pad_x1)
            pad_dy = max(0.0, pad_y0 - ym, ym - pad_y1)
            pad_clr = math.hypot(pad_dx, pad_dy) - via_radius_mm
            if pad_clr < min_clr_mm:
                return pad_clr
            min_clearance = min(min_clearance, pad_clr)
        return min_clearance

    stitch_offsets = _circular_offsets(step, 0.6, 2.8)
    fine_step = 0.10
    fine_offsets = _circular_offsets(fine_step, 0.6, 2.85)
    existing_gnd_vias: list[tuple[float, float]] = [
        (pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetPosition().y))
        for t in board.GetTracks()
        if isinstance(t, pcbnew.PCB_VIA) and t.GetNetname() == "GND"
    ]
    sig_vias = [
        (pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetPosition().y))
        for t in board.GetTracks()
        if isinstance(t, pcbnew.PCB_VIA) and t.GetNetname() != "GND"
    ]
    for svx, svy in sig_vias:
        if existing_gnd_vias and min(
            math.hypot(svx - gx, svy - gy) for gx, gy in existing_gnd_vias
        ) <= 2.5:
            continue
        placed_gnd = False
        sgx, sgy = router.to_grid(svx, svy)
        for _, dx, dy in stitch_offsets:
            vgx, vgy = sgx + dx, sgy + dy
            if (
                2 <= vgx < router.nx - 2
                and 2 <= vgy < router.ny - 2
                and router.can_place_via(vgx, vgy, gnd_code)
            ):
                vx, vy = router.to_mm(vgx, vgy)
                if _dual_gnd_filled(vx, vy):
                    plt.add_via(board, vx, vy, gnd_net, diam=0.55, drill=0.25)
                    _mark_via(vx, vy, gnd_code)
                    all_obstacles.vias.append((vx, vy, 0.275))
                    existing_gnd_vias.append((vx, vy))
                    placed_gnd = True
                    break
        if placed_gnd:
            continue

        # Tier 2/3/4: exact DRC-clearance circular search around dense BGA/QFN fanouts
        local_obstacles = _filter_local_obstacles(
            all_obstacles, svx - 3.4, svy - 3.4, svx + 3.4, svy + 3.4
        )
        for via_diam, via_drill, min_clearance, fill_fn in (
            (0.55, 0.25, 0.18, _dual_gnd_filled),
            (0.45, 0.20, 0.16, _dual_gnd_filled),
            (0.45, 0.20, 0.16, _bcu_gnd_filled),
        ):
            via_radius = via_diam * 0.5
            for _, dx, dy in fine_offsets:
                vx = round(svx + dx * fine_step, 3)
                vy = round(svy + dy * fine_step, 3)
                if fill_fn(vx, vy) and _via_min_clr(
                    vx, vy, local_obstacles, via_radius, min_clearance
                ) >= min_clearance:
                    plt.add_via(
                        board, vx, vy, gnd_net, diam=via_diam, drill=via_drill
                    )
                    _mark_via(vx, vy, gnd_code)
                    all_obstacles.vias.append((vx, vy, via_radius))
                    existing_gnd_vias.append((vx, vy))
                    placed_gnd = True
                    break
            if placed_gnd:
                break

    gx_step = round(7.5 / step)
    for gy in range(8, router.ny - 8, gx_step):
        for gx in range(8, router.nx - 8, gx_step):
            if router.can_place_via(gx, gy, gnd_code):
                vx, vy = router.to_mm(gx, gy)
                if _dual_gnd_filled(vx, vy):
                    plt.add_via(board, vx, vy, gnd_net, diam=0.55, drill=0.25)
                    _mark_via(vx, vy, gnd_code)
                    all_obstacles.vias.append((vx, vy, 0.275))

    # Targeted perimeter GND stitching along the open left-edge copper and near U6.
    perimeter_gnd_targets: tuple[tuple[float, float], ...] = (
        B(3.6, 4.4),
        B(1.6, 12.2),
        B(1.6, 28.2),
        B(6.4, 36.4),
        B(4.2, 44.8),
        B(4.0, 48.6),
        B(67.4, 43.4),
        B(67.4, 52.0),
    )
    missed_perimeter: list[tuple[float, float]] = []
    for vx, vy in perimeter_gnd_targets:
        local_obstacles = _filter_local_obstacles(
            all_obstacles, vx - 1.5, vy - 1.5, vx + 1.5, vy + 1.5
        )
        if (
            _dual_gnd_filled(vx, vy)
            and _via_min_clr(vx, vy, local_obstacles, 0.275, 0.18) >= 0.18
        ):
            plt.add_via(board, vx, vy, gnd_net, diam=0.55, drill=0.25)
            _mark_via(vx, vy, gnd_code)
            all_obstacles.vias.append((vx, vy, 0.275))
        else:
            missed_perimeter.append((round(vx, 3), round(vy, 3)))
    if missed_perimeter:
        raise RuntimeError(
            f"Perimeter GND stitching via(s) failed clearance/fill: {missed_perimeter}"
        )

    # 10. Discover and stitch isolated GND islands across both layers before final island removal.
    for z in (f_zone, b_zone):
        if hasattr(pcbnew, "ISLAND_REMOVAL_MODE_NEVER"):
            z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_NEVER)
    filler.Fill(board.Zones())

    def _poly_area_mm2(pts: list[tuple[float, float]]) -> float:
        n_pts = len(pts)
        if n_pts < 3:
            return 0.0
        area_acc = 0.0
        for i in range(n_pts):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n_pts]
            area_acc += x1 * y2 - x2 * y1
        return abs(area_acc) * 0.5

    def _extract_polys(zone: pcbnew.ZONE, layer_id: int) -> list[dict]:
        ol = zone.GetFilledPolysList(layer_id)
        out: list[dict] = []
        for idx_p in range(ol.OutlineCount()):
            c = ol.Outline(idx_p)
            pts = [
                (pcbnew.ToMM(c.CPoint(j).x), pcbnew.ToMM(c.CPoint(j).y))
                for j in range(c.PointCount())
            ]
            area = _poly_area_mm2(pts)
            holes: list[
                tuple[float, float, float, float, list[tuple[float, float]]]
            ] = []
            for h_idx in range(ol.HoleCount(idx_p)):
                hc = ol.Hole(idx_p, h_idx)
                hpts = [
                    (pcbnew.ToMM(hc.CPoint(j).x), pcbnew.ToMM(hc.CPoint(j).y))
                    for j in range(hc.PointCount())
                ]
                area -= _poly_area_mm2(hpts)
                hxs = [pt[0] for pt in hpts]
                hys = [pt[1] for pt in hpts]
                holes.append((min(hxs), min(hys), max(hxs), max(hys), hpts))
            xs = [pt[0] for pt in pts]
            ys = [pt[1] for pt in pts]
            out.append(
                {
                    "area": max(0.0, area),
                    "bbox": (min(xs), min(ys), max(xs), max(ys)),
                    "pts": pts,
                    "holes": holes,
                }
            )
        return out

    def _in_poly(x_mm: float, y_mm: float, poly: dict) -> bool:
        px0, py0, px1, py1 = poly["bbox"]
        if not (px0 <= x_mm <= px1 and py0 <= y_mm <= py1):
            return False
        if not _point_in_polygon(x_mm, y_mm, poly["pts"]):
            return False
        for hx0, hy0, hx1, hy1, hpts in poly["holes"]:
            if (
                hx0 <= x_mm <= hx1
                and hy0 <= y_mm <= hy1
                and _point_in_polygon(x_mm, y_mm, hpts)
            ):
                return False
        return True

    def _find_poly(poly_list: list[dict], x_mm: float, y_mm: float) -> int | None:
        for idx_p, poly in enumerate(poly_list):
            if _in_poly(x_mm, y_mm, poly):
                return idx_p
        return None

    f_polys = _extract_polys(f_zone, pcbnew.F_Cu)
    b_polys = _extract_polys(b_zone, pcbnew.B_Cu)
    poly_by_layer = {pcbnew.F_Cu: f_polys, pcbnew.B_Cu: b_polys}
    z_nodes = [
        (ly, idx_p)
        for ly, plist in poly_by_layer.items()
        for idx_p in range(len(plist))
    ]
    z_par = {k: k for k in z_nodes}

    def _zfind(x: tuple[int, int]) -> tuple[int, int]:
        while z_par[x] != x:
            z_par[x] = z_par[z_par[x]]
            x = z_par[x]
        return x

    def _zunion(a: tuple[int, int] | None, b_: tuple[int, int] | None) -> None:
        if a is None or b_ is None:
            return
        ra, rb = _zfind(a), _zfind(b_)
        if ra != rb:
            z_par[rb] = ra

    active_z_nodes: set[tuple[int, int]] = set()
    for trk in board.GetTracks():
        if isinstance(trk, pcbnew.PCB_VIA) and trk.GetNetCode() == gnd_code:
            vp = trk.GetPosition()
            vx_m, vy_m = pcbnew.ToMM(vp.x), pcbnew.ToMM(vp.y)
            pf = _find_poly(f_polys, vx_m, vy_m)
            pb = _find_poly(b_polys, vx_m, vy_m)
            nf = (pcbnew.F_Cu, pf) if pf is not None else None
            nb = (pcbnew.B_Cu, pb) if pb is not None else None
            if nf is not None:
                active_z_nodes.add(nf)
            if nb is not None:
                active_z_nodes.add(nb)
            _zunion(nf, nb)

    for fp in footprints.values():
        for pad in fp.Pads():
            if pad.GetNetCode() != gnd_code:
                continue
            pp = pad.GetPosition()
            px_m, py_m = pcbnew.ToMM(pp.x), pcbnew.ToMM(pp.y)
            lset = pad.GetLayerSet()
            nf = None
            nb = None
            if lset.Contains(pcbnew.F_Cu):
                pf = _find_poly(f_polys, px_m, py_m)
                if pf is not None:
                    nf = (pcbnew.F_Cu, pf)
                    active_z_nodes.add(nf)
            if lset.Contains(pcbnew.B_Cu):
                pb = _find_poly(b_polys, px_m, py_m)
                if pb is not None:
                    nb = (pcbnew.B_Cu, pb)
                    active_z_nodes.add(nb)
            _zunion(nf, nb)

    added_stitch_vias: list[pcbnew.PCB_VIA] = []
    if b_polys:
        min_island_area_mm2 = 1.5
        min_via_clr_mm = 0.18

        main_b_idx = max(range(len(b_polys)), key=lambda i: b_polys[i]["area"])
        main_node = (pcbnew.B_Cu, main_b_idx)
        for _ in range(10):
            main_root = _zfind(main_node)
            unconn: list[tuple[float, int, int]] = []
            for ly in (pcbnew.B_Cu, pcbnew.F_Cu):
                for idx_p, poly in enumerate(poly_by_layer[ly]):
                    if _zfind((ly, idx_p)) != main_root and (
                        poly["area"] >= min_island_area_mm2
                        or (ly, idx_p) in active_z_nodes
                    ):
                        unconn.append((poly["area"], ly, idx_p))
            unconn.sort(reverse=True)
            if not unconn:
                break
            stitched_any = False
            for area, ly, idx_p in unconn:
                main_root = _zfind(main_node)
                if _zfind((ly, idx_p)) == main_root:
                    continue
                poly = poly_by_layer[ly][idx_p]
                bx0, by0, bx1, by1 = poly["bbox"]
                other_ly = pcbnew.B_Cu if ly == pcbnew.F_Cu else pcbnew.F_Cu
                other_pl = poly_by_layer[other_ly]
                ovl_opp = [
                    (op_idx, op_poly)
                    for op_idx, op_poly in enumerate(other_pl)
                    if _zfind((other_ly, op_idx)) == main_root
                    and op_poly["bbox"][2] >= bx0
                    and op_poly["bbox"][0] <= bx1
                    and op_poly["bbox"][3] >= by0
                    and op_poly["bbox"][1] <= by1
                ]
                if not ovl_opp:
                    continue

                pad_margin = 1.0
                local_obstacles = _filter_local_obstacles(
                    all_obstacles,
                    bx0 - pad_margin,
                    by0 - pad_margin,
                    bx1 + pad_margin,
                    by1 + pad_margin,
                )

                if area >= 18.0:
                    want, min_sep = 3, 3.0
                elif area >= 8.0:
                    want, min_sep = 2, 2.5
                else:
                    want, min_sep = 1, 2.0

                candidates: list[tuple[float, float, float, int]] = []
                via_diam_chosen, via_drill_chosen, via_r_chosen = 0.55, 0.25, 0.275
                for via_diam, via_drill, min_clearance in (
                    (0.55, 0.25, min_via_clr_mm),
                    (0.45, 0.20, 0.16),
                ):
                    via_radius = via_diam * 0.5
                    for grid_step in (0.20, 0.10):
                        candidates = []
                        vy = math.floor(by0 / grid_step) * grid_step
                        while vy <= by1 + 1e-6:
                            vx = math.floor(bx0 / grid_step) * grid_step
                            while vx <= bx1 + 1e-6:
                                if _in_poly(vx, vy, poly):
                                    op_match = None
                                    for op_idx, op_poly in ovl_opp:
                                        if _in_poly(vx, vy, op_poly):
                                            op_match = op_idx
                                            break
                                    if op_match is not None:
                                        clr = _via_min_clr(
                                            vx,
                                            vy,
                                            local_obstacles,
                                            via_radius,
                                            min_clearance,
                                        )
                                        if clr >= min_clearance:
                                            candidates.append((clr, vx, vy, op_match))
                                vx += grid_step
                            vy += grid_step
                        if len(candidates) >= want:
                            break
                    if candidates:
                        via_diam_chosen, via_drill_chosen, via_r_chosen = (
                            via_diam,
                            via_drill,
                            via_radius,
                        )
                        break

                candidates.sort(reverse=True)
                chosen: list[tuple[float, float]] = []
                for _, vx, vy, op_idx in candidates:
                    if any(math.hypot(vx - cx, vy - cy) < min_sep for cx, cy in chosen):
                        continue
                    v_obj = plt.add_via(
                        board,
                        vx,
                        vy,
                        gnd_net,
                        diam=via_diam_chosen,
                        drill=via_drill_chosen,
                    )
                    added_stitch_vias.append(v_obj)
                    all_obstacles.vias.append((vx, vy, via_r_chosen))
                    local_obstacles.vias.append((vx, vy, via_r_chosen))
                    _mark_via(vx, vy, gnd_code)
                    _zunion((ly, idx_p), (other_ly, op_idx))
                    chosen.append((vx, vy))
                    stitched_any = True
                    if len(chosen) >= want:
                        break
            if not stitched_any:
                break

    for z in (f_zone, b_zone):
        if hasattr(pcbnew, "ISLAND_REMOVAL_MODE_ALWAYS"):
            z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    board.BuildConnectivity()
    filler.Fill(board.Zones())
    board.BuildConnectivity()

    pruned_stitch = 0
    for v_obj in added_stitch_vias:
        vp = v_obj.GetPosition()
        if not (
            f_zone.HitTestFilledArea(pcbnew.F_Cu, vp)
            and b_zone.HitTestFilledArea(pcbnew.B_Cu, vp)
        ):
            board.Delete(v_obj)
            pruned_stitch += 1
    if pruned_stitch:
        filler.Fill(board.Zones())
        board.BuildConnectivity()

    f_final = _extract_polys(f_zone, pcbnew.F_Cu)
    b_final = _extract_polys(b_zone, pcbnew.B_Cu)
    ldo_final = _extract_polys(ldo_zone, pcbnew.F_Cu)
    f_area = sum(p["area"] for p in f_final)
    b_area = sum(p["area"] for p in b_final)
    ldo_area = sum(p["area"] for p in ldo_final)
    if ldo_area < 120.0:
        raise RuntimeError(
            f"LDO_5V F.Cu thermal pour area {ldo_area:.2f} mm^2 < 120.0 mm^2"
        )
    ldo_gnd_punctures = [
        (pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetPosition().y))
        for t in board.GetTracks()
        if isinstance(t, pcbnew.PCB_VIA)
        and t.GetNetCode() == gnd_code
        and any(
            _in_poly(
                pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetPosition().y), lp
            )
            for lp in ldo_final
        )
    ]
    if ldo_gnd_punctures:
        raise RuntimeError(
            f"GND vias punctured LDO_5V F.Cu thermal pour: {ldo_gnd_punctures}"
        )

    # Verify zero THT pads use ZONE_CONNECTION_FULL or have same-net tracks bridging thermals.
    poured_nets = {gnd_net.GetNetname(), ldo_net.GetNetname()}
    full_tht_pads: list[str] = []
    tht_poured_pads: list[tuple[str, str, float, float, float]] = []
    for ref_f, fp_f in sorted(footprints.items()):
        for pad_f in fp_f.Pads():
            if pad_f.GetAttribute() != pcbnew.PAD_ATTRIB_PTH:
                continue
            if pad_f.GetLocalZoneConnection() == pcbnew.ZONE_CONNECTION_FULL:
                full_tht_pads.append(f"{ref_f}.{pad_f.GetNumber()}")
            pnet_f = pad_f.GetNetname()
            if pnet_f in poured_nets:
                ppos_f = pad_f.GetPosition()
                prad_f = min(
                    pcbnew.ToMM(pad_f.GetSize().x), pcbnew.ToMM(pad_f.GetSize().y)
                ) * 0.5
                tht_poured_pads.append(
                    (
                        f"{ref_f}.{pad_f.GetNumber()}",
                        pnet_f,
                        pcbnew.ToMM(ppos_f.x),
                        pcbnew.ToMM(ppos_f.y),
                        prad_f,
                    )
                )
    if full_tht_pads:
        raise RuntimeError(
            f"THT pads must use thermal relief, not ZONE_CONNECTION_FULL: {full_tht_pads}"
        )

    tht_thermal_bridges: list[str] = []
    ldo_keepout_intruders: list[str] = []
    ldo_canon_name = ldo_net.GetNetname()

    def _in_u3_bcu_shadow(x_mm: float, y_mm: float) -> bool:
        return (u3_x - 6.1 <= x_mm <= u3_x + 3.5) and (
            u3_y - 5.0 <= y_mm <= u3_y + 3.6
        )

    for trk in board.GetTracks():
        tnet = trk.GetNetname()
        if isinstance(trk, pcbnew.PCB_VIA):
            vp = trk.GetPosition()
            vx_m, vy_m = pcbnew.ToMM(vp.x), pcbnew.ToMM(vp.y)
            if (
                tnet != ldo_canon_name and _point_in_polygon(vx_m, vy_m, ldo_pour_poly)
            ) or (tnet != gnd_net.GetNetname() and _in_u3_bcu_shadow(vx_m, vy_m)):
                ldo_keepout_intruders.append(f"VIA({tnet})@({vx_m:.2f},{vy_m:.2f})")
            continue
        sp, ep = trk.GetStart(), trk.GetEnd()
        sx, sy = pcbnew.ToMM(sp.x), pcbnew.ToMM(sp.y)
        ex, ey = pcbnew.ToMM(ep.x), pcbnew.ToMM(ep.y)
        ly = trk.GetLayer()
        w_mm = pcbnew.ToMM(trk.GetWidth())
        if tnet in poured_nets:
            for plabel, pnet_f, px_m, py_m, prad_f in tht_poured_pads:
                if tnet != pnet_f:
                    continue
                if (
                    _dist_point_to_segment(px_m, py_m, sx, sy, ex, ey)
                    < prad_f + 0.15
                ):
                    tht_thermal_bridges.append(
                        f"{plabel}({pnet_f})<-{board.GetLayerName(ly)}({sx:.2f},{sy:.2f})->({ex:.2f},{ey:.2f})"
                    )
        if ly == pcbnew.F_Cu and tnet != ldo_canon_name:
            seg_len = math.hypot(ex - sx, ey - sy)
            steps_k = max(8, math.ceil(seg_len / 0.10))
            for k in range(steps_k + 1):
                t = k / steps_k
                qx, qy = sx + (ex - sx) * t, sy + (ey - sy) * t
                if _point_in_polygon(qx, qy, ldo_pour_poly):
                    ldo_keepout_intruders.append(
                        f"F.Cu({tnet},w={w_mm:.2f})({sx:.2f},{sy:.2f})->({ex:.2f},{ey:.2f})"
                    )
                    break
        elif ly == pcbnew.B_Cu:
            seg_len = math.hypot(ex - sx, ey - sy)
            steps_k = max(8, math.ceil(seg_len / 0.10))
            for k in range(steps_k + 1):
                t = k / steps_k
                qx, qy = sx + (ex - sx) * t, sy + (ey - sy) * t
                if _in_u3_bcu_shadow(qx, qy):
                    ldo_keepout_intruders.append(
                        f"B.Cu({tnet},w={w_mm:.2f})({sx:.2f},{sy:.2f})->({ex:.2f},{ey:.2f})"
                    )
                    break

    if tht_thermal_bridges:
        raise RuntimeError(
            f"Same-net tracks bridge THT pad thermal reliefs: {tht_thermal_bridges}"
        )
    if ldo_keepout_intruders:
        raise RuntimeError(
            f"Traces/vias intrude into U3 LDO_5V heat-dispersal keepout: {ldo_keepout_intruders}"
        )
    kept_stitch = len(added_stitch_vias) - pruned_stitch
    print(
        f"GND stitching: added {kept_stitch} island vias (pruned {pruned_stitch}); "
        f"F.Cu={f_area:.1f} mm^2 ({len(f_final)} polys), "
        f"B.Cu={b_area:.1f} mm^2 ({len(b_final)} polys), "
        f"LDO_5V F.Cu={ldo_area:.1f} mm^2 ({len(ldo_final)} polys, 0 GND punctures)"
    )

    # 11. Verify high-current 0.60 mm trunks, 0.70/0.35 mm vias, and low-current rails.
    tracks_by_net: dict[str, list[ptc.TrackSeg]] = {}
    vias_by_net: dict[str, list[ptc.ViaInfo]] = {}
    for trk in board.GetTracks():
        n_raw = trk.GetNetname()
        if isinstance(trk, pcbnew.PCB_VIA):
            vp = trk.GetPosition()
            vias_by_net.setdefault(n_raw, []).append(
                ptc.ViaInfo(
                    pcbnew.ToMM(vp.x),
                    pcbnew.ToMM(vp.y),
                    pcbnew.ToMM(trk.GetWidth(pcbnew.F_Cu)),
                    pcbnew.ToMM(trk.GetDrillValue()),
                )
            )
        else:
            ly_int = 1 if trk.GetLayer() == pcbnew.B_Cu else 0
            sp, ep = trk.GetStart(), trk.GetEnd()
            tracks_by_net.setdefault(n_raw, []).append(
                ptc.TrackSeg(
                    ly_int,
                    pcbnew.ToMM(sp.x),
                    pcbnew.ToMM(sp.y),
                    pcbnew.ToMM(ep.x),
                    pcbnew.ToMM(ep.y),
                    pcbnew.ToMM(trk.GetWidth()),
                )
            )

    a1_fp = footprints["A1"]
    j4_fp = footprints["J4"]
    d1_fp = footprints["D1"]
    u3_fp = footprints["U3"]
    c13_fp = footprints["C13"]
    c14_fp = footprints["C14"]
    c20_fp = footprints["C20"]
    c22_fp = footprints["C22"]
    trunk_specs = [
        ptc.TrunkSpec(
            net=vbus_net,
            required_endpoints=[
                ("J2.VB", *j2_vb_top),
                ("C19.1", *c19_p1),
                ("F1.1", *f1_p1),
            ],
            stub_endpoints=[j2_vb_top],
        ),
        ptc.TrunkSpec(
            net=canon("VBUS_FUSED"),
            required_endpoints=[
                ("F1.2", *_pad_xy(f1, "2")),
                ("C20.1", *_pad_xy(c20_fp, "1")),
                ("U7.6", *u7_pad_pts["6"]),
            ],
            stub_endpoints=[u7_pad_pts["6"]],
        ),
        ptc.TrunkSpec(
            net=canon("VIN_RAW"),
            required_endpoints=[
                ("J4.1", *_pad_xy(j4_fp, "1")),
                ("D1.2", *_pad_xy(d1_fp, "2")),
            ],
            tht_points=[_pad_xy(j4_fp, "1")],
        ),
        ptc.TrunkSpec(
            net=canon("VIN"),
            required_endpoints=[
                ("D1.1", *_pad_xy(d1_fp, "1")),
                ("A1.8", *_pad_xy(a1_fp, "8")),
                ("C13.1", *_pad_xy(c13_fp, "1")),
                ("U3.3", *_pad_xy(u3_fp, "3")),
            ],
            tht_points=[_pad_xy(a1_fp, "8")],
        ),
        ptc.TrunkSpec(
            net=canon("LDO_5V"),
            required_endpoints=[
                ("U3.2", *_pad_xy(u3_fp, "2")),
                ("C14.1", *_pad_xy(c14_fp, "1")),
                ("C22.1", *_pad_xy(c22_fp, "1")),
                ("U7.3", *u7_pad_pts["3"]),
            ],
            stub_endpoints=[u7_pad_pts["3"]],
        ),
        ptc.TrunkSpec(
            net=vcc_net,
            required_endpoints=[
                ("U7.2", *u7_pad_pts["2"]),
                ("U7.7", *u7_pad_pts["7"]),
                ("A1.5", *_pad_xy(a1_fp, "5")),
            ],
            stub_endpoints=[u7_pad_pts["2"], u7_pad_pts["7"]],
            tht_points=[_pad_xy(a1_fp, "5")],
        ),
    ]
    low_specs = [
        ptc.LowCurrentSpec(net=canon("+3V3"), min_width=lc_pwr_w),
        ptc.LowCurrentSpec(net=canon("VCCA"), min_width=sig_w),
    ]
    trunk_errors = ptc.verify_trunk_specs(
        tracks_by_net, vias_by_net, trunk_specs, low_specs
    )
    if trunk_errors:
        raise RuntimeError(
            "Power trunk check failed:\n  " + "\n  ".join(trunk_errors)
        )
    print(
        f"Power trunk check PASS: {len(trunk_specs)} high-current trunks (>= {hc_pwr_w:.2f} mm), "
        f"{len(low_specs)} secondary rails"
    )

    # 12. Generation-time pre-fab EMC & decoupling assertions (pad proximity, RP-001, Y1 B.Cu GND).
    decoupling_limits = (
        ("U7", "C20", 5.0),
        ("U7", "C22", 5.0),
        ("U7", "C11", 5.0),
        ("U3", "C14", 4.5),
        ("U2", "C11", 5.0),
    )
    for ref_a, ref_b, max_mm in decoupling_limits:
        pads_a = [
            (pcbnew.ToMM(pad.GetPosition().x), pcbnew.ToMM(pad.GetPosition().y))
            for pad in footprints[ref_a].Pads()
        ]
        pads_b = [
            (pcbnew.ToMM(pad.GetPosition().x), pcbnew.ToMM(pad.GetPosition().y))
            for pad in footprints[ref_b].Pads()
        ]
        min_dist = min(
            math.hypot(ax - bx, ay - by) for ax, ay in pads_a for bx, by in pads_b
        )
        if min_dist > max_mm:
            raise RuntimeError(
                f"Decoupling pad distance {ref_a}-{ref_b} = {min_dist:.3f} mm > {max_mm:.1f} mm"
            )

    final_gnd_vias = [
        (via.x, via.y) for via in vias_by_net.get(canon("GND"), ())
    ]
    if not final_gnd_vias:
        raise RuntimeError("Expected GND stitching vias on board (RP-001)")
    ignored_via_nets = power_net_set | {canon("GND"), "GND", "GNDA", ""}
    unstitched_vias: list[tuple[str, float, float, float]] = []
    for net_name, via_list in vias_by_net.items():
        if net_name in ignored_via_nets:
            continue
        for via in via_list:
            nearest = min(
                math.hypot(via.x - gx, via.y - gy) for gx, gy in final_gnd_vias
            )
            if nearest > 3.0:
                unstitched_vias.append(
                    (net_name, round(via.x, 3), round(via.y, 3), round(nearest, 3))
                )
    if unstitched_vias:
        raise RuntimeError(
            f"Signal vias missing GND via within <= 3.0 mm (RP-001): {unstitched_vias}"
        )

    for crystal_net in (hse_in, hse_out):
        total_len = 0.0
        covered_len = 0.0
        for seg in tracks_by_net.get(crystal_net, ()):
            if seg.layer != 0:
                continue
            seg_len = math.hypot(seg.x1 - seg.x0, seg.y1 - seg.y0)
            if seg_len <= 0.0:
                continue
            steps = max(20, math.ceil(seg_len / 0.05))
            covered_steps = 0
            for k in range(steps):
                t_frac = (k + 0.5) / steps
                sx = seg.x0 + (seg.x1 - seg.x0) * t_frac
                sy = seg.y0 + (seg.y1 - seg.y0) * t_frac
                if any(_in_poly(sx, sy, poly) for poly in b_final):
                    covered_steps += 1
            total_len += seg_len
            covered_len += seg_len * (covered_steps / steps)
        if total_len <= 0.0:
            raise RuntimeError(f"No F.Cu segments found for crystal net {crystal_net}")
        coverage = covered_len / total_len
        if coverage < 0.80:
            raise RuntimeError(
                f"{crystal_net} B.Cu GND reference coverage {coverage:.1%} < 80%"
            )


def _reserve_uno_silk_keepouts(grid: sa.SilkGrid) -> None:
    """Reserve the 3 Uno outer-corner cutouts and 4x A1 mounting holes on both sides."""
    for side in (0, 1):
        grid.reserve_keepout(side, *B(0.0, 0.0), *B(2.6, 5.3))
        grid.reserve_keepout(side, *B(0.0, 37.9), *B(2.6, 53.6))
        grid.reserve_keepout(side, *B(2.5, 51.9), *B(4.3, 53.6))
        for hx, hy in (
            (54.737, 2.667),
            (53.467, 50.927),
            (2.667, 35.687),
            (2.667, 7.747),
        ):
            grid.reserve_keepout(side, *B(hx - 2.0, hy - 2.0), *B(hx + 2.0, hy + 2.0))


def _above_below_x_candidates(
    fp_cx: float, max_dx: float, step: float
) -> list[float]:
    """Return candidate X centers ordered by proximity to `fp_cx`."""
    xs = [0.0]
    k = 1
    while k * step <= max_dx + 1e-6:
        off = k * step
        xs.extend((-off, off))
        k += 1
    return [fp_cx + off for off in xs]


def _place_smd_above_below_pair(
    grid: sa.SilkGrid, fp: pcbnew.FOOTPRINT, val_tok: str
) -> bool:
    """Place horizontal (0 deg) <REF> + <VAL> strictly above or below an SMD footprint."""
    side, silk_layer, fab_layer, mirrored, sign, _, _ = sa._resolve_fp_side_and_center(
        fp, None, None
    )
    fp.Value().SetLayer(fab_layer)
    fp.Value().SetVisible(False)
    ref = fp.GetReference()
    fx0, fy0, fx1, fy1 = sa.footprint_bbox(fp)
    fp_box = (fx0, fy0, fx1, fy1)
    fp_cx = (fx0 + fx1) * 0.5

    rw, rh = grid.measure_text(ref, sa.SILK_HEIGHT, sa.SILK_THICKNESS)
    val_clean = val_tok.strip()
    vw, vh = (
        grid.measure_text(val_clean, sa.SILK_HEIGHT, sa.SILK_THICKNESS)
        if val_clean
        else (0.0, 0.0)
    )
    gap = 0.35
    step = 0.15
    max_dx = max(2.8, (fx1 - fx0) * 0.55)
    x_cands = _above_below_x_candidates(fp_cx, max_dx, step)

    # First try single-line horizontal <REF> <VAL> strictly above or below fp_box.
    inline_cands: list[
        tuple[
            float,
            float,
            float,
            float,
            float,
            float,
            float,
            tuple[float, float, float, float],
            tuple[float, float, float, float],
        ]
    ] = []
    if val_clean:
        line_h = max(rh, vh)
        y_offsets: list[float] = []
        d = line_h * 0.5 + 0.15
        while d <= sa.MAX_SMD_TETHER_MM + line_h * 0.5 + 0.1:
            y_offsets.append(fy0 - d)
            y_offsets.append(fy1 + d)
            d += step
        for ty in y_offsets:
            for tx in x_cands:
                ref_cx = tx - sign * (vw + gap) * 0.5
                val_cx = tx + sign * (rw + gap) * 0.5
                rbox = sa._make_box(ref_cx, ty, rw, rh, 0.0)
                vbox = sa._make_box(val_cx, ty, vw, vh, 0.0)
                if not (
                    (rbox[3] <= fy0 + 0.02 and vbox[3] <= fy0 + 0.02)
                    or (rbox[1] >= fy1 - 0.02 and vbox[1] >= fy1 - 0.02)
                ):
                    continue
                ed = max(
                    sa.box_edge_distance(fp_box, rbox),
                    sa.box_edge_distance(fp_box, vbox),
                )
                if ed <= sa.MAX_SMD_TETHER_MM and (
                    grid.box_ok(side, *rbox) and grid.box_ok(side, *vbox)
                ):
                    inline_cands.append(
                        (
                            round(ed + 0.30 * abs(tx - fp_cx), 4),
                            abs(tx - fp_cx),
                            ed,
                            ref_cx,
                            ty,
                            val_cx,
                            ty,
                            rbox,
                            vbox,
                        )
                    )
        inline_cands.sort()
        if inline_cands:
            _, _, _, ref_cx, ref_cy, val_cx, val_cy, rbox, vbox = inline_cands[0]
            sa._configure_ref_field(
                fp.Reference(),
                silk_layer,
                ref_cx,
                ref_cy,
                0.0,
                sa.SILK_HEIGHT,
                sa.SILK_THICKNESS,
                mirrored,
            )
            sa.add_silk_text(
                fp,
                silk_layer,
                val_clean,
                val_cx,
                val_cy,
                0.0,
                sa.SILK_HEIGHT,
                sa.SILK_THICKNESS,
                mirrored,
            )
            grid.reserve(side, *rbox)
            grid.reserve(side, *vbox)
            return True

    # Fallback: stacked 2-line horizontal (0 deg) strictly above or below fp_box.
    if val_clean:
        stack_h = rh + gap + vh
        stacked_cands: list[
            tuple[
                float,
                float,
                float,
                float,
                float,
                float,
                float,
                tuple[float, float, float, float],
                tuple[float, float, float, float],
            ]
        ] = []
        y_offsets = []
        d = stack_h * 0.5 + 0.15
        while d <= sa.MAX_SMD_TETHER_MM + stack_h * 0.5 + 0.1:
            y_offsets.append(fy0 - d)
            y_offsets.append(fy1 + d)
            d += step
        for ty in y_offsets:
            ref_cy = ty - (vh + gap) * 0.5
            val_cy = ty + (rh + gap) * 0.5
            for tx in x_cands:
                rbox = sa._make_box(tx, ref_cy, rw, rh, 0.0)
                vbox = sa._make_box(tx, val_cy, vw, vh, 0.0)
                if not (
                    (rbox[3] <= fy0 + 0.02 and vbox[3] <= fy0 + 0.02)
                    or (rbox[1] >= fy1 - 0.02 and vbox[1] >= fy1 - 0.02)
                ):
                    continue
                ed = max(
                    sa.box_edge_distance(fp_box, rbox),
                    sa.box_edge_distance(fp_box, vbox),
                )
                if (
                    ed <= sa.MAX_SMD_TETHER_MM
                    and sa.box_edge_distance(rbox, vbox) <= sa.MAX_PAIR_SPLIT_MM
                    and grid.box_ok(side, *rbox)
                    and grid.box_ok(side, *vbox)
                ):
                    stacked_cands.append(
                        (
                            round(ed + 0.30 * abs(tx - fp_cx), 4),
                            abs(tx - fp_cx),
                            ed,
                            tx,
                            ref_cy,
                            tx,
                            val_cy,
                            rbox,
                            vbox,
                        )
                    )
        stacked_cands.sort()
        if stacked_cands:
            _, _, _, ref_cx, ref_cy, val_cx, val_cy, rbox, vbox = stacked_cands[0]
            sa._configure_ref_field(
                fp.Reference(),
                silk_layer,
                ref_cx,
                ref_cy,
                0.0,
                sa.SILK_HEIGHT,
                sa.SILK_THICKNESS,
                mirrored,
            )
            sa.add_silk_text(
                fp,
                silk_layer,
                val_clean,
                val_cx,
                val_cy,
                0.0,
                sa.SILK_HEIGHT,
                sa.SILK_THICKNESS,
                mirrored,
            )
            grid.reserve(side, *rbox)
            grid.reserve(side, *vbox)
            return True

    return False


def _place_r3_active_silk(grid: sa.SilkGrid, fp: pcbnew.FOOTPRINT, comp: dict) -> None:
    """Place <REF> + concise <VAL> silkscreen for an active/UI R3 footprint."""
    ref = fp.GetReference()
    _, val_tok = sa.get_fp_silkscreen_field(fp)
    val_tok = SILK_VALUE_OVERRIDES.get(ref, val_tok or comp["value"])
    if sa.is_smd_footprint(fp):
        if _place_smd_above_below_pair(grid, fp, val_tok):
            return
        raise RuntimeError(
            f"Failed to place 0-deg above/below silkscreen label for SMD {ref}"
        )
    res = sa.place_ref_val_pair(
        grid,
        fp,
        val_tok,
        val_only=False,
        step=0.25,
        max_radius=5.5,
        max_edge_distance=sa.MAX_THT_TETHER_MM,
        rotations=(0.0,),
    )
    if res is None:
        raise RuntimeError(f"Failed to place silkscreen label for {ref}")


def _place_r3_passive_silk(grid: sa.SilkGrid, fp: pcbnew.FOOTPRINT, comp: dict) -> None:
    """Place concise value-only 0-deg silkscreen strictly above or below an R*/C* passive."""
    ref = fp.GetReference()
    _, val_tok = sa.get_fp_silkscreen_field(fp)
    val_tok = sa.compact_passive_value(SILK_VALUE_OVERRIDES.get(ref, val_tok or comp["value"]))
    side, silk_layer, fab_layer, mirrored, _, _, _ = sa._resolve_fp_side_and_center(
        fp, None, None
    )
    fp.Reference().SetLayer(fab_layer)
    fp.Reference().SetVisible(False)
    fp.Value().SetLayer(fab_layer)
    fp.Value().SetVisible(False)

    fx0, fy0, fx1, fy1 = sa.footprint_bbox(fp)
    fp_box = (fx0, fy0, fx1, fy1)
    fp_cx = (fx0 + fx1) * 0.5
    vw, vh = grid.measure_text(val_tok, sa.SILK_HEIGHT, sa.SILK_THICKNESS)
    step = 0.15
    max_dx = max(2.0, (fx1 - fx0) * 0.45)
    x_cands = _above_below_x_candidates(fp_cx, max_dx, step)

    cands: list[tuple[float, float, float, float, float, tuple[float, float, float, float]]] = []
    d = vh * 0.5 + 0.15
    while d <= sa.MAX_SMD_TETHER_MM + vh * 0.5 + 0.1:
        for ty in (fy0 - d, fy1 + d):
            for tx in x_cands:
                vbox = sa._make_box(tx, ty, vw, vh, 0.0)
                if not (vbox[3] <= fy0 + 0.02 or vbox[1] >= fy1 - 0.02):
                    continue
                ed = sa.box_edge_distance(fp_box, vbox)
                if ed <= sa.MAX_SMD_TETHER_MM and grid.box_ok(side, *vbox):
                    cands.append(
                        (
                            round(ed + 0.35 * abs(tx - fp_cx), 4),
                            abs(tx - fp_cx),
                            ed,
                            tx,
                            ty,
                            vbox,
                        )
                    )
        d += step

    cands.sort()
    if cands:
        _, _, _, tx, ty, vbox = cands[0]
        sa.add_silk_text(
            fp,
            silk_layer,
            val_tok,
            tx,
            ty,
            0.0,
            sa.SILK_HEIGHT,
            sa.SILK_THICKNESS,
            mirrored,
        )
        grid.reserve(side, *vbox)
        return
    raise RuntimeError(
        f"Failed to place 0-deg above/below value-only silkscreen for {ref} ({val_tok})"
    )


def add_r3_fab_notes(board: pcbnew.BOARD) -> None:
    """Add R3 B.Fab fabrication notes below the board outline (Green solder mask + ENIG)."""
    fab_lines = (
        "FAB NOTES: 2L FR4 | THICKNESS: 1.6mm | 1oz CU",
        "FINISH: ENIG | IPC-6012 CLASS 2",
        "SOLDER MASK: GREEN | SILK: WHITE | MIN TR/SP: 0.127mm",
        "DRILL TOL: +/-0.08mm | NO EDGE CUT",
    )
    for idx, line in enumerate(fab_lines):
        sa.add_silk_text(
            board,
            pcbnew.B_Fab,
            line,
            X0 + BW * 0.5,
            Y0 + BH + 4.0 + idx * 2.2,
            0.0,
            0.80,
            0.15,
            True,
        )


def apply_r3_silkscreen_from_layout(
    board: pcbnew.BOARD,
    footprints: dict[str, pcbnew.FOOTPRINT],
    components: dict[str, dict],
    layout_path: pathlib.Path,
) -> tuple[int, int]:
    """Apply declarative silk_layout.json, auto-placing any 'auto' or new footprints."""
    layout = sl.load_silk_layout(layout_path)
    origin = layout.get("board_origin_mm")
    if isinstance(origin, (list, tuple)) and len(origin) == 2:
        ox, oy = float(origin[0]), float(origin[1])
    else:
        ox, oy = X0, Y0

    sl.strip_board_silkscreen(board)
    for fp in footprints.values():
        fab_layer = pcbnew.B_Fab if fp.IsFlipped() else pcbnew.F_Fab
        fp.Reference().SetLayer(fab_layer)
        fp.Reference().SetVisible(False)
        fp.Value().SetLayer(fab_layer)
        fp.Value().SetVisible(False)

    grid = sa.SilkGrid(
        board,
        footprints,
        board_bounds=(X0, Y0, X0 + BW, Y0 + BH),
        block_smd_fab=True,
        block_tht_fab=True,
    )
    _reserve_uno_silk_keepouts(grid)
    for d in board.GetDrawings():
        if d.GetLayer() in sl._SILK_LAYER_TO_NAME and isinstance(d, pcbnew.PCB_SHAPE):
            side = 0 if d.GetLayer() == pcbnew.F_SilkS else 1
            grid.reserve(side, *sa._bbox_tuple(d))

    sl._place_fixed_board_silk(board, grid, layout, ox, oy)
    pinned_refs = sl._place_pinned_footprints(footprints, grid, layout, ox, oy)

    remaining = [
        ref
        for ref in sorted(footprints)
        if ref not in pinned_refs
        and not sa.is_fiducial_ref(ref)
        and not sa.is_mounting_hole(footprints[ref])
    ]
    rem_active = [r for r in remaining if not sa.is_passive_footprint(footprints[r])]
    rem_passive = [r for r in remaining if sa.is_passive_footprint(footprints[r])]
    for ref in rem_active:
        _place_r3_active_silk(grid, footprints[ref], components[ref])
    for ref in rem_passive:
        _place_r3_passive_silk(grid, footprints[ref], components[ref])

    add_r3_fab_notes(board)
    print(
        f"Applied {layout_path.name}: {len(pinned_refs)} pinned, "
        f"{len(remaining)} auto-placed"
    )
    return len(pinned_refs), len(remaining)


def apply_r3_silkscreen_and_fab(
    board: pcbnew.BOARD,
    footprints: dict[str, pcbnew.FOOTPRINT],
    components: dict[str, dict],
) -> None:
    """Apply collision-free F.SilkS/B.SilkS labels, polarity marks, QR box, and B.Fab notes."""
    grid = sa.SilkGrid(
        board,
        board_bounds=(X0, Y0, X0 + BW, Y0 + BH),
        block_smd_fab=True,
        block_tht_fab=True,
    )

    _reserve_uno_silk_keepouts(grid)

    # Reserve and draw 5x5 mm QR placeholder on B.SilkS.
    qx0, qy0, qx1, qy1 = QR_BOX_LOCAL
    if not sa.place_silk_rect(
        grid,
        board,
        1,
        *B(qx0, qy0),
        *B(qx1, qy1),
        filled=True,
        width=0.15,
        reserve_margin=0.20,
    ):
        raise RuntimeError("Failed to place B.SilkS 5x5mm QR placeholder")

    # Place polarity markers, Pin-1 dots, and diode/LED cathode bars first.
    pin1_dot_offsets: dict[str, tuple[float, float]] = {
        "U1": (3.5, -3.5),
        "U2": (1.8, 1.4),
        "U3": (3.8, 3.0),
        "U5": (-1.8, -1.4),
        "U6": (1.6, 1.4),
        "U7": (1.4, -1.2),
        "D5": (1.6, 1.4),
        "Y1": (1.5, 1.8),
        "J1": (1.6, 0.0),
    }
    for ref, (dx, dy) in pin1_dot_offsets.items():
        fp = footprints[ref]
        pos = fp.GetPosition()
        fx, fy = pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)
        sa.place_silk_dot(
            grid, board, 0, (fx + dx, fy + dy), radius=0.22, width=0.15, max_search=0.9
        )

    # Cathode bars on D1 (0 deg, K=pad 1 at -2.0), D2 (90 deg, K=pad 1), D3/D4 (180 deg, K=pad 1 at +0.94).
    d1_p1 = _pad_xy(footprints["D1"], "1")
    sa.place_silk_seg(
        grid,
        board,
        0,
        d1_p1[0] - 1.4,
        d1_p1[1] - 1.3,
        d1_p1[0] - 1.4,
        d1_p1[1] + 1.3,
        width=0.25,
    )
    for lref in ("D2", "D3", "D4"):
        k_xy = _pad_xy(footprints[lref], "1")
        a_xy = _pad_xy(footprints[lref], "2")
        dx_ka = k_xy[0] - a_xy[0]
        dy_ka = k_xy[1] - a_xy[1]
        if abs(dx_ka) >= abs(dy_ka):
            sx = k_xy[0] + math.copysign(0.9, dx_ka)
            sa.place_silk_seg(
                grid,
                board,
                0,
                sx,
                k_xy[1] - 0.7,
                sx,
                k_xy[1] + 0.7,
                width=0.25,
            )
        else:
            sy = k_xy[1] + math.copysign(0.9, dy_ka)
            sa.place_silk_seg(
                grid,
                board,
                0,
                k_xy[0] - 0.8,
                sy,
                k_xy[0] + 0.8,
                sy,
                width=0.25,
            )

    # Label board title on A1 (B.SilkS) beside the QR square & back-side VIN warning.
    if (
        sa.place_board_label(
            grid,
            footprints["A1"],
            1,
            "PY32 Uno R3",
            target=B(31.0, 39.0),
            height=1.40,
            thickness=0.22,
            max_distance=6.0,
            rotations=(0.0,),
        )
        is None
    ):
        raise RuntimeError("Failed to place B.SilkS board title on A1")
    sa.place_board_label(
        grid,
        board,
        1,
        "7-12V MAX VIN",
        target=B(61.85, 12.0),
        height=0.80,
        thickness=0.15,
        max_distance=1.5,
        rotations=(0.0,),
    )
    for b_txt, bx, by in (
        ("github.com/domesticmouse/MicroPetal", 31.0, 43.2),
        ("TP1 VBUS", 54.4, 33.4),
        ("TP2 LDO_5V", 58.5, 17.2),
        ("TP3 GND", 64.5, 22.6),
        ("TP4 VCCA", 27.0, 10.9),
    ):
        sa.place_board_label(
            grid,
            board,
            1,
            b_txt,
            target=B(bx, by),
            height=0.80,
            thickness=0.15,
            max_distance=1.5,
            rotations=(0.0,),
        )

    # Label Arduino header pins along top/bottom F.SilkS and B.SilkS rows (90 deg rotated for clean 2.54mm pitch).
    top_pin_labels = [
        (40.767, "A7"),
        (38.227, "IOREF"),
        (35.687, "RST"),
        (33.147, "3V3"),
        (30.607, "5V"),
        (28.067, "GND"),
        (25.527, "GND"),
        (22.987, "VIN"),
        (17.907, "A0"),
        (15.367, "A1"),
        (12.827, "A2"),
        (10.287, "A3"),
        (7.747, "A4"),
        (5.207, "A5"),
    ]
    for side in (0, 1):
        for lx, lbl in top_pin_labels:
            sa.place_board_label(
                grid,
                board,
                side,
                lbl,
                target=B(lx, 5.1),
                max_distance=1.5,
                step=0.25,
                rotations=(90.0,),
            )
    bot_pin_labels = [
        (5.207, "D0"),
        (7.747, "D1"),
        (10.287, "D2"),
        (12.827, "D3"),
        (15.367, "D4"),
        (17.907, "D5"),
        (20.447, "D6"),
        (22.987, "D7"),
        (27.047, "D8"),
        (29.587, "D9"),
        (32.127, "D10"),
        (34.667, "D11"),
        (37.207, "D12"),
        (39.747, "D13"),
        (42.287, "GND"),
        (44.827, "A6"),
        (47.367, "SDA"),
        (49.907, "SCL"),
    ]
    for side in (0, 1):
        for lx, lbl in bot_pin_labels:
            sa.place_board_label(
                grid,
                board,
                side,
                lbl,
                target=B(lx, 48.3),
                max_distance=1.5,
                step=0.25,
                rotations=(90.0,),
            )

    # Dual-sided inboard (+X) THT pinout and 5V logic warning labels for J1 (SWD)
    # placed before active_refs so pinout stays aligned right beside J1's pads.
    j1 = footprints["J1"]
    for pnum, pname in (("1", "GND"), ("2", "CLK"), ("3", "DIO"), ("4", "5V")):
        px, py = _pad_xy(j1, pnum)
        sa.place_board_label(
            grid,
            board,
            0,
            pname,
            target=(px + 2.8, py),
            max_distance=1.8,
            step=0.20,
            rotations=(0.0,),
        )
        b_txt = sa.add_silk_text(
            board, pcbnew.B_SilkS, pname, px + 2.8, py, 0.0, 0.80, 0.15, True
        )
        dx = (px + 1.65) - pcbnew.ToMM(b_txt.GetBoundingBox().GetLeft())
        b_txt.SetPosition(
            pcbnew.VECTOR2I(pcbnew.FromMM(px + 2.8 + dx), pcbnew.FromMM(py))
        )
        grid.reserve(1, *sa._bbox_tuple(b_txt))
    j1_p1 = _pad_xy(j1, "1")
    sa.place_board_label(
        grid,
        board,
        1,
        "J1 SWD 5V!",
        target=(j1_p1[0] + 2.5, j1_p1[1] + 2.4),
        max_distance=3.5,
        rotations=(0.0,),
    )

    # Order active/UI/interface parts first, then dense R*/C* passives.
    active_refs = [
        ref
        for ref in sorted(footprints)
        if not sa.is_fiducial_ref(ref)
        and not sa.is_passive_footprint(footprints[ref])
        and ref != "A1"
    ]
    if "U7" in active_refs:
        active_refs.remove("U7")
        active_refs.insert(0, "U7")
    passive_refs = [
        ref
        for ref in sorted(footprints)
        if not sa.is_fiducial_ref(ref) and sa.is_passive_footprint(footprints[ref])
    ]

    for ref in active_refs:
        _place_r3_active_silk(grid, footprints[ref], components[ref])

    # Place dense R*/C* passives as concise value-only tokens.
    for ref in passive_refs:
        _place_r3_passive_silk(grid, footprints[ref], components[ref])

    add_r3_fab_notes(board)


def patch_project_drc_severities(pro_path: pathlib.Path) -> None:
    """Persist intentional library mismatch / footprint type DRC ignores after SaveBoard."""
    if not pro_path.exists():
        return
    data = json.loads(pro_path.read_text(encoding="utf-8"))
    rs = (
        data.setdefault("board", {})
        .setdefault("design_settings", {})
        .setdefault("rule_severities", {})
    )
    rs["lib_footprint_mismatch"] = "ignore"
    rs["footprint_type_mismatch"] = "ignore"
    pro_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate and route the KiCad 10 PCB for MicroPetal Uno Rev R3."
    )
    parser.add_argument(
        "--regenerate-silk",
        action="store_true",
        help=(
            "Ignore silk_layout.json, regenerate silkscreen procedurally, and refresh "
            "silk_layout.json from the resulting board."
        ),
    )
    parser.add_argument(
        "--no-update-silk-layout",
        action="store_true",
        help="With --regenerate-silk, do not overwrite silk_layout.json.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    components, nets = plt.parse_netlist(NET_PATH)
    skidl_to_canon, sch_unconnected = load_canonical_sch_net_map(SCH_PATH, nets)
    for n in nets:
        n["name"] = skidl_to_canon.get(n["name"], n["name"])
    next_code = max((n["code"] for n in nets), default=0) + 1
    for uc_net in sch_unconnected:
        nets.append(
            {
                "code": next_code,
                "name": uc_net["name"],
                "nodes": list(uc_net["nodes"]),
            }
        )
        next_code += 1
    sch_uuids = plt.parse_schematic_unit1_uuids(SCH_PATH)
    board = create_r3_board(PCB_PATH)
    placements = build_placements()
    footprints = plt.populate_footprints(
        board,
        components,
        placements,
        sch_uuids=sch_uuids,
        show_ref=False,
    )
    configure_assembly_flags(footprints, components)
    configure_3d_models(footprints)
    cleanup_a1_graphics(footprints["A1"])
    cleanup_j4_silkscreen(footprints["J4"])
    net_items, _ = plt.assign_nets(board, footprints, nets)
    route_r3_board(board, footprints, net_items, skidl_to_canon)

    if SILK_LAYOUT_PATH.exists() and not args.regenerate_silk:
        apply_r3_silkscreen_from_layout(board, footprints, components, SILK_LAYOUT_PATH)
    else:
        apply_r3_silkscreen_and_fab(board, footprints, components)
        if args.regenerate_silk and not args.no_update_silk_layout:
            refreshed = sl.extract_silk_layout(board)
            SILK_LAYOUT_PATH.write_text(
                sl.format_silk_layout_json(refreshed), encoding="utf-8"
            )
            print(f"Refreshed {SILK_LAYOUT_PATH.name} from regenerated silkscreen.")

    pcbnew.SaveBoard(str(PCB_PATH), board)
    patch_project_drc_severities(PRO_PATH)
    print(
        f"Saved {PCB_PATH} ({len(footprints)} footprints, {len(list(board.GetTracks()))} tracks/vias)"
    )
    lock_msg = sl._check_kicad_lock_warning(PCB_PATH)
    if lock_msg:
        print(lock_msg)


if __name__ == "__main__":
    main()
