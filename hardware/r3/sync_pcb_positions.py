#!/usr/bin/env python3
"""Sync repositioned footprints, QR box, and silkscreen from KiCad PCB back into Python and silk_layout.json."""

from __future__ import annotations

import argparse
import ast
import os
import pathlib
import re
import sys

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
_REPO_ROOT = _R3_DIR.parents[1]
_SILK_SCRIPTS = (
    _REPO_ROOT / ".agents" / "skills" / "kicad-silkscreen-markup" / "scripts"
)
if str(_SILK_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SILK_SCRIPTS))

import silk_layout as sl

DEFAULT_PCB = _R3_DIR / "micropetal_uno_r3.kicad_pcb"
DEFAULT_PY = _R3_DIR / "micropetal_uno_r3_pcb.py"
DEFAULT_LAYOUT = _R3_DIR / "silk_layout.json"

BOARD_MARKER_REFS = frozenset(
    {"U1", "U2", "U3", "U5", "U6", "D5", "Y1", "J1", "J3", "C14"}
)


def _ref_sort_key(ref: str) -> tuple[str, int, str]:
    match = re.match(r"^([A-Za-z_]+?)(\d+)$", ref)
    if match:
        return (match.group(1), int(match.group(2)), ref)
    return (ref, -1, ref)


def _norm_float(val: float, decimals: int = 3) -> float:
    rounded = round(val, decimals)
    return 0.0 if rounded == 0.0 else rounded


def _norm_deg(deg: float) -> float:
    angle = round(deg % 360.0, 2)
    return 0.0 if angle in (0.0, 360.0) else angle


def _fmt_deg(deg: float) -> str:
    if abs(deg - round(deg, 1)) < 1e-6:
        return f"{deg:.1f}"
    return f"{deg:.2f}"


def _fmt_compact_coord(val: float) -> str:
    v = _norm_float(val, 3)
    s = f"{v:.3f}".rstrip("0").rstrip(".")
    if "." not in s:
        s += ".0"
    return s


def _angle_diff_deg(a: float, b: float) -> float:
    return abs(((a - b + 180.0) % 360.0) - 180.0)


def _line_byte_offsets(src_bytes: bytes) -> list[int]:
    """Return starting UTF-8 byte offset for each 1-based line number."""
    offsets = [0, 0]
    for line in src_bytes.splitlines(keepends=True):
        offsets.append(offsets[-1] + len(line))
    return offsets


def _node_byte_span(node: ast.AST, line_offsets: list[int]) -> tuple[int, int]:
    """Return (start_byte, end_byte) for an AST node using UTF-8 byte offsets."""
    if node.end_lineno is None or node.end_col_offset is None:
        raise ValueError(f"AST node missing end span: {ast.dump(node)}")
    start = line_offsets[node.lineno] + node.col_offset
    end = line_offsets[node.end_lineno] + node.end_col_offset
    return start, end


def _extract_module_xy_origin(tree: ast.Module) -> tuple[float, float] | None:
    vals: dict[str, float] = {}
    for stmt in tree.body:
        target_name: str | None = None
        val_node: ast.AST | None = None
        if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
            if isinstance(stmt.targets[0], ast.Name):
                target_name = stmt.targets[0].id
                val_node = stmt.value
        elif isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
            target_name = stmt.target.id
            val_node = stmt.value
        if target_name in ("X0", "Y0") and val_node is not None:
            try:
                num = ast.literal_eval(val_node)
                if isinstance(num, (int, float)):
                    vals[target_name] = float(num)
            except (ValueError, TypeError):
                pass
    if "X0" in vals and "Y0" in vals:
        return vals["X0"], vals["Y0"]
    return None


def _find_qr_assign(tree: ast.Module) -> ast.AST | None:
    for stmt in tree.body:
        if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
            t = stmt.targets[0]
            if isinstance(t, ast.Name) and t.id == "QR_BOX_LOCAL":
                return stmt.value
        elif (
            isinstance(stmt, ast.AnnAssign)
            and isinstance(stmt.target, ast.Name)
            and stmt.target.id == "QR_BOX_LOCAL"
        ):
            return stmt.value
    return None


