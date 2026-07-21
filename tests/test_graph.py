"""Tests for the graph model and CodeGraph class."""

import json
import unittest

from review_analyzer.graph import CodeGraph, Edge, Node
from review_analyzer.parser import EdgeInfo, NodeInfo


class TestNode(unittest.TestCase):
    """Test Node dataclass."""

    def test_node_creation(self):
        """Node can be created with required fields."""
        node = Node(
            id="/path/to/file.py::func",
            kind="Function",
            name="func",
            path="/path/to/file.py",
            span=(10, 20),
        )
        self.assertEqual(node.id, "/path/to/file.py::func")
        self.assertEqual(node.kind, "Function")
        self.assertEqual(node.name, "func")
        self.assertEqual(node.path, "/path/to/file.py")
        self.assertEqual(node.span, (10, 20))
        self.assertEqual(node.metadata, {})

    def test_node_with_metadata(self):
        """Node preserves metadata dictionary."""
        node = Node(
            id="MyClass",
            kind="Class",
            name="MyClass",
            path="/src/main.py",
            span=(5, 50),
            metadata={"language": "python", "modifiers": "public"},
        )
        self.assertEqual(node.metadata["language"], "python")
        self.assertEqual(node.metadata["modifiers"], "public")

    def test_node_to_dict(self):
        """Node serializes to dictionary."""
        node = Node(
            id="fn1",
            kind="Function",
            name="hello",
            path="/a.py",
            span=(1, 3),
            metadata={"language": "python"},
        )
        result = node.to_dict()
        self.assertEqual(result["id"], "fn1")
        self.assertEqual(result["kind"], "Function")
        self.assertEqual(result["name"], "hello")
        self.assertEqual(result["path"], "/a.py")
        self.assertEqual(result["span"], [1, 3])
        self.assertEqual(result["metadata"], {"language": "python"})

    def test_node_from_dict(self):
        """Node deserializes from dictionary."""
        data = {
            "id": "fn1",
            "kind": "Function",
            "name": "hello",
            "path": "/a.py",
            "span": [1, 3],
            "metadata": {"language": "python"},
        }
        node = Node.from_dict(data)
        self.assertEqual(node.id, "fn1")
        self.assertEqual(node.span, (1, 3))
        self.assertEqual(node.metadata["language"], "python")

    def test_node_roundtrip(self):
        """Node survives a to_dict/from_dict roundtrip."""
        original = Node(
            id="mod.Cls.method",
            kind="Function",
            name="method",
            path="/mod.py",
            span=(15, 25),
            metadata={"params": "self, x", "return_type": "int"},
        )
        restored = Node.from_dict(original.to_dict())
        self.assertEqual(original.id, restored.id)
        self.assertEqual(original.kind, restored.kind)
        self.assertEqual(original.name, restored.name)
        self.assertEqual(original.path, restored.path)
        self.assertEqual(original.span, restored.span)
        self.assertEqual(original.metadata, restored.metadata)

    def test_node_from_dict_missing_metadata(self):
        """from_dict tolerates missing metadata key."""
        data = {
            "id": "x",
            "kind": "File",
            "name": "x.py",
            "path": "/x.py",
            "span": [1, 100],
        }
        node = Node.from_dict(data)
        self.assertEqual(node.metadata, {})

    def test_node_from_node_info(self):
        """Node can be created from parser NodeInfo."""
        info = NodeInfo(
            kind="Function",
            name="my_func",
            file_path="/src/lib.py",
            line_start=10,
            line_end=20,
            language="python",
            parent_name="MyClass",
            params="self, arg",
            return_type="str",
        )
        node = Node.from_node_info(info, "/src/lib.py::MyClass.my_func")
        self.assertEqual(node.id, "/src/lib.py::MyClass.my_func")
        self.assertEqual(node.kind, "Function")
        self.assertEqual(node.name, "my_func")
        self.assertEqual(node.path, "/src/lib.py")
        self.assertEqual(node.span, (10, 20))
        self.assertEqual(node.metadata["language"], "python")
        self.assertEqual(node.metadata["parent_name"], "MyClass")
        self.assertEqual(node.metadata["params"], "self, arg")
        self.assertEqual(node.metadata["return_type"], "str")

    def test_node_from_node_info_merges_extra(self):
        """from_node_info merges NodeInfo.extra into metadata."""
        info = NodeInfo(
            kind="Class",
            name="Foo",
            file_path="/a.py",
            line_start=1,
            line_end=10,
            language="python",
            extra={"custom_flag": True},
        )
        node = Node.from_node_info(info, "/a.py::Foo")
        self.assertTrue(node.metadata["custom_flag"])
        self.assertEqual(node.metadata["language"], "python")


