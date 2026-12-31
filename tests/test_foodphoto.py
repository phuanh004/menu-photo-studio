import contextlib, io, json, shutil, tempfile, unittest
from pathlib import Path
import cv2, numpy as np
from foodphoto import color, gates, generated, images, masks, qa, refine, report, render as R, tools, versions

LOOK = json.loads((Path(__file__).parent.parent / "looks/mahogany-table.json").read_text())

def dish(seed=0, size=700):
    r = np.random.default_rng(seed); im = np.full((size, size, 3), (120, 90, 60), np.uint8); m = np.zeros((size, size), np.uint8)
    cv2.circle(m, (size // 2,) * 2, int(size * .4), 255, -1); im[m > 0] = (200, 190, 170)
    for _ in range(260):
        c = tuple(int(v) for v in r.integers(size * .15, size * .85, 2)); cv2.circle(im, c, int(r.integers(4, 22)), tuple(int(v) for v in r.integers(30, 235, 3)), -1)
    return im, m

class Color(unittest.TestCase):
    def test_cube_file_round_trip(self):
        c = color.cubes(LOOK, R.STAGES)[0]; p = Path(tempfile.mkdtemp()) / "x.cube"
        color.write_cube(p, c, "x"); self.assertLess(np.abs(color.read_cube(p) - c).max(), 1e-5)
    def test_no_stages_changes_nothing(self):
        im, m = dish(); self.assertLessEqual(np.abs(R.render(im, m, LOOK, []).astype(int) - im).max(), 1)
    def test_background_goes_dark_and_food_does_not(self):
        im, m = dish(); r = qa.report(im, R.render(im, m, LOOK), m)
        self.assertLess(r["background_after"]["L"], 20); self.assertLess(abs(r["food_after"]["L"] - r["food_before"]["L"]), 10)
    def test_strips_match_one_piece(self):
        im, m = dish(); b = R.render(im, m, LOOK); old = R.STRIP
        try: R.STRIP = 200; a = R.render(im, m, LOOK)
        finally: R.STRIP = old
        self.assertLessEqual(np.abs(a.astype(int) - b).max(), 1)

class Sheets(unittest.TestCase):
    def test_crops_stay_on_food(self):
        im, m = dish(size=1600); im[m == 0] = (255, 0, 255)
        out = qa.crops(im, im, m, 300); pink = (out[40:] == (255, 0, 255)).all(-1).mean()
        self.assertLess(pink, .25)

class Frame(unittest.TestCase):
    def test_words(self):
        for size, want in (((1536, 2048), "portrait 3:4"), ((5982, 5982), "square 1:1"), ((6000, 4000), "landscape 3:2"), ((1080, 1920), "portrait 9:16")):
            self.assertEqual(images.frame(*size), want)

class CutThrough(unittest.TestCase):
    def test_sliced_mask_scores_worse(self):
        im, m = dish(); im[m > 0] = (200, 190, 170); half = m.copy(); half[:, 400:] = 0
        self.assertLess(qa.cut_through(im, m), qa.CUT_LIMIT); self.assertGreater(qa.cut_through(im, half), 20)

class Generated(unittest.TestCase):
    def moved(self, im): return cv2.warpAffine(im, np.float32([[.9, 0, 40], [0, .9, 10]]), (700, 700))
    def test_same_dish_passes_and_aligns(self):
        im, m = dish(); M, i = generated.align(im, m, self.moved(im)); self.assertAlmostEqual(i["scale"], .9, 2)
        self.assertLess(generated.drift(im, m, self.moved(im), M)[0]["changed_cells_pct"], 5)
    def test_changed_corner_is_flagged(self):
        im, m = dish(); other = im.copy(); other[250:450, 250:450] = dish(5)[0][250:450, 250:450]
        M, _ = generated.align(im, m, self.moved(other)); self.assertGreater(generated.drift(im, m, self.moved(other), M)[0]["changed_cells_pct"], 5)
    def test_other_dish_is_caught(self):
        im, m = dish(); other = dish(9)[0]; M, _ = generated.align(im, m, other)
        self.assertTrue(M is None or generated.drift(im, m, other, M)[0]["changed_cells_pct"] > 40)

    def test_copied_reference_and_clutter_are_caught(self):
        im, m = dish(); ref = dish(5)[0]; clean = im.copy(); clean[m == 0] = (30, 12, 8); full = clean.copy()
        full[:230, :230] = cv2.resize(ref, (230, 230), interpolation=cv2.INTER_AREA); full[m > 0] = clean[m > 0]
        fit, _ = generated.align(im, m, clean)
        self.assertLess(generated.extras(ref, m, clean, fit)["clutter_pct"], 5); self.assertGreater(generated.extras(ref, m, full, fit)["clutter_pct"], 5)

class Refine(unittest.TestCase):
    def test_leftover_goes_and_food_stays(self):
        im, m = dish(); scene = im.copy(); scene[m == 0] = (30, 12, 8)
        photo = im.copy(); photo[m == 0] = (240, 190, 40); bad = m.copy(); bad[560:640, 300:400] = 255
        fit, _ = generated.align(photo, m, scene); out, plain, _ = generated.composite(photo, bad, scene, fit, refine=True)
        self.assertGreater(plain[634:639, 340:360].mean(), 90); self.assertLess(out[634:639, 340:360].mean(), 40)
        self.assertLess(np.abs(out[250:450, 250:450].astype(int) - im[250:450, 250:450]).mean(), 3)
    def test_matte_removes_old_background_color(self):
        im, m = dish(); im[m > 0] = (90, 150, 60); im[m == 0] = (240, 190, 40); soft = cv2.GaussianBlur(im, (0, 0), 2)
        alpha, clean = refine.matte(soft, m); edge = (alpha > 40) & (alpha < 215)
        self.assertLess(clean[edge][:, 0].mean(), soft[edge][:, 0].mean() - 5)
        self.assertLess(np.abs(clean[alpha < 3].astype(int) - soft[alpha < 3]).max(), 4)  # no halo outside the food
    def test_remove_follows_the_dish_edge(self):
        im, m = dish(); box = ".3,.888;.7,.888;.7,1;.3,1"
        got = masks.build(im, [".5,.5,.41,.41"], remove=[box]); self.assertGreater((got > 127)[622:627, 340:360].mean(), .8)

class Versions(unittest.TestCase):
    def test_generated_food_moves_to_real_color(self):
        im, m = dish(); gen = im.copy(); gen[m == 0] = (30, 12, 8); gen[m > 0] = (gen[m > 0] * [1, .85, .6]).astype(np.uint8)
        fit, _ = generated.align(im, m, gen); out = versions.match_food(gen, im, m, fit); off = lambda a: np.abs(a[m > 0].astype(int) - im[m > 0]).mean()
        self.assertLess(off(out), off(gen) * .75); self.assertLess(np.abs(out[:60, :60].astype(int) - gen[:60, :60]).max(), 3)

class Tools(unittest.TestCase):
    none = dict(photoshop=None, photoshop_works=None, photoshop_scriptable=False, rembg=False, free_ram_mb=None, codex=False, ffmpeg=False)
    def path(self, agent=None, **kw):
        d = tools.decide({**self.none, **kw}, agent); return d["mask"][0], d["scene"][0]
    def test_paths(self):
        mac = dict(photoshop="Adobe Photoshop 2026", photoshop_scriptable=True, codex=True)
        self.assertEqual(self.path(**mac), ("photoshop", "codex")); self.assertEqual(self.path(**mac, photoshop_works=False, rembg=True), ("rembg", "codex"))
        self.assertEqual(self.path("muse", rembg=True, free_ram_mb=680), ("rembg", "muse")); self.assertEqual(self.path("muse", rembg=True, free_ram_mb=300), ("shapes", "muse"))
        self.assertEqual(self.path(), ("shapes", "none")); self.assertEqual(self.path("codex"), ("shapes", "none"))

class Report(unittest.TestCase):
    good = {"step": "mask", "did": "Cut out the food.", "looked_at": [{"where": w, "see": "clean"} for w in "abcd"], "recommend": "approve", "question": "All kept?"}
    def test_words_not_json(self):
        text = report.render({**self.good, "problems": [{"where": "top", "problem": "fringe", "fix": "refine"}]})
        self.assertIn("| fringe | top | refine |", text); self.assertNotIn("{", text)
    def test_blank_template_is_refused(self):
        with self.assertRaises(SystemExit): report.render(json.loads((report.TEMPLATES / "step-report.json").read_text()))
        with self.assertRaises(SystemExit): report.render({**self.good, "looked_at": self.good["looked_at"][:2]})
    def test_every_gate_has_a_step(self): self.assertEqual([s["gate"] for s in report.STEPS if s["gate"]], gates.ORDER)

class Gates(unittest.TestCase):
    def setUp(self):
        self.j = Path(tempfile.mkdtemp())
        for n in ("photo", "reference", "mask.png"): (self.j / n).write_bytes(n.encode())
        (self.j / "look.json").write_text(json.dumps(LOOK))
    def tearDown(self): shutil.rmtree(self.j)
    def test_order_and_quote(self):
        with self.assertRaises(SystemExit), contextlib.redirect_stdout(io.StringIO()): gates.approve(self.j, "mask", "ok")
        with self.assertRaises(SystemExit): gates.approve(self.j, "style", " ")
        gates.approve(self.j, "style", "ok"); gates.approve(self.j, "mask", "ok"); gates.require(self.j, "mask")
    def test_change_reopens_later_gates_only(self):
        for g in ("style", "mask", "tone", "color"): gates.approve(self.j, g, "ok")
        k = json.loads(json.dumps(LOOK)); k["color"]["white_b"] = 9; (self.j / "look.json").write_text(json.dumps(k))
        self.assertEqual(gates.state(self.j, "tone"), "approved"); self.assertEqual(gates.state(self.j, "color"), "changed since approval")

class Permission(Gates):
    test_order_and_quote = test_change_reopens_later_gates_only = None
    def test_final_is_never_permitted(self):
        with self.assertRaises(SystemExit): gates.permit(self.j, ["style", "final"], "go")
    def test_covers_good_results_and_returns_bad_ones(self):
        m = np.zeros((100, 100), np.uint8); gates.permit(self.j, ["style", "mask", "generated"], "work alone"); (self.j / "mask.json").write_text('{"cut_through_pct": 1}')
        cv2.imwrite(str(self.j / "mask.png"), m); self.assertEqual(gates.state(self.j, "mask"), "waiting")
        m[30:70, 30:70] = 255; cv2.imwrite(str(self.j / "mask.png"), m); self.assertEqual(gates.state(self.j, "mask"), "approved in advance")
        (self.j / "mask.json").write_text('{"cut_through_pct": 12}'); self.assertEqual(gates.state(self.j, "mask"), "waiting")
        for verdict, want in (("extra food or objects in the scene: generate again", "waiting"), ("same dish", "approved in advance")):
            (self.j / "generated.json").write_text(json.dumps({"verdict": verdict})); self.assertEqual(gates.state(self.j, "generated"), want)

if __name__ == "__main__": unittest.main()
