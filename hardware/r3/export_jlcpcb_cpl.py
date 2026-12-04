#!/usr/bin/env python3
"""Convert KiCad SMD position CSVs to JLCPCB CPL format with rotation offsets and BOM parity checks."""

from __future__ import annotations

import argparse
import csv
import pathlib
import re
import sys

ROTATION_OFFSETS: tuple[tuple[str, float], ...] = (
    ("QFN-", 90.0),
    ("SOT-23", 180.0),
)

SIDE_MAP: dict[str, str] = {
    "top": "Top",
    "bottom": "Bottom",
}


def rotation_offset_for_package(package: str) -> float:
    """Return the JLCPCB placement rotation offset in degrees for a KiCad footprint name."""
    pkg = package.strip()
    for prefix, offset in ROTATION_OFFSETS:
        if pkg.startswith(prefix):
            return offset
    return 0.0


def format_rotation(raw_rot: str, offset: float) -> str:
    """Normalize rotation to [0, 360) and format cleanly without trailing zeros."""
    normalized = (float(raw_rot) + offset) % 360.0
    if abs(normalized - 360.0) < 1e-6 or abs(normalized) < 1e-6:
        return "0"
    rounded = round(normalized)
    if abs(normalized - rounded) < 1e-6:
        return str(int(rounded) % 360)
    formatted = f"{normalized:.4f}".rstrip("0").rstrip(".")
    return "0" if formatted in ("", "-0") else formatted


def natural_designator_key(designator: str) -> tuple[str, int, str]:
    """Sort key ordering designators by alphabetic prefix then numeric index."""
    match = re.match(r"^([A-Za-z]+)(\d+)(.*)$", designator.strip())
    if match:
        return (match.group(1), int(match.group(2)), match.group(3))
    return (designator.strip(), 0, "")


def read_pos_csv(path: pathlib.Path) -> list[dict[str, str]]:
    """Read a KiCad position CSV file using UTF-8 BOM-safe decoding."""
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        required = {"Ref", "Package", "PosX", "PosY", "Rot", "Side"}
        fieldnames = set(reader.fieldnames or [])
        missing_cols = required - fieldnames
        if missing_cols:
            raise ValueError(
                f"{path} is missing expected KiCad pos columns: {sorted(missing_cols)}"
            )
        return [row for row in reader if any((v or "").strip() for v in row.values())]


def read_bom_designators(bom_path: pathlib.Path) -> set[str]:
    """Extract and validate populated designators from a JLCPCB BOM CSV."""
    with bom_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        required = {"Comment", "Designator", "Footprint", "LCSC Part #"}
        fieldnames = set(reader.fieldnames or [])
        missing_cols = required - fieldnames
        if missing_cols:
            raise ValueError(
                f"{bom_path} is missing expected JLCPCB BOM columns: {sorted(missing_cols)}"
            )

        designators: set[str] = set()
        duplicates: list[str] = []
        missing_lcsc: list[str] = []

        for row_idx, row in enumerate(reader, start=2):
            lcsc = (row.get("LCSC Part #") or "").strip()
            raw_refs = (row.get("Designator") or "").strip()
            if not raw_refs:
                raise ValueError(f"{bom_path}:{row_idx} has an empty Designator cell")
            refs = [ref.strip() for ref in raw_refs.split(",") if ref.strip()]
            if not lcsc.startswith("C") or len(lcsc) < 2:
                missing_lcsc.append(f"row {row_idx} ({', '.join(refs)}): {lcsc!r}")
            for ref in refs:
                if ref in designators:
                    duplicates.append(ref)
                designators.add(ref)

    if missing_lcsc:
        raise ValueError(
            f"{bom_path} has invalid/missing LCSC Part # entries: {'; '.join(missing_lcsc)}"
        )
    if duplicates:
        raise ValueError(
            f"{bom_path} contains duplicate BOM designators: {sorted(set(duplicates))}"
        )
    return designators


def convert_rows(rows: list[dict[str, str]]) -> list[tuple[str, str, str, str, str]]:
    """Transform KiCad pos rows into sorted JLCPCB CPL tuples."""
    placements: list[tuple[str, str, str, str, str]] = []
    seen_refs: set[str] = set()
    duplicates: list[str] = []

    for row in rows:
        designator = row["Ref"].strip()
        if designator in seen_refs:
            duplicates.append(designator)
        seen_refs.add(designator)

        side_key = row["Side"].strip().lower()
        if side_key not in SIDE_MAP:
            raise ValueError(f"Unknown placement side {row['Side']!r} for {designator}")
        layer = SIDE_MAP[side_key]

        offset = rotation_offset_for_package(row["Package"])
        rot_str = format_rotation(row["Rot"], offset)
        mid_x = f"{float(row['PosX']):.4f}"
        mid_y = f"{float(row['PosY']):.4f}"
        placements.append((designator, mid_x, mid_y, rot_str, layer))

    if duplicates:
        raise ValueError(f"Duplicate CPL designators found: {sorted(set(duplicates))}")

    placements.sort(key=lambda item: natural_designator_key(item[0]))
    return placements


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Generate a verified JLCPCB CPL CSV from KiCad SMD position CSVs."
    )
    parser.add_argument(
        "--front",
        required=True,
        type=pathlib.Path,
        help="Path to KiCad front-side SMD position CSV.",
    )
    parser.add_argument(
        "--back",
        type=pathlib.Path,
        default=None,
        help="Optional path to KiCad back-side SMD position CSV.",
    )
    parser.add_argument(
        "--bom",
        required=True,
        type=pathlib.Path,
        help="Path to JLCPCB BOM CSV for strict 1-to-1 designator parity.",
    )
    parser.add_argument(
        "--output",
        required=True,
        type=pathlib.Path,
        help="Output JLCPCB CPL CSV path.",
    )
    parser.add_argument(
        "--allow-back",
        action="store_true",
        help="Allow back-side SMT placements instead of failing.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Entrypoint for JLCPCB CPL generation and BOM parity verification."""
    args = parse_args(argv)

    front_rows = read_pos_csv(args.front)
    back_rows = read_pos_csv(args.back) if args.back is not None else []

    if back_rows and not args.allow_back:
        back_refs = [row["Ref"].strip() for row in back_rows]
        print(
            f"ERROR: Found {len(back_rows)} back-side SMT placements ({', '.join(back_refs)}), "
            "which violates the single-sided F.Cu PCBA rule. Pass --allow-back to include them.",
            file=sys.stderr,
        )
        return 1

    all_rows = [*front_rows, *back_rows] if args.allow_back else front_rows
    placements = convert_rows(all_rows)
    cpl_designators = {row[0] for row in placements}
    bom_designators = read_bom_designators(args.bom)

    missing_in_cpl = sorted(
        bom_designators - cpl_designators, key=natural_designator_key
    )
    extra_in_cpl = sorted(cpl_designators - bom_designators, key=natural_designator_key)
    if missing_in_cpl or extra_in_cpl:
        print(
            "ERROR: BOM/CPL designator parity mismatch!\n"
            f"  In BOM but missing from CPL ({len(missing_in_cpl)}): {missing_in_cpl}\n"
            f"  In CPL but missing from BOM ({len(extra_in_cpl)}): {extra_in_cpl}",
            file=sys.stderr,
        )
        return 1

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["Designator", "Mid X", "Mid Y", "Rotation", "Layer"])
        writer.writerows(placements)

    count = len(placements)
    print(
        f"Wrote {count} SMT placements to {args.output} "
        f"(BOM parity: {count}/{len(bom_designators)}, back SMT: {len(back_rows)})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
