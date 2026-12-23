"""Synthetic pocket game. No game files, local settings or network required."""

from pathlib import Path
import sys
import json

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from insertkit import layout, mesh, plates, validation, mass
from insertkit.containers import tray, deck_box
from insertkit.inventory import reconcile
from insertkit.review import ReviewProject
from insertkit.geometry import block


def build(out, *, pages=None):
    out = Path(out)
    out.mkdir(exist_ok=True, parents=True)
    size = (96, 77, 21)
    deck = deck_box(
        54,
        73,
        18,
        wall=1.8,
        floor=1.6,
        outer_radius=1.8,
        inner_radius=0.4,
        front=(16, 25),
        side=None,
    )
    cup = tray(37, 73, 9, wall=1.8, floor=1.6, outer_radius=1.8)
    shapes = {"deck": deck, "cup": cup}
    instances = {
        "Cards": ("deck", (1, 2, 0)),
        "Tiles": ("cup", (56, 2, 0)),
        "Gems": ("cup", (56, 2, 9)),
    }
    solids = {k: shapes[key].translate(origin) for k, (key, origin) in instances.items()}
    envelopes = {
        k: layout.Box(origin, tuple(round(v, 5) for v in shapes[key].bounding_box()[3:]))
        for k, (key, origin) in instances.items()
    }
    layout.validate(size, envelopes)
    for axis in range(3):
        (out / f"sections_{'XYZ'[axis]}.svg").write_text(
            layout.slices_svg(size, envelopes, axis=axis), encoding="utf8"
        )
    void = layout.largest_void(size, envelopes, minimum=(12, 12, 2))
    validation.check_intersections(solids)
    seal = validation.contact(solids, "Tiles")
    meshes = {}
    grams = {}
    for key, s in shapes.items():
        blob, meshes[key] = mesh.checked_stl(mesh.print_mesh(s))
        (out / f"{key}.stl").write_bytes(blob)
        grams[key] = float(
            mass.estimate(blob, [(2, 4, 0.12)], layer=0.2, line=0.42, density=1.23, min_gap=0.5)[0]
        )
    row, col = plates.layout_tools(meshes, gap=4)
    plate, span, spacing = plates.build_plate(
        "Pocket & tokens",
        meshes,
        row("deck", "cup", "cup"),
        bed=(165, 125),
        gap=4,
        field=(150, 105),
    )
    (out / "trial.3mf").write_bytes(plate)
    review = ReviewProject(
        "Pocket game",
        box=size,
        theme="forest",
        spacing=18,
        subtitle="INSERTKIT / TRAVEL EDITION",
        description="One deck holder and two identical trays. The gems are illustrative.",
    )
    review.add_part("deck", deck, name="Card holder", position=(1, 2, 0), hint="24 cards")
    review.add_part(
        "cup",
        cup,
        name="Token tray",
        position=None,
        quantity=2,
        hint="One tray for tiles and one for gems",
        printing="Open side up",
    )
    review.place("cup", "Tiles", (56, 2, 0))
    review.place("cup", "Gems", (56, 2, 9), layer=1, color="876337")
    review.steps = {
        0: ("Base", "Place the deck and tile tray side by side."),
        1: ("Gems", "Stack the gem tray directly above the tiles."),
    }
    review.add_content(
        "deck", "stack", block(0, 0, 0, 48, 68, 11.52), (3, 2.5, 1.6), color="ead9b8"
    )
    review.add_motion("Gems", distance=22, name="Lift the top tray")
    review.add_table({"deck": (0, 0, 0), "Tiles": (62, 0, 0), "Gems": (107, 0, 0)})
    review.add_section("Through the trays", axis="Y", offset=35)
    review.add_fit_checks(
        clearances=[("deck", "Tiles", "X", 0.8)], supports=[("Tiles", 0.99, "above")]
    )
    review.export_html(out / "review.html")
    if pages is not None:
        review.export_pages(pages)
    (out / "assembly.glb").write_bytes(mesh.glb((k, s, "3b6865") for k, s in solids.items()))
    source = Path(__file__).parent
    counts = reconcile(source / "components.csv", source / "placements.csv")
    if counts["missing"] or counts["excess"]:
        raise ValueError(counts)
    report = {
        "quantity_check": counts,
        "top_clearance_mm": size[2] - max(b.end[2] for b in envelopes.values()),
        "largest_empty_envelope_mm": void.size if void else None,
        "rim_contact": seal.fraction,
        "plate_size": span.tolist(),
        "minimum_spacing": spacing,
        "net_g_estimate": round(sum(grams[key] for key, _ in instances.values()), 2),
    }
    (out / "report.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    return report


if __name__ == "__main__":
    import argparse

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", nargs="?", default="example-output")
    cli.add_argument("--pages", type=Path, help="Also write a standalone site in this directory")
    args = cli.parse_args()
    print(build(args.output, pages=args.pages))
