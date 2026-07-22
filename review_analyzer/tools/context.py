"""Context tools for minimal, token-efficient code analysis workflows."""

from __future__ import annotations

from typing import Any

from review_analyzer.graph import CodeGraph


def get_minimal_context(
    graph: CodeGraph,
    task: str = "",
) -> dict[str, Any]:
    """Return minimal context needed to start a task (~100 tokens).
    
    Combines graph stats, top communities, and suggested next tools
    into an ultra-compact response.
    
    Args:
        graph: CodeGraph instance to analyze
        task: Natural language description of the task
              (e.g., "review PR #42", "debug login timeout")
    
    Returns:
        Compact dictionary with graph summary and tool suggestions
    """
    try:
        # Basic graph stats
        nodes = graph.all_nodes()
        edges = graph.all_edges()
        
        # Count by file
        files = set(n.path for n in nodes if n.kind != "File")
        
        summary = f"{len(nodes)} nodes, {len(edges)} edges across {len(files)} files."
        
        # Suggest tools based on task keywords
        task_lower = task.lower()
        if any(w in task_lower for w in ("review", "pr", "merge", "diff")):
            suggestions = ["detect_changes", "get_affected_flows", "get_review_context"]
        elif any(w in task_lower for w in ("debug", "bug", "error", "fix")):
            suggestions = ["semantic_search_nodes", "query_graph", "get_flow"]
        elif any(w in task_lower for w in ("refactor", "rename", "dead", "clean")):
            suggestions = ["refactor", "find_large_functions", "get_architecture_overview"]
        elif any(w in task_lower for w in ("onboard", "understand", "explore", "arch")):
            suggestions = ["get_architecture_overview", "list_communities", "list_flows"]
        else:
            suggestions = ["detect_changes", "semantic_search_nodes", "get_architecture_overview"]
        
        return {
            "status": "ok",
            "summary": summary,
            "next_tool_suggestions": suggestions,
        }
    except Exception as exc:
        return {
            "status": "error",
            "error": str(exc),
        }
