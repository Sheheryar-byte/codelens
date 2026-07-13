"""
AST parser using Tree-sitter.
Parses a source file and returns a structured ParsedFile object.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Optional

import tree_sitter_python as tspython
import tree_sitter_javascript as tsjavascript
import tree_sitter_typescript as tstypescript
import tree_sitter_java as tsjava
from tree_sitter import Language, Parser

from services.parsing.extractors import extract_entities, ParsedEntity
from utils.logger import get_logger

logger = get_logger(__name__)

# Build language objects once at module load
PY_LANGUAGE = Language(tspython.language())
JS_LANGUAGE = Language(tsjavascript.language())
TS_LANGUAGE = Language(tstypescript.language_typescript())
TSX_LANGUAGE = Language(tstypescript.language_tsx())
JAVA_LANGUAGE = Language(tsjava.language())

_LANG_MAP = {
    "python": PY_LANGUAGE,
    "javascript": JS_LANGUAGE,
    "typescript": TS_LANGUAGE,
    "tsx": TSX_LANGUAGE,
    "java": JAVA_LANGUAGE,
}


@dataclass
class ParsedFile:
    relative_path: str
    language: str
    source: str
    entities: List[ParsedEntity] = field(default_factory=list)
    parse_errors: bool = False


def parse_file(relative_path: str, language: str, source: str) -> ParsedFile:
    """
    Parse a source file and extract all code entities.
    """
    lang = _LANG_MAP.get(language)
    if lang is None:
        logger.warning(f"No Tree-sitter grammar for language '{language}', skipping {relative_path}")
        return ParsedFile(relative_path=relative_path, language=language, source=source)

    parser = Parser(lang)
    source_bytes = source.encode("utf-8")
    tree = parser.parse(source_bytes)

    entities = extract_entities(tree, source_bytes, language, relative_path)
    has_errors = tree.root_node.has_error

    return ParsedFile(
        relative_path=relative_path,
        language=language,
        source=source,
        entities=entities,
        parse_errors=has_errors,
    )
