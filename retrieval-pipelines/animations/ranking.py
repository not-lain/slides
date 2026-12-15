from style import *

# ---------------------------------------------------------------- RRF merge

K = 2  # Qdrant's default RRF constant, ranks start at 1

MEANING = ["Error codes guide", "Printer overview", "E1047 sensor fix", "Paper jams", "Cleaning tips"]
KEYWORD = ["E1047 sensor fix", "X200 spec sheet", "E1047 firmware note", "Printer overview", "Error codes guide"]

ROW_H = 0.58
STEP = 0.72
TOP_Y = 1.45


def points(rank):
    return 1 / (K + rank)


def fmt(v):
    return f"{v:.3f}"


def box(name, color, w):
    b = RoundedRectangle(corner_radius=0.12, width=w, height=ROW_H)
    b.set_fill(color, 0.18).set_stroke(color, 2)
    label = txt(name, 24).move_to(b).align_to(b, LEFT).shift(RIGHT * 0.18)
    return VGroup(b, label)


def ranked_list(names, color, title):
    rows = []
    for i, name in enumerate(names):
        num = txt(str(i + 1), 24, color)
        b = box(name, color, 3.3)
        b.move_to([0, TOP_Y - i * STEP, 0])
        num.next_to(b, LEFT, buff=0.18)
        pts = txt(fmt(points(i + 1)), 24, LAVENDER).next_to(b, RIGHT, buff=0.18)
        rows.append({"name": name, "num": num, "box": b, "pts": pts})
    head = txt(title, 28, color, weight=BOLD).move_to([0, TOP_Y + 0.8, 0])
    return head, rows


def list_group(head, rows, with_pts=True):
    g = VGroup(head)
    for r in rows:
        g.add(r["num"], r["box"])
        if with_pts:
            g.add(r["pts"])
    return g


