"""MCP server entry point for Review Analyzer.

Run as: review-analyzer serve
Communicates via stdio (standard MCP transport).
"""

from __future__ import annotations

import asyncio
import logging
import sys
from pathlib import Path
from typing import Optional

from fastmcp import FastMCP

logger = logging.getLogger(__name__)

# Global default repository root for tool calls
_default_repo_root: str | None = None


def _resolve_repo_root(repo_root: Optional[str]) -> Optional[str]:
    """Resolve repo_root for a tool call.

    Order of precedence:
    1. Explicit repo_root passed by the MCP client (highest).
    2. --repo CLI flag passed to review-analyzer serve (captured in _default_repo_root).
    3. None — the underlying implementation will fall back to the server's cwd.

    Args:
        repo_root: Optional repository root path from MCP client.

    Returns:
        Resolved repository root path or None.
    """
    return repo_root if repo_root else _default_repo_root


mcp = FastMCP(
    "review-analyzer",
    instructions=(
        "Structural code review analysis using AST-based knowledge graphs. "
        "Parses your codebase with Tree-sitter, builds a structural graph, "
        "and provides smart query and search capabilities."
    ),
)


@mcp.tool()
def query_graph_tool(
    pattern: str,
    node_id: Optional[str] = None,
    repo_root: Optional[str] = None,
) -> dict:
    """Query the code graph for relationships.

    Supported patterns:
    - callers_of: Find functions that call the specified node
    - callees_of: Find functions called by the specified node
    - imports_of: Find modules imported by the specified node
    - importers_of: Find modules that import the specified node
    - tests_for: Find test files/functions related to the specified node

    Args:
        pattern: Query pattern (callers_of, callees_of, imports_of, importers_of, tests_for).
        node_id: Target node identifier (function/class/module name).
        repo_root: Repository root path. Auto-detected if omitted.

    Returns:
        Dictionary with query results including matched nodes and relationships.
    """
    from review_analyzer.graph import CodeGraph
    from review_analyzer.tools import query

    root = _resolve_repo_root(repo_root)
    
    # For now, return a placeholder indicating graph needs to be built
    # In a full implementation, this would load the graph from persistent storage
    graph = CodeGraph()

    if pattern == "callers_of":
        return query.callers_of(graph=graph, target=node_id or "")
    elif pattern == "callees_of":
        return query.callees_of(graph=graph, target=node_id or "")
    elif pattern == "imports_of":
        return query.imports_of(graph=graph, target=node_id or "")
    elif pattern == "importers_of":
        return query.importers_of(graph=graph, target=node_id or "")
    elif pattern == "tests_for":
        return query.tests_for(graph=graph, target=node_id or "")
    else:
        return {
            "error": f"Unknown pattern: {pattern}",
            "supported_patterns": ["callers_of", "callees_of", "imports_of", "importers_of", "tests_for"],
        }


@mcp.tool()
def semantic_search_nodes_tool(
    query: str,
    limit: int = 10,
    repo_root: Optional[str] = None,
) -> dict:
    """Search for nodes by name or keyword.

    Performs a text-based search across function names, class names,
    and module names in the code graph.

    Args:
        query: Search query string (function/class/module name or keyword).
        limit: Maximum number of results to return (default: 10).
        repo_root: Repository root path. Auto-detected if omitted.

    Returns:
        Dictionary with search results including matched nodes and metadata.
    """
    from review_analyzer.graph import CodeGraph
    from review_analyzer.search import search_nodes_by_name

    root = _resolve_repo_root(repo_root)
    
    # For now, return a placeholder indicating graph needs to be built
    graph = CodeGraph()
    
    results = search_nodes_by_name(graph=graph, query=query, limit=limit)
    return {
        "status": "ok",
        "query": query,
        "result_count": len(results),
        "results": results,
    }


@mcp.tool()
def detect_changes_tool(
    base: str = "HEAD~1",
    repo_root: Optional[str] = None,
) -> dict:
    """Detect code changes and analyze their impact.

    Compares the current state against a base git reference and
    identifies changed files, functions, and classes.

    Args:
        base: Git ref to diff against (default: HEAD~1).
        repo_root: Repository root path. Auto-detected if omitted.

    Returns:
        Dictionary with detected changes and risk assessment.
    """
    from review_analyzer.tools import review

    root = _resolve_repo_root(repo_root)
    return review.detect_changes(base=base, repo_root=root)


