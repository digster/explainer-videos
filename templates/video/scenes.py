"""{{title}}

Color code, kept throughout: <what each color stands for in this video>.
"""

from manim import *

from explainer.scene import NarratedScene
from explainer.theme import SKY, SUN, backdrop, label


class Hook(NarratedScene):
    def construct(self):
        self.add(backdrop())
        with self.beat("question") as beat:
            dot = Dot(radius=0.4, color=SUN)
            self.play(GrowFromCenter(dot), run_time=beat.until("thing"))
            self.play(dot.animate.shift(UP).set_color(SKY), run_time=beat.remaining())
            self.add(label("Hello", 48).next_to(dot, DOWN))
