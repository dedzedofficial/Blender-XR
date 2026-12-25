"""Small scenes, a runtime factory and a scene fingerprint for XR tests."""

import math
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace as NS

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import bpy
import bmesh
from mathutils import Vector

import blender_xr
from blender_xr import menus, runtime, selection

C = bpy.context
TMP = tempfile.mkdtemp()


def clear():
    for w in bpy.data.window_managers:
        for win in w.windows:
            if win.screen.is_animation_playing:
                with C.temp_override(window=win):
                    bpy.ops.screen.animation_cancel(restore_frame=False)
    if C.object and C.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for coll in (
        bpy.data.meshes,
        bpy.data.curves,
        bpy.data.armatures,
        bpy.data.lights,
        bpy.data.materials,
        bpy.data.images,
        bpy.data.actions,
        bpy.data.worlds,
    ):
        for x in list(coll):
            try:
                coll.remove(x)
            except Exception:
                pass
    C.scene.world = None
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    C.scene.timeline_markers.clear()
    C.scene.frame_start = 1
    C.scene.frame_end = 100
    C.scene.frame_set(10)
    s = C.scene.blender_xr
    for p in s.bl_rna.properties:
        if p.identifier not in ('rna_type', 'name'):
            try:
                s.property_unset(p.identifier)
            except Exception:
                pass
    s.save_path = os.path.join(TMP, 'x.blend')


def act(o):
    for x in C.view_layer.objects:
        x.select_set(False)
    o.select_set(True)
    C.view_layer.objects.active = o


def sel(o, mode, fn):
    act(o)
    bpy.ops.object.mode_set(mode='EDIT')
    selection.set_mode(C, mode)
    bm = bmesh.from_edit_mesh(o.data)
    for s in (bm.faces, bm.edges, bm.verts):
        for e in s:
            e.select_set(False)
    items = {'VERT': bm.verts, 'EDGE': bm.edges, 'FACE': bm.faces}[mode]
    last = None
    for e in items:
        if fn(e):
            e.select_set(True)
            last = e
    bm.select_flush_mode()
    if last is not None:
        bm.select_history.clear()
        bm.select_history.add(last)
        if mode == 'FACE':
            bm.faces.active = last
    bmesh.update_edit_mesh(o.data)


def grid(n=5):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=n, y_subdivisions=n, size=2)
    o = C.object
    for v in o.data.vertices:
        v.co.z = 0.08 * math.sin(3 * v.co.x + 2 * v.co.y)
    return o


def s_objects():
    bpy.ops.mesh.primitive_cube_add(location=(3, 1, 0))
    a = C.object
    bpy.ops.mesh.primitive_uv_sphere_add(
        location=(0, 0.4, 0.1), rotation=(0.3, 0.2, 0.5), scale=(1, 2, 1.5)
    )
    b = C.object
    act(b)
    a.select_set(True)
    return 'TOOLS'


def s_object1():
    c = bpy.data.collections.new('Coll')
    C.scene.collection.children.link(c)
    bpy.ops.mesh.primitive_cube_add(location=(2, 1, 0), rotation=(0.2, 0.3, 0.4))
    o = C.object
    C.collection.objects.unlink(o) if o.name in C.collection.objects else None
    if o.name not in c.objects:
        c.objects.link(o)
    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, -2))
    C.view_layer.active_layer_collection = C.view_layer.layer_collection.children['Coll']
    act(o)
    return 'TOOLS'


def s_shape():
    bpy.ops.mesh.primitive_cube_add()
    o = C.object
    o.shape_key_add(name='Basis')
    k = o.shape_key_add(name='Smile')
    k.data[0].co.x -= 0.5
    k.value = 0.3
    o.active_shape_key_index = 1
    act(o)
    k.keyframe_insert('value', frame=5)
    k.value = 0.7
    k.keyframe_insert('value', frame=20)
    o.keyframe_insert('location', frame=5)
    o.location.x = 2
    o.keyframe_insert('location', frame=20)
    C.scene.frame_set(20)
    C.scene.timeline_markers.new('A', frame=5)
    C.scene.timeline_markers.new('B', frame=20)
    return 'TOOLS'


