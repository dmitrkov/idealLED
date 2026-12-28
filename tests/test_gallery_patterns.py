"""Patterns in palettes, and the speed setting."""
from __future__ import annotations

import pytest

try:
    from custom_components.ideal_led import gallery, gallery_effects, gallery_patterns
except ImportError:
    from ideal_led import gallery, gallery_effects, gallery_patterns


@pytest.mark.parametrize("pattern", gallery_patterns.PATTERNS)
@pytest.mark.parametrize("palette", ["ice", "rainbow", "ukraine"])
def test_pattern_loops_and_fills_the_top(pattern, palette) -> None:
    effect = gallery_patterns.make(f"{pattern}.{palette}")
    frames = effect.frames
    assert len(frames) == gallery.MAX_FRAMES and {len(frame) for frame in frames} == {gallery.FRAME_BYTES}
    steps = [sum(abs(a - b) for a, b in zip(frames[i - 1], frames[i])) for i in range(len(frames))]
    assert min(steps) > 0
    # The seam, last frame to first, is a step like the others
    assert steps[0] <= 1.6 * max(steps[1:])
    # The top five rows are lit in every frame (a tree looked bald)
    assert min(sum(frame[:300]) / 300 for frame in frames) > 8


def test_keys() -> None:
    own = gallery_patterns.OwnEffects({"snow": "x"})
    assert "snow" in own and "spiral.ice" in own
    assert not {"spiral", "spiral.x", "x.ice", "spiral.ice.y", ""} & {k for k in ("spiral", "spiral.x", "x.ice", "spiral.ice.y", "") if k in own}
    assert own.get("snow") == "x" and own.get("x.ice") is None
    gallery.check_show(gallery.GalleryShow(("my:spiral.ice", "50"), 60), own)
    with pytest.raises(gallery.GalleryError):
        gallery.check_show(gallery.GalleryShow(("my:spiral.x",)), own)


@pytest.mark.parametrize(("speed", "frames", "step"), [(1, 20, 8), (25, 20, 4), (50, 20, 2), (75, 20, 1), (100, 10, 1)])
def test_speed(speed, frames, step) -> None:
    effect = gallery.paced(gallery.OwnEffect("x", (b"",) * 20, 2), speed)
    assert (len(effect.frames), effect.step) == (frames, step)


def test_speed_keeps_enough_frames_and_the_night() -> None:
    assert len(gallery.paced(gallery.OwnEffect("x", (b"",) * 8, 1), 100).frames) == gallery.MIN_FRAMES
    assert len(gallery.paced(gallery.OwnEffect("x", (b"",) * 2, 1), 100).frames) == 2
    night = gallery.OwnEffect("x", (b"",) * 20, 4, night=True)
    assert gallery.paced(night, 100) is night


def _levels(key):
    """Brightness by frame, row and column."""
    return [[[sum(frame[(y * 20 + x) * 3:(y * 20 + x) * 3 + 3]) for x in range(20)] for y in range(20)]
            for frame in gallery_patterns.make(key).frames]


def test_waves_around_and_along_the_tree_are_even() -> None:
    assert all(len(set(column)) == 1 for frame in _levels("around.gold") for column in zip(*frame))
    for key in ("down.gold", "up.gold", "meet.gold"):
        assert all(len(set(row)) == 1 for frame in _levels(key) for row in frame)
    for key in ("around_slant.gold", "down_slant.gold", "up_slant.gold"):
        frame = _levels(key)[0]
        assert any(len(set(row)) > 1 for row in frame) and any(len(set(column)) > 1 for column in zip(*frame))


@pytest.mark.parametrize(("key", "way"), [("down.gold", 1), ("up.gold", -1), ("down_slant.gold", 1), ("up_slant.gold", -1)])
def test_waves_go_their_way(key, way) -> None:
    def off(a, b, move):
        return sum(abs(a[y][x] - b[(y + move) % 20][x]) for y in range(3, 17) for x in range(20))
    frames = _levels(key)
    assert all(off(a, b, way) < off(a, b, -way) for a, b in zip(frames, frames[1:]))


