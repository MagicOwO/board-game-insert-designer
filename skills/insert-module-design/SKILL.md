---
name: insert-module-design
description: Design or simplify board game insert modules such as card holders, player kits, miniature wells, token trays, tile displays, drawers, and shared covers. Use for access, protection, setup, aesthetics, and printability.
---

# Turn handling into geometry

Describe each module during transport, setup, play, and cleanup. Show the tabletop plan, packed orientation, narrowest section, and motion of the hand or component. Check which pieces must stay hidden, shuffled, sorted, replenished, or assigned by color. Flag changes to draw order, randomness, or information visibility.

## Choose the structure

| Use | Design checks |
|---|---|
| Player kits | Aim for a single handoff per player. Before splitting common supplies among kits, check whether a low player count would require opening unused kits. Preserve color and orientation cues. |
| Miniatures | Check the maximum body envelope and base separately. Allow a safe grip on the body when appropriate. Protect blades and banners. Combine wells with lid ribs when needed. Check offset, tilt, inversion, and head clearance. A cavity above shorter figures needs an adequate separation wall. |
| Decks and displays | Size for sleeve exterior and measured stack height. Distinguish on-edge storage from upright tabletop reading. Reuse footprints. Choose access for drawing one card, lifting a stack, or pushing out a tile. For continuous display grooves, check seams, text visibility, lean, and balance. |
| Resources and coins | Measure volume below a practical fill line after subtracting curved floors and corners. Trace the last piece sliding out. Name the section axis and finger direction for radii. Split supplies only where reach warrants it. Prefer simple open bins for loose coins. |
| Tiles and abilities | Match the printed play area. Check adjacent spaces, covered text, and reading direction. Where practical, store stacks directly in their display positions. Use alternating orientations only if the items remain readable and easy to flip. |
| Shared bins, drawers, and lids | Reserve dividers for pieces that must stay separate or protected. Check the full drawer stroke, rail contact, support at extension, and loaded clearance. Identify the actual object closing each shared bin and preserve the contact surface. |

## Review and handoff

- Simulate lifting the tray, taking the first item from a full stack, taking the last item, replenishing, and putting everything away. Add access openings only where motion is blocked. Specify width, sill height, fingertip path, and remaining wall thickness. Check empty, full, and closely packed conditions.
- Use consistent outlines and cutouts for related parts. Keep subtle motifs on sufficiently thick, unloaded surfaces. Preserve legibility in one color. Adapt to the theme and user preferences. Recheck protection and retention before lightening parts.
- Report exterior dimensions, usable cavities, openings, capacity, fit clearance, extraction path, print orientation, support risks, and unresolved measurements. After changing an opening, recheck any supporting ledge, stop, or sealing surface.
- If using InsertKit, inspect `toolkit/insertkit/containers.py` and `geometry.py` for current signatures. Useful functions include `tray`, `well_tray`, `deck_box`, `scoop_tool`, `display_rail`, and `registration_lug`. The installed engineering bundle includes `scripts/toolkit`. Keep game-specific names, rules, and dimensions in the project.
