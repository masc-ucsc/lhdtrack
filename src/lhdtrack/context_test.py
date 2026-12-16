"""lhd commands run cold: lhdtrack measures no incremental reuse or tuned state."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from lhdtrack.context import FlowContext, lhd_cold_argv


class LhdCold(unittest.TestCase):
    def test_lhd_gets_global_set_before_subcommand_and_separator(self):
        argv = ["/t/lhd", "compile", "verilog", "--workdir", "tw", "--", "-F", "f.f"]
        self.assertEqual(lhd_cold_argv(argv, "/t/lhd"),
                         ["/t/lhd", "--set", "lhd.incremental=false", "compile", "verilog",
                          "--workdir", "tw", "--", "-F", "f.f"])

    def test_explicit_incremental_setting_and_other_tools_are_untouched(self):
        own = ["/t/lhd", "synth", "--set", "lhd.incremental=true"]
        self.assertEqual(lhd_cold_argv(own, "/t/lhd"), own)
        self.assertEqual(lhd_cold_argv(["/t/verilator", "--cc"], "/t/lhd"), ["/t/verilator", "--cc"])
        self.assertEqual(lhd_cold_argv(["/t/lhd", "sim"], None), ["/t/lhd", "sim"])

    def test_flow_context_run_applies_it(self):
        with TemporaryDirectory() as directory:
            work = Path(directory)
            tc = SimpleNamespace(has=lambda n: n == "lhd", bin=lambda n: Path("/t/lhd"),
                                 env_for=lambda a: {})
            ctx = FlowContext(test=None, config=None, tech=None, tc=tc, work=work, logs=work)
            seen = []

            def fake_measure(label, argv, *a, **k):
                seen.append(argv)
                return SimpleNamespace(ok=True, label=label, ms=1, peak_rss_kb=0, rc=0)

            with patch("lhdtrack.context.measure", fake_measure), \
                 patch.object(ctx.stage, "add", lambda m: m):
                ctx.run("setup", [Path("/t/lhd"), "sim", "--setup-only"])
            self.assertEqual(seen, [["/t/lhd", "--set", "lhd.incremental=false", "sim", "--setup-only"]])
            self.assertIn("lhd.incremental=false", ctx.cmds[0])


if __name__ == "__main__":
    unittest.main()
