"""
Ingestion service: clone public and private GitHub repositories.
Supports HTTPS URLs with optional GitHub personal access token.
"""
import os
import shutil
import uuid
from pathlib import Path
from typing import Optional

import git

from config import settings
from utils.logger import get_logger

logger = get_logger(__name__)

IGNORED_DIRS = {
    ".git", "node_modules", "__pycache__", ".venv", "venv",
    ".mypy_cache", ".pytest_cache", "dist", "build", ".next",
    "target", ".gradle", "vendor",
}


def _inject_token(url: str, token: str) -> str:
    """Inject a GitHub PAT into an HTTPS URL."""
    if url.startswith("https://github.com/"):
        return url.replace("https://github.com/", f"https://{token}@github.com/")
    return url


def clone_repo(
    github_url: str,
    github_token: Optional[str] = None,
) -> tuple[str, Path]:
    """
    Clone a GitHub repository into a unique subdirectory under REPO_STORAGE_PATH.

    Returns:
        (repo_id, repo_path)
    """
    repo_id = str(uuid.uuid4())
    dest_path = Path(settings.repo_storage_path) / repo_id
    dest_path.mkdir(parents=True, exist_ok=True)

    clone_url = github_url
    if github_token:
        clone_url = _inject_token(github_url, github_token)

    logger.info(f"Cloning {github_url} → {dest_path}")
    try:
        git.Repo.clone_from(clone_url, dest_path, depth=1)
    except git.GitCommandError as exc:
        shutil.rmtree(dest_path, ignore_errors=True)
        raise RuntimeError(f"Git clone failed: {exc}") from exc

    return repo_id, dest_path
