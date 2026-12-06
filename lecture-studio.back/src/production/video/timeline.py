from pydantic import BaseModel, Field


class TimelineSegment(BaseModel):
    slide_id: str
    start_ms: int
    end_ms: int
    audio_path: str | None = None


class VideoTimeline(BaseModel):
    project_id: str
    segments: list[TimelineSegment] = Field(default_factory=list)

    @property
    def total_duration_ms(self) -> int:
        if not self.segments:
            return 0
        return max(segment.end_ms for segment in self.segments)


def build_timeline_from_durations(
    *,
    project_id: str,
    slide_ids: list[str],
    durations_ms: list[int],
    audio_paths: list[str | None],
) -> VideoTimeline:
    cursor = 0
    segments: list[TimelineSegment] = []
    for slide_id, duration, audio in zip(slide_ids, durations_ms, audio_paths, strict=True):
        start = cursor
        end = cursor + duration
        segments.append(
            TimelineSegment(slide_id=slide_id, start_ms=start, end_ms=end, audio_path=audio)
        )
        cursor = end
    return VideoTimeline(project_id=project_id, segments=segments)
