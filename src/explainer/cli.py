"""`uv run explainer <command> <slug>`: see README.md for the workflow."""

from __future__ import annotations

import logging
import os
import re
import shutil
import sys
import warnings
from pathlib import Path

import click

from .project import ROOT, VIDEOS, Project

TEMPLATE = ROOT / "templates" / "video"


@click.group(context_settings={"help_option_names": ["-h", "--help"]})
@click.option("-v", "--verbose", is_flag=True, help="Show debug output.")
def main(verbose: bool) -> None:
    """Make narrated explainer videos."""
    level = "DEBUG" if verbose else os.environ.get("EXPLAINER_LOG_LEVEL", "INFO").upper()
    logging.basicConfig(level="WARNING", format="%(levelname).1s %(message)s", stream=sys.stderr)
    logging.getLogger("explainer").setLevel(level)
    warnings.filterwarnings("ignore", category=SyntaxWarning, module="pydub")


def _quality(final: bool):
    from .assemble import DRAFT, FINAL

    return FINAL if final else DRAFT


_final = click.option("--final", is_flag=True, help="Full quality instead of draft.")


@main.command()
@click.argument("slug")
@click.option("--title", required=True)
def new(slug: str, title: str) -> None:
    """Start a video from the template."""
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", slug):
        raise click.ClickException("the slug must be lower-case-with-dashes")
    target = VIDEOS / slug
    if target.exists():
        raise click.ClickException(f"{target} already exists; pick another slug (e.g. {slug}-v2)")
    shutil.copytree(TEMPLATE, target)
    for path in target.rglob("*"):
        if path.is_file():
            path.write_text(path.read_text().replace("{{title}}", title.replace('"', "'")))
    click.echo(f"created {target.relative_to(ROOT)}")


@main.command()
@click.argument("slug")
def voice(slug: str) -> None:
    """Synthesize the narration and print when each cue fires."""
    from .voice import narrate

    manifest = narrate(Project.open(slug))
    for beat_id, beat in manifest.items():
        cues = "  ".join(f"{name}@{at:.2f}" for name, at in beat["cues"].items())
        click.echo(f"{beat['scene']:<14} {beat_id:<16} {beat['duration']:5.2f}s  {cues}")
    click.echo(f"{sum(b['duration'] for b in manifest.values()):.1f}s of narration")


@main.command()
@click.argument("slug")
def listen(slug: str) -> None:
    """Transcribe the narration and compare it to the script."""
    from .review import listen as proof

    for finding in proof(Project.open(slug)) or ["every word was heard as written"]:
        click.echo(finding)


@main.command()
@click.argument("slug")
@click.argument("shot")
@click.option("--draft", is_flag=True, help="Quarter size, few samples.")
@click.option("--still", type=int, help="Render only this frame, to check the look.")
def blender(slug: str, shot: str, draft: bool, still: int | None) -> None:
    """Render a 3D shot from the video's blender/ folder."""
    from .blender import render_shot

    click.echo(render_shot(Project.open(slug), shot, draft, still))


@main.command()
@click.argument("slug")
@click.option("--scene", "scenes", multiple=True, help="Re-render only this scene (repeatable).")
@_final
def build(slug: str, scenes: tuple[str, ...], final: bool) -> None:
    """Voice, render and assemble. Draft by default."""
    from .assemble import assemble, render
    from .voice import narrate

    project, quality = Project.open(slug), _quality(final)
    narrate(project)
    render(project, quality, scenes)
    out = assemble(project, quality)
    for path in sorted(out.iterdir()):
        click.echo(f"{path.relative_to(ROOT)}  ({path.stat().st_size / 1e6:.1f} MB)")


@main.command()
@click.argument("slug")
@click.argument("scene")
def peek(slug: str, scene: str) -> None:
    """Draft-render one scene and make its contact sheet. The fast inner loop."""
    from .assemble import DRAFT, render
    from .review import peek as look
    from .voice import narrate

    project = Project.open(slug)
    narrate(project)
    render(project, DRAFT, (scene,))
    paths, problems = look(project, scene)
    for line in [*paths, *(f"! {problem}" for problem in problems)]:
        click.echo(line)


@main.command()
@click.argument("slug")
@_final
def review(slug: str, final: bool) -> None:
    """Make contact sheets of the last build, to look at."""
    from .review import sheets

    for path in sheets(Project.open(slug), _quality(final)):
        click.echo(path)


@main.command()
@click.argument("slug")
@_final
def check(slug: str, final: bool) -> None:
    """Measure the last build. Exits with 1 if something needs attention."""
    from .review import check as inspect

    problems, facts = inspect(Project.open(slug), _quality(final))
    for fact in facts:
        click.echo(f"  {fact}")
    for problem in problems:
        click.echo(f"! {problem}")
    if problems:
        sys.exit(1)
    click.echo("no problems found")


@main.command()
@click.argument("text")
@click.option("--voice", "voices", multiple=True, required=True, help="Repeatable.")
@click.option("--out", type=click.Path(path_type=Path), required=True)
def audition(text: str, voices: tuple[str, ...], out: Path) -> None:
    """Read a line in several voices, to choose one."""
    import soundfile as sf

    from .script import parse_beat
    from .voice import get_provider

    out.mkdir(parents=True, exist_ok=True)
    provider, words = get_provider(), parse_beat("audition", "Audition", text).words
    for name in voices:
        speech = provider.synthesize(words, name, 1.0)
        sf.write(out / f"{name}.wav", speech.audio, speech.sample_rate)
        click.echo(out / f"{name}.wav")


if __name__ == "__main__":
    main()
