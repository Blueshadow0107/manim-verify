"""Euclid, Elements Book I, Proposition 1: on any segment AB you can build an equilateral triangle.
The point of this one is the AXIOMS: Lean lists everything the proof depends on, and the video must explain each.

Run: uv run --project ../.. manim render -qm euclid_i1.py EuclidI1
"""
from manim import *
from manim_verify import VerifiedScene

config.background_color = "#14111f"

L = 2.6                                              # length of AB (scene units)
A = np.array([-2.2, 0.4, 0.0])
B = A + np.array([L, 0, 0])
C = A + np.array([L / 2, L * np.sqrt(3) / 2, 0])     # the apex of the equilateral triangle
RA, RB = BLUE_C, ORANGE


def T(s, size, **kw):
    if "\n" in s:
        kw.setdefault("line_spacing", 1.4)     # multi-line text is cramped otherwise
    return Text(s, font_size=size, font="DejaVu Sans", **kw)


def side_card(title, lines, color, y=1.1):
    box = RoundedRectangle(corner_radius=0.2, width=3.7, height=2.3, stroke_color=color, fill_color="#1f1a33",
                           fill_opacity=1).move_to([5.2, y, 0])
    head = T(title, 24, color=color).move_to(box.get_top() + DOWN * 0.45)
    body = VGroup(*[T(s, 22, color=WHITE) for s in lines]).arrange(DOWN, buff=0.14).move_to(box.get_center() + DOWN * 0.3)
    return VGroup(box, head, body)


