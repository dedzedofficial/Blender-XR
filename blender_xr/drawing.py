# SPDX-License-Identifier: GPL-3.0-or-later
"""World-space menu drawn in XR, with no helper objects in the user's scene."""
import functools
import textwrap

import gpu
import numpy
from gpu_extras.batch import batch_for_shader
from mathutils import Vector
from . import materials, menus, version, icon_textures

# Official Blender UI artwork, rasterized to transparent PNGs by the asset build.
# Listed once per icon; every actionable wrist button should appear here.
_ICON_BY_ACTION = {action: icon for icon, actions in {
    'properties': '''
        BONE_AUTO_NAMES BONE_EDIT_MENU BONE_FLIP_NAMES BONE_OPERATIONS_MORE_MENU
        BONE_SETTINGS_MENU CREATOR_MENU CURVE_DISPLAY_MENU EDIT_MORE FOCUS_INPUT FOCUS_MENU
        HIER_CHAR_0 HIER_CHAR_1 HIER_CHAR_10 HIER_CHAR_11 HIER_CHAR_12 HIER_CHAR_13 HIER_CHAR_14
        HIER_CHAR_15 HIER_CHAR_16 HIER_CHAR_17 HIER_CHAR_18 HIER_CHAR_19 HIER_CHAR_2
        HIER_CHAR_20 HIER_CHAR_21 HIER_CHAR_22 HIER_CHAR_23 HIER_CHAR_24 HIER_CHAR_25
        HIER_CHAR_26 HIER_CHAR_3 HIER_CHAR_4 HIER_CHAR_5 HIER_CHAR_6 HIER_CHAR_7 HIER_CHAR_8
        HIER_CHAR_9 HIER_CHILD_NEXT HIER_CHILD_PREV HIER_RENAME HIER_RENAME_CASE
        HIER_RENAME_EDIT HIER_RENAME_NEXT HIER_SEARCH_NEXT MAT_PROPS MAT_RENAME_AUTO
        STUDIO_HEX_CHAR_0 STUDIO_HEX_CHAR_1 STUDIO_HEX_CHAR_2 STUDIO_HEX_CHAR_3
        STUDIO_HEX_CHAR_4 STUDIO_HEX_CHAR_5 STUDIO_HEX_CHAR_6 STUDIO_HEX_CHAR_7
        STUDIO_HEX_CHAR_8 STUDIO_HEX_CHAR_9 STUDIO_HEX_CHAR_A STUDIO_HEX_CHAR_B
        STUDIO_HEX_CHAR_C STUDIO_HEX_CHAR_D STUDIO_HEX_CHAR_E STUDIO_HEX_CHAR_F STUDIO_HEX_INPUT
        STUDIO_HEX_NEXT XR_ANIM_KEY_STATUS XR_ANIM_OBJECT_MENU XR_BRIDGE_QUADS_PREVIEW
        XR_BRIDGE_TWIST_NEG1 XR_BRIDGE_TWIST_NEG2 XR_BRIDGE_TWIST_POS1 XR_BRIDGE_TWIST_POS2
        XR_BRIDGE_TWIST_ZERO XR_CHAIN_SPACING_GENTLE XR_CHAIN_SPACING_MEDIUM
        XR_CHAIN_SPACING_PREVIEW XR_CHAIN_SPACING_STRONG XR_CURVE_NEXT XR_FACE_PLANE_FINE
        XR_FACE_PLANE_PREVIEW XR_FACE_PLANE_WIDE XR_INTERP_BEZIER XR_INTERP_CONSTANT
        XR_INTERP_LINEAR XR_INTERP_SELECT_MENU XR_LIGHT_PRESET_MENU XR_MARKER_MENU
        XR_MODIFIER_MANAGE XR_NUMERIC_MOVE_0 XR_NUMERIC_MOVE_1 XR_NUMERIC_MOVE_2
        XR_NUMERIC_MOVE_3 XR_NUMERIC_MOVE_4 XR_NUMERIC_MOVE_5 XR_NUMERIC_MOVE_6
        XR_NUMERIC_MOVE_7 XR_NUMERIC_MOVE_8 XR_NUMERIC_MOVE_9 XR_NUMERIC_MOVE_DECIMAL
        XR_NUMERIC_MOVE_DIGITS XR_NUMERIC_MOVE_SIGN XR_PAINT_RES_MENU XR_PERSIST_MODE
        XR_PICK_NEXT XR_PICK_PREV XR_PICK_PRIORITY XR_QUAD_FACE_STRIP_ADD
        XR_QUAD_FACE_STRIP_REPORT XR_QUAD_FLAT_FINE XR_QUAD_FLAT_WIDE XR_QUAD_GRID_PREVIEW
        XR_QUAD_HOLE_PREVIEW XR_QUAD_INSET_MEDIUM XR_QUAD_INSET_PREVIEW XR_QUAD_INSET_SMALL
        XR_QUAD_INSET_TINY XR_QUAD_PAIR_PREVIEW XR_QUAD_PLANARIZE_PREVIEW XR_QUAD_POLE_REPORT
        XR_QUAD_QUALITY_LENIENT XR_QUAD_QUALITY_NORMAL XR_QUAD_QUALITY_REPORT
        XR_QUAD_QUALITY_STRICT XR_QUAD_RELAX_GENTLE XR_QUAD_RELAX_MEDIUM XR_QUAD_RELAX_PREVIEW
        XR_QUAD_RELAX_STRONG XR_SHAPE_KEY_INFO XR_SHAPE_MUTE XR_SHAPE_RENAME_CASE
        XR_SHAPE_RENAME_MENU XR_SIM_BROAD XR_SIM_FINE XR_SIM_MEDIUM XR_SIM_MODE XR_SLOT_MODE
        XR_SNAP_AXIS_CURSOR XR_SNAP_AXIS_GLOBAL XR_SNAP_AXIS_LOCAL XR_SNAP_AXIS_OBJECT
        XR_SNAP_AXIS_WORLD XR_SPACING_PREVIEW XR_STRAIGHT_CHAIN_PREVIEW XR_STRAIGHT_FINE
        XR_STRAIGHT_WIDE XR_SYMMETRY_REPORT XR_SYMMETRY_TOL_BROAD XR_SYMMETRY_TOL_FINE
        XR_SYMMETRY_TOL_MEDIUM XR_TIME_FRAME_24 XR_TIME_FRAME_ZERO XR_TIME_MENU
        XR_TIME_PLAY_PAUSE XR_TIME_QUICK_MENU XR_TIME_RANGE_MENU XR_TOPO_REPORT
        XR_UV_BOUNDARY_REPORT XR_UV_DENSITY_BROAD XR_UV_DENSITY_FINE XR_UV_DENSITY_NORMAL
        XR_UV_DENSITY_REPORT XR_UV_ISLAND_REPORT XR_UV_MATCH_PREVIEW XR_UV_ORIENT_PREVIEW
        XR_UV_TEXEL_1024 XR_UV_TEXEL_2048 XR_UV_TEXEL_512 XR_UV_TEXEL_PREVIEW XR_UV_TILE_PREVIEW
        XR_UV_WINDING_REPORT XR_WELD_MEDIUM XR_WELD_PREVIEW XR_WELD_SMALL XR_WELD_TINY
        XR_WORLD_MENU
    ''',
    'modifier': '''
        CURVE_CYCLIC CURVE_HANDLE_MENU CURVE_HANDLE_TYPE_ALIGNED CURVE_HANDLE_TYPE_AUTO
        CURVE_HANDLE_TYPE_FREE CURVE_HANDLE_TYPE_VECTOR MODIFIER_MENU MOD_ARRAY
        MOD_ARRAY_EDIT_MENU MOD_CURVE_EDIT_MENU MOD_MIRROR_EDIT_MENU MOD_MIRROR_X MOD_MIRROR_Y
        MOD_MIRROR_Z MOD_SOLIDIFY MOD_TOGGLE WEIGHT_MIRROR_MENU WEIGHT_MIRROR_NEG_POS
        WEIGHT_MIRROR_POS_NEG XR_ARRAY_MODES_MENU XR_ARRAY_MODE_CONSTANT XR_ARRAY_MODE_RELATIVE
        XR_ASSEMBLY_PARENT XR_BOOL_DIFFERENCE XR_BOOL_INTERSECT XR_BOOL_MENU XR_BOOL_UNION
        XR_JOIN_JOIN XR_JOIN_LOOSE XR_JOIN_MATERIAL XR_JOIN_MENU XR_LIGHT_RECTANGLE
        XR_LIGHT_SHAPE_MENU XR_LIGHT_SQUARE XR_MIRROR_MERGE XR_MIRROR_X XR_MIRROR_Y XR_MIRROR_Z
        XR_MODIFIER_PREVIEW XR_MODIFIER_RESUME XR_PAINT_MIRROR_U XR_SHAPE_MIRROR_NEG_POS
        XR_SHAPE_MIRROR_POS_NEG XR_WORLD_FOG_MENU
    ''',
    'checkmark': '''
        BONE_REVEAL COLOR_APPLY CURVE_STROKE_CONFIRM HIER_RENAME_CONFIRM HIER_RENAME_SAVE
        HIER_SEARCH_DONE IMG_APPLY LOOP_CUT_APPLY RIG_EXIT_PAINT RIG_EXIT_POSE STUDIO_HEX_ACCEPT
        STUDIO_SAVE_0 STUDIO_SAVE_1 STUDIO_SAVE_2 STUDIO_SAVE_3 XR_BOOL_APPLY XR_BOOL_TOGGLE
        XR_BRIDGE_QUADS_COMMIT XR_CHAIN_SPACING_COMMIT XR_FACE_PLANE_COMMIT XR_FOG_TOGGLE
        XR_MIRROR_CLIP XR_MODIFIER_APPLY XR_NUMERIC_MOVE_APPLY XR_NUMERIC_MOVE_DONE
        XR_PAINT_SAVE XR_QUAD_GRID_COMMIT XR_QUAD_HOLE_COMMIT XR_QUAD_INSET_COMMIT
        XR_QUAD_PAIR_COMMIT XR_QUAD_PLANARIZE_COMMIT XR_QUAD_RELAX_COMMIT
        XR_SHAPE_CREATE_CONFIRM XR_SHAPE_RENAME_SAVE XR_SPACING_COMMIT XR_STRAIGHT_CHAIN_COMMIT
        XR_UV_MATCH_APPLY XR_UV_ORIENT_APPLY XR_UV_TEXEL_APPLY XR_UV_TILE_APPLY XR_WELD_APPROVE
    ''',
    'cancel': '''
        BONE_HIDE BONE_HIDE_OTHER BONE_SEL_NONE CURVE_STROKE_CANCEL HIER_RENAME_CANCEL
        HIER_RENAME_CLEAR STOP STUDIO_HEX_CANCEL XR_BRIDGE_QUADS_CANCEL XR_CHAIN_SPACING_CANCEL
        XR_CURVE_TARGET_CLEAR XR_FACE_PLANE_CANCEL XR_KEY_DELETE_CANCEL XR_MODIFIER_CANCEL
        XR_PICK_CLEAR XR_QUAD_GRID_CANCEL XR_QUAD_HOLE_CANCEL XR_QUAD_INSET_CANCEL
        XR_QUAD_PAIR_CANCEL XR_QUAD_PLANARIZE_CANCEL XR_QUAD_RELAX_CANCEL XR_SEL_NONE
        XR_SHAPE_CREATE_CANCEL XR_SHAPE_RENAME_CANCEL XR_SPACING_CANCEL XR_STRAIGHT_CHAIN_CANCEL
        XR_UV_MATCH_CANCEL XR_UV_ORIENT_CANCEL XR_UV_TEXEL_CANCEL XR_UV_TILE_CANCEL
        XR_WELD_CANCEL
    ''',
    'add': '''
        ADD_MENU BONE_FILL CURVE_ADD_POINT CURVE_NEW GEO_FILL MOD_COUNT_UP SLOT_ADD XR_ARRAY_NEW
        XR_ASSEMBLY_EMPTY XR_ASSEMBLY_EMPTY_ONLY XR_CURVE_NEW XR_FOG_ADD XR_JOIN_COPY
        XR_LIGHT_NEW_AREA XR_LIGHT_NEW_POINT XR_LIGHT_NEW_SPOT XR_LIGHT_NEW_SUN XR_MARKER_ADD
        XR_MIRROR_NEW XR_PAINT_NEW XR_SEL_GROW XR_WORLD_NEW
    ''',
    'object_data': '''
        BONE_SEPARATE CURVE_MENU CURVE_STROKE_CYCLE CURVE_STROKE_START FOCUS_COLLECTION
        FOCUS_ISOLATE HIER_CHILDREN HIER_MULTI HIER_ROW_0 HIER_ROW_1 HIER_ROW_2 HIER_ROW_3
        HIER_ROW_4 HIER_ROW_5 HIER_ROW_6 HIER_SELECT LAYOUT_MENU MAT_SLOTS MODE_OBJECT
        OBJECT_ADVANCED PARENT_OBJECT SCENE_MENU SELECT_EDGE SLOT_ASSIGN SLOT_NEXT SLOT_PREV
        XR_ARRAY_MODE_OBJECT XR_ASSEMBLY_CHILDREN_SELECT XR_ASSEMBLY_MENU
        XR_ASSEMBLY_PARENT_SELECT XR_FACE_PLANE_LOCAL XR_FLAT_LOCAL XR_FLAT_WORLD XR_LIGHT_MENU
        XR_LIGHT_OPEN_ACTIVE XR_MIRROR_TARGET XR_REFLECT_SPACE XR_SNAP_CENTER_OBJECT
        XR_SPACING_LOCAL XR_STRAIGHT_LOCAL
    ''',
    'cursor': '''
        BONE_SELECT BONE_SELECT_MENU BONE_SEL_ALL BONE_SEL_INVERT FOCUS_PICK HIER_SEARCH SELECT
        XR_CURVE_TARGET XR_FLAT_ACTIVE XR_FLAT_CENTER XR_FLAT_CURSOR XR_FLAT_MAX XR_FLAT_MIN
        XR_MEASURE_CAPTURE XR_PICK_EXTRA_WIDE XR_PICK_MENU XR_PICK_NARROW XR_PICK_NORMAL
        XR_PICK_TOGGLE XR_PICK_WIDE XR_REFLECT_PIVOT XR_SEL_ALL XR_SEL_INVERT XR_SEL_MENU
        XR_SNAP_CENTER_CURSOR XR_SNAP_LOCAL_CENTER XR_SNAP_LOCAL_VERTS XR_SNAP_MENU
        XR_SNAP_WORLD_CENTER XR_SNAP_WORLD_VERTS
    ''',
    'mesh_data': '''
        BONE_SPLIT BONE_SUBDIVIDE FLIP_NORMALS FOCUS_STATS FOCUS_XRAY GEOMETRY_ADVANCED
        GEO_BRIDGE GEO_RECALC LOOP_CUT_MENU MERGE MODE_EDIT RECALC RIG_AUDIT RIG_SELECT_MESH
        SELECT_VERT WEIGHT_INFLUENCE_AUDIT XR_BRIDGE_QUADS_MENU XR_CHAIN_SPACING_MENU
        XR_EDGE_MARK_MENU XR_EDGE_MARK_SEAM XR_EDGE_MARK_SHARP XR_FACE_PLANE_MENU
        XR_INTERP_SHAPE_MENU XR_JOIN_SELECTED XR_PERSIST_LOAD_A XR_PERSIST_LOAD_B
        XR_PERSIST_LOAD_C XR_PERSIST_MENU XR_PICK_THROUGH XR_QUAD_FACE_STRIP_A
        XR_QUAD_FACE_STRIP_ALL XR_QUAD_FACE_STRIP_B XR_QUAD_FACE_STRIP_MENU XR_QUAD_GRID_MENU
        XR_QUAD_HOLE_MENU XR_QUAD_INSET_MENU XR_QUAD_PAIR_MENU XR_QUAD_PLANARIZE_MENU
        XR_QUAD_POLE_3 XR_QUAD_POLE_5 XR_QUAD_POLE_ALL XR_QUAD_POLE_BOUNDARY XR_QUAD_POLE_MENU
        XR_QUAD_POLE_NONMANIFOLD XR_QUAD_POLE_NONQUAD XR_QUAD_QUALITY_ALL
        XR_QUAD_QUALITY_CORNERS XR_QUAD_QUALITY_MENU XR_QUAD_QUALITY_STRETCHED
        XR_QUAD_QUALITY_WARPED XR_QUAD_RELAX_MENU XR_SEL_BOUNDARY XR_SEL_BOUNDARY_CHAIN
        XR_SEL_DIAGNOSTICS_MENU XR_SEL_EDGE_LOOP XR_SEL_EDGE_RING XR_SEL_LINKED
        XR_SEL_LOOPS_MENU XR_SEL_LOOSE XR_SEL_NONMANIFOLD XR_SEL_SEAM_CHAIN XR_SEL_SHARP
        XR_SEL_SHARP_CHAIN XR_SEL_SIMILAR_MENU XR_SHAPE_CREATE_BASIS XR_SHAPE_CREATE_KEY
        XR_SHAPE_DEFORM_MENU XR_SHAPE_KEYFRAMES_MENU XR_SHAPE_KEY_0 XR_SHAPE_KEY_1
        XR_SHAPE_KEY_CURRENT XR_SHAPE_KEY_HALF XR_SHAPE_MANAGE_MENU XR_SHAPE_MENU XR_SHAPE_NEXT
        XR_SHAPE_PREVIOUS XR_SHAPE_VALUE_HALF XR_SHAPE_VALUE_ONE XR_SHAPE_VALUE_ZERO
        XR_SIM_EDGE_SEAM XR_SIM_EDGE_SHARP XR_SIM_FACE_AREA XR_SIM_FACE_NORMAL XR_SIM_FACE_SIDES
        XR_SIM_VERT_VALENCE XR_SLOT_LOAD_A XR_SLOT_LOAD_B XR_SLOT_LOAD_C XR_SLOT_MENU
        XR_SNAP_AXIS_ACTIVE XR_STRAIGHT_CHAIN_MENU XR_SYMMETRY_AUDIT_MENU XR_SYMMETRY_AXIS_X
        XR_SYMMETRY_AXIS_Y XR_SYMMETRY_AXIS_Z XR_SYMMETRY_SELECT_MISSING
        XR_SYMMETRY_SELECT_VALENCE XR_TOPO_AUDIT_MENU XR_TOPO_SELECT_LOOSE XR_TOPO_SELECT_NGONS
        XR_TOPO_SELECT_NONQUADS XR_TOPO_SELECT_POLES XR_TOPO_SELECT_TRIANGLES
        XR_TOPO_SELECT_ZERO_AREA XR_WELD_MENU
    ''',
    'duplicate': '''
        BONE_DUPLICATE DUPLICATE MAT_DUP OBJ_DUPLICATE XR_JOIN_EXTRACT XR_SHAPE_DUPLICATE
    ''',
    'light_data': '''
        XR_LIGHT_FLICKER XR_LIGHT_KELVIN_2700 XR_LIGHT_KELVIN_4000 XR_LIGHT_KELVIN_6500
    ''',
    'material': '''
        STUDIO_RGB STUDIO_RGB_B_DOWN STUDIO_RGB_B_UP STUDIO_RGB_G_DOWN STUDIO_RGB_G_UP
        STUDIO_RGB_R_DOWN STUDIO_RGB_R_UP STUDIO_VALUE_DOWN STUDIO_VALUE_UP STUDIO_WHEEL
        STUDIO_WHEEL_PICK
    ''',
    'delete': '''
        BONE_DELETE BONE_DISSOLVE CURVE_DEL_POINT DELETE_GEOM DELETE_OBJECT GEO_DISSOLVE_EDGE
        GEO_DISSOLVE_VERT HIER_RENAME_DELETE HIER_SEARCH_DELETE IMG_CLEAR MAT_DELETE
        MOD_COUNT_DOWN MOD_REMOVE PARENT_CLEAR SLOT_REMOVE STUDIO_HEX_DELETE WEIGHT_ERASE
        XR_ARRAY_TARGET_CLEAR XR_ASSEMBLY_CLEAR XR_BOOL_REMOVE XR_EDGE_CLEAR_SEAM
        XR_EDGE_CLEAR_SHARP XR_FOG_REMOVE XR_KEY_DELETE_CONFIRM XR_KEY_DELETE_MENU
        XR_MARKER_REMOVE XR_MIRROR_TARGET_CLEAR XR_NUMERIC_MOVE_CLEAR XR_NUMERIC_MOVE_DELETE
        XR_PAINT_CLEAR XR_PAINT_ERASE XR_PERSIST_CLEAR_A XR_PERSIST_CLEAR_B XR_PERSIST_CLEAR_C
        XR_SEL_SHRINK XR_SHAPE_RENAME_CLEAR XR_SHAPE_RENAME_DELETE XR_SLOT_CLEAR_A
        XR_SLOT_CLEAR_B XR_SLOT_CLEAR_C
    ''',
    'transform_move': '''
        BONE_MOVE BONE_MOVE_HEAD BONE_MOVE_TAIL CURVE_HANDLE_LEFT CURVE_HANDLE_RIGHT
        CURVE_MOVE_POINT LAYOUT_ALIGN_X LAYOUT_ALIGN_Y LAYOUT_ALIGN_Z LOOP_POS_LEFT
        LOOP_POS_RIGHT MOVE MOVE_EDIT OBJ_SNAP UV_U_DOWN UV_U_UP UV_V_DOWN UV_V_UP
        WEIGHT_TARGET_DOWN WEIGHT_TARGET_UP XR_ANIM_KEY_LOC_X XR_ANIM_KEY_LOC_Y
        XR_ANIM_KEY_LOC_Z XR_ARRAY_X_DOWN XR_ARRAY_X_UP XR_ARRAY_Y_DOWN XR_ARRAY_Y_UP
        XR_ARRAY_Z_DOWN XR_ARRAY_Z_UP XR_CURVE_AXIS_NEG_X XR_CURVE_AXIS_NEG_Y
        XR_CURVE_AXIS_NEG_Z XR_CURVE_AXIS_POS_X XR_CURVE_AXIS_POS_Y XR_CURVE_AXIS_POS_Z
        XR_INTERP_PICK_LOC_X XR_INTERP_PICK_LOC_Y XR_INTERP_PICK_LOC_Z XR_LIGHT_MOVE
        XR_MEASURE_MENU XR_MEASURE_X_NEG XR_MEASURE_X_POS XR_MEASURE_Y_NEG XR_MEASURE_Y_POS
        XR_MEASURE_Z_NEG XR_MEASURE_Z_POS XR_NUDGE_10CM XR_NUDGE_1CM XR_NUDGE_1M XR_NUDGE_1MM
        XR_NUDGE_MENU XR_NUDGE_X_NEG XR_NUDGE_X_POS XR_NUDGE_Y_NEG XR_NUDGE_Y_POS XR_NUDGE_Z_NEG
        XR_NUDGE_Z_POS XR_NUMERIC_MOVE_AXIS_X XR_NUMERIC_MOVE_AXIS_Y XR_NUMERIC_MOVE_AXIS_Z
        XR_NUMERIC_MOVE_MENU XR_NUMERIC_MOVE_SPACE XR_SNAP_AXIS_MENU XR_SNAP_AXIS_X
        XR_SNAP_AXIS_Y XR_SNAP_AXIS_Z XR_SURFACE_MENU XR_SURFACE_OFFSET_DOWN
        XR_SURFACE_OFFSET_UP XR_SURFACE_PLACE
    ''',
    'transform_rotate': '''
        BONE_FLIP_DIRECTION BONE_RECALC_ROLL BONE_ROLL_DOWN BONE_ROLL_UP BONE_ROTATE
        OBJ_RESET_ROT ROTATE ROTATE_EDIT ROT_X_NEG ROT_X_POS ROT_Y_NEG ROT_Y_POS ROT_Z_NEG
        ROT_Z_POS TURN_TOGGLE UV_ROT_DOWN UV_ROT_UP XR_ANIM_KEY_ROT_X XR_ANIM_KEY_ROT_Y
        XR_ANIM_KEY_ROT_Z XR_INTERP_PICK_ROT_X XR_INTERP_PICK_ROT_Y XR_INTERP_PICK_ROT_Z
        XR_LIGHT_AIM XR_LIGHT_ANGLE_DOWN XR_LIGHT_ANGLE_UP XR_MEASURE_SPACE XR_NUDGE_SPACE
        XR_SURFACE_ALIGN
    ''',
    'transform_scale': '''
        BONE_SCALE CURVE_BEVEL_DOWN CURVE_BEVEL_RES_DOWN CURVE_BEVEL_RES_UP CURVE_BEVEL_UP
        CURVE_RES_DOWN CURVE_RES_UP FASTER LAYOUT_DISTRIBUTE_X LAYOUT_DISTRIBUTE_Y
        LAYOUT_DISTRIBUTE_Z LESS LOOP_CUT_LESS LOOP_CUT_MORE MOD_THICK_DOWN MOD_THICK_UP MORE
        SCALE SCALE_EDIT SLOWER STEP_MENU UV_SCALE_DOWN UV_SCALE_UP WEIGHT_MIRROR_1MM
        WEIGHT_MIRROR_2CM WEIGHT_MIRROR_5MM WEIGHT_RADIUS_DOWN WEIGHT_RADIUS_UP
        XR_ANIM_KEY_SCALE_X XR_ANIM_KEY_SCALE_Y XR_ANIM_KEY_SCALE_Z XR_ARRAY_COUNT_DOWN
        XR_ARRAY_COUNT_UP XR_FLAT_MENU XR_FLAT_X XR_FLAT_Y XR_FLAT_Z XR_FOG_DENSITY_DOWN
        XR_FOG_DENSITY_UP XR_FOG_SCATTER_DOWN XR_FOG_SCATTER_UP XR_INTERP_PICK_SCALE_X
        XR_INTERP_PICK_SCALE_Y XR_INTERP_PICK_SCALE_Z XR_LIGHT_BLEND_DOWN XR_LIGHT_BLEND_UP
        XR_LIGHT_CONE_DOWN XR_LIGHT_CONE_UP XR_LIGHT_HEIGHT_DOWN XR_LIGHT_HEIGHT_UP
        XR_LIGHT_POWER_DOWN XR_LIGHT_POWER_UP XR_LIGHT_RADIUS_DOWN XR_LIGHT_RADIUS_UP
        XR_LIGHT_WIDTH_DOWN XR_LIGHT_WIDTH_UP XR_MIRROR_THRESHOLD_DOWN XR_MIRROR_THRESHOLD_UP
        XR_PAINT_OPACITY_DOWN XR_PAINT_OPACITY_UP XR_PAINT_RADIUS_DOWN XR_PAINT_RADIUS_UP
        XR_REFLECT_MENU XR_REFLECT_X XR_REFLECT_Y XR_REFLECT_Z XR_SHAPE_TOL_1MM XR_SHAPE_TOL_2CM
        XR_SHAPE_TOL_5MM XR_SHAPE_VALUE_DOWN XR_SHAPE_VALUE_FINE_DOWN XR_SHAPE_VALUE_FINE_UP
        XR_SHAPE_VALUE_UP XR_SIM_EDGE_LENGTH XR_SPACING_MENU XR_SPACING_X XR_SPACING_Y
        XR_SPACING_Z XR_STRAIGHT_EVEN XR_STRAIGHT_PROJECT XR_WORLD_POWER_DOWN XR_WORLD_POWER_UP
    ''',
    'world': '''
        XR_FACE_PLANE_WORLD XR_SNAP_CENTER_WORLD XR_SPACING_WORLD XR_STRAIGHT_WORLD
    ''',
    'uv': '''
        UV_CLEAR_SEAM UV_CUBE UV_MARK_SEAM UV_MENU UV_PACK UV_PLANAR UV_RESET UV_SMART
        UV_TRANSFORM_MENU UV_UNWRAP XR_UV_BOUNDARY_ALL XR_UV_BOUNDARY_MENU XR_UV_BOUNDARY_SEAMS
        XR_UV_BOUNDARY_SPLITS XR_UV_DENSITY_ALL XR_UV_DENSITY_COLLAPSED XR_UV_DENSITY_MENU
        XR_UV_DENSITY_UNEVEN XR_UV_ISLAND_MENU XR_UV_ISLAND_SELECT_ACTIVE
        XR_UV_ISLAND_SELECT_LARGEST XR_UV_ISLAND_SELECT_SMALLEST XR_UV_MATCH_MENU
        XR_UV_ORIENT_ALIGN_U XR_UV_ORIENT_ALIGN_V XR_UV_ORIENT_CCW XR_UV_ORIENT_CW
        XR_UV_ORIENT_FLIP_U XR_UV_ORIENT_FLIP_V XR_UV_ORIENT_HALF XR_UV_ORIENT_MENU
        XR_UV_TEXEL_CENTER XR_UV_TEXEL_EDGE XR_UV_TEXEL_MENU XR_UV_TILE_DL XR_UV_TILE_DOWN
        XR_UV_TILE_DR XR_UV_TILE_LEFT XR_UV_TILE_MOVE_MENU XR_UV_TILE_RIGHT XR_UV_TILE_UL
        XR_UV_TILE_UP XR_UV_TILE_UR XR_UV_WINDING_ALL XR_UV_WINDING_COLLAPSED XR_UV_WINDING_MENU
        XR_UV_WINDING_MIXED
    ''',
    'bone_data': '''
        BONE_CLEAR_PARENT BONE_CONNECT BONE_PARENT BONE_SEL_CHILD BONE_SEL_LINKED
        BONE_SEL_PARENT HIER_PARENT RIG_ADD_BONE
    ''',
    'object_datamode': '''
        MODE MODE_MENU RIG_EDIT_TOGGLE
    ''',
    'mod_vertex_weight': '''
        BONE_DEFORM MODE_WEIGHT_PAINT PARENT_EMPTY RIG_CLEAN RIG_WEIGHT WEIGHT_EXACT
        WEIGHT_GROUP_NEXT WEIGHT_GROUP_PREV WEIGHT_LIMIT_FOUR WEIGHT_NORMALIZE_ALL
        WEIGHT_PRECISION_MENU WEIGHT_STRENGTH_DOWN WEIGHT_STRENGTH_UP WEIGHT_TARGET_FULL
        WEIGHT_TARGET_HALF WEIGHT_TARGET_ZERO
    ''',
    'mod_armature': '''
        BONE_SEL_MIRROR BONE_SYMMETRIZE PARENT_AUTO PARENT_ENVELOPE PARENT_MENU RIG_BIND
        RIG_BIND_EMPTY
    ''',
    'armature_data': '''
        PARENT_ARMATURE RIG_CREATE RIG_MENU RIG_SELECT_ARMATURE WEIGHT_PICK_BONE
        XR_POSE_SHOW_REST
    ''',
    'mesh_cube': '''
        ADD_CUBE SELECT_FACE SLOT_SELECT_FACES SUBDIVIDE
    ''',
    'mesh_uvsphere': '''
        ADD_SPHERE
    ''',
    'mesh_cylinder': '''
        ADD_CYLINDER
    ''',
    'mesh_cone': '''
        ADD_CONE
    ''',
    'mesh_torus': '''
        ADD_TORUS
    ''',
    'mesh_plane': '''
        ADD_PLANE
    ''',
    'undo': '''
        XR_GUIDE_PREV BACK BONE_POSE_RESET_ALL BONE_POSE_RESET_SELECTED CURVE_PREV FOCUS_RESTORE HIER_BACK
        HIER_PREV HIER_UP UNDO WEIGHT_TARGET_CLEAR XR_ANIM_KEY_PREVIOUS XR_JOIN_RESTORE
        XR_MARKER_PREVIOUS XR_MEASURE_CLEAR XR_SHAPE_KEY_PREVIOUS XR_SHAPE_RESET
        XR_TIME_END_MINUS_1 XR_TIME_END_MINUS_10 XR_TIME_PREV XR_TIME_PREV_10 XR_TIME_REVERSE
        XR_TIME_SET_START XR_TIME_START XR_TIME_START_MINUS_1 XR_TIME_START_MINUS_10
    ''',
    'redo': '''
        XR_GUIDE_NEXT CURVE_NEXT HIER_NEXT MENU_PAGE_NEXT REDO XR_ANIM_KEY_NEXT XR_ARRAY_NEXT XR_MARKER_NEXT
        XR_MIRROR_NEXT XR_PAINT_NEXT XR_SHAPE_KEY_NEXT XR_SHAPE_RENAME_NEXT XR_TIME_END
        XR_TIME_END_PLUS_1 XR_TIME_END_PLUS_10 XR_TIME_NEXT XR_TIME_NEXT_10 XR_TIME_SET_END
        XR_TIME_START_PLUS_1 XR_TIME_START_PLUS_10
    ''',
    'save_as': '''
        SAVE XR_PERSIST_SAVE_A XR_PERSIST_SAVE_B XR_PERSIST_SAVE_C XR_SLOT_SAVE_A XR_SLOT_SAVE_B
        XR_SLOT_SAVE_C
    ''',
    'extrude_region': '''
        BONE_EXTRUDE EXTRUDE
    ''',
    'bevel': '''
        BEVEL KNIFE
    ''',
    'inset_faces': '''
        INSET
    ''',
    'pose_hlt': '''
        BONE_IK_2 BONE_IK_3 RIG_POSE XR_ANIM_POSE_MENU XR_POSE_SHOW_POSE
    ''',
    'brush_data': '''
        COLOR_ADJUST_MENU COLOR_BLACK COLOR_BLUE COLOR_CYAN COLOR_GREEN COLOR_ORANGE
        COLOR_PALETTE COLOR_PICK COLOR_PINK COLOR_PURPLE COLOR_RED COLOR_WHITE COLOR_YELLOW
        STUDIO_HEX_LOAD STUDIO_HSV STUDIO_HUE_SLIDER STUDIO_LOAD_0 STUDIO_LOAD_1 STUDIO_LOAD_2
        STUDIO_LOAD_3 STUDIO_PICK STUDIO_SAT_SLIDER STUDIO_SWATCHES STUDIO_VAL_SLIDER
        WEIGHT_BRUSH WEIGHT_SAMPLE WEIGHT_SMOOTH WEIGHT_TUNE_MENU WEIGHT_USE_SAMPLE
        XR_FOG_COLOR_PICK XR_LIGHT_COLOR_BLUE XR_LIGHT_COLOR_COOL XR_LIGHT_COLOR_GREEN
        XR_LIGHT_COLOR_MENU XR_LIGHT_COLOR_PICKER XR_LIGHT_COLOR_RED XR_LIGHT_COLOR_WARM
        XR_LIGHT_COLOR_WHITE XR_LIGHT_PRESET_CANDLE XR_LIGHT_PRESET_HORROR XR_LIGHT_PRESET_MOON
        XR_LIGHT_PRESET_NEON XR_LIGHT_PRESET_TORCH XR_PAINT_BRUSH XR_PAINT_FILL XR_PAINT_MENU
        XR_WORLD_COLOR_COOL XR_WORLD_COLOR_DARK XR_WORLD_COLOR_DUSK XR_WORLD_COLOR_MENU
        XR_WORLD_COLOR_PICK XR_WORLD_COLOR_WARM XR_WORLD_COLOR_WHITE
    ''',
    'preferences': '''
        BONE_LOCK HIER_LOCK HIER_REFRESH TURBO
    ''',
    'node_material': '''
        COLOR_MENU COLOR_STUDIO_MENU MATERIALS MATERIAL_MENU MAT_ALPHA_DOWN MAT_ALPHA_UP
        MAT_EMIT_DOWN MAT_EMIT_UP MAT_METAL_DOWN MAT_METAL_UP MAT_NEW MAT_ROUGH_DOWN
        MAT_ROUGH_UP MAT_SYNC STUDIO_LOCAL STUDIO_READ STUDIO_SHARED XR_WORLD_NODES
    ''',
    'image_data': '''
        IMG_NEXT IMG_PREV MAT_TEXTURES
    ''',
    'image': '''
        IMG_CHECKER IMG_DIRECTION IMG_GRID MAT_PREVIEW UV_PREVIEW XR_PAINT_RES_1024
        XR_PAINT_RES_256 XR_PAINT_RES_512
    ''',
    None: '''
        PANEL
    ''',
    'view_camera': '''
        XR_GUIDE_MENU FLY_TOGGLE HIER_VISIBILITY NAV_MENU RESET
    ''',
}.items() for action in actions.split()}
_IMAGE_SHADER = None


