"""Compile bytecode and bundle the dependency-free package into a zipapp archive.

Outputs:
- Bytecode compilation check across ``project_record/`` and ``tests/``
- ``dist/templets-agent.pyz`` executable Python archive (``.py`` files only)
- SHA-256 digest and archive inventory printed as JSON

Dependencies: Python 3.10+ standard library only.
"""

from __future__ import annotations

import compileall
import hashlib
import json
import shutil
import tempfile
import zipfile
import zipapp
from pathlib import Path
from typing import Any


def build_bundle(
    repo_root: str | Path = ".", *, output_path: str | Path | None = None
) -> dict[str, Any]:
    root = Path(repo_root).resolve()
    pkg_dir = root / "project_record"
    tests_dir = root / "tests"
    target = Path(output_path).resolve() if output_path else root / "dist" / "templets-agent.pyz"
    target.parent.mkdir(parents=True, exist_ok=True)

    pkg_ok = compileall.compile_dir(pkg_dir, quiet=1, force=False)
    tests_ok = compileall.compile_dir(tests_dir, quiet=1, force=False) if tests_dir.exists() else True
    if not pkg_ok or not tests_ok:
        raise RuntimeError("Bytecode compilation reported an error.")

    included_files: list[str] = []
    with tempfile.TemporaryDirectory() as staging:
        stage_root = Path(staging)
        stage_pkg = stage_root / "project_record"
        stage_pkg.mkdir(parents=True, exist_ok=True)
        for py_file in sorted(pkg_dir.glob("*.py")):
            shutil.copy2(py_file, stage_pkg / py_file.name)
            included_files.append(f"project_record/{py_file.name}")

        zipapp.create_archive(
            stage_root,
            target=target,
            interpreter="/usr/bin/env python3",
            main="project_record.terminal:dispatch_main",
            compressed=True,
        )

    sha256 = hashlib.sha256(target.read_bytes()).hexdigest()
    with zipfile.ZipFile(target, "r") as zf:
        archive_members = sorted(zf.namelist())

    return {
        "status": "compiled",
        "archive": str(target),
        "bytes": target.stat().st_size,
        "sha256": sha256,
        "entry_point": "project_record.terminal:dispatch_main",
        "included_sources": included_files,
        "archive_members": archive_members,
        "notice": (
            "Local Python zipapp bundle built from .py sources only. "
            "No third-party packages installed and no release approval implied."
        ),
    }


if __name__ == "__main__":
    print(json.dumps(build_bundle(), ensure_ascii=False, indent=2))
