# Board Game Insert Designer

Plan a board game organizer from the first component count through physical fit trials. Keep the design decisions, geometry, and local preferences separate so the same tools work for another game.

**[Download the complete bundle](https://github.com/MagicOwO/board-game-insert-designer/releases/latest/download/insert-skills.zip)** · [Python toolkit](toolkit/README.md) · [Project brief](skills/board-game-insert-designer/assets/brief.md) · [Optional profile](skills/board-game-insert-designer/assets/insert-profile.md)

| If you want to… | Use | Requirements |
|---|---|---|
| Discuss, research, or design an insert | One or more [Codex Skills](skills) | No Python dependency for the workflow |
| Check a layout, build models, or export print files | [InsertKit](toolkit) | Python 3.10+ with optional geometry and preview dependencies |
| Keep preferences across games | [insert-profile.md](skills/board-game-insert-designer/assets/insert-profile.md) | Optional guidance read by the main Skill |

## Install the Skills

1. Download the complete bundle above, or run `python bundle_skills.py` at the repository root to create `insert-skills.zip` with only the Python standard library.
2. Extract the five top-level folders into your Codex skills directory, normally `~/.codex/skills/`. Check for local edits before replacing an existing folder. The engineering folder includes one copy of InsertKit under `scripts/toolkit/`.
3. Start a new session and try the prompt below. You can install individual folders if you only need a specific stage.

> Use $board-game-insert-designer to plan an organizer for my game and its expansion. Check the inventory, compare two layered layouts, and show the tightest clearances before modeling.

To personalize the workflow, copy the [profile template](skills/board-game-insert-designer/assets/insert-profile.md) to your game or workspace root as `insert-profile.md`. Describe handling priorities, printers, nozzle sizes, or review preferences there. Keep actual measurements with the game. The toolkit takes explicit inputs and never reads this file.

## Pick a stage

| Skill | Typical request |
|---|---|
| [`$board-game-insert-designer`](skills/board-game-insert-designer/SKILL.md) | Coordinate a project and resolve tradeoffs across stages. |
| [`$insert-research`](skills/insert-research/SKILL.md) | Reconcile edition-specific counts and distinguish measured dimensions from estimates. |
| [`$insert-module-design`](skills/insert-module-design/SKILL.md) | Make a player kit or supply tray useful at the table and safe in transit. |
| [`$insert-layout`](skills/insert-layout/SKILL.md) | Compare layers, access paths, clearance chains, and useful reserve space. |
| [`$insert-engineering`](skills/insert-engineering/SKILL.md) | Build solids, verify fit, prepare plates, and record trial results. |

## Run the independent example

From the repository root, use a Python virtual environment and run the following commands. With the installed bundle, start in `insert-engineering/scripts/toolkit` and skip the first command.

```sh
cd toolkit
python -m pip install ".[preview]"
python examples/small_box.py example-output
python -m unittest discover -s tests -v
```

Open `example-output/review.html` locally to rotate the assembly, isolate parts, or separate layers. The [example](toolkit/examples/small_box.py) places a deck and two stacked trays in a fictional pocket game.

![Three horizontal cuts through the pocket game case, with cards next to tiles, then gems, and finally headroom](docs/pocket-game-layers.svg)

Each stage has a different test. Assigned counts can agree while dimensions remain uncertain. A collision-free model can still be difficult to empty. Track slicing, printing, loaded closure, and transport separately.

## Working on the project

Edit `skills/` and `toolkit/` here, then rebuild the bundle. The repository contains one toolkit source tree. The archive includes a snapshot for portable installation. No game assets, personal profiles, or third-party binaries are bundled.