class TestEdge(unittest.TestCase):
    """Test Edge dataclass."""

    def test_edge_creation(self):
        """Edge can be created with required fields."""
        edge = Edge(
            id="e1",
            kind="CALLS",
            source="/a.py::foo",
            target="/a.py::bar",
            path="/a.py",
            line=10,
        )
        self.assertEqual(edge.id, "e1")
        self.assertEqual(edge.kind, "CALLS")
        self.assertEqual(edge.source, "/a.py::foo")
        self.assertEqual(edge.target, "/a.py::bar")
        self.assertEqual(edge.line, 10)
        self.assertEqual(edge.metadata, {})

    def test_edge_to_dict(self):
        """Edge serializes to dictionary."""
        edge = Edge(
            id="e0",
            kind="IMPORTS_FROM",
            source="/a.py",
            target="/b.py",
            path="/a.py",
            line=1,
            metadata={"symbol": "helper"},
        )
        result = edge.to_dict()
        self.assertEqual(result["id"], "e0")
        self.assertEqual(result["kind"], "IMPORTS_FROM")
        self.assertEqual(result["source"], "/a.py")
        self.assertEqual(result["target"], "/b.py")
        self.assertEqual(result["metadata"], {"symbol": "helper"})

    def test_edge_from_dict(self):
        """Edge deserializes from dictionary."""
        data = {
            "id": "e2",
            "kind": "CONTAINS",
            "source": "/mod.py",
            "target": "/mod.py::Cls",
            "path": "/mod.py",
            "line": 5,
            "metadata": {"nested": False},
        }
        edge = Edge.from_dict(data)
        self.assertEqual(edge.id, "e2")
        self.assertEqual(edge.kind, "CONTAINS")
        self.assertEqual(edge.metadata["nested"], False)

    def test_edge_from_dict_defaults(self):
        """from_dict applies defaults for missing optional fields."""
        data = {
            "id": "e3",
            "kind": "INHERITS",
            "source": "A",
            "target": "B",
            "path": "/a.py",
        }
        edge = Edge.from_dict(data)
        self.assertEqual(edge.line, 0)
        self.assertEqual(edge.metadata, {})

    def test_edge_roundtrip(self):
        """Edge survives a to_dict/from_dict roundtrip."""
        original = Edge(
            id="e5",
            kind="CALLS",
            source="a",
            target="b",
            path="/a.py",
            line=42,
            metadata={"confidence": 0.9},
        )
        restored = Edge.from_dict(original.to_dict())
        self.assertEqual(original.id, restored.id)
        self.assertEqual(original.kind, restored.kind)
        self.assertEqual(original.source, restored.source)
        self.assertEqual(original.target, restored.target)
        self.assertEqual(original.line, restored.line)
        self.assertEqual(original.metadata, restored.metadata)

    def test_edge_from_edge_info(self):
        """Edge can be created from parser EdgeInfo."""
        info = EdgeInfo(
            edge_type="CALLS",
            source="/a.py::foo",
            target="/a.py::bar",
            file_path="/a.py",
            line=15,
            extra={"note": "direct call"},
        )
        edge = Edge.from_edge_info(info, "e10")
        self.assertEqual(edge.id, "e10")
        self.assertEqual(edge.kind, "CALLS")
        self.assertEqual(edge.source, "/a.py::foo")
        self.assertEqual(edge.target, "/a.py::bar")
        self.assertEqual(edge.line, 15)
        self.assertEqual(edge.metadata["note"], "direct call")


