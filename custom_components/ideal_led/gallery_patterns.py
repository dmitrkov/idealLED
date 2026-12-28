"""Own moving effects made on demand: any pattern in any palette.

An own effect key "pattern.palette", such as "spiral.ice", needs no storage.
Every pattern loops without a seam, fills the light from top to bottom, and
closes around a tree (column 20 meets column 1).
"""
from __future__ import annotations

import functools
import math
import random
from collections.abc import Callable

from .gallery import SIZE, OwnEffect
from .gallery_effects import Rgb, Shade, render

TAU = math.tau

# key: (name, colours)
PALETTES: dict[str, tuple[str, tuple[tuple[int, int, int], ...]]] = {
    "ice": ("Зимова ніч", ((10, 40, 200), (60, 150, 255), (200, 230, 255))),
    "aurora": ("Північне сяйво", ((0, 220, 80), (0, 170, 160), (110, 30, 220))),
    "xmas": ("Різдво", ((230, 0, 0), (0, 170, 20), (255, 170, 40))),
    "rainbow": ("Веселка", ((255, 0, 0), (255, 110, 0), (255, 210, 0), (0, 220, 0), (0, 200, 220), (0, 50, 255), (160, 0, 255))),
    "fire": ("Камін", ((255, 40, 0), (255, 110, 0), (255, 190, 40))),
    "party": ("Феєрверк", ((255, 190, 40), (255, 0, 120), (40, 90, 255))),
    "candy": ("Карамель", ((255, 0, 20), (255, 220, 210), (255, 60, 110))),
    "ukraine": ("Україна", ((0, 90, 255), (255, 200, 0))),
    "ocean": ("Океан", ((0, 60, 220), (0, 180, 200), (40, 255, 200))),
    "forest": ("Ліс", ((0, 130, 10), (90, 200, 0), (220, 220, 40))),
    "sunset": ("Захід сонця", ((255, 60, 0), (255, 0, 90), (120, 0, 200))),
    "neon": ("Неон", ((0, 220, 255), (255, 0, 200), (120, 0, 255))),
    "lavender": ("Лаванда", ((150, 60, 255), (230, 120, 255), (80, 60, 220))),
    "gold": ("Золото", ((255, 150, 10), (255, 210, 90), (255, 235, 180))),
    "ruby": ("Рубін", ((255, 0, 30), (150, 0, 40), (255, 80, 60))),
    "emerald": ("Смарагд", ((0, 200, 60), (0, 120, 90), (200, 220, 60))),
    "flamingo": ("Фламінго", ((255, 40, 150), (255, 140, 60), (255, 220, 80))),
    "sweets": ("Цукерки", ((255, 80, 160), (80, 220, 255), (255, 230, 80), (120, 255, 120))),
    "silver": ("Іній", ((170, 200, 255), (255, 255, 255), (90, 120, 200))),
}


class _Palette:
    def __init__(self, colours: tuple[tuple[int, int, int], ...]) -> None:
        self.colours: list[Rgb] = [tuple(v / 255 for v in colour) for colour in colours]

    def at(self, place: float, level: float = 1.0) -> Rgb:
        """The colour at a place on the ring of colours, 0..1."""
        place = (place % 1.0) * len(self.colours)
        index = int(place) % len(self.colours)
        part = place - int(place)
        a, b = self.colours[index], self.colours[(index + 1) % len(self.colours)]
        return tuple((p + (q - p) * part) * level for p, q in zip(a, b))

    def pick(self, index: int, level: float = 1.0) -> Rgb:
        return tuple(v * level for v in self.colours[index % len(self.colours)])


def _wave(turn: float) -> float:
    return 0.5 + 0.5 * math.sin(TAU * turn)


def _ring(a: float, b: float) -> float:
    d = abs(a - b) % SIZE
    return min(d, SIZE - d)


def _lighter(a: Rgb, b: Rgb) -> Rgb:
    return tuple(max(p, q) for p, q in zip(a, b))


