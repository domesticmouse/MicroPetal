"""Unit and black-box regression tests for Rev R3 tooling and pre-fab invariants."""

from __future__ import annotations

import csv
import math
import pathlib
import sys
import tempfile
import unittest
from dataclasses import dataclass

_R3_DIR = pathlib.Path(__file__).resolve().parent
_REPO_ROOT = _R3_DIR
_SCH_SCRIPTS = _REPO_ROOT / ".agents" / "skills" / "kicad-schematic-layout" / "scripts"
for _p in (_R3_DIR, _SCH_SCRIPTS):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import export_jlcpcb_cpl as cpl
import power_trunk_check as ptc
import sch_builder as sb


class CplCorrectionTests(unittest.TestCase):
    """Verify per-LCSC and package fallback JLCPCB CPL offsets."""

    def test_ldl1117_and_tps2116_offsets(self) -> None:
        self.assertEqual(
            cpl.correction_for_part("SOT-223-3_TabPin2", "C970558"),
            (180.0, 0.0, 0.0),
        )
        self.assertEqual(
            cpl.correction_for_part("SOT-583-8", "C3235557"),
            (270.0, 0.0, 0.0),
        )
        self.assertEqual(
            cpl.correction_for_part("SOT-583-8", None),
            (270.0, 0.0, 0.0),
        )


class LoadNetlistMetadataTests(unittest.TestCase):
    """Verify SKiDL netlist fields are parsed cleanly into PartMetadata."""

    def test_reads_custom_datasheet_from_skidl_fields_block(self) -> None:
        net_src = """(export (version "D")
  (components
    (comp
      (ref "U6")
      (value "CJ431")
      (footprint "Package_TO_SOT_SMD:SOT-23")
      (fields
        (field (name "MPN") "CJ431")
        (field (name "LCSC") "C3113")
        (field (name "Datasheet") "https://datasheet.lcsc.com/datasheet/pdf/dca1b312f3e4467c9202db2f691d7926.pdf?productCode=C3113"))
      (libsource (lib "Reference_Voltage") (part "TL432DBZ")))
  )
  (nets)
)
"""
        with tempfile.NamedTemporaryFile("w", suffix=".net", delete=False) as tf:
            tf.write(net_src)
            tmp_path = pathlib.Path(tf.name)
        try:
            meta = sb.load_netlist_parts_metadata(tmp_path)
        finally:
            tmp_path.unlink(missing_ok=True)

        self.assertEqual(
            meta["U6"].datasheet,
            "https://datasheet.lcsc.com/datasheet/pdf/dca1b312f3e4467c9202db2f691d7926.pdf?productCode=C3113",
        )
        self.assertNotIn("Datasheet", meta["U6"].fields)


