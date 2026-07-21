"""Query helper functions for graph traversal patterns.

Provides convenience functions for common graph queries:
- callers_of: Find functions that call a target
- callees_of: Find functions called by a target
- imports_of: Find imports from a file/module
- importers_of: Find files that import a target
- tests_for: Find tests for a given function or class
"""

from __future__ import annotations

from typing import Any, Optional

from review_analyzer.graph import CodeGraph, Edge, Node


def callers_of(
    graph: CodeGraph,
    target: str,
    limit: int = 100,
) -> dict[str, Any]:
    """Find all functions that call a given function.
    
    Args:
        graph: CodeGraph instance
        target: Target node ID or name
        limit: Maximum results to return
    
    Returns:
        Dict with status, results list, and summary
    """
    # Find the target node
    target_node = graph.get_node(target)
    if not target_node:
        # Try searching by name
        from review_analyzer.search import search_nodes_by_name
        matches = search_nodes_by_name(graph, target, limit=5)
        if len(matches) == 1:
            target = matches[0]["qualified_name"]
            target_node = graph.get_node(target)
        elif len(matches) > 1:
            return {
                "status": "ambiguous",
                "summary": f"'{target}' matches {len(matches)} node(s). Use a qualified_name.",
                "candidates": matches,
            }
        else:
            return {
                "status": "not_found",
                "summary": f"No node found matching '{target}'.",
            }
    
    # Find all incoming CALLS edges
    callers = []
    edges_out = []
    
    if not target_node:
        return {
            "status": "not_found",
            "summary": f"No node found matching '{target}'.",
        }
    
    for edge in graph.get_edges_to(target_node.id, kind="CALLS"):
        caller = graph.get_node(edge.source)
        if caller and len(callers) < limit:
            callers.append({
                "name": caller.name,
                "qualified_name": caller.id,
                "kind": caller.kind,
                "file_path": caller.path,
                "line_start": caller.span[0],
                "line_end": caller.span[1],
            })
            edges_out.append({
                "id": edge.id,
                "kind": edge.kind,
                "source": edge.source,
                "target": edge.target,
            })
    
    return {
        "status": "ok",
        "pattern": "callers_of",
        "target": target,
        "summary": f"Found {len(callers)} caller(s) for '{target}'",
        "result_count": len(callers),
        "results": callers,
        "edges": edges_out,
    }


def callees_of(
    graph: CodeGraph,
    target: str,
    limit: int = 100,
) -> dict[str, Any]:
    """Find all functions called by a given function.
    
    Args:
        graph: CodeGraph instance
        target: Target node ID or name
        limit: Maximum results to return
    
    Returns:
        Dict with status, results list, and summary
    """
    # Find the target node
    target_node = graph.get_node(target)
    if not target_node:
        from review_analyzer.search import search_nodes_by_name
        matches = search_nodes_by_name(graph, target, limit=5)
        if len(matches) == 1:
            target = matches[0]["qualified_name"]
            target_node = graph.get_node(target)
        elif len(matches) > 1:
            return {
                "status": "ambiguous",
                "summary": f"'{target}' matches {len(matches)} node(s). Use a qualified_name.",
                "candidates": matches,
            }
        else:
            return {
                "status": "not_found",
                "summary": f"No node found matching '{target}'.",
            }
    
    # Find all outgoing CALLS edges
    callees = []
    edges_out = []
    
    if not target_node:
        return {
            "status": "not_found",
            "summary": f"No node found matching '{target}'.",
        }
    
    for edge in graph.get_edges_from(target_node.id, kind="CALLS"):
        callee = graph.get_node(edge.target)
        if len(callees) >= limit:
            break
        
        if callee:
            callees.append({
                "name": callee.name,
                "qualified_name": callee.id,
                "kind": callee.kind,
                "file_path": callee.path,
                "line_start": callee.span[0],
                "line_end": callee.span[1],
            })
        else:
            # External or unresolved call
            callees.append({
                "name": edge.target,
                "qualified_name": edge.target,
                "kind": "Function",
                "file_path": "",
                "line_start": 0,
                "line_end": 0,
            })
        
        edges_out.append({
            "id": edge.id,
            "kind": edge.kind,
            "source": edge.source,
            "target": edge.target,
        })
    
    return {
        "status": "ok",
        "pattern": "callees_of",
        "target": target,
        "summary": f"Found {len(callees)} callee(s) for '{target}'",
        "result_count": len(callees),
        "results": callees,
        "edges": edges_out,
    }