def _spiral(pal: _Palette) -> Shade:
    def shade(t, x, y):
        turn = (x / SIZE + y / 10 - t) % 1.0 * 2
        near = min(turn % 1.0, 1 - turn % 1.0)
        band = int(turn + 0.5) % 2
        return _lighter(pal.pick(band, math.exp(-(near / 0.17) ** 2)), pal.pick(2, 0.16))
    return shade


def _rise(pal: _Palette) -> Shade:
    def shade(t, x, y):
        return pal.at(y / 22 + t + 0.04 * math.sin(TAU * x / SIZE), 0.55 + 0.45 * _wave(2 * (y / SIZE + t)))
    return shade


def _drops(pal: _Palette) -> Shade:
    rng = random.Random(8)
    drops = [(x, rng.random() * SIZE, rng.randrange(7)) for x in range(SIZE) for _ in range(2)]

    def shade(t, x, y):
        out = pal.pick(0, 0.10)
        for column, start, colour in drops:
            if column == x:
                behind = (start + SIZE * t - y) % SIZE
                if behind < 6:
                    out = _lighter(out, pal.pick(colour, (1 - behind / 6) ** 1.5))
        return out
    return shade


def _twinkle(pal: _Palette) -> Shade:
    rng = random.Random(12)
    lamps = {(x, y): (rng.random(), rng.randrange(7), rng.choice((1, 1, 2)))
             for x in range(SIZE) for y in range(SIZE) if rng.random() < 0.45}

    def shade(t, x, y):
        base = pal.pick(0, 0.12)
        if (x, y) not in lamps:
            return base
        phase, colour, turns = lamps[(x, y)]
        return _lighter(base, pal.pick(colour, _wave(turns * t + phase) ** 2))
    return shade


def _plasma(pal: _Palette) -> Shade:
    def shade(t, x, y):
        a = TAU * x / SIZE
        value = math.sin(a + TAU * t) + math.sin(TAU * y / 14 - TAU * t) + math.sin(2 * a - TAU * y / 25 + TAU * t)
        return pal.at(value / 5, 0.60 + 0.40 * math.sin(value * 2.2))
    return shade


def _rings(pal: _Palette) -> Shade:
    def shade(t, x, y):
        down = y / SIZE - t
        return pal.at(down, 0.10 + 0.90 * _wave(3 * down) ** 2)
    return shade


def _diamonds(pal: _Palette) -> Shade:
    def shade(t, x, y):
        d = abs(x % 10 - 4.5) + abs((y + SIZE * t) % 10 - 5)
        return pal.at(d / 10 + t, 0.15 + 0.85 * max(0.0, math.cos(d / 10 * TAU)))
    return shade


def _candy(pal: _Palette) -> Shade:
    count = len(pal.colours)

    def shade(t, x, y):
        place = (2 * x / SIZE + y / 12 - t) % 1.0 * count
        edge = min(place % 1.0, 1 - place % 1.0)
        return pal.pick(int(place), 0.45 + 0.55 * min(1.0, edge * 5))
    return shade


def _comets(pal: _Palette) -> Shade:
    def shade(t, x, y):
        out = pal.pick(2, 0.22)
        for comet in range(4):
            head = (t + comet / 4) % 1.0
            # Winding down the tree: how far behind the head this LED is on the thread
            for lap in range(-1, 3):
                along = (x / SIZE + lap) / 2
                behind = (head - along) % 1.0
                if behind < 0.35 and abs(y - along * SIZE) < 1.6:
                    out = _lighter(out, pal.pick(comet, (1 - behind / 0.35) ** 2 * (1 - abs(y - along * SIZE) / 2)))
        return out
    return shade


def _sparks(pal: _Palette) -> Shade:
    rng = random.Random(77)
    sparks = {(rng.randrange(SIZE), rng.randrange(SIZE)): rng.random() for _ in range(85)}

    def shade(t, x, y):
        base = pal.at(y / 40 + x / SIZE + t, 0.45)
        if (x, y) in sparks:
            age = (t - sparks[(x, y)]) % 1.0
            if age < 0.3:
                white = 1 - age / 0.3
                return tuple(b + (1 - b) * white for b in base)
        return base
    return shade


