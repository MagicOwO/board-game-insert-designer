# InsertKit

InsertKit is a Python library for planning, building, and checking physical organizers. Give it item counts, dimensions, packed poses, solids, and production settings. Keep game rules, component assignments, print editions, fit targets, and artwork in the calling project. You can use this directory independently of the design Skills and the optional preferences file.

## Run the example

Use Python 3.10 or newer. Run the commands from this directory. The inventory and layout modules use only the standard library.

```sh
python -m insertkit.inventory examples/components.csv examples/placements.csv
```

For modeling, preview rendering, and the complete test suite, install the package in a project virtual environment.

```sh
python -m pip install ".[preview]"
python examples/small_box.py example-output
python -m unittest discover -s tests -v
```

The [pocket game example](examples/small_box.py) creates three instances of two designs in a 96 × 77 × 21 mm case. It uses a 165 × 125 mm print bed. The output directory receives SVG sections along all three axes, a self-contained `review.html`, GLB, STL, 3MF, and `report.json`. Repeated runs replace files with the same names. Open the HTML file locally without Python or a network connection.

Pass `--pages site` to the example command to also prepare an independent website in `site/`.

The synthetic inventory assigns all 44 items, yet flags the gem measurements for review. Its 3 mm nominal headroom does not establish that a loaded physical case will close.

## Build a full review

Use [ReviewProject](insertkit/review.py) to generate the same type of interactive page as the live demos. This complete example needs no JavaScript, browser plug-ins, or server.

```python
from insertkit import ReviewProject
from insertkit.containers import tray

cup = tray(50, 60, 12, wall=2, floor=2)
review = ReviewProject("Two trays", box=(52, 62, 26), theme="ocean")
review.add_part("cup", cup, name="Resource tray", quantity=2, position=None)
review.place("cup", "lower", (1, 1, 0))
review.place("cup", "upper", (1, 1, 12), layer=1, color="ba714c")
review.add_motion("upper", name="Lift the upper tray", distance=30)
review.add_section("Across both trays", axis="Y", offset=31)
review.add_table({"lower": (0, 0, 0), "upper": (56, 0, 0)})
report = review.add_fit_checks(supports=[("lower", 0.99, "above")])
review.export_html("review.html")
```

Drag to orbit, shift-drag to pan, scroll or pinch to zoom, and double-click to isolate a part. The toolbar and link fragments follow the scenes in the project. Try `#pack`, `#explode`, `#motion`, `#cut`, `#fit`, or `#part-cup`. A single layer needs no packing slider.

| Input | How it affects the page |
|---|---|
| Parts | `add_part` registers a Manifold solid and places it at the origin unless you supply `position=None`. Use `place` for each additional instance. Quantity checks the number of copies. It does not invent coordinates. Each pose uses XYZ in mm and an optional row-major rotation matrix. |
| Packing | `layer` gives the packing order. Set `review.steps[layer] = (label, description)` for custom instructions. Mark board instances with `board=True`. Specify the inner box size for the outline. Keep physical clearance checks separate from this visual guide. |
| Contents | `add_content(part, mesh_id, model, position)` attaches a local mesh to each copy. Reuse a registered mesh by passing `None` as the model. The child follows its parent on the table and in motion. Contents are illustrative and excluded from static fit checks. |
| Motion | Choose a target instance and optional `include` list. Use `axis="X", distance=40` for a slide or `type="rotate", axis="Y", pivot=(0,0,12), distance=90` for a hinge. Pivots and axes use assembly coordinates. Specify negative axes as direction vectors. Validate intermediate poses separately. |
| Sections | `add_section` cuts selected solids at a world-space plane. Set `include` to instance IDs and `keep_positive=False` to see the other half. Use a named view with pre-cut geometry for a thin slab. |
| Table | `add_table` takes instance IDs and tabletop coordinates. It resets packing rotations. Supply an override dictionary with `t` and `r` for a rotated pose. |
| Appearance | Choose `desert`, `forest`, `ocean`, or five six-digit hex strings for foreground, background, accent, secondary and highlight. Set `subtitle`, `description`, and an optional `link=(label, url)`. Use `hint`, `notes`, and `printing` for per-part details. |

### Inspect contact, gaps and intersections

Call `add_fit_checks` once, after placing all instances. It returns a list of findings and adds a **Fit check** view. Solid intersections at or above the default 0.0001 mm³ threshold appear in red. Isolate the gold geometry to inspect the overlap.

- `clearances=[("left", "right", "X", 0.4)]` checks separation of projected bounding boxes along one axis. Gold shows the envelope gap where the other two projections overlap. Recesses or interlocks can make the actual surface clearance different.
- `supports=[("upper", None)]` reports the fraction of the upper part's bottom touching other solids. `("lower", 0.99, "above")` instead checks 99% of the lower part's upper surface. The denominator matters. Gold highlights uncovered areas using a thin visualization patch. No target means an informational result.
- These checks use static, packed geometry and horizontal interface slices. Test moving paths, retention, material strength, and physical lid closure separately.

