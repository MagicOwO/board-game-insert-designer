"""Bundle geometry and a caller-defined scene into an offline CPU renderer."""

import base64, json
from pathlib import Path
import numpy as np
from .mesh import raw
from .validation import check_intersections

ASSETS = Path(__file__).parent


def renderer(scene_js):
    """Inject a trusted function makeScene(options) between decode and render."""
    return (
        (ASSETS / "decode.js").read_text(encoding="utf8")
        + scene_js
        + (ASSETS / "raster.js").read_text(encoding="utf8")
    )


def encode_mesh(solid):
    v, f = raw(solid)
    if len(v) > 65536 or not len(f):
        raise ValueError("viewer needs a nonempty mesh with at most 65536 vertices")
    return [base64.b64encode(arr.tobytes()).decode("ascii") for arr in (v, f.astype("<u2"))]


def scene_json(db):
    return json.dumps(db, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace(
        "<", r"\u003c"
    )


def bundle(template, data, engine, app, poster=None):
    for token in ("/*DATA*/", "/*ENGINE*/", "/*APP*/"):
        if template.count(token) != 1:
            raise ValueError(f"need exactly one {token}")
    # Substitute the JSON last so label contents never expand as template code.
    if poster is not None:
        template = template.replace(
            "@@fallback@@", "data:image/png;base64," + base64.b64encode(poster).decode("ascii")
        )
    return (
        template.replace("/*ENGINE*/", engine)
        .replace("/*APP*/", app)
        .replace("/*DATA*/", "const DB=" + data + ";")
    )


def run_engine(data, engine):
    from py_mini_racer import MiniRacer

    ctx = MiniRacer()
    ctx.eval("const DB=" + data + ";\n" + engine)
    return ctx


def preview(c, options, angle, elevation, width, height):
    from PIL import Image

    if min(width, height) <= 0:
        raise ValueError("invalid image dimensions")
    c.eval("globalThis.test=compile(" + scene_json(options) + ");")
    c.eval(
        f"globalThis.view={{yaw:{angle},elev:{elevation},zoom:fit(test,{width},{height},{angle},{elevation})}};"
    )
    c.eval(f"globalThis.out=render(test,{width},{height},view);")
    image = Image.frombytes("RGBA", (width, height), bytes(c.eval("out.pixels.buffer")))
    if not image.getbbox():
        raise ValueError("empty scene")
    return image


def check_scene(rows, shapes, **tolerances):
    solids = {}
    for i, row in enumerate(rows):
        rot = np.array(row["r"]).reshape(3, 3) @ np.diag(row.get("scale") or [1, 1, 1])
        solids[i, row["id"]] = shapes[row["k"]].transform(np.c_[rot, row["t"]])
    return check_intersections(solids, **tolerances)


def review_scene(title, objects, *, levels=None, colors=None, spacing=50):
    """Return (JSON, JS) for placed solids in assembly space, keyed by display name."""
    import re

    levels = levels or {}
    colors = colors or {}
    if not objects or not isinstance(spacing, int) or spacing < 0:
        raise ValueError("need solids and a nonnegative integer spacing")
    if (set(levels) | set(colors)) - set(objects):
        raise KeyError("unknown part")
    parts = []
    geo = {}
    palette = ("376860", "bb834f", "425a6d", "944f40")
    for i, (label, solid) in enumerate(objects.items()):
        if not isinstance(label, str) or not label.strip():
            raise ValueError("empty ID")
        level = levels.get(label, 0)
        color = colors.get(label, palette[i % len(palette)])
        if type(level) != int or level < 0 or not re.fullmatch("[0-9A-Fa-f]{6}", color):
            raise ValueError("levels must be nonnegative integers, colors six hex digits")
        key = f"p{i}"
        parts.append(dict(id=label, k=key, color=color, level=level))
        geo[key] = encode_mesh(solid)
    data = scene_json(dict(title=title, parts=parts, meshes=geo, spacing=spacing))
    return data, renderer((ASSETS / "scene.js").read_text(encoding="utf8"))


def review_html(title, objects, **options):
    """Self-contained HTML with orbit, zoom, individual parts and exploded levels."""
    data, engine = review_scene(title, objects, **options)
    return bundle(
        (ASSETS / "review.html").read_text(encoding="utf8"),
        data,
        engine,
        (ASSETS / "controls.js").read_text(encoding="utf8"),
    )
