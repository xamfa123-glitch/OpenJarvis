"""Tests for the YouTube Shorts upload helpers."""

from __future__ import annotations

import base64
import json

import httpx
import pytest
from click.testing import CliRunner

from openjarvis.cli.shorts_cmd import shorts
from openjarvis.shorts import upload as up


def test_build_params_defaults_private_and_adds_hashtag():
    p = up.build_upload_params(
        video_url="https://x.test/v.mp4",
        title="  Pinocchio's dark ending ",
        description="The cricket dies.",
        tags=["#myth", "Pinocchio, myth", " literature "],
    )
    assert p["privacy_status"] == "private"
    assert p["title"] == "Pinocchio's dark ending"
    assert p["description"].endswith("#Shorts")
    assert p["tags"] == ["myth", "Pinocchio", "literature"]
    assert p["video"] == "https://x.test/v.mp4"
    assert p["made_for_kids"] is False


def test_build_params_empty_description_still_has_value():
    p = up.build_upload_params(
        video_url="https://x.test/v.mp4", title="T", add_shorts_hashtag=False
    )
    assert p["description"] == "T"


@pytest.mark.parametrize(
    "kwargs",
    [
        {"title": ""},
        {"title": "x" * 101},
        {"title": "a <b>"},
        {"privacy": "secret"},
        {"description": "d" * 5001},
        {"tags": ["t" * 501]},
        {"video_url": "/local/file.mp4"},
    ],
)
def test_build_params_rejects_bad_input(kwargs):
    base = {"video_url": "https://x.test/v.mp4", "title": "ok"}
    base.update(kwargs)
    with pytest.raises(up.ShortsUploadError):
        up.build_upload_params(**base)


def _github_transport(calls, repo_private=False, branch_exists=False):
    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        path = request.url.path
        if path.endswith("/branches/shorts-media"):
            return httpx.Response(200 if branch_exists else 404, json={})
        if path == "/repos/me/pub":
            return httpx.Response(
                200, json={"private": repo_private, "default_branch": "main"}
            )
        if path.endswith("/git/ref/heads/main"):
            return httpx.Response(200, json={"object": {"sha": "abc"}})
        if path.endswith("/git/refs"):
            return httpx.Response(201, json={})
        if "/contents/" in path and request.method == "PUT":
            return httpx.Response(201, json={})
        return httpx.Response(500)

    return httpx.MockTransport(handler)


def test_host_on_github_creates_branch_and_commits(tmp_path):
    video = tmp_path / "clip.mp4"
    video.write_bytes(b"fake-mp4")
    calls: list[httpx.Request] = []
    hosted = up.host_on_github(
        video,
        repo="me/pub",
        token="tkn",
        name_hint="Pinocchio Twist!",
        transport=_github_transport(calls),
    )
    assert hosted.url.startswith(
        "https://raw.githubusercontent.com/me/pub/shorts-media/shorts/"
    )
    assert hosted.url.endswith("-pinocchio-twist.mp4")
    put = [c for c in calls if c.method == "PUT"][0]
    body = json.loads(put.content)
    assert base64.b64decode(body["content"]) == b"fake-mp4"
    assert body["branch"] == "shorts-media"
    assert put.headers["Authorization"] == "Bearer tkn"
    created = [c for c in calls if c.url.path.endswith("/git/refs")][0]
    assert json.loads(created.content)["sha"] == "abc"


def test_host_on_github_refuses_private_repo(tmp_path):
    video = tmp_path / "clip.mp4"
    video.write_bytes(b"x")
    with pytest.raises(up.ShortsUploadError, match="private"):
        up.host_on_github(
            video,
            repo="me/pub",
            token="t",
            transport=_github_transport([], repo_private=True),
        )


def test_host_on_github_rejects_non_mp4(tmp_path):
    f = tmp_path / "clip.mov"
    f.write_bytes(b"x")
    with pytest.raises(up.ShortsUploadError, match="mp4"):
        up.host_on_github(f, repo="me/pub", token="t")


def test_send_to_zapier_posts_fields():
    seen = {}

    def handler(request):
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json={"status": "success", "id": "r1"})

    params = up.build_upload_params(
        video_url="https://x.test/v.mp4", title="T", tags=["a", "b"]
    )
    reply = up.send_to_zapier(
        "https://hooks.zapier.com/hooks/catch/1/abc/",
        params,
        transport=httpx.MockTransport(handler),
    )
    assert reply["status"] == "success"
    assert seen["body"]["tags_csv"] == "a,b"
    assert seen["body"]["privacy_status"] == "private"


def test_send_to_zapier_rejects_other_hosts():
    with pytest.raises(up.ShortsUploadError):
        up.send_to_zapier("https://evil.test/hook", {})


def test_upload_short_without_webhook_returns_params(monkeypatch):
    monkeypatch.delenv("ZAPIER_SHORTS_WEBHOOK_URL", raising=False)
    r = up.upload_short(
        None,
        "Title",
        "Desc",
        ["tag"],
        video_url="https://x.test/v.mp4",
    )
    assert r.sent is False
    assert r.params["video"] == "https://x.test/v.mp4"


def test_upload_short_needs_hosting_settings(monkeypatch, tmp_path):
    monkeypatch.delenv("SHORTS_MEDIA_REPO", raising=False)
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    v = tmp_path / "a.mp4"
    v.write_bytes(b"x")
    with pytest.raises(up.ShortsUploadError, match="SHORTS_MEDIA_REPO"):
        up.upload_short(v, "T", "", [])


def test_upload_short_validates_before_hosting(monkeypatch, tmp_path):
    called = []
    monkeypatch.setattr(up, "host_on_github", lambda *a, **k: called.append(1))
    v = tmp_path / "a.mp4"
    v.write_bytes(b"x")
    with pytest.raises(up.ShortsUploadError):
        up.upload_short(v, "x" * 200, "", [], github_repo="me/pub", github_token="t")
    assert called == []


def test_cli_dry_run_prints_fields(monkeypatch):
    monkeypatch.delenv("ZAPIER_SHORTS_WEBHOOK_URL", raising=False)
    res = CliRunner().invoke(
        shorts,
        [
            "upload",
            "https://x.test/v.mp4",
            "--title",
            "Hi",
            "--tag",
            "a,b",
            "--tag",
            "c",
            "--dry-run",
        ],
    )
    assert res.exit_code == 0, res.output
    data = json.loads(res.output)
    assert data["tags"] == ["a", "b", "c"]
    assert data["privacy_status"] == "private"


def test_cli_reports_errors():
    res = CliRunner().invoke(
        shorts, ["upload", "https://x.test/v.mp4", "--title", "", "--dry-run"]
    )
    assert res.exit_code != 0
    assert "title is required" in res.output.lower()
