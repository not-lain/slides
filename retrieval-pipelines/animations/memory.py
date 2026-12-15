from style import *
import random

import av as _av
import manim.scene.scene_file_writer as _sfw


class _LosslessAV:
    """Encode partial movies losslessly (manim 0.21 hardcodes crf 23), so frames
    that do not move stay byte-identical and the GIF stays small."""

    def __getattr__(self, name):
        return getattr(_av, name)

    def open(self, *args, **kwargs):
        container = _av.open(*args, **kwargs)
        if kwargs.get("mode") != "w":
            return container

        class _Container:
            def __getattr__(self, name):
                return getattr(container, name)

            def add_stream(self, codec, *a, options=None, **k):
                if codec == "libx264" and options:
                    options = {**options, "crf": "0"}
                return container.add_stream(codec, *a, options=options, **k)

        return _Container()


_sfw.av = _LosslessAV()


def node(lang, pos):
    """A circle with its language written inside."""
    if lang == "en":
        c = Circle(0.3, color=VIOLET, fill_opacity=1).set_stroke(INK, 1.5, opacity=0.6)
        t = txt("en", 22, INK)
    else:
        c = Circle(0.3, color=LAVENDER, fill_color=NAVY, fill_opacity=1).set_stroke(LAVENDER, 4)
        t = txt("de", 22, LAVENDER)
    return VGroup(c, t.move_to(c)).move_to(pos)


class FilteredSearch(Scene):
    def construct(self):
        P = {
            "A1": ("de", (-5.2, 1.2)), "A2": ("de", (-4.4, -0.9)),
            "E1": ("en", (-3.3, 1.9)), "E2": ("en", (-3.2, 0.1)), "E3": ("en", (-2.6, -1.7)),
            "B1": ("de", (-1.5, 0.9)),
            "E4": ("en", (0.0, 2.0)), "E5": ("en", (0.1, -0.4)), "E6": ("en", (-0.7, -1.8)),
            "C1": ("de", (1.6, 1.1)), "C2": ("de", (1.8, -1.4)),
            "E7": ("en", (3.1, 2.0)), "E8": ("en", (3.3, -0.1)),
            "D1": ("de", (4.8, 1.0)),
        }
        E = [("A1", "A2"), ("A1", "E1"), ("A1", "E2"), ("A2", "E2"), ("A2", "E3"), ("E1", "E2"),
             ("E1", "B1"), ("E2", "B1"), ("E1", "E4"), ("B1", "E4"), ("B1", "E5"), ("E3", "E6"),
             ("E5", "E6"), ("E2", "E3"), ("E4", "C1"), ("E5", "C1"), ("E5", "C2"), ("E6", "C2"),
             ("C1", "C2"), ("C1", "E7"), ("C1", "E8"), ("C2", "E8"), ("E7", "D1"), ("E8", "D1"),
             ("E4", "E7")]
        pos = {k: np.array([x, y, 0]) for k, (_, (x, y)) in P.items()}
        nodes = {k: node(lang, pos[k]) for k, (lang, _) in P.items()}
        edges = {e: Line(pos[e[0]], pos[e[1]], color=LAVENDER, stroke_width=3, stroke_opacity=0.55)
                 for e in E}
        graph = VGroup(*edges.values(), *nodes.values()).shift(DOWN * 0.15)

        title = txt("Every point is linked to its neighbors", 34, INK, BOLD).to_edge(UP, buff=0.35)
        query = VGroup(Star(5, outer_radius=0.26, color=RED, fill_opacity=1),
                       txt("query", 24, PINK)).arrange(DOWN, buff=0.1).move_to([5.9, -0.45, 0])

        self.play(FadeIn(title), Create(VGroup(*edges.values())), run_time=1.2)
        self.play(LaggedStart(*[GrowFromCenter(n) for n in nodes.values()], lag_ratio=0.05),
                  FadeIn(query), run_time=1.2)
        cap = caption(self, None, "Search walks along the roads to the closest point")
        self.wait(0.8)

        # Beat 1: apply the filter
        chip = VGroup(RoundedRectangle(corner_radius=0.2, width=3.4, height=0.7,
                                       color=PINK, fill_color=RED, fill_opacity=0.25),
                      txt("filter: lang = de", 26, PINK))
        chip[1].move_to(chip[0])
        chip.to_edge(UP, buff=0.3)
        en = [k for k, (lang, _) in P.items() if lang == "en"]
        broken = [e for e in E if e[0] in en or e[1] in en]
        self.play(FadeOut(title), run_time=0.3)
        self.play(FadeIn(chip, shift=DOWN * 0.2), run_time=0.4)
        self.play(*[nodes[k].animate.set_opacity(0.18) for k in en],
                  *[edges[e].animate.set_stroke(DIM, opacity=0.25) for e in broken],
                  run_time=1.2)
        cap = caption(self, cap, "Hide most points and the roads break")

        walker = Dot(radius=0.14, color=RED).set_stroke(PINK, 2).move_to(nodes["A1"])
        self.play(FadeIn(walker, scale=2), run_time=0.4)
        self.play(walker.animate.move_to(nodes["A2"]), run_time=0.8)
        self.play(walker.animate.move_to(nodes["A1"]), run_time=0.6)
        stuck = txt("stuck!", 26, RED, BOLD).next_to(nodes["A1"], UP, buff=0.2)
        self.play(FadeIn(stuck, scale=0.7), Wiggle(walker), run_time=0.8)
        self.wait(1.0)

        # Beat 2: extra roads between "de" points
        cap = caption(self, cap, "Qdrant adds extra roads between points that share a value")
        extra = [("A1", "B1"), ("B1", "C1"), ("C1", "D1")]
        dashed = VGroup(*[DashedLine(nodes[a].get_center(), nodes[b].get_center(), dash_length=0.15,
                                     color=GREEN_OK, stroke_width=4, buff=0.32) for a, b in extra])
        self.play(FadeOut(stuck), LaggedStart(*[Create(d) for d in dashed], lag_ratio=0.2),
                  run_time=1.6)
        self.bring_to_front(*nodes.values(), walker)
        for k in ["B1", "C1", "D1"]:
            self.play(walker.animate.move_to(nodes[k]), run_time=0.7)
        self.play(walker.animate.scale(0.01), nodes["D1"][0].animate.set_stroke(GREEN_OK, 6), nodes["D1"][1].animate.set_color(GREEN_OK),
                  Flash(nodes["D1"], color=GREEN_OK, line_length=0.25, flash_radius=0.45),
                  run_time=0.8)
        self.remove(walker)
        found = txt("closest \"de\" point", 24, GREEN_OK).next_to(nodes["D1"], UP, buff=0.15)
        self.play(FadeIn(found), run_time=0.5)
        cap = caption(self, cap, "Filter while searching: correct results, still fast", GREEN_OK)
        self.wait(1.8)
        self.play(*[FadeOut(m) for m in self.mobjects], run_time=0.5)