### Custom views and distribution

For specialized layouts, describe the scene in data. A view can have several variants, each with its own camera, contents and travel controls. This example uses the tray defined above.

```python
from insertkit.review import node, scene, motion

review.set_view("pair", "Tray pair", scene(
    [node("cup", id="base"),
     node("cup", (0, 0, 12), id="top", motion=motion("Z"))],
    title="Stacked trays", key="cup", angle=(-25, 30),
    summary="Lift the upper tray to see the lower rim.",
    max=35, initial=14, verb="Lift",
))
review.export_html("review.html")
```

A node can supply a local `children` list, optional `highlight=True` marker, or `travel=(0,0,1)` displacement per slider unit. A scene can set `loaded=True`, `outline=True`, `choice`, and a stable `slug` for its variant. For a fully authored menu, use `set_layouts(start="open", fallback="spread")` and register those views explicitly. Keep the generated `part` inspector.

For local distribution, `review.files[part_id]` maps to a download path and `review.resources` holds linked (label, path) pairs. For a standalone site, omit those links and run `review.export_pages("site")`. This writes an index and a .nojekyll marker locally. The page embeds extractable geometry. Review its contents and the entire hosting directory before publishing.

## Interfaces and limits

| Module | Entry points | Behavior |
|---|---|---|
| [inventory](insertkit/inventory.py) | `reconcile(components, placements)` | Read CSV files like the examples. Check counts per component ID and identify uncertain dimensions. Exclusions require reasons. Test physical capacity separately. |
| [layout](insertkit/layout.py) | `Box(origin, size)`, `chain`, `validate`, `slices_svg` | Use axis-aligned packed envelopes in mm with nonnegative coordinates and positive spans. In plan, the origin is at the top left. Z rises from the floor. Chains report raw slack and residual slack after seam and edge margins. |
| [layout](insertkit/layout.py) | `largest_void(size, parts, minimum=..., open_top=...)` | For small sets of disjoint envelopes, sweep boundary intervals to find the largest free cuboid meeting XYZ minima. Set `open_top=True` to exclude spaces below another envelope. Check access, wall thickness, and motion separately. |
| [geometry](insertkit/geometry.py) | `block`, `rect`, `bore`, `slab`, `extrude_xz`, `extrude_yz`, `registration_lug` | Build local solids and cutters. A circumscribed bore preserves the polygon's inradius. Adjust lug bevels, overlap, axis, and direction. |
| [containers](insertkit/containers.py) | `tray`, `well_tray`, `deck_box`, `display_rail`, `scoop_tool` | Construct open trays, wells, card boxes, display rails, and curved floor cutters. Specify outside dimensions, clearances, walls, and access details in the project. |
| [validation](insertkit/validation.py) | `compare`, `check_intersections`, `section_at`, `contact` | Test envelope pairs before solid intersections in mm³. Compare slices on either side of an interface and optionally specify a cover region. Support geometry cannot establish strength or retention in transit. |
| [mesh](insertkit/mesh.py) | `print_mesh`, `checked_stl`, `glb` | Use degrees for print rotations and request mirrors explicitly. Read back single-solid STL in mm. Export GLB in meters with Y up. Keep print and assembly transforms separate. |
| [plates](insertkit/plates.py) | `layout_tools`, `build_plate`, `encode`, `audit` | Arrange named parts in rows or columns. Append `*` for a quarter turn. Bed and centered field accept one span or an XY pair. Check XML, geometry, and envelope spacing. Verify exclusion zones, supports, skirts, and toolhead clearance in a slicer. The module does not optimize nesting. |
| [mass](insertkit/mass.py) | `estimate` | Provide wall count, solid layers per face, and infill fraction for each profile. Specify layer height, line width, residual gap threshold, and density in g/cm³. The final result is the solid upper bound. Supports and purge waste are excluded. |
| [viewer](insertkit/viewer.py) | `review_html`, `review_scene`, `renderer`, `bundle`, `preview`, `check_scene` | Map unique IDs to world-space solids. The embedded renderer supports up to 65,536 vertices per mesh. The default controls rotate, zoom, isolate, and separate layers. Custom scenes use trusted JavaScript implementing `makeScene` and returning `id`, `k`, `r`, `t`, `scale`, and `c`. Keep untrusted text out of executable scripts. |

## Reproducibility

Record source inputs, mesh hashes, coordinates, revision, dependency versions, and unresolved checks. If an algorithm or platform changes triangulation, inspect solid differences and critical sections before accepting a new baseline.

The initial test environment used Python 3.12.7, NumPy 1.26.4, manifold3d 4.0.0, trimesh 5.2.4, Shapely 2.2.0, Pillow 10.4.0, and mini-racer 0.14.1. Dependencies are declared in [pyproject.toml](pyproject.toml).
