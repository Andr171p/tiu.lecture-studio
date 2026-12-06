from pydantic import Field

from common.api_model import ApiModel


class DiagramNode(ApiModel):
    id: str
    label: str


class DiagramEdge(ApiModel):
    source: str
    target: str
    label: str = ""


class DiagramSpec(ApiModel):
    title: str = ""
    nodes: list[DiagramNode] = Field(default_factory=list)
    edges: list[DiagramEdge] = Field(default_factory=list)


def render_diagram_svg(spec: DiagramSpec, *, width: int = 640, height: int = 360) -> str:
    if not spec.nodes:
        return f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}"></svg>'
    cols = min(3, len(spec.nodes))
    row_height = height // max(1, (len(spec.nodes) + cols - 1) // cols)
    positions: dict[str, tuple[int, int]] = {}
    for index, node in enumerate(spec.nodes):
        col = index % cols
        row = index // cols
        x = 40 + col * (width // cols)
        y = 40 + row * row_height
        positions[node.id] = (x, y)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">',
        f'<text x="10" y="20" font-size="14">{spec.title}</text>',
    ]
    for edge in spec.edges:
        if edge.source in positions and edge.target in positions:
            x1, y1 = positions[edge.source]
            x2, y2 = positions[edge.target]
            parts.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#444"/>')
    for node in spec.nodes:
        x, y = positions[node.id]
        parts.append(f'<rect x="{x - 30}" y="{y - 15}" width="120" height="30" fill="#eef" stroke="#333"/>')
        parts.append(f'<text x="{x}" y="{y + 5}" font-size="12">{node.label}</text>')
    parts.append("</svg>")
    return "".join(parts)