class TestCodeGraphAddAndLookup(unittest.TestCase):
    """Test CodeGraph node/edge add and lookup operations."""

    def setUp(self):
        self.graph = CodeGraph()

    def test_empty_graph(self):
        """A new graph has no nodes or edges."""
        self.assertEqual(self.graph.node_count(), 0)
        self.assertEqual(self.graph.edge_count(), 0)
        self.assertEqual(self.graph.all_nodes(), [])
        self.assertEqual(self.graph.all_edges(), [])

    def test_add_node(self):
        """Adding a node increases node count and stores it by id."""
        node = Node(id="a", kind="File", name="a.py", path="/a.py", span=(1, 10))
        self.graph.add_node(node)
        self.assertEqual(self.graph.node_count(), 1)
        self.assertIs(self.graph.get_node("a"), node)

    def test_add_node_updates_existing(self):
        """Re-adding a node with the same id overwrites the entry."""
        n1 = Node(id="a", kind="File", name="a.py", path="/a.py", span=(1, 10))
        n2 = Node(id="a", kind="File", name="a.py", path="/a.py", span=(1, 20))
        self.graph.add_node(n1)
        self.graph.add_node(n2)
        self.assertEqual(self.graph.node_count(), 1)
        self.assertEqual(self.graph.get_node("a").span, (1, 20))

    def test_get_missing_node_returns_none(self):
        """get_node returns None for unknown ids."""
        self.assertIsNone(self.graph.get_node("missing"))

    def test_add_edge(self):
        """Adding an edge stores it and assigns an id."""
        self.graph.add_node(Node(id="a", kind="File", name="a", path="/a", span=(1, 1)))
        self.graph.add_node(Node(id="b", kind="File", name="b", path="/b", span=(1, 1)))
        edge = self.graph.add_edge("a", "b", "IMPORTS_FROM", "/a", 3)
        self.assertEqual(self.graph.edge_count(), 1)
        self.assertIsNotNone(self.graph.get_edge(edge.id))
        self.assertEqual(edge.kind, "IMPORTS_FROM")

    def test_add_edge_generates_unique_ids(self):
        """Consecutive add_edge calls produce unique edge ids."""
        e1 = self.graph.add_edge("a", "b", "CALLS", "/a")
        e2 = self.graph.add_edge("a", "b", "CALLS", "/a")
        self.assertNotEqual(e1.id, e2.id)
        self.assertEqual(self.graph.edge_count(), 2)

    def test_get_missing_edge_returns_none(self):
        """get_edge returns None for unknown edge ids."""
        self.assertIsNone(self.graph.get_edge("nope"))


