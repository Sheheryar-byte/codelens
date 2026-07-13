"""
Maps file extensions to Tree-sitter language names.
"""
EXTENSION_TO_LANGUAGE: dict[str, str] = {
    # Python
    ".py": "python",
    # JavaScript
    ".js": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    # TypeScript
    ".ts": "typescript",
    ".tsx": "tsx",
    # Java
    ".java": "java",
}

# Reverse map: language name → display name
LANGUAGE_DISPLAY_NAMES: dict[str, str] = {
    "python": "Python",
    "javascript": "JavaScript",
    "typescript": "TypeScript",
    "tsx": "TypeScript (JSX)",
    "java": "Java",
}
