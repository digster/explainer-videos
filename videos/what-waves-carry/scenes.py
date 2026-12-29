"""What Does a Wave Actually Carry?

Color code, kept throughout: SKY is water, SUN is the one thing to follow (the
duck, the person in yellow, the first bit of water), CORAL is the wrong idea.
"""

import numpy as np
from manim import *

from explainer.scene import NarratedScene
from explainer.theme import (
    CORAL,
    INK,
    LEAF,
    MIST,
    PAPER,
    ROSE,
    SKY,
    SUN,
    TEAL,
    VIOLET,
    backdrop,
    glow,
    label,
)


def smooth01(x):
    """0 below 0, 1 above 1, an eased ramp in between. Works on arrays."""
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


class WavesScene(NarratedScene):
    """Gives every scene a clock, so that motion never stops between animations."""

    def setup(self):
        super().setup()
        self.clock = ValueTracker(0)
        self.clock.add_updater(lambda m, dt: m.increment_value(dt))
        self.add(self.clock)

    @property
    def t(self):
        return self.clock.get_value()


class Pond(WavesScene):
    LEVEL = -1.1
    SPLASH_X = -4.4
    DUCK_X = 2.0

    def height(self, x, t):
        """Water surface: a gentle idle swell plus a wave packet per splash."""
        x = np.asarray(x, dtype=float)
        h = 0.025 * np.sin(1.3 * x - 1.2 * t) + 0.018 * np.sin(2.1 * x + 0.9 * t)
        for center, began, strength in self.ripples:
            age = t - began
            if age <= 0:
                continue
            distance = np.abs(x - center)
            offset = distance - 1.9 * age
            packet = np.exp(-((offset / 1.45) ** 2)) * np.cos(2 * np.pi * offset / 2.3)
            h = h + strength * packet * smooth01(age / 0.35) / np.sqrt(1 + 0.18 * distance)
        return h

    def surface(self):
        xs = np.linspace(-7.6, 7.6, 170)
        return np.column_stack([xs, self.LEVEL + self.height(xs, self.t), np.zeros_like(xs)])

    def scenery(self):
        rng = np.random.default_rng(4)
        sky = backdrop(
            "#1A1B4B", "#5B3A86", "#E8768A", "#FFB37A", light="#FFE0A8", light_at=(0.7, 0.5)
        )
        stars = VGroup(
            *[
                Dot(
                    [rng.uniform(-7, 7), rng.uniform(1.6, 3.9), 0], radius=rng.uniform(0.008, 0.024)
                )
                for _ in range(70)
            ]
        ).set_color(PAPER)
        for star in stars:
            star.set_opacity(rng.uniform(0.3, 0.9))
        moon = Circle(0.46, stroke_width=0, fill_color="#FFF3D6", fill_opacity=1).move_to(
            [4.6, 2.7, 0]
        )
        hills = VGroup()
        for color, base, waves in (
            ("#7A4A93", 0.45, ((0.42, 0.5, 0.3), (0.16, 1.3, 2.0))),
            ("#4A3580", -0.1, ((0.38, 0.62, 2.2), (0.12, 1.7, 0.4))),
            ("#2C2566", -0.6, ((0.26, 0.8, 4.0), (0.08, 2.3, 1.0))),
        ):
            xs = np.linspace(-7.6, 7.6, 90)
            ys = base + sum(a * np.sin(f * xs + p) for a, f, p in waves)
            outline = [[x, y, 0] for x, y in zip(xs, ys)] + [[7.6, -4, 0], [-7.6, -4, 0]]
            hills.add(Polygon(*outline, stroke_width=0, fill_color=color, fill_opacity=1))
        return Group(sky, stars, glow(moon, "#FFF3D6", spread=34, strength=0.35), moon, hills)

    def water(self):
        body = VMobject(stroke_width=0)
        depths = VGroup(*[VMobject(stroke_width=0) for _ in range(3)])
        line = VMobject(stroke_color="#CFEFFF", stroke_width=5)

        def follow(_):
            top = self.surface()
            floor = [[7.6, -4.2, 0], [-7.6, -4.2, 0]]
            body.set_points_as_corners([*top, *floor, top[0]]).set_fill("#2F9BE8", 1)
            # Deeper layers repeat the surface ever more faintly: cheap, readable depth.
            for index, layer in enumerate(depths, 1):
                sunk = top.copy()
                calm = self.LEVEL - 0.62 * index
                sunk[:, 1] = calm + (top[:, 1] - self.LEVEL) * 0.5**index
                layer.set_points_as_corners([*sunk, *floor, sunk[0]])
                layer.set_fill(["#2380D2", "#1A64B4", "#134B93"][index - 1], 1)
            line.set_points_as_corners(top)

        group = VGroup(body, depths, line)
        group.add_updater(follow)
        follow(None)
        return group

    def construct(self):
        self.ripples = []
        scenery, water = self.scenery(), self.water()

        duck = SVGMobject(str(self.project.root / "assets" / "duck.svg"), height=1.15)
        duck.tilt = 0.0

        def ride(mob):
            h = float(self.height(self.DUCK_X, self.t))
            slope = float(
                self.height(self.DUCK_X + 0.3, self.t) - self.height(self.DUCK_X - 0.3, self.t)
            )
            tilt = np.arctan(slope / 0.6) * 0.55
            mob.rotate(tilt - mob.tilt)
            mob.tilt = tilt
            mob.move_to([self.DUCK_X, self.LEVEL + h + 0.3, 0])

        duck.add_updater(ride)
        ride(duck)
        self.add(scenery, duck, water)
        # The hull sits behind the front of the water, so the duck looks afloat.
        water[0].set_z_index(1)
        water[1].set_z_index(2)
        water[2].set_z_index(3)

        with self.beat("drop") as beat:
            pebble = Circle(0.13, stroke_width=0, fill_color="#D8D3F0", fill_opacity=1)
            pebble.move_to([self.SPLASH_X, 4.3, 0]).set_z_index(0.5)
            self.add(pebble)
            self.play(
                pebble.animate(rate_func=rate_functions.ease_in_quad).move_to(
                    [self.SPLASH_X, self.LEVEL - 0.2, 0]
                ),
                run_time=beat.until("splash"),
            )
            self.remove(pebble)
            self.sfx("drop", gain=3)
            self.ripples.append((self.SPLASH_X, self.t, 0.5))
            drops = VGroup(*[Circle(r, stroke_width=0, fill_color="#CFEFFF", fill_opacity=1)
                             for r in (0.09, 0.07, 0.1, 0.06, 0.08)])  # fmt: skip
            drops.move_to([self.SPLASH_X, self.LEVEL, 0]).set_z_index(4)
            arcs = [(-0.9, 1.0), (-0.45, 1.5), (0.05, 1.9), (0.5, 1.4), (0.95, 0.9)]

            def fly(mob, a):
                for drop, (dx, up) in zip(mob, arcs):
                    y = self.LEVEL + up * 4 * a * (1 - a) - 0.15 * a
                    drop.move_to([self.SPLASH_X + dx * a, y, 0])

            self.play(UpdateFromAlphaFunc(drops, fly, rate_func=linear), run_time=0.8)
            self.remove(drops)
            beat.wait_until("rush", lead=0.2)
            # The wrong idea, drawn convincingly.
            arrows = VGroup(*[
                Arrow(LEFT * 0.75, RIGHT * 0.75, buff=0, stroke_width=11, color=CORAL,
                      max_tip_length_to_length_ratio=0.3).move_to([x, self.LEVEL - 0.95, 0])
                for x in (-3.4, -1.3, 0.8, 2.9, 5.0)
            ]).set_z_index(5)  # fmt: skip
            self.play(LaggedStart(*[GrowArrow(a) for a in arrows], lag_ratio=0.18), run_time=1.0)
            self.play(arrows.animate.shift(RIGHT * 0.35), run_time=beat.remaining())

        with self.beat("duck") as beat:
            frame = self.camera.frame
            self.play(
                FadeOut(arrows, shift=DOWN * 0.3),
                frame.animate.scale(0.5).move_to([self.DUCK_X, self.LEVEL + 0.35, 0]),
                run_time=beat.until("duck") + 0.6,
            )
            mark = DashedLine(
                [self.DUCK_X, self.LEVEL + 1.75, 0], [self.DUCK_X, self.LEVEL - 0.75, 0],
                dash_length=0.09, stroke_width=3, color=PAPER,
            ).set_z_index(4)  # fmt: skip
            self.ripples = [(self.SPLASH_X, self.t - 1.75, 0.62)]
            self.play(Create(mark), run_time=0.7)
            beat.wait_until("start", lead=0.15)
            self.sfx("pop")
            ring = Circle(0.95, color=SUN, stroke_width=6).move_to(duck).set_z_index(4)
            self.play(Create(ring), run_time=0.45)
            self.play(FadeOut(ring, scale=1.25), run_time=0.4)

        with self.beat("question", tail=0.9) as beat:
            dusk = Rectangle(width=16, height=10, stroke_width=0, fill_color=INK, fill_opacity=0)
            dusk.set_z_index(8)
            self.add(dusk)
            self.play(
                frame.animate.scale(2).move_to(ORIGIN),
                FadeOut(mark),
                dusk.animate.set_fill(opacity=0.72),
                run_time=beat.until("what", lead=0.15),
            )
            question = (
                label("What is moving?", 92, weight="ULTRABOLD").move_to(UP * 0.6).set_z_index(9)
            )
            self.play(FadeIn(question, scale=0.92), run_time=0.5)