class PowerTrunkCheckTests(unittest.TestCase):
    """Verify pure-Python high-current trunk width, via, and terminal stub checks."""

    def test_valid_trunk_with_070_via_passes(self) -> None:
        tracks = {
            "VIN": [
                ptc.TrackSeg(0, 10.0, 10.0, 20.0, 10.0, 0.60),
                ptc.TrackSeg(1, 20.0, 10.0, 25.0, 10.0, 0.60),
            ]
        }
        vias = {"VIN": [ptc.ViaInfo(20.0, 10.0, 0.70, 0.35)]}
        specs = [
            ptc.TrunkSpec(
                net="VIN",
                required_endpoints=[("D1.1", 10.0, 10.0), ("U3.3", 25.0, 10.0)],
            )
        ]
        self.assertEqual(ptc.verify_trunk_specs(tracks, vias, specs, []), [])

    def test_valid_fine_pitch_stub_and_low_current_branch_pass(self) -> None:
        tracks = {
            "+5V": [
                ptc.TrackSeg(0, 60.05, 20.46, 60.05, 19.60, 0.25),
                ptc.TrackSeg(0, 60.05, 19.60, 60.60, 19.20, 0.25),
                ptc.TrackSeg(0, 60.60, 19.20, 40.00, 19.20, 0.60),
                # Separate low-current branch to LED (ignored for trunk path)
                ptc.TrackSeg(0, 50.00, 19.20, 50.00, 28.00, 0.25),
            ]
        }
        specs = [
            ptc.TrunkSpec(
                net="+5V",
                required_endpoints=[("U7.2", 60.05, 20.46), ("A1.5", 40.00, 19.20)],
                stub_endpoints=[(60.05, 20.46)],
                max_stub_len=1.8,
                min_stub_width=0.25,
            )
        ]
        self.assertEqual(ptc.verify_trunk_specs(tracks, {}, specs, []), [])

    def test_mid_trunk_neck_down_fails(self) -> None:
        tracks = {
            "VBUS": [
                ptc.TrackSeg(0, 58.0, 34.0, 56.6, 34.0, 0.60),
                ptc.TrackSeg(0, 56.6, 34.0, 56.6, 26.0, 0.35),
                ptc.TrackSeg(0, 56.6, 26.0, 54.0, 26.0, 0.60),
            ]
        }
        specs = [
            ptc.TrunkSpec(
                net="VBUS",
                required_endpoints=[("C19.1", 58.0, 34.0), ("F1.1", 54.0, 26.0)],
            )
        ]
        errs = ptc.verify_trunk_specs(tracks, {}, specs, [])
        self.assertTrue(errs)
        self.assertIn("VBUS", errs[0])

    def test_undersized_trunk_via_fails(self) -> None:
        tracks = {
            "LDO_5V": [
                ptc.TrackSeg(0, 40.0, 10.0, 50.0, 10.0, 0.60),
                ptc.TrackSeg(1, 50.0, 10.0, 58.0, 10.0, 0.60),
            ]
        }
        vias = {"LDO_5V": [ptc.ViaInfo(50.0, 10.0, 0.55, 0.25)]}
        specs = [
            ptc.TrunkSpec(
                net="LDO_5V",
                required_endpoints=[("U3.2", 40.0, 10.0), ("C14.1", 58.0, 10.0)],
            )
        ]
        errs = ptc.verify_trunk_specs(tracks, vias, specs, [])
        self.assertTrue(errs)
        self.assertIn("LDO_5V", errs[0])

    def test_overlong_terminal_stub_fails(self) -> None:
        tracks = {
            "VBUS_FUSED": [
                ptc.TrackSeg(0, 59.55, 21.94, 59.55, 24.14, 0.25),
                ptc.TrackSeg(0, 59.55, 24.14, 56.00, 24.14, 0.60),
            ]
        }
        specs = [
            ptc.TrunkSpec(
                net="VBUS_FUSED",
                required_endpoints=[("U7.6", 59.55, 21.94), ("F1.2", 56.00, 24.14)],
                stub_endpoints=[(59.55, 21.94)],
                max_stub_len=1.8,
                min_stub_width=0.25,
            )
        ]
        errs = ptc.verify_trunk_specs(tracks, {}, specs, [])
        self.assertTrue(errs)
        self.assertIn("VBUS_FUSED", errs[0])

    def test_low_current_rail_width_checks(self) -> None:
        tracks = {
            "+3V3": [ptc.TrackSeg(0, 1.0, 1.0, 2.0, 1.0, 0.25)],
            "VCCA": [ptc.TrackSeg(0, 1.0, 2.0, 2.0, 2.0, 0.14)],
        }
        low_specs = [
            ptc.LowCurrentSpec(net="+3V3", min_width=0.25),
            ptc.LowCurrentSpec(net="VCCA", min_width=0.16),
            ptc.LowCurrentSpec(net="MISSING", min_width=0.16),
        ]
        errs = ptc.verify_trunk_specs(tracks, {}, [], low_specs)
        self.assertEqual(len(errs), 2)
        self.assertIn("VCCA", errs[0])
        self.assertIn("MISSING", errs[1])


_POWER_AND_GROUND_NETS = frozenset(
    {
        "",
        "GND",
        "GNDA",
        "+5V",
        "+3V3",
        "VBUS",
        "VBUS_FUSED",
        "/VBUS_FUSED",
        "VIN",
        "/VIN",
        "LDO_5V",
        "/LDO_5V",
        "VCCA",
        "/VCCA",
    }
)


@dataclass(frozen=True)
class NetlistComp:
    value: str
    dnp: bool


@dataclass(frozen=True)
class PadInfo:
    num: str
    x: float
    y: float
    net: str
    pad_type: str = ""
    size: tuple[float, float] = (0.0, 0.0)
    zone_connect: int | None = None


@dataclass(frozen=True)
class FootprintInfo:
    layer: str
    dnp: bool
    attrs: frozenset[str]
    pads: tuple[PadInfo, ...]
    x: float = 0.0
    y: float = 0.0


@dataclass(frozen=True)
class TrackSegment:
    x1: float
    y1: float
    x2: float
    y2: float
    layer: str
    net: str


@dataclass(frozen=True)
class Via:
    x: float
    y: float
    net: str


@dataclass(frozen=True)
class EdgeSegment:
    x1: float
    y1: float
    x2: float
    y2: float


@dataclass(frozen=True)
class FilledPolygon:
    layer: str
    pts: tuple[tuple[float, float], ...]


