"""Uploading a video to YouTube: the resumable upload, going on after it's cut off, a time to publish, and the
command that keeps the video's id in the run."""

import json
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

httpx = pytest.importorskip("httpx")

from shorts.platforms import PlatformError, YouTube, hashtags, publish_time  # noqa: E402

SESSION = "https://www.googleapis.com/upload/youtube/v3/videos?upload_id=abc"
KOLKATA = ZoneInfo("Asia/Kolkata")


class FakeUpload:
    """YouTube's resumable upload: it takes the metadata, then the bytes, cut off `drops` times part way."""

    def __init__(self, *, drops: int = 0, scope: bool = True) -> None:
        self.drops, self.scope = drops, scope
        self.asked: dict = {}
        self.got = b""
        self.puts = 0

    def __call__(self, request: httpx.Request) -> httpx.Response:
        if request.method == "POST":
            if not self.scope:
                return httpx.Response(
                    403, json={"error": {"message": "Request had insufficient authentication scopes."}}
                )
            assert request.url.params["uploadType"] == "resumable"
            self.asked = json.loads(request.content)
            self.size = int(request.headers["X-Upload-Content-Length"])
            return httpx.Response(200, headers={"Location": SESSION})
        assert str(request.url) == SESSION
        if request.headers.get("Content-Range", "").startswith("bytes */"):  # how much do you have?
            return httpx.Response(308, headers={"Range": f"bytes=0-{len(self.got) - 1}"} if self.got else {})
        self.puts += 1
        body = request.content
        if self.drops:
            self.drops -= 1
            self.got += body[: len(body) // 2]
            return httpx.Response(503)
        self.got += body
        assert len(self.got) == self.size
        return httpx.Response(200, json={"id": "vid12345678", "status": self.asked["status"]})


def api(fake: FakeUpload) -> YouTube:
    return YouTube("token", client=httpx.Client(transport=httpx.MockTransport(fake)))


def test_an_upload_scheduled_to_publish_is_private_until_then(tmp_path: Path) -> None:
    video = tmp_path / "final.mp4"
    video.write_bytes(b"x" * 1000)
    fake = FakeUpload()
    at = datetime(2026, 12, 1, 20, 0, tzinfo=KOLKATA)
    found = api(fake).upload(
        video, title="Why? #ganesh", description="Source: a Purana", tags=["ganesh"], publish_at=at
    )
    assert found["id"] == "vid12345678" and fake.got == video.read_bytes()
    status = fake.asked["status"]
    assert status["privacyStatus"] == "private" and status["publishAt"] == "2026-12-01T14:30:00Z"
    assert status["selfDeclaredMadeForKids"] is False and status["containsSyntheticMedia"] is True
    assert fake.asked["snippet"]["tags"] == ["ganesh"] and fake.asked["snippet"]["categoryId"] == "22"


def test_an_upload_cut_off_goes_on_from_where_it_stopped(tmp_path: Path) -> None:
    video = tmp_path / "final.mp4"
    video.write_bytes(bytes(range(256)) * 8)
    fake = FakeUpload(drops=2)
    api(fake).upload(video, title="A title", privacy="public")
    assert fake.got == video.read_bytes() and fake.puts == 3
    assert fake.asked["status"]["privacyStatus"] == "public" and "publishAt" not in fake.asked["status"]


def test_a_sign_in_from_before_uploads_says_to_connect_again(tmp_path: Path) -> None:
    video = tmp_path / "final.mp4"
    video.write_bytes(b"x")
    with pytest.raises(PlatformError, match="connect youtube"):
        api(FakeUpload(scope=False)).upload(video, title="A title")


def test_youtube_refuses_titles_it_would_refuse(tmp_path: Path) -> None:
    video = tmp_path / "final.mp4"
    video.write_bytes(b"x")
    for title in ("", "x" * 101, "a <b> title"):
        with pytest.raises(ValueError, match="title"):
            api(FakeUpload()).upload(video, title=title)
    with pytest.raises(ValueError, match="time zone"):
        api(FakeUpload()).upload(video, title="A title", publish_at=datetime(2026, 12, 1, 20))


def test_a_time_of_day_is_the_next_one_far_enough_ahead() -> None:
    morning = datetime(2026, 12, 1, 0, 30, tzinfo=UTC)  # 06:00 in Kolkata
    assert publish_time("20:00", KOLKATA, now=morning) == datetime(2026, 12, 1, 20, 0, tzinfo=KOLKATA)
    late = datetime(2026, 12, 1, 14, 20, tzinfo=UTC)  # 19:50 in Kolkata: too close, so tomorrow's
    assert publish_time("20:00", KOLKATA, now=late) == datetime(2026, 12, 2, 20, 0, tzinfo=KOLKATA)
    assert publish_time("2026-12-05 20:00", KOLKATA, now=morning).day == 5
    with pytest.raises(ValueError, match="past"):
        publish_time("2026-11-30 20:00", KOLKATA, now=morning)
    with pytest.raises(ValueError, match="isn't a time"):
        publish_time("8pm", KOLKATA, now=morning)


def test_hashtags_become_tags_once_each() -> None:
    assert hashtags("Why? #ganesh #shanidev", "Source. #ganesh #bhakti") == ["ganesh", "shanidev", "bhakti"]


def test_the_command_keeps_the_video_id_and_wont_upload_twice(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from shorts.__main__ import POSTED, upload
    from shorts.run import Run

    run = Run(tmp_path / "run")
    run.make()
    (run.path("final.mp4")).write_bytes(b"video")
    (run.path("metadata.json")).write_text(json.dumps({"title": "Why? #ganesh", "description": "d"}))
    fake = FakeUpload()
    monkeypatch.setattr(YouTube, "connected", classmethod(lambda cls, **_: api(fake)))
    upload(run, "20:00", "Asia/Kolkata", "private", None, again=False)
    posted = json.loads((run.path(POSTED)).read_text())["youtube"]
    assert posted["id"] == "vid12345678" and posted["privacy"] == "private" and posted["publish_at"]
    assert fake.asked["snippet"]["tags"] == ["ganesh"]
    with pytest.raises(ValueError, match="already"):
        upload(run, "20:00", "Asia/Kolkata", "private", None, again=False)
