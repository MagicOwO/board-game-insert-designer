import io
import itertools
from pathlib import Path
import random
import tempfile
import unittest
from xml.etree import ElementTree
import zipfile
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from insertkit import (
    inventory,
    layout,
    geometry,
    validation,
    containers,
    mesh,
    plates,
    mass,
    viewer,
)
from examples.small_box import build

B = layout.Box


class Planning(unittest.TestCase):
    def test_counts(self):
        ex = ROOT / "examples"
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bins.csv"
            p.write_text("id,bin,qty\ncard,A,11\ncard,B,13\ntile,C,9\ngem,D,11\n")
            result = inventory.reconcile(ex / "components.csv", p)
            self.assertEqual(result["assigned"], result["required"])
            self.assertEqual(result["missing"], {"gem": 1})
            self.assertEqual(result["excess"], {"tile": 1})
            p.write_text("id,bin,qty\nghost,A,4\n")
            with self.assertRaises(ValueError):
                inventory.reconcile(ex / "components.csv", p)

    def test_chain(self):
        self.assertEqual(layout.chain(101, [40, 59], seam=1, edge=0.5), (2, 0))
        self.assertLess(layout.chain(100, [40, 59], seam=1, edge=0.5)[1], 0)
        with self.assertRaises(ValueError):
            layout.chain(100, [], seam=1, edge=0.5)

    def test_exposed_void(self):
        p = {"shelf": B((0, 0, 8), (8, 5, 2))}
        size = (10, 5, 10)
        self.assertEqual(layout.largest_void(size, p).volume, 400)
        self.assertEqual(layout.largest_void(size, p, open_top=True).volume, 100)
        self.assertIsNone(layout.largest_void(size, p, open_top=True, minimum=(3, 1, 1)))
        self.assertIsNone(layout.largest_void(size, {"solid": B((0, 0, 0), size)}))
        for i in range(3):
            ElementTree.fromstring(layout.slices_svg(size, {"A&B": p["shelf"]}, axis=i))

    def test_grid_oracle(self):
        # Compare compressed-grid histogram to exhaustive search on small toy layouts.
        rng = random.Random(39)
        size = (5, 4, 3)
        for _ in range(10):
            occupied = rng.sample(list(itertools.product(*map(range, size))), 5)
            p = {i: B(x, (1, 1, 1)) for i, x in enumerate(occupied)}
            for top in (False, True):
                best = 0
                ranges = [list(itertools.combinations(range(n + 1), 2)) for n in size]
                for dims in itertools.product(*ranges):
                    if top and dims[2][1] != size[2]:
                        continue
                    if any(
                        all(lo <= v < hi for (lo, hi), v in zip(dims, point)) for point in occupied
                    ):
                        continue
                    best = max(best, np.prod([hi - lo for lo, hi in dims]))
                self.assertEqual(layout.largest_void(size, p, open_top=top).volume, best)

    def test_failures(self):
        with self.assertRaises(ValueError):
            layout.validate((5, 6, 7), {"out": B((0, 0, 5), (3, 3, 3))})
        with self.assertRaises(ValueError):
            layout.validate((5, 6, 7), {"a": B((0, 0, 0), (3, 3, 3)), "b": B((2, 2, 2), (2, 2, 2))})


