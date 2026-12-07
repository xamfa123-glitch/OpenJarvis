"""``jarvis shorts`` -- topic -> script -> render -> upload for YouTube Shorts."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional, Tuple

import click
from rich.console import Console


@click.group()
def shorts() -> None:
    """Make and post YouTube Shorts."""


@shorts.group("topics")
def topics() -> None:
    """Manage the topic queue."""


@topics.command("list")
def topics_list() -> None:
    """Show queued and used topics."""
    from openjarvis.shorts.pipeline import shorts_home
    from openjarvis.shorts.topics import TopicBank

    console = Console()
    bank = TopicBank(shorts_home() / "topics.json")
    console.print("[bold]Queued[/bold]")
    for i, t in enumerate(bank.queue(), 1):
        console.print(f"  {i:>2}. {t}")
    used = bank.used()
    if used:
        console.print("[bold]Used[/bold]")
        for t in used:
            console.print(f"   - {t}")


@topics.command("add")
@click.argument("topic", nargs=-1, required=True)
def topics_add(topic: Tuple[str, ...]) -> None:
    """Queue a topic, e.g. 'Medusa: she was punished for something done to her'."""
    from openjarvis.shorts.pipeline import shorts_home
    from openjarvis.shorts.topics import TopicBank

    TopicBank(shorts_home() / "topics.json").add(" ".join(topic))
    Console().print("[green]Queued.[/green]")


@shorts.command("run")
@click.option("--topic", default=None, help="Topic to use (default: next in queue).")
@click.option(
    "--until",
    type=click.Choice(["script", "media", "render", "upload"]),
    default="upload",
    show_default=True,
    help="Stop after this stage.",
)
@click.option(
    "--privacy",
    type=click.Choice(["private", "unlisted", "public"]),
    default="private",
    show_default=True,
)
@click.option("--media", default=None, help="module:function fetching footage.")
@click.option("--renderer", default=None, help="module:function for rendering.")
@click.option("--uploader", default=None, help="module:function for uploading.")
def shorts_run(
    topic: Optional[str],
    until: str,
    privacy: str,
    media: Optional[str],
    renderer: Optional[str],
    uploader: Optional[str],
) -> None:
    """Write a script for a topic, render it and upload it."""
    from openjarvis.shorts.pipeline import StageNotReady, run_pipeline

    console = Console()
    try:
        result = run_pipeline(
            topic=topic,
            until=until,
            privacy=privacy,
            media=media,
            renderer=renderer,
            uploader=uploader,
        )
    except StageNotReady as exc:
        console.print(f"[yellow]{exc}[/yellow]")
        raise SystemExit(2)
    except Exception as exc:
        console.print(f"[red]Error: {exc}[/red]")
        raise SystemExit(1)
    console.print_json(json.dumps(result.summary(), ensure_ascii=False))


@shorts.command("schedule")
@click.option(
    "--at",
    "times",
    multiple=True,
    required=True,
    help="Daily time HH:MM (repeat for several posts a day).",
)
@click.option("--tz", default="Europe/Vilnius", show_default=True)
@click.option(
    "--privacy",
    type=click.Choice(["private", "unlisted", "public"]),
    default="private",
    show_default=True,
)
def shorts_schedule(times: Tuple[str, ...], tz: str, privacy: str) -> None:
    """Create daily scheduler tasks that run the full pipeline."""
    from openjarvis.cli.scheduler_cmd import _get_scheduler, _get_store

    console = Console()
    store = _get_store()
    try:
        sched = _get_scheduler(store)
        for hhmm in times:
            try:
                hh, mm = (int(x) for x in hhmm.split(":"))
            except ValueError:
                raise click.BadParameter(f"{hhmm!r} is not HH:MM", param_hint="--at")
            task = sched.create_task(
                prompt=f"Post a YouTube Short ({hhmm} {tz})",
                schedule_type="cron",
                schedule_value=f"{mm} {hh} * * *",
                metadata={"action": "shorts_run", "privacy": privacy, "timezone": tz},
            )
            console.print(
                f"[green]Task {task.id}[/green] daily at {hhmm} {tz}, "
                f"next run {task.next_run}"
            )
        console.print("Start it with: jarvis scheduler start")
    finally:
        store.close()


@shorts.command("script")
@click.argument("script_json", type=click.Path(exists=True, path_type=Path))
def shorts_show(script_json: Path) -> None:
    """Print a saved script and check it against the channel rules."""
    from openjarvis.shorts.script import Script, validate

    console = Console()
    s = Script.load(script_json)
    console.print(f"[bold]{s.title}[/bold]  ({s.word_count} words)")
    for line in s.lines:
        console.print(f"  {line}")
    problems = validate(s)
    console.print(
        "[green]OK[/green]" if not problems else f"[yellow]{'; '.join(problems)}"
    )
