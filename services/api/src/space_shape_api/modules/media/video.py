"""Short-video handling with ffprobe and ffmpeg. Pure functions over files on disk.

Inputs are untrusted, so ffmpeg is restricted to the local file protocol (no network or playlist
tricks), runs without a shell, and every call has a timeout."""

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ALLOWED_FORMATS = {"mov", "mp4", "matroska", "webm"}
_BASE = ["-nostdin", "-hide_banner", "-loglevel", "error", "-protocol_whitelist", "file"]


class VideoRejected(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True, slots=True)
class Probe:
    duration: float
    width: int  # as displayed, after any rotation flag is applied
    height: int
    has_audio: bool


@dataclass(frozen=True, slots=True)
class Rendition:
    name: str
    path: Path
    width: int
    height: int


@dataclass(frozen=True, slots=True)
class VideoResult:
    duration: float
    width: int
    height: int
    renditions: list[Rendition]
    poster_jpeg: bytes


def _run(command: list[str], timeout: int) -> subprocess.CompletedProcess[bytes]:
    try:
        return subprocess.run(command, capture_output=True, timeout=timeout, check=False)  # noqa: S603
    except subprocess.TimeoutExpired:
        raise VideoRejected("video_processing_timeout") from None


def _rotation(stream: dict[str, Any]) -> int:
    for side in stream.get("side_data_list", []) or []:
        if "rotation" in side:
            return int(float(side["rotation"]))
    return int(float(stream.get("tags", {}).get("rotate", 0) or 0))


def probe(path: Path, timeout: int = 30) -> Probe:
    result = _run(
        [
            "ffprobe",
            "-v",
            "error",
            "-protocol_whitelist",
            "file",
            "-print_format",
            "json",
            "-show_format",
            "-show_streams",
            str(path),
        ],
        timeout,
    )
    if result.returncode != 0:
        raise VideoRejected("not_a_valid_video")
    try:
        info = json.loads(result.stdout)
        container = set(str(info["format"].get("format_name", "")).split(","))
        streams = info.get("streams", [])
        video = next(
            (
                s
                for s in streams
                if s.get("codec_type") == "video"
                and not s.get("disposition", {}).get("attached_pic")
            ),
            None,
        )
        if not container & ALLOWED_FORMATS:
            raise VideoRejected("unsupported_video_format")
        if video is None:
            raise VideoRejected("no_video_stream")
        width, height = int(video["width"]), int(video["height"])
        if abs(_rotation(video)) % 180 == 90:
            width, height = height, width
        duration = float(info["format"].get("duration") or video.get("duration") or 0)
    except (KeyError, ValueError, TypeError, json.JSONDecodeError):
        raise VideoRejected("not_a_valid_video") from None
    return Probe(duration, width, height, any(s.get("codec_type") == "audio" for s in streams))


def _even(value: int) -> int:
    return max(2, value - value % 2)


def transcode(
    source: Path, out_dir: Path, heights: list[int], info: Probe, timeout: int
) -> list[Rendition]:
    """H.264 + AAC MP4 with the index up front so playback starts before the download ends."""
    targets = sorted(h for h in set(heights) if h <= info.height) or [_even(info.height)]
    renditions: list[Rendition] = []
    for height in targets:
        out = out_dir / f"{height}p.mp4"
        command = [
            "ffmpeg", *_BASE, "-y", "-i", str(source),
            "-map", "0:v:0", "-map", "0:a:0?",
            "-vf", f"scale=-2:{height}",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k",
            "-movflags", "+faststart",
            "-map_metadata", "-1", "-map_chapters", "-1", "-sn", "-dn",
            str(out),
        ]  # fmt: skip
        if _run(command, timeout).returncode != 0 or not out.is_file():
            raise VideoRejected("video_not_decodable")
        made = probe(out)
        renditions.append(Rendition(f"{height}p", out, made.width, made.height))
    return renditions


def poster_frame(source: Path, out_dir: Path, at_seconds: float, timeout: int) -> bytes:
    out = out_dir / "poster.jpg"
    command = [
        "ffmpeg", *_BASE, "-y", "-ss", f"{at_seconds:.2f}", "-i", str(source),
        "-frames:v", "1", "-q:v", "3", str(out),
    ]  # fmt: skip
    if _run(command, timeout).returncode != 0 or not out.is_file():
        raise VideoRejected("video_not_decodable")
    return out.read_bytes()


def process_video(
    source: Path,
    work_dir: Path,
    *,
    max_seconds: int,
    max_dimension: int,
    heights: list[int],
    timeout: int,
) -> VideoResult:
    info = probe(source)
    if info.duration <= 0:
        raise VideoRejected("not_a_valid_video")
    if info.duration > max_seconds:
        raise VideoRejected("video_too_long")
    if max(info.width, info.height) > max_dimension:
        raise VideoRejected("resolution_too_high")
    renditions = transcode(source, work_dir, heights, info, timeout)
    poster = poster_frame(source, work_dir, min(1.0, info.duration / 2), timeout)
    return VideoResult(info.duration, info.width, info.height, renditions, poster)
