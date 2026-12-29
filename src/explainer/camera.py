"""A Manim camera that draws upright images quickly.

Manim warps every image through a perspective transform on every frame. For a
full-frame backdrop that is 80% of the render time at 1080p, spent on a picture
that is not even moving. An image that is not rotated only needs to be cropped
and resized.
"""

from __future__ import annotations

import numpy as np
from manim import MovingCamera
from manim.mobject.types.image_mobject import AbstractImageMobject
from PIL import Image


class FastCamera(MovingCamera):
    def display_image_mobject(
        self, image_mobject: AbstractImageMobject, pixel_array: np.ndarray
    ) -> None:
        # Corners on screen, in the order up-left, up-right, down-left, down-right.
        corners = self.points_to_subpixel_coords(image_mobject, image_mobject.points)
        (left, top), (right, bottom) = corners[0], corners[3]
        upright = np.allclose(corners[1], (right, top), atol=0.01) and np.allclose(
            corners[2], (left, bottom), atol=0.01
        )
        if not upright or right - left < 1 or bottom - top < 1:
            super().display_image_mobject(image_mobject, pixel_array)
            return

        height, width = pixel_array.shape[:2]
        x0, x1 = max(round(left), 0), min(round(right), width)
        y0, y1 = max(round(top), 0), min(round(bottom), height)
        if x0 >= x1 or y0 >= y1:
            return  # off screen

        # Read only the visible part of the source. Its edges are fractional,
        # which is what keeps a slow zoom from jittering by whole pixels.
        source = image_mobject.get_pixel_array()
        rows, columns = source.shape[:2]
        across, down = columns / (right - left), rows / (bottom - top)
        box = (
            max((x0 - left) * across, 0),
            max((y0 - top) * down, 0),
            min((x1 - left) * across, columns),
            min((y1 - top) * down, rows),
        )
        target, size = pixel_array[y0:y1, x0:x1], (x1 - x0, y1 - y0)
        picture = Image.fromarray(source, mode="RGBA")
        if source[..., 3].min() == 255:
            # Opaque: skip blending, and the alpha conversions Pillow does on resize.
            target[..., :3] = picture.convert("RGB").resize(size, Image.Resampling.BICUBIC, box)
            target[..., 3] = 255
        else:
            below = Image.fromarray(np.ascontiguousarray(target), mode="RGBA")
            above = picture.resize(size, Image.Resampling.BICUBIC, box)
            target[:] = np.asarray(Image.alpha_composite(below, above))