class RRFMerge(Scene):
    def construct(self):
        query = txt('Question: "error E1047 on X200 printer"', 26, PINK).to_edge(UP, buff=0.35)

        lh, lrows = ranked_list(MEANING, VIOLET, "Meaning search")
        rh, rrows = ranked_list(KEYWORD, RED, "Keyword search")
        left = list_group(lh, lrows)
        right = list_group(rh, rrows)
        # position using the full rows (with points) so beat 2 needs no shift
        left.move_to([-3.45, left.get_y(), 0])
        right.move_to([3.45, right.get_y(), 0])

        self.play(FadeIn(query, shift=DOWN * 0.2), run_time=0.6)
        self.play(
            FadeIn(lh), FadeIn(rh),
            LaggedStart(*[FadeIn(VGroup(r["num"], r["box"]), shift=RIGHT * 0.3) for r in lrows], lag_ratio=0.15),
            LaggedStart(*[FadeIn(VGroup(r["num"], r["box"]), shift=LEFT * 0.3) for r in rrows], lag_ratio=0.15),
            run_time=1.4,
        )
        cap = caption(self, None, "Scores are on different scales, so compare positions")
        self.wait(1.3)

        # Beat 2: points per position
        cap = caption(self, cap, "Higher in a list = more points")
        self.play(
            LaggedStart(*[FadeIn(r["pts"], shift=LEFT * 0.2) for r in lrows], lag_ratio=0.15),
            LaggedStart(*[FadeIn(r["pts"], shift=LEFT * 0.2) for r in rrows], lag_ratio=0.15),
            run_time=1.4,
        )
        self.wait(1.1)

        # Beat 3: shrink side lists to the edges, merge shared items in the middle
        shared = [n for n in MEANING if n in KEYWORD]
        dim_anims = [
            r[k].animate.set_opacity(0.3)
            for r in lrows + rrows if r["name"] not in shared
            for k in ("num", "box", "pts")
        ]
        self.play(*dim_anims, run_time=0.5)
        cap = caption(self, cap, "Ranking well in both lists wins (Reciprocal Rank Fusion)")
        top = left.get_top()[1]
        self.play(
            left.animate.scale(0.75).to_edge(LEFT, buff=0.2).align_to([0, top, 0], UP),
            right.animate.scale(0.75).to_edge(RIGHT, buff=0.2).align_to([0, top, 0], UP),
            run_time=0.7,
        )
        mid_head = txt("Both lists added", 28, INK, weight=BOLD).move_to([0, TOP_Y + 0.8, 0])
        self.play(FadeIn(mid_head), run_time=0.4)

        def slot(i):
            return np.array([0, TOP_Y - i * STEP, 0])

        lby = {r["name"]: r for r in lrows}
        rby = {r["name"]: r for r in rrows}
        mid_rows = {}
        for i, name in enumerate(shared):
            lr, rr = lby[name], rby[name]
            mb = box(name, LAVENDER, 3.0).move_to(slot(i) + LEFT * 1.1)
            a = txt(fmt(points(MEANING.index(name) + 1)), 24, LAVENDER)
            plus = txt("+", 24, INK)
            b = txt(fmt(points(KEYWORD.index(name) + 1)), 24, PINK)
            expr = VGroup(a, plus, b).arrange(RIGHT, buff=0.12).next_to(mb, RIGHT, buff=0.25)
            self.play(
                lr["box"][0].animate.set_stroke(INK, 3), rr["box"][0].animate.set_stroke(INK, 3),
                run_time=0.25,
            )
            self.play(
                TransformFromCopy(lr["box"], mb),
                TransformFromCopy(lr["pts"], a),
                TransformFromCopy(rr["pts"], b),
                FadeIn(plus),
                run_time=0.75,
            )
            total = points(MEANING.index(name) + 1) + points(KEYWORD.index(name) + 1)
            s = txt(fmt(total), 24, INK, weight=BOLD).next_to(mb, RIGHT, buff=0.25)
            self.play(
                ReplacementTransform(expr, s),
                lr["box"][0].animate.set_stroke(VIOLET, 2), rr["box"][0].animate.set_stroke(RED, 2),
                run_time=0.5,
            )
            mid_rows[name] = (VGroup(mb, s), total)

        order = sorted(shared, key=lambda n: -mid_rows[n][1])
        nums = VGroup()
        moves = []
        for i, name in enumerate(order):
            g, _ = mid_rows[name]
            target = slot(i) + LEFT * 1.1 - g[0].get_center() + g.get_center()
            moves.append(g.animate.move_to(target))
            nums.add(txt(str(i + 1), 24, INK).move_to(slot(i) + LEFT * 2.85))
        self.play(*moves, run_time=0.8)
        win = mid_rows[order[0]][0]
        self.play(
            FadeIn(nums),
            win[0][0].animate.set_fill(GREEN_OK, 0.22).set_stroke(GREEN_OK, 3),
            win[1].animate.set_color(GREEN_OK),
            nums[0].animate.set_color(GREEN_OK),
            run_time=0.6,
        )
        self.wait(1.9)


# ---------------------------------------------------------------- ColBERT MaxSim

Q_WORDS = ["reset", "my", "router"]
D_WORDS = ["how", "to", "restart", "your", "wifi", "router", "fast"]
SIM = {
    "reset": [0.21, 0.10, 0.82, 0.12, 0.35, 0.40, 0.18],
    "my": [0.15, 0.20, 0.09, 0.61, 0.14, 0.22, 0.08],
    "router": [0.12, 0.08, 0.38, 0.17, 0.66, 0.97, 0.11],
}


def word_box(w, color, size=28):
    t = txt(w, size)
    b = RoundedRectangle(corner_radius=0.12, width=max(t.width + 0.5, 1.2), height=0.7)
    b.set_fill(color, 0.2).set_stroke(color, 2.5)
    t.move_to(b).shift(DOWN * 0.07 if any(c in "gjpqy" for c in w) else 0)
    return VGroup(b, t)