def s_noshape():
    bpy.ops.mesh.primitive_cube_add()
    act(C.object)
    return 'TOOLS'


def e_faces():
    o = grid()
    sel(
        o,
        'FACE',
        lambda f: abs(f.calc_center_median().x) < 0.6 and abs(f.calc_center_median().y) < 0.6,
    )
    return 'EDIT'


def e_face1():
    o = grid()
    bpy.context.view_layer.update()
    sel(o, 'FACE', lambda f: f.index == 12)
    return 'EDIT'


def e_quad_iso():
    bpy.ops.mesh.primitive_plane_add()
    sel(C.object, 'FACE', lambda f: True)
    return 'EDIT'


def e_quad_warp():
    bpy.ops.mesh.primitive_plane_add()
    C.object.data.vertices[0].co.z = 0.1
    sel(C.object, 'FACE', lambda f: True)
    return 'EDIT'


def e_two_faces():
    o = grid()
    sel(o, 'FACE', lambda f: f.index in (12, 13))
    return 'EDIT'


def e_edge1():
    o = grid()
    sel(o, 'EDGE', lambda e: e.index == 20)
    return 'EDIT'


def e_chain():
    m = bpy.data.meshes.new('c')
    m.from_pydata([(0, 0, 0), (1, 0.05, 0), (3, -0.04, 0), (4, 0, 0)], [(0, 1), (1, 2), (2, 3)], [])
    o = bpy.data.objects.new('c', m)
    C.collection.objects.link(o)
    sel(o, 'EDGE', lambda e: True)
    return 'EDIT'


def e_verts():
    o = grid()
    sel(o, 'VERT', lambda v: v.index in (8, 14, 20))
    return 'EDIT'


def e_dups():
    m = bpy.data.meshes.new('d')
    m.from_pydata(
        [
            (0, 0, 0),
            (1, 0, 0),
            (1, 1, 0),
            (0, 1, 0),
            (1.00005, 0, 0),
            (2, 0, 0),
            (2, 1, 0),
            (1.00005, 1, 0),
        ],
        [],
        [(0, 1, 2, 3), (4, 5, 6, 7)],
    )
    o = bpy.data.objects.new('d', m)
    C.collection.objects.link(o)
    sel(o, 'VERT', lambda v: True)
    return 'EDIT'


def e_tris():
    m = bpy.data.meshes.new('t')
    m.from_pydata([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], [], [(0, 1, 2), (0, 2, 3)])
    o = bpy.data.objects.new('t', m)
    C.collection.objects.link(o)
    sel(o, 'FACE', lambda f: True)
    return 'EDIT'


def e_hole():
    o = grid(4)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.faces.ensure_lookup_table()
    f = min(bm.faces, key=lambda f: f.calc_center_median().length)
    es = [e.index for e in f.edges]
    bmesh.ops.delete(bm, geom=[f], context='FACES_ONLY')
    bm.to_mesh(o.data)
    bm.free()
    sel(
        o,
        'EDGE',
        lambda e: len(e.link_faces) == 1 and all(abs(c) < 0.95 for v in e.verts for c in v.co.xy),
    )
    return 'EDIT'


