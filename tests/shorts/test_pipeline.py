"""Tests for the Shorts topic -> script -> render -> upload pipeline."""

from __future__ import annotations

import json
import sys
import types
from pathlib import Path

import pytest

from openjarvis.shorts.pipeline import StageNotReady, run_pipeline
from openjarvis.shorts.script import ScriptError, validate, write_script
from openjarvis.shorts.topics import SEED_TOPICS, TopicBank

GOOD = {
    "title": "Pinocchio's original ending was a hanging",
    "on_screen_title": "THE ORIGINAL PINOCCHIO",
    "lines": [
        "In the original Pinocchio, he kills the talking cricket.",
        "With a hammer. In chapter four.",
        "Carlo Collodi wrote it as a newspaper serial in 1881, and it was dark.",
        "Pinocchio lies, skips school, and gets tricked by a fox and a cat.",
        "They rob him, and hang him from an oak tree.",
        "And that was the ending. Collodi stopped there.",
        "But kids wrote in, begging for more. So the editor brought him back.",
        "The fairy, the whale, the real boy. All of it was a sequel.",
        "So which ending is better? The one he earned, or the one readers demanded?",
    ],
    "description": "The first Pinocchio ended very differently.",
    "tags": ["pinocchio", "collodi"],
}


GOOD["scenes"] = [
    {"narration": line, "video_prompt": "cinematic shot", "props": ["x"]}
    for line in GOOD.pop("lines")
]
LINES = [sc["narration"] for sc in GOOD["scenes"]]


def fake_ask(replies):
    it = iter(replies)
    prompts = []

    def ask(prompt: str) -> str:
        prompts.append(prompt)
        return next(it)

    ask.prompts = prompts
    return ask


def test_write_script_parses_fenced_json():
    ask = fake_ask(["Sure!\n```json\n" + json.dumps(GOOD) + "\n```"])
    s = write_script("Pinocchio", ask)
    assert s.title == GOOD["title"]
    assert len(s.lines) == 9
    assert validate(s) == []
    d = s.to_dict()
    assert d["hook"] == LINES[0]
    assert d["scenes"][2]["video_prompt"] == "cinematic shot"
    assert "props" not in d["scenes"][0]  # unknown keys dropped


def test_write_script_retries_with_feedback():
    short = {**GOOD, "scenes": GOOD["scenes"][:3]}
    ask = fake_ask(["not json", json.dumps(short), json.dumps(GOOD)])
    s = write_script("Pinocchio", ask)
    assert s.word_count > 70
    assert "rejected" in ask.prompts[1]
    assert "lines" in ask.prompts[2]


def test_write_script_gives_up():
    ask = fake_ask(["nope"] * 3)
    with pytest.raises(ScriptError):
        write_script("x", ask)


def test_topic_bank_rotates(tmp_path):
    bank = TopicBank(tmp_path / "topics.json")
    first = bank.peek()
    assert first == SEED_TOPICS[0]
    bank.mark_used(first)
    assert bank.peek() == SEED_TOPICS[1]
    assert bank.used() == [first]
    bank.add("New topic")
    assert bank.queue()[-1] == "New topic"


def test_run_until_script_writes_files_and_consumes_topic(tmp_path):
    ask = fake_ask([json.dumps(GOOD)])
    r = run_pipeline(until="script", home=tmp_path, ask=ask)
    assert r.stages_done == ["script"]
    assert json.loads((r.out_dir / "lines.json").read_text()) == LINES
    assert (r.out_dir / "run.json").exists()
    assert TopicBank(tmp_path / "topics.json").peek() == SEED_TOPICS[1]


def test_missing_renderer_is_stage_not_ready(tmp_path):
    ask = fake_ask([json.dumps(GOOD)])
    with pytest.raises(StageNotReady):
        run_pipeline(
            until="render",
            home=tmp_path,
            ask=ask,
            renderer="openjarvis_no_such_module:render_short",
        )
    # failed run must not consume the topic
    assert TopicBank(tmp_path / "topics.json").peek() == SEED_TOPICS[0]


def test_full_run_with_plugged_in_stages(tmp_path, monkeypatch):
    mod = types.ModuleType("fake_shorts_stages")
    calls = {}

    def render_short(script, out_path: Path):
        calls["render"] = [sc["narration"] for sc in script["scenes"]]
        calls["clips"] = [sc.get("clip") for sc in script["scenes"]]
        calls["music"] = script.get("music")
        out_path.write_bytes(b"mp4")
        return out_path

    def upload_short(video_path, title, description, tags, privacy="private"):
        calls["upload"] = (video_path.name, title, description, privacy)
        return "https://youtu.be/abc"

    def fetch_media(script, out_dir):
        for i, sc in enumerate(script["scenes"]):
            sc["clip"] = str(out_dir / f"clip{i}.mp4")
        script["music"] = "bed.mp3"
        return script

    mod.fetch_media = fetch_media
    mod.render_short = render_short
    mod.upload_short = upload_short
    monkeypatch.setitem(sys.modules, "fake_shorts_stages", mod)

    r = run_pipeline(
        topic="Pinocchio",
        home=tmp_path,
        ask=fake_ask([json.dumps(GOOD)]),
        media="fake_shorts_stages:fetch_media",
        renderer="fake_shorts_stages:render_short",
        uploader="fake_shorts_stages:upload_short",
    )
    assert r.stages_done == ["script", "media", "render", "upload"]
    assert all(calls["clips"]) and calls["music"] == "bed.mp3"
    assert r.upload_ref == "https://youtu.be/abc"
    assert calls["render"] == LINES
    assert calls["upload"][3] == "private"
    assert "#shorts" in calls["upload"][2]
    # explicit topic leaves the queue untouched
    assert TopicBank(tmp_path / "topics.json").peek() == SEED_TOPICS[0]


def test_scheduler_runs_shorts_task(tmp_path, monkeypatch):
    from openjarvis.scheduler.scheduler import ScheduledTask, TaskScheduler
    from openjarvis.scheduler.store import SchedulerStore

    seen = {}

    def fake_run(meta, system):
        seen["meta"] = meta
        return "{}"

    monkeypatch.setattr("openjarvis.shorts.pipeline.run_from_task_metadata", fake_run)
    store = SchedulerStore(str(tmp_path / "s.db"))
    sched = TaskScheduler(store)
    task = sched.create_task(
        "Post a Short",
        "interval",
        "3600",
        metadata={"action": "shorts_run", "privacy": "private"},
    )
    sched._execute_task(ScheduledTask.from_dict(task.to_dict()))
    assert seen["meta"]["privacy"] == "private"
    store.close()
