"""Chain topic -> script -> render -> upload into one run.

Media, render and upload are pluggable so the pieces built separately can
be dropped in without changing this file. Each is a ``module:function`` path:

* media (optional): ``fetch_media(script: dict, out_dir: Path) -> dict``
  fills each scene's ``clip`` / ``image`` / ``audio`` paths (and optional
  script-level ``music``), e.g. from Artlist generations of ``video_prompt``.
  Not set by default; the renderer then falls back to Kokoro voice-over and
  a dark plate (dry runs only).
* render: ``render_short(script: dict, out_path: Path) -> Path``
  (``script`` is ``Script.to_dict()``; it must write an MP4 to ``out_path``)
* upload: ``upload_short(video_path: Path, title: str, description: str,
  tags: list[str], privacy: str = "private") -> str`` (returns URL or id)

Defaults are ``openjarvis.shorts.render:render_short`` and
``openjarvis.shorts.upload:upload_short``; override with the
``JARVIS_SHORTS_MEDIA`` / ``JARVIS_SHORTS_RENDERER`` / ``JARVIS_SHORTS_UPLOADER``
env vars or the ``--media`` / ``--renderer`` / ``--uploader`` CLI options.
"""

from __future__ import annotations

import importlib
import json
import os
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, Optional

from openjarvis.shorts.script import AskFn, Script, default_ask, write_script
from openjarvis.shorts.topics import TopicBank

STAGES = ("script", "media", "render", "upload")
DEFAULT_RENDERER = "openjarvis.shorts.render:render_short"
DEFAULT_UPLOADER = "openjarvis.shorts.upload:upload_short"


class StageNotReady(RuntimeError):
    """A render/upload implementation is not installed yet."""


def shorts_home() -> Path:
    from openjarvis.core.config import DEFAULT_CONFIG_DIR

    return Path(os.environ.get("JARVIS_SHORTS_HOME", DEFAULT_CONFIG_DIR / "shorts"))


def resolve(spec: str, stage: str) -> Callable[..., Any]:
    """Import ``module:function``; raise :class:`StageNotReady` if missing."""
    module_name, _, func_name = spec.partition(":")
    if not func_name:
        raise ValueError(f"{stage} spec must be 'module:function', got {spec!r}")
    try:
        module = importlib.import_module(module_name)
    except ModuleNotFoundError as exc:
        if exc.name and module_name.startswith(exc.name):
            raise StageNotReady(
                f"No {stage} step installed ({spec}). Run with "
                f"--until {'render' if stage == 'upload' else 'script'} or plug one in."
            ) from exc
        raise
    try:
        return getattr(module, func_name)
    except AttributeError as exc:
        raise StageNotReady(f"{module_name} has no {func_name}()") from exc


def _slug(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:40] or "short"


@dataclass
class RunResult:
    topic: str
    out_dir: Path
    script: Optional[Script] = None
    video_path: Optional[Path] = None
    upload_ref: Optional[str] = None
    stages_done: list = field(default_factory=list)

    def summary(self) -> Dict[str, Any]:
        return {
            "topic": self.topic,
            "out_dir": str(self.out_dir),
            "title": self.script.title if self.script else None,
            "video": str(self.video_path) if self.video_path else None,
            "upload": self.upload_ref,
            "stages_done": self.stages_done,
        }


def run_pipeline(
    *,
    topic: Optional[str] = None,
    until: str = "upload",
    privacy: str = "private",
    home: Optional[Path] = None,
    ask: Optional[AskFn] = None,
    renderer: Optional[str] = None,
    uploader: Optional[str] = None,
    media: Optional[str] = None,
) -> RunResult:
    """Run the pipeline up to and including stage *until*.

    With no *topic*, the next topic in the bank is used and, once the run
    reaches *until* successfully, marked as used so it is not repeated.
    """
    if until not in STAGES:
        raise ValueError(f"until must be one of {STAGES}")
    home = home or shorts_home()
    bank = TopicBank(home / "topics.json")
    from_bank = topic is None
    if from_bank:
        topic = bank.peek()
        if topic is None:
            raise RuntimeError(
                "Topic queue is empty; add some with 'jarvis shorts topics add'."
            )

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    out_dir = home / "runs" / f"{stamp}-{_slug(topic)}"
    result = RunResult(topic=topic, out_dir=out_dir)

    # 1. Script
    script = write_script(topic, ask or default_ask())
    script.save(out_dir)
    result.script = script
    result.stages_done.append("script")

    stage_index = STAGES.index(until)

    # 2. Media (optional): fetch footage / voice-over files per scene
    media_spec = media or os.environ.get("JARVIS_SHORTS_MEDIA")
    if stage_index >= 1 and media_spec:
        fetch = resolve(media_spec, "media")
        script = Script.from_dict({**fetch(script.to_dict(), out_dir), "topic": topic})
        script.save(out_dir)
        result.script = script
        result.stages_done.append("media")

    # 3. Render
    if stage_index >= 2:
        render = resolve(
            renderer or os.environ.get("JARVIS_SHORTS_RENDERER", DEFAULT_RENDERER),
            "render",
        )
        video = Path(render(script.to_dict(), out_dir / "short.mp4"))
        if not video.exists():
            raise RuntimeError(f"renderer returned {video}, which does not exist")
        result.video_path = video
        result.stages_done.append("render")

    # 4. Upload
    if until == "upload":
        upload = resolve(
            uploader or os.environ.get("JARVIS_SHORTS_UPLOADER", DEFAULT_UPLOADER),
            "upload",
        )
        description = script.description
        if "#shorts" not in description.lower():
            description = f"{description}\n\n#shorts".strip()
        result.upload_ref = str(
            upload(
                result.video_path,
                script.title,
                description,
                script.tags,
                privacy=privacy,
            )
        )
        result.stages_done.append("upload")

    (out_dir / "run.json").write_text(
        json.dumps(result.summary(), indent=2, ensure_ascii=False), encoding="utf-8"
    )
    if from_bank:
        bank.mark_used(topic)
    return result


def run_from_task_metadata(meta: Dict[str, Any], system: Any = None) -> str:
    """Scheduler entry point for tasks with ``metadata.action == 'shorts_run'``.

    Recognised keys: ``topic``, ``until``, ``privacy``, ``media``,
    ``renderer``, ``uploader``. Uses *system* for the LLM when the scheduler has one.
    """
    ask: Optional[AskFn] = None
    if system is not None:

        def ask(prompt: str) -> str:
            reply = system.ask(prompt, context=False, temperature=0.8)
            if isinstance(reply, dict):
                return str(reply.get("content", ""))
            return str(reply)

    result = run_pipeline(
        topic=meta.get("topic") or None,
        until=meta.get("until", "upload"),
        privacy=meta.get("privacy", "private"),
        ask=ask,
        renderer=meta.get("renderer"),
        uploader=meta.get("uploader"),
        media=meta.get("media"),
    )
    return json.dumps(result.summary(), ensure_ascii=False)