class Crowd(WavesScene):
    ROWS, SEATS = 5, 25
    HERO = (1, 10)
    SHIRTS = (CORAL, TEAL, VIOLET, ROSE, SKY, LEAF)

    def seat(self, row, column):
        x = (column - (self.SEATS - 1) / 2) * 0.62 + (0.31 if row % 2 else 0) - 0.15
        return np.array([x, -1.9 + row * 0.92 + 0.012 * x * x, 0])

    def person(self, row, column, rng):
        shirt = SUN if (row, column) == self.HERO else self.SHIRTS[rng.integers(len(self.SHIRTS))]
        skin = ["#F2C49B", "#C98B5F", "#8E5A3C", "#F7D7BC", "#A96F48"][rng.integers(5)]
        body = RoundedRectangle(corner_radius=0.17, width=0.4, height=0.62, stroke_width=0)
        body.set_fill(shirt, 1)
        head = Circle(0.155, stroke_width=0, fill_color=skin, fill_opacity=1)
        arms = VGroup(*[Line(ORIGIN, UP * 0.1, stroke_width=9, color=shirt) for _ in range(2)])
        person = VGroup(arms, body, head)
        person.home, person.lean = self.seat(row, column), rng.uniform(-0.03, 0.03)
        return person

    def pose(self, person, up):
        """0 is sitting, 1 is standing with both arms in the air."""
        arms, body, head = person
        base = person.home + UP * 0.34 * up
        body.move_to(base)
        head.move_to(base + UP * 0.47 + RIGHT * person.lean)
        for side, arm in zip((-1, 1), arms):
            shoulder = base + np.array([side * 0.17, 0.2, 0])
            reach = np.array([side * (0.1 + 0.07 * up), -0.24 + 0.62 * up, 0])
            arm.put_start_and_end_on(shoulder, shoulder + reach)

    def construct(self):
        rng = np.random.default_rng(12)
        self.sweeps = []  # (time the wave passes x = 0, speed)
        self.hero_up = ValueTracker(0)
        self.solo = True

        self.add(backdrop("#223070", "#141B45", light="#5C78E0", light_at=(0.5, 0.05), reach=0.9))
        stand = VGroup()
        for row in range(self.ROWS):
            xs = np.linspace(-8.2, 8.2, 40)
            ys = -2.36 + row * 0.92 + 0.012 * xs * xs
            outline = [[x, y, 0] for x, y in zip(xs, ys)] + [[8.2, -4.4, 0], [-8.2, -4.4, 0]]
            shade = interpolate_color(ManimColor("#26357F"), ManimColor("#3A4FA8"), row / 4)
            stand.add(Polygon(*outline, stroke_width=0, fill_color=shade, fill_opacity=1))

        people, crowd = {}, VGroup()
        for row in reversed(range(self.ROWS)):  # far rows first, so near ones overlap them
            crowd.add(stand[row])
            for column in range(self.SEATS):
                people[row, column] = self.person(row, column, rng)
                crowd.add(people[row, column])
        hero = people[self.HERO]

        def bump(x):
            total = 0.0
            for passed, speed in self.sweeps:
                total += np.exp(-(((x - speed * (self.t - passed)) / 0.95) ** 2))
            return min(total, 1.0)

        self.bump = bump

        def act(_):
            for person in people.values():
                up = bump(person.home[0])
                if self.solo and person is hero:
                    up = max(up, self.hero_up.get_value())
                self.pose(person, up)

        crowd.add_updater(act)
        act(None)
        self.add(crowd)

        frame = self.camera.frame
        with self.beat("crowd") as beat:
            self.sweeps.append((self.t + 1.35, 5.6))
            self.sfx("whoosh", gain=-3)
            beat.wait_until("wave")
            self.wait(1.55)
            self.play(
                frame.animate.scale(0.4).move_to(hero.home + UP * 0.25),
                run_time=beat.until("up", lead=0.1),
            )
            self.sfx("pop")
            self.play(
                self.hero_up.animate(rate_func=rate_functions.ease_out_back).set_value(1),
                run_time=0.45,
            )
            beat.wait_until("down", lead=0.05)
            self.play(self.hero_up.animate.set_value(0), run_time=0.4)
            beat.wait_until("leaves", lead=0.1)
            seat = Underline(hero, color=SUN, stroke_width=7, buff=0.02).scale(1.3)
            self.play(Create(seat), run_time=0.4)

        with self.beat("pattern", tail=0.8) as beat:
            # Slow enough to be mid-crowd, not gone, when "pattern" is spoken.
            self.sweeps = [(self.t + 4.2, 2.4)]
            self.play(
                frame.animate.scale(2.5).move_to(ORIGIN),
                FadeOut(seat),
                run_time=beat.until("sweeps") + 0.35,
            )
            crest = VMobject(stroke_color=SUN, stroke_width=9)
            halo = VGroup(
                *[
                    VMobject(stroke_color=SUN, stroke_width=w, stroke_opacity=0.09)
                    for w in (20, 34, 50)
                ]
            )
            shown = ValueTracker(0)

            def ride(_):
                xs = np.linspace(-7.4, 7.4, 120)
                ys = 2.52 + 0.012 * xs * xs + 0.72 * np.array([bump(x) for x in xs])
                for line in (crest, *halo):
                    line.set_points_as_corners(np.column_stack([xs, ys, np.zeros_like(xs)]))
                crest.set_stroke(opacity=shown.get_value())
                halo.set_stroke(opacity=0.09 * shown.get_value())

            crest.add_updater(ride)
            self.add(halo, crest)
            self.play(shown.animate.set_value(1), run_time=0.8)
            beat.wait_until("pattern", lead=0.1)
            self.sfx("chime", gain=-4)
            self.play(crowd.animate.set_opacity(0.28), run_time=0.7)


