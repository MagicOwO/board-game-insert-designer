"""Manufacturing geometry. All arguments are in mm, the datum is the lower corner."""

from math import cos, sin, pi
import numpy as np
from manifold3d import Manifold as Solid, CrossSection as Section, OpType


def union(*parts):
    return Solid.batch_boolean(parts, OpType.Add)


def difference(body, *tools):
    return Solid.batch_boolean([body, *tools], OpType.Subtract)


def rounded_points(x, y, w, d, r, n=8):
    """CCW upright corners, including exact tangencies."""
    if min(w, d) <= 0 or r < 0 or r * 2 > min(w, d) or n < 1:
        raise ValueError("invalid corner radius or size")
    if r == 0:
        return [(x, y), (x + w, y), (x + w, y + d), (x, y + d)]
    arc = []
    for i, (u, v) in enumerate(
        ((x + w - r, y + r), (x + w - r, y + d - r), (x + r, y + d - r), (x + r, y + r))
    ):
        for j in range(n + 1):
            a = pi * 0.5 * (i - 1 + j / n)
            arc.append((round(u + r * cos(a), 8), round(v + r * sin(a), 8)))
    return arc


def block(x, y, z, w, d, h, r=0):
    if min(w, d, h) <= 0:
        raise ValueError("block dimensions must be positive")
    if not r:
        return Solid.cube((w, d, h)).translate((x, y, z))
    return Section([rounded_points(x, y, w, d, r)]).extrude(h).translate((0, 0, z))


def polygon(points):
    p = list(points)
    area = sum(x * v - u * y for (x, y), (u, v) in zip(p, p[1:] + p[:1]))
    return Section([p if area > 0 else p[::-1]])


def extrude_yz(profile, x, width):
    return polygon(profile).extrude(width).transform(((0, 0, 1, x), (1, 0, 0, 0), (0, 1, 0, 0)))


def extrude_xz(profile, y, depth):
    return polygon(profile).extrude(depth).rotate((90, 0, 0)).translate((0, y + depth, 0))


def quadratic(a, b, c, count=9):
    # Quadratic join, excluding the first point.
    return [
        tuple((1 - t) ** 2 * i + 2 * t * (1 - t) * j + t * t * k for i, j, k in zip(a, b, c))
        for t in (u / count for u in range(1, count + 1))
    ]


def flared(center, bottom, top, flat, lip):
    # A short radius near the card plane and chamfered cheek towards the rim.
    if not (0 < flat < lip and top > bottom and (lip - flat) / 2 <= top - bottom):
        raise ValueError("invalid flared opening")
    a = flat / 2
    b = lip / 2
    r = min((b - a) * 0.65, (top - bottom) * 0.33, 2.8)
    cheek = [(a, bottom)]
    cheek += quadratic(cheek[-1], (a + r, bottom), (a + r, bottom + r), 8)
    cheek += [(a + r, top - (b - a - r)), (b, top), (b, top + 4)]
    return [(center + x, z) for x, z in cheek] + [(center - x, z) for x, z in reversed(cheek)]


def rect(x, y, w, d, r=0.0, quality=24):
    if min(w, d) <= 0 or r < 0 or r * 2 >= min(w, d):
        raise ValueError("invalid rounded rectangle")
    if not r:
        return Section.square((w, d)).translate((x, y))
    return (
        Section.square((w - 2 * r, d - 2 * r)).offset(r, quality=quality).translate((x + r, y + r))
    )


def slab(cs, z0, z1):
    return cs.extrude(z1 - z0).translate((0.0, 0.0, z0))


def fuse(solids):
    return union(*solids)


def subtract(body, tools):
    return difference(body, *tools)


def registration_lug(x, y, axis, sign, thickness, length, *, joint, height, overlap=0.4, bevel=0.6):
    """A straight locating tab with a tapered lead-in, attached to a web.

    (x,y) is the start of the exterior-facing edge. The upper edge
    tapers away from the lid. No undercut, friction snap, or thin socket.
    """
    if (
        axis not in ("x", "y")
        or sign not in (-1, 1)
        or not 0 < bevel < min(length, height)
        or min(overlap, thickness) <= 0
    ):
        raise ValueError("invalid lug")
    travel = np.array((sign, 0.0) if axis == "x" else (0.0, sign))
    width = np.array((0.0, thickness) if axis == "x" else (thickness, 0.0))
    pts = []
    for z, low in ((joint - overlap, 0.0), (joint + height - bevel, 0.0), (joint + height, bevel)):
        for along in (low, length):
            for side in (0.0, 1.0):
                p = np.array((x, y)) + travel * along + width * side
                pts.append((*p, z))
    return Solid.hull_points(np.array(pts, dtype=float))


def bore(x, y, z, r, h, *, segments=96):
    # Circumscribed to retain the specified inscribed diameter on the STL facets.
    n = segments
    if r <= 0 or h <= 0 or n < 3:
        raise ValueError("invalid bore")
    return (
        Solid.cylinder(h, r / cos(pi / n), quality=n).rotate((0, 0, 180 / n)).translate((x, y, z))
    )
