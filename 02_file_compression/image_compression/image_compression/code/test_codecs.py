#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Small deterministic correctness checks, independent of benchmark timing."""

import io
import unittest

import numpy as np
from PIL import Image

from run_experiment import (
    IMAGE_METHODS, GENERIC_METHODS, encode_image, decode_image,
    encode_generic, decode_generic,
)
from quality import ssim_rgb


class CodecTests(unittest.TestCase):
    def test_generic_round_trips(self):
        random = np.random.default_rng(2026)
        payloads = [b"", b"a", b"abc", random.bytes(137), bytes(range(256))*17]
        for method in GENERIC_METHODS:
            for raw in payloads:
                with self.subTest(method=method, length=len(raw)):
                    self.assertEqual(decode_generic(method, encode_generic(method, raw)), raw)

    def test_image_round_trips(self):
        pixels = np.random.default_rng(2026).integers(0, 256, (32, 32, 3), dtype=np.uint8)
        rgb = Image.fromarray(pixels)
        buffer = io.BytesIO()
        rgb.save(buffer, format="PNG")
        for method in IMAGE_METHODS:
            with self.subTest(method=method):
                restored = np.asarray(decode_image(method, encode_image(method, buffer.getvalue(), rgb)))
                self.assertEqual(restored.shape, pixels.shape)
                if method in {"png_opt", "gzip_png", "webp_lossless"}:
                    np.testing.assert_array_equal(restored, pixels)

    def test_ssim_identity(self):
        pixels = np.random.default_rng(2026).uniform(0, 255, (32, 32, 3))
        self.assertAlmostEqual(ssim_rgb(pixels, pixels), 1.0, places=12)

    def test_ssim_shape_mismatch(self):
        with self.assertRaises(ValueError):
            ssim_rgb(np.zeros((8, 8, 3)), np.zeros((7, 8, 3)))


if __name__ == "__main__":
    unittest.main()
