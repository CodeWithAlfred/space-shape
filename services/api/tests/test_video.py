import shutil
import subprocess
from pathlib import Path

import pytest

from conftest import Person, listing_payload, make_image, make_video, place_id, upload_image
from space_shape_api.config import get_settings
from space_shape_api.modules.media import video
from space_shape_api.worker import run_once

pytestmark = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg is not installed")

OPTIONS = {"max_seconds": 90, "max_dimension": 4096, "heights": [720, 1080], "timeout": 120}


def _run(tmp_path: Path, data: bytes, **overrides):
    source = tmp_path / "source"
    source.write_bytes(data)
    return video.process_video(source, tmp_path, **(OPTIONS | overrides))


def test_small_sources_get_one_rendition_at_their_own_size(tmp_path):
    result = _run(tmp_path, make_video(2, (640, 360)))
    assert [r.name for r in result.renditions] == ["360p"]
    assert (result.width, result.height) == (640, 360)
    assert 1.5 < result.duration < 2.5
    assert video.probe(result.renditions[0].path).has_audio
    assert result.poster_jpeg[:3] == b"\xff\xd8\xff"


def test_renditions_never_enlarge_the_source(tmp_path):
    result = _run(tmp_path, make_video(1, (1280, 720)))
    assert [r.name for r in result.renditions] == ["720p"]
    both = _run(
        tmp_path / "..", make_video(1, (1920, 1080))
    )  # separate folder not needed, names differ
    assert [r.name for r in both.renditions] == ["720p", "1080p"]


def test_audio_is_optional(tmp_path):
    result = _run(tmp_path, make_video(1, (640, 360), audio=False))
    assert not video.probe(result.renditions[0].path).has_audio


def test_webm_is_accepted_and_converted_to_mp4(tmp_path):
    result = _run(tmp_path, make_video(1, (640, 360), suffix="webm"))
    assert result.renditions[0].path.suffix == ".mp4"


def test_camera_metadata_is_not_carried_over(tmp_path):
    secret = "+01.2345-036.8219/"
    source = make_video(1, metadata={"title": "Private note", "location": secret})
    assert b"Private note" in source  # the input really has it
    result = _run(tmp_path, source)
    output = result.renditions[0].path.read_bytes()
    assert b"Private note" not in output and secret.encode() not in output


@pytest.mark.parametrize(
    ("data", "reason"),
    [
        (b"not a video at all" * 50, "not_a_valid_video"),
        (make_image(1), "unsupported_video_format"),
    ],
)
def test_files_that_are_not_videos_are_rejected(tmp_path, data, reason):
    with pytest.raises(video.VideoRejected) as caught:
        _run(tmp_path, data)
    assert caught.value.reason == reason


def test_audio_only_files_are_rejected(tmp_path):
    wav = tmp_path / "tone.wav"
    subprocess.run(  # noqa: S603
        [
            "ffmpeg",
            "-nostdin",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "sine=duration=1",
            str(wav),
        ],  # noqa: S607
        check=True,
    )
    with pytest.raises(video.VideoRejected) as caught:
        _run(tmp_path, wav.read_bytes())
    assert caught.value.reason in ("unsupported_video_format", "no_video_stream")


def test_limits_on_length_and_size_apply(tmp_path):
    clip = make_video(2, (640, 360))
    with pytest.raises(video.VideoRejected) as long:
        _run(tmp_path, clip, max_seconds=1)
    assert long.value.reason == "video_too_long"
    with pytest.raises(video.VideoRejected) as big:
        _run(tmp_path, clip, max_dimension=300)
    assert big.value.reason == "resolution_too_high"


def test_rotation_flags_are_applied_to_the_output(tmp_path):
    flat = tmp_path / "flat.mp4"
    flat.write_bytes(make_video(1, (640, 360), audio=False))
    turned = tmp_path / "turned.mp4"
    subprocess.run(  # noqa: S603
        [
            "ffmpeg",
            "-nostdin",
            "-loglevel",
            "error",
            "-y",
            "-display_rotation:v:0",
            "90",
            "-i",
            str(flat),
            "-c",
            "copy",
            str(turned),
        ],  # noqa: S607
        check=True,
    )
    info = video.probe(turned)
    assert (info.width, info.height) == (360, 640)  # reported as people will see it
    work = tmp_path / "work"
    work.mkdir()
    result = _run(work, turned.read_bytes())
    assert (result.renditions[0].width, result.renditions[0].height) == (360, 640)