def _flames(pal: _Palette) -> Shade:
    def shade(t, x, y):
        a = TAU * x / SIZE
        up = (SIZE - y) / SIZE
        tongue = 0.78 + 0.14 * math.sin(2 * a + TAU * t) + 0.12 * math.sin(3 * a - TAU * 2 * t)
        flicker = 0.10 * math.sin(TAU * (3 * t + y / 6) + 4 * a)
        heat = max(0.0, min(1.0, (tongue - up) * 1.5 + flicker + 0.15))
        colours = pal.colours
        place = heat * (len(colours) - 1)
        index = min(int(place), len(colours) - 2)
        part = place - index
        level = 0.32 + 0.68 * min(1.0, heat * 2)
        return tuple((p + (q - p) * part) * level for p, q in zip(colours[index], colours[index + 1]))
    return shade


def _sky(pal: _Palette) -> Shade:
    def shade(t, x, y):
        a = TAU * x / SIZE
        fold = math.sin(a + TAU * t) + 0.6 * math.sin(3 * a - TAU * t)
        level = 0.38 + 0.62 * _wave(0.45 * fold + y / 34)
        return pal.at(y / 30 + 0.16 * fold, level)
    return shade


def _bursts(pal: _Palette) -> Shade:
    centres = [(3, 5, 0.0), (10, 11, 0.25), (16, 6, 0.5), (6, 15, 0.75)]

    def shade(t, x, y):
        out = pal.pick(2, 0.22)
        for index, (cx, cy, start) in enumerate(centres):
            age = (t - start) % 1.0
            if age < 0.7:
                life = age / 0.7
                radius = math.hypot(_ring(x, cx), y - cy)
                level = math.exp(-((radius - 8 * math.sqrt(life)) / 1.4) ** 2) * (1 - life)
                level = max(level, (1 - life * 4) * math.exp(-(radius / 1.5) ** 2) if life < 0.25 else 0.0)
                out = _lighter(out, pal.pick(index, min(1.0, 1.4 * level)))
        return out
    return shade


