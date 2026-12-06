import math
from dataclasses import dataclass


@dataclass(frozen=True)
class ScoreWeights:
    structural: float = 0.2
    semantic: float = 0.3
    educational: float = 0.35
    uniqueness: float = 0.15


def structural_score(*, structural: dict) -> float:
    heading_level = structural.get("heading_level")
    base = 0.35
    if heading_level:
        base += max(0, 4 - int(heading_level)) * 0.1
    length = int(structural.get("length", 0))
    if 80 <= length <= 800:
        base += 0.15
    return min(1.0, base)


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def semantic_centrality_score(*, vector: list[float], corpus_vectors: list[list[float]]) -> float:
    if not corpus_vectors:
        return 0.0
    similarities = [cosine_similarity(vector, other) for other in corpus_vectors]
    return sum(similarities) / len(similarities)


def uniqueness_score(*, vector: list[float], corpus_vectors: list[list[float]]) -> float:
    if not corpus_vectors:
        return 1.0
    max_sim = max(cosine_similarity(vector, other) for other in corpus_vectors)
    return max(0.0, 1.0 - max_sim)


def weighted_total(
    *,
    structural: float,
    semantic: float,
    educational: float,
    uniqueness: float,
    weights: ScoreWeights | None = None,
) -> float:
    w = weights or ScoreWeights()
    return (
        structural * w.structural
        + semantic * w.semantic
        + educational * w.educational
        + uniqueness * w.uniqueness
    )
