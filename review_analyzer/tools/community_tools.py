"""MCP tools for community analysis and architecture overview."""

from __future__ import annotations

from typing import Any

from review_analyzer.communities import detect_communities, get_architecture_overview
from review_analyzer.graph import CodeGraph


def list_communities_tool(
    graph: CodeGraph,
    sort_by: str = "size",
    min_size: int = 0,
) -> dict[str, Any]:
    """List detected code communities in the codebase.
    
    Retrieves communities from the code graph. Each community represents
    a cluster of related code entities (functions, classes) detected via
    the Leiden algorithm or file-based grouping.
    
    Args:
        graph: CodeGraph instance to analyze
        sort_by: Sort column: "size", "cohesion", or "name"
        min_size: Minimum community size to include (default: 0)
    
    Returns:
        Dictionary with status, summary, and list of communities
    """
    try:
        communities = detect_communities(graph, min_size=min_size)
        
        # Sort communities
        if sort_by == "cohesion":
            communities.sort(key=lambda c: c["cohesion"], reverse=True)
        elif sort_by == "name":
            communities.sort(key=lambda c: c["name"])
        else:  # default: size
            communities.sort(key=lambda c: c["size"], reverse=True)
        
        return {
            "status": "ok",
            "summary": f"Found {len(communities)} communities",
            "communities": communities,
        }
    except Exception as exc:
        return {
            "status": "error",
            "error": str(exc),
        }


def get_community_tool(
    graph: CodeGraph,
    community_name: str | None = None,
    community_id: int | None = None,
) -> dict[str, Any]:
    """Get details of a single code community.
    
    Retrieves a community by its ID or by name match.
    
    Args:
        graph: CodeGraph instance
        community_name: Name to search for (partial match, ignored if community_id given)
        community_id: Community ID
    
    Returns:
        Dictionary with community details or not_found status
    """
    try:
        communities = detect_communities(graph)
        
        community: dict | None = None
        if community_id is not None:
            for c in communities:
                if c["id"] == community_id:
                    community = c
                    break
        elif community_name is not None:
            for c in communities:
                if community_name.lower() in c["name"].lower():
                    community = c
                    break
        
        if community is None:
            return {
                "status": "not_found",
                "summary": "No community found matching the given criteria.",
            }
        
        return {
            "status": "ok",
            "summary": (
                f"Community '{community['name']}': "
                f"{community['size']} nodes, "
                f"cohesion {community['cohesion']:.4f}"
            ),
            "community": community,
        }
    except Exception as exc:
        return {
            "status": "error",
            "error": str(exc),
        }


def get_architecture_overview_tool(
    graph: CodeGraph,
    detail_level: str = "minimal",
) -> dict[str, Any]:
    """Generate an architecture overview based on community structure.
    
    Builds a high-level view of the codebase architecture by analyzing
    community boundaries and cross-community coupling. Includes warnings
    for high coupling between communities.
    
    Args:
        graph: CodeGraph instance
        detail_level: "minimal" (aggregated edges) or "standard" (full detail)
    
    Returns:
        Architecture overview with communities, cross-community edges, and warnings
    """
    try:
        overview = get_architecture_overview(graph)
        
        if detail_level == "minimal":
            # Simplify output - just community summaries
            communities = [
                {
                    "id": c["id"],
                    "name": c["name"],
                    "size": c["size"],
                    "cohesion": c["cohesion"],
                    "dominant_language": c["dominant_language"],
                }
                for c in overview["communities"]
            ]
            overview["communities"] = communities
        
        n_communities = len(overview["communities"])
        n_cross = len(overview["cross_community_edges"])
        n_warnings = len(overview["warnings"])
        
        return {
            "status": "ok",
            "summary": (
                f"Architecture: {n_communities} communities, "
                f"{n_cross} cross-community edges, "
                f"{n_warnings} warning(s)"
            ),
            **overview,
        }
    except Exception as exc:
        return {
            "status": "error",
            "error": str(exc),
        }