class ColBERTMaxSim(Scene):
    def construct(self):
        qhead = txt("Question", 24, PINK).move_to([-5.9, 2.0, 0])
        dhead = txt("Document", 24, LAVENDER).move_to([-5.9, 0.55, 0])
        qboxes = VGroup(*[word_box(w, RED) for w in Q_WORDS]).arrange(RIGHT, buff=1.6).move_to([0, 2.0, 0])
        dboxes = VGroup(*[word_box(w, VIOLET) for w in D_WORDS]).arrange(RIGHT, buff=0.3).move_to([0, -0.75, 0])
        for q in qboxes:
            q[0].set_stroke(PINK, 2.5)

        self.play(FadeIn(qhead), LaggedStart(*[FadeIn(q, shift=DOWN * 0.2) for q in qboxes], lag_ratio=0.2), run_time=1.0)
        self.play(FadeIn(dhead), LaggedStart(*[FadeIn(d, shift=UP * 0.2) for d in dboxes], lag_ratio=0.1), run_time=1.2)

        # tiny "vector" bars under every word box
        def bars(m, color):
            vals = np.random.default_rng(sum(map(ord, m[1].text))).uniform(0.15, 0.5, 5)
            g = VGroup(*[Rectangle(width=0.09, height=h, stroke_width=0).set_fill(color, 0.9) for h in vals])
            g.arrange(RIGHT, buff=0.05, aligned_edge=DOWN)
            return g.next_to(m, UP, buff=0.12)

        vecs = VGroup(*[bars(q, PINK) for q in qboxes], *[bars(d, LAVENDER) for d in dboxes])
        cap = caption(self, None, "One small vector per word")
        self.play(LaggedStart(*[GrowFromEdge(v, DOWN) for v in vecs], lag_ratio=0.05), run_time=1.2)
        self.wait(1.2)
        self.play(FadeOut(vecs), run_time=0.4)

        cap = caption(self, cap, "Each question word finds its best match")
        best_labels = []
        for qi, w in enumerate(Q_WORDS):
            q = qboxes[qi]
            sims = SIM[w]
            bi = int(np.argmax(sims))
            lines = VGroup(*[
                Line(q.get_bottom(), d.get_top(), stroke_width=2, color=LAVENDER).set_opacity(0.35)
                for d in dboxes
            ])
            nums = VGroup(*[
                txt(f"{s:.2f}", 24, INK).next_to(d, DOWN, buff=0.2) for s, d in zip(sims, dboxes)
            ])
            self.play(q[0].animate.set_fill(RED, 0.5), Create(lines), FadeIn(nums), run_time=0.9)
            best_line = Line(q.get_bottom(), dboxes[bi].get_top(), stroke_width=5, color=GREEN_OK)
            self.play(
                nums[bi].animate.set_color(GREEN_OK),
                dboxes[bi][0].animate.set_stroke(GREEN_OK, 3),
                Create(best_line),
                run_time=0.5,
            )
            lab = txt(f"{sims[bi]:.2f}", 24, GREEN_OK, weight=BOLD)
            bg = BackgroundRectangle(lab, color=NAVY, fill_opacity=1, buff=0.06)
            label = VGroup(bg, lab).move_to(best_line.point_from_proportion(0.45) + RIGHT * 0.6).set_z_index(2)
            self.play(
                FadeOut(lines), FadeOut(VGroup(*[n for i, n in enumerate(nums) if i != bi])),
                ReplacementTransform(nums[bi], label),
                q[0].animate.set_fill(RED, 0.2),
                run_time=0.6,
            )
            self.wait(0.4)
            best_labels.append(label)

        # Beat 3: add the best matches
        cap = caption(self, cap, "Add the best matches: the document's score (MaxSim)")
        vals = [txt(f"{SIM[w][int(np.argmax(SIM[w]))]:.2f}", 30, GREEN_OK, weight=BOLD) for w in Q_WORDS]
        p1, p2, eq = txt("+", 30), txt("+", 30), txt("=", 30)
        total = txt(f"{sum(max(SIM[w]) for w in Q_WORDS):.2f}", 36, GREEN_OK, weight=BOLD)
        row = VGroup(vals[0], p1, vals[1], p2, vals[2], eq, total).arrange(RIGHT, buff=0.25).move_to([0, -2.3, 0])
        self.play(
            *[ReplacementTransform(best_labels[i], vals[i]) for i in range(3)],
            run_time=1.0,
        )
        self.play(FadeIn(p1), FadeIn(p2), run_time=0.4)
        self.play(FadeIn(eq), FadeIn(total, scale=1.3), run_time=0.6)
        frame = SurroundingRectangle(total, color=GREEN_OK, buff=0.15, corner_radius=0.1)
        self.play(Create(frame), run_time=0.5)
        self.wait(1.8)
