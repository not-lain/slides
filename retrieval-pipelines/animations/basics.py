from style import *

import numpy as np


class EmbeddingMap(Scene):
    def construct(self):
        # left column: sentence -> embedding model -> numbers
        S_POS = np.array([-4.6, 2.2, 0])
        N_POS = np.array([-4.6, -1.1, 0])
        box = RoundedRectangle(corner_radius=0.2, width=3.6, height=1.0, color=INK, stroke_width=2)
        box.set_fill(DIM, 0.5).move_to([-4.6, 0.55, 0])
        box_lbl = txt("embedding model", 26)
        box_lbl.move_to(box)
        a1 = Arrow(S_POS + DOWN * 0.3, box.get_top(), buff=0.1, color=DIM, stroke_width=4)
        a2 = Arrow(box.get_bottom(), N_POS + UP * 0.3, buff=0.1, color=DIM, stroke_width=4)

        # right: the map of meaning
        M = np.array([3.3, 0.35, 0])
        frame = RoundedRectangle(corner_radius=0.25, width=6.3, height=5.0, color=DIM, stroke_width=2)
        frame.move_to(M)
        map_title = txt("map of meaning", 26, LAVENDER).next_to(frame, UP, buff=0.15)

        cap = caption(self, None, "An embedding model turns text into numbers")
        self.play(FadeIn(box), FadeIn(box_lbl), GrowArrow(a1), GrowArrow(a2),
                  Create(frame), FadeIn(map_title), run_time=0.8)

        docs = [
            ("refund policy", (-1.9, 1.2), UP, "[0.12, -0.48, 0.91, ...]"),
            ("money back", (-0.3, 1.6), UP, "[0.15, -0.44, 0.87, ...]"),
            ("return an order", (-1.5, 0.3), DOWN, "[0.09, -0.51, 0.80, ...]"),
            ("reset password", (1.0, -1.3), DOWN, "[-0.73, 0.22, 0.05, ...]"),
            ("can't log in", (2.0, -0.6), DOWN, "[-0.70, 0.31, 0.11, ...]"),
            ("office hours", (1.9, 1.6), DOWN, "[0.44, 0.67, -0.38, ...]"),
        ]
        dots = {}
        for i, (s, rel, side, nums) in enumerate(docs):
            k = 1.0 if i == 0 else 0.5
            sent = txt(s, 30, LAVENDER).move_to(S_POS)
            num = txt(nums, 24, LAVENDER).move_to(N_POS)
            pos = M + np.array([rel[0], rel[1], 0])
            d = dot(VIOLET, 0.13).move_to(pos)
            lbl = txt(s, 24, LAVENDER).next_to(d, side, buff=0.1)
            self.play(FadeIn(sent, shift=DOWN * 0.2), run_time=0.5 * k)
            self.play(FadeOut(sent, target_position=box.get_center(), scale=0.4),
                      Indicate(box, color=LAVENDER, scale_factor=1.05), run_time=0.6 * k)
            self.play(FadeIn(num, shift=DOWN * 0.3), run_time=0.5 * k)
            if i == 0:
                self.wait(0.4)
            self.play(ReplacementTransform(num, d), FadeIn(lbl), run_time=0.7 * k)
            dots[s] = d

        cap = caption(self, cap, "Similar meaning, nearby points")
        money = Ellipse(width=3.4, height=2.6, color=LAVENDER, stroke_width=2).set_stroke(opacity=0.5)
        money.move_to(M + np.array([-1.1, 1.0, 0]))
        login = Ellipse(width=2.8, height=1.8, color=LAVENDER, stroke_width=2).set_stroke(opacity=0.5)
        login.move_to(M + np.array([1.5, -1.05, 0])).rotate(0.4)
        self.play(Create(money), Create(login), run_time=0.8)
        self.wait(0.6)

        # the question
        cap = caption(self, cap, "Search = find the closest points")
        q = txt("Can I get my money back?", 28, RED).move_to(S_POS)
        qnum = txt("[0.13, -0.46, 0.88, ...]", 24, PINK).move_to(N_POS)
        qd = dot(RED, 0.15).move_to(M + np.array([-0.8, 0.7, 0]))
        self.play(FadeIn(q, shift=DOWN * 0.2), run_time=0.5)
        self.play(FadeOut(q.copy(), target_position=box.get_center(), scale=0.4),
                  Indicate(box, color=PINK, scale_factor=1.05), run_time=0.6)
        self.play(FadeIn(qnum, shift=DOWN * 0.3), run_time=0.5)
        self.play(ReplacementTransform(qnum, qd), run_time=0.8)

        near = ["refund policy", "money back", "return an order"]
        lines = [Line(qd.get_center(), dots[n].get_center(), color=GREEN_OK, stroke_width=5) for n in near]
        for l in lines:
            l.set_z_index(-1)
        self.play(LaggedStart(*[Create(l) for l in lines], lag_ratio=0.3), run_time=1.0)
        self.play(*[dots[n].animate.set_color(GREEN_OK).scale(1.3) for n in near], run_time=0.5)
        self.wait(1.6)


