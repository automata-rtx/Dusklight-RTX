"""No disc or game data needed. Run with NumPy and usd-core."""
import unittest

import numpy as np
from pxr import Usd, UsdGeom, UsdSkel

from package_bulblin import corners, influences


class PackTests(unittest.TestCase):
    def setUp(self):
        self.stage = Usd.Stage.CreateInMemory()
        self.mesh = UsdGeom.Mesh.Define(self.stage, "/Body")
        self.binding = UsdSkel.BindingAPI.Apply(self.mesh.GetPrim())

    def bind(self, ids, weights):
        self.binding.CreateJointIndicesPrimvar(False, len(ids)).Set(ids)
        self.binding.CreateJointWeightsPrimvar(False, len(weights)).Set(weights)

    def test_reorder_merge_and_pad(self):
        self.bind([0, 1, 0], [0.25, 0.25, 0.5])
        ids, w = influences(self.binding, np.array([9, 6]), 1)
        np.testing.assert_array_equal(ids, [[0, 0, 6, 9]])
        np.testing.assert_allclose(w, [[0, 0, 0.25, 0.75]])

    def test_prune_and_normalize(self):
        self.bind([0, 1, 2, 3, 4], [0.3, 0.2, 0.2, 0.05, 0.25])
        ids, w = influences(self.binding, np.arange(5), 1)
        self.assertEqual(set(ids[0]), {0, 1, 2, 4})
        np.testing.assert_allclose(w.sum(), 1)
        self.assertAlmostEqual(float(w[0, -1]), 0.3 / 0.95)

    def test_bad_joint(self):
        self.bind([0, 26], [0.3, 0.7])
        with self.assertRaises(ValueError):
            influences(self.binding, np.arange(26), 1)

    def test_unnormalized(self):
        self.bind([0], [0.9])
        with self.assertRaises(ValueError):
            influences(self.binding, np.arange(26), 1)

    def test_uv_seam(self):
        uv = [[0, 1], [1, 0], [0, 0]]
        points = np.array([1, 0, 1])
        np.testing.assert_array_equal(corners(uv, "faceVarying", points, 2), uv)
        np.testing.assert_array_equal(corners(uv, "vertex", points, 2), np.array(uv)[points])


if __name__ == "__main__":
    unittest.main()
