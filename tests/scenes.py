"""Tiny fixture scenes. Sidecar claims live in tests/scenes_*.claims.json (see test_checks.py)."""
import numpy as np
from manim import Line, Text, ORIGIN, RIGHT, FadeIn
from manim_verify import VerifiedScene


class _Base(VerifiedScene):
    sy = 1.0  # vertical squash applied to the drawn line (1.0 = faithful)

    def construct(self):
        horiz = Line([-3, 0, 0], [3, 0, 0], name="h")
        # a line meant to be 30 deg above horizontal
        d = np.array([np.cos(np.radians(30)), np.sin(np.radians(30)) * self.sy, 0]) * 3
        tilted = Line(ORIGIN, d, name="t")
        lbl = Text("phi = 30", font_size=24, name="lbl").to_edge(RIGHT)
        self.play(FadeIn(horiz), FadeIn(tilted), FadeIn(lbl))
        self.probe("ratio", lambda: [1.0, 0.5, 0.25])


class GoodScene(_Base):
    pass


class SquashedScene(_Base):
    sy = 1.5  # planted bug: drawn angle becomes ~41 deg, not 30


class OffFrameScene(_Base):
    def construct(self):
        super().construct()
        self.play(FadeIn(Text("way off to the side", font_size=24).move_to([9, 0, 0])))