def _draw_icon_texture(texture, corners):
    """Draw one transparent icon texture on a world-space quad."""
    global _IMAGE_SHADER
    if _IMAGE_SHADER is None:
        _IMAGE_SHADER = gpu.shader.from_builtin('IMAGE')
    batch = batch_for_shader(
        _IMAGE_SHADER, 'TRI_FAN',
        {'pos': corners, 'texCoord': ((0, 0), (1, 0), (1, 1), (0, 1))},
    )
    _IMAGE_SHADER.bind()
    _IMAGE_SHADER.uniform_sampler('image', texture)
    batch.draw(_IMAGE_SHADER)

FONT = {
'A':['01110','10001','10001','11111','10001','10001','10001'],
'B':['11110','10001','10001','11110','10001','10001','11110'],
'C':['01111','10000','10000','10000','10000','10000','01111'],
'D':['11110','10001','10001','10001','10001','10001','11110'],
'E':['11111','10000','10000','11110','10000','10000','11111'],
'F':['11111','10000','10000','11110','10000','10000','10000'],
'G':['01111','10000','10000','10111','10001','10001','01111'],
'H':['10001','10001','10001','11111','10001','10001','10001'],
'I':['11111','00100','00100','00100','00100','00100','11111'],
'J':['00111','00010','00010','00010','10010','10010','01100'],
'K':['10001','10010','10100','11000','10100','10010','10001'],
'L':['10000','10000','10000','10000','10000','10000','11111'],
'M':['10001','11011','10101','10101','10001','10001','10001'],
'N':['10001','11001','10101','10011','10001','10001','10001'],
'O':['01110','10001','10001','10001','10001','10001','01110'],
'P':['11110','10001','10001','11110','10000','10000','10000'],
'Q':['01110','10001','10001','10001','10101','10010','01101'],
'R':['11110','10001','10001','11110','10100','10010','10001'],
'S':['01111','10000','10000','01110','00001','00001','11110'],
'T':['11111','00100','00100','00100','00100','00100','00100'],
'U':['10001','10001','10001','10001','10001','10001','01110'],
'V':['10001','10001','10001','10001','10001','01010','00100'],
'W':['10001','10001','10001','10101','10101','10101','01010'],
'X':['10001','10001','01010','00100','01010','10001','10001'],
'Y':['10001','10001','01010','00100','00100','00100','00100'],
'Z':['11111','00001','00010','00100','01000','10000','11111'],
'0':['01110','10001','10011','10101','11001','10001','01110'],
'1':['00100','01100','00100','00100','00100','00100','01110'],
'2':['01110','10001','00001','00010','00100','01000','11111'],
'3':['11110','00001','00001','01110','00001','00001','11110'],
'4':['00010','00110','01010','10010','11111','00010','00010'],
'5':['11111','10000','10000','11110','00001','00001','11110'],
'6':['01110','10000','10000','11110','10001','10001','01110'],
'7':['11111','00001','00010','00100','01000','01000','01000'],
'8':['01110','10001','10001','01110','10001','10001','01110'],
'9':['01110','10001','10001','01111','00001','00001','01110'],
'.':['00000','00000','00000','00000','00000','00100','00100'],
'-':['00000','00000','00000','11111','00000','00000','00000'],
':':['00000','00100','00100','00000','00100','00100','00000'],
'/':['00001','00001','00010','00100','01000','10000','10000'],
'+':['00000','00100','00100','11111','00100','00100','00000'],
' ':['00000']*7,
'%':['11001','11010','00010','00100','01000','01011','10011'],
'(':['00010','00100','01000','01000','01000','00100','00010'],
')':['01000','00100','00010','00010','00010','00100','01000'],
',':['00000','00000','00000','00000','00100','00100','01000'],
';':['00000','00100','00100','00000','00100','00100','01000'],
"'":['00100','00100','01000','00000','00000','00000','00000'],
'=':['00000','00000','11111','00000','11111','00000','00000'],
'_':['00000','00000','00000','00000','00000','00000','11111'],
'<':['00010','00100','01000','10000','01000','00100','00010'],
'>':['01000','00100','00010','00001','00010','00100','01000'],
'?':['01110','10001','00001','00010','00100','00000','00100'],
'!':['00100','00100','00100','00100','00100','00000','00100'],
'#':['01010','01010','11111','01010','11111','01010','01010'],
}


