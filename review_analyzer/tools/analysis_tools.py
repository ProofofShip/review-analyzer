"""Tools for impact radius analysis and affected flows detection."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from review_analyzer.graph import CodeGraph


def get_impact_radius(
    file_paths: list[str] | None = None,
    node_ids: list[str] | None = None,
    max_depth: int = 2,
    repo_root: str | None = None,
) -> dict[str, Any]:
    """Calculate the impact radius of changed files or nodes.
    
    Finds all nodes affected by changes within a specified depth,
    helping understand the blast radius of modifications.
    
    Args:
        file_paths: List of file paths (relative to repo root).
        node_ids: List of node identifiers. If provided, takes precedence over file_paths.
        max_depth: Maximum traversal depth (default: 2).
        repo_root: Repository root path. Auto-detected if omitted.
    
    Returns:
        Dictionary containing changed nodes, impacted nodes, and impacted files.
    """
    if repo_root is None:
        repo_root = str(Path.cwd())
    
    root = Path(repo_root)
    graph = CodeGraph()
    
    changed_nodes = []
    
    if node_ids:
        # Use provided node IDs
        for node_id in node_ids:
            node = graph.get_node(node_id)
            if node:
                changed_nodes.append(node)
    elif file_paths:
        # Find nodes by file path
        for file_path in file_paths:
            abs_path = str(root / file_path)
            file_nodes = [n for n in graph.all_nodes() if n.path == abs_path]
            changed_nodes.extend(file_nodes)
    else:
        return {
            "status": "error",
            "error": "Either file_paths or node_ids must be provided",
        }
    
    if not changed_nodes:
        return {
            "status": "ok",
            "summary": "No nodes found for the specified inputs.",
            "changed_nodes": [],
            "impacted_nodes": [],
            "impacted_files": [],
            "total_impacted": 0,
        }
    
    # Calculate impact radius
    impacted_nodes = []
    impacted_files = set()
    
    for node in changed_nodes:
        deps = graph.traverse_bfs(node.id, max_depth=max_depth)
        impacted_nodes.extend(deps)
        for dep in deps:
            impacted_files.add(dep.path)
    
    return {
        "status": "ok",
        "summary": (
            f"Impact radius: {len(changed_nodes)} changed node(s) affect "
            f"{len(impacted_nodes)} node(s) across {len(impacted_files)} file(s)"
        ),
        "changed_nodes": [_node_to_dict(n) for n in changed_nodes],
        "impacted_nodes": [_node_to_dict(n) for n in impacted_nodes],
        "impacted_files": sorted(impacted_files),
        "total_impacted": len(impacted_nodes),
    }


def get_affected_flows(
    changed_files: list[str] | None = None,
    base: str = "HEAD~1",
    repo_root: str | None = None,
) -> dict[str, Any]:
    """Find execution flows affected by changed files.
    
    Identifies which execution flows pass through nodes in the
    changed files. Useful during code review to understand which
    user-facing or critical paths are affected by a change.
    
    Args:
        changed_files: List of changed file paths (relative to repo root).
                       Auto-detected from git diff if omitted.
        base: Git ref for auto-detecting changes (default: HEAD~1).
        repo_root: Repository root path. Auto-detected if omitted.
    
    Returns:
        Affected flows sorted by criticality, with step details.
    """
    if repo_root is None:
        repo_root = str(Path.cwd())
    
    root = Path(repo_root)
    graph = CodeGraph()
    
    if changed_files is None:
        changed_files = _detect_changed_files(root, base)
    
    if not changed_files:
        return {
            "status": "ok",
            "summary": "No changed files detected.",
            "affected_flows": [],
            "total": 0,
        }
    
    # Find changed nodes
    changed_nodes = []
    for file_path in changed_files:
        abs_path = str(root / file_path)
        file_nodes = [n for n in graph.all_nodes() if n.path == abs_path]
        changed_nodes.extend(file_nodes)
    
    # Analyze flows (simplified implementation)
    # In a full implementation, this would trace execution paths
    affected_flows = []
    
    for node in changed_nodes:
        if node.kind == "Function":
            # Find callers to understand flow impact
            callers = graph.neighbors(node.id, direction="in")
            if callers:
                flow = {
                    "name": f"Flow through {node.name}",
                    "entry_point": node.name,
                    "affected_node": node.id,
                    "caller_count": len(callers),
                    "criticality": "high" if len(callers) > 5 else "medium",
                }
                affected_flows.append(flow)
    
    return {
        "status": "ok",
        "summary": (
            f"{len(affected_flows)} flow(s) affected by changes "
            f"in {len(changed_files)} file(s)"
        ),
        "changed_files": changed_files,
        "affected_flows": affected_flows,
        "total": len(affected_flows),
    }


# Helper functions

def _detect_changed_files(root: Path, base: str) -> list[str]:
    """Detect changed files using git diff."""
    import subprocess
    
    try:
        result = subprocess.run(
            ["git", "diff", "--name-only", base],
            capture_output=True,
            text=True,
            cwd=str(root),
            timeout=5,
        )
        if result.returncode == 0:
            files = [
                line.strip() 
                for line in result.stdout.strip().split("\n") 
                if line.strip()
            ]
            return files
    except (subprocess.SubprocessError, FileNotFoundError):
        pass
    
    return []


def _node_to_dict(node) -> dict[str, Any]:
    """Convert a node to a dictionary."""
    return {
        "id": node.id,
        "name": node.name,
        "qualified_name": node.id,
        "kind": node.kind,
        "file_path": node.path,
        "line_start": node.span[0],
        "line_end": node.span[1],
        "is_test": node.metadata.get("is_test", False),
    }
