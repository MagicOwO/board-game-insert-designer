"""Test the actual self-contained HTML in a JS runtime without a browser."""

import json
from html.parser import HTMLParser
from pathlib import Path
import sys
import tempfile
import unittest
import numpy as np
from py_mini_racer import MiniRacer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from insertkit.review import ReviewProject, node, scene
from insertkit.geometry import block
from insertkit import viewer


def exercise(page):
    controls = {}
    modes = []

    class UI(HTMLParser):
        def handle_starttag(self, tag, attrs):
            d = dict(attrs)
            if d.get("id"):
                if d["id"] in controls:
                    raise ValueError(d["id"])
                controls[d["id"]] = True
            if d.get("data-mode"):
                modes.append(d["data-mode"])

    UI().feed(page)
    code = page.split("<script>")[2].split("</script>")[0]
    with MiniRacer() as c:
        c.eval("const attrs=" + json.dumps(controls) + "; const modes=" + json.dumps(modes) + ";")
        c.eval(
            """

 const window=globalThis,location={hash:''},history={replaceState(a,b,s){location.hash=s}};
 let count=0,events={},cn={},last=null;
 window.addEventListener=(k,f)=>events[k]=f;
 const elem=()=>({children:[],value:'',style:{},dataset:{},append(){},appendChild(a){this.children.push(a)},replaceChildren(){this.children=[]},setPointerCapture(){},setAttribute(){},getBoundingClientRect(){return {left:0,top:0,width:250,height:210}},addEventListener(){},getContext(){return {
 createImageData(w,h){return {data:new Uint8ClampedArray(4*w*h)}},
 putImageData(im){if(!im.data.some(x=>x>0))throw Error('Empty frame');count++;last=im.data}
 }},clientWidth:250,clientHeight:210});
 const buttons=modes.map(m=>({...elem(),dataset:{mode:m}}));
 const document={getElementById(k){if(!attrs[k])throw Error('Missing element '+k);return cn[k] ||= elem()},querySelectorAll(){return buttons},createElement:elem};
 function requestAnimationFrame(f){f()}function clearTimeout(){}function setTimeout(){}
 const innerWidth=1200;

        """
        )
        c.eval(code)
        if not c.eval('count>0 && location.hash.startsWith("#"+DB.start)'):
            raise RuntimeError("No initial frame")
        for mode in modes:
            c.eval("buttons.find(b=>b.dataset.mode===" + json.dumps(mode) + ").onclick()")
            for i in range(c.eval("Math.max(1,cn.path.children.length)")):
                c.eval(f"cn.path.children[{i}]?.onclick()")
                c.eval(
                    """
                   if(!cn.sliderbox.hidden)for(const value of [0,cn.slider.max])cn.slider.oninput({target:{value}});
                   for(const [box,key] of [['loadbox','loaded'],['paperbox','boards'],['regionbox','region'],['extrabox','extra']]){
                     if(!cn[box].hidden)for(const checked of [false,true])cn[key].onchange({target:{checked}})
                   }
                   cn.turn.onclick();cn.showlabels.checked=true;cn.showlabels.onchange();
                """
                )
        c.eval(
            "for(let option of cn.parts.children){cn.parts.onchange({target:{value:option.value}});cn.bottom.onclick()}"
        )
        if "explode" in modes:
            c.eval("location.hash='#explode';events.hashchange()")
            if c.eval("cn.sliderbox.hidden"):
                raise RuntimeError("Cannot separate layers")
        return modes, c.eval("cn.parts.children.length"), c.eval("count")