def rectangle_points(x, y, w, h):
    return [(x,y),(x+w,y),(x+w,y+h),(x,y),(x+w,y+h),(x,y+h)]


@functools.lru_cache(maxsize=512)
def _text_points(label, x, y, pixel):
    """Flat triangle corners for one string; most strings repeat every frame."""
    points = []
    for i, char in enumerate(label.upper()):
        for row, line in enumerate(FONT.get(char, FONT[' '])):
            for col, value in enumerate(line):
                if value == '1':
                    points.extend(rectangle_points(
                        x + i*6*pixel + col*pixel, y - row*pixel, pixel*0.86, pixel*0.86))
    return numpy.array(points, dtype='f4').reshape(-1, 2)


def draw_text(menu, shader, label, x, y, pixel=0.0030, depth=0.0015,
              color=(0.88, 0.95, 1, 1)):
    """Draw panel text for one eye without rebuilding glyphs in Python."""
    flat = _text_points(label, x, y, pixel)
    if len(flat):
        origin = numpy.array(menu.world(0, 0, depth), dtype='f4')
        axes = numpy.array((menu.right, menu.up), dtype='f4') * menu.scale
        draw_batch(shader, 'TRIS', origin + flat @ axes, color)


def fitted(label, width, largest):
    """Largest glyph size, up to a limit, that keeps a label inside a width."""
    return min(largest, width / (max(len(label), 1) * 6))