class CosineSimilarity(Scene):
    def construct(self):
        O = np.array([-4.6, -1.7, 0])
        L = 4.2
        theta = ValueTracker(18)

        doc = Arrow(O, O + RIGHT * L, buff=0, color=VIOLET, stroke_width=8, max_tip_length_to_length_ratio=0.08)
        doc_lbl = txt("document", 26, LAVENDER).next_to(doc.get_end(), DOWN, buff=0.2)

        def q_end():
            a = theta.get_value() * DEGREES
            return O + L * np.array([np.cos(a), np.sin(a), 0])

        q = always_redraw(lambda: Arrow(O, q_end(), buff=0, color=RED, stroke_width=8,
                                        max_tip_length_to_length_ratio=0.08))
        q_lbl = always_redraw(lambda: txt("question", 26, PINK).move_to(
            O + (L + 0.75) * np.array([np.cos(theta.get_value() * DEGREES), np.sin(theta.get_value() * DEGREES), 0])))
        arc = always_redraw(lambda: Arc(radius=1.1, start_angle=0, angle=theta.get_value() * DEGREES,
                                        arc_center=O, color=INK, stroke_width=4))

        def ang_pos():
            a = theta.get_value() * DEGREES / 2
            return O + 1.6 * np.array([np.cos(a), np.sin(a), 0])

        ang = always_redraw(lambda: txt(f"{round(theta.get_value())}°", 28).move_to(ang_pos()))

        # score panel
        P = np.array([3.6, 0.6, 0])
        s_lbl = txt("similarity", 30, INK).move_to(P + UP * 1.3)
        score_col = [GREEN_OK]
        score = always_redraw(lambda: txt(f"{abs(np.cos(theta.get_value() * DEGREES)):.2f}", 96,
                                          score_col[0], weight=BOLD).move_to(P))
        hint = txt("same way = 1     right angle = 0", 24, LAVENDER).set_opacity(0.7).move_to(P + DOWN * 2.3)

        def verdict(s, c):
            return txt(s, 34, c, weight=BOLD).move_to(P + DOWN * 1.2)

        v = verdict("very similar", GREEN_OK)

        cap = caption(self, None, "Cosine similarity: do the arrows point the same way?")
        self.add(arc, ang)
        self.play(GrowArrow(doc), FadeIn(doc_lbl), FadeIn(q), FadeIn(q_lbl),
                  FadeIn(s_lbl), FadeIn(score), FadeIn(v), FadeIn(hint), run_time=0.8)
        self.wait(1.4)

        stops = [(60, "loosely related", LAVENDER), (90, "unrelated", PINK), (18, "very similar", GREEN_OK)]
        for a, word, col in stops:
            self.play(FadeOut(v, run_time=0.3))
            score_col[0] = INK
            self.play(theta.animate.set_value(a), run_time=1.8)
            score_col[0] = col
            v = verdict(word, col)
            self.play(FadeIn(v, scale=1.1), run_time=0.4)
            self.wait(1.6)


