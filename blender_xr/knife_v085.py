# SPDX-License-Identifier: GPL-3.0-or-later
"""Knife: cut a straight line, as the headset sees it, across visible faces.

Pull the trigger on the mesh to place a point; each further pull cuts from the
previous point to the new one. Faces the line touches are split from edge to
edge, and every segment is one Undo step.
"""
import bmesh
from mathutils import Vector

from . import commands, menus, mesh, picking

_ACTION = 'KNIFE'
_MAX_FACES = 150000


def _target(context):
    obj = context.view_layer.objects.active
    bm = mesh.editable(obj)
    if obj.data.users != 1 or obj.data.shape_keys is not None:
        raise ValueError('Knife needs a single-user mesh without shape keys')
    if len(bm.faces) > _MAX_FACES:
        raise ValueError('Knife supports up to 150,000 faces')
    return obj, bm


def _faces_on_stroke(obj, bm, eye, start, end):
    """Visible faces whose crossing with the cut plane lies along the stroke."""
    matrix = obj.matrix_world
    a, b = start - eye, end - eye
    normal = a.cross(b)
    if normal.length < 1e-10:
        raise ValueError('Place the second point farther from the first')
    normal.normalize()
    aa, ab, bb = a.dot(a), a.dot(b), b.dot(b)
    determinant = aa * bb - ab * ab
    found = []
    for face in bm.faces:
        if face.hide:
            continue
        points = [matrix @ vert.co for vert in face.verts]
        sides = [(point - eye).dot(normal) for point in points]
        if min(sides) > 1e-6 or max(sides) < -1e-6:
            continue
        crossing = []
        for i, point in enumerate(points):
            j = (i + 1) % len(points)
            if abs(sides[i]) <= 1e-6:
                crossing.append(point)
            elif sides[i] * sides[j] < 0:
                crossing.append(point.lerp(points[j], sides[i] / (sides[i] - sides[j])))
        along = []
        for point in crossing:
            v = point - eye
            alpha = (v.dot(a) * bb - v.dot(b) * ab) / determinant
            beta = (v.dot(b) * aa - v.dot(a) * ab) / determinant
            if alpha + beta > 1e-9:
                along.append((beta / (alpha + beta), point))
        if len(along) < 2:
            continue
        first, last = min(along, key=lambda x: x[0]), max(along, key=lambda x: x[0])
        low, high = max(first[0], 0.0), min(last[0], 1.0)
        if high - low <= 1e-5 or last[0] - first[0] <= 1e-9:
            continue
        probe = first[1].lerp(last[1], ((low + high) * .5 - first[0]) / (last[0] - first[0]))
        found.append((face.index, probe))
    return normal, found


def cut(context, history, eye, start, end):
    obj, bm = _target(context)
    eye, start, end = Vector(eye), Vector(start), Vector(end)
    bm.faces.ensure_lookup_table()
    bm.faces.index_update()
    normal, candidates = _faces_on_stroke(obj, bm, eye, start, end)
    visible = []
    for index, probe in candidates:
        hit = mesh.face_hit(obj, eye, (probe - eye).normalized())
        if hit and (hit[0] == index or
                    (hit[1] - eye).length >= (probe - eye).length * (1 - 1e-4)):
            visible.append(index)
    if not visible:
        raise ValueError('The line did not cross a visible face')

    def operate():
        current = mesh.editable(obj)
        current.faces.ensure_lookup_table()
        faces = [current.faces[index] for index in visible]
        geometry = list({item for face in faces for item in (*face.verts, *face.edges, face)})
        inverse = obj.matrix_world.inverted_safe()
        before = len(current.faces)
        result = bmesh.ops.bisect_plane(
            current, geom=geometry, dist=1e-6, plane_co=inverse @ eye,
            plane_no=(obj.matrix_world.to_3x3().transposed() @ normal).normalized(),
            clear_inner=False, clear_outer=False)
        if len(current.faces) == before:
            raise ValueError('The line did not split any face')
        for item in (*current.verts, *current.edges, *current.faces):
            item.select = False
        for item in result['geom_cut']:
            if isinstance(item, bmesh.types.BMEdge):
                item.select = True
        current.select_flush_mode()

    mesh.snapshot_and_push(obj, operate, history)
    picking.invalidate()
    return len(visible)


def place(session, context, origin, rotation):
    """One trigger pull: remember the point, or cut to it."""
    obj, _bm = _target(context)
    hit = mesh.face_hit(obj, origin, rotation @ Vector((0, 0, -1)))
    if not hit:
        session.status = 'KNIFE / AIM AT THE MESH'
        return
    point = hit[1].copy()
    start = getattr(session, '_xr_knife_start', None)
    viewer = getattr(session, '_xr_validated_viewer', None)
    if start is None or start[0] != obj.name:
        session.status = 'KNIFE / NOW PLACE THE END POINT'
    else:
        if viewer is None:
            raise ValueError('Headset position is not available')
        count = cut(context, session.history, viewer[0], start[1], point)
        session.status = 'KNIFE / CUT {} FACES / KEEP GOING'.format(count)
    session._xr_knife_start = (obj.name, point)


def draw_preview(session, shader, draw_batch):
    start = getattr(session, '_xr_knife_start', None)
    if session.tool == _ACTION and start and session.pointer is not None:
        draw_batch(shader, 'LINES', [start[1], session.pointer], (1, 0.25, 0.25, 1))


def install_pages():
    # First on the page so it is not pushed onto a second wrist-menu chunk.
    page = 'GEOMETRY_ADVANCED'
    if all(action != _ACTION for _label, action in menus.PAGES[page]):
        menus.PAGES[page] = (('', _ACTION),) + tuple(menus.PAGES[page])


def patch_runtime(Runtime):
    if getattr(Runtime, '_xr_knife_085_patched', False):
        return
    install_pages()
    previous_begin, previous_cancel = Runtime.begin_tool, Runtime.cancel_work

    def begin_tool(self, context, origin, rotation):
        if self.tool != _ACTION:
            return previous_begin(self, context, origin, rotation)
        return place(self, context, origin, rotation)

    def cancel_work(self):
        self._xr_knife_start = None
        return previous_cancel(self)

    def command(self, context, action):
        if action != _ACTION:
            # Leaving the tool through any other button ends the current line.
            self._xr_knife_start = None
            return commands.PASS
        _target(context)
        self.tool = _ACTION
        self._xr_knife_start = None
        self.status = 'KNIFE / PULL TRIGGER ON THE MESH'

    commands.layer(Runtime, command)
    Runtime.begin_tool, Runtime.cancel_work = begin_tool, cancel_work
    Runtime._xr_knife_085_patched = True