def draw_summary(menu, shader, label, swatch=None):
    """One line of tool, colour or UV state in the lower header strip."""
    points = [menu.world(px, py, 0.0019) for px, py in rectangle_points(-0.225, 0.1655, 0.45, 0.0205)]
    draw_batch(shader, 'TRIS', points, (0.025, 0.13, 0.17, 1))
    x = -0.207
    if swatch is not None:
        points = [menu.world(px, py, 0.0021) for px, py in rectangle_points(x, 0.1685, 0.030, 0.0145)]
        draw_batch(shader, 'TRIS', points, swatch)
        x += 0.038
    draw_text(menu, shader, label, x, 0.1815, fitted(label, 0.207 - x, 0.0021), 0.0021)


_FRIENDLY = {
    'MODE_OBJECT':'OBJECT', 'MODE_EDIT':'EDIT', 'SELECT_VERT':'VERTEX',
    'SELECT_EDGE':'EDGE', 'SELECT_FACE':'FACE', 'MOVE_EDIT':'MOVE SEL',
    'SCALE_EDIT':'SCALE SEL', 'ROTATE_EDIT':'ROTATE SEL', 'ADD_MENU':'SHAPES',
    'MATERIAL_MENU':'MATERIALS', 'NAV_MENU':'TRAVEL', 'RIG_MENU':'RIGGING',
    'DELETE_OBJECT':'DELETE OBJ', 'DELETE_GEOM':'DELETE GEO', 'EDIT_MORE':'MORE',
    'OBJECT_ADVANCED':'OBJECT', 'GEOMETRY_ADVANCED':'GEOMETRY',
    'XR_GUIDE_MENU':'GUIDE', 'XR_GUIDE_PREV':'PREVIOUS', 'XR_GUIDE_NEXT':'NEXT TIP',
    'RIG_CREATE':'ARMATURE', 'RIG_ADD_BONE':'ADD BONE',
    'RIG_BIND_EMPTY':'EMPTY GROUPS', 'RIG_BIND':'AUTO WEIGHTS',
    'RIG_WEIGHT':'WEIGHT PAINT', 'RIG_CLEAN':'CLEAN WEIGHTS',
    'RIG_POSE':'POSE TEST', 'RIG_AUDIT':'AUDIT MESH',
}


