"""Run with unittest. Set J3D_DISC and J3D_NOD to include stock USA disc tests."""

from collections import Counter
from contextlib import closing
import json
import os
from pathlib import Path
import struct
import unittest

import numpy as np

if __package__:
    from . import j3d
else:
    import j3d


class ParserTests(unittest.TestCase):
    def test_joint_order_and_branches(self):
        # Logical joint IDs need not be in parent-first order. Material /
        # shape nodes between joints do not become parents.
        nodes = [(16, 2), (1, 0), (17, 0), (1, 0), (18, 0), (1, 0),
                 (16, 0), (1, 0), (16, 1), (2, 0), (16, 3),
                 (2, 0), (2, 0), (2, 0), (0, 0)]
        inf = bytes(20) + struct.pack(">I", 24) + b"".join(struct.pack(">HH", *n) for n in nodes)
        self.assertEqual(j3d._hierarchy(inf), ([2, 0, 1, 3], [-1, 0, 1, 0]))

    def test_winding(self):
        self.assertEqual(list(j3d._triangles(0x98, 5)), [(0, 1, 2), (2, 1, 3), (2, 3, 4)])
        self.assertEqual(list(j3d._triangles(0xa0, 4)), [(0, 1, 2), (0, 2, 3)])
        self.assertEqual(list(j3d._triangles(0x80, 4)), [(0, 1, 2), (2, 3, 0)])
        with self.assertRaises(ValueError):
            list(j3d._triangles(0x90, 4))

    def test_reject_unsupported_envelope(self):
        block = bytes(8) + struct.pack(">H2xIII", 1, 24, 0, 0) + bytes([5])
        with self.assertRaisesRegex(ValueError, "influence count"):
            j3d._envelopes(block, {})

    def test_jma_angles(self):
        block = bytearray(88)
        struct.pack_into(">IIH", block, 12, 24, 20, 0)
        struct.pack_into(">3f3h2x3f", block, 28, 1, 1, 1, 7, 0, 16385, 2, 4, 6)
        np.testing.assert_allclose(j3d._local(block, 0), [
            [0, -1, 0, 2], [1, 0, 0, 4], [0, 0, 1, 6], [0, 0, 0, 1]], atol=1e-7)


