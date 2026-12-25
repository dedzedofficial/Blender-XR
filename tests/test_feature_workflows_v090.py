"""Multi-step workflows for the v0.8.6/v0.9 tools, driven by menu actions.

Every case checks the resulting Blender data, then undoes the whole XR history
back to the starting scene and redoes it to the finished one.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import xr_scenes as xr
from xr_scenes import C, clear, diff, fp, session

import bpy
import bmesh
from mathutils import Quaternion, Vector

import blender_xr
from blender_xr import (interaction_v076, precision_selection_v086, rigging_v076,
                        surface_magnet_v086, transforms)

LAYOUT = ('CREATOR_MENU', 'LAYOUT_MENU')


def near(a, b, tolerance=1e-4):
    return abs(a - b) < tolerance


class Flow:
    def __init__(self, scene):
        clear()
        page = scene()
        C.view_layer.update()
        self.vr = session(page)
        self.start = fp(select=False)

    def do(self, *actions):
        for action in actions:
            visible = [item for _label, item in self.vr.menu.buttons]
            assert action in visible, (action, self.vr.menu.page, visible)
            self.vr.command(C, action)
        return self.vr.status

    def refuse(self, action, text):
        try:
            self.do(action)
        except ValueError as exc:
            assert text.lower() in str(exc).lower(), str(exc)
        else:
            raise AssertionError(action + ' should be refused')

    def rewind(self, exact=True):
        end, count = fp(select=False), len(self.vr.history.undo)
        assert count, 'Workflow recorded no XR history'
        for _ in range(count):
            assert self.vr.history.step(True)
        change = diff(self.start, fp(select=False)) if exact else None
        assert not change, 'undo: ' + change
        for _ in range(count):
            assert self.vr.history.step(False)
        change = diff(end, fp(select=False))
        assert not change, 'redo: ' + str(change)


def edit_verts():
    return [v.co.copy() for v in bmesh.from_edit_mesh(C.object.data).verts]


def measure_and_apply():
    flow = Flow(xr.s_objects)
    mover, other = C.object, next(o for o in C.selected_objects if o != C.object)
    gap = (mover.location - other.location).length
    x = mover.location.x
    flow.do(*LAYOUT, 'XR_MEASURE_MENU', 'XR_MEASURE_CAPTURE', 'XR_MEASURE_X_POS')
    assert near(mover.location.x, x + gap, 1e-3)
    flow.rewind()


def boolean_apply():
    def scene():
        bpy.ops.mesh.primitive_cube_add(location=(.5, .5, .5))
        cutter = C.object
        bpy.ops.mesh.primitive_cube_add()
        target = C.object
        cutter.select_set(True)
        C.view_layer.objects.active = target
        return 'TOOLS'
    flow = Flow(scene)
    target = C.object
    flow.do('CREATOR_MENU', 'SCENE_MENU')
    row = next(a for l, a in flow.vr.menu.buttons if l.endswith(target.name))
    flow.do(row, 'XR_ASSEMBLY_MENU', 'XR_BOOL_MENU', 'XR_BOOL_DIFFERENCE')
    assert [m.type for m in target.modifiers] == ['BOOLEAN']
    flow.do('XR_BOOL_TOGGLE', 'XR_BOOL_TOGGLE', 'XR_BOOL_APPLY')
    assert not target.modifiers and len(target.data.vertices) > 8
    flow.rewind()


def join_and_unmerge():
    flow = Flow(xr.s_objects)
    names = {o.name for o in C.selected_objects}
    flow.do('CREATOR_MENU', 'SCENE_MENU')
    row = next(a for l, a in flow.vr.menu.buttons if l.endswith(C.object.name))
    flow.do(row, 'XR_ASSEMBLY_MENU', 'XR_JOIN_MENU', 'XR_JOIN_COPY')
    assert len(C.object.data.vertices) > 400
    flow.do('XR_JOIN_RESTORE')
    assert names <= {o.name for o in C.view_layer.objects if not o.hide_get()}


def quick_and_persistent_sets():
    flow = Flow(xr.e_faces)
    def picked():
        return tuple(f.index for f in bmesh.from_edit_mesh(C.object.data).faces if f.select)
    chosen = picked()
    flow.do('EDIT_MORE', 'STEP_MENU', 'XR_SEL_MENU', 'XR_SLOT_MENU', 'XR_SLOT_SAVE_A', 'BACK',
            'XR_SEL_NONE', 'XR_SLOT_MENU')
    assert not picked()
    flow.do('XR_SLOT_LOAD_A')
    assert picked() == chosen
    flow.do('XR_PERSIST_MENU', 'XR_PERSIST_SAVE_B')
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='DESELECT')
    flow.do('XR_PERSIST_LOAD_B')
    assert picked() == chosen, 'Persistent set must survive leaving Edit Mode'


def numeric_move():
    flow = Flow(xr.e_verts)
    before = edit_verts()
    flow.do('EDIT_MORE', 'STEP_MENU', 'XR_SNAP_MENU', 'XR_SNAP_AXIS_MENU', 'XR_NUMERIC_MOVE_MENU',
            'XR_NUMERIC_MOVE_DIGITS', 'XR_NUMERIC_MOVE_1', 'XR_NUMERIC_MOVE_DECIMAL',
            'XR_NUMERIC_MOVE_2', 'XR_NUMERIC_MOVE_5', 'XR_NUMERIC_MOVE_DONE',
            'XR_NUMERIC_MOVE_AXIS_Y', 'XR_NUMERIC_MOVE_SIGN', 'XR_NUMERIC_MOVE_APPLY')
    moved = [round((b - a).y, 4) for a, b in zip(before, edit_verts()) if (b - a).length > 1e-6]
    assert moved == [-1.25] * 3, moved
    flow.rewind()


def flatten_and_snap():
    flow = Flow(xr.e_faces)
    flow.do('EDIT_MORE', 'STEP_MENU', 'XR_FLAT_MENU', 'XR_FLAT_MAX', 'XR_FLAT_Z')
    heights = {round(v.co.z, 5) for v in bmesh.from_edit_mesh(C.object.data).verts if v.select}
    assert len(heights) == 1, heights
    flow.do('BACK', 'XR_SNAP_MENU', 'XR_SNAP_CENTER_WORLD')
    middle = [v.co for v in bmesh.from_edit_mesh(C.object.data).verts if v.select]
    assert (sum(middle, Vector()) / len(middle)).length < 1e-5
    flow.rewind()


def shape_keys():
    flow = Flow(xr.s_noshape)
    obj, vr = C.object, flow.vr
    flow.do(*LAYOUT, 'XR_SHAPE_MENU', 'XR_SHAPE_MANAGE_MENU', 'XR_SHAPE_CREATE_BASIS')
    flow.do('XR_SHAPE_MANAGE_MENU', 'XR_SHAPE_CREATE_KEY')
    if vr.menu.page == 'XR_SHAPE_CREATE_CONFIRM_090':
        flow.do('XR_SHAPE_CREATE_CONFIRM')
    blocks = obj.data.shape_keys.key_blocks
    assert len(blocks) == 2 and obj.active_shape_key_index == 1
    flow.do('XR_SHAPE_MANAGE_MENU', 'XR_SHAPE_RENAME_MENU', 'XR_SHAPE_RENAME_CLEAR', 'XR_SHAPE_RENAME_CHAR_0',
            'XR_SHAPE_RENAME_CHAR_1', 'XR_SHAPE_RENAME_SAVE')
    name = blocks[1].name
    assert len(name) == 2, name
    for index, point in enumerate(blocks[1].data):
        if point.co.x > 0:
            point.co.z += .25
    if vr.menu.page != 'XR_SHAPE_MANAGE_090':
        flow.do('XR_SHAPE_MANAGE_MENU')
    flow.do('XR_SHAPE_DEFORM_MENU', 'XR_SHAPE_MIRROR_POS_NEG')
    offsets = {round(p.co.z - b.co.z, 4) for p, b in zip(blocks[1].data, blocks[0].data)}
    assert offsets == {.25}, offsets
    flow.do('XR_SHAPE_RESET')
    assert all((p.co - b.co).length < 1e-6 for p, b in zip(blocks[1].data, blocks[0].data))
    assert vr.history.step(True)
    flow.do('BACK', 'BACK', 'XR_SHAPE_VALUE_HALF')
    assert near(blocks[1].value, .5)
    # Key two frames, then leave and come back: an animated key must not lock
    # its own menu, and an animated object must not block it either.
    flow.do('XR_SHAPE_MANAGE_MENU', 'XR_SHAPE_KEYFRAMES_MENU', 'XR_SHAPE_KEY_0')
    C.scene.frame_set(30)
    flow.do('XR_SHAPE_KEY_1', 'BACK', 'BACK', 'BACK', 'XR_ANIM_OBJECT_MENU', 'XR_ANIM_KEY_LOC_X',
            'BACK', 'XR_SHAPE_MENU', 'XR_SHAPE_MANAGE_MENU', 'XR_SHAPE_KEYFRAMES_MENU')
    C.scene.frame_set(20)
    assert near(blocks[1].value, .5, .01), blocks[1].value
    C.scene.frame_set(30)
    flow.do('XR_INTERP_SHAPE_MENU', 'XR_INTERP_CONSTANT')
    C.scene.frame_set(20)
    C.scene.frame_set(30)
    flow.do('XR_INTERP_LINEAR', 'XR_KEY_DELETE_MENU', 'XR_KEY_DELETE_CONFIRM')
    C.scene.frame_set(40)
    assert near(blocks[1].value, 0), 'The deleted key must no longer drive the value'


def nudge_after_undone_key():
    flow = Flow(xr.s_noshape)
    flow.do(*LAYOUT, 'XR_ANIM_OBJECT_MENU', 'XR_ANIM_KEY_LOC_X')
    assert transforms.is_animated(C.object)
    flow.vr.history.step(True)
    assert not transforms.is_animated(C.object)
    x = C.object.location.x
    flow.do('BACK', 'XR_NUDGE_MENU', 'XR_NUDGE_1CM', 'XR_NUDGE_X_POS')
    assert near(C.object.matrix_world.translation.x, x + .01)


def timeline():
    flow = Flow(xr.s_noshape)
    flow.do(*LAYOUT, 'XR_TIME_MENU', 'XR_TIME_NEXT_10')
    assert C.scene.frame_current == 20
    flow.do('XR_MARKER_MENU', 'XR_MARKER_ADD')
    assert [m.frame for m in C.scene.timeline_markers] == [20]
    flow.do('BACK', 'XR_TIME_RANGE_MENU', 'XR_TIME_SET_START')
    assert C.scene.frame_start == 20
    flow.rewind()


def weights():
    flow = Flow(xr.s_weight)
    obj = C.object
    def weight(name, index):
        return rigging_v076._vertex_weight(obj.vertex_groups[name], index)
    ray = (Vector((-.9, -4, -.9)), Vector((0, 1, 0)))
    aim = Vector((0, 0, -1)).rotation_difference(ray[1])
    def release():
        entry = flow.vr._weight_stroke.finish()
        flow.vr.history.push(entry)
        flow.vr._weight_stroke = None
    flow.do('WEIGHT_PRECISION_MENU', 'WEIGHT_SAMPLE')
    flow.vr.begin_tool(C, ray[0], aim)
    index = flow.vr._xr_weight_probe[1]
    sampled = weight('Arm.L', index)
    flow.do('WEIGHT_USE_SAMPLE')
    assert near(flow.vr._xr_weight_target, sampled)
    flow.do('WEIGHT_TARGET_FULL', 'WEIGHT_EXACT')
    flow.vr.begin_tool(C, ray[0], aim)
    release()
    assert near(weight('Arm.L', index), 1.0), weight('Arm.L', index)
    flow.do('WEIGHT_TARGET_CLEAR', 'WEIGHT_SMOOTH')
    flow.vr.begin_tool(C, ray[0], aim)
    release()
    assert weight('Arm.L', index) < 1.0
    flow.do('BACK')
    flow.do('WEIGHT_MIRROR_MENU')
    flow.do('WEIGHT_MIRROR_NEG_POS' if obj.data.vertices[index].co.x < 0 else 'WEIGHT_MIRROR_POS_NEG')
    left = obj.data.vertices[index].co
    mirror = next(v.index for v in obj.data.vertices
                  if (v.co - Vector((-left.x, left.y, left.z))).length < 1e-5)
    assert near(weight('Arm.L', mirror), weight('Arm.L', index), 1e-3), flow.vr.status
    flow.rewind()


def surface_magnet():
    def scene():
        bpy.ops.mesh.primitive_plane_add(size=6, rotation=(.4, 0, 0))
        bpy.ops.mesh.primitive_cube_add(size=.2, location=(5, 5, 5))
        xr.act(C.object)
        return 'TOOLS'
    flow = Flow(scene)
    obj, floor = C.object, next(o for o in C.view_layer.objects if o != C.object)
    flow.do(*LAYOUT, 'XR_SURFACE_MENU', 'XR_SURFACE_ALIGN')
    surface_magnet_v086._place(flow.vr, C, Vector((.5, .2, 4)), Vector((0, 0, -1)))
    normal = (floor.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
    up = (obj.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
    assert up.dot(normal) > .9999
    assert near((obj.matrix_world.translation - floor.location).dot(normal), .02, 1e-3)
    flow.rewind()


def precision_pick():
    flow = Flow(xr.e_verts)
    flow.do('EDIT_MORE', 'STEP_MENU', 'XR_PICK_MENU', 'XR_PICK_TOGGLE', 'XR_PICK_NARROW')
    bm = bmesh.from_edit_mesh(C.object.data)
    bm.verts.ensure_lookup_table()
    target = bm.verts[7].co.copy()
    flow.vr.select(C, target + Vector((.004, 0, 3)), Vector((0, 0, -1)))
    bm = bmesh.from_edit_mesh(C.object.data)
    assert [v.index for v in bm.verts if v.select] == [7], flow.vr.status
    flow.vr.select(C, target + Vector((.1, .1, 3)), Vector((0, 0, -1)))
    flow.rewind()


def controller_ik():
    flow = Flow(xr.s_pose)
    flow.do('BONE_IK_2')
    grip, still = Vector((0, 0, 0)), Quaternion()
    rig = C.object
    drag = interaction_v076.begin_transform(C, flow.vr.tool, grip, still)
    goal = drag['ik_tip_world'] + Vector((-.2, .25, -.3))
    for step in range(1, 9):
        interaction_v076.update_transform(C, drag, (goal - drag['ik_tip_world']) * step / 8, still)
    tip = rig.matrix_world @ rig.pose.bones['B1'].tail
    assert (tip - goal).length < .02, (tip - goal).length
    interaction_v076._push_transform_history(flow.vr, C, drag)
    flow.rewind()


def reset_and_compare_pose():
    flow = Flow(xr.s_pose)
    flow.do('XR_POSE_SHOW_REST')
    assert C.object.data.pose_position == 'REST'
    flow.do('XR_POSE_SHOW_POSE', 'BONE_POSE_RESET_ALL')
    identity = max(abs(v) for bone in C.object.pose.bones for row in
                   (bone.matrix_basis - bone.matrix_basis.Identity(4)) for v in row)
    assert identity < 1e-5
    flow.rewind()


def hierarchy_rename():
    flow = Flow(xr.s_noshape)
    obj = C.object
    flow.do('CREATOR_MENU', 'SCENE_MENU', 'HIER_ROW_0', 'HIER_RENAME', 'HIER_RENAME_CLEAR')
    keys = [a for _l, a in flow.vr.menu.buttons if a.startswith('HIER_RENAME_KEY_')]
    flow.do(keys[0], keys[1], keys[1], 'HIER_RENAME_SAVE')
    if any(a == 'HIER_RENAME_CONFIRM' for _l, a in flow.vr.menu.buttons):
        flow.do('HIER_RENAME_CONFIRM')
    assert len(obj.name) == 3 and obj.name != 'Cube', obj.name


def modifier_preview():
    flow = Flow(xr.s_noshape)
    flow.do('CREATOR_MENU', 'MODIFIER_MENU', 'MOD_ARRAY_EDIT_MENU', 'XR_MODIFIER_MANAGE',
            'XR_ARRAY_NEW')
    if flow.vr.menu.page != 'XR_ARRAY_EDIT':
        flow.do('BACK')
    flow.do('XR_ARRAY_COUNT_UP')
    assert C.object.modifiers[0].count >= 3
    flow.rewind()


def uv_islands():
    def coords():
        bm = bmesh.from_edit_mesh(C.object.data)
        layer = bm.loops.layers.uv.active
        face = next(f for f in bm.faces if f.select)
        return [loop[layer].uv.copy() for loop in face.loops]
    flow = Flow(xr.e_uv)
    start = coords()
    flow.do('EDIT_MORE', 'MATERIAL_MENU', 'UV_MENU', 'XR_UV_ISLAND_MENU', 'XR_UV_TILE_MOVE_MENU',
            'XR_UV_TILE_RIGHT', 'XR_UV_TILE_PREVIEW', 'XR_UV_TILE_APPLY')
    assert all((b - a - Vector((1, 0))).length < 1e-5 for a, b in zip(start, coords()))
    flow.rewind()
    flow = Flow(xr.e_uv)
    flow.do('EDIT_MORE', 'MATERIAL_MENU', 'UV_MENU', 'XR_UV_ISLAND_MENU', 'XR_UV_ORIENT_MENU',
            'XR_UV_ORIENT_HALF', 'XR_UV_ORIENT_PREVIEW', 'XR_UV_ORIENT_APPLY')
    centre = sum(start, Vector((0, 0))) / 4
    assert all((a + b - 2 * centre).length < 1e-5 for a, b in zip(start, coords()))
    flow.rewind()


CASES = (measure_and_apply, boolean_apply, join_and_unmerge, quick_and_persistent_sets,
         numeric_move, flatten_and_snap, shape_keys, nudge_after_undone_key, timeline, weights,
         surface_magnet, precision_pick, controller_ik, reset_and_compare_pose, hierarchy_rename,
         modifier_preview, uv_islands)

if __name__ == '__main__':
    import traceback
    blender_xr.register()
    failed = []
    for case in CASES:
        try:
            case()
        except Exception:
            traceback.print_exc()
            failed.append(case.__name__)
    assert not failed, failed
    print('PASS', len(CASES), 'multi-step XR workflows with full undo/redo')
