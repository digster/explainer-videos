import pytest

from explainer.project import ROOT
from explainer.script import ScriptError, load_script, parse_beat, parse_script


def beat(text):
    return parse_beat("b", "S", text)


def test_scenes_beats_notes_and_multiline_narration():
    beats = parse_script(
        "# Title\nintro\n## One\n### a\n> look\nHello\nthere.\n### b\nBye.\n## Two\n### c\nEnd."
    )
    assert [(b.scene, b.id, b.text) for b in beats] == [
        ("One", "a", "Hello there."),
        ("One", "b", "Bye."),
        ("Two", "c", "End."),
    ]
    assert beats[0].notes == ["look"]


def test_cue_points_at_the_word_after_it():
    parsed = beat("one {x} two {y}three {end}")
    assert parsed.text == "one two three"
    assert parsed.cues == {"x": 1, "y": 2, "end": 3}


def test_pause_follows_the_word_before_it():
    parsed = beat("wait. {pause 0.5} {x} go")
    assert parsed.pauses == {0: 0.5}
    assert parsed.cues == {"x": 1}


def test_ipa_override_keeps_punctuation_in_the_caption():
    word = beat("“[Euler](/ˈɔɪlɚ/),” he said").words[0]
    assert (word.display, word.ipa) == ("“Euler,”", "ˈɔɪlɚ")


def test_caption_and_speech_can_differ():
    word = beat("so [E = mc²](E equals m c squared).").words[1]
    assert (word.display, word.spoken) == ("E = mc².", "E equals m c squared.")


def test_multiline_comments_are_ignored():
    assert parse_script("## S\n<!-- one\ntwo -->\n### a\nHi.")[0].text == "Hi."


@pytest.mark.parametrize(
    "text",
    ["", "{x} {x} a", "{pause 1} a", "a {Not Ok} b", "“{x}a”"],
    ids=["empty", "duplicate cue", "leading pause", "bad mark", "mark inside a word"],
)
def test_bad_beats_are_rejected(text):
    with pytest.raises(ScriptError):
        beat(text)


@pytest.mark.parametrize(
    "source",
    [
        "",
        "### a\nhi",
        "## S\nstray",
        "## S\n### a\nx\n### a\ny",
        "## not a name\n### a\nx",
        "## S\n### A b\nx",
    ],
    ids=["no beats", "no scene", "stray text", "duplicate beat", "bad scene", "bad beat id"],
)
def test_bad_scripts_are_rejected(source):
    with pytest.raises(ScriptError):
        parse_script(source)


@pytest.mark.parametrize(
    "path", sorted(ROOT.glob("videos/*/script.md")), ids=lambda p: p.parent.name
)
def test_every_video_script_parses(path):
    assert load_script(path)


def test_template_script_parses():
    assert load_script(ROOT / "templates" / "video" / "script.md")