class Chunking(Scene):
    def construct(self):
        grey = INK
        doc = RoundedRectangle(corner_radius=0.15, width=3.6, height=6.1, color=INK, stroke_width=2)
        doc.set_fill("#141b2e", 1).move_to([0, 0.45, 0]).set_z_index(-3)

        def section(title, widths):
            h = txt(title, 26, LAVENDER, weight=BOLD)
            ls = VGroup(*[Rectangle(width=w, height=0.09, stroke_width=0).set_fill(grey, 0.4) for w in widths])
            ls.arrange(DOWN, buff=0.24, aligned_edge=LEFT)
            return VGroup(h, ls).arrange(DOWN, buff=0.25, aligned_edge=LEFT)

        secs = [
            section("Billing", [2.9, 2.6, 2.8, 2.2]),
            section("Refunds", [2.8, 2.9, 2.4, 2.7]),
            section("Shipping", [2.9, 2.5, 2.8, 2.0]),
        ]
        body = VGroup(*secs).arrange(DOWN, buff=0.35, aligned_edge=LEFT)
        body.move_to(doc)

        cap = caption(self, None, "Long documents are cut into chunks")
        self.play(FadeIn(doc), FadeIn(body), run_time=0.8)
        self.wait(0.8)

        # cut lines just above headings 2 and 3
        cuts = VGroup()
        for s in secs[1:]:
            y = s[0].get_top()[1] + 0.17
            cuts.add(DashedLine([-2.1, y, 0], [2.1, y, 0], color=PINK, stroke_width=3, dash_length=0.12))
        self.play(LaggedStart(*[Create(c) for c in cuts], lag_ratio=0.4), run_time=1.0)

        cap = caption(self, cap, "Cut at headings, keep a little overlap")
        # overlap band: last line of each section is shared with the next card
        bands = []
        for s in secs[:2]:
            last = s[1][-1]
            hl = Rectangle(width=3.2, height=0.24, stroke_width=0).set_fill(LAVENDER, 0.35)
            hl.move_to(last).align_to(last, LEFT).shift(LEFT * 0.1)
            hl.set_z_index(-1)
            s.add(hl)
            bands.append(VGroup(hl, last))
        self.play(*[FadeIn(b[0]) for b in bands], *[b[1].animate.set_fill(LAVENDER, 0.9) for b in bands],
                  run_time=0.6)
        self.wait(0.6)

        # build card targets
        xs = [-4.4, 0, 4.4]
        cards, targets, band_targets = [], [], []
        for i, s in enumerate(secs):
            t = s.copy()
            parts = [t]
            bt = None
            if i > 0:
                bt = bands[i - 1].copy()
                parts = [bt, t]
            grp = VGroup(*parts).arrange(DOWN, buff=0.22, aligned_edge=LEFT)
            card = RoundedRectangle(corner_radius=0.15, width=3.7, height=3.0, color=LAVENDER, stroke_width=2)
            card.set_fill("#141b2e", 1).move_to([xs[i], 0.55, 0])
            grp.move_to(card).align_to(card, UP).shift(DOWN * 0.3)
            card.set_z_index(-2)
            cards.append(card)
            targets.append(t)
            band_targets.append(bt)

        self.play(FadeOut(doc), FadeOut(cuts),
                  *[FadeIn(c) for c in cards],
                  *[Transform(s, t) for s, t in zip(secs, targets)],
                  *[TransformFromCopy(bands[i - 1], band_targets[i]) for i in (1, 2)],
                  run_time=1.4)
        self.wait(1.2)

        cap = caption(self, cap, "Each chunk becomes one vector")
        nums = ["[0.21, -0.67, 0.40, ...]", "[0.18, -0.59, 0.52, ...]", "[-0.33, 0.12, 0.75, ...]"]
        anims = []
        for i in range(3):
            grp = VGroup(cards[i], secs[i])
            if band_targets[i] is not None:
                grp.add(band_targets[i])
            d = dot(VIOLET, 0.22).move_to([xs[i], 0.9, 0])
            lbl = txt(nums[i], 24, LAVENDER).next_to(d, DOWN, buff=0.35)
            anims.append(Succession(AnimationGroup(FadeOut(grp, scale=0.1, target_position=d.get_center()),
                                                   GrowFromCenter(d), run_time=0.9),
                                    FadeIn(lbl, shift=UP * 0.2, run_time=0.5)))
        self.play(LaggedStart(*anims, lag_ratio=0.35))
        self.wait(1.6)
