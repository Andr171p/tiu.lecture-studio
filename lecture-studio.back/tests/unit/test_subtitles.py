from production.speech.subtitles import words_from_alignment_json, words_to_srt


def test_subtitles_from_alignment_words() -> None:
    payload = {
        "words": [
            {"word": "Начинаем", "start": 0.0, "end": 0.4},
            {"word": "лекцию", "start": 0.4, "end": 0.9},
        ]
    }
    words = words_from_alignment_json(payload)
    assert words[0].start_ms == 0
    assert words[1].end_ms == 900
    srt = words_to_srt(words)
    assert "00:00:00,000 --> 00:00:00,900" in srt
    assert "Начинаем лекцию" in srt
