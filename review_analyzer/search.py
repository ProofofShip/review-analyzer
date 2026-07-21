"""Simple search functionality for code graph nodes.

Provides name-based and keyword-based node lookup over the in-memory graph.
"""

from __future__ import annotations

from typing import Any, Optional

from review_analyzer.graph import CodeGraph, Node


def search_nodes_by_name(
    graph: CodeGraph,
    query: str,
    kind: Optional[str] = None,
    limit: int = 20,
) -> list[dict[str, Any]]:
    """Search nodes by name or qualified name substring match.
    
    Args:
        graph: CodeGraph instance to search
        query: Search string to match against node names
        kind: Optional filter by node kind (File, Class, Function, Type, Test)
        limit: Maximum results to return (default: 20)
    
    Returns:
        List of dicts with node metadata and relevance score
    """
    if not query or not query.strip():
        return []
    
    query_lower = query.strip().lower()
    results: list[tuple[Node, float]] = []
    
    for node in graph.all_nodes():
        # Apply kind filter
        if kind and node.kind != kind:
            continue
        
        name_lower = node.name.lower()
        id_lower = node.id.lower()
        
        # Exact match gets highest score
        if name_lower == query_lower or id_lower == query_lower:
            score = 3.0
        # Prefix match gets medium score
        elif name_lower.startswith(query_lower) or id_lower.startswith(query_lower):
            score = 2.0
        # Contains match gets lowest score
        elif query_lower in name_lower or query_lower in id_lower:
            score = 1.0
        else:
            continue
        
        results.append((node, score))
    
    # Sort by score descending, then by name for stability
    results.sort(key=lambda x: (-x[1], x[0].name))
    
    # Convert to dict format and apply limit
    output = []
    for node, score in results[:limit]:
        output.append({
            "name": node.name,
            "qualified_name": node.id,
            "kind": node.kind,
            "file_path": node.path,
            "line_start": node.span[0],
            "line_end": node.span[1],
            "score": round(score, 6),
        })
    
    return output


def search_nodes_by_keyword(
    graph: CodeGraph,
    keywords: list[str],
    kind: Optional[str] = None,
    limit: int = 20,
) -> list[dict[str, Any]]:
    """Search nodes by multiple keywords (AND logic).
    
    Each keyword must match independently in either the name or qualified name.
    
    Args:
        graph: CodeGraph instance to search
        keywords: List of keywords to match
        kind: Optional filter by node kind
        limit: Maximum results to return (default: 20)
    
    Returns:
        List of dicts with node metadata and relevance score
    """
    if not keywords:
        return []
    
    keywords_lower = [k.lower() for k in keywords if k.strip()]
    if not keywords_lower:
        return []
    
    results: list[tuple[Node, float]] = []
    
    for node in graph.all_nodes():
        # Apply kind filter
        if kind and node.kind != kind:
            continue
        
        name_lower = node.name.lower()
        id_lower = node.id.lower()
        searchable = f"{name_lower} {id_lower}"
        
        # Check if all keywords match
        matches = sum(1 for kw in keywords_lower if kw in searchable)
        if matches != len(keywords_lower):
            continue
        
        # Score based on how many keywords appear in the name
        name_matches = sum(1 for kw in keywords_lower if kw in name_lower)
        score = 1.0 + (name_matches * 0.5)
        
        results.append((node, score))
    
    # Sort by score descending
    results.sort(key=lambda x: (-x[1], x[0].name))
    
    # Convert to dict format and apply limit
    output = []
    for node, score in results[:limit]:
        output.append({
            "name": node.name,
            "qualified_name": node.id,
            "kind": node.kind,
            "file_path": node.path,
            "line_start": node.span[0],
            "line_end": node.span[1],
            "score": round(score, 6),
        })
    
    return output