@dataclass(frozen=True)
class ZoneInfo:
    net: str
    layers: tuple[str, ...]
    filled_polygons: tuple[FilledPolygon, ...]
    outline_pts: tuple[tuple[float, float], ...] = ()


@dataclass(frozen=True)
class PcbData:
    footprints: dict[str, FootprintInfo]
    segments: tuple[TrackSegment, ...]
    vias: tuple[Via, ...]
    zones: tuple[ZoneInfo, ...]
    edge_segments: tuple[EdgeSegment, ...]


def _parse_cap_uf(value: str) -> float:
    """Convert capacitor value strings like '100nF', '4.7uF', '18pF' into uF."""
    val = value.strip().lower()
    if val.endswith("uf"):
        return float(val[:-2])
    if val.endswith("nf"):
        return float(val[:-2]) * 1e-3
    if val.endswith("pf"):
        return float(val[:-2]) * 1e-6
    raise ValueError(f"Unsupported capacitor value format: {value!r}")


def _polygon_area(pts: tuple[tuple[float, float], ...] | list[tuple[float, float]]) -> float:
    """Compute polygon area via shoelace formula (handles KiCad bridge-hole loops)."""
    area = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        area += x1 * y2 - x2 * y1
    return abs(area) * 0.5


def _point_in_polygon(
    x: float,
    y: float,
    pts: tuple[tuple[float, float], ...] | list[tuple[float, float]],
) -> bool:
    """Even-odd ray-casting point-in-polygon check."""
    inside = False
    n = len(pts)
    j = n - 1
    for i in range(n):
        xi, yi = pts[i]
        xj, yj = pts[j]
        if ((yi > y) != (yj > y)) and (
            x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-18) + xi
        ):
            inside = not inside
        j = i
    return inside


def _point_to_segment_distance(
    px: float, py: float, x1: float, y1: float, x2: float, y2: float
) -> float:
    """Minimum Euclidean distance from point (px, py) to segment (x1, y1)-(x2, y2)."""
    dx = x2 - x1
    dy = y2 - y1
    len_sq = dx * dx + dy * dy
    if len_sq == 0.0:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / len_sq))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


def _load_netlist(
    path: pathlib.Path,
) -> tuple[dict[str, NetlistComp], dict[str, list[tuple[str, str]]]]:
    tree = sb._parse_sexp(path.read_text(encoding="utf-8"))[0]
    comps: dict[str, NetlistComp] = {}
    nets: dict[str, list[tuple[str, str]]] = {}

    for node in tree[1:]:
        if not isinstance(node, list) or not node:
            continue
        if node[0] == "components":
            for comp in node[1:]:
                if not isinstance(comp, list) or not comp or comp[0] != "comp":
                    continue
                ref = ""
                value = ""
                dnp = False
                for sub in comp[1:]:
                    if not isinstance(sub, list) or not sub:
                        continue
                    if sub[0] == "ref" and len(sub) >= 2:
                        ref = str(sub[1])
                    elif sub[0] == "value" and len(sub) >= 2:
                        value = str(sub[1])
                    elif (
                        sub[0] == "property"
                        and len(sub) >= 2
                        and isinstance(sub[1], list)
                        and sub[1][:2] == ["name", "dnp"]
                    ):
                        dnp = True
                if ref:
                    comps[ref] = NetlistComp(value=value, dnp=dnp)
        elif node[0] == "nets":
            for net_node in node[1:]:
                if not isinstance(net_node, list) or not net_node or net_node[0] != "net":
                    continue
                net_name = ""
                nodes: list[tuple[str, str]] = []
                for sub in net_node[1:]:
                    if not isinstance(sub, list) or not sub:
                        continue
                    if sub[0] == "name" and len(sub) >= 2:
                        net_name = str(sub[1])
                    elif sub[0] == "node":
                        nref = ""
                        npin = ""
                        for nsub in sub[1:]:
                            if isinstance(nsub, list) and len(nsub) >= 2:
                                if nsub[0] == "ref":
                                    nref = str(nsub[1])
                                elif nsub[0] == "pin":
                                    npin = str(nsub[1])
                        nodes.append((nref, npin))
                if net_name:
                    nets[net_name] = nodes
    return comps, nets


