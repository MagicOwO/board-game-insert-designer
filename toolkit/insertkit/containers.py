"""Reusable printable modules and cutters. The caller owns clearances and dimensions."""

from math import cos, sin, sqrt, pi
from manifold3d import Manifold as Solid
from .geometry import (
    slab,
    fuse,
    subtract,
    block,
    rect,
    rounded_points,
    extrude_yz,
    extrude_xz,
    flared,
)


def tray(width, depth, height, *, wall, floor, inside_depth=None, outer_radius=0, inner_radius=0):
    """Open tray with constant inset. Input is OUTER size."""
    if wall <= 0 or not 0 < floor < height or 2 * wall >= min(width, depth):
        raise ValueError("wall or floor consumes the cavity")
    inside_depth = depth - 2 * wall if inside_depth is None else inside_depth
    if not 0 < inside_depth <= depth - 2 * wall:
        raise ValueError("invalid deck depth")
    if outer_radius > wall + inner_radius:
        raise ValueError("corner can cut into the wall")
    outer = rect(0, 0, width, depth, outer_radius, 40).extrude(height)
    pocket = rect(wall, wall, width - 2 * wall, inside_depth, inner_radius, 40)
    return outer - pocket.extrude(height).translate((0, 0, floor))


def deck_box(
    width,
    depth,
    height,
    *,
    wall,
    floor,
    outer_radius,
    inner_radius,
    front,
    side,
    inside_depth=None,
    guides=()
):
    """Flat-bottom tray. Front=(flat,lip), side=(sill Z,flat,lip), or None."""
    body = tray(
        width,
        depth,
        height,
        wall=wall,
        floor=floor,
        outer_radius=outer_radius,
        inner_radius=inner_radius,
        inside_depth=inside_depth,
    )
    for x, y, w, d in guides:
        if x < 0 or y < 0 or x + w > width or y + d > depth:
            raise ValueError("guide projects outside shell")
        body += block(x, y, floor, w, d, height - floor)
    if front:
        if front[1] >= width - 2 * wall:
            raise ValueError("front cut consumes corners")
        # Pass through the entire end even if a shorter cavity leaves a thick end wall.
        end_wall = wall if inside_depth is None else depth - wall - inside_depth
        cut_depth = min(max(wall + 1.5, end_wall + 0.1), depth - wall)
        body -= extrude_xz(
            flared(width / 2, floor, height, *front), depth - cut_depth, cut_depth + 1.5
        )
    if side:
        z, flat, lip = side
        if (
            z < floor
            or lip >= depth - 2 * wall
            or (inside_depth and (depth + lip) / 2 > wall + inside_depth)
        ):
            raise ValueError("side cut exceeds wall")
        body -= extrude_yz(flared(depth / 2, z, height, flat, lip), -1, width + 2)
    return body


def display_rail(length, width, height, *, slot, depth, flare, bevel):
    """A straight unbroken slot along X. Both ends are open."""
    if not (
        0 < slot
        and 0 < flare < depth < height
        and 0 <= bevel < height
        and length > 0
        and slot + 2 * (bevel + flare) < width
    ):
        raise ValueError("invalid display groove")
    a, b = (width - slot) / 2, (width + slot) / 2
    return extrude_yz(
        [
            (0, 0),
            (width, 0),
            (width, height - bevel),
            (width - bevel, height),
            (b + flare, height),
            (b, height - flare),
            (b, height - depth),
            (a, height - depth),
            (a, height - flare),
            (a - flare, height),
            (bevel, height),
            (0, height - bevel),
        ],
        0,
        length,
    )


def scoop_tool(x, y, w, d, back, front, *, floor, depth, side, corner):
    # Each section is convex. The profile opens monotonically going up, so the
    # straight outside and sweeping inside faces can be printed without support.
    if min(side, back, front) < 0 or max(side, back, front) > depth or depth <= 0:
        raise ValueError("fillets must fit within depth")

    def run(r, h):
        if h >= r:
            return 0.0
        return r - sqrt(h * (2 * r - h))

    points = []
    levels = sorted(
        {round(r * (1 - cos(i * pi / 28)), 5) for r in (back, front, side) for i in range(15)}
        | {depth}
    )
    for h in levels:
        a = run(side, h)
        b, c = run(back, h), run(front, h)
        points.extend(
            (u, v, h + floor) for u, v in rounded_points(x + a, y + b, w - 2 * a, d - b - c, corner)
        )
    return Solid.hull_points(points)


def well_tray(width, depth, height, *, floor, openings, radius=0, posts=(), overcut=1, min_wall=0):
    """A solid tray bored with (x,y,w,d,r) wells. Posts may extend above the rim.

    Validate nominal webs in XY with rectangular envelopes. Callers still check
    post intersections, clearances at rounded corners and actual minimum thickness.
    """
    if not (0 < floor < height and min_wall >= 0 and overcut > 0):
        raise ValueError("invalid tray parameters")
    outline = rect(0, 0, width, depth, radius)
    cuts = []
    previous = []
    for x, y, w, d, r in openings:
        shape = rect(x, y, w, d, r)
        if (shape.offset(min_wall) - outline).area() > 1e-6:
            raise ValueError("well exceeds outside wall")
        for a, b, c, e in previous:
            if max(a - x - w, x - c, b - y - d, y - e) < min_wall - 1e-7:
                raise ValueError("insufficient separation between wells")
        previous.append((x, y, x + w, y + d))
        cuts.append(slab(shape, floor, height + overcut))
    return subtract(fuse([slab(outline, 0.0, height), *posts]), cuts)
