"""Axis-aligned *envelope* planning. Dimensions in mm. No solid meshes required."""

from dataclasses import dataclass
from itertools import combinations
from math import isfinite, prod
from xml.sax.saxutils import escape


def _triple(values, positive=False):
    if len(values) != 3 or not all(isfinite(v) and (v > 0 if positive else v >= 0) for v in values):
        raise ValueError(f"invalid XYZ values: {values}")


@dataclass(frozen=True)
class Box:
    origin: tuple[float, float, float]
    size: tuple[float, float, float]

    def __post_init__(self):
        _triple(self.origin)
        _triple(self.size, True)

    @property
    def end(self):
        return tuple(a + b for a, b in zip(self.origin, self.size))

    @property
    def volume(self):
        return prod(self.size)


def chain(length, spans, *, seam, edge):
    """Return total slack, then slack after budgeting both end margins and each seam."""
    spans = list(spans)
    if (
        not spans
        or min(spans) <= 0
        or length <= 0
        or min(edge, seam) < 0
        or not all(map(isfinite, [length, seam, edge, *spans]))
    ):
        raise ValueError("invalid chain or margins")
    slack = length - sum(spans)
    return slack, slack - 2 * edge - (len(spans) - 1) * seam


def validate(size, parts, *, tol=1e-7):
    """Check disjoint outer envelopes. A closed case is ONE envelope here."""
    _triple(size, True)
    if tol < 0 or not isfinite(tol):
        raise ValueError("invalid tolerance")
    for key, p in parts.items():
        if any(a > b + tol for a, b in zip(p.end, size)):
            raise ValueError(f"{key} outside box")
    for (i, p), (j, q) in combinations(parts.items(), 2):
        if all(min(a, b) - max(c, d) > tol for a, b, c, d in zip(p.end, q.end, p.origin, q.origin)):
            raise ValueError(f"overlap: {i} and {j}")


def _empty_xy(xs, ys, blocked):
    """Enumerate maximal rectangles using a variable-width histogram per row."""
    heights = [0] * (len(xs) - 1)
    for j, (y, y1) in enumerate(zip(ys, ys[1:])):
        stack = []
        for i, x in enumerate(xs):
            if i < len(heights):
                heights[i] = 0 if blocked[j][i] else heights[i] + 1
                h = heights[i]
            else:
                h = 0
            left = i
            while stack and stack[-1][1] > h:
                left, rows = stack.pop()
                y0 = ys[j + 1 - rows]
                yield xs[left], y0, x - xs[left], y1 - y0
            if h and (not stack or stack[-1][1] < h):
                stack.append((left, h))


def largest_void(size, parts, *, minimum=(0, 0, 0), open_top=False):
    """Largest empty axis-aligned rectangular prism for a small set of envelopes.

    Minimum dimensions are ordered XYZ. open_top=True means no overlying envelope.
    Include inaccessible spaces, finger allowances and printer margins as blockers.
    The returned box still needs a removal path and wall thickness assessment.
    """
    validate(size, parts, tol=0)
    _triple(minimum)
    xs, ys, zs = [
        sorted({0, m, *(v for p in parts.values() for v in (p.origin[i], p.end[i]))})
        for i, m in enumerate(size)
    ]
    best = None
    for z0 in zs[:-1]:
        blocked = [[False] * (len(xs) - 1) for _ in ys[:-1]]
        for z1 in zs:
            if z1 <= z0:
                continue
            for p in parts.values():
                x, y, z = p.origin
                a, b, c = p.end
                if z >= z1 or c <= z0:
                    continue
                for j in range(ys.index(y), ys.index(b)):
                    for i in range(xs.index(x), xs.index(a)):
                        blocked[j][i] = True
            if z1 - z0 < minimum[2] or (open_top and z1 < size[2]):
                continue
            for x, y, w, d in _empty_xy(xs, ys, blocked):
                if w < minimum[0] or d < minimum[1]:
                    continue
                candidate = Box((x, y, z0), (w, d, z1 - z0))
                if best is None or candidate.volume > best.volume:
                    best = candidate
    return best


def slices_svg(size, parts, *, axis=2):
    """All distinct Z, Y or X intervals, same scale within a sheet. Empty bands retained."""
    validate(size, parts)
    if axis not in (0, 1, 2):
        raise ValueError("axis must be 0,1,2")
    u, v = [i for i in range(3) if i != axis]
    levels = sorted(
        {0, size[axis], *(n for p in parts.values() for n in (p.origin[axis], p.end[axis]))}
    )
    cols = min(len(levels) - 1, 3)
    scale = 420 / max(size[u], size[v])
    dw, dh = scale * size[u] + 46, scale * size[v] + 84
    palette = ["#275453", "#84532e", "#395571", "#783f40", "#436352"]
    bands = []
    for i, (lo, hi) in enumerate(zip(levels, levels[1:])):
        bands.append(
            f'<g transform="translate({23+i%cols*dw} {52+i//cols*dh})"><text y="-16">{"XYZ"[axis]} {lo:g}–{hi:g} mm</text><rect width="{size[u]*scale}" height="{size[v]*scale}" fill="#ebeadf" stroke="#3d5351"/>'
        )
        for idx, (key, p) in enumerate(parts.items()):
            if not p.origin[axis] <= (lo + hi) / 2 < p.end[axis]:
                continue
            x, y = p.origin[u] * scale, p.origin[v] * scale
            w, h = p.size[u] * scale, p.size[v] * scale
            if v == 2:
                y = size[v] * scale - y - h
            label = escape(str(key))
            font = min(15, h * 0.36, w / (len(str(key)) + 1))
            bands.append(
                f'<g><title>{label} {p.size}</title><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{palette[idx%len(palette)]}" stroke="white"/><text fill="white" text-anchor="middle" x="{x+w/2}" y="{y+h/2}" font-size="{font}">{label}</text>'
            )
            if h > 42 and w > 85:
                bands.append(
                    f'<text x="{x+w/2}" y="{y+h/2+16}" text-anchor="middle" font-size="11" fill="white">{p.size[u]:g} × {p.size[v]:g}</text>'
                )
            bands.append("</g>")
        bands.append("</g>")
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {cols*dw} {((len(levels)-2)//cols+1)*dh}" font-family="sans-serif">'
        + "".join(bands)
        + "</svg>"
    )
