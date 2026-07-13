"""
Graph store: serialize and deserialize NetworkX graphs per repo.
Stored as JSON-serializable node-link format in memory (dict keyed by repo_id).
"""
from __future__ import annotations
from typing import Dict, Optional

import networkx as nx
from networkx.readwrite import json_graph

from utils.logger import get_logger

logger = get_logger(__name__)


class GraphStore:
    def __init__(self):
        self._graphs: Dict[str, nx.DiGraph] = {}

    def save(self, repo_id: str, graph: nx.DiGraph):
        self._graphs[repo_id] = graph
        logger.info(f"Graph saved for repo {repo_id}")

    def load(self, repo_id: str) -> Optional[nx.DiGraph]:
        return self._graphs.get(repo_id)

    def to_json(self, repo_id: str) -> Optional[dict]:
        graph = self._graphs.get(repo_id)
        if graph is None:
            return None
        return json_graph.node_link_data(graph)

    def has(self, repo_id: str) -> bool:
        return repo_id in self._graphs

    def delete(self, repo_id: str):
        self._graphs.pop(repo_id, None)


# Singleton
graph_store = GraphStore()
