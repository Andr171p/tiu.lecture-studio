from pydantic import BaseModel


class AlignedWord(BaseModel):
    word: str
    start_ms: int
    end_ms: int


def words_from_alignment_json(payload: dict) -> list[AlignedWord]:
    words: list[AlignedWord] = []
    for item in payload.get("words", []):
        start = int(float(item["start"]) * 1000)
        end = int(float(item["end"]) * 1000)
        words.append(AlignedWord(word=str(item["word"]), start_ms=start, end_ms=end))
    return words


def words_to_srt(words: list[AlignedWord], *, max_chars: int = 42) -> str:
    if not words:
        return ""
    lines: list[str] = []
    cue_index = 1
    chunk: list[AlignedWord] = []
    for word in words:
        chunk.append(word)
        text = " ".join(w.word for w in chunk)
        if len(text) >= max_chars or word is words[-1]:
            start_ms = chunk[0].start_ms
            end_ms = chunk[-1].end_ms
            lines.append(str(cue_index))
            lines.append(f"{_fmt(start_ms)} --> {_fmt(end_ms)}")
            lines.append(text)
            lines.append("")
            cue_index += 1
            chunk = []
    return "\n".join(lines)


def _fmt(ms: int) -> str:
    hours = ms // 3_600_000
    ms %= 3_600_000
    minutes = ms // 60_000
    ms %= 60_000
    seconds = ms // 1000
    millis = ms % 1000
    return f"{hours:02d}:{minutes:02d}:{seconds:02d},{millis:03d}"