def button_label(label, action):
    """Readable caption shared by the wrist grid and the radial menu."""
    return label or _FRIENDLY.get(action) or action.removesuffix('_MENU').replace('_', ' ')


def button_rect(index):
    col, row = index % 2, index // 2
    return (-0.207 + col * 0.211, 0.117 - row * 0.052, 0.198, 0.045)


class Menu:
    def __init__(self):
        self.center = Vector()
        self.right = Vector((1, 0, 0))
        self.up = Vector((0, 0, 1))
        self.normal = Vector((0, -1, 0))
        self.scale = 1.0
        self.visible = True
        self.ready = False
        self.page = 'TOOLS'

    @property
    def page(self):
        return self._page

    @page.setter
    def page(self, value):
        if value != getattr(self, '_page', None):
            self.chunk = 0
        self._page = value

    @property
    def buttons(self):
        """Every button on the page; the radial menu paginates this itself."""
        return menus.buttons(self.page)

    @property
    def cells(self):
        """The buttons currently shown on the classic 12-cell wrist menu."""
        return menus.cells(self.page, self.chunk)

    def position(self, hand, viewer, scale):
        self.scale = max(scale, 1e-6)
        self.center = hand + Vector((0, 0, 0.25)) * self.scale
        normal = viewer - self.center
        if normal.length < 1e-6:
            self.ready = False
            return
        self.normal = normal.normalized()
        right = Vector((0, 0, 1)).cross(self.normal)
        if right.length < 1e-6:
            right = Vector((1, 0, 0))
        self.right = right.normalized()
        self.up = self.normal.cross(self.right).normalized()
        self.ready = True

    def world(self, x, y, depth=0):
        return self.center + (self.right*x + self.up*y + self.normal*depth)*self.scale

    def hit(self, origin, direction):
        if not self.visible or not self.ready:
            return None, None
        denom = direction.dot(self.normal)
        if abs(denom) < 1e-7:
            return None, None
        t = (self.center-origin).dot(self.normal)/denom
        if t <= 0:
            return None, None
        pos = origin + direction*t
        local = (pos-self.center)/self.scale
        x, y = local.dot(self.right), local.dot(self.up)
        if not (-0.222 <= x <= 0.222 and -0.34 <= y <= 0.23):
            return None, None
        for i, (_, action) in enumerate(self.cells):
            bx, by, w, h = button_rect(i)
            if bx <= x <= bx+w and by <= y <= by+h:
                return action, pos
        return 'PANEL', pos

    def draw(self, shader, tool, hover, step, status, settings=None, selection='', select_mode='FACE'):
        if not self.ready or not self.visible:
            return
        def rect(x,y,w,h,color,depth=0):
            draw_batch(shader, 'TRIS', [self.world(px,py,depth)
                       for px,py in rectangle_points(x,y,w,h)], color)
        def text(label,x,y,pixel=0.0030):
            draw_text(self, shader, label, x, y, pixel)
        rect(-0.225,-0.34,0.45,0.57,(0.015,0.025,0.04,0.98))
        rect(-0.225,0.166,0.45,0.064,(0.025,0.13,0.17,1),0.0003)
        text('MESH XR / '+menus.title(self.page),-0.207,0.2145,
             fitted('MESH XR / '+menus.title(self.page),0.414,0.00275))
        swatch=None
        if settings and self.page=='TRAVEL':
            summary=('FLY ' if settings.fly_mode else 'WALK ')+format(settings.move_speed,'.1f')+' / '+settings.turn_mode
        elif settings and self.page in {'MATERIALS','MATERIAL_ADJUST'}:
            color=tuple(float(v) for v in settings.object_color[:4])
            swatch=color
            summary=materials.color_summary(color)
        elif self.page in {'EDIT','EDIT_MORE'}:
            display_tool={'MOVE_FACE':'MOVE SELECTED','SCALE_FACE':'SCALE SELECTED'}.get(tool,tool.replace('_',' '))
            summary=select_mode+' / '+display_tool+' / '+format(step,'.3f')
        else:
            summary=tool.replace('_',' ')+' / STEP '+format(step,'.3f')
        draw_summary(self, shader, summary, swatch)
        mode_actions={'SELECT_VERT':'VERT','SELECT_EDGE':'EDGE','SELECT_FACE':'FACE'}
        tool_actions={'MOVE_FACE':'MOVE_EDIT','SCALE_FACE':'SCALE_EDIT'}
        for i,(label,action) in enumerate(self.cells):
            if action=='PANEL':
                continue  # reserved for slider, wheel or preview overlays
            bx,by,w,h=button_rect(i)
            color=materials.PRESET_COLORS.get(action,(0.06,0.12,0.18,1))
            selected = (action==tool or action==tool_actions.get(tool) or
                        mode_actions.get(action)==select_mode or (settings and (
                (action=='TURBO' and settings.fast_flight) or
                (action=='FLY_TOGGLE' and settings.fly_mode))))
            if selected:
                color=(0.025,0.35,0.35,1)
            if action==hover:
                color=(0.12,0.42,0.55,1)
            rect(bx,by,w,h,color,0.0005)
            icon_name = _ICON_BY_ACTION.get(action)
            if icon_name is None and (action.startswith('HIER_CHILD_ROW_') or
                                      action.startswith('HIER_RENAME_KEY_')):
                icon_name = 'object_data' if action.startswith('HIER_CHILD_ROW_') else 'properties'
            # Every button gets an icon even when PNG/GPU loading fails.
            icon_texture = icon_textures.texture_for(icon_name) if icon_name else None
            icon_drawn = False
            if icon_texture is not None:
                ix, iy, iw, ih = bx + 0.006, by + 0.008, 0.029, 0.029
                corners = [self.world(ix, iy, 0.0015), self.world(ix+iw, iy, 0.0015),
                           self.world(ix+iw, iy+ih, 0.0015), self.world(ix, iy+ih, 0.0015)]
                try:
                    _draw_icon_texture(icon_texture, corners)
                    icon_drawn = True
                except (RuntimeError, ValueError, TypeError):
                    # An unsupported GPU/shader combination must not leave
                    # controller menu buttons visually empty.
                    pass
            if not icon_drawn:
                from .v065 import _line_icon
                vertices = _line_icon(action, bx + 0.006, by + 0.008, 0.029, 0.029)
                draw_batch(shader, 'LINES',
                           [self.world(px, py, 0.0015) for px, py in vertices],
                           (0.9, 0.95, 1.0, 1.0))
            display_label = button_label(label, action)
            label_x = bx + 0.041
            label_width = 0.151
            text(display_label,label_x,by+0.031,
                 fitted(display_label,label_width,0.0032))
        text(('ACTIVE '+selection)[:30],-0.207,-0.165,0.0022)
        # Refusals explain what to do next, so show the whole sentence.
        for row,line in enumerate(textwrap.wrap(status,30)[:4]):
            text(line,-0.207,-0.192-row*0.023,0.00225)
        hint = 'LEFT MOVE / RIGHT TURN' if self.page=='TRAVEL' else 'POINT + TRIGGER TO USE'
        text(hint,-0.207,-0.292,0.0021)
        text(version.DISPLAY_VERSION,-0.207,-0.322,0.0021)


