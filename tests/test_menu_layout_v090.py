"""Everything a wrist or radial menu draws must be readable and stay in place."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import xr_scenes as xr
from xr_scenes import C, clear, menus, session

from mathutils import Vector

import blender_xr
from blender_xr import drawing, icon_textures, radial_draw_v080, v065

blender_xr.register()
drawn = []
drawing.draw_batch = lambda _shader, _kind, points, _color: drawn.append(points)
drawing._draw_icon_texture = lambda _texture, corners: drawn.append(corners)
icon_textures.texture_for = lambda _name: object()

clear()
page = xr.s_objects()
vr = session(page)
menu = vr.menu
menu.position(Vector(), Vector((0, -2, .25)), 1.0)


def bounds():
    local = [Vector(p) - menu.center for points in drawn for p in points]
    drawn.clear()
    return ([p.dot(menu.right) for p in local], [p.dot(menu.up) for p in local])


long_error = 'Select exactly two adjacent visible quads as the strip direction before you preview'
chunks = 0
for page in menus.PAGES:
    menu.page = page
    first = menu.cells
    while True:
        menu.tooltip_action = None
        menu.draw(None, 'SELECT', None, .03, long_error, vr.settings, 'A very long object name' * 3)
        xs, ys = bounds()
        assert max(map(abs, xs)) <= .2255, (page, 'runs off the side', max(map(abs, xs)))
        assert -.3405 <= min(ys) and max(ys) <= .2305, (page, min(ys), max(ys))
        chunks += 1
        menu.chunk += 1
        if menu.cells == first:
            break
    for _label, action in menus.buttons(page):
        assert drawing.button_label(_label, action).strip() or action == 'PANEL', (page, action)
        missing = set(drawing.button_label(_label, action).upper()) - set(drawing.FONT)
        assert not missing, (page, action, 'no glyph for', missing)

for action, (title, description) in v065.TOOLTIPS.items():
    menu.page, menu.tooltip_action = 'TOOLS', action
    drawn.clear()
    menu.draw(None, 'SELECT', action, .03, 'OK', vr.settings, 'Cube')
    xs, _ys = bounds()
    assert max(map(abs, xs)) <= .2255, (action, 'tooltip runs off the side')

vr.radial.active = True
vr.status = long_error
for page in menus.PAGES:
    menu.page = page
    radial_draw_v080.draw(vr, None)
    xs, ys = bounds()
    assert max(map(abs, xs)) <= .2255 and max(ys) <= .2255, page
# The radial has no permanent panel, so a refusal must still appear once closed.
vr.radial.active = False
vr.status = 'A new refusal'
radial_draw_v080.draw(vr, None)
assert drawn, 'Status notice missing after the radial menu closed'
drawn.clear()
vr._radial_notice = (vr.status, -math.inf)
radial_draw_v080.draw(vr, None)
assert not drawn, 'Status notice must disappear again'
clear()
print('PASS {} wrist pages, {} tooltips and the radial menu fit and stay readable'.format(
    chunks, len(v065.TOOLTIPS)))
