import shutil
import subprocess
from pathlib import Path


def ffmpeg_available() -> bool:
    return shutil.which("ffmpeg") is not None


def compose_video_stub(*, output_path: Path, duration_ms: int) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(b"STUBMP4")
    _ = duration_ms


def compose_slideshow_mp4(
    *,
    output_path: Path,
    image_paths: list[Path],
    durations_ms: list[int],
    audio_path: Path | None = None,
) -> None:
    if not ffmpeg_available():
        total = sum(durations_ms)
        compose_video_stub(output_path=output_path, duration_ms=total)
        return
    output_path.parent.mkdir(parents=True, exist_ok=True)
    list_file = output_path.with_suffix(".txt")
    lines: list[str] = []
    for image, duration in zip(image_paths, durations_ms, strict=True):
        seconds = max(0.1, duration / 1000.0)
        escaped = str(image.resolve()).replace("'", "'\\''")
        lines.append(f"file '{escaped}'")
        lines.append(f"duration {seconds}")
    if image_paths:
        escaped_last = str(image_paths[-1].resolve()).replace("'", "'\\''")
        lines.append(f"file '{escaped_last}'")
    list_file.write_text("\n".join(lines), encoding="utf-8")
    command = [
        "ffmpeg",
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(list_file),
    ]
    if audio_path is not None and audio_path.is_file():
        command.extend(["-i", str(audio_path), "-c:v", "libx264", "-c:a", "aac", "-shortest"])
    else:
        command.extend(["-c:v", "libx264"])
    command.append(str(output_path))
    subprocess.run(command, check=True, capture_output=True)
