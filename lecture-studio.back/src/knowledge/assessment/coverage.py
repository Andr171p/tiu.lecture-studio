from collections import defaultdict


def topic_coverage(
    *,
    topics: list[str],
    block_topic_map: dict[str, list[str]],
    selected_block_ids: set[str],
) -> dict[str, float]:
    if not topics:
        return {}
    counts: dict[str, int] = defaultdict(int)
    covered: dict[str, int] = defaultdict(int)
    for block_id, block_topics in block_topic_map.items():
        for topic in block_topics:
            counts[topic] += 1
            if block_id in selected_block_ids:
                covered[topic] += 1
    return {
        topic: (covered[topic] / counts[topic] if counts[topic] else 0.0) for topic in topics
    }


def meets_minimum_coverage(coverage: dict[str, float], *, minimum: float) -> bool:
    if not coverage:
        return True
    return all(value >= minimum for value in coverage.values())
