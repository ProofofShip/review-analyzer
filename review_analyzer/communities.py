"""Community detection for code knowledge graphs.

Detects communities (clusters) of related code entities using the Leiden
algorithm (via igraph, optional) or file-based grouping as a fallback.
Communities help identify architectural modules and coupling patterns.
"""

from __future__ import annotations

import logging
import re
from collections import Counter, defaultdict
from typing import Any

from review_analyzer.graph import CodeGraph, Edge, Node

logger = logging.getLogger(__name__)

# Optional igraph import for Leiden algorithm
try:
    import igraph as ig  # type: ignore[import-untyped]
    IGRAPH_AVAILABLE = True
except ImportError:
    ig = None  # type: ignore[assignment]
    IGRAPH_AVAILABLE = False

# Edge weight mapping for community detection
EDGE_WEIGHTS: dict[str, float] = {
    "CALLS": 1.0,
    "IMPORTS_FROM": 0.5,
    "INHERITS": 0.8,
    "IMPLEMENTS": 0.7,
    "CONTAINS": 0.3,
    "TESTED_BY": 0.4,
    "DEPENDS_ON": 0.6,
}

# Common words filtered from community names
_COMMON_WORDS = frozenset({
    "get", "set", "init", "new", "create", "update", "delete",
    "add", "remove", "make", "build", "from", "to", "for", "with",
    "the", "and", "test", "main", "run", "do", "is", "has",
    "of", "in", "at", "by", "this", "that", "all", "return",
})


def _extract_keywords(nodes: list[Node]) -> list[str]:
    """Extract meaningful keywords from node names."""
    words: Counter[str] = Counter()
    for node in nodes:
        # Split camelCase and snake_case
        parts = re.findall(r'[A-Z]?[a-z]+|[A-Z]+(?=[A-Z][a-z]|\b)|[0-9]+', node.name)
        parts += node.name.split('_')
        for part in parts:
            word = part.lower()
            if len(word) > 2 and word not in _COMMON_WORDS:
                words[word] += 1
    return [w for w, _ in words.most_common(3)]


def _generate_community_name(nodes: list[Node], comm_id: int) -> str:
    """Generate a meaningful name for a community.
    
    Uses the most common file prefix and keywords from node names.
    Falls back to community-{id} if no meaningful name can be generated.
    """
    if not nodes:
        return f"community-{comm_id}"
    
    # Find common file prefix
    paths = [n.path for n in nodes]
    if paths:
        prefix = paths[0].split('/')[0] if '/' in paths[0] else paths[0].split('.')[0]
    else:
        prefix = "code"
    
    # Get keywords
    keywords = _extract_keywords(nodes)
    if keywords:
        return f"{prefix}-{keywords[0]}"
    
    return f"{prefix}-{comm_id}"


def _compute_cohesion(
    member_ids: set[str],
    all_edges: list[Edge],
) -> float:
    """Compute community cohesion: internal_edges / (internal + external)."""
    internal = 0
    external = 0
    
    for edge in all_edges:
        src_in = edge.source in member_ids
        tgt_in = edge.target in member_ids
        
        if src_in and tgt_in:
            internal += 1
        elif src_in or tgt_in:
            external += 1
    
    total = internal + external
    return internal / total if total > 0 else 0.0


def _detect_file_based(
    graph: CodeGraph,
    min_size: int = 2,
) -> list[dict[str, Any]]:
    """Fallback community detection: group nodes by file path.
    
    Used when igraph is not available. Groups code entities by their
    source file, treating each file as a community.
    """
    file_groups: dict[str, list[Node]] = defaultdict(list)
    
    for node in graph.all_nodes():
        if node.kind != "File":  # Exclude File nodes
            file_groups[node.path].append(node)
    
    all_edges = graph.all_edges()
    communities = []
    
    for comm_id, (path, nodes) in enumerate(file_groups.items()):
        if len(nodes) < min_size:
            continue
        
        member_ids = {n.id for n in nodes}
        cohesion = _compute_cohesion(member_ids, all_edges)
        
        # Determine dominant language
        languages = [n.metadata.get("language", "unknown") for n in nodes]
        dominant_language = Counter(languages).most_common(1)[0][0] if languages else "unknown"
        
        communities.append({
            "id": comm_id,
            "name": _generate_community_name(nodes, comm_id),
            "size": len(nodes),
            "cohesion": cohesion,
            "dominant_language": dominant_language,
            "members": [n.id for n in nodes],
        })
    
    return communities


