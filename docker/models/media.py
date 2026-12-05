import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

WEIGHTS = Path("/weights")
FLASHHEAD = Path("/opt/flashhead")


def synthesize(args):
    import soundfile
    import torch

    torch.set_num_threads(int(os.environ["MODEL_THREADS"]))
    model = torch.package.PackageImporter(str(WEIGHTS / "silero/v5_6_ru.pt")).load_pickle("tts_models", "model")
    text = {"ssml_text" if args.ssml else "text": args.text}
    with torch.inference_mode():
        audio = model.apply_tts(**text, speaker=args.voice, sample_rate=24_000, put_accent=True, put_yo=True)
    soundfile.write(args.output, audio.cpu().numpy(), 24_000, subtype="PCM_16")


def align(args):
    import torch
    from qwen_asr import Qwen3ForcedAligner

    torch.set_num_threads(int(os.environ["MODEL_THREADS"]))
    device = os.environ["ALIGN_DEVICE"]
    model = Qwen3ForcedAligner.from_pretrained(
        str(WEIGHTS / "aligner"), device_map=device, local_files_only=True,
        dtype=torch.float32 if device == "cpu" else torch.bfloat16,
        attn_implementation="sdpa",
    )
    with torch.inference_mode():
        aligned = model.align(audio=str(args.audio), text=args.text, language=args.language)
    words = [{"word": word.text, "start": float(word.start_time), "end": float(word.end_time)} for word in aligned[0]]
    args.output.write_text(json.dumps({"words": words}, ensure_ascii=False), encoding="utf-8")


def avatar(args):
    subprocess.run(
        [sys.executable, "generate_video.py", "--model_type", "pro",
         "--ckpt_dir", str(WEIGHTS / "flashhead"), "--wav2vec_dir", str(WEIGHTS / "wav2vec2"),
         "--cond_image", str(args.image.resolve()), "--audio_path", str(args.audio.resolve()),
         "--audio_encode_mode", "stream", "--save_file", str(args.output.resolve())],
        cwd=FLASHHEAD, check=True,
    )
    if not args.output.is_file() or not args.output.stat().st_size:
        raise RuntimeError("FlashHead did not produce an MP4")


def parse_args():
    parser = argparse.ArgumentParser(description="Run local Lecture Studio media inference.")
    commands = parser.add_subparsers(required=True)

    speech = commands.add_parser("speech", help="Synthesize a Russian WAV with Silero")
    speech.add_argument("--text", required=True)
    speech.add_argument("--voice", choices=("aidar", "baya", "kseniya", "xenia", "eugene"), default="eugene")
    speech.add_argument("--ssml", action="store_true")
    speech.add_argument("--output", type=Path, required=True)
    speech.set_defaults(run=synthesize)

    alignment = commands.add_parser("align", help="Align a transcript to a WAV with Qwen")
    alignment.add_argument("--text", required=True)
    alignment.add_argument("--language", choices=("Russian", "English"), default="Russian")
    alignment.add_argument("--audio", type=Path, required=True)
    alignment.add_argument("--output", type=Path, required=True)
    alignment.set_defaults(run=align)

    video = commands.add_parser("avatar", help="Animate a portrait with the upstream FlashHead CLI")
    video.add_argument("--image", type=Path, required=True)
    video.add_argument("--audio", type=Path, required=True)
    video.add_argument("--output", type=Path, required=True)
    video.set_defaults(run=avatar)
    return parser.parse_args()


if __name__ == "__main__":
    arguments = parse_args()
    arguments.run(arguments)
