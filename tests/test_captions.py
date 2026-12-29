import re
from itertools import pairwise

import pytest

from explainer.captions import (
    GAP,
    MAX_LINE,
    MIN_SECONDS,
    Caption,
    TimedWord,
    build_captions,
    lint,
    split_lines,
    write_ass,
    write_srt,
    write_vtt,
)


def speak(text, start=0.0, rate=0.32):
    """Words at an even pace, with a breath after sentences."""
    words, at = [], start
    for token in text.split():
        words.append(TimedWord(token, at, at + rate * 0.85))
        at += rate + (0.35 if token[-1] in ".?!" else 0)
    return words


LONG = (
    "Zoom in, and each bit of water travels in a small loop, ending up almost exactly "
    "where it began. Its neighbour makes the same loop a moment later. And the next one, "
    "a moment after that."
)


def test_nothing_is_lost_or_reordered():
    captions = build_captions([speak(LONG)])
    assert " ".join(c.text for c in captions) == LONG


def test_captions_are_readable():
    captions = build_captions([speak(LONG)])
    assert lint(captions) == []
    assert all(len(c.lines) <= 2 and max(map(len, c.lines)) <= MAX_LINE for c in captions)


def test_captions_never_overlap_and_blink_between():
    captions = build_captions([speak(LONG), speak("Right away.", start=22.5)])
    for a, b in pairwise(captions):
        assert a.end <= b.start - GAP + 1e-9


def test_captions_do_not_straddle_beats():
    captions = build_captions([speak("One two."), speak("Three four.", start=0.9)])
    assert [c.text for c in captions] == ["One two.", "Three four."]


def test_text_after_a_dramatic_pause_is_not_given_away():
    words = [*speak("So what is it?"), *speak("Nothing at all.", start=4.0)]
    captions = build_captions([words])
    assert captions[0].text == "So what is it?"
    assert captions[1].start == pytest.approx(4.0)


def test_short_caption_is_held_long_enough_to_read():
    (caption,) = build_captions([[TimedWord("No.", 1.0, 1.2)]])
    assert caption.end - caption.start >= MIN_SECONDS - 0.05


def test_line_break_prefers_punctuation_over_balance():
    assert split_lines("Drop a pebble in a pond, and a ripple races outward.".split()) == (
        "Drop a pebble in a pond,",
        "and a ripple races outward.",
    )


def test_line_break_does_not_strand_an_article():
    top, _ = split_lines("we can finally see what happens to the water underneath".split())
    assert top.split()[-1] not in {"the", "to", "a"}


def test_unsplittable_text_is_reported_not_crashed():
    assert split_lines(["x" * 100]) is None
    assert lint([Caption(0, 1, ())])


def test_lint_flags_fast_captions():
    assert any("chars/s" in p for p in lint([Caption(0, 1, ("x" * 40,))]))


def test_file_formats(tmp_path):
    captions = [Caption(1.5, 3.25, ("Hello", "there")), Caption(3661.0, 3662.0, ("Bye",))]
    for writer, name in ((write_srt, "a.srt"), (write_vtt, "a.vtt"), (write_ass, "a.ass")):
        writer(captions, tmp_path / name)
    assert "1\n00:00:01,500 --> 00:00:03,250\nHello\nthere\n" in (tmp_path / "a.srt").read_text()
    vtt = (tmp_path / "a.vtt").read_text()
    assert vtt.startswith("WEBVTT\n\n") and "01:01:01.000 --> 01:01:02.000" in vtt
    ass = (tmp_path / "a.ass").read_text()
    assert re.search(r"Dialogue: 0,0:00:01\.50,0:00:03\.25,Default,Hello\\Nthere", ass)


def test_last_caption_does_not_outlive_the_video():
    (caption,) = build_captions([[TimedWord("The end.", 1.0, 1.9)]], total=2.1)
    assert caption.end == pytest.approx(2.1)


def test_line_break_avoids_a_tiny_first_line():
    top, _ = split_lines("And yet, something sweeps across the whole crowd.".split())
    assert len(top.split()) > 2
