"""Transform solids for production without implicitly changing handedness."""

import io
import numpy as np
import trimesh as tm
import manifold3d as m


def raw(s):
    a = s.to_mesh()
    return np.array(a.vert_properties, dtype="<f4")[:, :3], np.array(a.tri_verts, dtype=np.int32)


def asmesh(s):
    vs, fs = raw(s)
    return tm.Trimesh(vs, fs, process=False)


def print_mesh(solid, *, rotation=None, mirror=None):
    """Optional plane normal and XYZ degrees; translate the result down to Z=0."""
    if solid.status() != m.Error.NoError or solid.is_empty():
        raise ValueError("Cannot print an invalid or empty solid")
    if mirror is not None:
        solid = solid.mirror(mirror)
    if rotation is not None:
        solid = solid.rotate(rotation)
    return asmesh(solid.translate(-np.array(solid.bounding_box()[:3])))


def checked_stl(mesh, *, expected_mm3=None, tolerance_mm3=0.25):
    """Return the exact STL bytes and the merged, print-ready readback."""
    blob = mesh.export(file_type="stl")
    back = tm.load(io.BytesIO(blob), file_type="stl", force="mesh", process=True)
    if len(back.faces) == 0:
        raise ValueError("empty mesh")
    if not back.is_volume or back.body_count != 1 or back.area_faces.min() < 1e-10:
        back.update_faces(back.nondegenerate_faces(height=1e-6))
        back.remove_unreferenced_vertices()
        blob = back.export(file_type="stl")
        back = tm.load(io.BytesIO(blob), file_type="stl", force="mesh", process=True)
    if not back.is_volume or back.body_count != 1 or back.area_faces.min() <= 0:
        raise ValueError("STL must be one closed, oriented volume")
    ref = mesh.volume if expected_mm3 is None else expected_mm3
    if not np.isfinite(ref) or abs(back.volume - ref) > tolerance_mm3:
        raise ValueError("volume changed on STL round trip")
    return blob, back


def glb(objects, *, flip_y_at=None):
    """Iterable of (unique node ID, mm solid, hex RGB). Convert Z-up mm to Y-up metres."""
    scene = tm.Scene()
    for name, solid, color in objects:
        if name in scene.geometry:
            raise ValueError("duplicate node ID")
        if flip_y_at is not None:
            solid = solid.mirror((0, 1, 0)).translate((0, flip_y_at, 0))
        obj = asmesh(solid)
        obj.visual.face_colors = (*bytes.fromhex(color), 255)
        obj.apply_transform(tm.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0]))
        obj.apply_scale(0.001)
        scene.add_geometry(obj, node_name=name, geom_name=name)
    blob = scene.export(file_type="glb")
    restored = tm.load_scene(io.BytesIO(blob), file_type="glb")
    if len(restored.graph.nodes_geometry) != len(scene.geometry) or set(restored.geometry) != set(
        scene.geometry
    ):
        raise ValueError("missing GLB node or geometry")
    return blob
