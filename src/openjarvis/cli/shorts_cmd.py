"""``jarvis shorts`` — publish finished YouTube Shorts."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import click


@click.group()
def shorts() -> None:
    """Publish YouTube Shorts."""


@shorts.command("upload")
@click.argument("video")
@click.option("--title", required=True, help="Video title (max 100 characters).")
@click.option("--description", default="", help="Video description.")
@click.option(
    "--description-file",
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    help="Read the description from a file instead.",
)
@click.option(
    "--tag",
    "tags",
    multiple=True,
    help="A tag; repeat it or separate tags with commas.",
)
@click.option(
    "--privacy",
    type=click.Choice(["private", "unlisted", "public"]),
    default="private",
    show_default=True,
)
@click.option("--made-for-kids", is_flag=True, default=False)
@click.option(
    "--no-notify", is_flag=True, default=False, help="Don't notify subscribers."
)
@click.option("--language", default=None, help="Language code, such as en or lt.")
@click.option(
    "--no-shorts-hashtag",
    is_flag=True,
    default=False,
    help="Don't add #Shorts to the description.",
)
@click.option(
    "--webhook-url",
    envvar="ZAPIER_SHORTS_WEBHOOK_URL",
    default=None,
    help="Zapier Catch Hook URL (or set ZAPIER_SHORTS_WEBHOOK_URL).",
)
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="Host the video but don't send it; print the Zapier fields.",
)
def upload(
    video: str,
    title: str,
    description: str,
    description_file: Optional[Path],
    tags: tuple[str, ...],
    privacy: str,
    made_for_kids: bool,
    no_notify: bool,
    language: Optional[str],
    no_shorts_hashtag: bool,
    webhook_url: Optional[str],
    dry_run: bool,
) -> None:
    """Upload VIDEO (a local .mp4 or a public URL) as a YouTube Short.

    A local file is first committed to a media branch of a public GitHub repo
    (SHORTS_MEDIA_REPO, GITHUB_TOKEN) so Zapier can fetch it. The fields are
    then posted to a Zapier webhook whose Zap runs YouTube "Upload Video".
    Without a webhook URL the fields are printed as JSON instead.
    """
    from openjarvis.shorts.upload import ShortsUploadError, upload_short

    if description_file is not None:
        description = description_file.read_text(encoding="utf-8")

    is_url = video.startswith(("http://", "https://"))
    try:
        result = upload_short(
            Path(video),
            title,
            description,
            list(tags),
            privacy,
            video_url=video if is_url else None,
            webhook_url=webhook_url,
            send=not dry_run,
            made_for_kids=made_for_kids,
            notify_subscribers=not no_notify,
            language=language,
            add_shorts_hashtag=not no_shorts_hashtag,
        )
    except ShortsUploadError as exc:
        raise click.ClickException(str(exc)) from exc

    if result.sent:
        click.echo(f"Sent to Zapier as {privacy}: {title}")
        click.echo(f"Video file: {result.video_url}")
    else:
        if not dry_run:
            click.echo(
                "No Zapier webhook set; not uploaded. Fields for YouTube Upload Video:",
                err=True,
            )
        click.echo(json.dumps(result.params, indent=2, ensure_ascii=False))
