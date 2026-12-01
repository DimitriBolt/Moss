import unittest

import numpy as np

from src.estimation import estimate, tls_variance
from src.geometry import Frame, distort, eigenvalue_bounds, jacobian, radial_derivative, undistort
from src.metrics import diagnostics
from src.rasters import bilinear, remap
from src.synthetic import HELD, NATIVE, TRAIN, generate, landmarks, numerical_forward


class GeometryTests(unittest.TestCase):
    def test_frame_and_identity(self):
        frame = NATIVE
        pixels = np.array([[0, 0], [4055, 3039], [340, 97], frame.origin])
        np.testing.assert_array_equal(frame.origin, [4055/2, 3039/2])
        x = frame.normalize(pixels)
        np.testing.assert_allclose(np.linalg.norm(x[:2], axis=1), 1)
        np.testing.assert_allclose(frame.pixels(x), pixels, atol=1e-12)
        np.testing.assert_array_equal(distort(x, 0), x)
        np.testing.assert_array_equal(undistort(x, 0), x)

    def test_both_compositions_against_scalar_root(self):
        theta = np.arange(12)*np.pi/6
        d = np.linspace(0, 1, 17)[:, None, None] * np.stack(
            (np.cos(theta), np.sin(theta)), axis=-1)
        for k in (-1/4, -1/10, 0, 1/10, 1/4):
            with self.subTest(k=k):
                u = undistort(d, k)
                # Use the full disk for the compositions and an interior disk for Brent.
                np.testing.assert_allclose(distort(u, k), d, rtol=0, atol=1e-10)
                np.testing.assert_allclose(undistort(distort(u, k), k), u, rtol=0, atol=1e-10)
                np.testing.assert_allclose(numerical_forward(u[:-1], k), d[:-1],
                                           rtol=0, atol=1e-12)
                np.testing.assert_allclose(d[..., 0]*u[..., 1] - d[..., 1]*u[..., 0],
                                           0, rtol=0, atol=1e-15)
                np.testing.assert_array_equal(distort([0, 0], k), [0, 0])

    def test_derivatives_and_monotonicity(self):
        points = np.array([[1/3, 1/5], [-1/5, -1/7], [0, 0]])
        delta = 1e-6
        for k in (-1/4, 0, 1/4):
            with self.subTest(k=k):
                diffs = [(undistort(points + d, k) - undistort(points - d, k))/(2*delta)
                         for d in delta*np.eye(2)]
                np.testing.assert_allclose(jacobian(points, k), np.stack(diffs, axis=-1),
                                           rtol=1e-9, atol=1e-10)
                r = np.linspace(0, 1, 1001)
                u = lambda t: t/(1+k*t*t)
                np.testing.assert_allclose(radial_derivative(r, k), (u(r+delta)-u(r-delta))/(2*delta),
                                           rtol=1e-9, atol=1e-10)
                self.assertTrue(np.all(np.diff(u(r)) > 0))
                bounds = eigenvalue_bounds(k)
                self.assertGreaterEqual(bounds["radial_min"], 12/25)
                self.assertLessEqual(bounds["radial_max"], 20/9)
                self.assertGreaterEqual(bounds["tangent_min"], 4/5)
                self.assertLessEqual(bounds["tangent_max"], 4/3)

    def test_signs_and_outside_domain(self):
        p = np.array([3/5, 0])
        self.assertLess(distort(p, -1/10)[0], p[0])
        self.assertGreater(distort(p, 1/10)[0], p[0])
        for fn, point, k in ((distort, [1, 0], 1/4), (distort, [1.5, 0], -1/4),
                             (undistort, [1.1, 0], 0), (undistort, [0, np.nan], 0),
                             (undistort, [0, 0], 1/3), (distort, [0, 0], np.nan)):
            with self.subTest(fn=fn, k=k), self.assertRaises(ValueError):
                fn(point, k)

    def test_distorted_circle_constraint(self):
        for k in (-1/5, 1/5):
            u = np.column_stack((np.linspace(-1/2, 1/2, 37), np.full(37, 1/3)))
            d = numerical_forward(u, k)
            np.testing.assert_allclose(d[:, 1], (1+k*np.sum(d*d, axis=1))/3,
                                       rtol=0, atol=1e-13)


