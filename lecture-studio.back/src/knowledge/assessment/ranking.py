from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class RankedBlock:
    block_id: UUID
    total: float


def select_top_k(
    ranked: list[RankedBlock],
    *,
    top_k: int,
    threshold: float,
) -> list[RankedBlock]:
    ordered = sorted(ranked, key=lambda item: item.total, reverse=True)
    selected = [item for item in ordered if item.total >= threshold]
    if len(selected) > top_k:
        selected = selected[:top_k]
    elif len(selected) < top_k:
        for item in ordered:
            if item in selected:
                continue
            selected.append(item)
            if len(selected) >= top_k:
                break
    return selected
