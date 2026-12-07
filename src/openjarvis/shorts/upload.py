"""Upload a finished MP4 as a YouTube Short through Zapier.

YouTube access goes through Zapier's YouTube "Upload Video" action instead of
Google Cloud OAuth. Zapier fetches the video from a public URL, so a local MP4
is first committed to a media branch of a public GitHub repository and served
from ``raw.githubusercontent.com``.

The upload itself is a JSON POST to a Zapier "Catch Hook" webhook whose Zap
maps each field onto the YouTube Upload Video action. The payload keys match
that action's field keys, so the same dict can also be passed straight to the
action through the Zapier MCP server.
"""

from __future__ import annotations

import base64
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Optional
from urllib.parse import quote

import httpx

PRIVACY_CHOICES = ("private", "unlisted", "public")
TITLE_MAX = 100
DESCRIPTION_MAX = 5000
TAGS_MAX_CHARS = 500
# The GitHub contents API rejects files over 100 MB; base64 adds a third.
GITHUB_MAX_BYTES = 70 * 1024 * 1024
SHORTS_HASHTAG = "#Shorts"
GITHUB_API = "https://api.github.com"


class ShortsUploadError(RuntimeError):
    """Raised when a Short cannot be prepared, hosted or sent."""


@dataclass
class HostedVideo:
    url: str
    path: str
    branch: str