def _find_placements_dict(tree: ast.Module) -> ast.Dict | None:
    for stmt in tree.body:
        if isinstance(stmt, ast.FunctionDef) and stmt.name == "build_placements":
            for inner in stmt.body:
                val_node: ast.AST | None = None
                if isinstance(inner, ast.Assign) and len(inner.targets) == 1:
                    if (
                        isinstance(inner.targets[0], ast.Name)
                        and inner.targets[0].id == "local"
                    ):
                        val_node = inner.value
                elif (
                    isinstance(inner, ast.AnnAssign)
                    and isinstance(inner.target, ast.Name)
                    and inner.target.id == "local"
                ):
                    val_node = inner.value
                if isinstance(val_node, ast.Dict):
                    return val_node
    return None


def extract_board_placements(
    board: pcbnew.BOARD, ox: float, oy: float
) -> dict[str, tuple[float, float, float, bool]]:
    """Extract board-local (lx, ly, rot_deg, is_back) for every footprint on `board`."""
    placements: dict[str, tuple[float, float, float, bool]] = {}
    for fp in sorted(
        board.GetFootprints(), key=lambda f: _ref_sort_key(f.GetReference())
    ):
        ref = fp.GetReference()
        pos = fp.GetPosition()
        lx = _norm_float(pcbnew.ToMM(pos.x) - ox, 3)
        ly = _norm_float(pcbnew.ToMM(pos.y) - oy, 3)
        rot = _norm_deg(float(fp.GetOrientationDegrees()))
        is_back = bool(fp.IsFlipped())
        placements[ref] = (lx, ly, rot, is_back)
    return placements


def extract_qr_box_local(silk_layout: dict) -> tuple[float, float, float, float] | None:
    """Extract normalized (x0, y0, x1, y1) of the F.SilkS QR rect from silk layout."""
    rects = silk_layout.get("qr_rects", [])
    if not rects:
        return None
    f_filled = [
        r for r in rects if r.get("layer") == "F.SilkS" and bool(r.get("filled", True))
    ]
    candidates = f_filled or (rects if len(rects) == 1 else [])
    if not candidates:
        return None
    best = min(
        candidates,
        key=lambda r: (
            abs(abs(float(r["x1"]) - float(r["x0"])) - 5.0)
            + abs(abs(float(r["y1"]) - float(r["y0"])) - 5.0)
        ),
    )
    x0 = _norm_float(min(float(best["x0"]), float(best["x1"])), 3)
    y0 = _norm_float(min(float(best["y0"]), float(best["y1"])), 3)
    x1 = _norm_float(max(float(best["x0"]), float(best["x1"])), 3)
    y1 = _norm_float(max(float(best["y0"]), float(best["y1"])), 3)
    return (x0, y0, x1, y1)