@pytest.mark.parametrize("key", [key for key in gallery_patterns.PATTERNS if key.endswith("_flash")])
def test_flashes_are_short_white_and_scattered(key) -> None:
    plain = gallery_patterns.make(f"{key.removesuffix('_flash')}.ruby").frames
    frames = gallery_patterns.make(f"{key}.ruby").frames
    lit = [{i for i in range(400) if min(frame[i * 3:i * 3 + 3]) > 200} - {i for i in range(400) if min(old[i * 3:i * 3 + 3]) > 200}
           for frame, old in zip(frames, plain)]
    assert all(2 <= len(points) <= 30 for points in lit)
    assert max(sum(i in points for points in lit) for i in set().union(*lit)) <= 3
    # Also at a high speed, which leaves frames out
    fast = gallery.paced(gallery_patterns.make(f"{key}.ruby"), 90)
    assert len(set().union(*lit)) > 25 and len(fast.frames) == 13


def test_rain_runs_down_every_line_in_its_own_time() -> None:
    frames = _levels("rain.ice")
    heads = [[max(range(20), key=lambda y: frame[y][x]) for x in range(20)] for frame in frames]
    assert all(len(set(row)) >= 6 for row in heads)
    assert all(any(max(frame[y][x] for y in range(20)) > 500 for frame in frames) for x in range(20))
    # Without colours: the drops are white in every palette
    drops = {frame[i:i + 3] for frame in gallery_patterns.make("rain.ruby").frames for i in range(0, 1200, 3) if frame[i] > 240}
    assert drops and all(min(drop) > 200 for drop in drops)
    colours = {frame[i:i + 3] for frame in gallery_patterns.make("rain_colour.rainbow").frames for i in range(0, 1200, 3) if max(frame[i:i + 3]) > 210}
    assert len({max(range(3), key=lambda c: drop[c]) for drop in colours}) == 3


METEORS = [key for key in gallery_patterns.PATTERNS if key.startswith("meteors")]
VIBES = [key for key in gallery_patterns.PATTERNS if key.startswith("vibes")]


def _pixels(key, frame=None):
    """RGB by frame, or of one frame."""
    frames = gallery_patterns.make(key).frames
    return [[tuple(f[i:i + 3]) for i in range(0, 1200, 3)] for f in (frames if frame is None else [frames[frame]])]


def _shift(key, down, right):
    """How badly each frame, moved so far, fits the next one."""
    frames = _levels(key)
    return sum(abs(a[y][x] - b[y + down][(x + right) % 20])
               for a, b in zip(frames, frames[1:]) for y in range(2, 16) for x in range(20))


def test_there_are_seven_meteor_showers() -> None:
    assert len(METEORS) == 7


@pytest.mark.parametrize("key", METEORS)
def test_meteors_fall_and_have_white_hot_heads(key) -> None:
    assert _shift(f"{key}.ruby", 2, 0) < _shift(f"{key}.ruby", -2, 0)
    # Ruby has no colour near white, so these are heads.  Also at a high speed, which leaves frames out
    hot = [sum(min(pixel) > 140 for pixel in frame) for frame in _pixels(f"{key}.ruby")]
    assert sum(count > 0 for count in hot) >= 18 and max(hot) <= 40


@pytest.mark.parametrize("key", METEORS)
def test_meteors_are_coloured_in_every_palette(key) -> None:
    bright = [pixel for frame in _pixels(f"{key}.rainbow") for pixel in frame if max(pixel) > 110 and min(pixel) < 40]
    # Four fireballs show four of the seven colours, the others all of them
    assert len({max(range(3), key=lambda c: pixel[c]) for pixel in bright}) >= (2 if key == "meteors_big" else 3)
    for palette in gallery_patterns.PALETTES:
        assert any(max(pixel) - min(pixel) > 60 or palette == "silver" for pixel in _pixels(f"{key}.{palette}", 5)[0])


def test_a_meteor_has_a_long_tail_that_fades_evenly() -> None:
    shade = gallery_patterns._meteors(1, slants=(0.0,), tail=18)(gallery_patterns._Palette(((255, 0, 0),)))
    frames = gallery_effects.render(shade)
    # The column of the meteor, in the frame where its head is lowest
    lines = [[frame[(y * 20 + x) * 3] for y in range(20)] for frame in frames for x in range(20)
             if min(frame[(19 * 20 + x) * 3:(19 * 20 + x) * 3 + 3]) > 100 or min(frame[(18 * 20 + x) * 3:(18 * 20 + x) * 3 + 3]) > 100]
    line = max(lines, key=sum)
    head = max(range(20), key=lambda y: line[y])
    tail = line[:head][::-1]  # from the head up
    assert sum(level > 40 for level in tail) >= 13
    steps = [a - b for a, b in zip(tail, tail[1:])]
    assert min(steps) >= 0 and max(steps) <= 0.12 * 255