def e_rings():
    m = bpy.data.meshes.new('r')
    vs = []
    fs = []
    for z in (0, 0.4, 1.4, 1.8):
        vs += [(x, y, z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for b in (0, 8):
        for i in range(4):
            fs.append((b + i, b + (i + 1) % 4, b + 4 + (i + 1) % 4, b + 4 + i))
    m.from_pydata(vs, [], fs)
    o = bpy.data.objects.new('r', m)
    C.collection.objects.link(o)
    sel(
        o,
        'EDGE',
        lambda e: all(0.3 < v.co.z < 1.5 for v in e.verts)
        and abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4,
    )
    return 'EDIT'


def e_uv():
    bpy.ops.mesh.primitive_cube_add()
    o = C.object
    sel(o, 'FACE', lambda f: True)
    bpy.ops.mesh.edges_select_sharp()
    selection.set_mode(C, 'FACE')
    bm = bmesh.from_edit_mesh(o.data)
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for i, l in enumerate(f.loops):
            l[uv].uv = (
                0.03 + f.index * 0.15 + (0.1 if f.index % 2 else 0.08) * (i in (1, 2)),
                0.05 + (0.1 if f.index % 2 else 0.08) * (i in (2, 3)),
            )
        f.select_set(f.index == 0)
    bm.select_flush_mode()
    bm.faces.ensure_lookup_table()
    bm.faces.active = bm.faces[0]
    bmesh.update_edit_mesh(o.data)
    return 'EDIT'


def s_pose():
    bpy.ops.object.armature_add()
    a = C.object
    bpy.ops.object.mode_set(mode='EDIT')
    e = a.data.edit_bones
    p = e[0]
    for k in range(2):
        n = e.new('B%d' % k)
        n.head = p.tail
        n.tail = p.tail + Vector((0.3, 0, 1))
        n.parent = p
        p = n
    bpy.ops.object.mode_set(mode='POSE')
    a.data.bones.active = a.data.bones['B1']
    b = a.pose.bones['B1']
    b.rotation_mode = 'XYZ'
    b.rotation_euler = (0.2, 0.3, 0.1)
    b.keyframe_insert('rotation_euler', frame=5)
    b.keyframe_insert('location', frame=5)
    b.keyframe_insert('location', frame=10)
    for q in a.pose.bones:
        (q.bone if hasattr(q.bone, 'select') else q).select = q.name == 'B1'
    C.view_layer.update()
    C.scene.frame_set(10)
    return 'POSE_EDIT'


def s_bones():
    s_pose()
    bpy.ops.object.mode_set(mode='EDIT')
    e = C.object.data.edit_bones
    for b in e:
        b.select = b.select_head = b.select_tail = False
    e['B0'].select = e['B0'].select_head = e['B0'].select_tail = True
    e.active = e['B0']
    return 'ARMATURE_EDIT'


def s_weight():
    bpy.ops.mesh.primitive_cube_add()
    o = C.object
    bpy.ops.object.armature_add()
    a = C.object
    bpy.ops.object.mode_set(mode='EDIT')
    e = a.data.edit_bones
    e[0].name = 'Arm.L'
    n = e.new('Arm.R')
    n.head = (1, 0, 0)
    n.tail = (1, 0, 1)
    bpy.ops.object.mode_set(mode='OBJECT')
    g = o.vertex_groups.new(name='Arm.L')
    o.vertex_groups.new(name='Arm.R')
    extra = [o.vertex_groups.new(name='G%d' % i) for i in range(5)]
    for i in range(8):
        g.add([i], 0.1 * (i + 1), 'REPLACE')
        for k, x in enumerate(extra):
            x.add([i], 0.1 + 0.05 * k, 'REPLACE')
    for x in extra:
        a.data.edit_bones
    m = o.modifiers.new('A', 'ARMATURE')
    m.object = a
    o.parent = a
    o.vertex_groups.active_index = 0
    act(o)
    bpy.ops.object.mode_set(mode='WEIGHT_PAINT')
    return 'WEIGHT_PAINT'


def s_curve():
    bpy.ops.mesh.primitive_cube_add()
    bpy.ops.curve.primitive_bezier_curve_add()
    act(C.object)
    return 'TOOLS'


def s_light():
    bpy.ops.object.light_add(type='SPOT')
    act(C.object)
    C.scene.world = bpy.data.worlds.new('W')
    return 'TOOLS'


def s_mods():
    bpy.ops.mesh.primitive_cube_add()
    o = C.object
    o.modifiers.new('Mirror', 'MIRROR')
    o.modifiers.new('Array', 'ARRAY')
    mat = bpy.data.materials.new('M')
    mat.use_nodes = True
    o.data.materials.append(mat)
    act(o)
    return 'TOOLS'


def s_empty():
    return 'TOOLS'


def s_three():
    par = None
    for i, x in enumerate((0, 3, 7)):
        bpy.ops.mesh.primitive_cube_add(location=(x, i * 0.3, 0))
        o = C.object
        if i == 1:
            par = o
    o.parent = None
    act(o)
    ch = bpy.data.objects.new('kid', None)
    C.collection.objects.link(ch)
    ch.parent = o
    for x in C.view_layer.objects:
        x.select_set(x.type == 'MESH')
    C.view_layer.objects.active = o
    bpy.data.images.new('Tex', 8, 8)
    bpy.data.images.new('Tex2', 8, 8)
    return 'TOOLS'


def s_child():
    s_three()
    act(bpy.data.objects['kid'])
    return 'TOOLS'


def s_marker():
    s_shape()
    C.scene.timeline_markers.clear()
    C.scene.timeline_markers.new('XR Marker 010', frame=10)
    C.scene.timeline_markers.new('A', frame=5)
    C.scene.timeline_markers.new('B', frame=20)
    C.scene.frame_set(10)
    return 'TOOLS'


def e_seam():
    o = grid()
    for e in o.data.edges:
        e.use_seam = (
            abs(o.data.vertices[e.vertices[0]].co.x) < 0.01
            and abs(o.data.vertices[e.vertices[1]].co.x) < 0.01
        )
        e.use_edge_sharp = e.use_seam
    sel(o, 'EDGE', lambda e: e.seam and abs(e.verts[0].co.y) < 0.3)
    return 'EDIT'


def e_mats():
    o = grid()
    for i in range(3):
        o.data.materials.append(bpy.data.materials.new('Mt%d' % i))
    for i, p in enumerate(o.data.polygons):
        p.material_index = i % 3
    sel(o, 'FACE', lambda f: f.index in (0, 6))
    return 'EDIT'


def e_flat_hole():
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=3, y_subdivisions=3, size=2)
    o = C.object
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[4]], context='FACES_ONLY')
    bm.to_mesh(o.data)
    bm.free()
    sel(
        o,
        'EDGE',
        lambda e: len(e.link_faces) == 1 and all(abs(c) < 0.95 for v in e.verts for c in v.co.xy),
    )
    return 'EDIT'


