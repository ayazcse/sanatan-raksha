"""
Regression test for a real bug found during development: Settings.env_file
must resolve to an absolute path at the repo root (app/core/config.py), not
the literal string ".env", because pydantic-settings reads env_file relative
to the process's current working directory — and the documented dev
workflow (docs/LOCAL_SETUP.md) runs uvicorn/alembic/scripts from inside
backend/, while .env.example (and the .env a developer copies it to) live at
the repo root. Before the fix, a .env created exactly as the README/
LOCAL_SETUP.md instruct was silently never read once imported from a working
directory other than the repo root.

This runs Settings() in a fresh subprocess (not through the in-process,
module-cached `get_settings()` used elsewhere) so it genuinely exercises
pydantic-settings' own file-reading behavior from a different starting
working directory, rather than anything already cached by this test run.
"""
import os
import subprocess
import sys
import textwrap
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"


def test_dot_env_at_repo_root_is_read_when_cwd_is_backend(tmp_path, monkeypatch):
    env_file = REPO_ROOT / ".env"
    assert not env_file.exists(), (
        "a real .env already exists at the repo root; refusing to overwrite it "
        "for this test — remove it or run this test in a clean checkout"
    )
    marker_db_name = "pytest_env_file_regression_marker.db"
    env_file.write_text(f"DATABASE_URL=sqlite:///./{marker_db_name}\n")
    try:
        script = textwrap.dedent(
            """
            from app.core.config import Settings
            print(Settings().database_url)
            """
        )
        # pydantic-settings gives real environment variables priority over
        # the .env file by design, so a DATABASE_URL already set in this
        # pytest process's own environment (conftest.py sets one, and the
        # test runner invocation itself may too) would otherwise mask
        # whatever this test is trying to verify about the .env *file* path.
        # Strip it so only the .env file this test wrote can supply it.
        clean_env = {k: v for k, v in os.environ.items() if k != "DATABASE_URL"}
        result = subprocess.run(
            [sys.executable, "-c", script],
            cwd=str(BACKEND_DIR),  # the documented workflow's working directory
            capture_output=True,
            text=True,
            timeout=30,
            env=clean_env,
        )
        assert result.returncode == 0, result.stderr
        assert marker_db_name in result.stdout, (
            f"expected the repo-root .env to be read from cwd={BACKEND_DIR}, "
            f"got stdout={result.stdout!r} stderr={result.stderr!r}"
        )
    finally:
        env_file.unlink(missing_ok=True)
