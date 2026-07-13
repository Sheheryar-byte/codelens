"""
File indexer: walk a repository directory, filter source files,
and return a list of indexed file metadata.
"""
from pathlib import Path
from typing import List

from services.parsing.language_map import EXTENSION_TO_LANGUAGE
from utils.logger import get_logger

logger = get_logger(__name__)

IGNORED_DIRS = {
    ".git", "node_modules", "__pycache__", ".venv", "venv",
    ".mypy_cache", ".pytest_cache", "dist", "build", ".next",
    "target", ".gradle", "vendor", "coverage", ".coverage",
    "eggs", ".eggs", "*.egg-info",
}

IGNORED_FILES = {
    "package-lock.json", "yarn.lock", "pnpm-lock.yaml",
    "poetry.lock", "Pipfile.lock", "composer.lock",
}

MAX_FILE_SIZE_BYTES = 500_000  # 500 KB — skip generated/minified files


class IndexedFile:
    def __init__(self, path: Path, repo_root: Path, language: str):
        self.path = path
        self.relative_path = str(path.relative_to(repo_root))
        self.language = language
        self.size = path.stat().st_size

    def read(self) -> str:
        try:
            return self.path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return ""

    def __repr__(self):
        return f"<IndexedFile {self.relative_path} [{self.language}]>"


def index_repo(repo_path: Path) -> List[IndexedFile]:
    """
    Walk the repository, filter to supported source files, and return
    a list of IndexedFile objects.
    """
    indexed: List[IndexedFile] = []

    for file_path in repo_path.rglob("*"):
        # Skip directories
        if file_path.is_dir():
            continue

        # Skip ignored directories in path
        parts = set(file_path.relative_to(repo_path).parts[:-1])
        if parts & IGNORED_DIRS:
            continue

        # Skip ignored filenames
        if file_path.name in IGNORED_FILES:
            continue

        # Skip unsupported extensions
        suffix = file_path.suffix.lower()
        language = EXTENSION_TO_LANGUAGE.get(suffix)
        if not language:
            continue

        # Skip oversized files (minified, generated)
        if file_path.stat().st_size > MAX_FILE_SIZE_BYTES:
            logger.debug(f"Skipping large file: {file_path}")
            continue

        indexed.append(IndexedFile(file_path, repo_path, language))

    logger.info(f"Indexed {len(indexed)} source files in {repo_path}")
    return indexed
