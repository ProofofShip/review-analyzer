"""In-memory knowledge graph for code structure.

Stores code entities as nodes (File, Class, Function, Type, Test) and
relationships as edges (CALLS, IMPORTS_FROM, INHERITS, IMPLEMENTS, CONTAINS, etc.).
Provides basic graph operations and JSON serialization.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Optional

from review_analyzer.parser import EdgeInfo, NodeInfo


@dataclass
class Node:
    """Graph node representing a code entity.
    
    Attributes:
        id: Unique node identifier (qualified name)
        kind: Node type (File, Class, Function, Type, Test, Import)
        name: Entity name
        path: Source file path
        span: (line_start, line_end) tuple
        metadata: Additional node attributes (language, params, return_type, etc.)
    """
    id: str
    kind: str
    name: str
    path: str
    span: tuple[int, int]
    metadata: dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> dict[str, Any]:
        """Convert node to JSON-serializable dictionary."""
        return {
            "id": self.id,
            "kind": self.kind,
            "name": self.name,
            "path": self.path,
            "span": list(self.span),
            "metadata": self.metadata,
        }
    
    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Node:
        """Create node from dictionary."""
        return cls(
            id=data["id"],
            kind=data["kind"],
            name=data["name"],
            path=data["path"],
            span=tuple(data["span"]),
            metadata=data.get("metadata", {}),
        )
    
    @classmethod
    def from_node_info(cls, node_info: NodeInfo, qualified_name: str) -> Node:
        """Create Node from parser NodeInfo.
        
        Args:
            node_info: Parser output
            qualified_name: Fully qualified node identifier
        
        Returns:
            Node instance
        """
        metadata = {
            "language": node_info.language,
            "parent_name": node_info.parent_name,
            "params": node_info.params,
            "return_type": node_info.return_type,
            "modifiers": node_info.modifiers,
            "is_test": node_info.is_test,
        }
        metadata.update(node_info.extra)
        
        return cls(
            id=qualified_name,
            kind=node_info.kind,
            name=node_info.name,
            path=node_info.file_path,
            span=(node_info.line_start, node_info.line_end),
            metadata=metadata,
        )


@dataclass
class Edge:
    """Graph edge representing a relationship between nodes.
    
    Attributes:
        id: Unique edge identifier (auto-generated)
        kind: Edge type (CALLS, IMPORTS_FROM, INHERITS, IMPLEMENTS, CONTAINS, etc.)
        source: Source node identifier
        target: Target node identifier
        path: Source file path where relationship occurs
        line: Line number of the relationship
        metadata: Additional edge attributes
    """
    id: str
    kind: str
    source: str
    target: str
    path: str
    line: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> dict[str, Any]:
        """Convert edge to JSON-serializable dictionary."""
        return {
            "id": self.id,
            "kind": self.kind,
            "source": self.source,
            "target": self.target,
            "path": self.path,
            "line": self.line,
            "metadata": self.metadata,
        }
    
    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Edge:
        """Create edge from dictionary."""
        return cls(
            id=data["id"],
            kind=data["kind"],
            source=data["source"],
            target=data["target"],
            path=data["path"],
            line=data.get("line", 0),
            metadata=data.get("metadata", {}),
        )
    
    @classmethod
    def from_edge_info(cls, edge_info: EdgeInfo, edge_id: str) -> Edge:
        """Create Edge from parser EdgeInfo.
        
        Args:
            edge_info: Parser output
            edge_id: Unique edge identifier
        
        Returns:
            Edge instance
        """
        return cls(
            id=edge_id,
            kind=edge_info.edge_type,
            source=edge_info.source,
            target=edge_info.target,
            path=edge_info.file_path,
            line=edge_info.line,
            metadata=edge_info.extra.copy(),
        )


class CodeGraph:
    """In-memory directed graph for code structure.
    
    Maintains nodes (code entities) and edges (relationships) with
    efficient lookup by ID and adjacency queries.
    """
    
    def __init__(self) -> None:
        """Initialize an empty graph."""
        self._nodes: dict[str, Node] = {}
        self._edges: dict[str, Edge] = {}
        self._outgoing: dict[str, set[str]] = {}  # node_id -> set of edge_ids
        self._incoming: dict[str, set[str]] = {}  # node_id -> set of edge_ids
        self._next_edge_id = 0
    
    def add_node(self, node: Node) -> None:
        """Add or update a node in the graph.
        
        Args:
            node: Node to add
        """
        self._nodes[node.id] = node
        if node.id not in self._outgoing:
            self._outgoing[node.id] = set()
        if node.id not in self._incoming:
            self._incoming[node.id] = set()
    
    def add_edge(
        self,
        source: str,
        target: str,
        kind: str,
        path: str,
        line: int = 0,
        metadata: Optional[dict[str, Any]] = None,
    ) -> Edge:
        """Add an edge between two nodes.
        
        Args:
            source: Source node ID
            target: Target node ID
            kind: Edge type
            path: Source file path
            line: Line number
            metadata: Additional edge attributes
        
        Returns:
            Created Edge instance
        """
        edge_id = f"e{self._next_edge_id}"
        self._next_edge_id += 1
        
        edge = Edge(
            id=edge_id,
            kind=kind,
            source=source,
            target=target,
            path=path,
            line=line,
            metadata=metadata or {},
        )
        
        self._edges[edge_id] = edge
        self._outgoing.setdefault(source, set()).add(edge_id)
        self._incoming.setdefault(target, set()).add(edge_id)
        
        return edge
    
    def get_node(self, node_id: str) -> Optional[Node]:
        """Get a node by ID.
        
        Args:
            node_id: Node identifier
        
        Returns:
            Node instance or None if not found
        """
        return self._nodes.get(node_id)
    
    def get_edge(self, edge_id: str) -> Optional[Edge]:
        """Get an edge by ID.
        
        Args:
            edge_id: Edge identifier
        
        Returns:
            Edge instance or None if not found
        """
        return self._edges.get(edge_id)
    
    def neighbors(self, node_id: str, direction: str = "out") -> list[Node]:
        """Get neighboring nodes.
        
        Args:
            node_id: Source node ID
            direction: "out" for outgoing neighbors, "in" for incoming neighbors
        
        Returns:
            List of neighbor Node instances
        """
        if direction == "out":
            edge_ids = self._outgoing.get(node_id, set())
            neighbor_ids = {self._edges[eid].target for eid in edge_ids if eid in self._edges}
        elif direction == "in":
            edge_ids = self._incoming.get(node_id, set())
            neighbor_ids = {self._edges[eid].source for eid in edge_ids if eid in self._edges}
        else:
            raise ValueError(f"Invalid direction: {direction}. Use 'out' or 'in'.")
        
        return [self._nodes[nid] for nid in neighbor_ids if nid in self._nodes]
    
    def get_edges_from(self, node_id: str, kind: Optional[str] = None) -> list[Edge]:
        """Get all edges originating from a node.
        
        Args:
            node_id: Source node ID
            kind: Optional edge kind filter
        
        Returns:
            List of Edge instances
        """
        edge_ids = self._outgoing.get(node_id, set())
        edges = [self._edges[eid] for eid in edge_ids if eid in self._edges]
        
        if kind:
            edges = [e for e in edges if e.kind == kind]
        
        return edges
    
    def get_edges_to(self, node_id: str, kind: Optional[str] = None) -> list[Edge]:
        """Get all edges pointing to a node.
        
        Args:
            node_id: Target node ID
            kind: Optional edge kind filter
        
        Returns:
            List of Edge instances
        """
        edge_ids = self._incoming.get(node_id, set())
        edges = [self._edges[eid] for eid in edge_ids if eid in self._edges]
        
        if kind:
            edges = [e for e in edges if e.kind == kind]
        
        return edges
    
    def traverse_dfs(
        self,
        start: str,
        max_depth: int = -1,
        edge_filter: Optional[set[str]] = None,
    ) -> list[Node]:
        """Depth-first traversal from a starting node.
        
        Args:
            start: Starting node ID
            max_depth: Maximum depth (-1 for unlimited)
            edge_filter: Optional set of edge kinds to follow
        
        Returns:
            List of visited Node instances in DFS order
        """
        visited = set()
        result = []
        
        def dfs(node_id: str, depth: int) -> None:
            if node_id in visited:
                return
            if max_depth >= 0 and depth > max_depth:
                return
            if node_id not in self._nodes:
                return
            
            visited.add(node_id)
            result.append(self._nodes[node_id])
            
            for edge_id in self._outgoing.get(node_id, set()):
                edge = self._edges.get(edge_id)
                if edge and (not edge_filter or edge.kind in edge_filter):
                    dfs(edge.target, depth + 1)
        
        dfs(start, 0)
        return result
    
    def traverse_bfs(
        self,
        start: str,
        max_depth: int = -1,
        edge_filter: Optional[set[str]] = None,
    ) -> list[Node]:
        """Breadth-first traversal from a starting node.
        
        Args:
            start: Starting node ID
            max_depth: Maximum depth (-1 for unlimited)
            edge_filter: Optional set of edge kinds to follow
        
        Returns:
            List of visited Node instances in BFS order
        """
        if start not in self._nodes:
            return []
        
        visited = {start}
        result = [self._nodes[start]]
        queue = [(start, 0)]
        
        while queue:
            node_id, depth = queue.pop(0)
            
            if max_depth >= 0 and depth >= max_depth:
                continue
            
            for edge_id in self._outgoing.get(node_id, set()):
                edge = self._edges.get(edge_id)
                if edge and edge.target not in visited:
                    if not edge_filter or edge.kind in edge_filter:
                        visited.add(edge.target)
                        if edge.target in self._nodes:
                            result.append(self._nodes[edge.target])
                            queue.append((edge.target, depth + 1))
        
        return result
    
    def remove_node(self, node_id: str) -> None:
        """Remove a node and all connected edges.
        
        Args:
            node_id: Node identifier
        """
        if node_id not in self._nodes:
            return
        
        # Remove all edges connected to this node
        outgoing_edges = self._outgoing.get(node_id, set()).copy()
        incoming_edges = self._incoming.get(node_id, set()).copy()
        
        for edge_id in outgoing_edges | incoming_edges:
            self.remove_edge(edge_id)
        
        del self._nodes[node_id]
        self._outgoing.pop(node_id, None)
        self._incoming.pop(node_id, None)
    
    def remove_edge(self, edge_id: str) -> None:
        """Remove an edge from the graph.
        
        Args:
            edge_id: Edge identifier
        """
        edge = self._edges.get(edge_id)
        if not edge:
            return
        
        self._outgoing.get(edge.source, set()).discard(edge_id)
        self._incoming.get(edge.target, set()).discard(edge_id)
        del self._edges[edge_id]
    
    def clear(self) -> None:
        """Remove all nodes and edges from the graph."""
        self._nodes.clear()
        self._edges.clear()
        self._outgoing.clear()
        self._incoming.clear()
        self._next_edge_id = 0
    
    def node_count(self) -> int:
        """Get the number of nodes in the graph."""
        return len(self._nodes)
    
    def edge_count(self) -> int:
        """Get the number of edges in the graph."""
        return len(self._edges)
    
    def all_nodes(self) -> list[Node]:
        """Get all nodes in the graph."""
        return list(self._nodes.values())
    
    def all_edges(self) -> list[Edge]:
        """Get all edges in the graph."""
        return list(self._edges.values())
    
    def to_dict(self) -> dict[str, Any]:
        """Serialize graph to JSON-friendly dictionary.
        
        Returns:
            Dictionary with nodes and edges
        """
        return {
            "nodes": [node.to_dict() for node in self._nodes.values()],
            "edges": [edge.to_dict() for edge in self._edges.values()],
        }
    
    def to_json(self, indent: Optional[int] = None) -> str:
        """Serialize graph to JSON string.
        
        Args:
            indent: JSON indentation level (None for compact)
        
        Returns:
            JSON string
        """
        return json.dumps(self.to_dict(), indent=indent)
    
    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> CodeGraph:
        """Deserialize graph from dictionary.
        
        Args:
            data: Dictionary with nodes and edges
        
        Returns:
            CodeGraph instance
        """
        graph = cls()
        
        for node_data in data.get("nodes", []):
            node = Node.from_dict(node_data)
            graph.add_node(node)
        
        for edge_data in data.get("edges", []):
            edge = Edge.from_dict(edge_data)
            graph._edges[edge.id] = edge
            graph._outgoing.setdefault(edge.source, set()).add(edge.id)
            graph._incoming.setdefault(edge.target, set()).add(edge.id)
            
            # Update edge ID counter
            if edge.id.startswith("e"):
                try:
                    edge_num = int(edge.id[1:])
                    graph._next_edge_id = max(graph._next_edge_id, edge_num + 1)
                except ValueError:
                    pass
        
        return graph
    
    @classmethod
    def from_json(cls, json_str: str) -> CodeGraph:
        """Deserialize graph from JSON string.
        
        Args:
            json_str: JSON string
        
        Returns:
            CodeGraph instance
        """
        data = json.loads(json_str)
        return cls.from_dict(data)
