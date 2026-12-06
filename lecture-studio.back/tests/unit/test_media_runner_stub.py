from pathlib import Path

import pytest

from infra.media_ssh.runner import SshMediaRunner


@pytest.mark.asyncio
async def test_media_runner_stub_mode_writes_outputs(tmp_path: Path) -> None:
    runner = SshMediaRunner(config=None, local_work_dir=tmp_path)
    assert runner.stub_mode
    wav = tmp_path / "speech.wav"
    await runner.run_speech(text="Привет мир", output_path=wav)
    assert wav.is_file()
    align = tmp_path / "words.json"
    await runner.run_align(text="Привет мир", audio_path=wav, output_path=align)
    assert align.is_file()
    mp4 = tmp_path / "avatar.mp4"
    await runner.run_avatar(image_path=wav, audio_path=wav, output_path=mp4)
    assert mp4.read_bytes() == b"STUBMP4"