def _load_pcb(path: pathlib.Path) -> PcbData:
    tree = sb._parse_sexp(path.read_text(encoding="utf-8"))[0]
    footprints: dict[str, FootprintInfo] = {}
    segments: list[TrackSegment] = []
    vias: list[Via] = []
    zones: list[ZoneInfo] = []
    edge_segments: list[EdgeSegment] = []

    for node in tree[1:]:
        if not isinstance(node, list) or not node:
            continue
        tag = node[0]
        if tag == "footprint":
            ref = ""
            layer = ""
            fx = fy = frot = 0.0
            attrs: set[str] = set()
            pads: list[PadInfo] = []
            for sub in node[2:]:
                if not isinstance(sub, list) or not sub:
                    continue
                if sub[0] == "layer" and len(sub) >= 2:
                    layer = str(sub[1])
                elif sub[0] == "at" and len(sub) >= 3:
                    fx = float(sub[1])
                    fy = float(sub[2])
                    frot = float(sub[3]) if len(sub) > 3 else 0.0
                elif sub[0] == "attr":
                    attrs.update(str(a) for a in sub[1:])
                elif sub[0] == "property" and len(sub) >= 3 and sub[1] == "Reference":
                    ref = str(sub[2])
                elif sub[0] == "pad" and len(sub) >= 2:
                    pnum = str(sub[1])
                    ptype = str(sub[2]) if len(sub) >= 3 else ""
                    px = py = 0.0
                    psize = (0.0, 0.0)
                    pzc: int | None = None
                    pnet = ""
                    for psub in sub[2:]:
                        if not isinstance(psub, list) or not psub:
                            continue
                        if psub[0] == "at" and len(psub) >= 3:
                            px = float(psub[1])
                            py = float(psub[2])
                        elif psub[0] == "size" and len(psub) >= 3:
                            psize = (float(psub[1]), float(psub[2]))
                        elif psub[0] == "zone_connect" and len(psub) >= 2:
                            pzc = int(psub[1])
                        elif psub[0] == "net":
                            pnet = str(psub[-1])
                    if layer == "B.Cu":
                        px = -px
                    rad = math.radians(-frot)
                    gx = fx + px * math.cos(rad) - py * math.sin(rad)
                    gy = fy + px * math.sin(rad) + py * math.cos(rad)
                    pads.append(
                        PadInfo(
                            num=pnum,
                            x=gx,
                            y=gy,
                            net=pnet,
                            pad_type=ptype,
                            size=psize,
                            zone_connect=pzc,
                        )
                    )
            if ref:
                footprints[ref] = FootprintInfo(
                    layer=layer,
                    dnp="dnp" in attrs,
                    attrs=frozenset(attrs),
                    pads=tuple(pads),
                    x=fx,
                    y=fy,
                )
        elif tag == "segment":
            x1 = y1 = x2 = y2 = 0.0
            layer = ""
            net = ""
            for sub in node[1:]:
                if not isinstance(sub, list) or not sub:
                    continue
                if sub[0] == "start" and len(sub) >= 3:
                    x1, y1 = float(sub[1]), float(sub[2])
                elif sub[0] == "end" and len(sub) >= 3:
                    x2, y2 = float(sub[1]), float(sub[2])
                elif sub[0] == "layer" and len(sub) >= 2:
                    layer = str(sub[1])
                elif sub[0] == "net":
                    net = str(sub[-1])
            segments.append(
                TrackSegment(x1=x1, y1=y1, x2=x2, y2=y2, layer=layer, net=net)
            )
        elif tag == "via":
            vx = vy = 0.0
            net = ""
            for sub in node[1:]:
                if not isinstance(sub, list) or not sub:
                    continue
                if sub[0] == "at" and len(sub) >= 3:
                    vx, vy = float(sub[1]), float(sub[2])
                elif sub[0] == "net":
                    net = str(sub[-1])
            vias.append(Via(x=vx, y=vy, net=net))
        elif tag == "zone":
            z_net = ""
            z_layers: list[str] = []
            z_polys: list[FilledPolygon] = []
            z_outline: list[tuple[float, float]] = []
            for sub in node[1:]:
                if not isinstance(sub, list) or not sub:
                    continue
                if sub[0] in ("net", "net_name"):
                    z_net = str(sub[-1])
                elif sub[0] == "layer" and len(sub) >= 2:
                    z_layers.append(str(sub[1]))
                elif sub[0] == "layers":
                    z_layers.extend(str(ly) for ly in sub[1:])
                elif sub[0] == "polygon":
                    for psub in sub[1:]:
                        if isinstance(psub, list) and psub and psub[0] == "pts":
                            z_outline = [
                                (float(pt[1]), float(pt[2]))
                                for pt in psub[1:]
                                if isinstance(pt, list) and pt and pt[0] == "xy"
                            ]
                elif sub[0] == "filled_polygon":
                    p_layer = ""
                    pts: list[tuple[float, float]] = []
                    for psub in sub[1:]:
                        if not isinstance(psub, list) or not psub:
                            continue
                        if psub[0] == "layer" and len(psub) >= 2:
                            p_layer = str(psub[1])
                        elif psub[0] == "pts":
                            pts = [
                                (float(pt[1]), float(pt[2]))
                                for pt in psub[1:]
                                if isinstance(pt, list) and pt and pt[0] == "xy"
                            ]
                    if pts:
                        z_polys.append(FilledPolygon(layer=p_layer, pts=tuple(pts)))
            zones.append(
                ZoneInfo(
                    net=z_net,
                    layers=tuple(z_layers),
                    filled_polygons=tuple(z_polys),
                    outline_pts=tuple(z_outline),
                )
            )
        elif tag in ("gr_line", "gr_rect", "gr_arc"):
            layer = ""
            x1 = y1 = x2 = y2 = 0.0
            xm = ym = 0.0
            has_mid = False
            for sub in node[1:]:
                if not isinstance(sub, list) or not sub:
                    continue
                if sub[0] == "layer" and len(sub) >= 2:
                    layer = str(sub[1])
                elif sub[0] == "start" and len(sub) >= 3:
                    x1, y1 = float(sub[1]), float(sub[2])
                elif sub[0] == "end" and len(sub) >= 3:
                    x2, y2 = float(sub[1]), float(sub[2])
                elif sub[0] == "mid" and len(sub) >= 3:
                    xm, ym = float(sub[1]), float(sub[2])
                    has_mid = True
            if layer == "Edge.Cuts":
                if tag == "gr_rect":
                    edge_segments.extend(
                        [
                            EdgeSegment(x1, y1, x2, y1),
                            EdgeSegment(x2, y1, x2, y2),
                            EdgeSegment(x2, y2, x1, y2),
                            EdgeSegment(x1, y2, x1, y1),
                        ]
                    )
                elif tag == "gr_arc" and has_mid:
                    edge_segments.extend(
                        [
                            EdgeSegment(x1, y1, xm, ym),
                            EdgeSegment(xm, ym, x2, y2),
                        ]
                    )
                else:
                    edge_segments.append(EdgeSegment(x1, y1, x2, y2))

    return PcbData(
        footprints=footprints,
        segments=tuple(segments),
        vias=tuple(vias),
        zones=tuple(zones),
        edge_segments=tuple(edge_segments),
    )


