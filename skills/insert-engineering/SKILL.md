---
name: insert-engineering
description: Build parametric board game inserts or verify existing CAD, STL, and 3MF files. Check clearances, support, material estimates, print plates, offline 3D reviews, trial fits, and release regressions across printers and slicers.
---

# Build and verify the insert

Respect the requested stage. Preserve production files during discussion and 2D review. Before manufacturing, establish units, axes, accepted layout, usable build area, exclusion zones, material, nozzle, and assembly datum. State any remaining assumptions. Keep machine-specific values in the project.

## Optional tools

Prefer the project's compatible dependency version. Look for `toolkit/README.md` in this repository or `scripts/toolkit/README.md` inside the installed Skill bundle. Run `examples/small_box.py` in a scratch directory when checking a new setup. Use project environments and state which checks ran if some dependencies are unavailable. Existing CAD or printing tools can also supply the results.

- Keep inventory, measurements, player roles, assembly steps, and game-specific checks in the project. Use separate stable IDs for part types, physical instances, and contents. Track copies and print orientation.
- Use `geometry` and `containers` for local solids. Declare modeling origins, packing transforms, printing rotations, and intentional mirroring. Check envelopes with `layout` before using `validation` for true intersections, contact, and coverage. Sweep sliding, opening, and removal paths or report sample positions and gaps in coverage. Physical trials determine load capacity and friction.
- Use `mesh` for STL readback and GLB. Use `plates` to arrange and audit 3MF. Verify closed solids, positive volume, connectivity, nondegenerate triangles, bed contact, and transformed dimensions. Reconcile production plate counts with the parts list. Separate trial plates. Check spacing, bed edges, exclusion zones, and auxiliary structures. Record printer configuration and slicing status separately from geometric 3MF export.
- Use `mass` with printing pose, line width, layer height, walls, solid layers, infill, and density. Multiply each estimate by its quantity. Separate solid upper bounds, estimated part mass, and actual filament including support and purge waste. Cutouts may add perimeter length. Preserve structure, retention, and appearance.
- `viewer.review_html` embeds geometry for offline rotation, part isolation, and layer review. For custom interactions, combine a project scene with the shared renderer. Check the entry page, multiple views, critical actions, and relevant empty and loaded states. Distinguish automated rendering checks from browser interaction tests.
- For revisions, freeze known-good outputs before editing. Rebuild in isolation and compare counts, geometry, interfaces, coordinates, and critical payloads. Compare 3MF member contents independently of ZIP timestamps. Investigate differences before changing a baseline.

## Learn from trial prints

Choose a plate that tests the open question. Use a full row, column, or shared corner for cumulative fit, or both mating parts for an interface. Keep machine and material consistent. Record orientation, allow parts to cool, and measure several locations and copies. Distinguish total clearance, clearance per side, and dimensional error. Investigate first-layer flare, warp, supports, and slicer settings before local correction. Avoid scaling a whole design to fix one interface.

Use the [trial record](assets/fit.csv) where useful. Keep untested criteria open. Provide traceable sources, inputs, checks, a standalone review, and requested production files. Reopen the distribution outside the source tree to check resources, dependencies, and counts. Respect redistribution rights.
