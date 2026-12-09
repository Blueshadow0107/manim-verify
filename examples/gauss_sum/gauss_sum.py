"""Gauss's sum, drawn and checked. 1 + 2 + ... + n = n(n+1)/2, shown with dots for n = 6.

Run: uv run --project ../.. manim render -qm gauss_sum.py GaussSum
Every number and the formula on screen is bound to Lean (see gauss_sum.claims.json); the ledger prints at the end.
"""
from manim import *
from manim_verify import VerifiedScene

config.background_color = "#14111f"

N = 6
P = 0.55                      # dot pitch (scene units); the claims file uses the same number
CY = 0.45                     # vertical centre of the dot stage
STAIR, FLIP = BLUE_C, ORANGE


def T(s, size, **kw):
    return Text(s, font_size=size, font="DejaVu Sans", **kw)


def tri(n):
    return n * (n + 1) // 2


def xy(col, row, cx, cols):   # lattice -> scene coords, a block of `cols` columns centred at cx
    return np.array([cx + (col - (cols + 1) / 2) * P, CY + ((N + 1) / 2 - row) * P, 0])


class GaussSum(VerifiedScene):
    def caption(self, text, first=False):
        new = T(text, 30, color=WHITE).to_edge(DOWN, buff=0.55)
        if first:
            self.play(FadeIn(new, shift=UP * 0.2))
        else:
            self.play(FadeOut(self.cap, shift=UP * 0.2), FadeIn(new, shift=UP * 0.2))
        self.cap = new

    def construct(self):
        # ---- 1. hook ----------------------------------------------------------------------
        title = T("Adding 1 + 2 + 3 + … + n the lazy way", 44, color=WHITE).shift(UP * 1.6)
        sub = T("and having a computer check the maths", 28, color=GREY_B).next_to(title, DOWN, buff=0.35)
        q = T("What is 1 + 2 + 3 + 4 + 5 + 6 ?", 40, color=YELLOW).shift(DOWN * 0.9)
        self.play(FadeIn(title, shift=UP * 0.3), FadeIn(sub))
        self.wait(1.2)
        self.play(FadeIn(q))
        self.wait(2.0)
        self.play(FadeOut(title), FadeOut(sub), FadeOut(q))

        # ---- 2. the staircase -------------------------------------------------------------
        stair = {(r, c): Dot(xy(c, r, -2.6, N), radius=0.2, color=STAIR, name=f"stair_{r}_{c}")
                 for r in range(1, N + 1) for c in range(1, r + 1)}
        self.caption("Stack dots in rows: 1, then 2, then 3 … up to 6.", first=True)
        for r in range(1, N + 1):
            self.play(LaggedStart(*[GrowFromCenter(stair[(r, c)]) for c in range(1, r + 1)], lag_ratio=0.15), run_time=0.6)
        sum_label = T(str(tri(N)), 72, color=STAIR, name="sum_label").move_to([3.2, CY + 0.3, 0])
        sum_note = T("dots in all", 30, color=GREY_B).next_to(sum_label, DOWN, buff=0.2)
        self.play(FadeIn(sum_label), FadeIn(sum_note))
        self.wait(2.0)

        # ---- 3. flip a copy, fit them together -------------------------------------------
        self.caption("Now make a copy of the staircase and flip it upside down.")
        self.play(FadeOut(sum_label), FadeOut(sum_note))
        flip = {(r, c): Dot(xy(c, r, 2.6, N), radius=0.2, color=FLIP, name=f"flip_{r}_{c}") for (r, c) in stair}
        flip_g = VGroup(*flip.values())
        self.play(FadeIn(flip_g))
        self.wait(0.5)
        self.play(Rotate(flip_g, PI, about_point=flip_g.get_center()), run_time=1.6)
        self.wait(0.6)

        self.caption("Slide them together …")
        moves = [stair[k].animate.move_to(xy(k[1], k[0], 0, N + 1)) for k in stair]
        moves += [flip[(r, c)].animate.move_to(xy(N + 2 - c, N + 1 - r, 0, N + 1)) for (r, c) in flip]
        self.play(*moves, run_time=2.0)
        self.wait(0.6)

        everything = VGroup(*stair.values(), *flip.values())
        w_brace = Brace(everything, UP, buff=0.15)
        h_brace = Brace(everything, LEFT, buff=0.15)
        w_label = T(str(N + 1), 36, color=WHITE, name="w_label").next_to(w_brace, UP, buff=0.1)
        h_label = T(str(N), 36, color=WHITE, name="h_label").next_to(h_brace, LEFT, buff=0.1)
        self.caption("… and they make a perfect rectangle: 6 dots tall, 7 dots wide.")
        self.play(GrowFromCenter(w_brace), GrowFromCenter(h_brace), FadeIn(w_label), FadeIn(h_label))
        self.wait(1.5)

        # ---- 4. count the rectangle -------------------------------------------------------
        rect_total = T(str(N * (N + 1)), 72, color=YELLOW, name="rect_total").move_to([5.0, CY + 0.3, 0])
        rect_note = T("dots in the rectangle", 26, color=GREY_B).next_to(rect_total, DOWN, buff=0.2)
        self.caption("6 × 7 = 42 dots in the rectangle. That's two staircases.")
        self.play(FadeIn(rect_total), FadeIn(rect_note))
        self.wait(2.2)
        sum_label2 = sum_label.copy().move_to([-5.0, CY + 0.3, 0])
        sum_label2.name = "sum_label"
        sum_note2 = T("in one staircase", 26, color=GREY_B).next_to(sum_label2, DOWN, buff=0.2)
        self.caption("So one staircase is half of 42: that's 21. So 1+2+3+4+5+6 = 21.")
        self.play(FadeIn(sum_label2), FadeIn(sum_note2))
        self.wait(2.8)

        # ---- 5. what Lean checks ----------------------------------------------------------
        self.play(*[FadeOut(m) for m in [everything, w_brace, h_brace, w_label, h_label, rect_total, rect_note,
                                         sum_label2, sum_note2]])
        card = RoundedRectangle(corner_radius=0.25, width=12.8, height=4.1, stroke_color=PURPLE_B,
                                fill_color="#1f1a33", fill_opacity=1).shift(UP * 0.55)
        head = T("But that's only n = 6. Does it work for every n?", 32, color=WHITE).move_to(card.get_top() + DOWN * 0.6)
        stmt = Text("∀ (n : Nat), 2 * tri n = n * (n + 1)", font_size=34, font="DejaVu Sans Mono",
                    color=YELLOW, name="lean_stmt").move_to(card.get_center() + UP * 0.1)
        legend = T("tri n means 1 + 2 + … + n   (two staircases = n rows of n + 1)", 26, color=GREY_B
                   ).move_to(card.get_center() + DOWN * 0.8)
        ok = self.lean_ok("g.formula")
        verdict = T("✓ Lean has proved this for every n, not just 6" if ok else "not checked by Lean in this render",
                    30, color=GREEN_B if ok else RED_B).move_to(card.get_bottom() + UP * 0.5)
        self.caption("Lean is a proof checker: it accepts a claim\nonly when every step is justified.")
        self.play(FadeIn(card), FadeIn(head))
        self.wait(1.0)
        self.play(Write(stmt), run_time=2.0)
        self.play(FadeIn(legend))
        self.wait(1.5)
        self.play(FadeIn(verdict))
        self.wait(3.0)

        # ---- 6. payoff --------------------------------------------------------------------
        self.play(FadeOut(card), FadeOut(head), FadeOut(stmt), FadeOut(legend), FadeOut(verdict))
        formula = T("1 + 2 + … + n  =  n × (n + 1) ÷ 2", 44, color=WHITE).shift(UP * 1.7)
        n100 = T("For n = 100:", 34, color=GREY_B).next_to(formula, DOWN, buff=0.7)
        payoff = T(str(tri(100)), 96, color=YELLOW, name="payoff").next_to(n100, DOWN, buff=0.35)
        self.caption("No adding 100 numbers one by one. Just half of 100 × 101.")
        self.play(FadeIn(formula))
        self.wait(1.2)
        self.play(FadeIn(n100), FadeIn(payoff))
        self.wait(3.0)
        self.play(FadeOut(formula), FadeOut(n100), FadeOut(payoff), FadeOut(self.cap))
        end = T("The numbers and the formula in this video\nare checked against Lean.", 30, color=GREY_B)
        end2 = T("made with manim-verify", 24, color=GREY_C).next_to(end, DOWN, buff=0.4)
        self.play(FadeIn(end), FadeIn(end2))
        self.wait(2.5)