def _min_pad_center_distance(
    footprints: dict[str, FootprintInfo], ref_a: str, ref_b: str
) -> float:
    pads_a = footprints[ref_a].pads
    pads_b = footprints[ref_b].pads
    return min(
        math.hypot(pa.x - pb.x, pa.y - pb.y) for pa in pads_a for pb in pads_b
    )


class RevR3PreFabRegressionTests(unittest.TestCase):
    """Black-box regression tests for locked Rev R3 (#32) pre-fab invariants."""

    def test_netlist_bom_cpl_parity_and_usb_capacitance(self) -> None:
        comps, nets = _load_netlist(_R3_DIR / "micropetal_uno_r3.net")
        pcb = _load_pcb(_R3_DIR / "micropetal_uno_r3.kicad_pcb")
        footprints = pcb.footprints

        # C6 deleted; C22 populated on LDO_5V and GND
        self.assertNotIn("C6", comps, "C6 must be absent from netlist")
        self.assertNotIn("C6", footprints, "C6 must be absent from PCB")
        self.assertIn("C22", comps, "C22 must be present in netlist")
        self.assertFalse(comps["C22"].dnp)
        self.assertIn("C22", footprints, "C22 must be present in PCB")
        self.assertFalse(footprints["C22"].dnp)

        c22_netlist_nets = {
            net_name
            for net_name, nodes in nets.items()
            if any(ref == "C22" for ref, _ in nodes)
        }
        self.assertEqual(c22_netlist_nets, {"LDO_5V", "GND"})
        c22_pcb_nets = {pad.net for pad in footprints["C22"].pads}
        self.assertIn(c22_pcb_nets, ({"LDO_5V", "GND"}, {"/LDO_5V", "GND"}))

        # Populated USB-side capacitance < 10.0 uF (exact 9.3 uF) & LDO_5V == 5.7 uF
        usb_side_nets = {"VBUS", "VBUS_FUSED", "+5V", "VCCA", "+3V3"}
        usb_cap_uf = 0.0
        ldo_cap_uf = 0.0
        for ref, info in comps.items():
            if not ref.startswith("C") or info.dnp:
                continue
            ref_nets = {
                net_name
                for net_name, nodes in nets.items()
                if any(r == ref for r, _ in nodes)
            }
            if ref_nets & usb_side_nets:
                usb_cap_uf += _parse_cap_uf(info.value)
            if "LDO_5V" in ref_nets:
                ldo_cap_uf += _parse_cap_uf(info.value)

        self.assertLess(usb_cap_uf, 10.0)
        self.assertAlmostEqual(usb_cap_uf, 9.3, places=6)
        self.assertGreaterEqual(ldo_cap_uf, 1.0)
        self.assertLessEqual(ldo_cap_uf, 22.0)
        self.assertAlmostEqual(ldo_cap_uf, 5.7, places=6)

        # Total footprint & DNP counts
        self.assertEqual(len(comps), 70)
        self.assertEqual(len(footprints), 70)
        net_dnp = {r for r, info in comps.items() if info.dnp}
        pcb_dnp = {r for r, info in footprints.items() if info.dnp}
        self.assertEqual(len(net_dnp), 9)
        self.assertEqual(len(pcb_dnp), 9)
        self.assertEqual(net_dnp, pcb_dnp)

        # BOM & CPL parity
        with (_R3_DIR / "jlcpcb_bom.csv").open(newline="", encoding="utf-8") as f:
            jlcpcb_rows = list(csv.DictReader(f))
        with (_R3_DIR / "production" / "bom.csv").open(newline="", encoding="utf-8") as f:
            prod_bom_rows = list(csv.DictReader(f))
        with (_R3_DIR / "production" / "cpl.csv").open(newline="", encoding="utf-8") as f:
            cpl_rows = list(csv.DictReader(f))

        self.assertEqual(len(jlcpcb_rows), 30)
        self.assertEqual(prod_bom_rows, jlcpcb_rows)
        unique_lcsc = {row["LCSC Part #"].strip() for row in jlcpcb_rows}
        self.assertEqual(len(unique_lcsc), 28)

        c28323_rows = [r for r in jlcpcb_rows if r["LCSC Part #"].strip() == "C28323"]
        self.assertEqual(len(c28323_rows), 1)
        self.assertEqual(c28323_rows[0]["Designator"], "C11, C12, C18, C20, C22")

        bom_designators = [
            d.strip()
            for row in jlcpcb_rows
            for d in row["Designator"].split(",")
            if d.strip()
        ]
        self.assertNotIn("C6", bom_designators)
        self.assertIn("C22", bom_designators)

        top_rows = [r for r in cpl_rows if r["Layer"] == "Top"]
        bottom_rows = [r for r in cpl_rows if r["Layer"] == "Bottom"]
        self.assertEqual(len(top_rows), 55)
        self.assertEqual(len(bottom_rows), 0)
        cpl_refs = {r["Designator"] for r in cpl_rows}
        self.assertNotIn("C6", cpl_refs)
        self.assertIn("C22", cpl_refs)

    def test_u3_ldo_5v_fcu_thermal_pour(self) -> None:
        pcb = _load_pcb(_R3_DIR / "micropetal_uno_r3.kicad_pcb")
        ldo_zones = [z for z in pcb.zones if z.net in ("LDO_5V", "/LDO_5V")]
        self.assertTrue(ldo_zones, "Expected F.Cu-only LDO_5V thermal pour zone")

        fcu_polys: list[tuple[tuple[float, float], ...]] = []
        for z in ldo_zones:
            self.assertNotIn("B.Cu", z.layers, "LDO_5V zone must not be on B.Cu")
            self.assertEqual(z.layers, ("F.Cu",))
            for fp_poly in z.filled_polygons:
                self.assertEqual(fp_poly.layer, "F.Cu")
                fcu_polys.append(fp_poly.pts)

        total_area = sum(_polygon_area(pts) for pts in fcu_polys)
        self.assertGreaterEqual(
            total_area,
            120.0,
            f"LDO_5V F.Cu filled area {total_area:.2f} mm^2 < 120.0 mm^2",
        )

        gnd_vias = [(v.x, v.y) for v in pcb.vias if v.net == "GND"]
        punctures = [
            (vx, vy)
            for vx, vy in gnd_vias
            if any(_point_in_polygon(vx, vy, pts) for pts in fcu_polys)
        ]
        self.assertEqual(
            punctures,
            [],
            f"GND vias must not puncture LDO_5V F.Cu thermal pour: {punctures}",
        )

    def test_u7_and_regulator_decoupling_pad_proximity(self) -> None:
        pcb = _load_pcb(_R3_DIR / "micropetal_uno_r3.kicad_pcb")
        fps = pcb.footprints
        for ref in ("U7", "U3", "U2", "C20", "C22", "C11", "C14"):
            self.assertIn(ref, set(fps), f"Missing footprint {ref}")

        limits = [
            ("U7", "C20", 5.0),
            ("U7", "C22", 5.0),
            ("U7", "C11", 5.0),
            ("U3", "C14", 4.5),
            ("U2", "C11", 5.0),
        ]
        for ref_a, ref_b, max_mm in limits:
            dist = _min_pad_center_distance(fps, ref_a, ref_b)
            self.assertLessEqual(
                dist,
                max_mm,
                f"min pad distance {ref_a}-{ref_b} = {dist:.3f} mm > {max_mm:.1f} mm",
            )

    def test_rp001_signal_vias_have_nearby_gnd_via(self) -> None:
        pcb = _load_pcb(_R3_DIR / "micropetal_uno_r3.kicad_pcb")
        gnd_vias = [(v.x, v.y) for v in pcb.vias if v.net == "GND"]
        self.assertTrue(gnd_vias, "Expected GND stitching vias on board")

        unstitched: list[tuple[str, float, float, float]] = []
        for via in pcb.vias:
            if via.net in _POWER_AND_GROUND_NETS:
                continue
            nearest = min(math.hypot(via.x - gx, via.y - gy) for gx, gy in gnd_vias)
            if nearest > 3.0:
                unstitched.append(
                    (via.net, round(via.x, 3), round(via.y, 3), round(nearest, 3))
                )

        self.assertEqual(
            unstitched,
            [],
            f"Signal vias missing GND via within <= 3.0 mm (RP-001): {unstitched}",
        )

    def test_be001_non_header_signal_segments_edge_clearance(self) -> None:
        pcb = _load_pcb(_R3_DIR / "micropetal_uno_r3.kicad_pcb")
        edges = pcb.edge_segments
        self.assertTrue(edges, "Expected Edge.Cuts outline segments")

        near_edge: list[tuple[str, str, float, float, float]] = []
        for seg in pcb.segments:
            if seg.layer not in ("F.Cu", "B.Cu"):
                continue
            if seg.net in _POWER_AND_GROUND_NETS:
                continue
            mx = 0.5 * (seg.x1 + seg.x2)
            my = 0.5 * (seg.y1 + seg.y2)
            dist = min(
                _point_to_segment_distance(mx, my, es.x1, es.y1, es.x2, es.y2)
                for es in edges
            )
            if dist < 1.60:
                near_edge.append(
                    (seg.net, seg.layer, round(dist, 3), round(mx, 2), round(my, 2))
                )

        self.assertEqual(
            near_edge,
            [],
            f"Signal segment midpoints < 1.60 mm from Edge.Cuts (BE-001): {near_edge}",
        )

    def test_y1_crystal_traces_bcu_gnd_reference_coverage(self) -> None:
        pcb = _load_pcb(_R3_DIR / "micropetal_uno_r3.kicad_pcb")
        bcu_gnd_polys = [
            fp_poly.pts
            for z in pcb.zones
            if z.net == "GND" and "B.Cu" in z.layers
            for fp_poly in z.filled_polygons
            if fp_poly.layer == "B.Cu"
        ]
        self.assertTrue(bcu_gnd_polys, "Expected filled B.Cu GND zone polygons")

        for crystal_net in ("Net-(U1-PF0)", "Net-(U1-PF1)"):
            total_len = 0.0
            covered_len = 0.0
            for seg in pcb.segments:
                if seg.net != crystal_net or seg.layer != "F.Cu":
                    continue
                seg_len = math.hypot(seg.x2 - seg.x1, seg.y2 - seg.y1)
                if seg_len <= 0.0:
                    continue
                steps = max(20, math.ceil(seg_len / 0.05))
                covered_steps = 0
                for k in range(steps):
                    t = (k + 0.5) / steps
                    sx = seg.x1 + (seg.x2 - seg.x1) * t
                    sy = seg.y1 + (seg.y2 - seg.y1) * t
                    if any(_point_in_polygon(sx, sy, pts) for pts in bcu_gnd_polys):
                        covered_steps += 1
                total_len += seg_len
                covered_len += seg_len * (covered_steps / steps)

            self.assertGreater(total_len, 0.0, f"No F.Cu segments found for {crystal_net}")
            coverage = covered_len / total_len
            self.assertGreaterEqual(
                coverage,
                0.80,
                f"{crystal_net} B.Cu GND reference coverage {coverage:.1%} < 80%",
            )

    def test_tht_pads_use_thermal_relief_not_direct_fill(self) -> None:
        pcb = _load_pcb(_R3_DIR / "micropetal_uno_r3.kicad_pcb")
        poured_nets = {"GND", "LDO_5V", "/LDO_5V"}
        full_tht: list[str] = []
        bridges: list[str] = []

        for ref, fp in sorted(pcb.footprints.items()):
            for pad in fp.pads:
                if pad.pad_type != "thru_hole":
                    continue
                if pad.zone_connect == 2:
                    full_tht.append(f"{ref}.{pad.num} ({pad.net})")
                if pad.net not in poured_nets:
                    continue
                pad_r = min(pad.size[0], pad.size[1]) * 0.5
                for seg in pcb.segments:
                    if seg.layer not in ("F.Cu", "B.Cu") or seg.net != pad.net:
                        continue
                    d = _point_to_segment_distance(
                        pad.x, pad.y, seg.x1, seg.y1, seg.x2, seg.y2
                    )
                    if d < pad_r + 0.10:
                        bridges.append(
                            f"{ref}.{pad.num}({pad.net})<-{seg.layer}"
                            f"({seg.x1:.2f},{seg.y1:.2f})->({seg.x2:.2f},{seg.y2:.2f})"
                        )

        self.assertEqual(
            full_tht,
            [],
            f"THT pads must use thermal relief, not direct zone connection: {full_tht}",
        )
        self.assertEqual(
            bridges,
            [],
            f"Same-net tracks must not bridge THT pad thermal relief gaps: {bridges}",
        )

    def test_u3_ldo_5v_thermal_pour_free_of_intruding_traces(self) -> None:
        pcb = _load_pcb(_R3_DIR / "micropetal_uno_r3.kicad_pcb")
        ldo_zones = [z for z in pcb.zones if z.net in ("LDO_5V", "/LDO_5V")]
        self.assertTrue(ldo_zones, "Expected LDO_5V thermal pour zone")
        outline = ldo_zones[0].outline_pts
        self.assertTrue(outline, "Expected LDO_5V zone outline polygon")

        u3 = pcb.footprints["U3"]

        def _in_u3_bcu_shadow(x: float, y: float) -> bool:
            return (u3.x - 6.1 <= x <= u3.x + 3.5) and (u3.y - 5.0 <= y <= u3.y + 3.6)

        intruders: list[str] = []
        for via in pcb.vias:
            if via.net not in ("LDO_5V", "/LDO_5V") and _point_in_polygon(
                via.x, via.y, outline
            ):
                intruders.append(f"VIA({via.net})@({via.x:.2f},{via.y:.2f})")
            elif via.net != "GND" and _in_u3_bcu_shadow(via.x, via.y):
                intruders.append(f"VIA_U3({via.net})@({via.x:.2f},{via.y:.2f})")

        for seg in pcb.segments:
            if seg.layer not in ("F.Cu", "B.Cu"):
                continue
            seg_len = math.hypot(seg.x2 - seg.x1, seg.y2 - seg.y1)
            steps = max(8, math.ceil(seg_len / 0.10))
            for k in range(steps + 1):
                t = k / steps
                qx = seg.x1 + (seg.x2 - seg.x1) * t
                qy = seg.y1 + (seg.y2 - seg.y1) * t
                if seg.layer == "F.Cu" and seg.net not in ("LDO_5V", "/LDO_5V"):
                    if _point_in_polygon(qx, qy, outline):
                        intruders.append(
                            f"F.Cu({seg.net})({seg.x1:.2f},{seg.y1:.2f})->({seg.x2:.2f},{seg.y2:.2f})"
                        )
                        break
                elif seg.layer == "B.Cu" and _in_u3_bcu_shadow(qx, qy):
                    intruders.append(
                        f"B.Cu({seg.net})({seg.x1:.2f},{seg.y1:.2f})->({seg.x2:.2f},{seg.y2:.2f})"
                    )
                    break

        self.assertEqual(
            intruders,
            [],
            f"Traces/vias intrude into U3 LDO_5V heat-dispersal keepout: {intruders}",
        )

    def test_perimeter_gnd_stitching_vias_present(self) -> None:
        pcb = _load_pcb(_R3_DIR / "micropetal_uno_r3.kicad_pcb")
        gnd_vias = [(v.x, v.y) for v in pcb.vias if v.net == "GND"]
        expected_targets = (
            (103.6, 54.4),
            (101.6, 62.2),
            (101.6, 78.2),
            (106.4, 86.4),
            (104.2, 94.8),
            (104.0, 98.6),
            (167.4, 93.4),
            (167.4, 102.0),
        )
        missing: list[tuple[float, float]] = []
        for tx, ty in expected_targets:
            if not any(math.hypot(tx - gx, ty - gy) <= 0.15 for gx, gy in gnd_vias):
                missing.append((tx, ty))
        self.assertEqual(
            missing,
            [],
            f"Missing perimeter GND stitching via(s) within 0.15 mm: {missing}",
        )


if __name__ == "__main__":
    unittest.main()
