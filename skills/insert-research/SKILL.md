---
name: insert-research
description: Research a board game organizer, verify component coverage by edition, measure sleeved cards and upgrades, and infer dimensional bounds from reference photos, STL models, or 3MF assemblies.
---

# Build a traceable inventory

Identify the language, printing, base game, expansions, and optional modes. Separate everything stored together from the pieces used in any one session. Account for replacements, spares, copies per player, shared components, and double-sided tiles. Count a physical item once even if multiple modes use it.

## Establish the evidence

- Check the rulebook, publisher lists, and errata for the relevant edition. Keep page references or links. Record inside box dimensions separately from retail packaging. For measurements, record the tool, orientation, stack count, sleeves, and figure bases.
- Review local downloads and usage rights first. When research is requested, compare publisher information, directories, original designs, designer notes, packing photos, and print feedback. When ranking popularity, note the platform, metric, and date. Separate photos and paid previews from downloadable assets. Track redistribution rights before including third-party files.
- Resolve 3MF units and instance transforms. Verify the assumed units for STL. Separate printing poses from packed poses. Section at several heights to measure clear cavities, walls, notches, and supporting ledges. Account for fillets, tapers, and stops. Reconstruct layers from photos and known dimensions, then close the dimensional chains.
- A reference cavity usually gives an upper bound for the matching item. State the assumed clearance and plausible range. Record bare card size, sleeve exterior, full stack thickness, and count separately. Group different printings, sleeves, cardboard, and thin cards by material and measured thickness. For figures, include the base, body envelope, and fragile directions. For loose pieces, measure bulk volume under normal settling and record the fill line.

## Prepare the handoff

Use existing project records or the [component](assets/components.csv), [placement](assets/placements.csv), and [measurement](assets/measurements.csv) templates. Use a distinct bin ID for every instance, including identical copies.

- `components.csv` has one row per uniform component type. Use a positive integer `qty`. Set `status` to `store` or `exclude` and give a `reason` for exclusions. Record the count source in `source`. For the critical envelope, set `evidence` to `measured`, `specified`, `inferred`, `estimated`, or `unknown`. Use the weaker evidence level when uncertain.
- `measurements.csv` has one dimension or stack measurement per row. Separate unit and stack values. Leave unknowns blank. Retain the original estimate, the adopted value, and why it changed.
- `placements.csv` records the actual `qty` in each bin. Sum across all bins. If assignment is still open, hand off counts and gaps first.

When available, run `python -m insertkit.inventory components.csv placements.csv` with the correct paths from the toolkit directory or an environment with InsertKit installed. The engineering Skill bundle also includes `scripts/toolkit`. This check reports count discrepancies and weak evidence. Verify physical space separately.

Prioritize unknowns by the decision each can change. For example, subtract access clearance and confirmed stack thicknesses from clear depth to determine how much room remains for an unknown stack. Continue independent work while waiting for measurements.