class Quantization(Scene):
    def construct(self):
        vals = [0.1234, -0.4821, 0.3310, 0.0712, -0.2650, -0.3905, 0.0458, 0.4417]
        ints = [round(v * 128) for v in vals]
        bits = [1 if v > 0 else 0 for v in vals]

        title = txt("Making a vector smaller", 36, INK, BOLD).to_edge(UP, buff=0.4)
        boxes = VGroup(*[RoundedRectangle(corner_radius=0.12, width=1.42, height=0.9, color=VIOLET,
                                          fill_color=VIOLET, fill_opacity=0.18).set_stroke(VIOLET, 3)
                         for _ in vals]).arrange(RIGHT, buff=0.12).move_to(UP * 1.4)
        nums = VGroup(*[txt(f"{v:.4f}", 26, INK).move_to(b) for v, b in zip(vals, boxes)])
        fmt = txt("float32: 4 bytes each", 30, LAVENDER).next_to(boxes, DOWN, buff=0.45)

        full = 10.0
        bar_left = np.array([-full / 2, -1.5, 0])
        track = Rectangle(width=full, height=0.55).set_stroke(DIM, 2).move_to(bar_left + RIGHT * full / 2)

        def bar(w, color):
            return Rectangle(width=w, height=0.55, fill_color=color, fill_opacity=0.9,
                             stroke_width=0).move_to(bar_left + RIGHT * w / 2)

        def size_label(s):
            return txt(s, 26, INK).next_to(track, UP, buff=0.2).align_to(track, LEFT)

        sz = bar(full, VIOLET)
        szl = size_label("whole vector (768 numbers): 3 KB")

        self.play(FadeIn(title), LaggedStart(*[FadeIn(b) for b in boxes], lag_ratio=0.06), run_time=1.0)
        self.play(FadeIn(nums), FadeIn(fmt), run_time=0.7)
        self.play(Create(track), GrowFromEdge(sz, LEFT), FadeIn(szl), run_time=1.0)
        cap = caption(self, None, "Each number takes 4 bytes of memory")
        self.wait(1.2)

        # int8
        new_nums = VGroup(*[txt(str(i), 30, INK).move_to(b) for i, b in zip(ints, boxes)])
        new_fmt = txt("int8: 1 byte each, 4x smaller", 30, LAVENDER).move_to(fmt)
        cap = caption(self, cap, "Round each number to a small whole number")
        self.play(*[Transform(a, b) for a, b in zip(nums, new_nums)], Transform(fmt, new_fmt),
                  Transform(sz, bar(full / 4, LAVENDER)),
                  Transform(szl, size_label("whole vector: 768 B")), run_time=1.4)
        self.wait(1.6)

        # binary
        bit_nums = VGroup(*[txt(str(bt), 34, INK if bt else LAVENDER, BOLD).move_to(b)
                            for bt, b in zip(bits, boxes)])
        bin_fmt = txt("binary: 1 bit each, 32x smaller", 30, LAVENDER).move_to(fmt)
        cap = caption(self, cap, "Keep only the sign: above zero is 1, below zero is 0")
        self.play(*[Transform(a, b) for a, b in zip(nums, bit_nums)], Transform(fmt, bin_fmt),
                  *[bx.animate.set_fill(VIOLET if bt else NAVY, 0.6 if bt else 1) for bx, bt in zip(boxes, bits)],
                  Transform(sz, bar(full / 32, GREEN_OK)),
                  Transform(szl, size_label("whole vector: 96 B")), run_time=1.4)
        self.wait(1.4)
        cap = caption(self, cap, "Like a smaller JPEG: much less space, almost the same picture", GREEN_OK)
        self.wait(2.2)
        self.play(*[FadeOut(m) for m in self.mobjects], run_time=0.5)


