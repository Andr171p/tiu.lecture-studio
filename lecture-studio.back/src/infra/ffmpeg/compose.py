import logging
import shutil
import subprocess
import tempfile
from pathlib import Path

logger = logging.getLogger(__name__)


class FFmpegError(RuntimeError):
    """Raised when an ffmpeg invocation fails."""


def ffmpeg_available() -> bool:
    return shutil.which("ffmpeg") is not None


def compose_video_stub(*, output_path: Path, duration_ms: int) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(b"STUBMP4")
    _ = duration_ms


def _run_ffmpeg(command: list[str]) -> None:
    result = subprocess.run(command, check=False, capture_output=True, text=True)
    if result.returncode == 0:
        return
    stderr = (result.stderr or result.stdout or "").strip()
    tail = stderr[-2000:] if stderr else "no stderr"
    logger.error("ffmpeg failed (%s): %s", result.returncode, tail)
    msg = f"ffmpeg exited with {result.returncode}: {tail}"
    raise FFmpegError(msg)


def _escape_concat_path(path: Path) -> str:
    return str(path.resolve()).replace("\\", "/").replace("'", r"'\''")


def concat_audio_files(*, audio_paths: list[Path], output_path: Path) -> Path | None:
    existing = [path for path in audio_paths if path.is_file() and path.stat().st_size > 44]
    if not existing:
        return None
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if len(existing) == 1:
        output_path.write_bytes(existing[0].read_bytes())
        return output_path

    list_file = output_path.with_suffix(".concat.txt")
    list_file.write_text(
        "\n".join(f"file '{_escape_concat_path(path)}'" for path in existing),
        encoding="utf-8",
    )
    _run_ffmpeg(
        [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(list_file),
            "-c",
            "copy",
            str(output_path),
        ]
    )
    return output_path


def overlay_avatar(
    *,
    base_video: Path,
    avatar_video: Path,
    output_path: Path,
    width: int = 360,
    margin: int = 32,
) -> None:
    """Place avatar in the bottom-right corner over the slideshow."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    filter_complex = (
        f"[1:v]scale={width}:-2:force_original_aspect_ratio=decrease,"
        f"format=yuv420p[av];"
        f"[0:v][av]overlay=W-w-{margin}:H-h-{margin}:eof_action=pass"
    )
    _run_ffmpeg(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(base_video),
            "-i",
            str(avatar_video),
            "-filter_complex",
            filter_complex,
            "-map",
            "0:a?",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-shortest",
            "-movflags",
            "+faststart",
            str(output_path),
        ]
    )


def compose_slideshow_mp4(
    *,
    output_path: Path,
    image_paths: list[Path],
    durations_ms: list[int],
    audio_path: Path | None = None,
    avatar_path: Path | None = None,
) -> None:
    if not image_paths:
        msg = "No slide images to compose"
        raise ValueError(msg)

    if not ffmpeg_available():
        compose_video_stub(output_path=output_path, duration_ms=sum(durations_ms))
        return

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="ls-compose-") as tmp:
        tmp_dir = Path(tmp)
        segment_paths: list[Path] = []
        for index, (image, duration_ms) in enumerate(zip(image_paths, durations_ms, strict=True)):
            if not image.is_file() or image.stat().st_size < 32:
                msg = f"Slide image missing or empty: {image}"
                raise FFmpegError(msg)
            seconds = max(0.5, duration_ms / 1000.0)
            segment = tmp_dir / f"segment_{index:03d}.mp4"
            _run_ffmpeg(
                [
                    "ffmpeg",
                    "-y",
                    "-loop",
                    "1",
                    "-i",
                    str(image),
                    "-t",
                    f"{seconds:.3f}",
                    "-vf",
                    "scale=1280:720:force_original_aspect_ratio=decrease,"
                    "pad=1280:720:(ow-iw)/2:(oh-ih)/2:color=0xF8FAFC,format=yuv420p",
                    "-r",
                    "30",
                    "-c:v",
                    "libx264",
                    "-pix_fmt",
                    "yuv420p",
                    "-an",
                    str(segment),
                ]
            )
            segment_paths.append(segment)

        concat_list = tmp_dir / "segments.txt"
        concat_list.write_text(
            "\n".join(f"file '{_escape_concat_path(path)}'" for path in segment_paths),
            encoding="utf-8",
        )
        silent_video = tmp_dir / "silent.mp4"
        _run_ffmpeg(
            [
                "ffmpeg",
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(concat_list),
                "-c",
                "copy",
                str(silent_video),
            ]
        )

        slideshow = tmp_dir / "slideshow.mp4"
        if audio_path is not None and audio_path.is_file() and audio_path.stat().st_size > 44:
            _run_ffmpeg(
                [
                    "ffmpeg",
                    "-y",
                    "-i",
                    str(silent_video),
                    "-i",
                    str(audio_path),
                    "-c:v",
                    "copy",
                    "-c:a",
                    "aac",
                    "-shortest",
                    "-movflags",
                    "+faststart",
                    str(slideshow),
                ]
            )
        else:
            slideshow = silent_video

        if (
            avatar_path is not None
            and avatar_path.is_file()
            and avatar_path.stat().st_size > 1000
            and avatar_path.read_bytes()[:7] != b"STUBMP4"
        ):
            overlay_avatar(base_video=slideshow, avatar_video=avatar_path, output_path=output_path)
        elif slideshow != output_path:
            output_path.write_bytes(slideshow.read_bytes())