class EuclidI1(VerifiedScene):
    def caption(self, text, first=False):
        new = T(text, 30, color=WHITE).to_edge(DOWN, buff=0.45)
        if first:
            self.play(FadeIn(new, shift=UP * 0.2))
        else:
            self.play(FadeOut(self.cap, shift=UP * 0.2), FadeIn(new, shift=UP * 0.2))
        self.cap = new

    def construct(self):
        claim = next(c for c in self.claims if c["id"] == "euclid.i1")
        used = claim["lean"].get("axioms_used", [])             # what Lean says the proof depends on
        notes = claim["lean"].get("axiom_notes", {})            # plain-English explanations

        # ---- 1. what is an axiom? ---------------------------------------------------------
        h1 = T("How do you prove anything?", 46, color=WHITE).shift(UP * 1.7)
        h2 = T("Start with rules everyone agrees on. They're called axioms.", 32, color=YELLOW).shift(UP * 0.4)
        h3 = T("Euclid did exactly this, around 300 BC, in a book called the Elements.", 28, color=GREY_B).shift(DOWN * 0.7)
        self.play(FadeIn(h1, shift=UP * 0.3))
        self.wait(1.0)
        self.play(FadeIn(h2))
        self.wait(1.8)
        self.play(FadeIn(h3))
        self.wait(2.4)
        self.play(FadeOut(h1), FadeOut(h2), FadeOut(h3))

        # ---- 2. the theorem ---------------------------------------------------------------
        title = T("Elements, Proposition I.1", 30, color=GREY_B).to_corner(UL, buff=0.45)
        ab = Line(A, B, color=WHITE, stroke_width=6, name="AB")
        pa, pb = Dot(A, radius=0.09, color=WHITE, name="pt_A"), Dot(B, radius=0.09, color=WHITE, name="pt_B")
        la, lb = T("A", 36).next_to(pa, LEFT, buff=0.2), T("B", 36).next_to(pb, RIGHT, buff=0.2)
        self.play(FadeIn(title))
        self.caption("The first theorem: on any line segment AB\nyou can build an equilateral triangle.", first=True)
        self.play(Create(ab), FadeIn(pa), FadeIn(pb), FadeIn(la), FadeIn(lb))
        self.wait(2.5)

        # ---- 3. the construction ----------------------------------------------------------
        post = side_card("Postulate 3", ["You may draw a circle", "with any centre and", "any radius."], YELLOW)
        circ_a = Circle(radius=L, color=RA, stroke_width=4, name="circ_A").move_to(A)
        circ_b = Circle(radius=L, color=RB, stroke_width=4, name="circ_B").move_to(B)
        self.caption("Draw a circle centred at A, passing through B.")
        self.play(FadeIn(post, shift=LEFT * 0.3))
        self.play(Create(circ_a), run_time=2.0)
        self.wait(0.6)
        self.caption("Draw another, centred at B, passing through A.")
        self.play(Create(circ_b), run_time=2.0)
        self.wait(0.8)
        pc = Dot(C, radius=0.09, color=YELLOW, name="pt_C")
        lc = T("C", 36, color=YELLOW).next_to(pc, UP, buff=0.2)
        self.caption("The circles cross at a point. Call it C.")
        self.play(FadeOut(post), FadeIn(pc, scale=2.5), FadeIn(lc))
        self.wait(1.0)
        ac = Line(A, C, color=RA, stroke_width=6, name="AC")
        bc = Line(B, C, color=RB, stroke_width=6, name="BC")
        self.caption("Join C to A and to B.")
        self.play(Create(ac), Create(bc))
        self.wait(1.0)

        # ---- 4. why the sides are equal ---------------------------------------------------
        ab_blue = ab.copy().set_color(RA)
        self.caption("AC and AB are both radii of the blue circle, so AC = AB.")
        self.play(ab.animate.set_color(RA), Indicate(ac, color=RA, scale_factor=1.0))
        self.wait(1.6)
        self.caption("BC and BA are both radii of the orange circle, so BC = BA.")
        self.play(ab.animate.set_color(RB), Indicate(bc, color=RB, scale_factor=1.0))
        self.wait(1.6)
        cn = side_card("Common Notion 1", ["Two things equal to", "a third thing are", "equal to each other."], YELLOW)
        self.caption("Both equal AB, so AC = BC too. All three sides are equal.")
        self.play(FadeIn(cn, shift=LEFT * 0.3), ab.animate.set_color(WHITE))
        tri = Polygon(A, B, C, stroke_width=0, fill_color=YELLOW, fill_opacity=0.18, name="tri")
        self.play(FadeIn(tri))
        self.wait(2.8)
        self.play(FadeOut(cn))

        # ---- 5. what Lean says ------------------------------------------------------------
        geometry = [ab, ac, bc, pa, pb, pc, la, lb, lc, circ_a, circ_b, tri, title]
        self.play(*[FadeOut(m) for m in geometry])
        card = RoundedRectangle(corner_radius=0.25, width=12.8, height=3.6, stroke_color=PURPLE_B,
                                fill_color="#1f1a33", fill_opacity=1).shift(UP * 0.6)
        head = T("Lean can check that proof too.", 32, color=WHITE).move_to(card.get_top() + DOWN * 0.6)
        stmt = Text("∀ (a b : Point), a ≠ b → ∃ c, Cong a b a c ∧ Cong a b b c", font_size=25,
                    font="DejaVu Sans Mono", color=YELLOW, name="lean_stmt").move_to(card.get_center() + DOWN * 0.1)
        ok = self.lean_ok("euclid.i1")
        verdict = T("✓ Lean accepted the proof" if ok else "not checked by Lean in this render", 30,
                    color=GREEN_B if ok else RED_B).move_to(card.get_bottom() + UP * 0.55)
        self.caption("“For any two different points a and b\nthere is a c with ab = ac = bc.”")
        self.play(FadeIn(card), FadeIn(head))
        self.play(Write(stmt), run_time=2.4)
        self.play(FadeIn(verdict))
        self.wait(3.0)

        # ---- 6. what the proof depends on -------------------------------------------------
        self.play(FadeOut(card), FadeOut(head), FadeOut(stmt), FadeOut(verdict))
        panel = RoundedRectangle(corner_radius=0.25, width=13.0, height=4.7, stroke_color=PURPLE_B,
                                 fill_color="#1f1a33", fill_opacity=1).shift(UP * 0.6)
        phead = T("Lean also lists everything the proof depends on:", 30, color=WHITE).move_to(panel.get_top() + DOWN * 0.5)
        order = [a for a in notes if a in used]                  # explained ones; an unexplained axiom gets no row,
        rows = []                                                # and the ledger flags the claim
        for i, a in enumerate(order):
            y = 1.9 - i * 0.55
            nm = Text(a, font_size=24, font="DejaVu Sans Mono", color=YELLOW).move_to([-6.1, y, 0], aligned_edge=LEFT)
            ex = T(notes[a], 22, color=GREY_A, name=f"axiom_{a}").move_to([-3.4, y, 0], aligned_edge=LEFT)
            rows.append(VGroup(nm, ex))
        self.caption("Most are basic ideas about points and equal lengths.\nBut one is a real assumption.", first=False)
        self.play(FadeIn(panel), FadeIn(phead))
        for r in rows:
            self.play(FadeIn(r, shift=RIGHT * 0.2), run_time=0.7)
            self.wait(0.5)
        self.wait(1.0)
        hid = rows[order.index("circles_meet")] if "circles_meet" in order else rows[-1]
        mark = SurroundingRectangle(hid, color=ORANGE, buff=0.08, stroke_width=3)
        tag = T("↑ the one Euclid never wrote down", 28, color=ORANGE).move_to([0, -2.1, 0])
        self.play(Create(mark), FadeIn(tag))
        self.wait(3.0)

        # ---- 7. the gap -------------------------------------------------------------------
        self.play(*[FadeOut(m) for m in [panel, phead, *rows, mark, tag]])
        g1 = T("Why do the two circles meet?", 44, color=WHITE)
        g2 = T("Euclid never says. He just looks at the picture.", 32, color=YELLOW)
        g3 = T("In a plane that only has rational coordinates, the circles\nslip through each other: C would need √3.", 28, color=GREY_B)
        g4 = T("Hilbert added the missing axioms in 1899.", 30, color=GREY_B)
        block = VGroup(g1, g2, g3, g4).arrange(DOWN, buff=0.45).shift(UP * 0.5)
        self.caption("Axioms matter: a proof is only as solid as what it quietly assumes.")
        for g in block:
            self.play(FadeIn(g, shift=UP * 0.2))
            self.wait(1.8 if g is not g3 else 3.0)
        self.wait(1.5)
        self.play(FadeOut(block), FadeOut(self.cap))
        end = T("Every axiom Lean says this proof needs is explained in this video.", 30, color=GREY_B)
        end2 = T("made with manim-verify", 24, color=GREY_C).next_to(end, DOWN, buff=0.4)
        self.play(FadeIn(end), FadeIn(end2))
        self.wait(2.5)