@unittest.skipUnless(os.getenv("J3D_DISC") and os.getenv("J3D_NOD"), "Needs a local USA disc and nod")
class BulblinTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        image, dll = Path(os.environ["J3D_DISC"]), Path(os.environ["J3D_NOD"])
        cls.mesh = j3d.load_bulblin(image, dll)
        # Re-read source blocks for comparisons independent of the parser's output.
        pattern = r"(^|/)res/Object/E_rd\.arc$"
        with closing(j3d.j3d.files(image, dll, path_pattern=pattern)) as archives:
            _, arc = next(archives)
            cls.raw = next(d for _, name, d in j3d.j3d.members(arc) if name == "rd.bmd")
        cls.blocks = j3d.j3d.blocks(cls.raw)

    def test_layout(self):
        mesh = self.mesh
        json.dumps(mesh, allow_nan=False)
        self.assertEqual(mesh["source_ids"], list(range(26)))
        self.assertEqual(mesh["parents"], [-1, 0, 1, 2, 3, 4, 1, 6, 7, 8, 0, 10, 11,
                                           12, 13, 13, 11, 16, 17, 18, 19, 11, 21, 22, 23, 24])
        self.assertEqual(mesh["names"][13], "head")
        self.assertEqual(len(mesh["triangles"]), 1097)
        self.assertEqual(Counter(mesh["materials"]), dict(eye=4, rd_skin=988, rd_suso=57, rd_bow=48))
        self.assertEqual(Counter(np.count_nonzero(mesh["weights"], axis=1)), {1: 528, 2: 318, 3: 10})
        self.assertEqual(set(mesh["draw_indices"]), set(range(59)))
        self.assertEqual(set(mesh["group_ids"]), set(range(12)))
        np.testing.assert_allclose(np.linalg.norm(mesh["normals"], axis=1), 1)
        np.testing.assert_allclose(np.sum(mesh["weights"], axis=1), 1)
        self.assertEqual(len(set(p for p, _, _ in mesh["source_indices"])), 622)
        uv_indices = np.array(mesh["source_indices"])[:, 2]
        uv = np.frombuffer(self.blocks["VTX1"], ">i2", 467*2, 0x2c60).reshape(-1, 2)
        np.testing.assert_array_equal(mesh["uv"], uv[uv_indices] / 16384)
        # Shape 0 packet 1 omits slot 7. Its referenced draw 45 must survive
        # from packet 0. Packet 2 likewise reuses slot 4 (draw 43).
        for group, draw in ((1, 45), (2, 43)):
            indices = np.array(mesh["triangles"])[np.array(mesh["group_ids"]) == group]
            self.assertIn(draw, np.array(mesh["draw_indices"])[indices])

    def test_bind_bounds(self):
        # SHP1 stores independent per-shape model-space bounds.
        mesh = self.mesh
        for shape in range(4):
            faces = np.array(mesh["triangles"])[np.array(mesh["shape_ids"]) == shape]
            xyz = np.array(mesh["points"])[faces.ravel()]
            bounds = struct.unpack_from(">6f", self.blocks["SHP1"], 0x2c + shape * 40 + 16)
            np.testing.assert_allclose(np.r_[xyz.min(0), xyz.max(0)], bounds, atol=1e-5, rtol=0)

    def test_deformed_positions(self):
        # Build draw matrices directly from raw DRW1/EVP1. Use a distinct
        # non-default pose on every joint to catch swapped indices and weights.
        mesh = self.mesh
        pose = np.array(mesh["rest"])
        for i, parent in enumerate(mesh["parents"]):
            pose[i, i % 3, 3] += 0.5 * (i + 1)
            if parent >= 0:
                pose[i] = pose[parent] @ pose[i]
        drw, evp = self.blocks["DRW1"], self.blocks["EVP1"]
        inverse = np.tile(np.eye(4), (26, 1, 1))
        inverse[:, :3] = np.frombuffer(evp, ">f4", 26*12, 0x238).reshape(26, 3, 4)
        skin = pose @ inverse
        ids = np.frombuffer(evp, ">u2", 83, 0x45)
        weights = np.frombuffer(evp, ">f4", 83, 0xec)
        ends = np.cumsum([0, *evp[0x1c:0x45]])
        envelopes = [np.einsum("i,ijk->jk", weights[a:b], skin[ids[a:b]])
                     for a, b in zip(ends, ends[1:])]
        draw = [([pose, envelopes][drw[0x14+i]])[j]
                for i, j in enumerate(np.frombuffer(drw, ">u2", 59, 0x78))]
        vtx = np.frombuffer(self.blocks["VTX1"], ">f4", 622*3, 0x80).reshape(-1, 3)
        src = vtx[np.array(mesh["source_indices"])[:, 0]]
        reference = np.array(draw)[mesh["draw_indices"]]
        expected = np.einsum("vij,vj->vi", reference[:, :3, :3], src) + reference[:, :3, 3]
        transforms = (pose @ np.linalg.inv(mesh["binds"]))[mesh["joints"]]
        model = np.einsum("vi,vijk->vjk", mesh["weights"], transforms)
        actual = np.einsum("vij,vj->vi", model[:, :3, :3], mesh["points"]) + model[:, :3, 3]
        # Six float32 envelopes (0.1/0.9 and 0.2/0.8) sum to 1 ± 2.24e-8
        # in float64. Check raw J3D positions and normalized weights separately.
        np.testing.assert_allclose(actual, expected, atol=5e-6, rtol=0)
        np.testing.assert_allclose(actual, expected / reference[:, 3, 3, None], atol=1e-10, rtol=0)

        normals = np.frombuffer(self.blocks["VTX1"], ">i2", 620*3, 0x1dc0).reshape(-1, 3)
        source_normals = normals[np.array(mesh["source_indices"])[:, 1]]
        def transformed(matrices, directions):
            normal_matrices = np.linalg.inv(matrices[:, :3, :3]).transpose(0, 2, 1)
            vectors = np.einsum("vij,vj->vi", normal_matrices, directions)
            return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)

        np.testing.assert_allclose(transformed(model, mesh["normals"]),
                                   transformed(reference, source_normals), atol=1e-10, rtol=0)


if __name__ == "__main__":
    unittest.main()