class EstimationTests(unittest.TestCase):
    def test_tls_with_unequal_group_sizes(self):
        rng = np.random.default_rng(77)
        for n in (3, 13, 100):
            for p in (rng.normal(size=(n, 2)), np.c_[np.ones(n), np.arange(n)]):
                singular = np.linalg.svd(p-p.mean(axis=0), compute_uv=False)
                np.testing.assert_allclose(tls_variance(p), singular[-1]**2/n, atol=1e-14)

    def test_identifiable_controls_and_held_out(self):
        truth = landmarks()
        for k in (-1/5, -1/10, -1/20, 0, 1/20, 1/10, 1/5):
            with self.subTest(k=k):
                data = generate(truth, k)
                fit, shape = estimate({name: data[name] for name in TRAIN}, NATIVE, compare_shape=True)
                self.assertTrue(fit.success)
                self.assertFalse(fit.boundary)
                self.assertLessEqual(abs(fit.k - k), 1e-6)
                self.assertLessEqual(abs(shape.k - k), 1e-6)
                results, _ = diagnostics(data, truth, TRAIN, HELD, NATIVE, fit, (NATIVE, k))
                self.assertLessEqual(results["training_estimated_coord_rmse_px"], 1/100)
                self.assertLessEqual(results["held_out_estimated_coord_rmse_px"], 1/100)

    def test_center_line_is_not_identifiable(self):
        truth = landmarks()
        data = generate({"radial": truth["radial"]}, -1/10)
        fit, _ = estimate(data, NATIVE)
        self.assertTrue(fit.flat)
        self.assertFalse(fit.success)
        self.assertTrue(np.isnan(fit.k))

    def test_boundary_checked_and_repeated_points_rejected(self):
        truth = landmarks()
        data = generate({name: truth[name] for name in TRAIN}, -1/10)
        fit, _ = estimate(data, NATIVE, (-1/20, 1/4))
        self.assertTrue(fit.boundary)
        self.assertEqual(fit.k, -1/20)
        with self.assertRaises(ValueError):
            estimate({"duplicate": np.tile(NATIVE.origin, (3, 1))}, NATIVE)

    def test_minimum_inside_the_first_or_last_grid_cell(self):
        truth = {name: xy for name, xy in landmarks().items() if name in TRAIN}
        for k in (-1/4 + 1/10000, 1/4 - 1/10000):
            with self.subTest(k=k):
                fit, _ = estimate(generate(truth, k), NATIVE)
                self.assertFalse(fit.boundary)
                self.assertLessEqual(abs(fit.k - k), 1e-6)


class RasterTests(unittest.TestCase):
    def test_known_bilinear_weights_and_missing_values(self):
        image = np.array([[0., 2.], [4., 8.]])
        samples = np.array([[1/4, 1/2], [0, 0], [1, 1], [1/3, 1/3]])
        vals, mask = bilinear(image, samples, np.array([True, True, True, False]))
        np.testing.assert_allclose(vals[:3], [11/4, 0, 8])
        self.assertTrue(np.isnan(vals[-1]))
        self.assertFalse(mask[-1])
        image[1, 1] = np.nan
        vals, mask = bilinear(image, samples, np.ones(4, bool))
        np.testing.assert_array_equal(mask, [False, True, False, False])
        self.assertEqual(vals[1], 0)

    def test_identity_direction_and_fixed_mask(self):
        frame = Frame(81, 61)
        image = np.arange(frame.height*frame.width, dtype=np.float32).reshape((61, 81))
        for correct in (False, True):
            rectified, mask = remap(image, frame, 0, correct=correct)
            np.testing.assert_array_equal(rectified, image)
            self.assertTrue(np.all(mask))
        for k in (-1/10, 1/10):
            warped, dm = remap(image, frame, k, correct=False)
            correction, cm = remap(warped, frame, k, correct=True)
            self.assertEqual(correction.shape, image.shape)
            self.assertEqual(dm[0, 0], k > 0)
            self.assertFalse(cm[0, 0])
            self.assertTrue(cm[30, 40])
            self.assertEqual(correction[30, 40], image[30, 40])
            np.testing.assert_array_equal(np.isnan(correction), ~cm)


if __name__ == "__main__":
    unittest.main()