class TestCodeGraphNeighbors(unittest.TestCase):
    """Test neighbor and adjacency queries."""

    def setUp(self):
        self.graph = CodeGraph()
        for nid in ["a", "b", "c", "d"]:
            self.graph.add_node(Node(id=nid, kind="Function", name=nid, path="/x.py", span=(1, 1)))
        self.graph.add_edge("a", "b", "CALLS", "/x.py")
        self.graph.add_edge("a", "c", "CALLS", "/x.py")
        self.graph.add_edge("b", "d", "CALLS", "/x.py")

    def test_neighbors_out(self):
        """out-neighbors returns targets of outgoing edges."""
        names = {n.id for n in self.graph.neighbors("a", "out")}
        self.assertEqual(names, {"b", "c"})

    def test_neighbors_in(self):
        """in-neighbors returns sources of incoming edges."""
        names = {n.id for n in self.graph.neighbors("d", "in")}
        self.assertEqual(names, {"b"})

    def test_neighbors_empty(self):
        """Nodes without edges in the given direction return an empty list."""
        self.assertEqual(self.graph.neighbors("a", "in"), [])
        self.assertEqual(self.graph.neighbors("d", "out"), [])

    def test_neighbors_invalid_direction(self):
        """An invalid direction raises ValueError."""
        with self.assertRaises(ValueError):
            self.graph.neighbors("a", "sideways")

    def test_get_edges_from(self):
        """get_edges_from returns edges keyed by source node."""
        edges = self.graph.get_edges_from("a")
        self.assertEqual(len(edges), 2)
        targets = {e.target for e in edges}
        self.assertEqual(targets, {"b", "c"})

    def test_get_edges_from_filter_by_kind(self):
        """get_edges_from respects kind filter."""
        self.graph.add_edge("a", "b", "INHERITS", "/x.py")
        calls = self.graph.get_edges_from("a", kind="CALLS")
        inherits = self.graph.get_edges_from("a", kind="INHERITS")
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(inherits), 1)

    def test_get_edges_to(self):
        """get_edges_to returns edges keyed by target node."""
        edges = self.graph.get_edges_to("d")
        self.assertEqual(len(edges), 1)
        self.assertEqual(edges[0].source, "b")

    def test_get_edges_to_filter_by_kind(self):
        """get_edges_to respects kind filter."""
        self.graph.add_edge("a", "d", "INHERITS", "/x.py")
        calls = self.graph.get_edges_to("d", kind="CALLS")
        inherits = self.graph.get_edges_to("d", kind="INHERITS")
        self.assertEqual(len(calls), 1)
        self.assertEqual(len(inherits), 1)


class TestCodeGraphTraversal(unittest.TestCase):
    """Test DFS and BFS traversal."""

    def setUp(self):
        # Build graph:
        #   a -> b -> d
        #   a -> c -> d
        #   d -> e
        self.graph = CodeGraph()
        for nid in ["a", "b", "c", "d", "e"]:
            self.graph.add_node(Node(id=nid, kind="Function", name=nid, path="/x.py", span=(1, 1)))
        self.graph.add_edge("a", "b", "CALLS", "/x.py")
        self.graph.add_edge("a", "c", "CALLS", "/x.py")
        self.graph.add_edge("b", "d", "CALLS", "/x.py")
        self.graph.add_edge("c", "d", "CALLS", "/x.py")
        self.graph.add_edge("d", "e", "CALLS", "/x.py")

    def test_dfs_visits_all_reachable(self):
        """DFS visits every node reachable from start."""
        visited = {n.id for n in self.graph.traverse_dfs("a")}
        self.assertEqual(visited, {"a", "b", "c", "d", "e"})

    def test_dfs_starts_with_root(self):
        """DFS result begins with the starting node."""
        visited = self.graph.traverse_dfs("a")
        self.assertEqual(visited[0].id, "a")

    def test_dfs_max_depth(self):
        """DFS respects max_depth."""
        visited = {n.id for n in self.graph.traverse_dfs("a", max_depth=1)}
        self.assertEqual(visited, {"a", "b", "c"})

    def test_dfs_edge_filter(self):
        """DFS skips edges whose kind isn't in the filter."""
        self.graph.add_edge("a", "e", "INHERITS", "/x.py")
        # Follow only INHERITS edges
        visited = {n.id for n in self.graph.traverse_dfs("a", edge_filter={"INHERITS"})}
        self.assertEqual(visited, {"a", "e"})

    def test_dfs_no_cycles(self):
        """DFS terminates on cyclic graphs."""
        self.graph.add_edge("e", "a", "CALLS", "/x.py")  # add cycle
        visited = {n.id for n in self.graph.traverse_dfs("a")}
        self.assertEqual(visited, {"a", "b", "c", "d", "e"})

    def test_dfs_missing_start(self):
        """DFS from a missing node returns empty."""
        self.assertEqual(self.graph.traverse_dfs("missing"), [])

    def test_bfs_visits_all_reachable(self):
        """BFS visits every node reachable from start."""
        visited = {n.id for n in self.graph.traverse_bfs("a")}
        self.assertEqual(visited, {"a", "b", "c", "d", "e"})

    def test_bfs_order(self):
        """BFS visits nodes level by level."""
        # a is at depth 0; b,c at depth 1; d at depth 2; e at depth 3.
        order = [n.id for n in self.graph.traverse_bfs("a")]
        self.assertEqual(order[0], "a")
        # b and c come before d, which comes before e
        self.assertIn("b", order[1:3])
        self.assertIn("c", order[1:3])
        self.assertGreater(order.index("d"), order.index("b"))
        self.assertGreater(order.index("d"), order.index("c"))
        self.assertGreater(order.index("e"), order.index("d"))

    def test_bfs_max_depth(self):
        """BFS respects max_depth."""
        visited = {n.id for n in self.graph.traverse_bfs("a", max_depth=1)}
        self.assertEqual(visited, {"a", "b", "c"})

    def test_bfs_missing_start(self):
        """BFS from a missing node returns empty."""
        self.assertEqual(self.graph.traverse_bfs("missing"), [])


