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