SC = {k: v for k, v in globals().items() if k[:2] in ('s_', 'e_') and callable(v)}


def session(page):
    fake = NS(
        window=NS(screen=None),
        scene=C.scene,
        mode=C.mode,
        view_layer=C.view_layer,
        tool_settings=C.tool_settings,
        window_manager=C.window_manager,
        area=NS(type='VIEW_3D', regions=[NS(type='WINDOW')], spaces=NS(active=None)),
    )
    s = runtime.Runtime(fake)
    s.context = C
    s.menu.page = page
    s.select_mode = selection.mode(C) if C.mode == 'EDIT_MESH' else 'FACE'
    s.ray = (Vector((0, 0, 5)), Vector((0, 0, -1)))
    s.menu.position(Vector((5, 5, 5)), Vector((5, 0, 5)), 1.0)
    s.tool = 'SELECT'
    return s


R = lambda v: tuple(round(float(x), 3) + 0.0 for x in v)


def curves(ad):
    out = []
    if not ad or not ad.action:
        return out
    a = ad.action
    fcs = []
    if hasattr(a, 'layers') and len(a.layers):
        for L in a.layers:
            for st in L.strips:
                for cb in st.channelbags:
                    fcs += list(cb.fcurves)
    elif hasattr(a, 'fcurves'):
        fcs = list(a.fcurves)
    for f in fcs:
        out.append(
            (
                f.data_path,
                f.array_index,
                tuple((R(k.co), k.interpolation) for k in f.keyframe_points),
            )
        )
    return sorted(out)