class TestCodeGraphRemoval(unittest.TestCase):
    """Test removal of nodes and edges."""

    def setUp(self):
        self.graph = CodeGraph()
        for nid in ["a", "b", "c"]:
            self.graph.add_node(Node(id=nid, kind="Function", name=nid, path="/x.py", span=(1, 1)))
        self.e1 = self.graph.add_edge("a", "b", "CALLS", "/x.py")
        self.e2 = self.graph.add_edge("b", "c", "CALLS", "/x.py")

    def test_remove_edge(self):
        """remove_edge deletes the edge and clears adjacency indices."""
        self.graph.remove_edge(self.e1.id)
        self.assertEqual(self.graph.edge_count(), 1)
        self.assertIsNone(self.graph.get_edge(self.e1.id))
        self.assertEqual(self.graph.neighbors("a", "out"), [])

    def test_remove_missing_edge_noop(self):
        """Removing a missing edge does nothing."""
        self.graph.remove_edge("nope")
        self.assertEqual(self.graph.edge_count(), 2)

    def test_remove_node_removes_connected_edges(self):
        """remove_node removes the node and all edges touching it."""
        self.graph.remove_node("b")
        self.assertEqual(self.graph.node_count(), 2)
        self.assertEqual(self.graph.edge_count(), 0)
        self.assertIsNone(self.graph.get_node("b"))

    def test_remove_missing_node_noop(self):
        """Removing a missing node does nothing."""
        self.graph.remove_node("nope")
        self.assertEqual(self.graph.node_count(), 3)
        self.assertEqual(self.graph.edge_count(), 2)

    def test_clear(self):
        """clear empties the entire graph."""
        self.graph.clear()
        self.assertEqual(self.graph.node_count(), 0)
        self.assertEqual(self.graph.edge_count(), 0)


