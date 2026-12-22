"""Solid collision and horizontal contact. These are not physical load tests."""

import numpy as np
import manifold3d as m
from shapely.geometry import Polygon
from shapely.ops import unary_union
from dataclasses import dataclass


def hits(a, b, epsilon=0.0):
    lo, hi = np.asarray(a.bounding_box()).reshape(2, 3)
    s, t = np.asarray(b.bounding_box()).reshape(2, 3)
    return (np.minimum(hi, t) - np.maximum(lo, s)).min() > epsilon


def compare(a, b):
    if not hits(a, b):
        return 0.0
    c = a ^ b
    if c.status() != m.Error.NoError:
        raise ValueError(c.status())
    return max(0.0, c.volume())


def check_intersections(solids, *, volume_tol=1e-4, box_tol=0.0):
    """Check a mapping of keys to solids, returning count of broad-phase candidates."""
    if not np.isfinite([volume_tol, box_tol]).all() or min(volume_tol, box_tol) < 0:
        raise ValueError("negative tolerance")
    keys = list(solids)
    if not keys:
        return 0
    bb = np.array([solids[k].bounding_box() for k in keys])
    if not np.isfinite(bb).all() or np.any(bb[:, 3:] <= bb[:, :3]):
        raise ValueError("invalid input bounds")
    count = 0
    for i, key in enumerate(keys):
        rest = bb[i + 1 :]
        overlap = np.minimum(bb[i, 3:], rest[:, 3:]) - np.maximum(bb[i, :3], rest[:, :3])
        for n in np.flatnonzero(overlap.min(axis=1) > box_tol):
            other = keys[i + 1 + n]
            count += 1
            v = compare(solids[key], solids[other])
            if v > 0 and v >= volume_tol:
                raise ValueError(f"{key} overlaps {other} by {v:.8g} mm³")
    return count


def section_at(g, z):
    x = Polygon()
    for c in g.slice(z).to_polygons():
        x = x.symmetric_difference(Polygon(c).buffer(0))
    return x


@dataclass(frozen=True)
class Contact:
    z: float
    reference: float
    covered: float
    centered: bool

    @property
    def fraction(self):
        return self.covered / self.reference


def contact(solids, key, *, below=False, region=None, epsilon=0.001):
    """Sample a top or bottom interface; region may be an independent seal footprint."""
    if epsilon <= 0:
        raise ValueError("need positive slice offset")
    obj = solids[key]
    z = obj.bounding_box()[2 if below else 5]
    dz = -epsilon if below else epsilon
    g = section_at(obj, z - dz) if region is None else region
    if g.area <= 0:
        raise ValueError("empty reference area")
    w = unary_union(
        [
            section_at(v, z + dz)
            for k, v in solids.items()
            if k != key and v.bounding_box()[2] < z + dz < v.bounding_box()[-1]
        ]
    )
    supp = g.intersection(w)
    return Contact(z, g.area, supp.area, bool(supp.convex_hull.covers(g.centroid)))
