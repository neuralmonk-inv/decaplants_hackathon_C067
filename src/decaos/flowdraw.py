"""The LlamaIndex drawing of every path PlantWorkflow can take.

Uses the same graph, colours and shapes as draw_all_possible_flows.
The HTML is built in memory. Nothing is written, and the browser is not opened.
"""

from __future__ import annotations

import json

_html: str | None = None


def all_flows_html() -> str:
    global _html
    if _html is None:
        _html = _build()
    return _html


def _order(graph) -> list[str]:
    incoming = {node.id: 0 for node in graph.nodes}
    following = {node.id: [] for node in graph.nodes}
    for edge in graph.edges:
        following[edge.source].append(edge.target)
        incoming[edge.target] = incoming.get(edge.target, 0) + 1
    waiting = [node_id for node_id, count in incoming.items() if count == 0]
    ordered = []
    while waiting:
        current = waiting.pop(0)
        ordered.append(current)
        for target in following[current]:
            incoming[target] -= 1
            if incoming[target] == 0:
                waiting.append(target)
    if len(ordered) != len(graph.nodes):
        raise RuntimeError("workflow drawing could not order every node")
    return ordered


def _build() -> str:
    from llama_index.utils.workflow import (
        _get_nested_workflow_representation,
        _get_node_color,
        _get_node_shape,
    )
    from pyvis.network import Network

    from decaos.agent_flow import PlantWorkflow

    graph = _get_nested_workflow_representation(
        PlantWorkflow, include_child_workflows=True
    )
    order = _order(graph)
    net = Network(
        directed=True,
        height=f"{len(order) * 78 + 48}px",
        width="100%",
        bgcolor="#f7f4ee",
        font_color="#1c1915",
        cdn_resources="in_line",
        notebook=False,
    )
    level = {node_id: index for index, node_id in enumerate(order)}
    mid = (len(order) - 1) * 78 / 2
    for node in graph.nodes:
        net.add_node(
            node.id,
            label=node.label,
            color=_get_node_color(node),
            shape=_get_node_shape(node),
            x=0,
            y=level[node.id] * 78 - mid,
            physics=False,
        )
    for edge in graph.edges:
        net.add_edge(edge.source, edge.target)
    net.set_options(
        json.dumps(
            {
                "physics": {"enabled": False},
                "interaction": {"hover": True, "dragNodes": False, "navigationButtons": False},
                "edges": {
                    "arrows": {"to": {"enabled": True, "scaleFactor": 0.55}},
                    "color": {"color": "#8a4630"},
                    "smooth": {"type": "cubicBezier", "forceDirection": "vertical"},
                },
                "nodes": {
                    "borderWidth": 1,
                    "font": {"size": 16, "color": "#1c1915"},
                },
            }
        )
    )
    html = net.generate_html("workflow.html", notebook=False)
    html = html.replace(
        "network = new vis.Network(container, data, options);",
        "network = new vis.Network(container, data, options);\n"
        "network.moveTo({ position: { x: 0, y: 0 }, scale: 1, animation: false });",
        1,
    )
    missing = [
        label
        for label in (
            "StartEvent",
            "ingest",
            "Ingested",
            "fit",
            "Fitted",
            "design",
            "Designed",
            "freeze",
            "Frozen",
            "brief",
            "StopEvent",
        )
        if label not in html
    ]
    if missing:
        raise RuntimeError(f"workflow drawing dropped {missing}")
    return html
