"""
Context builder: merges graph subgraph + vector search results
into a structured text context for the LLM prompt.
"""
from __future__ import annotations
from typing import List, Optional

import networkx as nx

from models.schemas import SearchResult
from models.graph_types import EdgeRelation, NodeType


def build_graph_context(
    graph: nx.DiGraph,
    query: str,
    seed_nodes: Optional[List[str]] = None,
    max_depth: int = 2,
    max_nodes: int = 30,
) -> str:
    """
    Extract a subgraph around seed nodes (or high-degree nodes as fallback)
    and format it as a readable text context for the LLM.
    """
    if graph.number_of_nodes() == 0:
        return "No graph data available."

    # Find relevant seed nodes
    if not seed_nodes:
        # Use top nodes by degree as proxy for importance
        seed_nodes = [
            n for n, _ in sorted(
                graph.degree(), key=lambda x: x[1], reverse=True
            )[:5]
        ]

    # BFS expansion
    visited = set()
    frontier = set(seed_nodes)
    for _ in range(max_depth):
        new_frontier = set()
        for node in frontier:
            if node not in graph:
                continue
            visited.add(node)
            new_frontier.update(graph.successors(node))
            new_frontier.update(graph.predecessors(node))
        frontier = new_frontier - visited
        visited.update(frontier)
        if len(visited) >= max_nodes:
            break

    subgraph = graph.subgraph(list(visited)[:max_nodes])

    # Format as text
    lines = [f"Graph subgraph ({subgraph.number_of_nodes()} nodes, {subgraph.number_of_edges()} edges):"]
    lines.append("")

    for node_id, data in subgraph.nodes(data=True):
        node_type = data.get("type", "?")
        name = data.get("name", node_id)
        file = data.get("file", "")
        line_start = data.get("line_start", "?")
        lines.append(f"  [{node_type}] {name}  ({file}:{line_start})")

    lines.append("")
    lines.append("Relationships:")
    for u, v, data in subgraph.edges(data=True):
        u_name = subgraph.nodes[u].get("name", u)
        v_name = subgraph.nodes[v].get("name", v)
        rel = data.get("relation", "→")
        lines.append(f"  {u_name}  --[{rel}]-->  {v_name}")

    return "\n".join(lines)


def build_code_context(search_results: List[SearchResult], max_chars: int = 6000) -> str:
    """
    Format vector search results as annotated code context for the LLM.
    """
    if not search_results:
        return "No relevant code chunks found."

    parts = []
    total = 0
    for result in search_results:
        header = (
            f"### {result.name}  "
            f"({result.file}:{result.line_start}-{result.line_end})  "
            f"[relevance: {result.score:.2f}]\n"
        )
        code_block = f"```{result.language}\n{result.code}\n```\n"
        chunk = header + code_block
        if total + len(chunk) > max_chars:
            break
        parts.append(chunk)
        total += len(chunk)

    return "\n".join(parts)