def sync_python_source(
    py_path: pathlib.Path,
    board_placements: dict[str, tuple[float, float, float, bool]],
    qr_box: tuple[float, float, float, float] | None,
    board_ox_oy: tuple[float, float],
    *,
    dry_run: bool,
) -> tuple[list[str], str | None, list[str]]:
    """Patch `build_placements()` and `QR_BOX_LOCAL` in `py_path` via AST byte spans.

    Returns (moved_refs, qr_change_msg, placement_diff_lines).
    """
    src = py_path.read_text(encoding="utf-8")
    tree = ast.parse(src, filename=str(py_path))

    py_origin = _extract_module_xy_origin(tree)
    if py_origin is not None and (
        abs(py_origin[0] - board_ox_oy[0]) > 1e-3
        or abs(py_origin[1] - board_ox_oy[1]) > 1e-3
    ):
        print(
            f"WARNING: Board origin ({board_ox_oy[0]:.3f}, {board_ox_oy[1]:.3f}) differs "
            f"from {py_path.name} X0/Y0 ({py_origin[0]:.3f}, {py_origin[1]:.3f})."
        )

    src_bytes = src.encode("utf-8")
    line_offsets = _line_byte_offsets(src_bytes)
    replacements: list[tuple[int, int, bytes]] = []

    qr_change_msg: str | None = None
    if qr_box is not None:
        qr_val_node = _find_qr_assign(tree)
        if qr_val_node is None:
            print(f"WARNING: Could not find QR_BOX_LOCAL in {py_path.name}.")
        else:
            old_qr = ast.literal_eval(qr_val_node)
            if (
                not isinstance(old_qr, tuple)
                or len(old_qr) != 4
                or any(abs(float(a) - b) > 1e-3 for a, b in zip(old_qr, qr_box))
            ):
                new_qr_str = (
                    f"({_fmt_compact_coord(qr_box[0])}, {_fmt_compact_coord(qr_box[1])}, "
                    f"{_fmt_compact_coord(qr_box[2])}, {_fmt_compact_coord(qr_box[3])})"
                )
                s_b, e_b = _node_byte_span(qr_val_node, line_offsets)
                replacements.append((s_b, e_b, new_qr_str.encode("utf-8")))
                qr_change_msg = f"QR_BOX_LOCAL: {old_qr} -> {qr_box}"

    local_dict = _find_placements_dict(tree)
    if local_dict is None:
        raise RuntimeError(
            f"Could not find `local` dict in `build_placements()` in {py_path}"
        )

    moved_refs: list[str] = []
    diff_lines: list[str] = []
    seen_refs: set[str] = set()

    for k_node, v_node in zip(local_dict.keys, local_dict.values):
        if k_node is None:
            continue
        ref = ast.literal_eval(k_node)
        seen_refs.add(ref)
        if ref not in board_placements:
            print(f"WARNING: {ref!r} in {py_path.name} was not found on the PCB.")
            continue
        old_val = ast.literal_eval(v_node)
        ox_l, oy_l, orot, oback = (
            float(old_val[0]),
            float(old_val[1]),
            float(old_val[2]),
            bool(old_val[3]),
        )
        nx, ny, nrot, nback = board_placements[ref]
        if (
            abs(nx - ox_l) > 1e-3
            or abs(ny - oy_l) > 1e-3
            or _angle_diff_deg(nrot, orot) > 1e-2
            or nback != oback
        ):
            moved_refs.append(ref)
            old_side = "B.Cu" if oback else "F.Cu"
            new_side = "B.Cu" if nback else "F.Cu"
            dx = nx - ox_l
            dy = ny - oy_l
            diff_lines.append(
                f"{ref}: ({ox_l:.3f}, {oy_l:.3f}, {orot:.1f}°, {old_side}) -> "
                f"({nx:.3f}, {ny:.3f}, {nrot:.1f}°, {new_side}) "
                f"[dx={dx:+.3f}, dy={dy:+.3f}]"
            )
            new_tuple_str = f"({nx:.3f}, {ny:.3f}, {_fmt_deg(nrot)}, {nback})"
            s_b, e_b = _node_byte_span(v_node, line_offsets)
            replacements.append((s_b, e_b, new_tuple_str.encode("utf-8")))

    extra_on_board = sorted(set(board_placements) - seen_refs, key=_ref_sort_key)
    if extra_on_board:
        print(
            "WARNING: Board footprints not present in build_placements(): "
            + ", ".join(extra_on_board)
        )

    if replacements and not dry_run:
        patched = bytearray(src_bytes)
        for s_b, e_b, rep in sorted(replacements, key=lambda x: x[0], reverse=True):
            patched[s_b:e_b] = rep
        patched_text = patched.decode("utf-8")
        ast.parse(patched_text, filename=str(py_path))
        py_path.write_text(patched_text, encoding="utf-8")

    return moved_refs, qr_change_msg, diff_lines


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Sync repositioned footprints, QR box, and silkscreen from a KiCad PCB "
            "back into micropetal_uno_r3_pcb.py and silk_layout.json."
        )
    )
    parser.add_argument(
        "--pcb",
        type=pathlib.Path,
        default=DEFAULT_PCB,
        help=f"Source .kicad_pcb file (default: {DEFAULT_PCB.name}).",
    )
    parser.add_argument(
        "--py",
        type=pathlib.Path,
        default=DEFAULT_PY,
        help=f"Target PCB generator Python script (default: {DEFAULT_PY.name}).",
    )
    parser.add_argument(
        "--layout",
        type=pathlib.Path,
        default=DEFAULT_LAYOUT,
        help=f"Target silkscreen layout JSON (default: {DEFAULT_LAYOUT.name}).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show placement, QR box, and silkscreen diffs without writing files.",
    )
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument(
        "--placements-only",
        action="store_true",
        help="Sync only build_placements() and QR_BOX_LOCAL in the Python script.",
    )
    scope.add_argument(
        "--silk-only",
        action="store_true",
        help="Sync only silk_layout.json without modifying the Python script.",
    )
    parser.add_argument(
        "--auto-silk-moved",
        action="store_true",
        help=(
            "Set moved footprints to 'auto' in silk_layout.json so the next PCB build "
            "auto-places their labels around their new positions."
        ),
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.auto_silk_moved and (args.placements_only or args.silk_only):
        print(
            "ERROR: --auto-silk-moved requires syncing both placements and silkscreen "
            "(cannot be combined with --placements-only or --silk-only)."
        )
        return 2

    if not args.pcb.exists():
        print(f"ERROR: Missing PCB file: {args.pcb}")
        return 1
    if not args.silk_only and not args.py.exists():
        print(f"ERROR: Missing Python PCB script: {args.py}")
        return 1

    board = pcbnew.LoadBoard(str(args.pcb))
    ox, oy, _ = sl.resolve_board_origin_and_bounds(board)
    board_placements = extract_board_placements(board, ox, oy)
    new_silk = sl.extract_silk_layout(board)
    qr_box = extract_qr_box_local(new_silk)

    moved_refs: list[str] = []
    qr_change_msg: str | None = None
    placement_diffs: list[str] = []

    if not args.silk_only:
        moved_refs, qr_change_msg, placement_diffs = sync_python_source(
            args.py,
            board_placements,
            qr_box,
            (ox, oy),
            dry_run=args.dry_run,
        )
        mode_tag = "[dry-run] " if args.dry_run else ""
        print(
            f"{mode_tag}Placements ({args.pcb.name} -> {args.py.name}): "
            f"{len(placement_diffs)} footprint(s) changed"
        )
        for line in placement_diffs:
            print(f"  - {line}")
        if qr_change_msg:
            print(f"  - {qr_change_msg}")
        if not placement_diffs and not qr_change_msg:
            print("  - No placement or QR box changes.")

    if not args.placements_only:
        old_silk = sl.load_silk_layout(args.layout) if args.layout.exists() else None
        if args.auto_silk_moved and moved_refs:
            fps_map = new_silk.get("footprints", {})
            auto_marked: list[str] = []
            for ref in moved_refs:
                if ref in fps_map and ref != "A1":
                    fps_map[ref] = "auto"
                    auto_marked.append(ref)
            if auto_marked:
                print(
                    "Marked moved footprint(s) as 'auto' in silk_layout.json: "
                    + ", ".join(auto_marked)
                )

        silk_diffs = sl.summarize_silk_diff(old_silk, new_silk)
        mode_tag = "[dry-run] " if args.dry_run else ""
        print(f"{mode_tag}Silkscreen ({args.pcb.name} -> {args.layout.name}):")
        if silk_diffs:
            for line in silk_diffs:
                print(f"  - {line}")
        else:
            print("  - No silkscreen changes.")

        if not args.dry_run and (old_silk is None or new_silk != old_silk):
            args.layout.parent.mkdir(parents=True, exist_ok=True)
            args.layout.write_text(
                sl.format_silk_layout_json(new_silk), encoding="utf-8"
            )

    if moved_refs and not args.silk_only:
        marker_hits = [r for r in moved_refs if r in BOARD_MARKER_REFS]
        if marker_hits:
            print(
                "NOTE: Moved part(s) with board-level markers ("
                + ", ".join(marker_hits)
                + "). Pin-1 dots and J1/J3/C14 pinout labels live on the board layer "
                "and do not move automatically with footprints in KiCad — drag them in "
                "KiCad too or run `make pcb-regen-silk` to regenerate silkscreen."
            )

    lock_msg = sl._check_kicad_lock_warning(args.pcb)
    if lock_msg:
        print(lock_msg)

    return 0


if __name__ == "__main__":
    sys.exit(main())
