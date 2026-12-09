"""Only files inside the upload folders may be read by the parsers."""
import base64
import binascii
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Optional

from fastapi import HTTPException


def _roots():
    env = os.getenv("ATS_ALLOWED_DIRS", "")
    if env.strip():
        return [Path(p.strip()).resolve() for p in env.split(",") if p.strip()]
    backend = Path(__file__).resolve().parents[3]
    return [
        (backend / "auth-service" / "uploads").resolve(),
        (backend / "application-service" / "uploads").resolve(),   # CVs submitted with applications
        (backend / "uploads").resolve(),
        Path("/app/uploads"),
        Path("uploads").resolve(),
    ]


def safe_upload_path(raw: str) -> Path:
    """Resolve a path (following symlinks) and refuse anything outside the upload folders."""
    try:
        p = Path(raw).resolve()
    except (OSError, ValueError):
        raise HTTPException(status_code=400, detail="Invalid file path")
    for root in _roots():
        try:
            p.relative_to(root)
            return p
        except ValueError:
            continue
    raise HTTPException(status_code=403, detail="File is outside the upload folder")


ALLOWED_DOC_SUFFIXES = {".pdf", ".docx", ".doc", ".txt"}
MAX_DOC_BYTES = 10 * 1024 * 1024


@contextmanager
def local_document(file_path: Optional[str], content_b64: Optional[str], filename: Optional[str]):
    """
    Yield a readable local Path for a CV.
    - content_b64 (+ filename): the bytes were sent in the request (used with object storage such as
      Cloudflare R2, where the file does not live on this machine). A temp file is made and always removed.
    - file_path: a file inside the upload folders (local storage mode).
    """
    if content_b64:
        suffix = Path(filename or "").suffix.lower()
        if suffix not in ALLOWED_DOC_SUFFIXES:
            raise HTTPException(status_code=400, detail="Unsupported file type")
        try:
            data = base64.b64decode(content_b64, validate=True)
        except (ValueError, binascii.Error):
            raise HTTPException(status_code=400, detail="Invalid file content")
        if len(data) > MAX_DOC_BYTES:
            raise HTTPException(status_code=413, detail="File too large")
        fd, tmp = tempfile.mkstemp(suffix=suffix)
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(data)
            yield Path(tmp)
        finally:
            try:
                os.unlink(tmp)
            except OSError:
                pass
        return
    if not file_path:
        raise HTTPException(status_code=400, detail="file_path or content_b64 is required")
    yield safe_upload_path(file_path)
