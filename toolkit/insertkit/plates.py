"""Composed rows, columns and audited 3MF plates. Coordinates refer to print-bed mm."""

import io, zipfile
import xml.etree.ElementTree as ET
from itertools import combinations
from xml.sax.saxutils import escape, quoteattr
import numpy as np

TOL = 1e-4
CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
TYPES = """<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
 <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
 <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>
</Types>"""
RELS = """<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
 <Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>
</Relationships>"""


def layout_tools(meshes, *, gap):
    """Return row, col functions. A trailing * on a mesh ID turns it 90°."""
    if not np.isfinite(gap) or gap < 0:
        raise ValueError("invalid plate gap")

    def part(code):
        turn = code.endswith("*")
        key = code.rstrip("*")
        w, h = meshes[key].extents[:2]
        return (h, w, [(key, turn, 0.0, 0.0)]) if turn else (w, h, [(key, turn, 0.0, 0.0)])

    def group(axis, *items):
        if not items:
            raise ValueError("empty group")
        blocks = [part(t) if isinstance(t, str) else t for t in items]
        extent = [0.0, 0.0]
        extent[1 - axis] = max(t[1 - axis] for t in blocks)
        placed = []
        for block in blocks:
            delta = extent.copy()
            delta[1 - axis] = (extent[1 - axis] - block[1 - axis]) / 2
            placed.extend((k, r, x + delta[0], y + delta[1]) for k, r, x, y in block[2])
            extent[axis] += block[axis] + gap
        extent[axis] -= gap
        return (*extent, placed)

    def row(*items):
        return group(0, *items)

    def col(*items):
        return group(1, *items)

    return row, col


def on_bed(mesh, turn=False):
    t = mesh.copy()
    if turn:
        t.apply_transform(
            np.array([[0, -1, 0, 0], [1, 0, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]], float)
        )
    t.apply_translation(-t.bounds[0])
    return t


def centered(meshes, layout, bed, labels=None):
    """Convert a layout to (unique name, ID, mesh, x, y) records."""
    w, h, items = layout
    x0, y0 = (_size(bed) - [w, h]) / 2
    if labels is not None and len(labels) != len(items):
        raise ValueError("supply one label per instance")
    return [
        (
            labels[i] if labels is not None else f"{k}_{i+1:02d}",
            k,
            on_bed(meshes[k], turn),
            x + x0,
            y + y0,
        )
        for i, (k, turn, x, y) in enumerate(items)
    ]


def _size(size):
    a = np.broadcast_to(np.asarray(size, float), (2,))
    if not np.isfinite(a).all() or np.any(a <= 0):
        raise ValueError("invalid dimensions")
    return a


def encode(title, objects):
    """3MF Core 2015/02, no proprietary extensions or machine settings."""
    if not objects or len({item[0] for item in objects}) != len(objects):
        raise ValueError("require nonempty plate with unique object names")
    parts = [
        f'<?xml version="1.0" encoding="UTF-8"?>\n<model xmlns="{CORE}" unit="millimeter">',
        f'<metadata name="Title">{escape(title)}</metadata><resources>',
    ]
    build = []
    for i, (name, key, t, dx, dy) in enumerate(objects, 1):
        parts.append(f'<object id="{i}" name={quoteattr(name)} type="model"><mesh><vertices>')
        parts.extend(f'<vertex x="{x:.10g}" y="{y:.10g}" z="{z:.10g}"/>' for x, y, z in t.vertices)
        parts.append("</vertices><triangles>")
        parts.extend(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in t.faces)
        parts.append("</triangles></mesh></object>")
        build.append(f'<item objectid="{i}" transform="1 0 0 0 1 0 0 0 1 {dx:.8f} {dy:.8f} 0"/>')
    parts.extend(["</resources><build>", *build, "</build></model>"])
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr("[Content_Types].xml", TYPES)
        z.writestr("_rels/.rels", RELS)
        z.writestr("3D/3dmodel.model", "".join(parts))
    return stream.getvalue()


def audit(blob, objects, *, bed, field=None, gap=0.0, require_center=True):
    """Re-open both the XML package and the final 3MF world-space geometry."""
    import trimesh

    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        if not (z.testzip() is None):
            raise ValueError("3MF: invalid archive checksum")
        xml = {n: ET.fromstring(z.read(n)) for n in z.namelist()}
    path = xml["_rels/.rels"][0].get("Target").lstrip("/")
    model = xml[path]
    if not (model.tag == f"{{{CORE}}}model" and model.get("unit") == "millimeter"):
        raise ValueError("3MF: expected 3MF Core in millimeters")
    ids = {item.get("id"): item.get("name") for item in model.find("{*}resources")}
    items = [ids[item.get("objectid")] for item in model.find("{*}build")]
    if not (len(ids) == len(objects) and items == [r[0] for r in objects]):
        raise ValueError("3MF: object names or counts changed")
    loaded = trimesh.load_scene(io.BytesIO(blob), file_type="3mf", process=False)
    if not (len(loaded.graph.nodes_geometry) == len(objects)):
        raise ValueError("3MF: missing geometry on readback")
    placed = {}
    for node in loaded.graph.nodes_geometry:
        matrix, name = loaded.graph[node]
        body = loaded.geometry[name].copy().apply_transform(matrix)
        if not (body.is_watertight and body.is_volume and body.body_count == 1):
            raise ValueError("3MF: expected closed, single-body geometry")
        if not (body.area_faces.min() > 0 and np.isfinite(body.vertices).all()):
            raise ValueError("3MF: nonfinite or degenerate mesh")
        placed[name] = body
    for name, key, src, x, y in objects:
        body = placed[name]
        if not (np.allclose(body.bounds, src.bounds + [x, y, 0.0], atol=TOL, rtol=0)):
            raise ValueError("3MF: instance bounds or transform changed")
        if not (abs(body.volume - src.volume) < 0.01 and abs(body.bounds[0, 2]) < TOL):
            raise ValueError("3MF: volume changed or object off bed")
    bounds = loaded.bounds
    bed = _size(bed)
    field = bed if field is None else _size(field)
    if (field > bed).any() or not np.isfinite(gap) or gap < 0:
        raise ValueError("invalid field or gap")
    if require_center and not np.allclose(bounds[:, :2].mean(0), bed / 2, atol=TOL, rtol=0):
        raise ValueError("plate not centered")
    if np.any(np.abs(bounds[:, :2] - bed / 2) > field / 2 + TOL):
        raise ValueError("plate exceeds printable field")
    distances = []
    for m, n in combinations(placed.values(), 2):
        x, y = m.bounds[:, :2], n.bounds[:, :2]
        distances.append(max(np.max(x[0] - y[1]), np.max(y[0] - x[1])))
    minimum = min(distances, default=float("inf"))
    if minimum < gap - TOL:
        raise ValueError(f"separation {minimum} below {gap} mm")
    return np.diff(bounds, axis=0)[0], minimum


def build_plate(title, meshes, layout, *, bed, gap, field=None, labels=None):
    """Return verified bytes, occupied XYZ size and minimum AABB separation."""
    objects = centered(meshes, layout, bed, labels)
    blob = encode(title, objects)
    size, distance = audit(blob, objects, bed=bed, field=field, gap=gap)
    return blob, size, distance
