

from __future__ import annotations
import fnmatch
import os
import shutil
import zipfile
from datetime import datetime
from uuid import uuid4
from werkzeug.utils import secure_filename

# ---------- configuration defaults ----------
ALLOWED_SINGLE_FILE_EXTS = {".log", ".txt", ".out"}
DEFAULT_EXCLUDE_DIRS = {
    "venv", ".venv", "env", ".env",
    "node_modules", ".git", "__pycache__",
    "dist", "build", ".idea", ".vscode"
}
DEFAULT_PATTERNS = ("*.log", "*.txt", "*.out", "*.log.*", "*error*log*", "*warn*log*")


# ---------- helpers ----------
def _mk_session_dir(upload_root: str = "uploads") -> str:
    """
    Create a unique working directory for a single analysis session.
    Example: uploads/2025-11-07_18-42-11_ab12cd/
    """
    os.makedirs(upload_root, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    session = f"{stamp}_{uuid4().hex[:6]}"
    session_dir = os.path.abspath(os.path.join(upload_root, session))
    os.makedirs(session_dir, exist_ok=True)
    return session_dir


def _is_zip(filename: str) -> bool:
    return filename.lower().endswith(".zip")


def _safe_extract_zip(zip_path: str, dest_dir: str) -> None:
    """
    Extract a ZIP file while preventing Zip Slip (path traversal).
    """
    with zipfile.ZipFile(zip_path, "r") as zf:
        for member in zf.infolist():
            target = os.path.abspath(os.path.join(dest_dir, member.filename))
            if not target.startswith(os.path.abspath(dest_dir) + os.sep):
                raise ValueError(f"Unsafe path in zip: {member.filename}")
        zf.extractall(dest_dir)


# ---------- public API ----------
def prepare_workdir_from_upload(file_storage, upload_root: str = "uploads") -> str:
    """
    Save the uploaded file and return a directory that contains the project files.

    If a ZIP is uploaded -> it is extracted into <session>/project/.
    If a single .log/.txt/.out is uploaded -> it is saved into <session>/single/.

    Returns:
        abs_path_to_dir (str)
    """
    if not file_storage:
        raise ValueError("No file provided.")

    session_dir = _mk_session_dir(upload_root)
    original_name = secure_filename(file_storage.filename or "upload")

    saved_path = os.path.join(session_dir, original_name)
    file_storage.save(saved_path)

    if _is_zip(original_name):
        project_dir = os.path.join(session_dir, "project")
        os.makedirs(project_dir, exist_ok=True)
        _safe_extract_zip(saved_path, project_dir)
        return project_dir

    # Single-file mode (allow quick testing with a lone log)
    _, ext = os.path.splitext(original_name.lower())
    if ext in ALLOWED_SINGLE_FILE_EXTS:
        single_dir = os.path.join(session_dir, "single")
        os.makedirs(single_dir, exist_ok=True)
        # normalize to a simple name inside the folder
        target = os.path.join(single_dir, "uploaded" + ext)
        shutil.move(saved_path, target)
        return single_dir

    # Not supported -> clean up and error
    try:
        os.remove(saved_path)
    except Exception:
        pass
    raise ValueError(
        "Unsupported file type. Upload a .zip project folder or a .log/.txt file."
    )


def find_log_files(
    base_path: str,
    patterns: tuple[str, ...] = DEFAULT_PATTERNS,
    exclude_dirs: set[str] = DEFAULT_EXCLUDE_DIRS,
    max_files: int = 5000,
    max_size_mb: float = 25.0,
) -> list[str]:
    """
    Recursively walk `base_path` and return a list of candidate log files.
    - Matches against `patterns` (glob-like).
    - Skips directories in `exclude_dirs`.
    - Skips files larger than `max_size_mb` (to keep hackathon demo responsive).
    """
    results: list[str] = []
    base_path = os.path.abspath(base_path)

    for root, dirs, files in os.walk(base_path, topdown=True, followlinks=False):
        # prune noisy dirs
        dirs[:] = [d for d in dirs if d not in exclude_dirs]

        for fname in files:
            fpath = os.path.join(root, fname)
            # quick size check
            try:
                if os.path.getsize(fpath) > max_size_mb * 1024 * 1024:
                    continue
            except OSError:
                continue

            # pattern match
            if any(fnmatch.fnmatch(fname.lower(), pat.lower()) for pat in patterns):
                results.append(fpath)
                if len(results) >= max_files:
                    return results

    return results
