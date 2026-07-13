"""
Server-side diagram generator using Graphviz.
Takes the NetworkX graph and produces SVG/PNG architecture diagrams.
"""
from __future__ import annotations
import base64
import os
import tempfile
from pathlib import Path
from typing import Optional

import networkx as nx
import graphviz

from config import settings
from models.graph_types import NodeType, EdgeRelation
from utils.logger import get_logger

logger = get_logger(__name__)

NODE_COLORS = {
    NodeType.FILE: "#4A90D9",
    NodeType.FUNCTION: "#50C878",
    NodeType.CLASS: "#FF8C42",
    NodeType.MODULE: "#9B59B6",
}

EDGE_COLORS = {
    EdgeRelation.CALLS: "#E74C3C",
    EdgeRelation.IMPORTS: "#3498DB",
    EdgeRelation.CONTAINS: "#95A5A6",
    EdgeRelation.DEPENDS_ON: "#F39C12",
}


def generate_diagram(
    graph: nx.DiGraph,
    repo_id: str,
    focus: Optional[str] = None,
    fmt: str = "svg",
    max_nodes: int = 50,
) -> str:
    """
    Generate an architecture diagram from the graph.

    Args:
        graph: The full repo graph
        repo_id: Repository ID
        focus: Optional node name to focus around
        fmt: "svg" or "png"
        max_nodes: Limit nodes for readability

    Returns:
        Base64-encoded diagram bytes (for PNG) or raw SVG string
    """
    os.makedirs(settings.diagram_output_path, exist_ok=True)

    # Filter to most important nodes
    if focus:
        # Find seed node
        seed = None
        for nid, data in graph.nodes(data=True):
            if data.get("name") == focus:
                seed = nid
                break
        if seed:
            # BFS around focus
            visited = set()
            frontier = {seed}
            for _ in range(3):
                nf = set()
                for n in frontier:
                    visited.add(n)
                    nf.update(graph.successors(n))
                    nf.update(graph.predecessors(n))
                frontier = nf - visited
                visited.update(frontier)
            subgraph = graph.subgraph(list(visited)[:max_nodes])
        else:
            subgraph = graph
    else:
        # Top nodes by degree
        top_nodes = [
            n for n, _ in sorted(graph.degree(), key=lambda x: x[1], reverse=True)[:max_nodes]
        ]
        subgraph = graph.subgraph(top_nodes)

    # Build Graphviz diagram
    dot = graphviz.Digraph(
        name=f"repo_{repo_id}",
        comment="Codebase Architecture",
        graph_attr={
            "rankdir": "LR",
            "splines": "curved",
            "bgcolor": "#1a1a2e",
            "fontcolor": "#ffffff",
            "pad": "0.5",
        },
        node_attr={
            "style": "filled,rounded",
            "fontname": "Helvetica",
            "fontsize": "10",
            "fontcolor": "#ffffff",
            "margin": "0.2",
        },
        edge_attr={
            "fontname": "Helvetica",
            "fontsize": "8",
            "fontcolor": "#aaaaaa",
        },
    )

    def _safe_id(nid: str) -> str:
        return nid.replace(":", "_").replace("/", "_").replace(".", "_").replace("-", "_")

    # Add nodes
    for node_id, data in subgraph.nodes(data=True):
        node_type = data.get("type", NodeType.FUNCTION)
        name = data.get("name", node_id)
        color = NODE_COLORS.get(node_type, "#888888")
        label = f"{name}\n({data.get('file', '').split('/')[-1]})" if node_type != NodeType.FILE else name
        dot.node(
            _safe_id(node_id),
            label=label,
            fillcolor=color,
            shape="box" if node_type == NodeType.FILE else "ellipse",
        )

    # Add edges
    for u, v, data in subgraph.edges(data=True):
        rel = data.get("relation", EdgeRelation.CALLS)
        color = EDGE_COLORS.get(rel, "#888888")
        dot.edge(_safe_id(u), _safe_id(v), label=str(rel), color=color)

    # Render
    out_path = Path(settings.diagram_output_path) / repo_id
    rendered = dot.render(str(out_path), format=fmt, cleanup=True)

    if fmt == "svg":
        with open(rendered, "r") as f:
            return f.read()
    else:
        with open(rendered, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")
