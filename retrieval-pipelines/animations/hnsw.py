"""HNSW explained as highways and local streets.

Render: ./render.sh hnsw.py HNSWSearch hnsw-search
"""
import numpy as np

from style import *

rng = np.random.default_rng(7)
N = 40
PTS = np.column_stack([rng.uniform(-4.2, 4.2, N), rng.uniform(-1.45, 1.45, N)])
QUERY = np.array([0.0, 0.0])  # replaced by pick_query() below

# Layer membership: everyone on layer 0, a few on layer 1, fewer on layer 2.
LAYERS = [list(range(N)), list(range(0, N, 3)), list(range(0, N, 9))]
LINKS = [3, 3, 2]
LAYER_Y = [-2.15, -0.05, 2.05]


def proj(p, layer):
    """Flatten a point on a tilted plane, so the layers look stacked in 3D."""
    u, v = p
    return np.array([u * 0.95 + v * 0.55 + 0.8, v * 0.42 + LAYER_Y[layer], 0])


def neighbors(layer):
    ids = LAYERS[layer]
    edges = set()
    for i in ids:
        others = sorted((j for j in ids if j != i), key=lambda j: np.linalg.norm(PTS[i] - PTS[j]))
        for j in others[: LINKS[layer]]:
            edges.add(tuple(sorted((i, j))))
    adj = {i: set() for i in ids}
    for a, b in edges:
        adj[a].add(b)
        adj[b].add(a)
    return edges, adj


def dist(i):
    return np.linalg.norm(PTS[i] - QUERY)


def greedy_path():
    """Greedy descent: per layer, hop to the neighbor closest to the query until stuck."""
    cur = max(LAYERS[2], key=dist)  # start far away, so the walk shows every layer
    path, checked = [], {cur}
    for layer in (2, 1, 0):
        _, adj = neighbors(layer)
        hops = [cur]
        while True:
            checked |= adj[cur]
            best = min(adj[cur], key=dist)
            if dist(best) >= dist(cur):
                break
            cur = best
            hops.append(cur)
        path.append((layer, hops))
    return path, checked


def pick_query():
    """Pick a query whose greedy walk hops on every layer and still finds the true nearest."""
    global QUERY
    best, best_key = None, None
    for x in np.linspace(-3.0, 3.0, 31):
        for y in np.linspace(-1.1, 1.1, 12):
            QUERY = np.array([x, y])
            path, _ = greedy_path()
            hops = [len(h) - 1 for _, h in path]
            if path[-1][1][-1] != min(range(N), key=dist):
                continue
            key = (min(hops), sum(hops))
            if best_key is None or key > best_key:
                best, best_key = QUERY, key
    if best is None:
        raise RuntimeError("no good query found")
    QUERY = best


pick_query()


