import asyncio
import json
import subprocess
import uuid
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class SshMediaConfig:
    host: str
    user: str
    port: int
    key_path: str
    compose_dir: str
    media_work_dir: str


class SshMediaRunner:
    def __init__(self, *, config: SshMediaConfig | None, local_work_dir: Path) -> None:
        self._config = config
        self._local_work_dir = local_work_dir
        self._lock = asyncio.Lock()
        self._local_work_dir.mkdir(parents=True, exist_ok=True)

    @property
    def stub_mode(self) -> bool:
        return self._config is None or not self._config.host

    async def run_speech(self, *, text: str, output_path: Path) -> Path:
        async with self._lock:
            if self.stub_mode:
                return await self._write_stub_wav(output_path, text)
            remote_name = f"speech_{uuid.uuid4().hex}.wav"
            await self._remote_compose("speech", f"--text {self._shell_quote(text)} --output {remote_name}")
            await self._fetch_remote(remote_name, output_path)
            return output_path

    async def run_align(self, *, text: str, audio_path: Path, output_path: Path) -> Path:
        async with self._lock:
            if self.stub_mode:
                return await self._write_stub_alignment(output_path, text)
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
            if self.stub_mode:
                return await self._write_stub_mp4(output_path)
            remote_image = "portrait.png"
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
        header += (16).to_bytes(4, "little")  # PCM chunk size
        header += (1).to_bytes(2, "little")  # audio format PCM
        header += (1).to_bytes(2, "little")  # mono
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
            f"docker compose run --rm media {service} {args}"
        )
        await asyncio.to_thread(self._ssh, command)

    async def _upload_local(self, local_path: Path, remote_name: str) -> None:
        assert self._config is not None
        target = f"{self._config.media_work_dir}/{remote_name}"
        command = ["scp", "-P", str(self._config.port), "-i", self._config.key_path, str(local_path), f"{self._config.user}@{self._config.host}:{target}"]
        await asyncio.to_thread(subprocess.run, command, check=True, capture_output=True)

    async def _fetch_remote(self, remote_name: str, local_path: Path) -> None:
        assert self._config is not None
        source = f"{self._config.user}@{self._config.host}:{self._config.media_work_dir}/{remote_name}"
        local_path.parent.mkdir(parents=True, exist_ok=True)
        command = ["scp", "-P", str(self._config.port), "-i", self._config.key_path, source, str(local_path)]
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
        subprocess.run(command, check=True, capture_output=True)

    @staticmethod
    def _shell_quote(value: str) -> str:
        return "'" + value.replace("'", "'\"'\"'") + "'"
