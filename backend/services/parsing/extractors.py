"""
Code entity extractors for each supported language.
Extracts functions, classes, imports, and function calls from Tree-sitter AST nodes.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Optional

from tree_sitter import Node, Tree


@dataclass
class ParsedEntity:
    """Represents a function, class, or module-level import."""
    entity_type: str          # "function" | "class" | "import"
    name: str
    file: str
    language: str
    line_start: int
    line_end: int
    docstring: Optional[str] = None
    calls: List[str] = field(default_factory=list)     # function names called
    imports: List[str] = field(default_factory=list)   # module names imported
    parent: Optional[str] = None                        # containing class name
    code: str = ""


# ── Helpers ────────────────────────────────────────────────────────────────

def _text(node: Node, src: bytes) -> str:
    return src[node.start_byte:node.end_byte].decode("utf-8", errors="replace")


def _get_docstring(body_node: Node, src: bytes) -> Optional[str]:
    """Return the first string literal in a body as a docstring."""
    if not body_node:
        return None
    for child in body_node.children:
        if child.type == "expression_statement":
            for sub in child.children:
                if sub.type in ("string", "string_literal"):
                    return _text(sub, src).strip("\"' \t\n")
    return None


def _collect_calls(node: Node, src: bytes) -> List[str]:
    """Recursively collect all function call names under a node."""
    calls: List[str] = []
    _walk_calls(node, src, calls)
    return calls


def _walk_calls(node: Node, src: bytes, result: List[str]):
    if node.type == "call":
        fn_node = node.child_by_field_name("function")
        if fn_node:
            name = _text(fn_node, src).split("(")[0].strip()
            result.append(name)
    for child in node.children:
        _walk_calls(child, src, result)


# ── Python ─────────────────────────────────────────────────────────────────

def _extract_python(tree: Tree, src: bytes, file: str) -> List[ParsedEntity]:
    entities: List[ParsedEntity] = []
    root = tree.root_node

    # Top-level imports
    for node in root.children:
        if node.type == "import_statement":
            for child in node.children:
                if child.type == "dotted_name":
                    entities.append(ParsedEntity(
                        entity_type="import",
                        name=_text(child, src),
                        file=file,
                        language="python",
                        line_start=node.start_point[0] + 1,
                        line_end=node.end_point[0] + 1,
                    ))
        elif node.type == "import_from_statement":
            mod_node = node.child_by_field_name("module_name")
            if mod_node:
                entities.append(ParsedEntity(
                    entity_type="import",
                    name=_text(mod_node, src),
                    file=file,
                    language="python",
                    line_start=node.start_point[0] + 1,
                    line_end=node.end_point[0] + 1,
                ))

    def _extract_functions(parent_node: Node, parent_class: Optional[str] = None):
        for child in parent_node.children:
            if child.type == "function_definition":
                name_node = child.child_by_field_name("name")
                body_node = child.child_by_field_name("body")
                name = _text(name_node, src) if name_node else "<anonymous>"
                docstring = _get_docstring(body_node, src) if body_node else None
                calls = _collect_calls(body_node, src) if body_node else []
                entities.append(ParsedEntity(
                    entity_type="function",
                    name=name,
                    file=file,
                    language="python",
                    line_start=child.start_point[0] + 1,
                    line_end=child.end_point[0] + 1,
                    docstring=docstring,
                    calls=calls,
                    parent=parent_class,
                    code=_text(child, src),
                ))
                _extract_functions(child, parent_class)

            elif child.type == "class_definition":
                class_name_node = child.child_by_field_name("name")
                class_name = _text(class_name_node, src) if class_name_node else "<class>"
                body_node = child.child_by_field_name("body")
                entities.append(ParsedEntity(
                    entity_type="class",
                    name=class_name,
                    file=file,
                    language="python",
                    line_start=child.start_point[0] + 1,
                    line_end=child.end_point[0] + 1,
                    code=_text(child, src),
                ))
                if body_node:
                    _extract_functions(body_node, class_name)

    _extract_functions(root)
    return entities


# ── JavaScript / TypeScript ────────────────────────────────────────────────

def _extract_js_ts(tree: Tree, src: bytes, file: str, language: str) -> List[ParsedEntity]:
    entities: List[ParsedEntity] = []
    root = tree.root_node

    def _visit(node: Node, parent_class: Optional[str] = None):
        # Import declarations
        if node.type == "import_declaration":
            source_node = node.child_by_field_name("source")
            if source_node:
                entities.append(ParsedEntity(
                    entity_type="import",
                    name=_text(source_node, src).strip("\"'"),
                    file=file,
                    language=language,
                    line_start=node.start_point[0] + 1,
                    line_end=node.end_point[0] + 1,
                ))

        # Function declarations
        elif node.type in ("function_declaration", "function"):
            name_node = node.child_by_field_name("name")
            name = _text(name_node, src) if name_node else "<anonymous>"
            body = node.child_by_field_name("body")
            calls = _collect_calls(body, src) if body else []
            entities.append(ParsedEntity(
                entity_type="function",
                name=name,
                file=file,
                language=language,
                line_start=node.start_point[0] + 1,
                line_end=node.end_point[0] + 1,
                calls=calls,
                parent=parent_class,
                code=_text(node, src),
            ))

        # Arrow functions assigned to a variable
        elif node.type == "lexical_declaration":
            for child in node.children:
                if child.type == "variable_declarator":
                    name_node = child.child_by_field_name("name")
                    val_node = child.child_by_field_name("value")
                    if val_node and val_node.type == "arrow_function" and name_node:
                        name = _text(name_node, src)
                        body = val_node.child_by_field_name("body")
                        calls = _collect_calls(body, src) if body else []
                        entities.append(ParsedEntity(
                            entity_type="function",
                            name=name,
                            file=file,
                            language=language,
                            line_start=child.start_point[0] + 1,
                            line_end=child.end_point[0] + 1,
                            calls=calls,
                            parent=parent_class,
                            code=_text(val_node, src),
                        ))

        # Class declarations
        elif node.type == "class_declaration":
            name_node = node.child_by_field_name("name")
            class_name = _text(name_node, src) if name_node else "<class>"
            entities.append(ParsedEntity(
                entity_type="class",
                name=class_name,
                file=file,
                language=language,
                line_start=node.start_point[0] + 1,
                line_end=node.end_point[0] + 1,
                code=_text(node, src),
            ))
            for child in node.children:
                _visit(child, class_name)
            return

        # Method definitions inside class bodies
        elif node.type == "method_definition":
            name_node = node.child_by_field_name("name")
            name = _text(name_node, src) if name_node else "<method>"
            body = node.child_by_field_name("body")
            calls = _collect_calls(body, src) if body else []
            entities.append(ParsedEntity(
                entity_type="function",
                name=name,
                file=file,
                language=language,
                line_start=node.start_point[0] + 1,
                line_end=node.end_point[0] + 1,
                calls=calls,
                parent=parent_class,
                code=_text(node, src),
            ))

        for child in node.children:
            _visit(child, parent_class)

    _visit(root)
    return entities


# ── Java ───────────────────────────────────────────────────────────────────

def _extract_java(tree: Tree, src: bytes, file: str) -> List[ParsedEntity]:
    entities: List[ParsedEntity] = []
    root = tree.root_node

    def _visit(node: Node, parent_class: Optional[str] = None):
        if node.type == "import_declaration":
            entities.append(ParsedEntity(
                entity_type="import",
                name=_text(node, src).replace("import", "").strip().rstrip(";"),
                file=file,
                language="java",
                line_start=node.start_point[0] + 1,
                line_end=node.end_point[0] + 1,
            ))

        elif node.type == "class_declaration":
            name_node = node.child_by_field_name("name")
            class_name = _text(name_node, src) if name_node else "<class>"
            entities.append(ParsedEntity(
                entity_type="class",
                name=class_name,
                file=file,
                language="java",
                line_start=node.start_point[0] + 1,
                line_end=node.end_point[0] + 1,
                code=_text(node, src),
            ))
            for child in node.children:
                _visit(child, class_name)
            return

        elif node.type == "method_declaration":
            name_node = node.child_by_field_name("name")
            name = _text(name_node, src) if name_node else "<method>"
            body = node.child_by_field_name("body")
            calls = _collect_calls(body, src) if body else []
            entities.append(ParsedEntity(
                entity_type="function",
                name=name,
                file=file,
                language="java",
                line_start=node.start_point[0] + 1,
                line_end=node.end_point[0] + 1,
                calls=calls,
                parent=parent_class,
                code=_text(node, src),
            ))

        for child in node.children:
            _visit(child, parent_class)

    _visit(root)
    return entities


# ── Dispatcher ─────────────────────────────────────────────────────────────

def extract_entities(tree: Tree, src: bytes, language: str, file: str) -> List[ParsedEntity]:
    if language == "python":
        return _extract_python(tree, src, file)
    elif language in ("javascript", "typescript", "tsx"):
        return _extract_js_ts(tree, src, file, language)
    elif language == "java":
        return _extract_java(tree, src, file)
    return []
