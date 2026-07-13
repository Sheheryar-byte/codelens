"""
Graph node and edge type enumerations.
"""
from enum import Enum


class NodeType(str, Enum):
    FUNCTION = "function"
    CLASS = "class"
    FILE = "file"
    MODULE = "module"


class EdgeRelation(str, Enum):
    CALLS = "CALLS"
    IMPORTS = "IMPORTS"
    CONTAINS = "CONTAINS"
    DEPENDS_ON = "DEPENDS_ON"