def _bars(pal: _Palette) -> Shade:
    rng = random.Random(3)
    bars = [(rng.random(), rng.random()) for _ in range(SIZE // 2)]

    def shade(t, x, y):
        a, b = bars[x // 2]
        height = SIZE * (0.35 + 0.35 * _wave(2 * t + a) + 0.30 * _wave(3 * t + b))
        up = SIZE - y
        return pal.at(up / 26 + x / SIZE, 1.0 if up <= height else 0.30)
    return shade


def _zigzag(pal: _Palette) -> Shade:
    def shade(t, x, y):
        tooth = abs(x % 10 - 5) * 0.8
        place = (y + tooth) / SIZE + t
        return pal.at(place, 0.20 + 0.80 * _wave(3 * place) ** 1.5)
    return shade


# -- scenes for a tree: waves around it, down and up it, rain on every line ----

WHITE: Rgb = (1.0, 1.0, 1.0)


def _swell(turn: float) -> float:
    """A wave with a wide crest and a dark but never black trough."""
    return 0.14 + 0.86 * _wave(turn) ** 1.6


def _around(pal: _Palette) -> Shade:
    return lambda t, x, y: pal.at(x / SIZE + t, _swell(2 * (x / SIZE - t)))


def _around_slant(pal: _Palette) -> Shade:
    def shade(t, x, y):
        place = x / SIZE + y / 26 - t
        return pal.at(place, _swell(2 * place))
    return shade


def _around_cross(pal: _Palette) -> Shade:
    def shade(t, x, y):
        one, two = _swell(2 * (x / SIZE + y / 30 - t)), _swell(2 * (x / SIZE - y / 30 + t))
        return _lighter(pal.at(t, one), pal.at(t + 0.5, two))
    return shade


def _down(pal: _Palette) -> Shade:
    return lambda t, x, y: pal.at(y / SIZE - t, _swell(2 * (y / SIZE - t)))


def _up(pal: _Palette) -> Shade:
    return lambda t, x, y: pal.at(y / SIZE + t, _swell(2 * (y / SIZE + t)))


def _tilt(x: int) -> float:
    """How far a tilted ring hangs down on this line."""
    return 0.17 * math.sin(TAU * x / SIZE)


def _down_slant(pal: _Palette) -> Shade:
    return lambda t, x, y: pal.at(y / SIZE - _tilt(x) - t, _swell(2 * (y / SIZE - _tilt(x) - t)))


def _up_slant(pal: _Palette) -> Shade:
    return lambda t, x, y: pal.at(y / SIZE + _tilt(x) + t, _swell(2 * (y / SIZE + _tilt(x) + t)))


def _meet(pal: _Palette) -> Shade:
    def shade(t, x, y):
        return _lighter(pal.at(t, _swell(y / SIZE - t)), pal.at(t + 0.5, _swell(y / SIZE + t)))
    return shade


def _colours(pal: _Palette) -> Shade:
    """The whole tree changes its colours at once, with a slight gradient."""
    def shade(t, x, y):
        a = TAU * x / SIZE
        return pal.at(t + y / 60 + 0.05 * math.sin(a + TAU * t), 0.80 + 0.20 * math.sin(a - TAU * 2 * t + y / 4))
    return shade


def _rain(coloured: bool) -> Callable[[_Palette], Shade]:
    def draw(pal: _Palette) -> Shade:
        rng = random.Random(41)
        # Every line has its own moment and pace, some lines two drops
        starts = [(place + 0.6 * rng.random()) / SIZE for place in range(SIZE)]
        rng.shuffle(starts)
        lines = [[(start, rng.uniform(0.60, 0.90), rng.randrange(7))] for start in starts]
        for line in rng.sample(range(SIZE), 8):
            start = lines[line][0][0]
            lines[line].append((start + 0.5, rng.uniform(0.60, 0.90), rng.randrange(7)))

        def shade(t, x, y):
            out = pal.pick(0, 0.13)
            for start, takes, colour in lines[x]:
                age = (t - start) % 1.0
                behind = age / takes * (SIZE + 7) - y
                if age < takes and 0 <= behind < 7:
                    level = (1 - behind / 7) ** 1.3
                    drop = pal.pick(colour) if coloured else WHITE
                    # The head is always bright, whichever row the frame meets it on
                    out = _lighter(out, tuple(v * min(1.0, level * 1.35) for v in drop))
            return out
        return shade
    return draw


def _meteors(
    count: int, *, slants: tuple[float, ...] = (0.5,), tail: float = 18, wide: float = 1.2,
    changing: bool = False, crumbling: bool = False, sky: bool = False,
) -> Callable[[_Palette], Shade]:
    """Meteors with white hot heads and coloured tails.

    slants: columns to the right per row, taken in turn.  changing: the tail runs
    through the palette.  crumbling: the tail breaks into sparks.  sky: over stars.
    """
    def draw(pal: _Palette) -> Shade:
        rng = random.Random(53)
        # Spread over the loop and around the tree, so neither a moment nor a side stays empty
        columns = [(place + 0.7 * rng.random()) * SIZE / count for place in range(count)]
        rng.shuffle(columns)
        # A few meteors still take colours from the whole palette, not just its first ones
        colours = max(1.0, len(pal.colours) / count)
        meteors = [((place + 0.6 * rng.random()) / count, rng.uniform(0.78, 0.96), column, slants[place % len(slants)],
                    round(place * colours)) for place, column in enumerate(columns)]
        lasting = [[rng.random() for _ in range(SIZE)] for _ in range(SIZE)]
        stars = {(rng.randrange(SIZE), rng.randrange(SIZE)): rng.random() for _ in range(45)}

        def shade(t, x, y):
            out = pal.at(t + x / SIZE, 0.16) if sky else pal.pick(0, 0.13)
            if sky and (x, y) in stars:
                out = _lighter(out, tuple(0.55 * _wave(t + stars[(x, y)]) ** 3 for _ in range(3)))
            for start, takes, column, slant, colour in meteors:
                age = (t - start) % 1.0
                behind = age / takes * (SIZE + tail) - y
                if age >= takes or not 0 <= behind < tail:
                    continue
                part = behind / tail
                # The tail narrows to a thread one column wide
                near = 1 - _ring(x, column + slant * y) / max(1.0, wide * (1 - part))
                if near <= 0:
                    continue
                near = min(1.0, 1.5 * near)
                if behind < 1:
                    # One row at least, whichever row the frame meets the head on
                    out = _lighter(out, tuple((0.25 * v + 0.75) * near for v in pal.pick(colour)))
                    continue
                if crumbling and lasting[y][x] < 0.25 + 0.6 * part:
                    continue
                level = (1 - part) ** 1.2 * near  # with OWN_GAMMA the eye sees an even fade
                count_of = len(pal.colours)
                out = _lighter(out, pal.at(colour / count_of + part * (count_of - 1) / count_of, level) if changing
                               else pal.pick(colour, level))
            return out
        return shade
    return draw


# -- vibrations: things that swing in place, beat and shake -------------------

def _vibes_strings(pal: _Palette) -> Shade:
    """Four strings from top to bottom, fixed at both ends, each with its own tone."""
    tones = ((1, 2, 0.05), (2, 3, 0.3), (1, 3, 0.55), (3, 4, 0.8))  # half waves, swings per loop, phase

    def shade(t, x, y):
        out = pal.pick(0, 0.13)
        for string, (halves, swings, phase) in enumerate(tones):
            shape = math.sin(math.pi * halves * y / (SIZE - 1))
            off = _ring(x, 2 + 5 * string + 2.3 * shape * math.sin(TAU * (swings * t + phase)))
            # A swinging part of a string looks wide and pale, as a real one does
            blur = 0.30 * math.exp(-(_ring(x, 2 + 5 * string) / (0.6 + 2 * abs(shape))) ** 2)
            out = _lighter(out, pal.pick(string, max(blur, math.exp(-(off / 0.75) ** 2))))
        return out
    return shade


def _vibes_sound(pal: _Palette) -> Shade:
    """The line of an oscilloscope and its mirror image."""
    def shade(t, x, y):
        a = TAU * x / SIZE
        loud = 0.80 + 0.20 * math.sin(TAU * 2 * t + 0.6)
        line = loud * (5.5 * math.sin(2 * a - TAU * t) + 3.5 * math.sin(3 * a + TAU * 2 * t))
        up = y - (SIZE - 1) / 2
        out = pal.at(y / SIZE + t, 0.16 + 0.14 * (abs(up) < abs(line)))
        out = _lighter(out, pal.pick(1, 0.6 * math.exp(-((up + line) / 1.2) ** 2)))
        return _lighter(out, pal.pick(0, math.exp(-((up - line) / 1.3) ** 2)))
    return shade


def _vibes_ripples(pal: _Palette) -> Shade:
    """Rings from two places, which add up here and cancel out there."""
    def shade(t, x, y):
        one, two = math.hypot(_ring(x, 4), y - 5), math.hypot(_ring(x, 14), y - 14)
        value = math.sin(TAU * (one / 6 - 2 * t)) + math.sin(TAU * (two / 6 - 2 * t))
        return pal.at((one + two) / 40 + t, 0.13 + 0.87 * max(0.0, value / 2) ** 1.2)
    return shade


def _vibes_bass(pal: _Palette) -> Shade:
    """Beats that spread from the middle up and down, every other one weaker."""
    beats = ((0.02, 1.0), (0.27, 0.6), (0.52, 1.0), (0.77, 0.6))

    def shade(t, x, y):
        far = abs(y - (SIZE - 1) / 2)
        out = pal.pick(0, 0.13)
        for beat, (start, strong) in enumerate(beats):
            age = (t - start) % 1.0 / 0.45
            if age < 1:
                front = 11 * age ** 0.7
                level = strong * (1 - age) ** 0.8 * (1.0 if far <= front else math.exp(-((far - front) / 1.2) ** 2))
                out = _lighter(out, pal.at(beat / 4 + far / 24, level))
        return out
    return shade


def _vibes_chladni(pal: _Palette) -> Shade:
    """Sand on a sounding plate: it lies where the plate stands still."""
    def shade(t, x, y):
        a, b = TAU * x / SIZE, math.pi * y / (SIZE - 1)
        one = math.cos(2 * a) * math.cos(3 * b) + 0.35 * math.cos(b)
        two = math.cos(3 * a) * math.cos(2 * b) - 0.35 * math.cos(4 * b)
        value = math.cos(TAU * t) * one + math.sin(TAU * t) * two
        return pal.at(y / 30 + t, 0.13 + 0.87 * math.exp(-(value / 0.28) ** 2))
    return shade


def _vibes_shake(pal: _Palette) -> Shade:
    """Rings that start to tremble, shake hard and calm down."""
    def shade(t, x, y):
        a = TAU * x / SIZE
        hard = math.sin(math.pi * t) ** 4
        place = (y + 2.6 * hard * math.sin(2 * a + TAU * 6 * t) + 0.5 * math.sin(a + TAU * t)) / 5
        middle = 2 * abs(place % 1.0 - 0.5)
        return pal.pick(math.floor(place), 0.13 + 0.87 * (1 - middle ** 2) ** 1.5)
    return shade


def _vibes_resonance(pal: _Palette) -> Shade:
    """Two close tones: together they swell and die away, and the swells travel down."""
    def shade(t, x, y):
        slant = math.sin(TAU * x / SIZE) / 12
        value = math.sin(TAU * (y / 4 - 3 * t + slant)) + math.sin(TAU * (y / 5 - 2 * t + slant))
        return pal.at(y / SIZE - t, 0.13 + 0.87 * (abs(value) / 2) ** 1.3)
    return shade


def _flashing(draw: Callable[[_Palette], Shade]) -> Callable[[_Palette], Shade]:
    """The scene with short white flashes at random places."""
    def with_flashes(pal: _Palette) -> Shade:
        under = draw(pal)
        rng = random.Random(29)
        places = rng.sample([(x, y) for x in range(SIZE) for y in range(SIZE)], 90)
        # Spread over the loop, so no frame goes without
        flashes = {place: (index + rng.random()) / len(places) for index, place in enumerate(places)}

        def shade(t, x, y):
            colour = under(t, x, y)
            if (x, y) in flashes:
                age = (t - flashes[(x, y)]) % 1.0
                # Two frames at full light and one going out: a fast show leaves out every third frame
                white = 1.0 if age < 0.10 else 0.35 if age < 0.15 else 0.0
                return tuple(v + (1 - v) * white for v in colour)
            return colour
        return shade
    return with_flashes


PATTERNS: dict[str, tuple[str, Callable[[_Palette], Shade]]] = {
    "spiral": ("Спіраль", _spiral),
    "rise": ("Хвиля вгору", _rise),
    "drops": ("Краплі", _drops),
    "twinkle": ("Вогники", _twinkle),
    "plasma": ("Плазма", _plasma),
    "rings": ("Кільця", _rings),
    "diamonds": ("Ромби", _diamonds),
    "candy": ("Смуги", _candy),
    "comets": ("Комети", _comets),
    "sparks": ("Іскри", _sparks),
    "flames": ("Полум'я", _flames),
    "sky": ("Сяйво", _sky),
    "bursts": ("Салют", _bursts),
    "bars": ("Еквалайзер", _bars),
    "zigzag": ("Зигзаг", _zigzag),
    "around": ("Хвилі по колу", _around),
    "around_slant": ("Хвилі по діагоналі", _around_slant),
    "around_cross": ("Перехресні хвилі", _around_cross),
    "down": ("Хвилі вниз", _down),
    "up": ("Хвилі вгору", _up),
    "down_slant": ("Хвилі вниз під кутом", _down_slant),
    "up_slant": ("Хвилі вгору під кутом", _up_slant),
    "meet": ("Зустрічні хвилі", _meet),
    "colours": ("Гра кольорів", _colours),
    "rain": ("Дощ", _rain(False)),
    "rain_colour": ("Кольоровий дощ", _rain(True)),
    "meteors": ("Метеоритний дощ", _meteors(7)),
    "meteors_cross": ("Зустрічні метеори", _meteors(8, slants=(0.5, -0.5))),
    "meteors_tail": ("Метеори з мінливим хвостом", _meteors(6, tail=22, wide=1.6, changing=True)),
    "meteors_storm": ("Метеоритна злива", _meteors(14, slants=(0.25,), tail=14)),
    "meteors_big": ("Вогняні кулі", _meteors(4, slants=(0.4, -0.3), tail=20, wide=2.8)),
    "meteors_crumble": ("Метеори, що розсипаються", _meteors(7, tail=20, crumbling=True)),
    "meteors_sky": ("Метеори в зоряному небі", _meteors(5, slants=(0.7,), sky=True)),
    "vibes_strings": ("Струни", _vibes_strings),
    "vibes_sound": ("Звукова хвиля", _vibes_sound),
    "vibes_ripples": ("Брижі", _vibes_ripples),
    "vibes_bass": ("Бас", _vibes_bass),
    "vibes_chladni": ("Фігури Хладні", _vibes_chladni),
    "vibes_shake": ("Тремтіння", _vibes_shake),
    "vibes_resonance": ("Резонанс", _vibes_resonance),
    "around_flash": ("Хвилі по колу зі спалахами", _flashing(_around)),
    "around_slant_flash": ("Діагональ зі спалахами", _flashing(_around_slant)),
    "down_flash": ("Хвилі вниз зі спалахами", _flashing(_down)),
    "up_flash": ("Хвилі вгору зі спалахами", _flashing(_up)),
    "down_slant_flash": ("Вниз під кутом зі спалахами", _flashing(_down_slant)),
    "up_slant_flash": ("Вгору під кутом зі спалахами", _flashing(_up_slant)),
    "colours_flash": ("Гра кольорів зі спалахами", _flashing(_colours)),
    "rain_flash": ("Дощ зі спалахами", _flashing(_rain(False))),
    "rain_colour_flash": ("Кольоровий дощ зі спалахами", _flashing(_rain(True))),
}


def split(key: str) -> tuple[str, str] | None:
    pattern, dot, palette = key.partition(".")
    return (pattern, palette) if dot and pattern in PATTERNS and palette in PALETTES else None


@functools.lru_cache(maxsize=60)
def make(key: str) -> OwnEffect:
    """Draw "pattern.palette".  Takes a moment: run it in the executor."""
    pattern, palette = split(key)
    name, draw = PATTERNS[pattern]
    label, colours = PALETTES[palette]
    # Meteors and vibrations go slower than the rest, so a fast setting leaves none of their frames out
    return OwnEffect(f"{name} · {label}", render(draw(_Palette(colours))), step=3 if pattern.startswith(("meteors", "vibes")) else 2)


class OwnEffects(dict):
    """The stored and drawn effects by key, and the patterns, which are made when asked for."""

    def __contains__(self, key: object) -> bool:
        return super().__contains__(key) or (isinstance(key, str) and split(key) is not None)

    def get(self, key, default=None):
        if super().__contains__(key):
            return self[key]
        return make(key) if key in self else default
