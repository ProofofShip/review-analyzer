"""High-level change detection returning affected node IDs.

Maps file changes to graph node changes for targeted updates.
"""

from __future__ import annotations

from dataclasses import dataclass

from review_analyzer.incremental import FileChange


@dataclass
class ChangeContext:
    """Context about detected changes and affected graph nodes."""
    
    file_changes: list[FileChange]
    affected_node_ids: list[str]
    change_summary: dict[str, int]


class ChangeDetector:
    """Detects file changes and maps them to affected graph nodes."""
    
    def __init__(self, graph=None):
        """Initialize detector with optional graph reference."""
        self.graph = graph
    
    def detect_and_classify(self, root_path: str) -> ChangeContext:
        """Detect file changes and identify affected graph nodes.
        
        Args:
            root_path: Root directory to scan for changes.
        
        Returns:
            ChangeContext with file changes and affected node IDs.
        """
        # Stub implementation
        return ChangeContext(
            file_changes=[],
            affected_node_ids=[],
            change_summary={"added": 0, "modified": 0, "removed": 0}
        )
    
    def get_nodes_for_file(self, file_path: str) -> list[str]:
        """Get all graph node IDs associated with a file path.
        
        Returns:
            List of node IDs (functions, classes, imports) in the file.
        """
        # Stub implementation
        return []
    
    def invalidate_nodes(self, node_ids: list[str]) -> None:
        """Mark nodes as stale for re-parsing."""
        # Stub implementation
        pass
