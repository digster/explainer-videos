"""Catch layout mistakes that are easy to make when you cannot see the frame."""

from __future__ import annotations

from itertools import combinations

from manim import DecimalNumber, MarkupText, Mobject, Scene, Text, Typst
from manim.mobject.text.tex_mobject import SingleStringMathTex

from .theme import CAPTION_ZONE

_TEXT = (Text, MarkupText, Typst, SingleStringMathTex, DecimalNumber)
# Heights in units of an 8-unit frame: 0.13 is ~18 px at 1080p, 7 px on a phone.
_MIN_HEIGHT = 0.13


def _name(mobject: Mobject) -> str:
    text = getattr(mobject, "original_text", None) or getattr(mobject, "text", None)
    return f"“{str(text)[:30]}”" if text else type(mobject).__name__


def _is_visible(mobject: Mobject) -> bool:
    return any(
        max(part.get_fill_opacity(), part.get_stroke_opacity() if part.stroke_width else 0) > 0.1
        for part in mobject.family_members_with_points()
        if hasattr(part, "get_fill_opacity")
    )


def _texts(mobject: Mobject):
    """Outermost text objects, so an equation counts once, not per glyph."""
    if isinstance(mobject, _TEXT):
        if mobject.family_members_with_points() and _is_visible(mobject):
            yield mobject
        return
    for child in mobject.submobjects:
        yield from _texts(child)


def _box(mobject: Mobject, center, zoom: float) -> tuple[float, float, float, float]:
    """(left, right, bottom, top) as seen by the camera, in frame units."""
    return (
        (mobject.get_left()[0] - center[0]) / zoom,
        (mobject.get_right()[0] - center[0]) / zoom,
        (mobject.get_bottom()[1] - center[1]) / zoom,
        (mobject.get_top()[1] - center[1]) / zoom,
    )


def audit(scene: Scene) -> list[str]:
    """Text that is cut off, under the captions, tiny, or on top of other text."""
    frame = getattr(scene.camera, "frame", None)
    if frame is None:  # 3D cameras project; screen positions are not knowable here
        return []
    center, zoom = frame.get_center(), frame.height / 8
    half_width = frame.width / 2 / zoom

    problems = []
    seen = [(m, _box(m, center, zoom)) for top in scene.mobjects for m in _texts(top)]
    for mobject, (left, right, bottom, top) in seen:
        if left < -half_width or right > half_width or bottom < -4 or top > 4:
            problems.append(f"{_name(mobject)} is cut off by the frame")
        elif bottom < -4 + CAPTION_ZONE:
            problems.append(f"{_name(mobject)} sits in the caption zone")
        if top - bottom < _MIN_HEIGHT:
            problems.append(f"{_name(mobject)} is too small to read")
    for (a, box_a), (b, box_b) in combinations(seen, 2):
        overlap_x = min(box_a[1], box_b[1]) - max(box_a[0], box_b[0])
        overlap_y = min(box_a[3], box_b[3]) - max(box_a[2], box_b[2])
        if overlap_x > 0.05 and overlap_y > 0.05:
            problems.append(f"{_name(a)} overlaps {_name(b)}")
    return problems