def imports_of(
    graph: CodeGraph,
    target: str,
    limit: int = 100,
) -> dict[str, Any]:
    """Find all imports from a given file or module.
    
    Args:
        graph: CodeGraph instance
        target: Target node ID or file path
        limit: Maximum results to return
    
    Returns:
        Dict with status, results list, and summary
    """
    # Find the target node
    target_node = graph.get_node(target)
    if not target_node:
        from review_analyzer.search import search_nodes_by_name
        matches = search_nodes_by_name(graph, target, limit=5)
        if len(matches) == 1:
            target = matches[0]["qualified_name"]
            target_node = graph.get_node(target)
        elif len(matches) > 1:
            return {
                "status": "ambiguous",
                "summary": f"'{target}' matches {len(matches)} node(s). Use a qualified_name.",
                "candidates": matches,
            }
        else:
            return {
                "status": "not_found",
                "summary": f"No node found matching '{target}'.",
            }
    
    # Find all outgoing IMPORTS_FROM edges
    imports = []
    edges_out = []
    
    if not target_node:
        return {
            "status": "not_found",
            "summary": f"No node found matching '{target}'.",
        }
    
    for edge in graph.get_edges_from(target_node.id, kind="IMPORTS_FROM"):
        if len(imports) >= limit:
            break
        
        imports.append({
            "import_target": edge.target,
        })
        edges_out.append({
            "id": edge.id,
            "kind": edge.kind,
            "source": edge.source,
            "target": edge.target,
        })
    
    return {
        "status": "ok",
        "pattern": "imports_of",
        "target": target,
        "summary": f"Found {len(imports)} import(s) from '{target}'",
        "result_count": len(imports),
        "results": imports,
        "edges": edges_out,
    }


def importers_of(
    graph: CodeGraph,
    target: str,
    limit: int = 100,
) -> dict[str, Any]:
    """Find all files that import a given file or module.
    
    Args:
        graph: CodeGraph instance
        target: Target node ID or file path
        limit: Maximum results to return
    
    Returns:
        Dict with status, results list, and summary
    """
    # Find the target node or use target as path
    target_node = graph.get_node(target)
    target_path = target_node.path if target_node else target
    
    # Find all incoming IMPORTS_FROM edges
    importers = []
    edges_out = []
    seen_importers = set()
    
    for edge in graph.all_edges():
        if edge.kind != "IMPORTS_FROM":
            continue
        
        # Match by target path or qualified name
        if edge.target == target or edge.target == target_path:
            if edge.source in seen_importers:
                continue
            
            seen_importers.add(edge.source)
            
            if len(importers) >= limit:
                break
            
            importers.append({
                "importer": edge.source,
                "file": edge.path,
            })
            edges_out.append({
                "id": edge.id,
                "kind": edge.kind,
                "source": edge.source,
                "target": edge.target,
            })
    
    return {
        "status": "ok",
        "pattern": "importers_of",
        "target": target,
        "summary": f"Found {len(importers)} importer(s) of '{target}'",
        "result_count": len(importers),
        "results": importers,
        "edges": edges_out,
    }


def tests_for(
    graph: CodeGraph,
    target: str,
    limit: int = 100,
) -> dict[str, Any]:
    """Find tests for a given function or class.
    
    Searches by naming convention (test_* or Test*) and is_test metadata.
    
    Args:
        graph: CodeGraph instance
        target: Target node ID or name
        limit: Maximum results to return
    
    Returns:
        Dict with status, results list, and summary
    """
    # Find the target node
    target_node = graph.get_node(target)
    if not target_node:
        from review_analyzer.search import search_nodes_by_name
        matches = search_nodes_by_name(graph, target, limit=5)
        if len(matches) == 1:
            target = matches[0]["qualified_name"]
            target_node = graph.get_node(target)
        elif len(matches) > 1:
            return {
                "status": "ambiguous",
                "summary": f"'{target}' matches {len(matches)} node(s). Use a qualified_name.",
                "candidates": matches,
            }
        else:
            return {
                "status": "not_found",
                "summary": f"No node found matching '{target}'.",
            }
    
    # Search for test nodes by naming convention
    from review_analyzer.search import search_nodes_by_name
    
    tests = []
    seen = set()
    
    if not target_node:
        return {
            "status": "not_found",
            "summary": f"No node found matching '{target}'.",
        }
    
    # Search for test_<name> and Test<name>
    test_patterns = [f"test_{target_node.name}", f"Test{target_node.name}"]
    
    for pattern in test_patterns:
        matches = search_nodes_by_name(graph, pattern, limit=limit)
        for match in matches:
            qn = match["qualified_name"]
            if qn in seen:
                continue
            
            node = graph.get_node(qn)
            if node and node.metadata.get("is_test", False):
                seen.add(qn)
                tests.append({
                    "name": node.name,
                    "qualified_name": node.id,
                    "kind": node.kind,
                    "file_path": node.path,
                    "line_start": node.span[0],
                    "line_end": node.span[1],
                    "indirect": False,
                })
                
                if len(tests) >= limit:
                    break
        
        if len(tests) >= limit:
            break
    
    return {
        "status": "ok",
        "pattern": "tests_for",
        "target": target,
        "summary": f"Found {len(tests)} test(s) for '{target}'",
        "result_count": len(tests),
        "results": tests,
    }