class Loops(WavesScene):
    LENGTH, AMPLITUDE, PERIOD = 4.4, 0.4, 2.4
    LEVEL = 0.75
    COLUMNS = 27
    FIRST = 9

    def loop_position(self, x, depth, t, size=1.0):
        """Deep-water orbit. Moving right at the crest: clockwise, as in nature."""
        k, w = 2 * np.pi / self.LENGTH, 2 * np.pi / self.PERIOD
        radius = self.AMPLITUDE * np.exp(-k * depth) * size
        angle = k * x - w * t
        return np.array(
            [x - radius * np.sin(angle), self.LEVEL - depth + radius * np.cos(angle), 0]
        )

    def rest(self, column):
        return -7.15 + column * 0.55

    def construct(self):
        self.add(backdrop("#17255E", "#0B1230", light="#2F63C4", light_at=(0.5, 0.28), reach=0.9))
        surface_dots = [Dot(radius=0.105, color=SKY) for _ in range(self.COLUMNS)]
        surface_dots[self.FIRST].set_color(SUN)
        # When each dot joined in; None is still at rest.
        joined = [None] * self.COLUMNS

        def size(column):
            began = joined[column]
            return 0.0 if began is None else float(smooth01((self.t - began) / 0.45))

        def dance(_):
            for column, dot in enumerate(surface_dots):
                dot.move_to(self.loop_position(self.rest(column), 0, self.t, size(column)))

        row = VGroup(*surface_dots).set_z_index(5)
        row.add_updater(dance)
        dance(None)

        def start(column):
            """Let a dot into its orbit, and show the ring it will follow."""
            joined[column] = self.t
            home = [self.rest(column), self.LEVEL, 0]
            # Drawn from where the dot is, clockwise, at the dot's own pace: the ring
            # reads as the trail the dot leaves.
            k, w = 2 * np.pi / self.LENGTH, 2 * np.pi / self.PERIOD
            angle = PI / 2 + k * home[0] - w * self.t
            ring = Arc(self.AMPLITUDE, start_angle=angle, angle=-TAU, arc_center=home)
            return ring.set_stroke(SUN if column == self.FIRST else SKY, 3.5, 0.75)

        frame = self.camera.frame
        first = np.array([self.rest(self.FIRST), self.LEVEL, 0])
        with self.beat("loop") as beat:
            self.play(
                LaggedStart(*[FadeIn(d, scale=0.3) for d in surface_dots], lag_ratio=0.05),
                run_time=1.3,
            )
            # The group carries the updater, so the group itself has to be on stage.
            self.add(row)
            # Off-center: the neighbours it is about to pass its motion to are on the right.
            self.play(
                frame.animate.scale(0.36).move_to(first + RIGHT * 0.75 + DOWN * 0.1), run_time=1.4
            )
            beat.wait_until("began", lead=self.PERIOD + 0.1)
            rings = [start(self.FIRST)]
            self.play(Create(rings[0], rate_func=linear), run_time=self.PERIOD)
            self.sfx("pop")
            self.play(Flash(first, color=SUN, line_length=0.12, flash_radius=0.16), run_time=0.5)

        with self.beat("neighbour", tail=1.6) as beat:
            beat.wait_until("second")
            rings.append(start(self.FIRST + 1))
            self.sfx("tick", gain=2)
            self.play(FadeIn(rings[1], scale=0.7), run_time=0.5)
            beat.wait_until("third", lead=1.2)
            rings.append(start(self.FIRST + 2))
            self.sfx("tick", gain=2)
            self.play(FadeIn(rings[2], scale=0.7), run_time=0.5)
            beat.wait_until("delays", lead=1.25)
            for column in range(self.COLUMNS):
                if joined[column] is None:
                    joined[column] = self.t + abs(column - self.FIRST) * 0.035
            self.sfx("whoosh", gain=-2)
            self.play(
                frame.animate.scale(1 / 0.36).move_to(ORIGIN),
                *[FadeOut(ring) for ring in rings[1:]],
                run_time=beat.until("wave", lead=0.1),
            )

            # Water, drawn through the dots: the wave was in their timing all along.
            body, line = VMobject(stroke_width=0), VMobject(stroke_color="#CFEFFF", stroke_width=6)
            shown = ValueTracker(0)

            def fill(_):
                top = [self.loop_position(x, 0, self.t) for x in np.linspace(-8.4, 8.4, 150)]
                body.set_points_as_corners([*top, [8.4, -4.4, 0], [-8.4, -4.4, 0], top[0]])
                body.set_fill(["#2380D2", "#0E2C66"], 0.85 * shown.get_value())
                body.set_sheen_direction(DOWN)
                line.set_points_as_corners(top).set_stroke(opacity=shown.get_value())

            water = VGroup(body, line).add_updater(fill)
            deep = VGroup()
            for depth in (0.75, 1.5, 2.25):
                for column in range(self.COLUMNS):
                    dot = Dot(radius=0.06, color=SKY)
                    dot.x, dot.depth = self.rest(column), depth
                    deep.add(dot)

            def follow(_):
                for dot in deep:
                    dot.move_to(self.loop_position(dot.x, dot.depth, self.t))
                deep.set_opacity(0.55 * shown.get_value())

            deep.add_updater(follow).set_z_index(4)
            self.add(water, deep)
            self.sfx("chime", gain=-6)
            self.play(shown.animate.set_value(1), run_time=1.1)