def draw_batch(shader, kind, points, color):
    if len(points) == 0:
        return
    shader.bind()
    shader.uniform_float('color', color)
    batch_for_shader(shader,kind,{'pos':points}).draw(shader)


def draw(runtime):
    if not runtime.active or runtime.ray is None:
        return
    shader=gpu.shader.from_builtin('UNIFORM_COLOR')
    old_depth=gpu.state.depth_test_get()
    old_blend=gpu.state.blend_get()
    try:
        gpu.state.blend_set('ALPHA')
        gpu.state.depth_test_set('NONE')
        obj=runtime.context.view_layer.objects.active
        if (getattr(runtime.settings, 'menu_style', 'CLASSIC') == 'RADIAL'
                and getattr(runtime, 'radial_supported', True)
                and getattr(runtime, 'bridge', None) is None):
            from . import radial_draw_v080
            radial_draw_v080.draw(runtime, shader)
        else:
            runtime.menu.draw(shader,runtime.tool,runtime.hover,runtime.settings.step,runtime.status,
                              runtime.settings,obj.name if obj else 'NONE',runtime.select_mode)
        origin,direction=runtime.ray
        end=runtime.pointer if runtime.pointer is not None else origin+direction*2*runtime.menu.scale
        draw_batch(shader,'LINES',[origin,end],(0.3,1,0.6,1) if runtime.target else (0.12,0.85,1,1))
        if runtime.target:
            target=runtime.target
            corners=[target.matrix_world @ Vector(p) for p in target.bound_box]
            pairs=((0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7),(7,4),
                   (0,4),(1,5),(2,6),(3,7))
            draw_batch(shader,'LINES',[corners[k] for pair in pairs for k in pair],(0.3,1,0.6,1))
        if runtime.gizmo is not None:
            from . import gizmo
            handles=runtime.gizmo
            for name,axis in handles.axes:
                tip=handles.anchor+axis*handles.length
                color=gizmo.COLORS[name]
                if runtime.gizmo_hover and runtime.gizmo_hover[0]==name:
                    color=(1,1,1,1)
                sideways=axis.cross(Vector((0,0,1)))
                if sideways.length<.1:
                    sideways=axis.cross(Vector((0,1,0)))
                sideways.normalize()
                tail=tip-axis*handles.radius*2
                lines=[handles.anchor,tip,tip,tail+sideways*handles.radius,
                       tip,tail-sideways*handles.radius]
                draw_batch(shader,'LINES',lines,color)
                r=handles.radius*.80
                right=runtime.menu.right*r
                up=runtime.menu.up*r
                point=[tip-right-up,tip+right-up,tip+right+up,
                       tip-right-up,tip+right+up,tip-right+up]
                draw_batch(shader,'TRIS',point,color)
                points=[];pixel=handles.length*.012
                origin_label=tip+runtime.menu.up*handles.radius
                for i,char in enumerate(name):
                    for row,line in enumerate(FONT.get(char,FONT[' '])):
                        for col,value in enumerate(line):
                            if value=='1':
                                for x,y in rectangle_points(i*6*pixel+col*pixel,-row*pixel,pixel*.86,pixel*.86):
                                    points.append(origin_label+runtime.menu.right*x+runtime.menu.up*y)
                draw_batch(shader,'TRIS',points,color)
        if runtime.spawn_preview is not None:
            center, size = runtime.spawn_preview
            corners = [center + Vector((x,y,z))*size/2
                       for x in (-1,1) for y in (-1,1) for z in (-1,1)]
            pairs = [(i,j) for i in range(8) for j in range(i+1,8)
                     if (i ^ j) in (1,2,4)]
            draw_batch(shader,'LINES',[corners[k] for pair in pairs for k in pair],(0.3,1,0.55,1))
        obj=runtime.context.view_layer.objects.active
        if obj and obj.type=='MESH' and obj.mode=='EDIT':
            import bmesh
            bm=bmesh.from_edit_mesh(obj.data)
            points=[]
            if runtime.select_mode=='VERT':
                size=max(runtime.menu.scale*.012,0.005)
                for vert in bm.verts:
                    if vert.select and not vert.hide:
                        p=obj.matrix_world@vert.co
                        points.extend((p+Vector((-size,0,0)),p+Vector((size,0,0)),
                                       p+Vector((0,-size,0)),p+Vector((0,size,0)),
                                       p+Vector((0,0,-size)),p+Vector((0,0,size))))
            elif runtime.select_mode=='EDGE':
                for edge in bm.edges:
                    if edge.select and not edge.hide:
                        points.extend(obj.matrix_world@v.co for v in edge.verts)
            else:
                for face in bm.faces:
                    if face.select and not face.hide:
                        for edge in face.edges:
                            points.extend(obj.matrix_world@v.co for v in edge.verts)
            draw_batch(shader,'LINES',points,(1,0.6,0.08,1))
        try:
            from . import curve_stroke_v090
            curve_stroke_v090.draw_preview(runtime, shader, draw_batch)
        except (RuntimeError, ValueError, TypeError, AttributeError, ReferenceError):
            # Preview rendering is optional; a GPU failure must not stop XR UI.
            pass
        from . import comfort_v085, hands_v080, knife_v085
        knife_v085.draw_preview(runtime, shader, draw_batch)
        comfort_v085.draw(runtime, shader)
        hands_v080.draw(runtime, shader)
    finally:
        gpu.state.depth_test_set(old_depth)
        gpu.state.blend_set(old_blend)