def fp(select=True):
    d = [
        ('mode', C.mode),
        ('frame', C.scene.frame_current, C.scene.frame_start, C.scene.frame_end),
        ('mk', tuple(sorted((m.name, m.frame) for m in C.scene.timeline_markers))),
        ('world', C.scene.world.name if C.scene.world else None),
    ]
    for o in sorted(bpy.data.objects, key=lambda o: o.name):
        if o.users_scene == ():
            continue
        e = [
            o.name,
            o.type,
            R([x for r in o.matrix_world for x in r]),
            o.hide_get(),
            o.hide_select,
            o.parent.name if o.parent else None,
            tuple((m.name, m.type) for m in o.modifiers),
            tuple(curves(o.animation_data)),
        ]
        if o.type == 'MESH':
            bm = bmesh.from_edit_mesh(o.data) if o.mode == 'EDIT' else bmesh.new()
            if o.mode != 'EDIT':
                bm.from_mesh(o.data)
            bm.verts.index_update()
            uv = bm.loops.layers.uv.active
            e.append(
                tuple((R(v.co), v.select if select and o.mode == 'EDIT' else 0) for v in bm.verts)
            )
            e.append(
                tuple(
                    sorted(
                        (tuple(sorted(v.index for v in x.verts)), x.seam, x.smooth)
                        for x in bm.edges
                    )
                )
            )
            e.append(
                tuple(
                    sorted(
                        (
                            tuple(sorted(v.index for v in f.verts)),
                            f.select if select and o.mode == 'EDIT' else 0,
                            f.smooth,
                            f.material_index,
                            tuple(sorted(R(l[uv].uv) for l in f.loops)) if uv else 0,
                        )
                        for f in bm.faces
                    )
                )
            )
            if o.mode != 'EDIT':
                bm.free()
            e.append(
                tuple(
                    sorted(
                        l.name
                        for l in o.data.attributes
                        if not l.name.startswith('.')
                        and l.name
                        not in (
                            'position',
                            'material_index',
                            'sharp_face',
                            'sharp_edge',
                            'UVMap',
                            'uv_seam',
                            'freestyle_edge',
                            'crease_edge',
                        )
                    )
                )
            )
            e.append(tuple(m.name if m else None for m in o.data.materials))
            e.append(
                tuple(
                    (
                        g.name,
                        tuple(
                            (v.index, round(w.weight, 3))
                            for v in o.data.vertices
                            for w in v.groups
                            if w.group == g.index
                        ),
                    )
                    for g in o.vertex_groups
                )
                if o.mode != 'EDIT'
                else 0
            )
            k = o.data.shape_keys
            if k:
                e.append(
                    tuple(
                        (b.name, round(b.value, 3), b.mute, tuple(R(p.co) for p in b.data))
                        for b in k.key_blocks
                    )
                )
                e.append(tuple(curves(k.animation_data)))
        elif o.type == 'ARMATURE':
            e.append(o.data.pose_position)
            if o.mode == 'EDIT':
                e.append(tuple((b.name, R(b.head), R(b.tail)) for b in o.data.edit_bones))
            else:
                e.append(
                    tuple((b.name, R([x for r in b.matrix_basis for x in r])) for b in o.pose.bones)
                )
        elif o.type == 'LIGHT':
            e.append((o.data.type, round(o.data.energy, 2), R(o.data.color)))
        elif o.type == 'CURVE':
            e.append(
                tuple(
                    (
                        s.use_cyclic_u,
                        tuple(
                            (R(p.co), R(p.handle_left), R(p.handle_right), p.handle_left_type)
                            for p in s.bezier_points
                        ),
                    )
                    for s in o.data.splines
                )
            )
            e.append((round(o.data.bevel_depth, 3), o.data.resolution_u))
        d.append(tuple(e))
    return d


def diff(a, b):
    da = {x[0]: x for x in a}
    db = {x[0]: x for x in b}
    for k in list(da) + [k for k in db if k not in da]:
        if da.get(k) != db.get(k):
            x, y = da.get(k), db.get(k)
            if x is None or y is None:
                return '%s %s' % (k, 'missing' if y is None else 'extra')
            for i, (p, q) in enumerate(zip(x, y)):
                if p != q:
                    if isinstance(p, tuple) and isinstance(q, tuple) and len(p) == len(q):
                        for m, n in zip(p, q):
                            if m != n:
                                return '%s[%d]: %.110s -> %.110s' % (k, i, m, n)
                    return '%s[%d]: %.110s -> %.110s' % (k, i, p, q)
            return k + ' len'
    return None
