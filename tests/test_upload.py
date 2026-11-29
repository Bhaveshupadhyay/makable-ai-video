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

    def __init__(self, *, drops: int = 0, scope: bool = True, busy: int = 0, retry_after: str | None = None) -> None:
        self.drops, self.scope = drops, scope
        self.busy = busy  # how many "how much do you have?" questions are answered 503 first
        self.retry_after = retry_after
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
            if self.busy:
                self.busy -= 1
                return httpx.Response(503, headers={"Retry-After": self.retry_after} if self.retry_after else {})
            return httpx.Response(308, headers={"Range": f"bytes=0-{len(self.got) - 1}"} if self.got else {})
        self.puts += 1
        body = request.content
        if self.drops:
            self.drops -= 1
            self.got += body[: len(body) // 2]
            return httpx.Response(503, headers={"Retry-After": self.retry_after} if self.retry_after else {})
        self.got += body
        assert len(self.got) == self.size
        return httpx.Response(200, json={"id": "vid12345678", "status": self.asked["status"]})


def api(fake: FakeUpload, waits: list[float] | None = None) -> YouTube:
    youtube = YouTube("token", client=httpx.Client(transport=httpx.MockTransport(fake)))
    youtube.sleep = (waits if waits is not None else []).append
    return youtube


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


def test_a_busy_youtube_is_waited_for_and_asked_again(tmp_path: Path) -> None:
    video = tmp_path / "final.mp4"
    video.write_bytes(bytes(range(256)) * 8)
    waits: list[float] = []
    fake = FakeUpload(drops=1, busy=2, retry_after="7")
    api(fake, waits).upload(video, title="A title")
    assert fake.got == video.read_bytes()
    assert waits == [7.0, 7.0, 7.0]  # after the cut, and after each busy answer to "how much do you have?"


def test_without_retry_after_the_wait_doubles(tmp_path: Path) -> None:
    video = tmp_path / "final.mp4"
    video.write_bytes(b"x" * 100)
    waits: list[float] = []
    with pytest.raises(PlatformError, match="cut off"):
        api(FakeUpload(drops=99), waits).upload(video, title="A title")
    assert [int(wait) for wait in waits] == [1, 2, 4, 8, 16]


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
    almost_midnight = datetime(2026, 12, 1, 23, 50, tzinfo=UTC)  # tomorrow's 00:00 is only 10 minutes away
    assert publish_time("00:00", UTC, now=almost_midnight) == datetime(2026, 12, 3, 0, 0, tzinfo=UTC)
    with pytest.raises(ValueError, match="past"):
        publish_time("2026-11-30 20:00", KOLKATA, now=morning)
    with pytest.raises(ValueError, match="isn't a time"):
        publish_time("8pm", KOLKATA, now=morning)


def test_hashtags_become_tags_once_each() -> None:
    assert hashtags("Why? #ganesh #shanidev", "Source. #ganesh #bhakti") == ["ganesh", "shanidev", "bhakti"]
    assert hashtags("जय हो #भक्ति, #शिव#ganesh_ji #") == ["भक्ति", "शिव", "ganesh_ji"]  # vowel signs and viramas too


def test_a_time_is_counted_across_a_change_of_summer_time() -> None:
    new_york = ZoneInfo("America/New_York")
    # 2027-11-07 01:45 happens twice in New York: the first (05:45Z) is already 30 minutes past at 06:15Z
    with pytest.raises(ValueError, match="past"):
        publish_time("2027-11-07 01:45", new_york, now=datetime(2027, 11, 7, 6, 15, tzinfo=UTC))
    # A time of day that happens twice: its second time, still ahead, rather than tomorrow's
    when = publish_time("01:45", new_york, now=datetime(2027, 11, 7, 6, 15, tzinfo=UTC))
    assert when.astimezone(UTC) == datetime(2027, 11, 7, 6, 45, tzinfo=UTC)
    # The day before summer time starts, tomorrow's 20:00 is at the summer offset
    when = publish_time("2027-03-14 20:00", new_york, now=datetime(2027, 3, 13, 12, 0, tzinfo=UTC))
    assert when.astimezone(UTC) == datetime(2027, 3, 15, 0, 0, tzinfo=UTC)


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


def test_this_machines_zone_takes_its_offset_on_that_date(monkeypatch: pytest.MonkeyPatch) -> None:
    import time

    monkeypatch.setenv("TZ", "America/New_York")
    time.tzset()
    try:
        when = publish_time("2027-03-14 20:00", now=datetime(2027, 3, 13, 12, 0, tzinfo=UTC))
        assert when.astimezone(UTC) == datetime(2027, 3, 15, 0, 0, tzinfo=UTC)  # -04:00, not today's -05:00
    finally:
        monkeypatch.undo()
        time.tzset()