class HNSWSearch(Scene):
    def construct(self):
        path, checked = greedy_path()
        true_nearest = min(range(N), key=dist)
        assert path[-1][1][-1] == true_nearest, "greedy search must land on the true nearest"

        title = txt("HNSW: highways first, then local streets", 34, LAVENDER).to_edge(UP, buff=0.3)
        self.play(FadeIn(title), run_time=0.6)

        planes, dots, roads = [], {}, {}
        for layer in range(3):
            corners = [proj(c, layer) for c in ([-4.6, -1.65], [4.6, -1.65], [4.6, 1.65], [-4.6, 1.65])]
            plane = Polygon(*corners, color=VIOLET, stroke_width=1.5, stroke_opacity=0.45)
            plane.set_fill(VIOLET, opacity=0.06)
            label = VGroup(
                txt(f"Layer {layer}", 22, LAVENDER, BOLD),
                txt(["all points", "some points", "few points"][layer], 18, LAVENDER),
            ).arrange(DOWN, buff=0.08)
            label.next_to(corners[0], LEFT, buff=0.2).shift(UP * 0.3)
            planes.append(VGroup(plane, label))
            edges, _ = neighbors(layer)
            roads[layer] = VGroup(*[
                Line(proj(PTS[a], layer), proj(PTS[b], layer), color=LAVENDER,
                     stroke_width=3 if layer else 1.6, stroke_opacity=0.5)
                for a, b in edges
            ])
            for i in LAYERS[layer]:
                dots[layer, i] = dot(VIOLET, 0.075 if layer == 0 else 0.095).move_to(proj(PTS[i], layer))

        def layer_dots(layer):
            return VGroup(*[dots[layer, i] for i in LAYERS[layer]])

        cap = caption(self, None, "Each point is linked to its nearest neighbors, like local streets")
        self.play(FadeIn(planes[0]), LaggedStart(*[GrowFromCenter(d) for d in layer_dots(0)], lag_ratio=0.03), run_time=1.4)
        self.play(Create(roads[0]), run_time=1.2)
        self.wait(0.6)

        cap = caption(self, cap, "Higher layers keep fewer points, joined by long highways")
        for layer in (1, 2):
            lifts = [TransformFromCopy(dots[layer - 1, i], dots[layer, i]) for i in LAYERS[layer]]
            self.play(FadeIn(planes[layer]), *lifts, run_time=1.0)
            self.play(Create(roads[layer]), run_time=0.7)
        self.wait(0.6)

        cap = caption(self, cap, "Search: start at the top and always hop closer to the question", PINK)
        marks = VGroup(*[
            Star(5, outer_radius=0.17, inner_radius=0.08, color=RED, fill_opacity=1).move_to(proj(QUERY, layer))
            for layer in range(3)
        ])
        self.play(LaggedStart(*[FadeIn(m, scale=1.6) for m in marks], lag_ratio=0.2), run_time=0.9)

        counter_label = txt("points compared:", 24, INK)
        counter = Integer(1, font_size=34, color=PINK)
        head = VGroup(counter_label, counter).arrange(RIGHT, buff=0.25)
        total = txt(f"out of {N} in total", 20, LAVENDER).next_to(head, DOWN, aligned_edge=LEFT, buff=0.1)
        meter = VGroup(head, total).to_corner(UL, buff=0.45).shift(DOWN * 0.55)
        legend = VGroup(
            Star(5, outer_radius=0.13, inner_radius=0.06, color=RED, fill_opacity=1),
            txt("= your question", 20, PINK),
        ).arrange(RIGHT, buff=0.15).to_corner(UR, buff=0.45).shift(DOWN * 0.55)
        self.play(FadeIn(meter), FadeIn(legend), run_time=0.5)

        walker = Dot(radius=0.13, color=RED).move_to(proj(PTS[path[0][1][0]], 2))
        self.play(FadeIn(walker, scale=2), Flash(walker, color=RED), run_time=0.6)
        seen = {path[0][1][0]}
        for step, (layer, hops) in enumerate(path):
            if step:
                drop = DashedLine(walker.get_center(), proj(PTS[hops[0]], layer), color=PINK, stroke_width=2.5)
                self.play(Create(drop), walker.animate.move_to(proj(PTS[hops[0]], layer)), run_time=0.7)
            _, adj = neighbors(layer)
            for a, b in zip(hops, hops[1:] + [None]):
                fresh = adj[a] - seen
                seen |= fresh
                if fresh:
                    self.play(
                        *[Indicate(dots[layer, j], color=PINK, scale_factor=1.6) for j in fresh],
                        counter.animate.set_value(len(seen)),
                        run_time=0.55,
                    )
                if b is not None:
                    trail = Line(proj(PTS[a], layer), proj(PTS[b], layer), color=RED, stroke_width=5)
                    self.play(Create(trail), walker.animate.move_to(proj(PTS[b], layer)), run_time=0.6)

        win = dots[0, true_nearest]
        self.play(FadeOut(walker), win.animate.set_color(GREEN_OK).scale(1.8), Flash(win, color=GREEN_OK), run_time=0.8)
        cap = caption(self, cap, f"Found the closest point after comparing only {len(seen)} of {N}", GREEN_OK)
        self.wait(2.5)