class TestCodeGraphSerialization(unittest.TestCase):
    """Test JSON serialization and deserialization."""

    def setUp(self):
        self.graph = CodeGraph()
        self.graph.add_node(Node(
            id="/a.py",
            kind="File",
            name="a.py",
            path="/a.py",
            span=(1, 100),
            metadata={"language": "python"},
        ))
        self.graph.add_node(Node(
            id="/a.py::foo",
            kind="Function",
            name="foo",
            path="/a.py",
            span=(10, 20),
        ))
        self.graph.add_edge("/a.py", "/a.py::foo", "CONTAINS", "/a.py")
        self.graph.add_edge("/a.py::foo", "/a.py::bar", "CALLS", "/a.py", 15)

    def test_to_dict(self):
        """to_dict produces a nodes+edges dictionary."""
        data = self.graph.to_dict()
        self.assertIn("nodes", data)
        self.assertIn("edges", data)
        self.assertEqual(len(data["nodes"]), 2)
        self.assertEqual(len(data["edges"]), 2)

    def test_to_json_valid(self):
        """to_json produces valid JSON."""
        text = self.graph.to_json()
        parsed = json.loads(text)
        self.assertIn("nodes", parsed)
        self.assertIn("edges", parsed)

    def test_to_json_indent(self):
        """to_json respects indent parameter."""
        text = self.graph.to_json(indent=2)
        self.assertIn("\n", text)  # pretty-printed
        self.assertIn("  ", text)

    def test_from_dict(self):
        """from_dict rebuilds a graph from serialized form."""
        data = self.graph.to_dict()
        restored = CodeGraph.from_dict(data)
        self.assertEqual(restored.node_count(), 2)
        self.assertEqual(restored.edge_count(), 2)
        self.assertIsNotNone(restored.get_node("/a.py"))
        self.assertIsNotNone(restored.get_node("/a.py::foo"))

    def test_from_json(self):
        """from_json rebuilds a graph from JSON text."""
        text = self.graph.to_json()
        restored = CodeGraph.from_json(text)
        self.assertEqual(restored.node_count(), 2)
        self.assertEqual(restored.edge_count(), 2)

    def test_roundtrip_preserves_adjacency(self):
        """Serialization roundtrip preserves adjacency queries."""
        text = self.graph.to_json()
        restored = CodeGraph.from_json(text)
        neighbors = {n.id for n in restored.neighbors("/a.py", "out")}
        self.assertEqual(neighbors, {"/a.py::foo"})

    def test_roundtrip_preserves_edge_metadata(self):
        """Serialization preserves edge line numbers and metadata."""
        self.graph.add_edge("/a.py::foo", "/a.py::baz", "CALLS", "/a.py", 25, {"kind": "direct"})
        restored = CodeGraph.from_json(self.graph.to_json())
        edges = restored.get_edges_from("/a.py::foo")
        by_target = {e.target: e for e in edges}
        self.assertEqual(by_target["/a.py::baz"].line, 25)
        self.assertEqual(by_target["/a.py::baz"].metadata["kind"], "direct")

    def test_from_dict_preserves_edge_ids(self):
        """from_dict preserves original edge ids and continues numbering."""
        text = self.graph.to_json()
        restored = CodeGraph.from_json(text)
        # Adding a new edge shouldn't collide with existing ids.
        new_edge = restored.add_edge("/a.py::foo", "/a.py::new", "CALLS", "/a.py")
        existing_ids = {e.id for e in restored.all_edges() if e.id != new_edge.id}
        self.assertNotIn(new_edge.id, existing_ids)

    def test_from_dict_empty(self):
        """from_dict handles empty payload."""
        restored = CodeGraph.from_dict({"nodes": [], "edges": []})
        self.assertEqual(restored.node_count(), 0)
        self.assertEqual(restored.edge_count(), 0)


class TestCodeGraphParserIntegration(unittest.TestCase):
    """Test integration with parser NodeInfo/EdgeInfo."""

    def test_build_graph_from_parser_output(self):
        """A graph can be built from parser NodeInfo and EdgeInfo objects."""
        graph = CodeGraph()

        file_info = NodeInfo(
            kind="File",
            name="/src/lib.py",
            file_path="/src/lib.py",
            line_start=1,
            line_end=100,
            language="python",
        )
        func_info = NodeInfo(
            kind="Function",
            name="do_work",
            file_path="/src/lib.py",
            line_start=10,
            line_end=20,
            language="python",
        )

        graph.add_node(Node.from_node_info(file_info, "/src/lib.py"))
        graph.add_node(Node.from_node_info(func_info, "/src/lib.py::do_work"))

        contains_edge_info = EdgeInfo(
            edge_type="CONTAINS",
            source="/src/lib.py",
            target="/src/lib.py::do_work",
            file_path="/src/lib.py",
        )
        contains_edge = Edge.from_edge_info(contains_edge_info, "e0")
        graph._edges[contains_edge.id] = contains_edge
        graph._outgoing.setdefault(contains_edge.source, set()).add(contains_edge.id)
        graph._incoming.setdefault(contains_edge.target, set()).add(contains_edge.id)

        self.assertEqual(graph.node_count(), 2)
        self.assertEqual(graph.edge_count(), 1)
        neighbors = graph.neighbors("/src/lib.py", "out")
        self.assertEqual(len(neighbors), 1)
        self.assertEqual(neighbors[0].name, "do_work")


if __name__ == "__main__":
    unittest.main()
