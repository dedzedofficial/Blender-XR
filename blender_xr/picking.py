# SPDX-License-Identifier: GPL-3.0-or-later
"""Cached controller-ray picking data for the active edit mesh.

Building a BVH and walking every element in Python costs tens of milliseconds
on a dense mesh, far more than one headset frame. The data is kept until the
mesh can have changed: any XR command, mesh update, desktop edit or undo.
"""
import bpy
import numpy as np
from bpy.app.handlers import persistent
from mathutils.bvhtree import BVHTree

_revision = 0
_cache = {}


def invalidate():
    global _revision
    _revision += 1
    _cache.clear()


def _key(obj, bm):
    return (_revision, obj.data.as_pointer(), id(bm),
            len(bm.verts), len(bm.edges), len(bm.faces))


def _entry(obj, bm):
    key = _key(obj, bm)
    entry = _cache.get('entry')
    if entry is None or entry['key'] != key:
        entry = _cache['entry'] = {'key': key}
    return entry


def faces(obj, bm):
    """(BVH tree, BMesh face index of each polygon) for the visible faces."""
    entry = _entry(obj, bm)
    if 'faces' not in entry:
        bm.verts.ensure_lookup_table()
        bm.verts.index_update()
        bm.faces.ensure_lookup_table()
        bm.faces.index_update()
        polygons, indices = [], []
        for face in bm.faces:
            if not face.hide and not any(v.hide for v in face.verts):
                polygons.append([v.index for v in face.verts])
                indices.append(face.index)
        tree = (BVHTree.FromPolygons([v.co.copy() for v in bm.verts], polygons)
                if polygons else None)
        entry['faces'] = (tree, indices)
    return entry['faces']


def _coordinates(obj, bm):
    entry = _entry(obj, bm)
    if 'co' not in entry:
        bm.verts.ensure_lookup_table()
        bm.verts.index_update()
        entry['co'] = np.array([v.co[:] for v in bm.verts],
                               dtype=np.float64).reshape(-1, 3)
    matrix = np.array(obj.matrix_world, dtype=np.float64)
    return entry['co'] @ matrix[:3, :3].T + matrix[:3, 3]


def _ray_distance(points, origin, direction):
    offset = points - np.array(origin[:], dtype=np.float64)
    ray = np.array(direction[:], dtype=np.float64)
    along = offset @ ray
    return along, np.linalg.norm(offset - np.outer(along, ray), axis=1)


def near_vertices(obj, bm, origin, direction, radius):
    """Indices of vertices that may lie within the pick cone (superset)."""
    if not len(bm.verts):
        return []
    along, distance = _ray_distance(_coordinates(obj, bm), origin, direction)
    limit = np.maximum(radius, along * .013) * 1.01 + 1e-5
    return np.flatnonzero((along > -1e-5) & (distance <= limit)).tolist()


def near_edges(obj, bm, origin, direction, radius):
    """Indices of edges that may lie within the pick cone (superset)."""
    if not len(bm.edges):
        return []
    world = _coordinates(obj, bm)
    entry = _entry(obj, bm)
    if 'edges' not in entry:
        bm.edges.ensure_lookup_table()
        bm.edges.index_update()
        entry['edges'] = np.array([(e.verts[0].index, e.verts[1].index)
                                   for e in bm.edges], dtype=np.intp)
    ends = world[entry['edges']]
    half = np.linalg.norm(ends[:, 1] - ends[:, 0], axis=1) * .5
    along, distance = _ray_distance((ends[:, 0] + ends[:, 1]) * .5, origin, direction)
    limit = np.maximum(radius, (along + half) * .013) * 1.01 + 1e-5
    return np.flatnonzero((along + half > -1e-5) & (distance - half <= limit)).tolist()


@persistent
def _changed(*args):
    # A depsgraph update only matters when geometry or a mesh changed.
    depsgraph = args[1] if len(args) > 1 else None
    updates = getattr(depsgraph, 'updates', None)
    if updates is None or any(update.is_updated_geometry for update in updates):
        invalidate()


_HANDLERS = ('depsgraph_update_post', 'undo_post', 'redo_post', 'load_post')


def register():
    for name in _HANDLERS:
        handlers = getattr(bpy.app.handlers, name)
        if _changed not in handlers:
            handlers.append(_changed)


def unregister():
    for name in _HANDLERS:
        handlers = getattr(bpy.app.handlers, name)
        if _changed in handlers:
            handlers.remove(_changed)
    invalidate()
