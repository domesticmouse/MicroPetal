#!/usr/bin/env python3
"""Unit tests for width-aware clearance and per-net via sizing in GridRouter."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import pcbnew_layout_template as plt


class TestIsPassableWidthAware(unittest.TestCase):
    """Seam 1: is_passable and line_passable with optional track_width."""

    def test_default_and_narrow_track_width_match_baseline(self) -> None:
        for step, tw, clr in ((0.20, 0.16, 0.15), (0.25, 0.25, 0.20)):
            router = plt.GridRouter(
                0.0, 0.0, 10.0, 10.0, step=step, track_width=tw, clearance=clr
            )
            router.mark_segment(0, 5.0, 2.0, 5.0, 8.0, tw, net_code=1)

            for gy in range(router.ny):
                for gx in range(router.nx):
                    baseline = router.is_passable(0, gx, gy, net_code=2)
                    self.assertEqual(
                        router.is_passable(0, gx, gy, net_code=2, track_width=tw),
                        baseline,
                    )
                    self.assertEqual(
                        router.is_passable(0, gx, gy, net_code=2, track_width=tw * 0.5),
                        baseline,
                    )

    def test_wide_trace_inflates_clearance_around_foreign_segments_r3_grid(
        self,
    ) -> None:
        # R3 grid: step=0.20, track_width=0.16, clearance=0.15
        # Foreign 0.16 mm segment at x=5.0: mark_segment marks r = 0.08+0.15+0.08 = 0.31 mm
        # (blocks gx within 0.20 mm, i.e., x in [4.80, 5.20]).
        # For a 0.60 mm track, required center spacing from a 0.16 mm track is:
        # 0.16/2 + 0.15 + 0.60/2 = 0.53 mm -> x=5.40 (0.40 mm) must fail, x=5.60 (0.60 mm) must pass.
        router = plt.GridRouter(
            0.0, 0.0, 10.0, 10.0, step=0.20, track_width=0.16, clearance=0.15
        )
        router.mark_segment(0, 5.0, 2.0, 5.0, 8.0, 0.16, net_code=1)

        gx_54, gy_50 = router.to_grid(5.40, 5.00)
        gx_56, _ = router.to_grid(5.60, 5.00)
        self.assertTrue(router.is_passable(0, gx_54, gy_50, net_code=2))
        self.assertFalse(
            router.is_passable(0, gx_54, gy_50, net_code=2, track_width=0.60)
        )
        self.assertTrue(
            router.is_passable(0, gx_56, gy_50, net_code=2, track_width=0.60)
        )

        # Foreign 0.60 mm point segment at (2.0, 5.0): r = 0.30+0.15+0.08 = 0.53 mm.
        # Diagonal offset (2, 3) from a marked cell? From (2.0, 5.0):
        # mark_segment marks within 0.53 mm: (2.0, 5.0) + (0.40, 0.20) = (2.40, 5.20) (dist 0.447 <= 0.53)
        # Check diagonal (2, 3) grid cells from center (2.0, 5.0): (2.40, 5.60) is dist sqrt(0.4^2+0.6^2)=0.721 < 0.75 mm!
        # Required center spacing between two 0.60 mm traces = 0.30 + 0.15 + 0.30 = 0.75 mm.
        router.mark_segment(0, 2.0, 5.0, 2.0, 5.0, 0.60, net_code=1)
        gx_diag, gy_diag = router.to_grid(2.40, 5.60)
        self.assertFalse(
            router.is_passable(0, gx_diag, gy_diag, net_code=2, track_width=0.60)
        )
        gx_safe, gy_safe = router.to_grid(2.80, 5.00)
        self.assertTrue(
            router.is_passable(0, gx_safe, gy_safe, net_code=2, track_width=0.60)
        )

    def test_wide_trace_inflates_clearance_on_default_quarter_mm_grid(self) -> None:
        # Default grid: step=0.25, track_width=0.25, clearance=0.20
        # Foreign 0.25 mm trace at x=5.0: mark_segment marks r = 0.125+0.20+0.125 = 0.45 mm
        # -> blocks x=5.25 (0.25 mm), leaves x=5.50 (0.50 mm) unmarked.
        # For a 0.60 mm track, required center spacing = 0.125 + 0.20 + 0.30 = 0.625 mm
        # -> x=5.50 (0.50 mm, edge clearance 0.075 < 0.20 mm) must fail; x=5.75 (0.75 mm) must pass.
        router = plt.GridRouter(
            0.0, 0.0, 10.0, 10.0, step=0.25, track_width=0.25, clearance=0.20
        )
        router.mark_segment(0, 5.0, 2.0, 5.0, 8.0, 0.25, net_code=1)

        gx_550, gy_500 = router.to_grid(5.50, 5.00)
        gx_575, _ = router.to_grid(5.75, 5.00)
        self.assertTrue(router.is_passable(0, gx_550, gy_500, net_code=2))
        self.assertFalse(
            router.is_passable(0, gx_550, gy_500, net_code=2, track_width=0.60)
        )
        self.assertTrue(
            router.is_passable(0, gx_575, gy_500, net_code=2, track_width=0.60)
        )

    def test_wide_trace_respects_pads_and_static_blocks_but_allows_same_net(
        self,
    ) -> None:
        router = plt.GridRouter(
            0.0, 0.0, 12.0, 12.0, step=0.20, track_width=0.16, clearance=0.15
        )
        # Foreign pad box on net 1 around (4.0, 4.0) with margin=0.30
        router.mark_pad_box(0, 3.8, 3.8, 4.2, 4.2, margin=0.30, net_code=1)
        # Static obstacle at (8.0, 4.0)
        router.mark_static_rect(0, 7.8, 3.8, 8.2, 4.2, margin=0.0)

        # Cell just outside pad_box margin (4.60 is 0.40 mm from pad edge 4.20 > 0.30 mm,
        # but for 0.60 mm track needs 0.30 + 0.15 = 0.45 mm from pad edge).
        gx_pad_adj, gy_pad_adj = router.to_grid(4.60, 4.00)
        self.assertTrue(router.is_passable(0, gx_pad_adj, gy_pad_adj, net_code=2))
        self.assertFalse(
            router.is_passable(0, gx_pad_adj, gy_pad_adj, net_code=2, track_width=0.60)
        )
        # Same net (net_code=1) is allowed to approach/connect to its own pad!
        self.assertTrue(
            router.is_passable(0, gx_pad_adj, gy_pad_adj, net_code=1, track_width=0.60)
        )

        # Static obstacle at x=8.20: cell at x=8.40 (0.20 mm from edge) passes at default 0.16 mm
        # but must fail for 0.60 mm track.
        gx_stat_adj, gy_stat_adj = router.to_grid(8.40, 4.00)
        self.assertTrue(router.is_passable(0, gx_stat_adj, gy_stat_adj, net_code=2))
        self.assertFalse(
            router.is_passable(
                0, gx_stat_adj, gy_stat_adj, net_code=2, track_width=0.60
            )
        )

        # Same-net segment owner also remains passable for wide trace.
        router.mark_segment(0, 2.0, 8.0, 4.0, 8.0, 0.60, net_code=3)
        gx_own, gy_own = router.to_grid(3.0, 8.0)
        self.assertTrue(
            router.is_passable(0, gx_own, gy_own, net_code=3, track_width=0.60)
        )

    def test_line_passable_threads_track_width(self) -> None:
        router = plt.GridRouter(
            0.0, 0.0, 10.0, 10.0, step=0.20, track_width=0.16, clearance=0.15
        )
        router.mark_segment(0, 5.0, 4.0, 5.0, 6.0, 0.16, net_code=1)

        gx0, gy0 = router.to_grid(5.40, 3.00)
        gx1, gy1 = router.to_grid(5.40, 7.00)
        self.assertTrue(router.line_passable(0, gx0, gy0, gx1, gy1, net_code=2))
        self.assertFalse(
            router.line_passable(0, gx0, gy0, gx1, gy1, net_code=2, track_width=0.60)
        )

        gx_ok0, gy_ok0 = router.to_grid(5.80, 3.00)
        gx_ok1, gy_ok1 = router.to_grid(5.80, 7.00)
        self.assertTrue(
            router.line_passable(
                0, gx_ok0, gy_ok0, gx_ok1, gy_ok1, net_code=2, track_width=0.60
            )
        )


class TestViaSizingAndMarking(unittest.TestCase):
    """Seam 2: can_place_via, mark_via_obstacle, and mark_via_block_circle."""

    def test_via_diam_constructor_default_and_override(self) -> None:
        default_router = plt.GridRouter(0.0, 0.0, 5.0, 5.0)
        self.assertAlmostEqual(default_router.via_diam, 0.60)

        r3_router = plt.GridRouter(
            0.0,
            0.0,
            5.0,
            5.0,
            step=0.20,
            track_width=0.16,
            clearance=0.15,
            via_diam=0.55,
        )
        self.assertAlmostEqual(r3_router.via_diam, 0.55)

    def test_can_place_via_scales_with_via_diam(self) -> None:
        router = plt.GridRouter(
            0.0,
            0.0,
            10.0,
            10.0,
            step=0.20,
            track_width=0.16,
            clearance=0.15,
            via_diam=0.55,
        )
        # Out-of-bounds center must cleanly return False.
        self.assertFalse(router.can_place_via(-1, 10, net_code=1))
        self.assertFalse(router.can_place_via(0, 0, net_code=1))

        # Place foreign copper at (5.40, 5.40), which is 0.5657 mm from (5.00, 5.00).
        gx_obs, gy_obs = router.to_grid(5.40, 5.40)
        router.owner[0][gy_obs * router.nx + gx_obs] = 2

        gx_v, gy_v = router.to_grid(5.00, 5.00)
        # Baseline 0.50 mm check passes (> 0.50 mm) for omitted, default, or smaller via_diam.
        self.assertTrue(router.can_place_via(gx_v, gy_v, net_code=1))
        self.assertTrue(router.can_place_via(gx_v, gy_v, net_code=1, via_diam=0.55))
        self.assertTrue(router.can_place_via(gx_v, gy_v, net_code=1, via_diam=0.45))
        # Power via 0.70 mm expands check radius by (0.70 - 0.55)/2 = 0.075 -> 0.575 mm > 0.5657 mm.
        self.assertFalse(router.can_place_via(gx_v, gy_v, net_code=1, via_diam=0.70))

    def test_can_place_via_expands_via_block_and_smd_block_checks(self) -> None:
        router = plt.GridRouter(
            0.0,
            0.0,
            10.0,
            10.0,
            step=0.25,
            track_width=0.25,
            clearance=0.20,
            via_diam=0.60,
        )
        # Mark an SMD via block cell 0.25 mm away from (5.00, 5.00), at (5.25, 5.00).
        gx_blk, gy_blk = router.to_grid(5.25, 5.00)
        router.smd_via_block[gy_blk * router.nx + gx_blk] = 1

        gx_v, gy_v = router.to_grid(5.00, 5.00)
        self.assertTrue(router.can_place_via(gx_v, gy_v, net_code=1))
        # Large via (1.00 mm) has extra_r=0.20 -> extra_r + 0.5*step = 0.325 mm >= 0.25 mm.
        self.assertFalse(router.can_place_via(gx_v, gy_v, net_code=1, via_diam=1.00))

    def test_mark_via_obstacle_legacy_scaled_and_computed_radius(self) -> None:
        # 1) Legacy explicit radius without via_diam
        r_legacy = plt.GridRouter(
            0.0,
            0.0,
            10.0,
            10.0,
            step=0.20,
            track_width=0.16,
            clearance=0.15,
            via_diam=0.55,
        )
        r_legacy.mark_via_obstacle(5.00, 5.00, 0.53, net_code=1)
        gx_in, gy_in = r_legacy.to_grid(5.40, 5.20)  # 0.447 mm <= 0.53
        gx_out, gy_out = r_legacy.to_grid(5.40, 5.40)  # 0.5657 mm > 0.53
        self.assertFalse(r_legacy.is_passable(0, gx_in, gy_in, net_code=2))
        self.assertTrue(r_legacy.is_passable(0, gx_out, gy_out, net_code=2))

        # 2) Explicit radius scaled by larger via_diam (does not shrink for smaller)
        r_scaled = plt.GridRouter(
            0.0,
            0.0,
            10.0,
            10.0,
            step=0.20,
            track_width=0.16,
            clearance=0.15,
            via_diam=0.55,
        )
        r_scaled.mark_via_obstacle(5.00, 5.00, 0.53, net_code=1, via_diam=0.70)
        # 0.53 + 0.075 = 0.605 mm -> blocks (5.40, 5.40) at 0.5657 mm, leaves (5.60, 5.20) at 0.632 mm
        gx_s_out, gy_s_out = r_scaled.to_grid(5.60, 5.20)
        self.assertFalse(r_scaled.is_passable(0, gx_out, gy_out, net_code=2))
        self.assertTrue(r_scaled.is_passable(0, gx_s_out, gy_s_out, net_code=2))

        r_noshrink = plt.GridRouter(
            0.0,
            0.0,
            10.0,
            10.0,
            step=0.20,
            track_width=0.16,
            clearance=0.15,
            via_diam=0.55,
        )
        r_noshrink.mark_via_obstacle(5.00, 5.00, 0.53, net_code=1, via_diam=0.45)
        self.assertFalse(r_noshrink.is_passable(0, gx_in, gy_in, net_code=2))
        self.assertTrue(r_noshrink.is_passable(0, gx_out, gy_out, net_code=2))

        # 3) radius=None computes exact via_diam/2 + clearance + track_width/2
        r_auto = plt.GridRouter(
            0.0,
            0.0,
            10.0,
            10.0,
            step=0.20,
            track_width=0.16,
            clearance=0.15,
            via_diam=0.55,
        )
        # Signal via 0.55 -> r = 0.275 + 0.15 + 0.08 = 0.505 mm
        r_auto.mark_via_obstacle(3.00, 5.00, None, net_code=1, via_diam=0.55)
        self.assertFalse(r_auto.is_passable(0, *r_auto.to_grid(3.40, 5.20), net_code=2))
        self.assertTrue(r_auto.is_passable(0, *r_auto.to_grid(3.40, 5.40), net_code=2))

        # Power via 0.70 -> r = 0.35 + 0.15 + 0.08 = 0.58 mm
        r_auto.mark_via_obstacle(7.00, 5.00, None, net_code=1, via_diam=0.70)
        self.assertFalse(r_auto.is_passable(0, *r_auto.to_grid(7.40, 5.40), net_code=2))
        self.assertTrue(r_auto.is_passable(0, *r_auto.to_grid(7.60, 5.00), net_code=2))

    def test_mark_via_block_circle_legacy_scaled_and_computed_radius(self) -> None:
        # 1) Legacy explicit radius without via_diam
        r_legacy = plt.GridRouter(
            0.0,
            0.0,
            10.0,
            10.0,
            step=0.20,
            track_width=0.16,
            clearance=0.15,
            via_diam=0.55,
        )
        r_legacy.mark_via_block_circle(5.00, 5.00, 0.68)
        self.assertFalse(
            r_legacy.can_place_via(*r_legacy.to_grid(5.60, 5.20), net_code=1)
        )
        self.assertTrue(
            r_legacy.can_place_via(*r_legacy.to_grid(5.60, 5.40), net_code=1)
        )

        # 2) Explicit radius scaled by larger via_diam
        r_scaled = plt.GridRouter(
            0.0,
            0.0,
            10.0,
            10.0,
            step=0.20,
            track_width=0.16,
            clearance=0.15,
            via_diam=0.55,
        )
        r_scaled.mark_via_block_circle(5.00, 5.00, 0.68, via_diam=0.70)
        # 0.68 + 0.075 = 0.755 mm -> blocks (5.60, 5.40) at 0.721 mm, leaves (5.80, 5.00) at 0.80 mm
        self.assertFalse(
            r_scaled.can_place_via(*r_scaled.to_grid(5.60, 5.40), net_code=1)
        )
        self.assertTrue(
            r_scaled.can_place_via(*r_scaled.to_grid(5.80, 5.00), net_code=1)
        )

        # 3) radius=None computes via_diam/2 + clearance + self.via_diam/2
        r_auto = plt.GridRouter(
            0.0,
            0.0,
            10.0,
            10.0,
            step=0.20,
            track_width=0.16,
            clearance=0.15,
            via_diam=0.55,
        )
        # Signal via 0.55 -> r = 0.275 + 0.15 + 0.275 = 0.70 mm
        r_auto.mark_via_block_circle(3.00, 5.00, via_diam=0.55)
        self.assertFalse(r_auto.can_place_via(*r_auto.to_grid(3.60, 5.20), net_code=1))
        self.assertTrue(r_auto.can_place_via(*r_auto.to_grid(3.60, 5.40), net_code=1))

        # Power via 0.70 -> r = 0.35 + 0.15 + 0.275 = 0.775 mm
        r_auto.mark_via_block_circle(7.00, 5.00, via_diam=0.70)
        self.assertFalse(r_auto.can_place_via(*r_auto.to_grid(7.60, 5.40), net_code=1))
        self.assertTrue(r_auto.can_place_via(*r_auto.to_grid(7.80, 5.00), net_code=1))


class TestRouteWidthAndViaSizing(unittest.TestCase):
    """Seam 3: route() end-to-end with optional track_width and via_diam."""

    def test_wide_trace_detours_around_narrow_corridor_and_fails_when_blocked(
        self,
    ) -> None:
        router = plt.GridRouter(
            0.0,
            0.0,
            12.0,
            14.0,
            step=0.20,
            track_width=0.16,
            clearance=0.15,
            via_diam=0.55,
        )
        # Disallow layer 1 so routing stays on F.Cu.
        router.mark_static_rect(1, 0.0, 0.0, 12.0, 14.0)
        # Wall on F.Cu along x=6.0 leaving a single-cell gap at y=6.00 (open for 0.16, too tight for 0.60)
        # and an open detour below y=10.60.
        router.mark_segment(0, 6.0, 0.0, 6.0, 5.6, 0.16, net_code=2)
        router.mark_segment(0, 6.0, 6.4, 6.0, 10.2, 0.16, net_code=2)

        s = (0, *router.to_grid(4.0, 6.0))
        t = (0, *router.to_grid(8.0, 6.0))
        gap_cell = (0, *router.to_grid(6.0, 6.0))

        narrow_path = router.route([s], {t}, net_code=1)
        self.assertIsNotNone(narrow_path)
        self.assertIn(gap_cell, narrow_path)

        wide_path = router.route([s], {t}, net_code=1, track_width=0.60)
        self.assertIsNotNone(wide_path)
        self.assertNotIn(gap_cell, wide_path)
        for l_i, gx_i, gy_i in wide_path[1:-1]:
            self.assertTrue(
                router.is_passable(l_i, gx_i, gy_i, net_code=1, track_width=0.60)
            )

        # Now close the bottom detour too -> wide route must fail while narrow still passes.
        router.mark_segment(0, 6.0, 10.2, 6.0, 14.0, 0.16, net_code=2)
        self.assertIsNotNone(router.route([s], {t}, net_code=1))
        self.assertIsNone(router.route([s], {t}, net_code=1, track_width=0.60))

    def test_wide_trace_cannot_cut_pinched_diagonal_corner(self) -> None:
        router = plt.GridRouter(
            0.0,
            0.0,
            8.0,
            8.0,
            step=0.20,
            track_width=0.16,
            clearance=0.15,
            via_diam=0.55,
        )
        # Box in a 2x2 patch at (4.0, 4.0) .. (4.2, 4.2) on layer 0 and block layer 1.
        router.mark_static_rect(1, 0.0, 0.0, 8.0, 8.0)
        cx, cy = router.to_grid(4.0, 4.0)
        # Surround the 2x2 region with static_block so the only path from (cx, cy) to (cx+1, cy+1)
        # is inside the 2x2 box; make the two off-diagonal corners (cx+1, cy) and (cx, cy+1)
        # passable for 0.16 mm but blocked for 0.60 mm by placing foreign copper 0.40 mm away.
        for gy in range(cy - 2, cy + 4):
            for gx in range(cx - 2, cx + 4):
                if (gx, gy) not in {
                    (cx, cy),
                    (cx + 1, cy),
                    (cx, cy + 1),
                    (cx + 1, cy + 1),
                }:
                    router.static_block[0][gy * router.nx + gx] = 1
        # Foreign copper just outside the box next to (cx+1, cy) and (cx, cy+1)
        router.owner[0][(cy - 1) * router.nx + (cx + 1)] = 2
        router.owner[0][cy * router.nx + (cx + 2)] = 2
        router.owner[0][(cy + 1) * router.nx + (cx - 1)] = 2
        router.owner[0][(cy + 2) * router.nx + cx] = 2

        s = (0, cx, cy)
        t = (0, cx + 1, cy + 1)
        self.assertIsNotNone(router.route([s], {t}, net_code=1))
        self.assertIsNone(router.route([s], {t}, net_code=1, track_width=0.60))

    def test_route_threads_via_diam_and_blocks_tight_via_transition(self) -> None:
        router = plt.GridRouter(
            0.0,
            0.0,
            12.0,
            12.0,
            step=0.20,
            track_width=0.16,
            clearance=0.15,
            via_diam=0.55,
        )
        # Force a layer transition in x in [4.2, 6.8]
        router.mark_static_rect(0, 7.0, 0.0, 12.0, 12.0)
        router.mark_static_rect(1, 0.0, 0.0, 4.0, 12.0)

        # Allow vias only at (5.0, 6.0) and (5.0, 3.0)
        router.via_block[:] = b"\x01" * len(router.via_block)
        tight_via = router.to_grid(5.0, 6.0)
        open_via = router.to_grid(5.0, 3.0)
        router.via_block[tight_via[1] * router.nx + tight_via[0]] = 0
        router.via_block[open_via[1] * router.nx + open_via[0]] = 0

        # Place foreign copper 0.5657 mm from (5.0, 6.0): fits 0.55 mm via, fails 0.70 mm via.
        obs_x, obs_y = router.to_grid(5.40, 6.40)
        router.owner[0][obs_y * router.nx + obs_x] = 2

        s = (0, *router.to_grid(3.0, 6.0))
        t = (1, *router.to_grid(9.0, 6.0))

        sig_path = router.route([s], {t}, net_code=1)
        self.assertIsNotNone(sig_path)
        sig_vias = [
            (sig_path[i][1], sig_path[i][2])
            for i in range(len(sig_path) - 1)
            if sig_path[i][0] != sig_path[i + 1][0]
        ]
        self.assertEqual(sig_vias, [tight_via])

        pwr_path = router.route([s], {t}, net_code=1, track_width=0.60, via_diam=0.70)
        self.assertIsNotNone(pwr_path)
        pwr_vias = [
            (pwr_path[i][1], pwr_path[i][2])
            for i in range(len(pwr_path) - 1)
            if pwr_path[i][0] != pwr_path[i + 1][0]
        ]
        self.assertEqual(pwr_vias, [open_via])
        for vgx, vgy in pwr_vias:
            self.assertTrue(router.can_place_via(vgx, vgy, net_code=1, via_diam=0.70))

    def test_route_omitting_width_and_via_matches_explicit_defaults(self) -> None:
        router = plt.GridRouter(
            0.0,
            0.0,
            12.0,
            12.0,
            step=0.20,
            track_width=0.16,
            clearance=0.15,
            via_diam=0.55,
        )
        router.mark_segment(0, 6.0, 2.0, 6.0, 8.0, 0.16, net_code=2)
        s = (0, *router.to_grid(3.0, 5.0))
        t = (1, *router.to_grid(9.0, 5.0))
        self.assertEqual(
            router.route([s], {t}, net_code=1),
            router.route(
                [s],
                {t},
                net_code=1,
                track_width=router.track_width,
                via_diam=router.via_diam,
            ),
        )


if __name__ == "__main__":
    unittest.main()
