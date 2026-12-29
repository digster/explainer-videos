import numpy as np
import pytest
from manim import RIGHT, UP, ImageMobject, MovingCamera, tempconfig

from explainer.camera import FastCamera


def picture():
    y, x = np.mgrid[0:90, 0:160]
    pixels = np.zeros((90, 160, 4), np.uint8)
    pixels[..., 0], pixels[..., 1] = x * 255 // 160, y * 255 // 90
    pixels[..., 3] = 255
    return ImageMobject(pixels)


def draw(camera_class, mobject):
    with tempconfig({"pixel_width": 320, "pixel_height": 180}):
        camera = camera_class()
        camera.capture_mobjects([mobject])
        return camera.pixel_array.astype(int)


@pytest.mark.parametrize(
    "place",
    [
        lambda m: m.set(height=8),
        lambda m: m.set(height=11).shift(RIGHT + UP),
        lambda m: m.set(height=3).shift(RIGHT * 2),
        lambda m: m.set(height=8).set_opacity(0.4),
        lambda m: m.set(height=4).rotate(0.3),
        lambda m: m.shift(RIGHT * 40),
    ],
    ids=["full frame", "cropped", "inset", "translucent", "rotated", "off screen"],
)
def test_looks_like_manims_own_camera(place):
    fast, slow = draw(FastCamera, place(picture())), draw(MovingCamera, place(picture()))
    # Edges may differ by the rounding of one pixel; the picture itself may not.
    assert np.abs(fast - slow).mean() < 1.5
    assert np.percentile(np.abs(fast - slow), 97) <= 4
