import contextlib, importlib.util, io, json, shutil, tempfile, unittest
from pathlib import Path
import numpy as np
from foodphoto import gates, images

ROOT = Path(__file__).parent.parent
spec = importlib.util.spec_from_file_location("muse_scene", ROOT / "scripts/muse_scene.py")
scene = importlib.util.module_from_spec(spec); spec.loader.exec_module(scene)
LOOK = (ROOT / "looks/mahogany-daylight.json").read_text()


def synthetic_job():
    job = Path(tempfile.mkdtemp())
    # Job photo/reference files have no extension, so save with an explicit format.
    images.Image.fromarray(np.full((2048, 1536, 3), (180, 120, 80), np.uint8)).save(job / "photo", format="JPEG")
    images.Image.fromarray(np.full((600, 900, 3), (60, 30, 20), np.uint8)).save(job / "reference", format="JPEG")
    images.save(job / "mask.png", np.full((2048, 1536), 255, np.uint8))
    (job / "look.json").write_text(LOOK)
    (job / "prompt.md").write_text("synthetic prompt\n")
    return job


class MuseScene(unittest.TestCase):
    def setUp(self):
        self.job = synthetic_job()

    def tearDown(self):
        shutil.rmtree(self.job)

    def approve_generate(self):
        for gate in ("style", "mask", "generate"):
            gates.approve(self.job, gate, "ok")

    def test_plan_size_keeps_frame_and_fits_tool(self):
        self.assertEqual(scene.plan_size(1536, 2048), [1536, 2048])
        w, h = scene.plan_size(4000, 3000)
        self.assertLessEqual(w * h, scene.MAX_PIXELS)
        self.assertAlmostEqual(w / h, 4 / 3, places=2)
        self.assertIsNone(scene.plan_size(5000, 500))

    def test_refuses_until_generate_gate_approved(self):
        with self.assertRaises(SystemExit) as caught, contextlib.redirect_stdout(io.StringIO()):
            scene.plan(self.job)
        self.assertEqual(caught.exception.code, 3)

    def test_plan_attaches_only_the_photo(self):
        self.approve_generate()
        plan = scene.plan(self.job)
        self.assertEqual(plan["attach_only"], "photo")
        self.assertEqual(plan["exact_output_size"], [1536, 2048])

    def test_check_passes_same_frame_webp(self):
        self.approve_generate()
        out = self.job / "generated.webp"
        images.Image.fromarray(np.full((2048, 1536, 3), (90, 50, 30), np.uint8)).save(out)
        report = scene.check(self.job, out)
        self.assertEqual(report["verdict"], "pass")
        self.assertEqual(report["image"]["format"], "WEBP")

    def test_check_fails_wrong_frame_and_fake_bytes(self):
        self.approve_generate()
        wrong = self.job / "wrong.png"
        images.save(wrong, np.full((1760, 1408, 3), (90, 50, 30), np.uint8))  # 4:5, photo is 3:4
        report = scene.check(self.job, wrong)
        self.assertEqual(report["checks"]["frame shape within 1% of photo"], "FAIL")
        fake = self.job / "fake.webp"; fake.write_text("not an image")
        report = scene.check(self.job, fake)
        self.assertEqual(report["checks"]["real image that decodes"], "FAIL")
        self.assertFalse(report["image"]["decodes"])


if __name__ == "__main__":
    unittest.main()
