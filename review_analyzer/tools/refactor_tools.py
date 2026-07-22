"""Tools for refactoring operations: rename planning and dead code detection."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from review_analyzer.graph import CodeGraph


def plan_rename(
    old_name: str,
    new_name: str,
    repo_root: str | None = None,
) -> dict[str, Any]:
    """Plan a symbol rename operation.
    
    Identifies all locations where a symbol would need to be renamed,
    including definitions, references, and cross-file usages.
    
    Args:
        old_name: Current symbol name or qualified name.
        new_name: Desired new symbol name.
        repo_root: Repository root path. Auto-detected if omitted.
    
    Returns:
        Dictionary containing the rename plan with affected locations.
    """
    if repo_root is None:
        repo_root = str(Path.cwd())
    
    root = Path(repo_root)
    graph = CodeGraph()
    
    # Find the node to rename
    target_node = graph.get_node(old_name)
    
    if not target_node:
        # Try fuzzy match by name
        candidates = [n for n in graph.all_nodes() if n.name == old_name]
        if len(candidates) == 1:
            target_node = candidates[0]
        elif len(candidates) > 1:
            return {
                "status": "error",
                "error": f"Ambiguous name '{old_name}'. Multiple matches found.",
                "candidates": [n.id for n in candidates],
            }
        else:
            return {
                "status": "error",
                "error": f"No node found matching '{old_name}'.",
            }
    
    # Find all references to this node
    references = []
    
    # Get incoming edges (callers, importers, etc.)
    incoming_edges = graph.get_edges_to(target_node.id)
    for edge in incoming_edges:
        references.append({
            "file_path": edge.path,
            "line": edge.line,
            "kind": edge.kind,
            "source": edge.source,
        })
    
    # Get outgoing edges (to find usage sites)
    outgoing_edges = graph.get_edges_from(target_node.id)
    
    edits = [
        {
            "file_path": target_node.path,
            "line": target_node.span[0],
            "old_text": old_name,
            "new_text": new_name,
            "kind": "definition",
        }
    ]
    
    for ref in references:
        edits.append({
            "file_path": ref["file_path"],
            "line": ref["line"],
            "old_text": old_name,
            "new_text": new_name,
            "kind": "reference",
        })
    
    return {
        "status": "ok",
        "summary": (
            f"Rename plan: {old_name} -> {new_name}. "
            f"{len(edits)} edit(s) required across {len(set(e['file_path'] for e in edits))} file(s)."
        ),
        "old_name": old_name,
        "new_name": new_name,
        "target_node": _node_to_dict(target_node),
        "edits": edits,
        "total_edits": len(edits),
    }


def find_dead_code(
    kind: str | None = None,
    file_pattern: str | None = None,
    repo_root: str | None = None,
) -> dict[str, Any]:
    """Find potentially dead code (unreferenced symbols).
    
    Identifies functions, classes, and other symbols that have no
    incoming references, suggesting they may be unused.
    
    Args:
        kind: Optional node kind filter (e.g., "Function", "Class").
        file_pattern: Optional file path substring filter.
        repo_root: Repository root path. Auto-detected if omitted.
    
    Returns:
        Dictionary containing list of dead code symbols.
    """
    if repo_root is None:
        repo_root = str(Path.cwd())
    
    root = Path(repo_root)
    graph = CodeGraph()
    
    dead_symbols = []
    
    for node in graph.all_nodes():
        # Apply filters
        if kind and node.kind != kind:
            continue
        
        if file_pattern and file_pattern not in node.path:
            continue
        
        # Skip test files
        if node.metadata.get("is_test", False):
            continue
        
        # Check for incoming references
        incoming_edges = graph.get_edges_to(node.id)
        
        # Consider unreferenced if no incoming edges
        if not incoming_edges and node.kind in ("Function", "Class", "Type"):
            dead_symbols.append({
                "name": node.name,
                "qualified_name": node.id,
                "kind": node.kind,
                "file_path": node.path,
                "line_start": node.span[0],
                "line_end": node.span[1],
            })
    
    return {
        "status": "ok",
        "summary": f"Found {len(dead_symbols)} potentially dead code symbol(s).",
        "dead_code": dead_symbols,
        "total": len(dead_symbols),
    }


def suggest_refactorings(
    repo_root: str | None = None,
) -> dict[str, Any]:
    """Generate refactoring suggestions based on graph analysis.
    
    Analyzes the codebase structure to suggest potential refactorings
    such as extracting common patterns, splitting large functions, etc.
    
    Args:
        repo_root: Repository root path. Auto-detected if omitted.
    
    Returns:
        Dictionary containing refactoring suggestions.
    """
    if repo_root is None:
        repo_root = str(Path.cwd())
    
    root = Path(repo_root)
    graph = CodeGraph()
    
    suggestions = []
    
    # Find large functions
    for node in graph.all_nodes():
        if node.kind == "Function":
            line_count = node.span[1] - node.span[0]
            if line_count > 100:
                suggestions.append({
                    "type": "split_function",
                    "priority": "medium",
                    "target": node.id,
                    "reason": f"Function has {line_count} lines (threshold: 100)",
                    "suggestion": f"Consider splitting {node.name} into smaller functions",
                })
    
    # Find highly connected nodes (potential god classes)
    for node in graph.all_nodes():
        if node.kind == "Class":
            outgoing = len(graph.get_edges_from(node.id))
            incoming = len(graph.get_edges_to(node.id))
            total_edges = outgoing + incoming
            
            if total_edges > 20:
                suggestions.append({
                    "type": "extract_class",
                    "priority": "high",
                    "target": node.id,
                    "reason": f"Class has {total_edges} connections (highly coupled)",
                    "suggestion": f"Consider extracting responsibilities from {node.name}",
                })
    
    return {
        "status": "ok",
        "summary": f"Generated {len(suggestions)} refactoring suggestion(s).",
        "suggestions": suggestions,
        "total": len(suggestions),
    }


# Helper functions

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