def _clean_tags(tags: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for raw in tags:
        for part in str(raw).split(","):
            tag = part.strip().lstrip("#").strip()
            if tag and tag.lower() not in seen:
                seen.add(tag.lower())
                out.append(tag)
    return out


def _tags_length(tags: list[str]) -> int:
    # YouTube counts tags containing spaces as if quoted, plus a separator.
    return sum(len(t) + (2 if " " in t else 0) for t in tags) + max(len(tags) - 1, 0)


def build_upload_params(
    *,
    video_url: str,
    title: str,
    description: str = "",
    tags: Iterable[str] = (),
    privacy: str = "private",
    made_for_kids: bool = False,
    notify_subscribers: bool = True,
    category_id: Optional[str] = None,
    language: Optional[str] = None,
    add_shorts_hashtag: bool = True,
) -> dict[str, Any]:
    """Return the field values for Zapier's YouTube Upload Video action."""
    title = title.strip()
    if not title:
        raise ShortsUploadError("A title is required.")
    if len(title) > TITLE_MAX:
        raise ShortsUploadError(
            f"Title is {len(title)} characters; YouTube allows {TITLE_MAX}."
        )
    if "<" in title or ">" in title:
        raise ShortsUploadError("YouTube does not allow '<' or '>' in titles.")

    privacy = privacy.lower()
    if privacy not in PRIVACY_CHOICES:
        raise ShortsUploadError(
            f"Privacy must be one of {', '.join(PRIVACY_CHOICES)}, not {privacy!r}."
        )

    description = description.strip()
    if add_shorts_hashtag and SHORTS_HASHTAG.lower() not in description.lower():
        description = f"{description}\n\n{SHORTS_HASHTAG}".strip()
    if not description:
        # Zapier marks description as required.
        description = title
    if len(description) > DESCRIPTION_MAX:
        raise ShortsUploadError(
            f"Description is {len(description)} characters; "
            f"YouTube allows {DESCRIPTION_MAX}."
        )

    clean_tags = _clean_tags(tags)
    if _tags_length(clean_tags) > TAGS_MAX_CHARS:
        raise ShortsUploadError(
            f"Tags add up to more than {TAGS_MAX_CHARS} characters."
        )

    if not re.match(r"^https?://", video_url):
        raise ShortsUploadError("The video must be a public http(s) URL.")

    params: dict[str, Any] = {
        "video": video_url,
        "title": title,
        "description": description,
        "tags": clean_tags,
        "privacy_status": privacy,
        "made_for_kids": made_for_kids,
        "notify_subscribers": notify_subscribers,
    }
    if category_id:
        params["category_id"] = str(category_id)
    if language:
        params["default_language"] = language
        params["default_audio_language"] = language
    return params


def _slug(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:60] or "short"


def _gh_headers(token: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def _ensure_branch(client: httpx.Client, repo: str, branch: str) -> None:
    r = client.get(f"/repos/{repo}/branches/{quote(branch, safe='')}")
    if r.status_code == 200:
        return
    if r.status_code != 404:
        raise ShortsUploadError(f"GitHub branch lookup failed ({r.status_code}).")
    info = client.get(f"/repos/{repo}")
    if info.status_code != 200:
        raise ShortsUploadError(f"Cannot read GitHub repo {repo} ({info.status_code}).")
    if info.json().get("private"):
        raise ShortsUploadError(
            f"{repo} is private, so Zapier could not fetch the video from it."
        )
    base = info.json()["default_branch"]
    ref = client.get(f"/repos/{repo}/git/ref/heads/{quote(base, safe='')}")
    if ref.status_code != 200:
        raise ShortsUploadError(f"Cannot read branch {base} ({ref.status_code}).")
    created = client.post(
        f"/repos/{repo}/git/refs",
        json={"ref": f"refs/heads/{branch}", "sha": ref.json()["object"]["sha"]},
    )
    if created.status_code not in (200, 201):
        raise ShortsUploadError(
            f"Cannot create branch {branch} ({created.status_code})."
        )


def host_on_github(
    video_path: Path,
    *,
    repo: str,
    token: str,
    branch: str = "shorts-media",
    folder: str = "shorts",
    name_hint: Optional[str] = None,
    api_base: str = GITHUB_API,
    transport: Optional[httpx.BaseTransport] = None,
) -> HostedVideo:
    """Commit ``video_path`` to ``branch`` of a public repo and return its raw URL."""
    video_path = Path(video_path)
    if not video_path.is_file():
        raise ShortsUploadError(f"No such file: {video_path}")
    if video_path.suffix.lower() != ".mp4":
        raise ShortsUploadError("Only .mp4 files can be uploaded as Shorts.")
    size = video_path.stat().st_size
    if size > GITHUB_MAX_BYTES:
        raise ShortsUploadError(
            f"{video_path.name} is {size // (1024 * 1024)} MB; "
            "the GitHub hosting step allows up to 70 MB."
        )

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    name = f"{stamp}-{_slug(name_hint or video_path.stem)}.mp4"
    path = f"{folder.strip('/')}/{name}" if folder.strip("/") else name

    with httpx.Client(
        base_url=api_base,
        headers=_gh_headers(token),
        timeout=120,
        transport=transport,
    ) as client:
        _ensure_branch(client, repo, branch)
        content = base64.b64encode(video_path.read_bytes()).decode("ascii")
        r = client.put(
            f"/repos/{repo}/contents/{quote(path)}",
            json={
                "message": f"Add Short video {name}",
                "content": content,
                "branch": branch,
            },
        )
        if r.status_code not in (200, 201):
            raise ShortsUploadError(
                f"GitHub upload failed ({r.status_code}): {r.text[:200]}"
            )

    url = (
        f"https://raw.githubusercontent.com/{repo}/"
        f"{quote(branch, safe='')}/{quote(path)}"
    )
    return HostedVideo(url=url, path=path, branch=branch)


def send_to_zapier(
    webhook_url: str,
    params: dict[str, Any],
    *,
    transport: Optional[httpx.BaseTransport] = None,
) -> dict[str, Any]:
    """POST the upload fields to a Zapier Catch Hook and return its reply."""
    if not webhook_url.startswith("https://hooks.zapier.com/"):
        raise ShortsUploadError(
            "The webhook URL should start with https://hooks.zapier.com/."
        )
    # Zapier splits lists in webhooks awkwardly, so also send a comma string.
    payload = dict(params)
    payload["tags_csv"] = ",".join(params.get("tags", []))
    with httpx.Client(timeout=60, transport=transport) as client:
        r = client.post(webhook_url, json=payload)
    if r.status_code >= 400:
        raise ShortsUploadError(f"Zapier rejected the request ({r.status_code}).")
    try:
        return r.json()
    except ValueError:
        return {"status": r.text}


@dataclass
class UploadResult:
    """What :func:`upload_short` did.

    ``sent`` is True when the fields went to the Zapier webhook. Zapier's Catch
    Hook answers before the YouTube upload runs, so no video id comes back; the
    Zap's run history (or YouTube Studio) shows the new video. When ``sent`` is
    False, ``params`` is ready to pass to Zapier's YouTube Upload Video action.
    """

    video_url: str
    params: dict[str, Any]
    sent: bool
    zapier_response: Optional[dict[str, Any]] = None


def upload_short(
    video_path: Path,
    title: str,
    description: str,
    tags: list[str],
    privacy: str = "private",
    *,
    video_url: Optional[str] = None,
    webhook_url: Optional[str] = None,
    github_repo: Optional[str] = None,
    github_token: Optional[str] = None,
    github_branch: Optional[str] = None,
    send: bool = True,
    **extra: Any,
) -> UploadResult:
    """Host ``video_path`` publicly and send it to YouTube through Zapier.

    Settings not passed in come from the environment:
    ``ZAPIER_SHORTS_WEBHOOK_URL``, ``SHORTS_MEDIA_REPO`` (``owner/name`` of a
    public repo), ``SHORTS_MEDIA_BRANCH`` (default ``shorts-media``) and
    ``GITHUB_TOKEN``. Without a webhook URL, or with ``send=False``, nothing is
    posted and the returned ``params`` are left for the caller to submit.
    """
    import os

    # Validate the text fields before pushing anything to GitHub.
    build_upload_params(
        video_url=video_url or "https://example.invalid/check.mp4",
        title=title,
        description=description,
        tags=tags,
        privacy=privacy,
        **extra,
    )

    if not video_url:
        repo = github_repo or os.environ.get("SHORTS_MEDIA_REPO")
        token = github_token or os.environ.get("GITHUB_TOKEN")
        if not repo or not token:
            raise ShortsUploadError(
                "To host a local MP4, set SHORTS_MEDIA_REPO (a public owner/repo) "
                "and GITHUB_TOKEN, or pass a public video URL instead."
            )
        hosted = host_on_github(
            Path(video_path),
            repo=repo,
            token=token,
            branch=github_branch
            or os.environ.get("SHORTS_MEDIA_BRANCH", "shorts-media"),
            name_hint=title,
        )
        video_url = hosted.url

    params = build_upload_params(
        video_url=video_url,
        title=title,
        description=description,
        tags=tags,
        privacy=privacy,
        **extra,
    )
    hook = webhook_url or os.environ.get("ZAPIER_SHORTS_WEBHOOK_URL")
    if not send or not hook:
        return UploadResult(video_url=video_url, params=params, sent=False)
    reply = send_to_zapier(hook, params)
    return UploadResult(
        video_url=video_url, params=params, sent=True, zapier_response=reply
    )
