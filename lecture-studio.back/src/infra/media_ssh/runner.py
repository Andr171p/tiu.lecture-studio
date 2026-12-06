import asyncio
import json
import logging
import os
import shutil
import subprocess
import uuid
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SshMediaConfig:
    host: str
    user: str
    port: int
    key_path: str
    compose_dir: str
    media_work_dir: str


@dataclass(frozen=True)
class LocalDockerMediaConfig:
    compose_dir: Path
    media_work_dir: Path


class SshMediaRunner:
    """Media runner: local docker compose, remote SSH, or silent stubs."""

    def __init__(
        self,
        *,
        config: SshMediaConfig | None = None,
        local_config: LocalDockerMediaConfig | None = None,
        local_work_dir: Path,
        voice: str = "eugene",
    ) -> None:
        self._config = config
        self._local = local_config
        self._local_work_dir = local_work_dir
        self._voice = voice if voice in {"aidar", "baya", "kseniya", "xenia", "eugene"} else "eugene"
        self._lock = asyncio.Lock()
        self._local_work_dir.mkdir(parents=True, exist_ok=True)
        if self._local is not None:
            self._local.media_work_dir.mkdir(parents=True, exist_ok=True)

    @property
    def stub_mode(self) -> bool:
        if self._local is not None and shutil.which("docker"):
            return False
        return self._config is None or not self._config.host

    @property
    def mode(self) -> str:
        if self._local is not None and shutil.which("docker"):
            return "local-docker"
        if self._config is not None and self._config.host:
            return "ssh"
        return "stub"

    async def run_speech(self, *, text: str, output_path: Path, voice: str | None = None) -> Path:
        speaker = voice or self._voice
        async with self._lock:
            if self.mode == "stub":
                logger.warning("media stub: writing silence WAV (configure local docker or SSH)")
                return await self._write_stub_wav(output_path, text)
            if self.mode == "local-docker":
                return await self._local_run_speech(text=text, output_path=output_path, voice=speaker)
            remote_name = f"speech_{uuid.uuid4().hex}.wav"
            await self._remote_compose(
                "speech",
                f"--text {self._shell_quote(text)} --voice {speaker} --output {remote_name}",
            )
            await self._fetch_remote(remote_name, output_path)
            return output_path

    async def run_align(self, *, text: str, audio_path: Path, output_path: Path) -> Path:
        async with self._lock:
            if self.mode == "stub":
                return await self._write_stub_alignment(output_path, text)
            if self.mode == "local-docker":
                return await self._local_run_align(text=text, audio_path=audio_path, output_path=output_path)
            remote_audio = f"audio_{uuid.uuid4().hex}.wav"
            remote_out = f"words_{uuid.uuid4().hex}.json"
            await self._upload_local(audio_path, remote_audio)
            await self._remote_compose(
                "align",
                f"--audio {remote_audio} --text {self._shell_quote(text)} --output {remote_out}",
            )
            await self._fetch_remote(remote_out, output_path)
            return output_path

    async def run_avatar(self, *, image_path: Path, audio_path: Path, output_path: Path) -> Path:
        async with self._lock:
            if self.mode == "stub":
                logger.warning("media stub: skipping real avatar")
                return await self._write_stub_mp4(output_path)
            if self.mode == "local-docker":
                return await self._local_run_avatar(
                    image_path=image_path,
                    audio_path=audio_path,
                    output_path=output_path,
                )
            remote_image = f"portrait_{uuid.uuid4().hex}.png"
            remote_audio = f"avatar_audio_{uuid.uuid4().hex}.wav"
            remote_out = f"avatar_{uuid.uuid4().hex}.mp4"
            await self._upload_local(image_path, remote_image)
            await self._upload_local(audio_path, remote_audio)
            await self._remote_compose(
                "avatar",
                f"--image {remote_image} --audio {remote_audio} --output {remote_out}",
            )
            await self._fetch_remote(remote_out, output_path)
            return output_path

    async def _local_run_speech(self, *, text: str, output_path: Path, voice: str) -> Path:
        assert self._local is not None
        name = f"speech_{uuid.uuid4().hex}.wav"
        work_file = self._local.media_work_dir / name
        await self._compose_local(
            "speech",
            ["--text", text, "--voice", voice, "--output", name],
        )
        if not work_file.is_file() or work_file.stat().st_size < 1000:
            msg = f"local speech produced empty file: {work_file}"
            raise RuntimeError(msg)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(work_file.read_bytes())
        return output_path

    async def _local_run_align(self, *, text: str, audio_path: Path, output_path: Path) -> Path:
        assert self._local is not None
        audio_name = f"audio_{uuid.uuid4().hex}.wav"
        out_name = f"words_{uuid.uuid4().hex}.json"
        (self._local.media_work_dir / audio_name).write_bytes(audio_path.read_bytes())
        await self._compose_local(
            "align",
            ["--audio", audio_name, "--text", text, "--output", out_name],
        )
        work_file = self._local.media_work_dir / out_name
        if not work_file.is_file():
            msg = f"local align produced no file: {work_file}"
            raise RuntimeError(msg)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(work_file.read_text(encoding="utf-8"), encoding="utf-8")
        return output_path

    async def _local_run_avatar(self, *, image_path: Path, audio_path: Path, output_path: Path) -> Path:
        assert self._local is not None
        image_name = f"portrait_{uuid.uuid4().hex}{image_path.suffix or '.png'}"
        audio_name = f"avatar_audio_{uuid.uuid4().hex}.wav"
        out_name = f"avatar_{uuid.uuid4().hex}.mp4"
        (self._local.media_work_dir / image_name).write_bytes(image_path.read_bytes())
        (self._local.media_work_dir / audio_name).write_bytes(audio_path.read_bytes())
        await self._compose_local(
            "avatar",
            ["--image", image_name, "--audio", audio_name, "--output", out_name],
        )
        work_file = self._local.media_work_dir / out_name
        if not work_file.is_file() or work_file.stat().st_size < 1000:
            msg = f"local avatar produced empty file: {work_file}"
            raise RuntimeError(msg)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(work_file.read_bytes())
        return output_path

    async def _compose_local(self, service: str, args: list[str]) -> None:
        assert self._local is not None
        compose_file = self._local.compose_dir / "docker-compose.yml"
        # Host-side bind for the media service; must not reuse the API container path.
        host_media_work = str(self._local.compose_dir / ".data" / "media")
        command = [
            "docker",
            "compose",
            "--project-directory",
            str(self._local.compose_dir),
            "-f",
            str(compose_file),
            "--profile",
            "jobs",
            "run",
            "--rm",
            "-T",
            "media",
            service,
            *args,
        ]
        env = {
            key: value
            for key, value in os.environ.items()
            if key not in {"MEDIA_WORK_DIR", "LS_MEDIA_WORK_DIR", "APP_LS_MEDIA_WORK_DIR"}
        }
        env["MEDIA_WORK_DIR"] = host_media_work
        logger.info("local media: %s (MEDIA_WORK_DIR=%s)", " ".join(command), host_media_work)
        await asyncio.to_thread(self._run_checked, command, cwd=self._local.compose_dir, env=env)

    async def _write_stub_wav(self, output_path: Path, text: str) -> Path:
        """Write a minimal valid mono PCM WAV (silence sized by text length)."""
        output_path.parent.mkdir(parents=True, exist_ok=True)
        sample_rate = 16_000
        duration_sec = max(1.0, min(12.0, 0.08 * max(1, len(text.split()))))
        num_samples = int(sample_rate * duration_sec)
        data = b"\x00\x00" * num_samples
        byte_rate = sample_rate * 2
        block_align = 2
        bits_per_sample = 16
        data_size = len(data)
        header = b"RIFF" + (36 + data_size).to_bytes(4, "little") + b"WAVEfmt "
        header += (16).to_bytes(4, "little")
        header += (1).to_bytes(2, "little")
        header += (1).to_bytes(2, "little")
        header += sample_rate.to_bytes(4, "little")
        header += byte_rate.to_bytes(4, "little")
        header += block_align.to_bytes(2, "little")
        header += bits_per_sample.to_bytes(2, "little")
        header += b"data" + data_size.to_bytes(4, "little")
        output_path.write_bytes(header + data)
        return output_path

    async def _write_stub_alignment(self, output_path: Path, text: str) -> Path:
        words = text.split()
        payload = {
            "words": [
                {"word": word, "start": index * 0.3, "end": (index + 1) * 0.3}
                for index, word in enumerate(words)
            ]
        }
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        return output_path

    async def _write_stub_mp4(self, output_path: Path) -> Path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(b"STUBMP4")
        return output_path

    async def _remote_compose(self, service: str, args: str) -> None:
        assert self._config is not None
        command = (
            f"cd {self._config.compose_dir} && "
            f"docker compose --profile jobs run --rm media {service} {args}"
        )
        await asyncio.to_thread(self._ssh, command)

    async def _upload_local(self, local_path: Path, remote_name: str) -> None:
        assert self._config is not None
        target = f"{self._config.media_work_dir}/{remote_name}"
        command = [
            "scp",
            "-P",
            str(self._config.port),
            "-i",
            self._config.key_path,
            str(local_path),
            f"{self._config.user}@{self._config.host}:{target}",
        ]
        await asyncio.to_thread(subprocess.run, command, check=True, capture_output=True)

    async def _fetch_remote(self, remote_name: str, local_path: Path) -> None:
        assert self._config is not None
        source = f"{self._config.user}@{self._config.host}:{self._config.media_work_dir}/{remote_name}"
        local_path.parent.mkdir(parents=True, exist_ok=True)
        command = [
            "scp",
            "-P",
            str(self._config.port),
            "-i",
            self._config.key_path,
            source,
            str(local_path),
        ]
        await asyncio.to_thread(subprocess.run, command, check=True, capture_output=True)

    def _ssh(self, remote_command: str) -> None:
        assert self._config is not None
        command = [
            "ssh",
            "-p",
            str(self._config.port),
            "-i",
            self._config.key_path,
            f"{self._config.user}@{self._config.host}",
            remote_command,
        ]
        self._run_checked(command)

    @staticmethod
    def _run_checked(
        command: list[str],
        *,
        cwd: Path | None = None,
        env: dict[str, str] | None = None,
    ) -> None:
        result = subprocess.run(command, check=False, capture_output=True, text=True, cwd=cwd, env=env)
        if result.returncode == 0:
            return
        detail = (result.stderr or result.stdout or "").strip()[-2000:]
        msg = f"command failed ({result.returncode}): {' '.join(command)}\n{detail}"
        raise RuntimeError(msg)

    @staticmethod
    def _shell_quote(value: str) -> str:
        return "'" + value.replace("'", "'\"'\"'") + "'"
