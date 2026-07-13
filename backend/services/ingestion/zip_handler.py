"""
ZIP upload handler: extract a ZIP archive into a unique repo directory.
"""
import uuid
import zipfile
from io import BytesIO
from pathlib import Path

from config import settings
from utils.logger import get_logger

logger = get_logger(__name__)


def extract_zip(zip_bytes: bytes) -> tuple[str, Path]:
    """
    Extract a ZIP archive and return (repo_id, repo_path).
    """
    repo_id = str(uuid.uuid4())
    dest_path = Path(settings.repo_storage_path) / repo_id
    dest_path.mkdir(parents=True, exist_ok=True)

    logger.info(f"Extracting ZIP → {dest_path}")
    with zipfile.ZipFile(BytesIO(zip_bytes)) as zf:
        # Strip common top-level directory if all entries share one
        names = zf.namelist()
        prefix = ""
        if names:
            first_parts = [n.split("/")[0] for n in names]
            if len(set(first_parts)) == 1:
                prefix = first_parts[0] + "/"

        for member in zf.infolist():
            member_path = member.filename
            if prefix and member_path.startswith(prefix):
                member_path = member_path[len(prefix):]
            if not member_path:
                continue
            target = dest_path / member_path
            if member.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(zf.read(member.filename))

    return repo_id, dest_path