class Ocean(NarratedScene):
    def construct(self):
        sea = self.shot("swell", loop=True)
        self.add(sea)
        # A slow push in, so the looping shot feels like one take.
        sea.add_updater(lambda m, dt: m.scale(1 + 0.011 * dt))
        arrow = Arrow(LEFT * 1.7, RIGHT * 1.7, buff=0, stroke_width=9, color=PAPER,
                      max_tip_length_to_length_ratio=0.13)  # fmt: skip
        travels = VGroup(label("the wave travels", 40, weight="BOLD"), arrow).arrange(
            DOWN, buff=0.2
        )
        travels.move_to([3.6, 3.05, 0])
        stays = label("the water stays", 40, SUN, weight="BOLD").move_to([2.9, -0.95, 0])

        with self.beat("ocean", tail=0.8) as beat:
            beat.wait_until("swell")
            self.play(FadeIn(travels[0], shift=RIGHT * 0.3), GrowArrow(arrow), run_time=0.9)
            self.play(travels.animate.shift(RIGHT * 0.25), run_time=beat.until("home", lead=0.75))
            self.play(FadeIn(stays, shift=RIGHT * 0.2), run_time=0.6)


class Passed(WavesScene):
    COUNT = 41

    def construct(self):
        self.add(backdrop("#17255E", "#0B1230", light="#2F63C4", light_at=(0.5, 0.42), reach=0.8))
        dots = VGroup(*[Dot(radius=0.085) for _ in range(self.COUNT)])
        xs = np.linspace(-6.9, 6.9, self.COUNT)
        self.pulses = []
        rest, lit = ManimColor("#6E86D6"), ManimColor(SUN)

        def pass_along(_):
            for dot, x in zip(dots, xs):
                up = min(
                    sum(
                        np.exp(-(((x + 8.2 - 3.6 * (self.t - t0)) / 0.8) ** 2))
                        for t0 in self.pulses
                    ),
                    1,
                )
                dot.move_to([x, -0.9 + 1.15 * up, 0])
                dot.set_color(interpolate_color(rest, lit, up)).set_width(0.17 + 0.09 * up)

        dots.add_updater(pass_along)
        pass_along(None)

        with self.beat("passed", tail=2.6) as beat:
            self.play(FadeIn(dots), run_time=0.6)
            self.pulses.append(self.t - 0.4)
            not_thing = label("A wave isn't a thing that moves.", 48, MIST).move_to(UP * 2.5)
            self.play(FadeIn(not_thing, shift=UP * 0.15), run_time=0.7)
            beat.wait_until("movement", lead=0.2)
            answer = label("It's movement, passed along.", 66, SUN, weight="ULTRABOLD").move_to(
                UP * 1.45
            )
            self.play(
                not_thing.animate.set_opacity(0.55), FadeIn(answer, shift=UP * 0.15), run_time=0.6
            )
            beat.wait_until("passed", lead=0.1)
            self.sfx("chime")
            self.pulses.append(self.t)
        veil = Rectangle(
            width=16, height=10, stroke_width=0, fill_color=INK, fill_opacity=0
        ).set_z_index(9)
        self.add(veil)
        self.play(veil.animate.set_fill(opacity=1), run_time=1.0)
