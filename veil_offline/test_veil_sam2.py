import unittest
from unittest.mock import patch
import numpy as np
from PIL import Image, ImageDraw
from contour import ContourSegmenter
from engine import Box
from veil_sam2 import paths


class Sam2Test(unittest.TestCase):
    def setUp(self):
        self.image = Image.new("RGB", (256, 256), "white")
        ImageDraw.Draw(self.image).ellipse((48, 48, 208, 208), fill="red")
        self.box = Box(48, 48, 160, 160)

    def test_config(self):
        self.assertEqual(paths("Base+")[0].name, "sam2.1_hiera_base_plus.pt")
        self.assertTrue(paths("Base+")[1].endswith("_b+.yaml"))
        with self.assertRaises(ValueError):
            paths("../other")

    @patch("veil_sam2.predictor")
    def test_mask(self, factory):
        predictor = factory.return_value
        segmenter = ContourSegmenter(self.image, "sam2", "Large", "cuda")
        factory.assert_called_once_with("Large", "cuda")
        masks = np.zeros((2, 256, 256), dtype=bool)
        masks[1, 60:191, 60:191] = True
        for score in [0.4, float("nan"), 0.95]:
            predictor.predict.return_value = masks, [0.99, score], None
            mask, status = segmenter.mask(self.box, self.box, 3)
            if score == 0.95:
                self.assertEqual(mask.getpixel((58, 120)), 255)
                self.assertEqual(status, "輪郭（SAM 2.1）")
            else:
                self.assertIsNone(mask)
        predictor.set_image.assert_called_once()
        np.testing.assert_array_equal(predictor.predict.call_args.kwargs["box"], [48, 48, 208, 208])

    def test_real_models(self):
        import os
        if not os.environ.get("VEIL_TEST_SIZE"):
            self.skipTest("Set VEIL_TEST_SIZE to a locally installed model name")
        seg = ContourSegmenter(self.image, "sam2", os.environ["VEIL_TEST_SIZE"])
        mask, status = seg.mask(self.box, self.box, 0)
        self.assertIsNotNone(mask, status)
        self.assertEqual(mask.getpixel((128, 128)), 255)
        self.assertEqual(mask.getpixel((50, 50)), 0)