class Engineering(unittest.TestCase):
    def test_cavity_vs_solid(self):
        body = containers.tray(22, 34, 13, wall=1.5, floor=2)
        piece = geometry.block(2, 2, 2, 12, 12, 2)
        self.assertEqual(validation.check_intersections({"tray": body, "piece": piece}), 1)
        with self.assertRaises(ValueError):
            validation.check_intersections({"tray": body, "piece": piece.translate((0, 0, -1))})
        self.assertAlmostEqual(body.volume(), 22 * 34 * 13 - 19 * 31 * 11)
        self.assertAlmostEqual(
            validation.contact({"tray": body, "piece": piece}, "piece", below=True).fraction, 1
        )
        with self.assertRaises(ValueError):
            containers.tray(5, 5, 8, wall=3, floor=1)

    def test_manufacturing(self):
        a = geometry.block(0, 0, 0, 9, 14, 5)
        t = mesh.print_mesh(a, rotation=(0, 90, 0))
        self.assertTrue(np.allclose(t.extents, [5, 14, 9]))
        blob, back = mesh.checked_stl(t)
        grams = mass.estimate(
            blob, [(1, 2, 0.1), (2, 3, 0.4)], layer=0.25, line=0.42, density=1.2, min_gap=0.4
        )
        self.assertTrue(0 < grams[0] < grams[1] < grams[2])
        self.assertAlmostEqual(grams[-1], 9 * 14 * 5 * 0.0012)
        with self.assertRaises(ValueError):
            mesh.checked_stl(t, expected_mm3=1)
        rail = containers.display_rail(94, 16, 6, slot=1.6, depth=4, flare=0.2, bevel=0.75)
        self.assertLess(validation.compare(rail, geometry.block(0, 7.2, 2, 94, 1.6, 7)), 1e-6)

    def test_wells(self):
        spec = dict(width=40, depth=28, height=12, floor=1.6, min_wall=2)
        wells = [(3, 3, 14, 20, 0.3), (19, 3, 18, 20, 0.3)]
        body = containers.well_tray(**spec, openings=wells)
        mesh.checked_stl(mesh.print_mesh(body))
        with self.assertRaises(ValueError):
            containers.well_tray(**spec, openings=[wells[0], (18, 3, 18, 20, 0.3)])
        with self.assertRaises(ValueError):
            containers.well_tray(**spec, openings=[(1, 3, 18, 20, 0.3)])

    def test_plates(self):
        meshes = {"s": mesh.print_mesh(geometry.block(0, 0, 0, 21, 30, 8))}
        row, col = plates.layout_tools(meshes, gap=3)
        body = row("s", col("s*", "s*"))
        blob, bounds, gap = plates.build_plate("A & B", meshes, body, bed=(77, 52), gap=3)
        self.assertAlmostEqual(gap, 3)
        np.testing.assert_allclose(bounds, [54, 45, 8])
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            ElementTree.fromstring(z.read("3D/3dmodel.model"))
        with self.assertRaises(ValueError):
            plates.build_plate("narrow", meshes, body, bed=(45, 80), gap=3)
        with self.assertRaises(ValueError):
            plates.build_plate("tight", meshes, body, bed=100, gap=4)
        with self.assertRaises(ValueError):
            plates.build_plate(
                "dup", meshes, row("s", "s"), bed=100, gap=2, labels=["same", "same"]
            )
        self.assertEqual(
            plates.build_plate("single", meshes, row("s"), bed=50, gap=5)[2], float("inf")
        )

    def test_render(self):
        objects = {
            "<a>": geometry.block(1, 3, 0, 15, 12, 14),
            "b": geometry.block(0, 0, 14, 30, 30, 2),
        }
        options = dict(levels={"b": 1})
        html = viewer.review_html("</script>", objects, **options)
        self.assertEqual(html.count("</script>"), 1)
        self.assertNotIn("fetch(", html)
        with viewer.run_engine(*viewer.review_scene("Example", objects, **options)) as c:
            images = []
            for opt, n in [
                ({"level": 1, "lift": 0}, 2),
                ({"level": 1, "lift": 13}, 2),
                ({"level": 0, "lift": 0}, 1),
                ({"single": "b", "lift": 0}, 1),
            ]:
                images.append(viewer.preview(c, opt, 33, 28, 165, 165).tobytes())
                self.assertEqual(c.eval("test.objects.length"), n)
            self.assertEqual(len(set(images)), 4)

    def test_real_controls(self):
        # Test the delivered page's JS via an in-memory canvas/DOM stub, without a browser.
        from py_mini_racer import MiniRacer

        parts = {
            "deck": geometry.block(0, 0, 0, 18, 24, 8),
            "cap": geometry.block(0, 0, 8, 18, 24, 2),
        }
        page = viewer.review_html("Small", parts, levels={"cap": 1})
        code = page.split("<script>")[1].split("</script>")[0]
        with MiniRacer() as c:
            c.eval(
                """
            const window=globalThis;
            window.addEventListener=()=>{};
            const controls={};
            function elem(n){return controls[n] ||= {value:'',appendChild(){},getContext(){return {
              createImageData(w,h){return {data:new Uint8ClampedArray(4*w*h)}},
              putImageData(im){globalThis.drawn=im.data.some(v=>v>0)}
            }},clientWidth:260,clientHeight:200}}
            const document={getElementById:elem,querySelector:elem};
            function Option(){} function requestAnimationFrame(fn){fn()}
            """
            )
            c.eval(code)
            self.assertTrue(c.eval("drawn"))
            c.eval("elem('lift').value=10;elem('lift').oninput()")
            self.assertIn("20 mm", c.eval("elem('size').textContent"))
            c.eval("elem('part').value='cap';elem('part').onchange();elem('bottom').onclick()")
            self.assertTrue(c.eval("drawn && elem('level').disabled"))
            self.assertIn("2 mm", c.eval("elem('size').textContent"))

    def test_demo(self):
        with tempfile.TemporaryDirectory() as td:
            report = build(td)
            self.assertEqual(report["quantity_check"]["required"], 44)
            self.assertAlmostEqual(report["rim_contact"], 1)
            self.assertEqual(report["top_clearance_mm"], 3)
            self.assertTrue((Path(td) / "review.html").stat().st_size > 5000)


if __name__ == "__main__":
    unittest.main()
