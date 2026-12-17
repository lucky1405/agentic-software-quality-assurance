"""Repository ingestion module supporting local directories, inline files, and Git URLs."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

IGNORED_DIRS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    "node_modules",
    "dist",
    "build",
    ".mypy_cache",
    ".ruff_cache",
}


@dataclass
class IngestedFile:
    """Represents a source or test file ingested into the QA pipeline."""

    path: str
    content: str
    is_test: bool = False
    loc: int = 0


@dataclass
class RepositorySnapshot:
    """Normalized in-memory representation of an ingested repository."""

    repo_name: str
    source_type: str
    source_ref: str
    files: dict[str, IngestedFile] = field(default_factory=dict)
    total_loc: int = 0

    @property
    def source_files(self) -> dict[str, IngestedFile]:
        return {k: v for k, v in self.files.items() if not v.is_test}

    @property
    def test_files(self) -> dict[str, IngestedFile]:
        return {k: v for k, v in self.files.items() if v.is_test}


class RepositoryIngestor:
    """Ingests Python repositories from inline payloads, local paths, or Git URLs."""

    def ingest_inline(
        self, repo_name: str, files: dict[str, str], source_ref: str = "inline"
    ) -> RepositorySnapshot:
        """Ingest a dictionary mapping relative paths to source code strings."""
        if not files:
            raise ValueError("Repository payload must include at least one Python file.")
        ingested: dict[str, IngestedFile] = {}
        total_loc = 0
        for rel_path, content in sorted(files.items()):
            norm_path = rel_path.lstrip("./")
            if not norm_path.endswith(".py"):
                continue
            loc = len(content.splitlines())
            is_test = self._is_test_path(norm_path)
            ingested[norm_path] = IngestedFile(
                path=norm_path,
                content=content,
                is_test=is_test,
                loc=loc,
            )
            total_loc += loc
        if not ingested:
            raise ValueError("No Python (.py) files found in the provided payload.")
        return RepositorySnapshot(
            repo_name=repo_name,
            source_type="inline",
            source_ref=source_ref,
            files=ingested,
            total_loc=total_loc,
        )

    def ingest_directory(
        self, directory: str | Path, repo_name: str | None = None
    ) -> RepositorySnapshot:
        """Ingest Python files from a local filesystem directory."""
        root = Path(directory).resolve()
        if not root.exists() or not root.is_dir():
            raise FileNotFoundError(f"Directory does not exist: {root}")

        files: dict[str, IngestedFile] = {}
        total_loc = 0
        for file_path in sorted(root.rglob("*.py")):
            if any(part in IGNORED_DIRS for part in file_path.parts):
                continue
            rel_path = file_path.relative_to(root).as_posix()
            content = file_path.read_text(encoding="utf-8", errors="replace")
            loc = len(content.splitlines())
            files[rel_path] = IngestedFile(
                path=rel_path,
                content=content,
                is_test=self._is_test_path(rel_path),
                loc=loc,
            )
            total_loc += loc

        if not files:
            raise ValueError(f"No Python (.py) files found in directory: {root}")

        return RepositorySnapshot(
            repo_name=repo_name or root.name,
            source_type="local",
            source_ref=str(root),
            files=files,
            total_loc=total_loc,
        )

    def ingest_git_url(self, git_url: str, repo_name: str | None = None) -> RepositorySnapshot:
        """Shallow-clone a Git repository into a temporary directory and ingest it."""
        if not git_url.startswith(("https://", "http://", "git://")):
            raise ValueError("Unsupported Git URL scheme; expected http(s):// or git://.")
        temp_dir = Path(tempfile.mkdtemp(prefix="asqa_clone_"))
        try:
            subprocess.run(
                ["git", "clone", "--depth", "1", git_url, str(temp_dir)],
                check=True,
                capture_output=True,
                text=True,
                timeout=30,
            )
            inferred_name = repo_name or git_url.rstrip("/").split("/")[-1].removesuffix(".git")
            snap = self.ingest_directory(temp_dir, repo_name=inferred_name)
            snap.source_type = "git"
            snap.source_ref = git_url
            return snap
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)

    @staticmethod
    def _is_test_path(rel_path: str) -> bool:
        name = Path(rel_path).name
        parts = Path(rel_path).parts
        return (
            name.startswith("test_")
            or name.endswith("_test.py")
            or "tests" in parts
            or "test" in parts
        )
