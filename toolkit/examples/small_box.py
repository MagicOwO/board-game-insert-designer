"""Synthetic pocket game. No game files, local settings or network required."""

from pathlib import Path
import sys
import json

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from insertkit import layout, mesh, plates, viewer, validation, mass
from insertkit.containers import tray, deck_box
from insertkit.inventory import reconcile


def build(out):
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
    (out / "review.html").write_text(
        viewer.review_html("Pocket game assembly", solids, levels={"Gems": 1}, spacing=18),
        encoding="utf8",
    )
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
    print(build(sys.argv[1] if len(sys.argv) > 1 else "example-output"))
