"""Write a Short's script from a topic with an LLM.

The output matches what the existing renderer consumes: ``lines.json`` is a
JSON list of narration lines (one caption/scene beat each), as used by
``shorts-pipeline/pinocchio``. ``script.json`` holds the full record,
including per-line visual hints and upload metadata.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

# ``ask(prompt) -> str``: any text-in/text-out LLM call.
AskFn = Callable[[str], str]

# Kokoro at speed ~1.08 reads about 2.7 words/second, so 30-45 s of
# narration is roughly 80-125 words.
MIN_WORDS = 70
MAX_WORDS = 130
MIN_LINES = 6
MAX_LINES = 12

STYLE_GUIDE = """\
You write scripts for the YouTube Shorts channel "Cutout Shorts":
paper cut-out animation about famous myths and classic literature.

Rules:
- Line 1 is the twist: the most surprising true fact, stated plainly, \
in under 12 words. No intro, no "did you know", no greeting.
- Then explain it quickly with concrete details (names, dates, chapter).
- 7 to 10 short lines, 80 to 120 words total (30 to 45 seconds spoken).
- One idea per line; every line must be something you can draw as a \
simple cut-out scene.
- End with a question that invites a comment (for example a choice \
between two options).
- Only state facts you are confident are true of the original source. \
No invented quotes.
- Plain spoken English, no emojis, no hashtags in the lines.
"""

MOTIONS = ("pop", "slide", "drop", "swing", "rain", "cards")
BACKGROUNDS = ("warm", "dark", "blue", "red")

OUTPUT_SPEC = """\
Return ONLY a JSON object, no prose, with these keys:
{
  "title": "YouTube title, under 70 characters, curiosity-driven",
  "on_screen_title": "2 to 4 word banner shown at the top, uppercase",
  "scenes": [
    {
      "narration": "one spoken line",
      "props": ["1 to 3 emoji to draw as paper cut-outs, e.g. \U0001f528"],
      "stamp": "optional 1 to 2 word stamp like 1881 or CH. 4, or empty",
      "motion": "one of pop, slide, drop, swing, rain, cards",
      "bg": "one of warm, dark, blue, red (dark for grim beats)"
    }
  ],
  "description": "1 to 2 sentence YouTube description",
  "tags": ["5 to 10 lowercase tags"]
}
"""


def _clean_scene(raw: Any) -> Dict[str, Any]:
    if isinstance(raw, str):
        raw = {"narration": raw}
    scene: Dict[str, Any] = {"narration": str(raw.get("narration", "")).strip()}
    props = [str(p).strip() for p in raw.get("props") or [] if str(p).strip()]
    if props:
        scene["props"] = props[:3]
    stamp = str(raw.get("stamp") or "").strip()
    if stamp:
        scene["stamp"] = stamp
    if raw.get("motion") in MOTIONS:
        scene["motion"] = raw["motion"]
    if raw.get("bg") in BACKGROUNDS:
        scene["bg"] = raw["bg"]
    for key in ("image", "image_prompt"):
        if raw.get(key):
            scene[key] = str(raw[key])
    return scene


@dataclass
class Script:
    """A Short's script.

    ``to_dict()`` is the renderer input: ``title``, ``hook`` (the twist line,
    same as the first scene's narration) and ``scenes`` with optional
    ``props`` / ``stamp`` / ``motion`` / ``bg`` per scene.
    """

    topic: str
    title: str
    on_screen_title: str
    scenes: List[Dict[str, Any]]
    description: str = ""
    tags: List[str] = field(default_factory=list)

    @property
    def lines(self) -> List[str]:
        return [sc["narration"] for sc in self.scenes]

    @property
    def hook(self) -> str:
        return self.lines[0] if self.scenes else ""

    @property
    def word_count(self) -> int:
        return sum(len(line.split()) for line in self.lines)

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["hook"] = self.hook
        d["lines"] = self.lines
        return d

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Script":
        raw_scenes = d.get("scenes")
        if raw_scenes is None:
            raw_scenes = d["lines"]
        scenes = [_clean_scene(x) for x in raw_scenes]
        return cls(
            topic=d.get("topic", ""),
            title=str(d["title"]).strip(),
            on_screen_title=str(d.get("on_screen_title", "")).strip(),
            scenes=[sc for sc in scenes if sc["narration"]],
            description=str(d.get("description", "")).strip(),
            tags=[str(x).strip() for x in d.get("tags", []) if str(x).strip()],
        )

    def save(self, out_dir: Path) -> Path:
        """Write ``script.json`` and ``lines.json`` into *out_dir*."""
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "script.json").write_text(
            json.dumps(self.to_dict(), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        (out_dir / "lines.json").write_text(
            json.dumps(self.lines, indent=1, ensure_ascii=False), encoding="utf-8"
        )
        return out_dir / "script.json"

    @classmethod
    def load(cls, path: Path) -> "Script":
        return cls.from_dict(json.loads(path.read_text(encoding="utf-8")))


class ScriptError(ValueError):
    """The LLM output could not be turned into a usable script."""


def build_prompt(topic: str, feedback: Optional[str] = None) -> str:
    prompt = f"{STYLE_GUIDE}\nTopic: {topic}\n\n{OUTPUT_SPEC}"
    if feedback:
        prompt += f"\nYour previous answer was rejected: {feedback}\nFix it."
    return prompt


def _extract_json(text: str) -> Dict[str, Any]:
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)
    candidate = fenced.group(1) if fenced else None
    if candidate is None:
        start, end = text.find("{"), text.rfind("}")
        if start == -1 or end <= start:
            raise ScriptError("no JSON object in the reply")
        candidate = text[start : end + 1]
    try:
        data = json.loads(candidate)
    except json.JSONDecodeError as exc:
        raise ScriptError(f"invalid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ScriptError("reply JSON is not an object")
    return data


def validate(script: Script) -> List[str]:
    """Return a list of problems (empty when the script is usable)."""
    problems: List[str] = []
    if not script.title:
        problems.append("missing title")
    if len(script.title) > 100:
        problems.append("title longer than 100 characters (YouTube limit)")
    n = len(script.lines)
    if not MIN_LINES <= n <= MAX_LINES:
        problems.append(f"{n} lines, need {MIN_LINES}-{MAX_LINES}")
    wc = script.word_count
    if not MIN_WORDS <= wc <= MAX_WORDS:
        problems.append(f"{wc} words, need {MIN_WORDS}-{MAX_WORDS}")
    if script.lines and len(script.lines[0].split()) > 14:
        problems.append("first line (the twist) is longer than 14 words")
    if script.scenes and not any("props" in sc for sc in script.scenes):
        problems.append("no scene has props; add 1 to 3 emoji per scene")
    return problems


def parse_script(topic: str, text: str) -> Script:
    data = _extract_json(text)
    try:
        script = Script.from_dict({**data, "topic": topic})
    except (KeyError, TypeError, AttributeError) as exc:
        raise ScriptError(f"missing field: {exc}") from exc
    return script


def write_script(topic: str, ask: AskFn, *, attempts: int = 3) -> Script:
    """Ask the LLM for a script, re-asking with feedback until it validates."""
    feedback: Optional[str] = None
    last_error = "no attempts made"
    for _ in range(max(1, attempts)):
        reply = ask(build_prompt(topic, feedback))
        try:
            script = parse_script(topic, reply)
        except ScriptError as exc:
            feedback = last_error = str(exc)
            continue
        problems = validate(script)
        if not problems:
            return script
        feedback = last_error = "; ".join(problems)
    raise ScriptError(f"could not get a valid script for {topic!r}: {last_error}")


def default_ask() -> AskFn:
    """LLM call through the user's configured OpenJarvis engine."""
    from openjarvis.core.config import load_config
    from openjarvis.system import SystemBuilder

    system = SystemBuilder(load_config()).build()

    def ask(prompt: str) -> str:
        result = system.ask(prompt, context=False, temperature=0.8)
        if isinstance(result, dict):
            return str(result.get("content", ""))
        return str(result)

    return ask
