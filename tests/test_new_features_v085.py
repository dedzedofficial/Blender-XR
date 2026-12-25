# SPDX-License-Identifier: GPL-3.0-or-later
"""Knife, guide, hover ticks, pick caching and tracked-joint hands."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from virtual_headset import LEFT, RIGHT, Headset, bpy, drawing, Vector

import bmesh

from blender_xr import comfort_v085, hands_v080, interaction_v076, picking

DOWN = Vector((0, 0, -1))


def faces(obj):
    return len(bmesh.from_edit_mesh(obj.data).faces)


def grid(location=(0, 0, 0)):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=4, y_subdivisions=4, size=2,
                                    location=location)
    obj = bpy.context.object
    bpy.ops.object.mode_set(mode='EDIT')
    return obj


# Picking: the cached answer must follow every kind of change.
bpy.ops.wm.read_factory_settings(use_empty=True)
obj = grid()
origin = Vector((.1, .1, 2))
for mode in ('FACE', 'VERT', 'EDGE'):
    target = {'VERT': Vector((0, 0, 2)), 'EDGE': Vector((.02, .1, 2))}.get(mode, origin)
    assert interaction_v076.ray_element(obj, target, DOWN, mode) is not None, mode
bm = bmesh.from_edit_mesh(obj.data)
for vert in bm.verts:
    vert.co.x += 10
from blender_xr import mesh
mesh.update(obj)
assert interaction_v076.ray_element(obj, origin, DOWN, 'FACE') is None, 'stale cache'
assert interaction_v076.ray_element(obj, origin + Vector((10, 0, 0)), DOWN, 'FACE')
obj.location.y += 10  # object transforms need no rebuild
bpy.context.view_layer.update()
assert interaction_v076.ray_element(obj, origin + Vector((10, 10, 0)), DOWN, 'FACE')

# Guide, knife and hover ticks through the real frame loop, in both menu styles.
for style in ('CLASSIC', 'RADIAL'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -1.4, 1.1))
    cube = bpy.context.object
    with Headset(style) as headset:
        session = headset.session
        pulses = []
        headset.state.haptic_action_apply = lambda *a, **k: pulses.append(a) or True
        comfort_v085.open_guide(session)
        headset.aim((3, -1, 3))
        count = len(comfort_v085.guide_pages(style))
        for _ in range(count):
            assert session.menu.page == 'XR_GUIDE'
            headset.pull()
        assert session.menu.page == 'TOOLS' and session.settings.guide_seen
        session.command(headset.context, 'XR_GUIDE_MENU')
        session.command(headset.context, 'BACK')
        assert session.menu.page == 'TOOLS'

        headset.aim((0, -1.9, 1.1))
        headset.pull()
        session.command(headset.context, 'MODE')
        headset.frames(2)
        session.command(headset.context, 'KNIFE')
        assert session.tool == 'KNIFE'
        headset.aim((-.3, -1.9, 1.1))
        headset.pull()
        headset.aim((.3, -1.9, 1.2))
        headset.pull()
        assert faces(cube) == 7, (session.status, faces(cube))
        session.command(headset.context, 'UNDO')
        assert faces(cube) == 6
        session.command(headset.context, 'REDO')
        assert faces(cube) == 7

        if style == 'CLASSIC':
            headset.aim((3, -1, 3))
            headset.frames(2)
            before = len(pulses)
            x, y, w, h = drawing.button_rect(0)
            headset.aim(session.menu.world(x + w / 2, y + h / 2))
            headset.frames(3)
            assert len(pulses) == before + 1, 'one tick per newly hovered button'
            session.settings.haptic_feedback = False
            headset.aim((3, -1, 3))
            headset.frames(2)
            headset.aim(session.menu.world(x + w / 2, y + h / 2))
            headset.frames(2)
            assert len(pulses) == before + 1

# A cut across several faces, seen from above, leaves the rest alone.
bpy.ops.wm.read_factory_settings(use_empty=True)
obj = grid()
from blender_xr import knife_v085
history = mesh.History()
cut = knife_v085.cut(bpy.context, history, (0, 0, 5), (-.9, .13, 0), (.9, .13, 0))
assert cut == 4 and faces(obj) == 20, (cut, faces(obj))
assert history.step(True) and faces(obj) == 16
try:
    knife_v085.cut(bpy.context, history, (0, 0, 5), (3, 3, 0), (4, 3, 0))
except ValueError:
    pass
else:
    raise AssertionError('a line off the mesh must be refused')
assert faces(obj) == 16
history.clear()

# Tracked joints: a flat right hand and its mirror image map onto the same axes.
right = [(0, 0, 0)] * 26
chains = hands_v080._CHAINS
for finger, chain in enumerate(chains):
    for step, index in enumerate(chain[1:], 1):
        right[index] = ((finger - 2) * .02, .02 * step, 0.0)
mesh_right = hands_v080.joint_mesh(right)
assert mesh_right and min(p.z for p in mesh_right) < -.03  # fingers point forward
left = [(-x, y, z) for x, y, z in right]
mesh_left = hands_v080.joint_mesh(left, left=True)
for a, b in ((min, min), (max, max)):
    assert abs(a(p.x for p in mesh_left) + (max if a is min else min)(p.x for p in mesh_right)) < 1e-4
    assert abs(a(p.z for p in mesh_left) - b(p.z for p in mesh_right)) < 1e-4
assert hands_v080.joint_mesh([(0, 0, 0)] * 26) is None
print('new features passed')
