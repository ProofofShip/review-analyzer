"""Incremental indexing: file hash tracking and change classification.

Detects added, modified, and removed files to enable incremental graph updates.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

ChangeType = Literal["added", "modified", "removed"]


@dataclass
class FileChange:
    """Represents a single file change event."""
    
    path: str
    change_type: ChangeType
    old_hash: str | None = None
    new_hash: str | None = None


class IncrementalIndexer:
    """Tracks file hashes and detects changes for incremental graph updates."""
    
    def __init__(self, cache_path: Path | None = None):
        """Initialize the indexer with an optional cache file path."""
        self.cache_path = cache_path or Path.home() / ".review-analyzer" / "file_hashes.json"
        self._hash_cache: dict[str, str] = {}
    
    def compute_hash(self, file_path: Path) -> str:
        """Compute SHA256 hash of a file."""
        sha256 = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                sha256.update(chunk)
        return sha256.hexdigest()
    
    def detect_changes(self, files: list[Path]) -> list[FileChange]:
        """Detect changes between cached hashes and current files.
        
        Returns:
            List of FileChange objects representing added, modified, or removed files.
        """
        # Stub implementation - returns empty list
        return []
    
    def update_cache(self, changes: list[FileChange]) -> None:
        """Update the hash cache with new file hashes."""
        # Stub implementation
        pass
    
    def load_cache(self) -> dict[str, str]:
        """Load file hash cache from disk."""
        # Stub implementation
        return {}
    
    def save_cache(self) -> None:
        """Persist file hash cache to disk."""
        # Stub implementation
        pass
