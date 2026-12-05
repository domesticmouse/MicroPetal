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


if __name__ == "__main__":
    unittest.main()
