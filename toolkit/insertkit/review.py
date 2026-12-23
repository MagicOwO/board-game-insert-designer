"""Configuration-driven, self-contained assembly reviews. All dimensions in mm."""

import base64
from copy import deepcopy
from html import escape
from itertools import combinations
from pathlib import Path
import re

import numpy as np
from . import viewer, validation

I = [1, 0, 0, 0, 1, 0, 0, 0, 1]
THEMES = {
    "desert": ("182e31", "f3efe7", "205450", "954223", "efbb77"),
    "forest": ("163b32", "eef4ed", "236249", "85442c", "c8e999"),
    "ocean": ("162f4b", "edf3fa", "245c84", "82412d", "8cdffa"),
}
PALETTE = ("376860", "bb834f", "425a6d", "944f40", "69547f")


def _vec(v, n=3):
    values = np.asarray(v, dtype=float).flatten()
    if len(values) != n or not np.isfinite(values).all():
        raise ValueError(f"Expected {n} finite coordinates")
    return values.tolist()


def _key(value):
    if (
        not isinstance(value, str)
        or not value.strip()
        or value in {"__proto__", "constructor", "prototype"}
    ):
        raise ValueError("Use a nonempty, unique ID")
    return value


def _color(value):
    if not re.fullmatch("[0-9a-fA-F]{6}", value):
        raise ValueError("Use six hex digits")
    return value


def _axis(axis):
    if isinstance(axis, str):
        if axis.upper() not in ("X", "Y", "Z"):
            raise ValueError(axis)
        axis = I[3 * "XYZ".index(axis.upper()) :][:3]
    v = np.array(_vec(axis))
    if not np.linalg.norm(v):
        raise ValueError("Zero motion axis")
    return (v / np.linalg.norm(v)).tolist()


def node(key, xyz=(0, 0, 0), *, id=None, rotation=I, color=None, scale=None, **settings):
    """Place a mesh. Rotation is a row-major matrix. Scale precedes rotation."""
    row = dict(k=_key(key), t=_vec(xyz), id=_key(id or key), **settings)
    r = _vec(rotation, 9)
    matrix = np.asarray(r).reshape(3, 3)
    if not np.allclose(matrix @ matrix.T, np.eye(3), atol=1e-6) or np.linalg.det(matrix) < 0:
        raise ValueError("Use a proper rotation matrix")
    if r != I:
        row["r"] = r
    if scale is not None:
        row["scale"] = _vec(scale)
        if min(row["scale"]) <= 0:
            raise ValueError("Scale must be positive")
    if color:
        row["c"] = _color(color)
    return row


def motion(axis="Z", *, type="translate", pivot=(0, 0, 0)):
    """A unit translation or a rotation about an assembly-space pivot."""
    if type not in ("translate", "rotate"):
        raise ValueError(type)
    return dict(type=type, axis=_axis(axis), pivot=_vec(pivot))


def scene(nodes, *, title="", summary="", measure="", detail="", angle=(-25, 45), **options):
    """One camera and a list of nodes. Optional controls follow the supplied data."""
    return dict(
        nodes=list(nodes),
        title=title,
        summary=summary,
        measure=measure,
        detail=detail,
        angle=_vec(angle, 2),
        **options,
    )


def _link(href):
    if not re.fullmatch(r"https://[^\s<>]+|[a-zA-Z0-9_./#-]+", href) or href.startswith(
        ("//", "/")
    ):
        raise ValueError(f"Unsafe review link {href!r}")
    return escape(href, quote=True)


