# Board Game Insert Designer

**Design a 3D-printable organizer around the way you play.** Five Codex Skills guide the design. InsertKit turns dimensions into layer plans, checks the assembled geometry, and exports printable parts and a rotatable offline preview.

**[Live Demo ↗](https://magicowo.github.io/board-game-insert-designer/)** · [Download the bundle](https://github.com/MagicOwO/board-game-insert-designer/releases/latest/download/insert-skills.zip) · [Install the Skills](#install-the-skills) · [Try InsertKit](#try-insertkit) · [API guide](toolkit/README.md)

<p align="center"><a href="https://magicowo.github.io/board-game-insert-designer/#open"><img src="docs/dune/open.png" width="61%" alt="Open Dune insert with six color-coded player kits, miniatures, resources, and card holders along two edges"></a><a href="https://magicowo.github.io/board-game-insert-designer/#explode"><img src="docs/dune/exploded.png" width="38%" alt="Exploded assembly showing the trays, boards, rails, and rulebooks above the player kits"></a>
</p>

[Open the 3D viewer](https://magicowo.github.io/board-game-insert-designer/) and drag to rotate. Double-click a part to inspect it, [separate the layers](https://magicowo.github.io/board-game-insert-designer/#explode), or [pack the box step by step](https://magicowo.github.io/board-game-insert-designer/#pack). No installation required.

## One box for Dune: Imperium – Uprising and Bloodlines

The challenge was to make room for upgraded miniatures and sleeved cards in the original **291 × 291 × 86 mm** box while keeping setup quick. In revision 16, each player can lift out a kit, and the card holders move straight from the box to the table.

<p align="center"><img src="docs/dune/base.svg" width="49%" alt="At 20 mm, four player boxes and two extra kits sit beside resources, contracts, worms, and commanders"><img src="docs/dune/middle.svg" width="49%" alt="At 50 mm, shared trays and a 190 cubic centimeter reserve occupy the space above the miniatures">
</p>

The six dark card holders form an **L** along the same two edges in both plans. Printing just those holders tests both box dimensions before committing to the full set. A rectangular tray above the sandworms adds **190 cm³ of reserve space**.

<p align="center"><a href="https://magicowo.github.io/board-game-insert-designer/#pair"><img src="docs/dune/player-kit.png" width="26%" alt="A player lid stores markers above the shorter miniatures"></a><a href="https://magicowo.github.io/board-game-insert-designer/#drawer"><img src="docs/dune/drawer.png" width="38%" alt="A shallow token drawer slides out from beneath the six-player deck"></a><a href="https://magicowo.github.io/board-game-insert-designer/#desk"><img src="docs/dune/table.png" width="35%" alt="Card holders, display rails, tile stacks, and a resource tray arranged for play"></a>
</p>

*Left to right — a lid that doubles as a token tray, a drawer beneath the six-player deck, and the same modules ready for play.*

**Digital fit check** · 18 unique designs · 30 printed parts · 595 pairs checked

The collision check included all printed parts, four boards, and a placeholder for the booklets. No interference was detected. The model leaves **2 mm of headroom** with an estimated 3 mm booklet stack. A physical trial is still needed to confirm loaded lid closure.

### Build the same viewer for your own game

The [Dune demo](https://magicowo.github.io/board-game-insert-designer/#fit) and the [pocket game](https://magicowo.github.io/board-game-insert-designer/pocket/) both use **ReviewProject**. Define parts and poses in Python. InsertKit builds the controls, layer views, and offline HTML. Add a hinge, sliding tray, section, or tabletop arrangement only when your design needs it.

**Fit check** highlights solid intersections, shows projected gaps between parts, and maps uncovered contact surfaces. Select a check and use **Isolate region** to see the exact shape of an overlap or the highlighted gap.

## Install the Skills

1. [Download `insert-skills.zip`](https://github.com/MagicOwO/board-game-insert-designer/releases/latest/download/insert-skills.zip) and extract the five folders directly into `~/.codex/skills/` or `%USERPROFILE%\.codex\skills` on Windows.
2. Start a new Codex session in your game project. Attach a component list, photos, or measurements and try this prompt.

> Use $board-game-insert-designer to fit the base game and expansion in one box. I sleeve my cards and want a tray for each player. Compare two layouts, show the tightest clearances, and flag what I should measure before we model anything.

You can start planning without Python. To reuse printer settings and design preferences across projects, copy the [optional profile](skills/board-game-insert-designer/assets/insert-profile.md) into your workspace as `insert-profile.md`.

| Skill | When to use it |
|---|---|
| [`$board-game-insert-designer`](skills/board-game-insert-designer/SKILL.md) | Guide the whole project from inventory to trial prints. |
| [`$insert-research`](skills/insert-research/SKILL.md) | Check editions, counts, sleeve sizes, and uncertain measurements. |
| [`$insert-layout`](skills/insert-layout/SKILL.md) | Compare layers, find accessible spare space, and calculate lid clearance. |
| [`$insert-module-design`](skills/insert-module-design/SKILL.md) | Design trays around real actions, like taking the last coin or lifting a full deck. |
| [`$insert-engineering`](skills/insert-engineering/SKILL.md) | Build solids, test collisions, and prepare STL files and 3MF plates. |

## Try InsertKit

Use the Python toolkit independently or alongside the Skills. In a **Python 3.10+** virtual environment, open `toolkit/` in this repository or `~/.codex/skills/insert-engineering/scripts/toolkit/` from the bundle.

```sh
python -m pip install ".[preview]"
python examples/small_box.py example-output
```

Open **`example-output/review.html`** in a browser. Drag to rotate, double-click a part to isolate it, or separate the layers. The [pocket game example](toolkit/examples/small_box.py) also generates [SVG sections](docs/pocket-game-layers.svg), a fit report, STL models, a GLB assembly, and a 3MF trial plate.

<details>
<summary>Try the Dune clearance calculation in Python</summary>

The three holders along the bottom edge are each 96.4 mm wide. With a 0.5 mm gap at each wall and two 0.4 mm seams, how much room is left?

```python
from insertkit.layout import chain

raw, remaining = chain(291, [96.4] * 3, edge=0.5, seam=0.4)
print(f"{raw:.1f} mm total clearance")  # 1.8 mm
assert abs(remaining) < 1e-6  # All clearance is allocated.
```

Every fraction of a millimeter is already assigned. This edge is a good candidate for a trial print.

</details>

[Explore the toolkit](toolkit/README.md) · [Start a project brief](skills/board-game-insert-designer/assets/brief.md) · [Record a trial print](skills/insert-engineering/assets/fit.csv)

<details>
<summary>Run tests and rebuild the bundle</summary>

From the repository root, with the preview dependencies installed, run

```sh
python -m unittest discover -s toolkit/tests -v
python bundle_skills.py
```

The archive includes all five Skills, the optional profile template, and a copy of InsertKit inside the engineering Skill. The live demos embed their display geometry. The installer excludes the game-specific assets and print files.

</details>
