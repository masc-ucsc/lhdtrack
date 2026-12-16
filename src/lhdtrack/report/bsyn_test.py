"""LiveHD mapper comparison: orientation, the per-profile judge, eligibility and outliers."""
import unittest

from .bsyn import CONFIGS, PROFILES, analyze, flow, latest_run


class BsynComparisonTest(unittest.TestCase):
    def row(self, key, profile, period, area=10.0, cells=100, synth_ms=1000, lhd_ps=None):
        return {"host": "h", "tech": "asap7", "run_id": "r", "test": "dut", "config": "c",
                "flow": flow(key, profile), "status": "ok",
                "qor": {"area_um2": area, "cells": cells,
                        "lhd_sta": {"achieved_ps": lhd_ps if lhd_ps else period, "slack_ps": 1.0}},
                "sta": {"opensta_ns": period, "wns_ns": 10.0}, "time_ms": {"synth": synth_ms}}

    def rows(self, **over):
        return [over.get(f"{k}_{p}") or self.row(k, p, 100.0) for p in PROFILES for k in CONFIGS]

    def test_ratios_are_reference_over_leg(self):
        rows = self.rows(bsyn_ideal=self.row("bsyn", "ideal", 50.0, area=5.0, cells=40,
                                             synth_ms=4000))
        r = analyze(rows, "h", "asap7", "r")["pairs"][0]["profiles"]["ideal"]["ratios"]
        self.assertEqual(r["bsyn/abc"], {"freq": 2.0, "area": 2.0, "cells": 2.5, "time": 0.25})
        self.assertEqual(r["bsyn/usyn_bsyn"]["freq"], 2.0)

    def test_physical_profile_is_judged_by_livehd_sta(self):
        rows = self.rows(usyn_bsyn_phys=self.row("usyn_bsyn", "phys", 100.0, lhd_ps=80.0))
        r = analyze(rows, "h", "asap7", "r")["pairs"][0]["profiles"]["phys"]["ratios"]
        self.assertEqual(r["usyn_bsyn/usyn"]["freq"], 1.25)

    def test_failed_leg_is_excluded_not_zeroed(self):
        rows = self.rows()
        rows[2]["status"] = "failed"
        pair = analyze(rows, "h", "asap7", "r")["pairs"][0]["profiles"]["phys"]
        self.assertEqual(pair["ratios"]["usyn_bsyn/abc"], {})
        self.assertIn("freq", pair["ratios"]["usyn/abc"])

    def test_outliers_are_against_abc(self):
        rows = self.rows(bsyn_ideal=self.row("bsyn", "ideal", 130.0))
        out = analyze(rows, "h", "asap7", "r")["outliers"]["ideal"]
        self.assertEqual([t for t, _c, _f in out["bsyn/abc"]], ["dut"])
        self.assertEqual(out["usyn/abc"], [])

    def test_only_complete_runs_are_selected(self):
        rows = self.rows()
        self.assertEqual(latest_run(rows, "h", "asap7"), "r")
        self.assertIsNone(latest_run(rows[1:], "h", "asap7"))


if __name__ == "__main__":
    unittest.main()