class ReviewProject:
    """Reusable scene builder. Local geometry is separate from packed instances."""

    def __init__(
        self,
        title,
        box=None,
        *,
        theme="desert",
        subtitle="INSERTKIT / ASSEMBLY",
        spacing=50,
        description="",
        link=None,
    ):
        self.title = title
        self.box = _vec(box) if box is not None else None
        if self.box and min(self.box) <= 0:
            raise ValueError("Box spans must be positive")
        if not np.isfinite(spacing) or spacing < 0:
            raise ValueError("Invalid layer spacing")
        self.theme = THEMES[theme] if isinstance(theme, str) else tuple(map(_color, theme))
        if len(self.theme) != 5:
            raise ValueError("Expected five theme colors")
        self.subtitle, self.spacing, self.description, self.link = (
            subtitle,
            spacing,
            description,
            link,
        )
        self.solids = {}
        self.meshes = {}
        self.parts = {}
        self.instances = {}
        self.views = {}
        self.tags = {}
        self.steps = {}
        self.chips = []
        self.text = {}
        self.files = {}
        self.resources = []
        self.start = None
        self.fallback = None
        self._auto = True
        self._cuts = 0

    def add_mesh(self, key, model):
        if _key(key) in self.meshes:
            raise ValueError(f"Duplicate mesh: {key}")
        self.meshes[key] = viewer.encode_mesh(model)
        self.solids[key] = model
        return key

    def add_part(
        self,
        id,
        model,
        *,
        name=None,
        position=(0, 0, 0),
        layer=0,
        color=None,
        hint="",
        printing="",
        notes="",
        quantity=None,
        rotation=I,
        **extra,
    ):
        """Register a part and optionally its first instance. Use position=None for catalog only."""
        if quantity is not None and (type(quantity) != int or quantity < 1):
            raise ValueError("Quantity must be a positive integer")
        key = self.add_mesh(id, model)
        b = np.array(model.bounding_box()).reshape(2, 3)
        size = " × ".join(f"{v:.4f}".rstrip("0").rstrip(".") for v in b[1] - b[0])
        self.parts[key] = dict(
            name=name or key,
            color=_color(color or PALETTE[len(self.parts) % len(PALETTE)]),
            hint=hint,
            printing=printing,
            notes=notes,
            qty=quantity,
            size=size,
            vol=round(model.volume() / 1000, 3),
            **extra,
        )
        if position is not None:
            self.place(key, key, position, layer=layer, rotation=rotation)
        return key

    def place(self, key, id, position, *, layer=0, rotation=I, color=None, **options):
        if "fit" in self.views:
            raise ValueError("Finalize the assembly before adding fit checks")
        if key not in self.meshes:
            raise KeyError(key)
        if id in self.instances:
            raise ValueError(f"Duplicate instance: {id}")
        if type(layer) != int or layer < 0:
            raise ValueError("Invalid layer")
        self.instances[id] = node(
            key, position, id=id, rotation=rotation, color=color, layer=layer, **options
        )
        return id

    def add_content(self, part, key, model, position=(0, 0, 0), *, color="d39e54", **options):
        """Attach a local load to all copies of a part. Reuse registered meshes with model=None."""
        if model is not None:
            self.add_mesh(key, model)
        if key not in self.meshes:
            raise KeyError(key)
        self.parts[part].setdefault("children", []).append(
            node(key, position, color=color, **options)
        )

    def set_view(self, key, label, *variants):
        if not re.fullmatch("[A-Za-z][A-Za-z0-9_]*", _key(key)) or not variants:
            raise ValueError("Use a URL-safe view ID and at least one scene")
        self.views[key] = dict(label=label, variants=list(variants))

    def _append(self, key, label, variant):
        self.views.setdefault(key, dict(label=label, variants=[]))["variants"].append(variant)

    def set_layouts(self, *, start, fallback="spread"):
        """Use explicitly authored scenes instead of generating the default view set."""
        self._auto = False
        self.start, self.fallback = start, fallback

    def _world(self):
        result = {}
        for key, n in self.instances.items():
            r = np.reshape(n.get("r", I), (3, 3)) @ np.diag(n.get("scale", [1] * 3))
            result[key] = self.solids[n["k"]].transform(np.c_[r, n["t"]])
        return result

    def add_motion(
        self,
        target,
        *,
        axis="Z",
        distance,
        type="translate",
        pivot=(0, 0, 0),
        name=None,
        include=None,
        initial=None,
    ):
        """Move one packed instance and its contents. Use degrees for a hinge."""
        m = motion(axis, type=type, pivot=pivot)
        if distance <= 0 or not np.isfinite(distance):
            raise ValueError("Invalid travel")
        rows = [
            self.instances[i].copy() for i in (include if include is not None else self.instances)
        ]
        moving = next((n for n in rows if n["id"] == target), None)
        if moving is None:
            raise KeyError(target)
        moving["motion"] = m
        self._append(
            "motion",
            "Motion",
            scene(
                rows,
                title=name or target,
                choice=name or target,
                key=moving["k"],
                max=distance,
                initial=distance / 2 if initial is None else initial,
                unit="°" if type == "rotate" else "mm",
                verb="Angle" if type == "rotate" else "Travel",
                summary="Drag the slider to inspect travel. Check clearances separately.",
            ),
        )

    def add_section(self, name, *, axis="X", offset=None, keep_positive=True, include=None):
        """Clip placed solids at a world-space coordinate, keeping one half."""
        normal = np.array(_axis(axis))
        shapes = self._world()
        selected = list(shapes if include is None else include)
        if offset is None:
            bounds = np.array([shapes[k].bounding_box() for k in selected]).reshape(-1, 2, 3)
            center = (bounds[:, 0].min(0) + bounds[:, 1].max(0)) / 2
            offset = float(center @ normal)
        sign = 1 if keep_positive else -1
        rows = []
        for k in selected:
            visible = shapes[k].trim_by_plane(tuple(sign * normal), sign * float(offset))
            if visible.is_empty():
                continue
            self._cuts += 1
            n = self.instances[k]
            owner = n["k"]
            mesh = self.add_mesh(f"_slice{self._cuts}", visible)
            rows.append(
                node(
                    mesh,
                    id=k,
                    owner=owner,
                    color=n.get("c") or self.parts.get(owner, {}).get("color", "a89783"),
                )
            )
        if not rows:
            raise ValueError("Section misses the selected solids")
        camera = -sign * normal
        angle = (np.degrees(np.arctan2(-camera[0], camera[1])), np.degrees(np.arcsin(camera[2])))
        self._append(
            "cut",
            "Sections",
            scene(
                rows,
                title=name,
                choice=name,
                angle=angle,
                measure=f"Cut at {offset:g} mm",
                summary="Rotate to inspect the cut faces.",
            ),
        )

    def add_table(self, positions, *, name="Table setup"):
        """Map packed instance IDs to tabletop positions or full node overrides."""
        rows = []
        for key, pose in positions.items():
            n = self.instances[key].copy()
            n.pop("r", None)
            n.update(pose if isinstance(pose, dict) else {"t": _vec(pose)})
            rows.append(n)
        self.set_view("desk", "Tabletop", scene(rows, title=name, loaded=True))

    def add_fit_checks(self, *, clearances=(), supports=(), volume_tol=1e-4):
        """Check solid intersections, selected envelope gaps and horizontal contacts.

        Clearances are (first, second, axis, required_mm). Supports are
        (instance, minimum_fraction[, "below" or "above"]). A minimum of
        None reports area without imposing a threshold. Only static poses count.
        """
        world = self._world()
        if not world or not np.isfinite(volume_tol) or volume_tol < 0:
            raise ValueError("Invalid fit input")
        if "fit" in self.views:
            raise ValueError("Add fit checks once after finalizing the assembly")
        checks = []
        hits = set()

        def record(ids, passed, title, metric, summary, patch=None):
            rows = [
                dict(
                    self.instances[k],
                    c=("327c72" if passed is None or passed else "bb5536") if i == 0 else "4a798e",
                )
                for i, k in enumerate(ids)
            ]
            if patch is not None and not patch.is_empty():
                mesh = self.add_mesh(f"_patch{len(checks)}", patch)
                rows.append(node(mesh, id="Region", owner=rows[0]["k"], c="ffb600", marker=True))
            checks.append(
                scene(
                    rows,
                    title=title,
                    choice=("Area " if passed is None else "OK " if passed else "Check ")
                    + " / ".join(ids[:1] if title.endswith("contact") else ids),
                    passed=None if passed is None else bool(passed),
                    measure=metric,
                    summary=summary,
                    detail=" / ".join(ids),
                )
            )

        for a, b in combinations(world, 2):
            volume = validation.compare(world[a], world[b])
            if volume > 0 and volume >= volume_tol:
                hits.update([a, b])
                record(
                    [a, b],
                    False,
                    "Solid intersection",
                    f"{volume:.5g} mm³",
                    "Isolate the gold region to see the overlapping volume.",
                    world[a] ^ world[b],
                )
        for a, b, axis, minimum in clearances:
            n = _axis(axis)
            if max(map(abs, n)) != 1 or minimum < 0 or not np.isfinite(minimum):
                raise ValueError("Invalid clearance")
            i = int(np.argmax(np.abs(n)))
            aa, bb = world[a].bounding_box(), world[b].bounding_box()
            gap = max(aa[i] - bb[i + 3], bb[i] - aa[i + 3])
            patch = None
            if gap > 1e-7:
                from .geometry import block

                lo = np.maximum(aa[:3], bb[:3])
                hi = np.minimum(aa[3:], bb[3:])
                lo[i], hi[i] = float(hi[i]), float(lo[i])
                if np.all(hi - lo > 1e-7):
                    patch = block(*lo, *(hi - lo))
            record(
                [a, b],
                gap + 1e-7 >= minimum,
                "Envelope clearance",
                f"{'XYZ'[i]} gap {gap:.4g} mm",
                f"Target ≥ {minimum:g} mm between projected bounds. A negative gap means the projections overlap.",
                patch,
            )
        for key, minimum, *side in supports:
            if side not in ([], ["below"], ["above"]):
                raise ValueError("Invalid interface side")
            above = side == ["above"]
            reference_only = minimum is None
            if reference_only:
                minimum = 0
            if not 0 <= minimum <= 1:
                raise ValueError("Invalid minimum contact")
            c = validation.contact(world, key, below=not above)
            z = c.z
            dz = 0.001 if above else -0.001
            near = [
                k
                for k, g in world.items()
                if k != key and g.bounding_box()[2] < z + dz < g.bounding_box()[5]
            ]
            from shapely.ops import unary_union

            floor = validation.section_at(world[key], z - dz)
            below = [(k, validation.section_at(world[k], z + dz)) for k in near]
            missing = floor.difference(unary_union([s for _, s in below]))
            patch = None
            if missing.area > 1e-6:
                import manifold3d as m

                contours = []
                for polygon in getattr(missing, "geoms", [missing]):
                    if polygon.geom_type == "Polygon":
                        from shapely.geometry.polygon import orient

                        polygon = orient(polygon, sign=1.0)
                        contours.extend(
                            [list(r.coords)[:-1] for r in [polygon.exterior, *polygon.interiors]]
                        )
                if contours:
                    patch = (
                        m.CrossSection(contours)
                        .extrude(0.12)
                        .translate((0, 0, z if above else z - 0.12))
                    )
            required = "" if reference_only else f"Minimum {minimum:.1%}. "
            record(
                [key] + [k for k, s in below if floor.intersection(s).area > 0],
                None if reference_only else c.fraction + 1e-7 >= minimum,
                "Rim contact" if above else "Bottom contact",
                f"{c.fraction:.1%} contact",
                required
                + "Gold marks gaps at the interface. Contact area does not predict strength.",
                patch,
            )
        total = len(world) * (len(world) - 1) // 2
        base = [
            dict(n, c="cd4b32" if n["id"] in hits else "60817f") for n in self.instances.values()
        ]
        failed = sum(v["passed"] is False for v in checks)
        summary = scene(
            base,
            title="Fit check",
            choice="Summary",
            outline=True,
            measure=f"{total} {'pair' if total==1 else 'pairs'} · {failed} flagged",
            passed=failed == 0,
            summary=f"{len(world)} packed objects. Red identifies intersecting solids. Checks exclude illustrative contents and moving poses.",
            detail=f"Intersection threshold {volume_tol:g} mm³. Verify tolerances on a physical print.",
        )
        self.set_view("fit", "Fit check", summary, *checks)
        return [
            dict(title=c["title"], passed=c["passed"], detail=c["detail"], measure=c["measure"])
            for c in [summary, *checks]
        ]

    def _defaults(self):
        rows = list(self.instances.values())
        if not rows:
            raise ValueError("Place at least one instance")
        levels = sorted({n["layer"] for n in rows})
        stages = []
        for i, l in enumerate(levels):
            title, description = self.steps.get(
                l, (f"Layer {i+1}", f"Show the first {i+1} layers.")
            )
            stages.append(dict(level=l, label=title, summary=description))
        dimension = " × ".join(f"{x:g}" for x in self.box) + " mm" if self.box else ""
        views = {}

        def add(id, label, view):
            views[id] = dict(label=label, variants=[view])

        add(
            "open",
            "Assembly",
            scene(
                rows,
                title=self.title,
                outline=True,
                measure=dimension,
                loaded=True,
                summary="Drag to rotate. Double-click a part to inspect it.",
            ),
        )
        if len(levels) > 1:
            add(
                "pack",
                "Pack",
                scene(
                    rows, title="Packing sequence", steps=stages, outline=True, measure=dimension
                ),
            )
            if self.spacing:
                pieces = [dict(n, travel=[0, 0, levels.index(n["layer"])]) for n in rows]
                add(
                    "explode",
                    "Explode",
                    scene(
                        pieces,
                        title="Exploded assembly",
                        max=self.spacing,
                        initial=self.spacing / 2,
                        angle=(-27, 22),
                        verb="Gap",
                        summary="Move the slider to separate the layers.",
                    ),
                )
        # Pack the local part envelopes in a grid, including repeated copies.
        flat = [n for n in rows if not n.get("board")]
        if flat:
            bounds = [np.array(self.solids[n["k"]].bounding_box()).reshape(2, 3) for n in flat]
            cell = np.max([b[1] - b[0] for b in bounds], axis=0) + 6
            cols = max(1, int(np.ceil(np.sqrt(len(flat) * cell[1] / cell[0]))))
            laid = []
            for i, (n, b) in enumerate(zip(flat, bounds)):
                xyz = cell * [i % cols, i // cols, 0] - b[0]
                laid.append(node(n["k"], xyz, id=n["id"], color=n.get("c")))
            add(
                "spread",
                "All parts",
                scene(laid, title="All parts", angle=(-9, 62), measure=f"{len(flat)} instances"),
            )
        views.update(self.views)
        return views

    def data(self):
        if not self.parts:
            raise ValueError("Empty catalog")
        parts = deepcopy(self.parts)
        for key, p in parts.items():
            count = sum(n["k"] == key for n in self.instances.values())
            if p["qty"] is not None and count and p["qty"] != count:
                raise ValueError(f"Place every copy of {key} individually")
            p["qty"] = p["qty"] or count or 1
        views = deepcopy(self._defaults() if self._auto else self.views)
        if "part" not in views:
            views["part"] = dict(
                label="Inspect",
                variants=[
                    scene([], title="Part inspector", summary="Choose a part to inspect it.")
                ],
            )
        for key, v in views.items():
            if not re.fullmatch("[A-Za-z][A-Za-z0-9_]*", _key(key)):
                raise ValueError("Invalid navigation ID")
            for spec in v["variants"]:
                if key != "part" and not spec["nodes"]:
                    raise ValueError(f"Empty scene {key}")
                if "max" in spec and not 0 <= spec.get("initial", 0) <= spec["max"]:
                    raise ValueError("Travel out of range")
                for n in spec["nodes"]:
                    if n["k"] not in self.meshes:
                        raise KeyError(n["k"])
                    if "c" in n:
                        _color(n["c"])
                    for child in n.get("children", []):
                        if child["k"] not in self.meshes:
                            raise KeyError(child["k"])
                if spec.get("steps") and not any(
                    n.get("layer", 0) <= spec["steps"][0]["level"] for n in spec["nodes"]
                ):
                    raise ValueError("First step is empty")
                spec.setdefault(
                    "key",
                    next(
                        (
                            n.get("owner", n["k"])
                            for n in spec["nodes"]
                            if n.get("owner", n["k"]) in parts
                        ),
                        next(iter(parts)),
                    ),
                )
                if spec["key"] not in parts:
                    raise KeyError(spec["key"])
        for part in parts.values():
            for n in part.get("children", []):
                if n["k"] not in self.meshes:
                    raise KeyError(n["k"])
        start = self.start or next(iter(views))
        fallback = self.fallback or ("spread" if "spread" in views else start)
        if start not in views or fallback not in views:
            raise ValueError("Unknown initial view")
        if start == "part" or fallback == "part":
            raise ValueError("Provide a non-inspector view")
        for chip in self.chips:
            if chip[0] not in parts:
                raise KeyError(chip[0])
        if any(n.get("board") for n in self.instances.values()) and all(
            n.get("board") for n in self.instances.values()
        ):
            raise ValueError("At least one printable instance is required")
        files = {k: v for k, v in self.files.items() if _link(v)}
        return dict(
            meshes=self.meshes,
            parts=parts,
            instances=self.instances,
            views=views,
            start=start,
            fallback=fallback,
            tags=self.tags,
            box=self.box,
            files=files,
            text=self.text,
            chips=self.chips or [[k, p["name"]] for k, p in parts.items()],
        )

    def engine(self):
        return viewer.scene_json(self.data()), viewer.renderer(
            (viewer.ASSETS / "assembly.js").read_text(encoding="utf8")
        )

    def html(self, *, poster=None):
        raw, engine = self.engine()
        import json

        data = json.loads(raw)
        template = (viewer.ASSETS / "assembly.html").read_text(encoding="utf8")
        script = (viewer.ASSETS / "assembly_controls.js").read_text(encoding="utf8")
        nav = "".join(
            f'<button data-mode="{key}">{escape(item["label"])}</button>\n'
            for key, item in data["views"].items()
        )
        link = (
            "" if not self.link else f'<a href="{_link(self.link[1])}">{escape(self.link[0])}</a>'
        )
        image = (
            'src="data:image/png;base64,' + base64.b64encode(poster).decode() + '"'
            if poster
            else "hidden"
        )
        resources = ""
        if self.resources:
            anchors = "".join(
                f'<a href="{_link(url)}">{escape(label)}</a>' for label, url in self.resources
            )
            resources = f'<section id="more"><h2>{escape(self.text.get("resources","Files"))}</h2><div class="files">{anchors}</div><p>{escape(self.text.get("warning",""))}</p><a href="#top">{escape(self.text.get("return","Back to viewer"))}</a></section>'
        fields = dict(
            RESOURCES=resources,
            TITLE=escape(self.title),
            SUBTITLE=escape(self.subtitle),
            LINK=link,
            NAV=nav,
            IMAGE=image,
            ABOUT="".join(f"<p>{escape(p)}</p>" for p in self.description.splitlines()),
            THEME="".join(
                f"--{name}:#{val};"
                for name, val in zip(["fg", "bg", "teal", "red", "gold"], self.theme)
            ),
        )
        # Escape data in the correct context, using one substitution pass per language.
        page = viewer.bundle(template, raw, engine, script)
        # Only the template prefix contains markup slots. Never expand tokens inside user JSON.
        head, rest = page.split("<script>", 1)
        if self.text.get("static"):
            head = re.sub(
                r'(?<=>)([^<]+)(?=<)|(?<=aria-label=")([^"]+)(?=")',
                lambda m: (
                    escape(self.text["static"].get(m[0].strip(), m[0]))
                    if m[0].strip() in self.text["static"]
                    else m[0]
                ),
                head,
            )
        return re.sub(r"@@([A-Z]+)@@", lambda m: fields[m[1]], head) + "<script>" + rest

    def export_html(self, path, **kwargs):
        path = Path(path)
        page = self.html(**kwargs)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(page.encode("utf8"))
        return path

    def export_pages(self, directory, **kwargs):
        """Prepare a static site locally. Hosting and access policy stay with the caller."""
        if self.files or self.resources:
            raise ValueError("Remove local downloads before creating a public demo")
        path = self.export_html(Path(directory) / "index.html", **kwargs)
        (path.parent / ".nojekyll").touch()
        return path
