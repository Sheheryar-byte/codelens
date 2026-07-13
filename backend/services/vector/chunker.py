"""
Function-level code chunker for vector embedding.
Each chunk = one function or class with metadata.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import List

from services.parsing.extractors import ParsedEntity


@dataclass
class CodeChunk:
    chunk_id: str
    repo_id: str
    file: str
    name: str
    language: str
    line_start: int
    line_end: int
    code: str
    entity_type: str
    docstring: str = ""

    def to_metadata(self) -> dict:
        return {
            "repo_id": self.repo_id,
            "file": self.file,
            "name": self.name,
            "language": self.language,
            "line_start": self.line_start,
            "line_end": self.line_end,
            "entity_type": self.entity_type,
            "docstring": self.docstring,
        }

    def to_embed_text(self) -> str:
        """Text that gets embedded: docstring + code signature."""
        parts = []
        if self.docstring:
            parts.append(f"# {self.docstring}")
        parts.append(self.code[:2000])   # Truncate huge chunks
        return "\n".join(parts)


def chunk_parsed_files(repo_id: str, parsed_files: list) -> List[CodeChunk]:
    """
    Convert parsed file entities into CodeChunks for embedding.
    Only functions and classes are chunked (not imports).
    """
    chunks: List[CodeChunk] = []
    for parsed_file in parsed_files:
        for entity in parsed_file.entities:
            if entity.entity_type not in ("function", "class"):
                continue
            if not entity.code.strip():
                continue
            chunk_id = f"{repo_id}::{entity.file}::{entity.name}::{entity.line_start}"
            chunks.append(CodeChunk(
                chunk_id=chunk_id,
                repo_id=repo_id,
                file=entity.file,
                name=entity.name,
                language=entity.language,
                line_start=entity.line_start,
                line_end=entity.line_end,
                code=entity.code,
                entity_type=entity.entity_type,
                docstring=entity.docstring or "",
            ))
    return chunks
