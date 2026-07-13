"""
Dead code detector: identifies unreachable nodes in the call graph.
A node is considered "dead" if:
  - It is a function (not class/file/module)
  - Its in-degree from CALLS edges is 0 (never called)
  - It is not a known entry point pattern (main, __init__, setUp, tearDown, etc.)
"""
from __future__ import annotations
from typing import List

import networkx as nx

from models.graph_types import NodeType, EdgeRelation
from models.schemas import DeadCodeItem
from utils.logger import get_logger

logger = get_logger(__name__)

# Function names that should always be considered live entry points
ENTRY_POINT_PATTERNS = {
    "main", "__init__", "__main__", "setUp", "tearDown",
    "beforeEach", "afterEach", "beforeAll", "afterAll",
    "app", "create_app", "run", "start", "handler",
}


def find_dead_code(graph: nx.DiGraph) -> List[DeadCodeItem]:
    """
    Return a list of functions with no incoming CALLS edges
    that are not known entry points.
    """
    dead: List[DeadCodeItem] = []

    for node_id, data in graph.nodes(data=True):
        if data.get("type") != NodeType.FUNCTION:
            continue

        name = data.get("name", "")

        # Skip entry points
        if name in ENTRY_POINT_PATTERNS or name.startswith("test_") or name.startswith("Test"):
            continue

        # Count incoming CALLS edges
        incoming_calls = [
            (u, v) for u, v, d in graph.in_edges(node_id, data=True)
            if d.get("relation") == EdgeRelation.CALLS
        ]

        if not incoming_calls:
            dead.append(DeadCodeItem(
                node_id=node_id,
                name=name,
                file=data.get("file", ""),
                line_start=data.get("line_start", 0),
                type=str(data.get("type", NodeType.FUNCTION)),
            ))

    logger.info(f"Dead code analysis: {len(dead)} potentially unused functions")
    return dead
