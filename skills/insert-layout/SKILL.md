---
name: insert-layout
description: Plan or audit board game insert layouts with layer maps, vertical sections, packing orientations, shared lids, cumulative clearances, and usable reserve space. Use for 2D comparisons or a discussion of whether everything fits.
---

# Plan layers and access together

Start from a component list, packing sketch, or existing CAD. Bound missing dimensions and state the conditions for flat closure.

1. Declare axes, view direction, and units. A practical convention uses the top-left inside corner in plan, Z rising from the floor, and millimeters. Show tabletop and packed poses separately. Mark the top of a card and the shared edge. Before storing a piece on edge, show its transformed width, depth, height, and extraction path. Check whether a joined group can rotate about the same axis.
2. Use the smallest credible interior for a conservative case. Distinguish measurement uncertainty from real taper. Include lips, offset board stacks, booklets, feet, ledges, downward ribs, and sleeves. Compute the highest occupied Z. Budget separately for booklet uncertainty, folded hinges, overfill, and manufacturing variation.
3. Place long boards, deep trays, tall pieces, and repeated modules early. Compute each edge's raw clearance as interior span minus the sum of projected spans. Deduct the two end gaps and every seam. A shared corner contributes its projection once per axis. Flag negative results and sensitive dimensions.
4. Slice at changes in geometry, including recesses and steps. Show key layers at the same scale and XZ and YZ sections through bottlenecks. Distinguish occupied space, unused voids, deliberate clearance, and accessible cavities. Keep the same ID for a part crossing several levels. Use the [instance sheet](assets/instances.csv) when useful.
5. Check support, coverage, removal order, and containment. For shared lids, inspect seams, vertical gaps, possible escape paths for the smallest piece, and flex. A high coverage fraction alone cannot establish inverted retention. Identify a first removal and check for circular dependencies.
6. Test shifts, rotations, row swaps, common depths, and changes to layer boundaries. Prefer regular reserve shapes with a usable entrance. Report total void, largest connected void, largest usable cuboid, net capacity after walls, and narrowest opening where known. Label unverified metrics. Compare at the same fill height. Use `1,000 mm³ = 1 cm³`.
7. When alternatives help, compare structurally different options on one [score sheet](assets/options.csv). Include piece count, setup transfers, tightest seam, lid clearance, and verification status. Avoid creating many tiny trays just to consume narrow gaps. Keep the existing model untouched during discussion.

## Optional calculations

See `toolkit/examples/small_box.py` in the repository or `insert-engineering/scripts/toolkit` in the installed bundle. The `insertkit.layout` module needs only the Python standard library.

- `Box(origin, size)` describes the packed envelope. `chain` computes clearances, `validate` checks bounds and envelope overlap, and `slices_svg` exports sections by axis.
- `largest_void` finds the largest axis-aligned empty cuboid subject to optional `minimum` and `open_top` constraints. Evaluate finger access and connected irregular space separately.
- Treat interlocking lids and bases as one envelope for coarse checks. Split irregular shapes into disjoint envelopes or move to exact solid checks.
