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

The synthetic inventory assigns all 44 items, yet flags the gem measurements for review. Its 3 mm nominal headroom does not establish that a loaded physical case will close.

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
