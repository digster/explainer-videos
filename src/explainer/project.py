"""Where a video's files live, and its settings."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VIDEOS = ROOT / "videos"
FONTS = ROOT / "assets" / "fonts"


@dataclass(frozen=True)
class Project:
    """One `videos/<slug>/` folder.

    Sources (research, script, scenes, blender, assets) are committed. `build/`
    holds everything that can be regenerated and `dist/` the finished video.
    """

    root: Path
    title: str = ""
    voice: str = "af_heart"
    # Kokoro's natural pace is about 190 words per minute, too brisk for new ideas.
    speed: float = 0.9
    music: str = "ambient"
    music_level: float = -21.0
    extra: dict = field(default_factory=dict)

    @classmethod
    def open(cls, slug: str | Path) -> Project:
        root = Path(slug) if isinstance(slug, Path) else VIDEOS / slug
        config = root / "video.toml"
        if not config.exists():
            known = ", ".join(sorted(p.parent.name for p in VIDEOS.glob("*/video.toml")))
            raise FileNotFoundError(f"no video at {root} (videos: {known or 'none yet'})")
        data = tomllib.loads(config.read_text(encoding="utf-8"))
        narration, audio = data.get("narration", {}), data.get("audio", {})
        return cls(
            root=root,
            title=data.get("title", root.name),
            voice=narration.get("voice", cls.voice),
            speed=float(narration.get("speed", cls.speed)),
            music=audio.get("music", cls.music),
            # LU relative to the voice, before ducking.
            music_level=float(audio.get("music_level", cls.music_level)),
            extra=data,
        )

    @property
    def slug(self) -> str:
        return self.root.name

    @property
    def script(self) -> Path:
        return self.root / "script.md"

    @property
    def scenes(self) -> Path:
        return self.root / "scenes.py"

    @property
    def build(self) -> Path:
        return self.root / "build"

    @property
    def dist(self) -> Path:
        return self.root / "dist"

    @property
    def narration(self) -> Path:
        """Timings of every beat, written by `voice` and read by the scenes."""
        return self.build / "voice" / "narration.json"
