import json
import uuid
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from authoring.presentation.spec import PresentationSpec
from infra.database.models import ArtifactRow, PresentationRevisionRow, ProjectRow
from infra.ffmpeg.compose import compose_slideshow_mp4
from infra.media_ssh.runner import SshMediaRunner
from infra.storage.local import LocalStorage
from production.speech.subtitles import words_from_alignment_json, words_to_srt
from production.video.timeline import build_timeline_from_durations


async def run_produce_video(
    *,
    session: AsyncSession,
    project_id: uuid.UUID,
    storage: LocalStorage,
    media_runner: SshMediaRunner,
) -> dict:
    project = await session.get(ProjectRow, project_id)
    if project is None:
        msg = "Project not found"
        raise ValueError(msg)
    presentation_row = await session.scalar(
        select(PresentationRevisionRow)
        .where(PresentationRevisionRow.project_id == project_id)
        .order_by(PresentationRevisionRow.version.desc())
    )
    if presentation_row is None:
        msg = "Presentation revision not found"
        raise ValueError(msg)
    spec = PresentationSpec.model_validate(presentation_row.spec)

    slide_ids: list[str] = []
    durations_ms: list[int] = []
    audio_paths: list[str | None] = []
    all_words = []

    for slide in spec.slides:
        spoken = slide.spoken_text or slide.speaker_notes or slide.title
        speech_path = storage.artifact_path(project_id, "speech", "wav")
        align_path = storage.artifact_path(project_id, "alignment", "json")
        await media_runner.run_speech(text=spoken, output_path=speech_path)
        await media_runner.run_align(text=spoken, audio_path=speech_path, output_path=align_path)
        payload = json.loads(align_path.read_text(encoding="utf-8"))
        words = words_from_alignment_json(payload)
        duration = words[-1].end_ms if words else 3000
        slide_ids.append(slide.id)
        durations_ms.append(max(1000, duration))
        audio_paths.append(str(speech_path))
        all_words.extend(words)

    timeline = build_timeline_from_durations(
        project_id=str(project_id),
        slide_ids=slide_ids,
        durations_ms=durations_ms,
        audio_paths=audio_paths,
    )

    srt_path = storage.artifact_path(project_id, "subtitles", "srt")
    await storage.write_text(srt_path, words_to_srt(all_words))
    if audio_paths and audio_paths[0]:
        session.add(
            ArtifactRow(
                project_id=project_id,
                kind="speech",
                storage_path=audio_paths[0],
            )
        )
    session.add(
        ArtifactRow(
            project_id=project_id,
            kind="subtitles",
            storage_path=str(srt_path),
        )
    )

    portrait = Path(project.portrait_path) if project.portrait_path else None
    avatar_path = storage.artifact_path(project_id, "avatar", "mp4")
    if portrait and portrait.is_file() and audio_paths and audio_paths[0]:
        await media_runner.run_avatar(
            image_path=portrait,
            audio_path=Path(audio_paths[0]),
            output_path=avatar_path,
        )

    placeholder_images = [storage.artifact_path(project_id, "slides", "png") for _ in slide_ids]
    for image_path in placeholder_images:
        image_path.parent.mkdir(parents=True, exist_ok=True)
        if not image_path.exists():
            image_path.write_bytes(b"PNG")

    video_path = storage.artifact_path(project_id, "video", "mp4")
    compose_slideshow_mp4(
        output_path=video_path,
        image_paths=placeholder_images,
        durations_ms=durations_ms,
        audio_path=Path(audio_paths[0]) if audio_paths and audio_paths[0] else None,
    )

    session.add(
        ArtifactRow(
            project_id=project_id,
            kind="video",
            storage_path=str(video_path),
            meta={"timeline": timeline.model_dump()},
        )
    )
    await session.flush()
    return {"video_path": str(video_path), "subtitle_path": str(srt_path), "timeline": timeline.model_dump()}