@mcp.tool()
def get_review_context_tool(
    changed_files: Optional[list[str]] = None,
    repo_root: Optional[str] = None,
) -> dict:
    """Get review context for changed files.

    Retrieves relevant code snippets and metadata for files that have changed,
    providing context needed for code review.

    Args:
        changed_files: List of file paths that have changed. If None, detects from git.
        repo_root: Repository root path. Auto-detected if omitted.

    Returns:
        Dictionary with review context including file contents and metadata.
    """
    from review_analyzer.tools import review

    root = _resolve_repo_root(repo_root)
    return review.get_review_context(changed_files=changed_files, repo_root=root)


@mcp.tool()
def get_impact_radius_tool(
    node_id: str,
    max_depth: int = 3,
    repo_root: Optional[str] = None,
) -> dict:
    """Get the impact radius of a code change.

    Analyzes how changes to a specific node (function/class) would
    propagate through the codebase via call relationships.

    Args:
        node_id: Target node identifier (function/class name).
        max_depth: Maximum depth to traverse (default: 3).
        repo_root: Repository root path. Auto-detected if omitted.

    Returns:
        Dictionary with impact analysis including affected nodes.
    """
    from review_analyzer.tools import analysis_tools

    root = _resolve_repo_root(repo_root)
    return analysis_tools.get_impact_radius(node_id=node_id, max_depth=max_depth, repo_root=root)


@mcp.tool()
def get_affected_flows_tool(
    changed_nodes: Optional[list[str]] = None,
    repo_root: Optional[str] = None,
) -> dict:
    """Get execution flows affected by changes.

    Identifies execution paths through the codebase that include
    any of the changed nodes.

    Args:
        changed_nodes: List of changed node identifiers. If None, detects from git.
        repo_root: Repository root path. Auto-detected if omitted.

    Returns:
        Dictionary with affected execution flows.
    """
    from review_analyzer.tools import analysis_tools

    root = _resolve_repo_root(repo_root)
    return analysis_tools.get_affected_flows(changed_nodes=changed_nodes, repo_root=root)


@mcp.tool()
def get_architecture_overview_tool(
    repo_root: Optional[str] = None,
) -> dict:
    """Get high-level architecture overview of the codebase.

    Provides a structural summary including module organization,
    key components, and their relationships.

    Args:
        repo_root: Repository root path. Auto-detected if omitted.

    Returns:
        Dictionary with architecture overview and component summaries.
    """
    from review_analyzer.tools import community_tools

    root = _resolve_repo_root(repo_root)
    return community_tools.get_architecture_overview_tool(repo_root=root)


@mcp.tool()
def list_communities_tool(
    repo_root: Optional[str] = None,
) -> dict:
    """List detected code communities/clusters.

    Communities are groups of tightly coupled code entities
    (functions, classes, modules) that work together.

    Args:
        repo_root: Repository root path. Auto-detected if omitted.

    Returns:
        Dictionary with list of communities and their members.
    """
    from review_analyzer.tools import community_tools

    root = _resolve_repo_root(repo_root)
    return community_tools.list_communities_tool(repo_root=root)


@mcp.tool()
def plan_rename_tool(
    old_name: str,
    new_name: str,
    repo_root: Optional[str] = None,
) -> dict:
    """Plan a refactoring rename operation.

    Identifies all locations where a symbol is used and provides
    a plan for safely renaming it.

    Args:
        old_name: Current symbol name.
        new_name: Desired new symbol name.
        repo_root: Repository root path. Auto-detected if omitted.

    Returns:
        Dictionary with rename plan including affected locations.
    """
    from review_analyzer.tools import refactor_tools

    root = _resolve_repo_root(repo_root)
    return refactor_tools.plan_rename(old_name=old_name, new_name=new_name, repo_root=root)


@mcp.tool()
def find_dead_code_tool(
    repo_root: Optional[str] = None,
) -> dict:
    """Find potentially unused code (dead code).

    Identifies functions and classes that appear to have no callers
    or references in the codebase.

    Args:
        repo_root: Repository root path. Auto-detected if omitted.

    Returns:
        Dictionary with list of potentially dead code entities.
    """
    from review_analyzer.tools import refactor_tools

    root = _resolve_repo_root(repo_root)
    return refactor_tools.find_dead_code(repo_root=root)


def main(
    repo_root: str | None = None,
    *,
    transport: str = "stdio",
) -> None:
    """Run the MCP server.

    Args:
        repo_root: Default repository root for all tool calls.
        transport: Transport type ("stdio" only for now).
    """
    global _default_repo_root

    if repo_root:
        _default_repo_root = str(Path(repo_root).resolve())
    else:
        _default_repo_root = str(Path.cwd())

    if transport == "stdio":
        # Stdio MCP must keep stdout strictly JSON-RPC
        mcp.run(transport="stdio", show_banner=False)
    else:
        raise ValueError(f"unsupported transport: {transport!r}")


if __name__ == "__main__":
    main()
