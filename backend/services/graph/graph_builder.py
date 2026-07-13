"""
Graph builder: constructs a NetworkX DiGraph from parsed code entities.

Node types  : function, class, file, module
Edge types  : CALLS, IMPORTS, CONTAINS, DEPENDS_ON
"""
from __future__ import annotations
import os
from typing import List

import networkx as nx

from services.parsing.extractors import ParsedEntity
from models.graph_types import NodeType, EdgeRelation
from utils.logger import get_logger

logger = get_logger(__name__)


def _node_id(entity_type: str, name: str, file: str) -> str:
    return f"{entity_type}::{file}::{name}"


def _file_node_id(file: str) -> str:
    return f"file::{file}"


def build_graph(parsed_files: list) -> nx.DiGraph:
    """
    Build a dependency/call graph from a list of ParsedFile objects.

    Returns a NetworkX DiGraph with node attributes:
      - type, name, file, language, line_start, line_end
    """
    G = nx.DiGraph()
    # Registry: function name → list of node IDs (for call resolution)
    fn_registry: dict[str, list[str]] = {}

    # Pass 1: Add all nodes
    for parsed_file in parsed_files:
        # File node
        file_id = _file_node_id(parsed_file.relative_path)
        G.add_node(file_id, **{
            "type": NodeType.FILE,
            "name": os.path.basename(parsed_file.relative_path),
            "file": parsed_file.relative_path,
            "language": parsed_file.language,
            "line_start": 1,
            "line_end": parsed_file.source.count("\n") + 1,
        })

        for entity in parsed_file.entities:
            if entity.entity_type == "import":
                continue   # Imports are handled as edges below
            nid = _node_id(entity.entity_type, entity.name, parsed_file.relative_path)
            G.add_node(nid, **{
                "type": NodeType.FUNCTION if entity.entity_type == "function" else NodeType.CLASS,
                "name": entity.name,
                "file": parsed_file.relative_path,
                "language": parsed_file.language,
                "line_start": entity.line_start,
                "line_end": entity.line_end,
                "docstring": entity.docstring or "",
                "code": entity.code,
            })
            # CONTAINS edge: file → function/class
            G.add_edge(file_id, nid, relation=EdgeRelation.CONTAINS)
            # Parent class CONTAINS method
            if entity.parent:
                parent_id = _node_id("class", entity.parent, parsed_file.relative_path)
                if G.has_node(parent_id):
                    G.add_edge(parent_id, nid, relation=EdgeRelation.CONTAINS)

            # Register function names for later CALLS resolution
            if entity.entity_type == "function":
                fn_registry.setdefault(entity.name, []).append(nid)

    # Pass 2: Add CALLS and IMPORTS edges
    for parsed_file in parsed_files:
        file_id = _file_node_id(parsed_file.relative_path)

        for entity in parsed_file.entities:
            if entity.entity_type == "import":
                # IMPORTS edge: file → module file node (best effort)
                mod_name = entity.name
                # Try to find matching file node
                for node, data in G.nodes(data=True):
                    if data.get("type") == NodeType.FILE:
                        fname = data.get("name", "")
                        if (
                            mod_name.replace(".", "/") in data.get("file", "")
                            or fname.startswith(mod_name.split(".")[-1])
                        ):
                            G.add_edge(file_id, node, relation=EdgeRelation.IMPORTS)
                            break
                continue

            caller_id = _node_id(entity.entity_type, entity.name, parsed_file.relative_path)
            for called_fn in entity.calls:
                targets = fn_registry.get(called_fn, [])
                for target_id in targets:
                    if target_id != caller_id:
                        G.add_edge(caller_id, target_id, relation=EdgeRelation.CALLS)

    logger.info(
        f"Graph built: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges"
    )
    return G
