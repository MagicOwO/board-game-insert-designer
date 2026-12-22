"""Estimate net part mass from horizontal slices of a print-oriented STL."""

import io
import manifold3d as m
import numpy as np
import trimesh


def estimate(blob, profiles, *, layer, line, density, min_gap):
    """Profiles are (wall paths, skin layers each side, infill fraction).
    Returns requested gram estimates followed by the fully dense upper bound.
    No supports, purge, brim, overlap or slicer-specific compensation.
    """
    if not all(np.isfinite(v) and v > 0 for v in (layer, line, density, min_gap)):
        raise ValueError("invalid manufacturing parameters")
    t = trimesh.load(io.BytesIO(blob), file_type="stl", force="mesh")
    if not t.is_volume or abs(t.bounds[0, 2]) >= 1e-4:
        raise ValueError("expected a closed STL at print Z0")
    s = m.Manifold(m.Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))
    if s.status() != m.Error.NoError:
        raise ValueError(s.status())
    v = s.volume()
    height = round(t.bounds[1, 2], 4)
    sections = [
        s.slice(z + min(layer, height - z) * 0.5) for z in np.arange(0, height - 1e-6, layer)
    ]

    def sparse_volume(walls, skins):
        # Both outside contours and hole boundaries get full-density walls.
        area = 0.0
        for i in range(skins, len(sections) - skins):
            inner = sections[i].offset(-walls * line, m.JoinType.Miter)
            if inner.is_empty():
                continue
            # Intersect with higher and lower sections to leave solid top and bottom skins.
            inner = inner ^ sections[i - skins] ^ sections[i + skins]
            # Treat thin gaps between perimeter roads as solid rather than sparse infill.
            usable = (
                inner.offset(-min_gap / 2, m.JoinType.Miter).offset(min_gap / 2, m.JoinType.Miter)
                ^ inner
            )
            area += max(0.0, usable.area())
        return area * layer

    cache = {}
    result = []
    for walls, skins, fill in profiles:
        if not all(type(k) is int and k >= 1 for k in (walls, skins)) or not 0 <= fill <= 1:
            raise ValueError("invalid mass profile")
        if (walls, skins) not in cache:
            cache[walls, skins] = sparse_volume(walls, skins)
        core = cache[walls, skins]
        if not 0 <= core <= v + 1.0e-6:
            raise ValueError("sparse core exceeds solid volume")
        result.append(v - (1 - fill) * core)
    return density / 1000 * np.array(result + [v])
