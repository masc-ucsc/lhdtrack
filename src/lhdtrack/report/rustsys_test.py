"""Four-way ASAP7 comparison: orientation, eligibility and outlier classification."""
import unittest

from .rustsys import FLOWS, analyze, verdict


class RustsysComparisonTest(unittest.TestCase):
    def row(self, key, period, area=10.0, cells=100, synth_ms=1000, wns=10.0, **extra):
        return {"host": "h", "tech": "asap7", "run_id": "r", "test": "dut", "config": "c",
                "flow": FLOWS[key][0], "status": "ok",
                "qor": {"area_um2": area, "cells": cells},
                "sta": {"opensta_ns": period, "wns_ns": wns}, "time_ms": {"synth": synth_ms},
                **extra}

    def rows(self, **periods):
        defaults = {"yosys": 100.0, "abc": 100.0, "usyn": 100.0, "rustsys": 100.0}
        return [self.row(k, v) for k, v in {**defaults, **periods}.items()]

    def test_ratios_are_reference_over_livehd(self):
        rows = self.rows(abc=50.0, yosys=100.0)
        rows[1] = self.row("abc", 50.0, area=5.0, cells=40, synth_ms=4000)
        r = analyze(rows, "h", "r")["pairs"][0]["ratios"]["abc/yosys"]
        self.assertEqual(r["freq"], 2.0)
        self.assertEqual(r["area"], 2.0)
        self.assertEqual(r["cells"], 2.5)
        self.assertEqual(r["time"], 0.25)

    def test_failed_or_missing_flow_is_excluded_not_zeroed(self):
        rows = self.rows()
        rows[3]["status"] = "failed"
        pair = analyze(rows, "h", "r")["pairs"][0]
        self.assertEqual(pair["ratios"]["abc/rustsys"], {})
        self.assertIn("freq", pair["ratios"]["abc/yosys"])

    def test_only_the_requested_run_is_read(self):
        other = [{**r, "run_id": "old"} for r in self.rows(abc=1.0)]
        self.assertEqual(analyze(other, "h", "r")["slots"], 0)

    def test_outlier_threshold_and_verdict(self):
        report = analyze(self.rows(abc=130.0, usyn=70.0), "h", "r")
        self.assertEqual([t for t, _c, _f in report["outliers"]["abc/yosys"]], ["dut"])
        self.assertEqual(report["outliers"]["usyn/yosys"], [])
        pair = report["pairs"][0]
        self.assertEqual(verdict(pair, "abc", "yosys"), "meets SDC, area gain under 5%")
        pair["m"]["abc"]["wns"] = -1.0
        self.assertEqual(verdict(pair, "abc", "yosys"), "misses SDC")
        pair["m"]["abc"]["wns"] = 1.0
        pair["ratios"]["abc/yosys"]["area"] = 1.3
        self.assertEqual(verdict(pair, "abc", "yosys"), "meets SDC, smaller area")


if __name__ == "__main__":
    unittest.main()
