from uuid import uuid4

from knowledge.assessment.coverage import meets_minimum_coverage, topic_coverage
from knowledge.assessment.ranking import RankedBlock, select_top_k


def test_select_top_k_respects_threshold_and_limit() -> None:
    ranked = [
        RankedBlock(uuid4(), 0.9),
        RankedBlock(uuid4(), 0.8),
        RankedBlock(uuid4(), 0.2),
        RankedBlock(uuid4(), 0.7),
    ]
    selected = select_top_k(ranked, top_k=2, threshold=0.5)
    assert len(selected) == 2
    assert selected[0].total >= 0.5


def test_topic_coverage_minimum_gate() -> None:
    topics = ["algebra", "geometry"]
    block_topic_map = {
        "b1": ["algebra"],
        "b2": ["geometry"],
        "b3": ["algebra"],
    }
    coverage = topic_coverage(topics=topics, block_topic_map=block_topic_map, selected_block_ids={"b1"})
    assert coverage["algebra"] == 0.5
    assert coverage["geometry"] == 0.0
    assert not meets_minimum_coverage(coverage, minimum=0.5)
