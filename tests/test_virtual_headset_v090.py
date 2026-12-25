"""End-to-end controller tests through the real per-frame input pipeline."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from virtual_headset import LEFT, RIGHT, Headset

import bpy
import bmesh
from mathutils import Quaternion, Vector


def reset():
    if bpy.context.object and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)


def cube(location=(0, 1, 1)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    return bpy.context.object


def close(a, b, tolerance=1e-4):
    return (Vector(a) - Vector(b)).length < tolerance


def drag(vr, name, moves):
    """Hold a button on the right hand across several frames, then release."""
    start = vr.state.position[RIGHT].copy()
    turn = vr.state.rotation[RIGHT].copy()
    vr.set(name, RIGHT, 1.0)
    vr.frames()
    for offset, rotation in moves:
        vr.state.position[RIGHT] = start + Vector(offset)
        vr.state.rotation[RIGHT] = rotation @ turn
        vr.frames()
    return start, turn


def object_transforms():
    reset()
    obj = cube()
    # A rotated, non-uniformly scaled object far from the origin is where
    # 32-bit rounding used to look like an edit by somebody else.
    obj.location = (0, 41, 1)
    obj.rotation_euler = (.3, .5, .7)
    obj.scale = (1.3, .7, 2.1)
    bpy.context.view_layer.update()
    with Headset() as vr:
        vr.state.viewer_pose_location = Vector((0, 37, 1.6))
        vr.state.position = [Vector((-.4, 37.4, 1.1)), Vector((.4, 37.4, 1.1))]
        vr.session._xr_motion_sample = None
        vr.frames(2)
        before = obj.matrix_world.copy()
        for tool, moves in (
                ('MOVE', [((.05 * i, 0, .03 * i), Quaternion()) for i in range(1, 9)]),
                ('ROTATE', [((0, 0, 0), Quaternion((0, 0, 1), .1 * i)) for i in range(1, 9)]),
                ('SCALE', [((.05 * i, 0, 0), Quaternion()) for i in range(1, 9)])):
            vr.press(tool)
            vr.aim(obj.matrix_world.translation)
            vr.frames()
            start, turn = drag(vr, 'grab', moves)
            assert vr.session._xr_gesture is not None, (tool, vr.session.status)
            vr.set('grab', RIGHT, 0.0)
            vr.frames(2)
            assert vr.session.status == 'TRANSFORM APPLIED', (tool, vr.session.status)
            moved = obj.matrix_world.copy()
            assert moved != before, tool
            vr.state.position[RIGHT], vr.state.rotation[RIGHT] = start, turn
            vr.press('UNDO')
            assert all(close(a, b, 1e-3) for a, b in zip(obj.matrix_world, before)), tool
            vr.press('REDO')
            assert all(close(a, b, 1e-3) for a, b in zip(obj.matrix_world, moved)), tool
            vr.press('UNDO')
    print('PASS grip move, rotate and scale with undo/redo on a distant rotated object')


def tracking_loss_restores():
    reset()
    obj = cube()
    with Headset() as vr:
        vr.press('MOVE')
        before = obj.matrix_world.copy()
        vr.aim(obj.location)
        vr.frames()
        drag(vr, 'grab', [((.05 * i, 0, 0), Quaternion()) for i in range(1, 6)])
        assert obj.matrix_world != before
        good = vr.state.rotation[RIGHT].copy()
        vr.state.rotation[RIGHT] = Quaternion((0, 0, 0, 0))
        vr.frames()
        assert obj.matrix_world == before, 'Tracking loss must restore the object'
        vr.state.rotation[RIGHT] = good
        vr.frames(3)
        assert obj.matrix_world == before and vr.session._xr_gesture is None, (
            'A grip still held after tracking returns must not grab again')
        vr.set('grab', RIGHT, 0.0)
        vr.frames(4)
        assert not vr.session._xr_rearm_required and not vr.session.history.undo
        vr.state.running = False
        vr.frames()
        assert vr.session._xr_rearm_required
    print('PASS tracking loss rolls back and requires released controls')


def mesh_editing():
    reset()
    obj = cube()
    with Headset() as vr:
        vr.press('MODE_MENU')
        vr.press('MODE_EDIT')
        vr.press('SELECT_FACE')
        vr.press('SELECT')
        vr.aim((0, .5, 1))
        vr.pull()
        bm = bmesh.from_edit_mesh(obj.data)
        assert [f.normal.y < -.9 for f in bm.faces if f.select] == [True], vr.session.status
        vr.press('MOVE_EDIT')
        vr.aim((0, .5, 1))
        vr.frames()
        start, turn = drag(vr, 'grab', [((0, -.05 * i, 0), Quaternion()) for i in range(1, 7)])
        vr.set('grab', RIGHT, 0.0)
        vr.frames(2)
        bm = bmesh.from_edit_mesh(obj.data)
        assert abs(min(v.co.y for v in bm.verts) + .8) < 1e-4, vr.session.status
        vr.state.position[RIGHT], vr.state.rotation[RIGHT] = start, turn
        vr.walk('EDIT_MORE', 'UNDO')
        bm = bmesh.from_edit_mesh(obj.data)
        assert abs(min(v.co.y for v in bm.verts) + .5) < 1e-4
        # Reach a tool that only exists on a later chunk of a long page.
        vr.walk('STEP_MENU', 'XR_FLAT_MENU', 'XR_FLAT_X')
        assert 'FLAT' in vr.session.status, vr.session.status
        bpy.ops.object.mode_set(mode='OBJECT')
    print('PASS ray face selection, grip face move, undo and paged edit menus')


def long_menu_and_radial():
    from blender_xr import menus
    reset()
    cube()
    long_pages = [page for page in menus.PAGES if len(menus.buttons(page)) > menus.CELLS]
    assert 'LAYOUT_MENU' in long_pages
    with Headset() as vr:
        vr.walk('CREATOR_MENU', 'LAYOUT_MENU', 'XR_TIME_MENU')
        assert vr.session.menu.page == 'XR_TIMELINE_090'
        vr.press('BACK')
        assert vr.session.menu.page == 'LAYOUT_MENU' and vr.session.menu.chunk == 0
    with Headset('RADIAL') as vr:
        vr.set('trigger', LEFT, 1.0)
        vr.frames()
        assert vr.session.radial.active
        actions = [a for _label, a in vr.session.menu.buttons]
        wedge = actions.index('CREATOR_MENU')
        if wedge > 6:
            vr.set('stick', LEFT, (-.70, .70)); vr.frames()
            vr.set('stick', LEFT, (0.0, 0.0)); vr.frames()
            wedge -= 7
        angle = wedge * math.pi / 4
        vr.set('stick', LEFT, (math.sin(angle), math.cos(angle))); vr.frames()
        vr.set('stick', LEFT, (0.0, 0.0)); vr.frames()
        assert vr.session.menu.page == 'CREATOR', (vr.session.menu.page, vr.session.status)
        vr.set('trigger', LEFT, 0.0); vr.frames(2)
        assert not vr.session.radial.active
    print('PASS paged wrist menu and thumbstick radial navigation')


def locomotion():
    reset()
    with Headset() as vr:
        vr.session.last_tick -= .1
        vr.set('stick', LEFT, (0.0, 1.0))
        vr.frames()
        assert vr.state.navigation_location.y > .01, tuple(vr.state.navigation_location)
        vr.set('stick', LEFT, (0.0, 0.0))
        vr.set('stick', RIGHT, (1.0, 0.0))
        vr.frames(3)
        assert abs(vr.state.navigation_rotation.angle - math.radians(30)) < 1e-4
    print('PASS stick flight and one snap turn per deflection')


def refused_tool_keeps_session():
    reset()
    cube()
    with Headset() as vr:
        vr.walk('CREATOR_MENU', 'RIG_MENU')
        vr.frames()
        try:
            vr.press('RIG_CLEAN')
        except ValueError as exc:
            assert 'vertex groups' in str(exc)
        else:
            raise AssertionError('Cleaning weights without groups must be refused')
    print('PASS a refused Blender operator is a message, not the end of the session')


for case in (object_transforms, tracking_loss_restores, mesh_editing,
             long_menu_and_radial, locomotion, refused_tool_keeps_session):
    case()
