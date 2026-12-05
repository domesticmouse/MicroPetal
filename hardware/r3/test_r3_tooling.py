#!/usr/bin/env python3
"""Unit tests for Rev R3 schematic, CPL, and power-trunk verification tooling."""

from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

_R3_DIR = pathlib.Path(__file__).resolve().parent
_REPO_ROOT = _R3_DIR.parents[1]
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


if __name__ == "__main__":
    unittest.main()