def _detect_leiden(
    graph: CodeGraph,
    min_size: int = 2,
    resolution: float = 1.0,
) -> list[dict[str, Any]]:
    """Detect communities using the Leiden algorithm via igraph.
    
    Builds an igraph from the code graph and applies the Leiden community
    detection algorithm. More sophisticated than file-based grouping.
    """
    if not IGRAPH_AVAILABLE or ig is None:
        raise ImportError("igraph is required for Leiden community detection")
    
    # Get nodes (exclude File nodes)
    nodes = [n for n in graph.all_nodes() if n.kind != "File"]
    if not nodes:
        return []
    
    # Build node index
    node_to_idx = {n.id: idx for idx, n in enumerate(nodes)}
    
    # Build edge list with weights
    edges = []
    weights = []
    all_edges = graph.all_edges()
    
    for edge in all_edges:
        if edge.source in node_to_idx and edge.target in node_to_idx:
            src_idx = node_to_idx[edge.source]
            tgt_idx = node_to_idx[edge.target]
            edges.append((src_idx, tgt_idx))
            weights.append(EDGE_WEIGHTS.get(edge.kind, 0.5))
    
    if not edges:
        # No edges, each node is its own community
        return _detect_file_based(graph, min_size)
    
    # Create igraph
    g = ig.Graph(n=len(nodes), edges=edges, directed=True)
    g.es["weight"] = weights
    
    # Run Leiden algorithm
    partition = g.community_leiden(
        weights="weight",
        resolution=resolution,
        objective_function="modularity",
    )
    
    # Group nodes by community
    comm_groups: dict[int, list[Node]] = defaultdict(list)
    for idx, comm_id in enumerate(partition.membership):
        comm_groups[comm_id].append(nodes[idx])
    
    # Build community dicts
    communities = []
    for comm_id, comm_nodes in comm_groups.items():
        if len(comm_nodes) < min_size:
            continue
        
        member_ids = {n.id for n in comm_nodes}
        cohesion = _compute_cohesion(member_ids, all_edges)
        
        languages = [n.metadata.get("language", "unknown") for n in comm_nodes]
        dominant_language = Counter(languages).most_common(1)[0][0] if languages else "unknown"
        
        communities.append({
            "id": comm_id,
            "name": _generate_community_name(comm_nodes, comm_id),
            "size": len(comm_nodes),
            "cohesion": cohesion,
            "dominant_language": dominant_language,
            "members": [n.id for n in comm_nodes],
        })
    
    return communities


def detect_communities(
    graph: CodeGraph,
    min_size: int = 2,
    method: str = "auto",
) -> list[dict[str, Any]]:
    """Detect communities in the code graph.
    
    Args:
        graph: CodeGraph instance to analyze
        min_size: Minimum community size (default: 2)
        method: Detection method - "auto" (use Leiden if available, else file-based),
                "leiden" (require igraph), or "file" (force file-based)
    
    Returns:
        List of community dictionaries with keys:
        - id: Community identifier
        - name: Human-readable community name
        - size: Number of nodes
        - cohesion: Internal vs external edge ratio (0.0 to 1.0)
        - dominant_language: Most common language in the community
        - members: List of node IDs
    """
    if method == "leiden" or (method == "auto" and IGRAPH_AVAILABLE):
        logger.info("Detecting communities with Leiden algorithm")
        return _detect_leiden(graph, min_size)
    else:
        if method == "leiden":
            logger.warning("igraph not available, falling back to file-based detection")
        logger.info("Detecting communities with file-based grouping")
        return _detect_file_based(graph, min_size)


def get_architecture_overview(
    graph: CodeGraph,
    communities: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Generate an architecture overview from community structure.
    
    Analyzes cross-community coupling and generates warnings for
    high coupling between communities.
    
    Args:
        graph: CodeGraph instance
        communities: Pre-computed communities (will detect if not provided)
    
    Returns:
        Dictionary with keys:
        - communities: List of communities
        - cross_community_edges: Edges between different communities
        - warnings: High-coupling warnings
    """
    if communities is None:
        communities = detect_communities(graph)
    
    # Build node -> community mapping
    node_to_comm: dict[str, int] = {}
    for comm in communities:
        comm_id = comm["id"]
        for node_id in comm["members"]:
            node_to_comm[node_id] = comm_id
    
    # Count cross-community edges
    cross_edges: list[dict[str, Any]] = []
    cross_counts: Counter[tuple[int, int]] = Counter()
    
    for edge in graph.all_edges():
        # Skip test edges (expected cross-community coupling)
        if edge.kind == "TESTED_BY":
            continue
        
        src_comm = node_to_comm.get(edge.source)
        tgt_comm = node_to_comm.get(edge.target)
        
        if src_comm is not None and tgt_comm is not None and src_comm != tgt_comm:
            pair = (min(src_comm, tgt_comm), max(src_comm, tgt_comm))
            cross_counts[pair] += 1
            cross_edges.append({
                "source_community": src_comm,
                "target_community": tgt_comm,
                "edge_kind": edge.kind,
                "source": edge.source,
                "target": edge.target,
            })
    
    # Generate warnings for high coupling
    warnings: list[str] = []
    comm_name_map = {c["id"]: c["name"] for c in communities}
    
    for (c1, c2), count in cross_counts.most_common():
        if count > 10:
            name1 = comm_name_map.get(c1, f"community-{c1}")
            name2 = comm_name_map.get(c2, f"community-{c2}")
            warnings.append(
                f"High coupling ({count} edges) between '{name1}' and '{name2}'"
            )
    
    return {
        "communities": communities,
        "cross_community_edges": cross_edges,
        "warnings": warnings,
    }