class Shortlist(Scene):
    def construct(self):
        rng = random.Random(7)
        n, cols, best_rank = 40, 10, 14  # best card sits at position 15
        fuzzy = [round(0.93 - i * 0.0095, 2) for i in range(n)]
        true = [round(s + rng.uniform(-0.035, 0.035), 2) for s in fuzzy]
        true[best_rank] = 0.95

        def slot(i):
            r, c = divmod(i, cols)
            return np.array([(c - (cols - 1) / 2) * 1.24, 1.45 - r * 0.86, 0])

        def tint(c, a):
            return ManimColor(NAVY).interpolate(ManimColor(c), a)

        def card(i, score, color=VIOLET):
            box = RoundedRectangle(corner_radius=0.1, width=1.1, height=0.68, color=color,
                                   fill_color=tint(color, 0.18), fill_opacity=1).set_stroke(color, 2.5)
            return VGroup(box, txt(f"{score:.2f}", 24, INK).move_to(box)).move_to(slot(i))

        cards = [card(i, s) for i, s in enumerate(fuzzy)]
        best = cards[best_rank]
        best[0].set_stroke(GREEN_OK, 4)

        title = txt("You ask for the 10 best matches", 34, INK, BOLD).to_edge(UP, buff=0.3).to_edge(LEFT, buff=0.6)
        legend = VGroup(RoundedRectangle(corner_radius=0.08, width=0.5, height=0.34).set_stroke(GREEN_OK, 4),
                        txt("the real best match", 24, GREEN_OK)).arrange(RIGHT, buff=0.2)
        legend.to_edge(UP, buff=0.38).to_edge(RIGHT, buff=0.6)
        top = SurroundingRectangle(VGroup(*cards[:cols]), color=LAVENDER, buff=0.1, corner_radius=0.12)
        top_l = txt("top 10", 24, LAVENDER).next_to(top, UP, buff=0.08).align_to(top, LEFT)

        self.play(FadeIn(title), FadeIn(legend),
                  LaggedStart(*[FadeIn(c) for c in cards], lag_ratio=0.02), run_time=1.0)
        cap = caption(self, None, "Fast first pass with the small, compressed vectors")
        self.play(Create(top), FadeIn(top_l), run_time=0.7)
        self.wait(0.6)
        cap = caption(self, cap, "Compressed scores are a little fuzzy: the best match ends up 15th")
        self.play(Indicate(best, color=GREEN_OK, scale_factor=1.2), run_time=1.0)
        self.wait(0.8)

        # shortlist
        short = SurroundingRectangle(VGroup(*cards), color=PINK, buff=0.12, corner_radius=0.12)
        short_l = txt("shortlist: 10 x 4 = 40", 26, PINK).next_to(short, DOWN, buff=0.12)
        cap = caption(self, cap, "So keep 4x more than you need")
        self.play(FadeOut(top), FadeOut(top_l), Create(short), FadeIn(short_l), run_time=1.0)
        self.wait(1.0)

        # rescore
        cap = caption(self, cap, "Re-score the shortlist with the original vectors")
        self.play(LaggedStart(*[Transform(c[1], txt(f"{t:.2f}", 24, INK).move_to(c[1]))
                                for c, t in zip(cards, true)], lag_ratio=0.02),
                  *[c[0].animate.set_stroke(LAVENDER).set_fill(tint(LAVENDER, 0.18), 1) for c in cards if c is not best],
                  run_time=1.2)
        self.wait(0.6)
        order = sorted(range(n), key=lambda i: -true[i])
        self.play(*[cards[i].animate.move_to(slot(r)) for r, i in enumerate(order)], run_time=1.3)
        top = SurroundingRectangle(VGroup(*[cards[i] for i in order[:cols]]), color=GREEN_OK, buff=0.1,
                                   corner_radius=0.12)
        top_l = txt("top 10", 24, GREEN_OK).next_to(top, UP, buff=0.08).align_to(top, LEFT)
        self.play(Create(top), FadeIn(top_l), FadeOut(short), FadeOut(short_l),
                  best[0].animate.set_fill(tint(GREEN_OK, 0.45), 1),
                  Flash(best, color=GREEN_OK, line_length=0.2, flash_radius=0.7), run_time=1.0)
        cap = caption(self, cap, "Shortlist 4x more, then double-check with the originals", GREEN_OK)
        self.wait(2.0)
        self.play(*[FadeOut(m) for m in self.mobjects], run_time=0.5)
