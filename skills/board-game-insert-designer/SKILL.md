---
name: board-game-insert-designer
description: Plan, compare, or revise a board game insert across component research, tabletop setup, box layout, CAD, and print trials. Use for complete organizers, expansions, upgraded pieces, and tradeoffs across design stages.
---

# Design around a game session

Start with the user's requested scope. A discussion, a floor plan, a local revision, and a print-ready build need different deliverables. For an existing project, find the last accepted design, superseded requests, measured values, working files, and review entry point. Preserve unrelated modules in a local revision.

If the project or workspace has `insert-profile.md`, use it as a set of preferences. Current instructions and verified project measurements take precedence. If no profile exists, proceed with available information. Offer the [optional profile template](assets/insert-profile.md) only when helpful. Never assume another game's dimensions, tolerances, hardware, or inventory.

## Choose a stage

Read only the relevant sibling Skill when available. Each stage can run independently. The right column describes the handoff even when the sibling is absent.

| Need | Skill | Result |
|---|---|---|
| Versions and evidence | `$insert-research` | Component counts, measurements, exclusions, references, critical unknowns |
| Tabletop use | `$insert-module-design` | Groups, cavities, access paths, protection, supported surfaces |
| Box planning | `$insert-layout` | Poses, layers, sections, clearance chains, usable reserve, alternatives |
| Production and review | `$insert-engineering` | Models, checks, interactive InsertKit review, plate files, print trials, regression results |

## Make decisions in context

1. Confirm the edition, expansions, replacements, sleeves, booklets, storage orientation, and target printer as relevant. Use project records and reliable references before asking for measurements. Ask first about missing values that could change the design.
2. Walk through setup, turns, cleanup, and transport. Track who picks up each item and where it goes. Reduce transfers, sorting, and separate lids where coverage is reliable. Keep uncommon variants accessible without slowing the usual player count.
3. Distinguish physical constraints from preferences. Protect fragile parts, preserve gameplay, and respect manufacturing limits. Favor trays that go directly to the table, legible grouping, few loose parts, orderly shapes, and restrained decoration. Check strength and appearance before cutting weight. Adapt these priorities to the user.
4. Resolve the tightest dimensional chains and hardest modules early. Revisit orientation, common footprints, stacking, and shared covers before proposing lost functionality, lid lift, or an extra box. Explain the cost of each concession. Count reserve space only if it can hold and release the intended items.
5. For a new organizer, compare plausible layouts in two dimensions before detailed modeling. Stop at the requested review stage. For an authorized full build, continue through verification when no critical choice is pending. Prefer trial parts that can remain in the final set.
6. Report inventory coverage, capacity, modeled interference, slicing, physical fit, and loaded closure separately. Record assumptions, failure thresholds, and untested conditions. When measurements change, update the source values and recheck affected chains.

For file-based work, reuse the project record or start from the [brief](assets/brief.md). Track revisions, units, component IDs, part types, and assembly instances separately. Keep discussion-only requests free of file changes.

For a full 3D handoff, include a self-contained review generated from the assembly data. Use the engineering Skill for the available views and verification. Keep external publishing separate from local generation.

## Optional tools

InsertKit provides repeatable calculations and exports. Check the project's declared version, the repository's `toolkit/README.md`, or the installed sibling `insert-engineering/scripts/toolkit/README.md`. The design workflow also works without Python. Keep project-specific rules, dimensions, artwork, and equipment in the project.
