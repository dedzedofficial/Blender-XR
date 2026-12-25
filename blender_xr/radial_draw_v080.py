# SPDX-License-Identifier: GPL-3.0-or-later
"""XR radial-menu drawing only; input decisions live in radial_logic_v080."""
import math
import textwrap
import time
from . import drawing, menus
from .radial_logic_v080 import visible_actions


NOTICE_SECONDS = 4.0


def _notice(runtime, shader, always):
    """Show results and refusals; the radial menu has no permanent panel."""
    status = str(getattr(runtime, 'status', '') or '')
    now = time.monotonic()
    shown = getattr(runtime, '_radial_notice', None)
    if shown is None or shown[0] != status:
        shown = runtime._radial_notice = (status, now)
    if not status or not (always or now - shown[1] < NOTICE_SECONDS):
        return
    menu = runtime.menu
    lines = textwrap.wrap(status, 34)[:3]
    height = .014 + .020 * len(lines)
    top = -.228
    drawing.draw_batch(shader, 'TRIS', [
        menu.world(x, y, .001) for x, y in
        drawing.rectangle_points(-.217, top - height, .434, height)], (.015, .03, .045, .94))
    for row, line in enumerate(lines):
        drawing.draw_text(menu, shader, line, -.207, top - .009 - row * .020, .002, .002)


def draw(runtime, shader):
    """Draw at the non-dominant controller, without any Blender scene objects."""
    radial = getattr(runtime, 'radial', None)
    menu = runtime.menu
    if radial is None or not menu.ready:
        return
    _notice(runtime, shader, radial.active)
    if not radial.active:
        return
    buttons = visible_actions(menu.buttons, radial.page_offset)
    step = 2 * math.pi / 8
    inner, outer = .061, .217
    def polar(angle, radius):
        return menu.world(math.sin(angle) * radius, math.cos(angle) * radius, .001)

    for index in range(8):
        picked = index == radial.selected and index < len(buttons)
        usable = index < len(buttons)
        color = ((.08, .49, .55, .97) if picked else
                 (.065, .14, .20, .94) if usable else (.035, .06, .08, .74))
        vertices = []
        for k in range(12):
            a0 = (index - .5 + k / 12) * step
            a1 = (index - .5 + (k + 1) / 12) * step
            p0, p1 = polar(a0, inner), polar(a0, outer)
            p2, p3 = polar(a1, outer), polar(a1, inner)
            vertices.extend((p0, p1, p2, p0, p2, p3))
        drawing.draw_batch(shader, 'TRIS', vertices, color)
        if usable:
            label, action = buttons[index]
            lines = textwrap.wrap(drawing.button_label(label, action), 11)[:2]
            a = index * step
            for row, caption in enumerate(lines):
                drawing.draw_text(
                    menu, shader, caption,
                    math.sin(a) * .139 - 3 * .00165 * len(caption),
                    math.cos(a) * .139 + .0055 + (len(lines) - 1) * .008 - row * .016,
                    .00165, .002, (.92, .96, 1, 1))
    # The hole names the open page: short words on up to two lines.
    lines = textwrap.wrap(menus.title(menu.page), 10)[:2]
    for row, line in enumerate(lines):
        drawing.draw_text(menu, shader, line, -3 * .0016 * len(line),
                          .0055 + (len(lines) - 1) * .009 - row * .018, .0016, .002)
