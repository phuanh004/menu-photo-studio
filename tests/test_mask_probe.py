import contextlib, importlib.util, io, json, shlex, shutil, sys, tempfile, unittest
from pathlib import Path
import numpy as np
from foodphoto import images

ROOT = Path(__file__).parent.parent
spec = importlib.util.spec_from_file_location("mask_probe", ROOT / "scripts/mask_probe.py")
probe = importlib.util.module_from_spec(spec); spec.loader.exec_module(probe)


def result(**kw):
    base = {"exit": 0, "killed_for_ram": False, "timed_out": False,
            "ram_limit_mb": 768, "coverage_pct": 34.0}
    return {**base, **kw}


class MaskProbe(unittest.TestCase):
    def test_decide_rembg_only_when_it_fits_with_sane_mask(self):
        self.assertEqual(probe.decide(result(), [])[0], "rembg")
        self.assertEqual(probe.decide(result(killed_for_ram=True), [])[0], "shapes")
        self.assertEqual(probe.decide(result(exit=1), [])[0], "shapes")
        self.assertEqual(probe.decide(result(coverage_pct=99.0), [])[0], "shapes")
        self.assertEqual(probe.decide(None, ["0.5,0.5,0.4,0.4"])[0], "shapes")

    def test_coverage_and_command(self):
        mask = np.zeros((10, 10), np.uint8); mask[:5] = 255
        self.assertEqual(probe.coverage(mask), 50.0)
        self.assertIn("--rembg u2netp", probe.command("rembg", "dish", "u2netp", []))
        polygon = "0.1,0.1;0.5,0.2;0.3,0.6"
        self.assertEqual(shlex.split(probe.command("shapes", "dish", "u2netp", [polygon]))[-1], polygon)
        self.assertIn(f"'{polygon}'", probe.command("shapes", "dish", "u2netp", [polygon]))

    def test_chatty_child_does_not_hang(self):
        done = probe.run_limited([sys.executable, "-c", "import sys; sys.stderr.write('x' * 300000); print('done')"], 768, 20)
        self.assertEqual((done["exit"], done["timed_out"], done["stdout"].strip()), (0, False, "done"))

    def test_run_limited_kills_over_ram_limit(self):
        ok = probe.run_limited([sys.executable, "-c", "print('hi')"], 768, 30)
        self.assertEqual((ok["exit"], ok["killed_for_ram"]), (0, False))
        hog = "import time; x = bytearray(b'x' * 140_000_000); time.sleep(5)"
        over = probe.run_limited([sys.executable, "-c", hog], 60, 30)
        self.assertTrue(over["killed_for_ram"])
        self.assertGreater(over["peak_rss_mb_sampled"], 60)

    def test_main_skip_rembg_writes_report_outside_jobs(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            photo = tmp / "dish.jpg"
            images.save(photo, np.full((300, 400, 3), (170, 120, 80), np.uint8))
            out = tmp / "probe"
            with contextlib.redirect_stdout(io.StringIO()):
                code = probe.main(["--photo", str(photo), "--out", str(out),
                                   "--skip-rembg", "--job", "synthetic"])
            self.assertEqual(code, 0)
            report = json.loads((out / "report.json").read_text())
            self.assertEqual(report["choice"], "shapes")
            self.assertNotIn(str(tmp), json.dumps(report))  # no machine paths in the report
        finally:
            shutil.rmtree(tmp)

    def test_refuses_output_inside_jobs(self):
        with self.assertRaises(SystemExit):
            probe.main(["--photo", "x.jpg", "--out", str(ROOT / "jobs/probe-test"), "--skip-rembg"])
        self.assertFalse((ROOT / "jobs/probe-test").exists())


if __name__ == "__main__":
    unittest.main()