@pytest.mark.parametrize("key", METEORS + VIBES)
def test_meteors_and_vibrations_take_their_time(key) -> None:
    # At the usual speed 90 nothing is left out, and a loop takes 2 s instead of 1.3
    fast = gallery.paced(gallery_patterns.make(f"{key}.ruby"), 90)
    assert (len(fast.frames), fast.step) == (20, 1)


def test_meteors_slant_one_way_and_cross_both_ways() -> None:
    assert _shift("meteors.gold", 2, 1) < 0.9 * _shift("meteors.gold", 2, -1)
    one, other = _shift("meteors_cross.gold", 2, 1), _shift("meteors_cross.gold", 2, -1)
    assert 0.8 < one / other < 1.25


def test_meteor_showers_differ_in_strength() -> None:
    def lit(key):
        return sum(max(pixel) > 100 for frame in _pixels(f"{key}.gold") for pixel in frame)
    assert lit("meteors_storm") > 1.3 * lit("meteors")
    # A crumbling tail is the same tail with gaps
    assert 0.35 * lit("meteors") < lit("meteors_crumble") < 0.85 * lit("meteors")


def test_changing_tail_goes_through_the_palette() -> None:
    def mixed(key):
        """Colours between two of the palette, away from the heads."""
        plain = [tuple(v / 255 for v in colour) for colour in gallery_patterns.PALETTES["rainbow"][1]]
        found = 0
        for frame in _pixels(f"{key}.rainbow"):
            for pixel in frame:
                top = max(pixel)
                if top > 100 and min(pixel) < 30:
                    hue = [v / top for v in pixel]
                    found += min(max(abs(a - b / max(c)) for a, b in zip(hue, c)) for c in plain) > 0.12
        return found
    # Tails that cross mix a little too
    assert mixed("meteors_tail") > 2 * mixed("meteors")


def _lit_rows(key, column=0):
    """For every frame, the brightest row of a column."""
    return [max(range(20), key=lambda y: frame[y][column]) for frame in _levels(key)]


def test_there_are_seven_vibrations() -> None:
    assert len(VIBES) == 7


@pytest.mark.parametrize("key", VIBES)
def test_vibrations_are_coloured_and_moving_in_every_palette(key) -> None:
    for palette in gallery_patterns.PALETTES:
        frames = _pixels(f"{key}.{palette}")
        assert any(max(pixel) - min(pixel) > 60 or palette == "silver" for pixel in frames[5])
        # A vibration is seen when the light changes well at many places
        swing = [max(sum(frame[i]) for frame in frames) - min(sum(frame[i]) for frame in frames) for i in range(400)]
        assert sum(value > 100 for value in swing) > 120


def test_strings_swing_to_both_sides_between_fixed_ends() -> None:
    def places(row):
        """Where the first string is, frame by frame."""
        return {max(range(5), key=lambda x: frame[row][x]) for frame in _levels("vibes_strings.gold")}
    assert len(places(0)) == len(places(19)) == 1
    assert len(places(10)) >= 3


def test_sound_wave_goes_up_and_down_around_the_tree() -> None:
    rows = _lit_rows("vibes_sound.gold")
    assert min(rows) <= 5 and max(rows) >= 14


def test_bass_beats_from_the_middle() -> None:
    frames = _levels("vibes_bass.gold")
    assert all(frame[y] == frame[19 - y] for frame in frames for y in range(10))
    totals = [sum(map(sum, frame)) for frame in frames]
    # Not more than two beats a second at the usual speed
    peaks = sum(totals[i] > totals[i - 1] and totals[i] >= totals[(i + 1) % 20] for i in range(20))
    assert max(totals) > 1.5 * min(totals) and 2 <= peaks <= 4


def test_shaking_comes_and_goes() -> None:
    frames = _levels("vibes_shake.gold")
    moves = [sum(abs(a[y][x] - b[y][x]) for y in range(20) for x in range(20)) for a, b in zip(frames, frames[1:])]
    assert max(moves) > 3 * min(moves)


def test_resonance_has_loud_and_quiet_places_that_travel_down() -> None:
    loud = [[sum(sum(frame[(y + k) % 20]) for k in range(5)) for y in range(20)] for frame in _levels("vibes_resonance.gold")]
    assert all(max(rows) > 2 * min(rows) for rows in loud)
    tops = [max(range(20), key=lambda y: rows[y]) for rows in loud]
    assert sum((b - a) % 20 for a, b in zip(tops, tops[1:] + tops[:1])) == 20
