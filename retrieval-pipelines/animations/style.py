"""Shared look for every animation, matching the deck's dark theme."""
from manim import *

NAVY = "#090e1a"
VIOLET = "#8547ff"
LAVENDER = "#b9a3ff"
RED = "#dc244c"
PINK = "#ffc2cf"
INK = "#ece6ff"
GREEN_OK = "#4ade80"
DIM = "#4b4470"

FONT = "Segoe UI"

config.background_color = NAVY
config.pixel_width = 1280
config.pixel_height = 720
config.frame_rate = 30


def txt(s, size=26, color=INK, weight=NORMAL):
    return Text(s, font=FONT, font_size=size, color=color, weight=weight)


def caption(scene, old, s, color=INK):
    """Swap the bottom caption, so captions never stack."""
    new = txt(s, 28, color).to_edge(DOWN, buff=0.45)
    if old is None:
        scene.play(FadeIn(new, shift=UP * 0.2), run_time=0.6)
    else:
        scene.play(FadeOut(old, shift=UP * 0.2), FadeIn(new, shift=UP * 0.2), run_time=0.6)
    return new


def dot(color=VIOLET, r=0.11):
    return Dot(radius=r, color=color).set_stroke(INK, 1.2, opacity=0.6)
