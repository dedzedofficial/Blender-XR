# SPDX-License-Identifier: GPL-3.0-or-later
"""Shared object transform helpers used by gizmos and future direct-hand tools."""


def matrix_changed(first, second, epsilon=1e-8):
    return any(abs(first[row][column]-second[row][column]) > epsilon
               for row in range(4) for column in range(4))


def uniform_scaled(matrix, factor):
    result = matrix.copy()
    for row in range(3):
        for column in range(3):
            result[row][column] = matrix[row][column] * factor
    result.translation = matrix.translation
    return result


def object_history_entry(obj, before):
    after = obj.matrix_world.copy()
    if not matrix_changed(before, after):
        return None
    return ('OBJECT', obj.name, None, before, after)


def ensure_object_transformable(obj):
    if not obj or obj.type != 'MESH':
        raise ValueError('Select a mesh object first')
    if obj.library or obj.parent or obj.constraints:
        raise ValueError('Object transforms require a local unparented object without constraints')
    return obj


def ensure_idle(runtime):
    if runtime.transaction or runtime.grab or runtime.air_grab or runtime.axis_move:
        raise ValueError('Finish or cancel the current operation first')


def same_matrix(first, second, tolerance=1e-5):
    """Compare matrices that Blender may have recomposed in 32-bit floats.

    The allowance grows with the largest component, so an object placed far
    from the origin is not mistaken for one moved by another tool.
    """
    pairs = [(float(first[row][column]), float(second[row][column]))
             for row in range(4) for column in range(4)]
    allowed = tolerance * max(1.0, *(abs(value) for pair in pairs for value in pair))
    return all(abs(a - b) <= allowed for a, b in pairs)


def bone_selected(pose_bone):
    """Pose-bone selection moved from Bone to PoseBone in Blender 5.0."""
    owner = pose_bone.bone if hasattr(pose_bone.bone, 'select') else pose_bone
    return bool(getattr(owner, 'select', False))


def select_bone(pose_bone, state):
    owner = pose_bone.bone if hasattr(pose_bone.bone, 'select') else pose_bone
    owner.select = state


def is_animated(datablock):
    """True when keyframes or drivers would override a manual transform.

    Undoing an XR keyframe leaves an empty native F-Curve behind; that must
    not lock the object out of every exact-movement tool.
    """
    animation = datablock.animation_data
    if animation is None:
        return False
    if animation.drivers or any(track.strips for track in animation.nla_tracks):
        return True
    action = animation.action
    if action is None:
        return False
    if getattr(action, 'is_action_layered', False):
        slot = getattr(animation, 'action_slot', None)
        bags = [bag for layer in action.layers for strip in layer.strips
                for bag in getattr(strip, 'channelbags', ())
                if slot is None or bag.slot_handle == slot.handle]
        curves = [curve for bag in bags for curve in bag.fcurves]
    else:
        curves = action.fcurves
    return any(curve.keyframe_points or curve.modifiers for curve in curves)


def action_is_shared(datablock):
    """True if editing the assigned Action would also animate something else.

    Since Blender 4.4 an object and its shape keys normally share one layered
    Action through separate slots, so Action.users alone is not a conflict.
    """
    animation = datablock.animation_data
    action = animation.action if animation else None
    if action is None or action.users <= 1:
        return False
    slot = getattr(animation, 'action_slot', None)
    if slot is None or not hasattr(slot, 'users'):
        return True
    return len(slot.users()) > 1


def set_pose_matrices(obj, targets):
    """Give several pose bones exact armature-space matrices in one step.

    PoseBone.matrix resolves against the parent's last evaluated pose, so
    assigning a parent and its child together leaves the child misplaced.
    Resolve every local basis against the parent's *planned* pose instead.
    """
    bones = obj.pose.bones
    resolved = {}

    def parent_args(bone):
        if bone.parent is None:
            return {}
        return {'parent_matrix': planned(bone.parent),
                'parent_matrix_local': bone.parent.bone.matrix_local}

    def planned(bone):
        if bone.name not in resolved:
            target = targets.get(bone.name)
            if target is None and bone.parent is None:
                target = bone.matrix
            resolved[bone.name] = (target.copy() if target is not None else
                bone.bone.convert_local_to_pose(
                    bone.matrix_basis, bone.bone.matrix_local, **parent_args(bone)))
        return resolved[bone.name]

    basis = {name: bones[name].bone.convert_local_to_pose(
                 matrix, bones[name].bone.matrix_local, invert=True,
                 **parent_args(bones[name]))
             for name, matrix in targets.items()}
    for name, matrix in basis.items():
        bones[name].matrix_basis = matrix
