"""Production grid and data contracts, including published Stage 2 controls."""
import unittest

import numpy as np

from moss.geometry import Frame, distort, local_scales, undistort
from moss.rasters import Grid, bilinear, remap, sampling_map


class ContractTests(unittest.TestCase):
    def test_native_retained_source_centers(self):
        frame = Frame(4056, 3040)
        controls = [
            (-0.16510210441514805, 10208984), (-0.1622812411346827, 10237660),
            (-0.1642668817709271, 10217500), (-0.16328071985452577, 10227328),
            (-0.16374252243259427, 10222588),
        ]
        for k, expected in controls:
            count = 0
            for start in range(0, frame.height, 128):
                rows, cols = np.mgrid[start:min(start+128, frame.height), :frame.width]
                measured = frame.normalize(np.stack((cols, rows), axis=-1))
                ideal_px = frame.pixels(undistort(measured, k))
                count += np.count_nonzero(frame.contains(ideal_px))
            self.assertEqual(count, expected)

    def test_rgb_identity_offset_and_stripes(self):
        for h, w in [(7, 9), (6, 8), (7, 8)]:
            src = np.arange(h*w*3, dtype=np.uint8).reshape(h, w, 3)
            frame = Frame(w, h)
            out, valid = remap(src, frame, 0)
            np.testing.assert_array_equal(out, src)
            self.assertTrue(valid.all())
            grid = Grid(4, 3, (-1, 1), (2, 2))
            out, valid = remap(src, frame, 0, grid=grid)
            np.testing.assert_array_equal(out[:, 1:], src[1:6:2, 1:6:2])
            self.assertTrue(valid[:, 1:].all())
            self.assertFalse(valid[:, 0].any())
            self.assertFalse(out[:, 0].any())
            for k in (-1/4, 1/4):
                ref = remap(src, frame, k, grid=grid, stripe_rows=3)
                for actual, expected in zip(remap(src, frame, k, grid=grid, stripe_rows=1), ref):
                    np.testing.assert_array_equal(actual, expected)

    def test_rgb_rounding_and_boundary(self):
        image = np.array([[[0, 1, 2], [1, 2, 3]]]*2, np.uint8)
        out, mask = remap(image, Frame(2, 2), 0, grid=Grid(1, 1, (1/2, 0)))
        self.assertTrue(mask.all())
        np.testing.assert_array_equal(out[0, 0], [0, 2, 2])
        _, valid = bilinear(image[..., 0], [[-1, 0], [1, 1]], [True, True])
        np.testing.assert_array_equal(valid, [False, True])

    def test_invalid_inputs(self):
        for fn in (undistort, distort):
            for bad in ([np.inf, 0], [np.nan, 0], [1], np.zeros((2, 3))):
                with self.assertRaises(ValueError):
                    fn(bad, 0)
        frame = Frame(4, 3, (0, 0))
        with self.assertRaises(ValueError):
            undistort(frame.normalize([3, 2]), 0)
        for bad in (np.zeros((3, 4, 4)), np.zeros((3, 4, 3)), np.zeros((3, 4), complex)):
            with self.assertRaises(ValueError):
                remap(bad, frame, 0)

    def test_scalar_float32_range(self):
        frame = Frame(2, 2)
        limit = float(np.finfo(np.float32).max)
        for value in (1e40, -1e40, np.nextafter(limit, np.inf), np.nextafter(-limit, -np.inf)):
            with self.subTest(value=value), self.assertRaises(ValueError):
                remap(np.full((2, 2), value), frame, 0)
        image = np.array([[limit, -limit], [np.nan, np.inf]])
        out, valid = remap(image, frame, 0)
        np.testing.assert_array_equal(valid, [[True, True], [False, False]])
        np.testing.assert_array_equal(out[valid], [limit, -limit])
        self.assertTrue(np.isnan(out[~valid]).all())

    def test_complex_frame_center(self):
        for center in (np.array([1+2j, 1]), (1+0j, 1)):
            with self.subTest(center=center), self.assertRaises(ValueError):
                Frame(4, 3, center)

    def test_sampling_map_integer_rows(self):
        frame, grid = Frame(4, 3), Grid(4, 3)
        for start, stop in ((0.5, 2), (0, 1.5), (0.0, 2), (0, True), (False, 2)):
            with self.subTest(start=start, stop=stop), self.assertRaises(ValueError):
                sampling_map(frame, grid, 0, start, stop)
        points, valid = sampling_map(frame, grid, 0, np.int64(1), np.int32(3))
        np.testing.assert_array_equal(points[:, 0], [[0, 1], [0, 2]])
        self.assertTrue(valid.all())

    def test_local_stretches(self):
        for k in (-1/4, 0, 1/4):
            tangential, radial = local_scales([[0, 0], [0, 1]], k)
            np.testing.assert_array_equal(tangential, [1, 1/(1+k)])
            np.testing.assert_array_equal(radial, [1, (1-k)/(1+k)**2])