def rows(p, **opts):
    with viewer.run_engine(*p.engine()) as c:
        return json.loads(c.eval("JSON.stringify(makeScene(" + json.dumps(opts) + "))"))


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.p = p = ReviewProject("Sample", box=(44, 34, 26), theme="ocean")
        self.cube = block(0, 0, 0, 10, 10, 6)
        p.add_part("lower", self.cube)
        p.add_part("upper", self.cube, position=(0, 0, 6), layer=1)

    def test_assembly_controls(self):
        p = self.p
        p.add_content("upper", "card", block(0, 0, 0, 3, 4, 1), (1, 2, 6))
        p.add_motion("upper", distance=22)
        p.add_section("Both", axis="Y")
        p.add_table({"lower": (0, 0, 0), "upper": (15, 0, 0)})
        p.add_fit_checks(supports=[("upper", 1)])
        modes, n, frames = exercise(p.html())
        self.assertEqual(n, 2)
        self.assertEqual(
            set(modes), set("open pack explode spread motion cut desk fit part".split())
        )
        self.assertGreater(frames, 30)
        self.assertEqual(len(rows(p, mode="pack", layer=0)), 1)
        self.assertEqual(rows(p, mode="explode", lift=3)[1]["t"], [0, 0, 9])
        self.assertEqual(rows(p, mode="desk")[1]["t"], [15, 0, 0])
        self.assertEqual(rows(p, mode="motion", lift=13, loaded=True)[2]["t"], [1, 2, 25])

    def test_hinge_with_contents(self):
        p = self.p
        p.add_content("upper", "sample", self.cube, (2, 1, 0))
        p.add_motion("upper", axis="Z", type="rotate", distance=90, pivot=(1, 0, 6))
        result = rows(p, mode="motion", loaded=True, lift=90)
        np.testing.assert_allclose(result[1]["t"], [1, -1, 6], atol=1e-9)
        np.testing.assert_allclose(result[2]["t"], [0, 1, 6], atol=1e-9)

    def test_contact_regions(self):
        p = self.p
        p.place("upper", "offset", (15, 0, 6))
        p.place("lower", "foot", (20, 0, 0))
        report = p.add_fit_checks(
            clearances=[("lower", "foot", "X", 11)],
            supports=[("upper", 1), ("offset", 0.8), ("foot", None, "above")],
        )
        self.assertEqual([s["passed"] for s in report], [False, False, True, False, None])
        self.assertIn("50.0%", report[3]["measure"])
        for index, volume in [(1, 600), (3, 6), (4, 6)]:
            patch = rows(p, mode="fit", variant=index, region=True)
            self.assertEqual(len(patch), 1)
            self.assertAlmostEqual(p.solids[patch[0]["k"]].volume(), volume, places=5)

    def test_detect_and_isolate_collision(self):
        self.p.place("lower", "conflict", (9, 0, 0))
        report = self.p.add_fit_checks()
        self.assertIn("60 mm³", report[1]["measure"])
        self.assertFalse(report[0]["passed"])
        exercise(self.p.html())

    def test_export_and_safety(self):
        p = ReviewProject("</title><script>", description="a < b")
        p.add_part("one", self.cube, name="</script>", notes="@@TITLE@@")
        p.set_view("custom", "<demo>", scene([node("one")], title="Try it"))
        with tempfile.TemporaryDirectory() as d:
            path = p.export_pages(d)
            page = path.read_text(encoding="utf8")
            self.assertTrue((Path(d) / ".nojekyll").exists())
        self.assertIn("&lt;demo&gt;", page)
        self.assertEqual(page.count("</script>"), 2)
        self.assertNotIn("fetch(", page)
        self.assertIn("@@TITLE@@", page)
        self.assertNotIn("explode", p.data()["views"])
        exercise(page)
        p.files = {"one": "javascript:alert(1)"}
        with self.assertRaises(ValueError):
            p.html()
        with self.assertRaises(ValueError):
            p.export_pages(".")

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            self.p.place("lower", "upper", (0, 0, 0))
        with self.assertRaises(ValueError):
            self.p.add_motion("upper", distance=-1)
        with self.assertRaises(ValueError):
            self.p.add_section("Miss", axis="Z", offset=40)
        with self.assertRaises(ValueError):
            self.p.add_section("Other", axis="D")
        self.p.parts["upper"]["qty"] = 3
        with self.assertRaises(ValueError):
            self.p.data()


if __name__ == "__main__":
    unittest.main()
