"""Drive the real Mesh XR runtime with a simulated OpenXR session.

Background Blender has no XR session, so this supplies one: tracked hands,
triggers, grips, thumbsticks and a headset pose. Everything else, including
input validation, menus, tools and scene data, is the shipping code. It checks
logic only; it says nothing about comfort, visuals or a real OpenXR runtime.
"""
import sys
from pathlib import Path
from types import SimpleNamespace as NS

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import bpy
from mathutils import Quaternion, Vector

import blender_xr
from blender_xr import drawing, runtime

LEFT, RIGHT = 0, 1


class Overlay:
    """Forward attribute access to a Blender object, replacing a few names."""

    def __init__(self, base, **replaced):
        self.__dict__.update(_base=base, **replaced)

    def __getattr__(self, name):
        return getattr(self._base, name)

    def __setattr__(self, name, value):
        setattr(self._base, name, value)


class XrState:
    def __init__(self):
        self.running = True
        self.viewer_pose_location = Vector((0, -3, 1.6))
        self.viewer_pose_rotation = Quaternion((.7071068, .7071068, 0, 0))
        self.viewer_scale = 1.0
        self.navigation_location = Vector()
        self.navigation_rotation = Quaternion()
        self.navigation_scale = 1.0
        self.position = [Vector((-.4, -2.6, 1.1)), Vector((.4, -2.6, 1.1))]
        self.rotation = [Quaternion((.7071068, .7071068, 0, 0)) for _ in range(2)]
        self.inputs = {}

    def active_action_set_set(self, _context, _name):
        return True

    def action_state_get(self, _context, _set, name, path):
        value = self.inputs.get((name, 0 if path.endswith('left') else 1), 0.0)
        return value if isinstance(value, tuple) else (float(value), 0.0)

    def haptic_action_apply(self, *_args, **_kwargs):
        return True

    def controller_aim_location_get(self, _context, hand):
        return tuple(self.position[hand])

    controller_grip_location_get = controller_aim_location_get

    def controller_aim_rotation_get(self, _context, hand):
        return tuple(self.rotation[hand])

    controller_grip_rotation_get = controller_aim_rotation_get


class Headset:
    """A running session. Use as a context manager so patches are undone."""

    def __init__(self, menu_style='CLASSIC'):
        blender_xr.register()
        self.state = XrState()
        real = bpy.context
        manager = Overlay(real.window_manager, xr_session_state=self.state)
        self.context = Overlay(real, window_manager=manager, temp_override=real.temp_override)
        fake_types = Overlay(bpy.types, Context=Overlay,
                             XrSessionState=NS(is_running=lambda _c: self.state.running))
        self._bpy, self._modules = bpy, []
        fake = Overlay(bpy, types=fake_types)
        for name, module in list(sys.modules.items()):
            if name.startswith('blender_xr') and getattr(module, 'bpy', None) is bpy:
                self._modules.append(module)
                module.bpy = fake
        sys.modules['bpy'] = fake
        settings = real.scene.blender_xr
        settings.menu_style = menu_style
        area = NS(type='VIEW_3D', regions=[NS(type='WINDOW')], spaces=NS(active=None))
        start = NS(window=None, area=area, scene=real.scene, mode=real.mode,
                   view_layer=real.view_layer, tool_settings=real.tool_settings)
        self.session = runtime.Runtime(start)
        self.session.context = self.context
        self.frames(4)
        assert not self.session._xr_rearm_required, self.session.status

    def __enter__(self):
        return self

    def __exit__(self, *_error):
        for module in self._modules:
            module.bpy = self._bpy
        sys.modules['bpy'] = self._bpy
        blender_xr.unregister()

    def frames(self, count=1):
        for _ in range(count):
            self.session.tick(self.context)

    def set(self, name, hand, value):
        self.state.inputs[(name, hand)] = value

    def aim(self, target, hand=RIGHT):
        """Point the controller's -Z axis at a world position."""
        direction = Vector(target) - self.state.position[hand]
        self.state.rotation[hand] = direction.to_track_quat('-Z', 'Y')

    def pull(self, hand=RIGHT, name='trigger'):
        self.set(name, hand, 1.0)
        self.frames()
        self.set(name, hand, 0.0)
        self.frames()

    def press(self, action):
        """Point at a wrist-menu button and pull the trigger, turning pages."""
        for _ in range(8):
            self.frames()
            cells = [item for _label, item in self.session.menu.cells]
            wanted = action if action in cells else 'MENU_PAGE_NEXT'
            assert wanted in cells, (action, self.session.menu.page, cells)
            x, y, w, h = drawing.button_rect(cells.index(wanted))
            self.aim(self.session.menu.world(x + w / 2, y + h / 2))
            self.frames()
            assert self.session.hover == wanted, (self.session.hover, wanted)
            self.pull()
            if wanted == action:
                return self.session.status
        raise AssertionError('Button not reachable: ' + action)

    def walk(self, *actions):
        for action in actions:
            self.press(action)
        return self.session.status
