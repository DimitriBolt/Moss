"""Independent SVD, held-out membership and RGB output checks for a completed run."""

import argparse
import json
from pathlib import Path
import unittest

import numpy as np
from PIL import Image

from analyze import (FRAME, corrected_points, load_frozen, required_radius, shifted_fit,
                     shifted_inverse)
from extract import HERE, PROTOCOL, read_csv
from src.geometry import Frame, radial_derivative


class Stage2Checks(unittest.TestCase):
    output = HERE
    protocol = PROTOCOL

    def test_shifted_forward_and_inverse(self):
        shifted = Frame(FRAME.width, FRAME.height, (FRAME.origin[0]+FRAME.width/50, FRAME.origin[1]))
        radius = required_radius(shifted)
        self.assertGreater(radius, 1)
        pts = np.array([[0,0],[4055,3039],[1050.25,2200],shifted.origin])
        x = shifted.normalize(pts)
        radii = np.linalg.norm(x,axis=1)
        for k in (-1/5,0,1/5):
            forward = shifted.normalize(corrected_points(pts,k,shifted))
            direct = x/(1+k*np.sum(x*x,axis=1))[:,None]
            np.testing.assert_allclose(forward,direct,atol=2e-15)
            back, valid = shifted_inverse(forward,k,radius)
            self.assertTrue(valid.all())
            np.testing.assert_allclose(back,x,atol=2e-15)
            np.testing.assert_allclose(
                shifted.normalize(corrected_points(shifted.pixels(back),k,shifted)),forward,atol=2e-15)
            f = lambda r: r/(1+k*r*r)
            step = 1e-5
            deriv = radial_derivative(radii,k)
            self.assertTrue((deriv>0).all())
            np.testing.assert_allclose(deriv,(f(radii+step)-f(radii-step))/(2*step),rtol=1e-8)
            determinant = deriv / (1+k*radii**2)
            self.assertTrue((determinant>0).all())
            self.assertFalse(shifted_inverse([[radius/(1+k*radius**2)+1/1000,0]],k,radius)[1][0])
        np.testing.assert_array_equal(corrected_points(pts,0,shifted),pts)
        self.assertFalse(shifted.contains([[-1,200]])[0])

    def test_flat_shifted_profile(self):
        frame = Frame(FRAME.width,FRAME.height,tuple(FRAME.origin+[40,0]))
        x = np.linspace(200,3500,70)
        points = np.column_stack([x,np.full_like(x,frame.origin[1])])
        (fit,_),_ = shifted_fit({("synthetic","T"):points},frame,(-1/5,1/5))
        self.assertTrue(fit.flat)
        self.assertFalse(fit.success)
        self.assertTrue(np.isnan(fit.k))

    def test_primary_folds_against_svd(self):
        public = self.output/"results"
        groups, folds, _ = load_frozen(public,self.output/"review_private",self.protocol)
        self.assertEqual(len(groups),12)
        fits = {(r["experiment"],r["fit_id"]):r for r in read_csv(public/"fit_summary.csv")}
        profiles = {}
        for r in read_csv(public/"objective_profiles.csv.gz"):
            profiles.setdefault((r["experiment"],r["fit_id"]),[]).append(float(r["q"]))
        line_metrics = {(r["experiment"],r["fit_id"],r["role"],r["image_id"],r["line_id"]):r
                        for r in read_csv(public/"line_metrics.csv")}
        self.assertEqual(len(fits),21)
        for (exp,fold), m in folds.items():
            fit = fits[exp,fold]
            k = float(fit["k"])
            total = 0
            self.assertFalse(set(m["train"]) & set(m["held_out"]))
            for role, keys in m.items():
                for key in keys:
                    with self.subTest(exp=exp,fold=fold,role=role,key=key):
                        original = groups[key]
                        correction = corrected_points(original,k)
                        self.assertTrue(FRAME.contains(original).all())
                        expected = []
                        for points in (original,correction):
                            centered = points-points.mean(axis=0)
                            value = np.linalg.svd(centered,compute_uv=False)[-1]/np.sqrt(len(points))
                            expected.append(value)
                        row = line_metrics[exp,fold,role,*key]
                        np.testing.assert_allclose(expected,[float(row[c]) for c in (
                            "rmse_before_px","rmse_after_px")],atol=2e-10)
                        if role=="train":
                            total += (expected[-1]/FRAME.scale)**2
            np.testing.assert_allclose(total,float(fit["q_min"]),rtol=2e-11)
            self.assertEqual(len(profiles[exp,fold]),1001)
            self.assertLessEqual(total,min(profiles[exp,fold])+1e-14)

    def test_rgb_files_and_validity(self):
        public, private = self.output/"results", self.output/"review_private"
        rows = read_csv(public/"raster_metrics.csv")
        self.assertEqual(len(rows),4)
        for row in rows:
            sample = row["image_id"]
            self.assertEqual(row["identity_same_rgb"],"True")
            self.assertEqual(int(row["identity_valid_pixels"]),4056*3040)
            for image_suffix, mask_suffix, coverage in (
                ("corrected","valid_mask","corrected_valid_fraction"),
                ("pooled","pooled_mask","pooled_valid_fraction")
            ):
                with Image.open(private/"rgb"/f"{sample}_{image_suffix}.png") as img:
                    self.assertEqual(img.size,(4056,3040))
                    self.assertEqual(img.mode,"RGB")
                with Image.open(private/"rgb"/f"{sample}_{mask_suffix}.png") as img:
                    array = np.array(img)
                    self.assertTrue(np.isin(array,[0,255]).all())
                    self.assertEqual(array.shape,(3040,4056))
                    self.assertEqual((array==255).mean(),float(row[coverage]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=HERE)
    parser.add_argument("--protocol",type=Path,default=PROTOCOL)
    args = parser.parse_args()
    Stage2Checks.output = args.output
    Stage2Checks.protocol = args.protocol
    unittest.main(argv=[__file__],verbosity=2)
