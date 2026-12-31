import contextlib, importlib.util, io, json, shutil, tempfile, unittest
from pathlib import Path
import numpy as np
from foodphoto import gates, images

ROOT = Path(__file__).parent.parent
spec = importlib.util.spec_from_file_location("job_snapshot", ROOT / "scripts/job_snapshot.py")
snap_mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(snap_mod)


class JobSnapshot(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.job = self.tmp / "synthetic"
        (self.job / "qa").mkdir(parents=True)
        images.Image.fromarray(np.full((400, 300, 3), (180, 120, 80), np.uint8)).save(self.job / "photo", format="JPEG")
        images.Image.fromarray(np.full((200, 300, 3), (60, 30, 20), np.uint8)).save(self.job / "reference", format="JPEG")
        images.save(self.job / "mask.png", np.full((400, 300), 255, np.uint8))
        images.save(self.job / "qa/0-style.jpg", np.full((200, 300, 3), (90, 90, 90), np.uint8))
        (self.job / "look.json").write_text((ROOT / "looks/mahogany-daylight.json").read_text())
        (self.job / "prompt.md").write_text("synthetic prompt\n")
        (self.job / "generated.json").write_text(json.dumps({"inliers": 1000}))
        gates.approve(self.job, "style", "a private human quote")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_snapshot_has_states_sizes_and_numbers(self):
        snap = snap_mod.snapshot(self.job, root=self.tmp)
        self.assertEqual(snap["gates"]["style"], "approved")
        self.assertEqual(snap["gates"]["mask"], "waiting")
        photo = next(f for f in snap["files"] if f["name"] == "photo")
        self.assertEqual(photo["size"], [300, 400])
        self.assertEqual(snap["numbers"]["generated.json"]["inliers"], 1000)
        self.assertIsNone(snap["git"])

    def test_no_quotes_or_machine_paths_leak(self):
        text = json.dumps(snap_mod.snapshot(self.job, root=self.tmp)) + snap_mod.markdown(
            snap_mod.snapshot(self.job, root=self.tmp))
        self.assertNotIn("a private human quote", text)
        self.assertNotIn(str(self.tmp), text)

    def test_markdown_is_a_run_note_skeleton(self):
        md = snap_mod.markdown(snap_mod.snapshot(self.job, root=self.tmp))
        for heading in ("## Environment", "## Gates", "## Look settings", "## Files", "## Lessons"):
            self.assertIn(heading, md)

    def test_main_writes_outside_job_and_refuses_inside(self):
        out = self.tmp / "note.md"
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(snap_mod.main([str(self.job), "--format", "md", "--out", str(out)]), 0)
        self.assertIn("Run note: synthetic", out.read_text())
        with self.assertRaises(SystemExit):
            snap_mod.main([str(self.job), "--out", str(self.job / "note.md")])


if __name__ == "__main__":
    unittest.main()
