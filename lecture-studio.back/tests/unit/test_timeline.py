from production.video.timeline import build_timeline_from_durations


def test_timeline_milliseconds_accumulate() -> None:
    timeline = build_timeline_from_durations(
        project_id="p1",
        slide_ids=["s1", "s2", "s3"],
        durations_ms=[1500, 2000, 500],
        audio_paths=["a1.wav", "a2.wav", "a3.wav"],
    )
    assert timeline.segments[0].start_ms == 0
    assert timeline.segments[0].end_ms == 1500
    assert timeline.segments[1].start_ms == 1500
    assert timeline.segments[2].end_ms == 4000
    assert timeline.total_duration_ms == 4000