# ---------------------------------------------------------------- through the API


async def new_listing(client, who: Person) -> str:
    place = await place_id(client)
    response = await client.post(
        "/api/v1/listings", headers=who.headers, json=listing_payload(place)
    )
    return response.json()["id"]


async def upload_video(client, who: Person, listing_id: str, data: bytes, **kw):
    uploaded = await upload_image(
        client,
        who,
        listing_id,
        data,
        content_type="video/mp4",
        filename="tour.mp4",
        kind="video",
        **kw,
    )
    await run_once()
    listed = (await client.get(f"/api/v1/listings/{listing_id}/media", headers=who.headers)).json()
    return next(m for m in listed if m["id"] == uploaded["id"])


async def test_videos_are_transcoded_and_served_with_range_support(client, alice: Person):
    listing_id = await new_listing(client, alice)
    item = await upload_video(client, alice, listing_id, make_video(2, (640, 360)))
    assert item["kind"] == "video" and item["status"] == "ready"
    assert 1.5 < item["duration_seconds"] < 2.5 and (item["width"], item["height"]) == (640, 360)
    assert set(item["variants"]) == {"360p", "poster_thumb", "poster_medium", "poster_large"}
    assert item["variants"]["360p"]["content_type"] == "video/mp4"

    stream = await client.get(item["variants"]["360p"]["url"])
    assert stream.status_code == 200 and stream.headers["content-type"] == "video/mp4"
    part = await client.get(item["variants"]["360p"]["url"], headers={"Range": "bytes=0-99"})
    assert part.status_code == 206 and len(part.content) == 100
    poster = await client.get(item["variants"]["poster_medium"]["url"])
    assert poster.headers["content-type"] == "image/webp"

    detail = (await client.get(f"/api/v1/listings/{listing_id}", headers=alice.headers)).json()
    assert detail["cover_url"] is None  # a video poster is not a listing photo


async def test_videos_that_break_the_rules_are_rejected(client, alice: Person, monkeypatch):
    listing_id = await new_listing(client, alice)
    junk = await upload_video(client, alice, listing_id, b"this is definitely not a video" * 100)
    assert junk["status"] == "rejected" and junk["rejection_reason"] == "not_a_valid_video"

    monkeypatch.setattr(get_settings(), "video_max_seconds", 1)
    long = await upload_video(client, alice, listing_id, make_video(2, (640, 360)))
    assert long["status"] == "rejected" and long["rejection_reason"] == "video_too_long"
    assert long["variants"] == {}


async def test_the_same_video_cannot_be_added_twice_to_one_listing(client, alice: Person):
    listing_id = await new_listing(client, alice)
    clip = make_video(1, (640, 360))
    first = await upload_video(client, alice, listing_id, clip)
    second = await upload_video(client, alice, listing_id, clip)
    assert first["status"] == "ready"
    assert second["status"] == "rejected" and second["rejection_reason"] == "duplicate_in_listing"


async def test_video_uploads_are_checked_per_kind(client, alice: Person):
    listing_id = await new_listing(client, alice)
    url = f"/api/v1/listings/{listing_id}/media/uploads"

    def spec(**kw):
        return {
            "files": [
                {"filename": "a", "content_type": "video/mp4", "size_bytes": 1000, "kind": "video"}
                | kw
            ]
        }

    assert (await client.post(url, headers=alice.headers, json=spec())).status_code == 201
    as_photo = await client.post(url, headers=alice.headers, json=spec(kind="photo"))
    assert as_photo.json()["error"]["code"] == "unsupported_file_type"
    image_as_video = await client.post(
        url, headers=alice.headers, json=spec(content_type="image/jpeg")
    )
    assert image_as_video.json()["error"]["code"] == "unsupported_file_type"
    huge = await client.post(url, headers=alice.headers, json=spec(size_bytes=500 * 1024 * 1024))
    assert huge.json()["error"]["code"] == "file_too_large"
