from collections.abc import Awaitable, Callable
import json
import logging
import uuid
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from authoring.presentation.spec import PresentationSpec
from infra.database.models import ArtifactRow, PresentationRevisionRow, ProjectRow
from infra.ffmpeg.compose import concat_audio_files, compose_slideshow_mp4
from infra.media_ssh.runner import SshMediaRunner
from infra.office.slide_render import render_slide_png
from infra.storage.local import LocalStorage
from production.speech.subtitles import words_from_alignment_json, words_to_srt
from production.video.timeline import build_timeline_from_durations

logger = logging.getLogger(__name__)

ProgressCallback = Callable[[int, str], Awaitable[None]]


def _production_settings(project: ProjectRow) -> dict:
    raw = (project.settings or {}).get("production") or {}
    return raw if isinstance(raw, dict) else {}


async def _emit(on_progress: ProgressCallback | None, percent: int, message: str) -> None:
    if on_progress is not None:
        await on_progress(percent, message)


async def _next_artifact_revision(session: AsyncSession, project_id: uuid.UUID, kind: str) -> int:
    current = await session.scalar(
        select(func.coalesce(func.max(ArtifactRow.revision), 0)).where(
            ArtifactRow.project_id == project_id,
            ArtifactRow.kind == kind,
        )
    )
    return int(current or 0) + 1


async def run_produce_video(
    *,
    session: AsyncSession,
    project_id: uuid.UUID,
    storage: LocalStorage,
    media_runner: SshMediaRunner,
    on_progress: ProgressCallback | None = None,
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
    if not spec.slides:
        msg = "Presentation has no slides"
        raise ValueError(msg)

    settings = _production_settings(project)
    voice = str(settings.get("voice_id") or settings.get("voiceId") or "eugene")
    avatar_enabled = bool(settings.get("avatar_enabled") or settings.get("avatarEnabled"))
    logger.info(
        "produce project=%s media_mode=%s voice=%s avatar_enabled=%s",
        project_id,
        media_runner.mode,
        voice,
        avatar_enabled,
    )

    slide_ids: list[str] = []
    durations_ms: list[int] = []
    audio_paths: list[Path] = []
    image_paths: list[Path] = []
    all_words = []
    total_slides = len(spec.slides)

    for index, slide in enumerate(spec.slides):
        spoken = (slide.spoken_text or slide.speaker_notes or slide.title or "").strip()
        if not spoken:
            spoken = f"Слайд {index + 1}"
        percent = 10 + int(65 * index / max(1, total_slides))
        await _emit(on_progress, percent, f"Озвучка слайда {index + 1}/{total_slides}")
        speech_path = storage.artifact_path(project_id, "speech", "wav")
        align_path = storage.artifact_path(project_id, "alignment", "json")
        await media_runner.run_speech(text=spoken, output_path=speech_path, voice=voice)
        await media_runner.run_align(text=spoken, audio_path=speech_path, output_path=align_path)
        payload = json.loads(align_path.read_text(encoding="utf-8"))
        words = words_from_alignment_json(payload)
        duration = words[-1].end_ms if words else max(3000, len(spoken) * 60)
        slide_ids.append(slide.id)
        durations_ms.append(max(1000, duration))
        audio_paths.append(speech_path)
        all_words.extend(words)

        image_path = storage.artifact_path(project_id, "slides", "png")
        render_slide_png(slide=slide, output_path=image_path)
        image_paths.append(image_path)

    timeline = build_timeline_from_durations(
        project_id=str(project_id),
        slide_ids=slide_ids,
        durations_ms=durations_ms,
        audio_paths=[str(path) for path in audio_paths],
    )

    srt_path = storage.artifact_path(project_id, "subtitles", "srt")
    await storage.write_text(srt_path, words_to_srt(all_words))
    session.add(
        ArtifactRow(
            project_id=project_id,
            kind="subtitles",
            storage_path=str(srt_path),
            revision=await _next_artifact_revision(session, project_id, "subtitles"),
        )
    )

    await _emit(on_progress, 78, "Склейка озвучки")
    merged_audio = storage.artifact_path(project_id, "speech", "wav")
    audio_track = concat_audio_files(audio_paths=audio_paths, output_path=merged_audio)
    if audio_track is None:
        msg = "Speech synthesis produced no usable audio"
        raise RuntimeError(msg)
    if media_runner.mode == "stub":
        logger.warning("produced silent stub audio — media backend is not connected")
    session.add(
        ArtifactRow(
            project_id=project_id,
            kind="speech",
            storage_path=str(audio_track),
            revision=await _next_artifact_revision(session, project_id, "speech"),
        )
    )

    avatar_path: Path | None = None
    portrait = None
    if project.portrait_path:
        try:
            portrait = storage.resolve(project.portrait_path)
        except ValueError:
            portrait = Path(project.portrait_path)

    if avatar_enabled and portrait is not None and portrait.is_file():
        await _emit(on_progress, 85, "Генерация аватара")
        candidate = storage.artifact_path(project_id, "avatar", "mp4")
        try:
            await media_runner.run_avatar(
                image_path=portrait,
                audio_path=audio_track,
                output_path=candidate,
            )
            if candidate.is_file() and candidate.stat().st_size > 1000 and candidate.read_bytes()[:7] != b"STUBMP4":
                avatar_path = candidate
                session.add(
                    ArtifactRow(
                        project_id=project_id,
                        kind="avatar",
                        storage_path=str(avatar_path),
                        revision=await _next_artifact_revision(session, project_id, "avatar"),
                    )
                )
            else:
                logger.warning("avatar artifact looks empty/stub, skipping overlay")
        except Exception as exc:  # noqa: BLE001
            logger.exception("avatar generation failed: %s", exc)
    elif avatar_enabled:
        logger.warning("avatar enabled but portrait is missing for project %s", project_id)

    await _emit(on_progress, 92, "Сборка итогового видео")
    video_path = storage.artifact_path(project_id, "video", "mp4")
    compose_slideshow_mp4(
        output_path=video_path,
        image_paths=image_paths,
        durations_ms=durations_ms,
        audio_path=audio_track,
        avatar_path=avatar_path,
    )

    session.add(
        ArtifactRow(
            project_id=project_id,
            kind="video",
            storage_path=str(video_path),
            revision=await _next_artifact_revision(session, project_id, "video"),
            meta={
                "timeline": timeline.model_dump(),
                "media_mode": media_runner.mode,
                "avatar_overlay": avatar_path is not None,
            },
        )
    )
    await session.flush()
    return {
        "video_path": str(video_path),
        "subtitle_path": str(srt_path),
        "timeline": timeline.model_dump(),
        "media_mode": media_runner.mode,
        "avatar_overlay": avatar_path is not None,
    }
