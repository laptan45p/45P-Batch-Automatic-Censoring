import tempfile
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import numpy as np
from PIL import Image
import app
import engine


class ScanTests(unittest.TestCase):
    def detect(self, predictions, **kwargs):
        session = Mock()
        session.get_inputs.return_value = [SimpleNamespace(name="images")]
        session.run.side_effect = [[np.array(rows, dtype=np.float32).reshape(1, -1, 7)]
                                   for rows in predictions]
        with patch.object(engine, "get_session", return_value=session):
            result = engine.detect_and_censor(
                Image.new("RGB", (180, 180)), "illust", ["male", "female"],
                .28, 1.2, 12, "pixel", "rect", False, **kwargs)
        self.assertEqual(session.run.call_count, len(predictions))
        return result

    def test_tile_only_mirrored_hit_and_duplicate(self):
        views = [[] for _ in range(10)]
        views[8] = [[480, 320, 64, 64, 0, .6, 0]]
        views[9] = [[160, 320, 64, 64, 0, .8, 0]]
        _, _, hits = self.detect(views, grid=2, mirror=True)
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0].box, engine.Box(150, 125, 10, 10))
        self.assertAlmostEqual(hits[0].score, .8)

    def test_per_part_limits_and_unselected_review(self):
        pending = []
        rows = [[320, 320, 64, 64, 0, .21, 0],
                [320, 320, 64, 64, 0, 0, .35],
                [100, 100, 64, 64, .17, 0, 0]]
        _, _, hits = self.detect([rows], part_thresholds={"male": .2, "female": .4}, review=pending)
        self.assertEqual([d.part for d in hits], ["male"])
        self.assertEqual([d.part for d in pending], ["female"])

    def test_full_and_nine_tiles_cover_edges(self):
        regions = list(engine.scan_regions(511, 247, 3))
        self.assertEqual(len(regions), 10)
        coverage = np.zeros((247, 511))
        for x, y, right, bottom in regions[1:]:
            coverage[y:bottom, x:right] += 1
        self.assertGreaterEqual(coverage.min(), 1)
        self.assertGreater(coverage.max(), 1)
        self.detect([[]] * 20, grid=3, mirror=True)

    def test_review_selects_correct_image_without_exporting_marks(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            files = [str(root / f"{n}.png") for n in range(2)]
            for path in files:
                Image.new("RGB", (80, 80), "white").save(path)

            def fake(image, **kw):
                self.assertEqual((kw["grid"], kw["mirror"]), (3, True))
                if fake.called:
                    kw["review"].append(engine.Detection("male", "penis", .2, engine.Box(5, 5, 30, 30)))
                fake.called = True
                return image.copy(), [], []
            fake.called = False
            with patch.object(app, "OUT_DIR", root), patch.object(app, "warmup"), patch.object(
                    app, "detect_and_censor", side_effect=fake):
                batch = app.process(files, None, "", "", False, False, "イラスト", ["男性器"],
                                    .28, 1.4, 18, "ピクセル", "矩形", False,
                                    scan_mode="最高精度", progress=lambda *a, **kw: None)[-1]
            evt = SimpleNamespace(index=0, selected=True)
            self.assertEqual(app.select_review(batch, evt)[1]["selected"], 1)
            with Image.open(batch["reviews"][0][1]) as preview:
                self.assertNotEqual(preview.getpixel((5, 5)), (255, 255, 255))
            with zipfile.ZipFile(batch["zip"]) as archive:
                self.assertEqual(archive.read("1_mosaic.png"), Path(files[1]).read_bytes())
