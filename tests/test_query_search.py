"""Tests for search and query API functionality."""

import unittest

from review_analyzer.graph import CodeGraph, Node
from review_analyzer.search import search_nodes_by_keyword, search_nodes_by_name
from review_analyzer.tools.query import (
    callees_of,
    callers_of,
    importers_of,
    imports_of,
    tests_for,
)


class TestSearchByName(unittest.TestCase):
    """Test name-based node search."""

    def setUp(self):
        """Create a test graph with sample nodes."""
        self.graph = CodeGraph()

        # Add sample nodes
        self.graph.add_node(
            Node(
                id="file.py::get_user",
                kind="Function",
                name="get_user",
                path="file.py",
                span=(10, 20),
                metadata={"language": "python"},
            )
        )
        self.graph.add_node(
            Node(
                id="file.py::get_user_by_id",
                kind="Function",
                name="get_user_by_id",
                path="file.py",
                span=(25, 35),
                metadata={"language": "python"},
            )
        )
        self.graph.add_node(
            Node(
                id="file.py::User",
                kind="Class",
                name="User",
                path="file.py",
                span=(40, 60),
                metadata={"language": "python"},
            )
        )

    def test_exact_match(self):
        """Test exact name match returns highest score."""
        results = search_nodes_by_name(self.graph, "get_user", limit=10)
        self.assertEqual(len(results), 2)  # Both get_user and get_user_by_id match
        self.assertEqual(results[0]["name"], "get_user")
        self.assertEqual(results[0]["score"], 3.0)

    def test_prefix_match(self):
        """Test prefix matching."""
        results = search_nodes_by_name(self.graph, "get_", limit=10)
        self.assertEqual(len(results), 2)
        for result in results:
            self.assertTrue(result["name"].startswith("get_"))

    def test_contains_match(self):
        """Test substring matching."""
        results = search_nodes_by_name(self.graph, "user", limit=10)
        self.assertGreaterEqual(len(results), 2)

    def test_kind_filter(self):
        """Test filtering by node kind."""
        results = search_nodes_by_name(self.graph, "user", kind="Class", limit=10)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["kind"], "Class")

    def test_empty_query(self):
        """Test empty query returns no results."""
        results = search_nodes_by_name(self.graph, "", limit=10)
        self.assertEqual(len(results), 0)

    def test_limit_respected(self):
        """Test that result limit is respected."""
        results = search_nodes_by_name(self.graph, "get", limit=1)
        self.assertEqual(len(results), 1)


class TestSearchByKeyword(unittest.TestCase):
    """Test keyword-based node search."""

    def setUp(self):
        """Create a test graph with sample nodes."""
        self.graph = CodeGraph()

        self.graph.add_node(
            Node(
                id="auth.py::authenticate_user",
                kind="Function",
                name="authenticate_user",
                path="auth.py",
                span=(10, 30),
                metadata={"language": "python"},
            )
        )
        self.graph.add_node(
            Node(
                id="auth.py::validate_token",
                kind="Function",
                name="validate_token",
                path="auth.py",
                span=(35, 50),
                metadata={"language": "python"},
            )
        )

    def test_single_keyword(self):
        """Test single keyword search."""
        results = search_nodes_by_keyword(self.graph, ["user"], limit=10)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["name"], "authenticate_user")

    def test_multiple_keywords_and_logic(self):
        """Test that all keywords must match (AND logic)."""
        results = search_nodes_by_keyword(self.graph, ["auth", "user"], limit=10)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["name"], "authenticate_user")

        results = search_nodes_by_keyword(self.graph, ["auth", "token"], limit=10)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["name"], "validate_token")

    def test_no_match(self):
        """Test keywords that don't match anything."""
        results = search_nodes_by_keyword(self.graph, ["nonexistent"], limit=10)
        self.assertEqual(len(results), 0)

    def test_empty_keywords(self):
        """Test empty keyword list."""
        results = search_nodes_by_keyword(self.graph, [], limit=10)
        self.assertEqual(len(results), 0)


class TestCallersOf(unittest.TestCase):
    """Test callers_of query function."""

    def setUp(self):
        """Create a test graph with call relationships."""
        self.graph = CodeGraph()

        # Add nodes
        caller1 = Node(
            id="file.py::main",
            kind="Function",
            name="main",
            path="file.py",
            span=(10, 20),
        )
        caller2 = Node(
            id="file.py::process",
            kind="Function",
            name="process",
            path="file.py",
            span=(25, 35),
        )
        target = Node(
            id="file.py::helper",
            kind="Function",
            name="helper",
            path="file.py",
            span=(40, 50),
        )

        self.graph.add_node(caller1)
        self.graph.add_node(caller2)
        self.graph.add_node(target)

        # Add CALLS edges
        self.graph.add_edge(
            source=caller1.id,
            target=target.id,
            kind="CALLS",
            path="file.py",
            line=15,
        )
        self.graph.add_edge(
            source=caller2.id,
            target=target.id,
            kind="CALLS",
            path="file.py",
            line=30,
        )

    def test_find_callers(self):
        """Test finding functions that call a target."""
        result = callers_of(self.graph, "file.py::helper")
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["result_count"], 2)
        caller_names = {r["name"] for r in result["results"]}
        self.assertEqual(caller_names, {"main", "process"})

    def test_no_callers(self):
        """Test function with no callers."""
        result = callers_of(self.graph, "file.py::main")
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["result_count"], 0)

    def test_target_not_found(self):
        """Test querying nonexistent target."""
        result = callers_of(self.graph, "nonexistent")
        self.assertEqual(result["status"], "not_found")


class TestCalleesOf(unittest.TestCase):
    """Test callees_of query function."""

    def setUp(self):
        """Create a test graph with call relationships."""
        self.graph = CodeGraph()

        # Add nodes
        caller = Node(
            id="file.py::main",
            kind="Function",
            name="main",
            path="file.py",
            span=(10, 20),
        )
        callee1 = Node(
            id="file.py::helper1",
            kind="Function",
            name="helper1",
            path="file.py",
            span=(25, 35),
        )
        callee2 = Node(
            id="file.py::helper2",
            kind="Function",
            name="helper2",
            path="file.py",
            span=(40, 50),
        )

        self.graph.add_node(caller)
        self.graph.add_node(callee1)
        self.graph.add_node(callee2)

        # Add CALLS edges
        self.graph.add_edge(
            source=caller.id,
            target=callee1.id,
            kind="CALLS",
            path="file.py",
            line=15,
        )
        self.graph.add_edge(
            source=caller.id,
            target=callee2.id,
            kind="CALLS",
            path="file.py",
            line=17,
        )

    def test_find_callees(self):
        """Test finding functions called by a target."""
        result = callees_of(self.graph, "file.py::main")
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["result_count"], 2)
        callee_names = {r["name"] for r in result["results"]}
        self.assertEqual(callee_names, {"helper1", "helper2"})

    def test_no_callees(self):
        """Test function that calls nothing."""
        result = callees_of(self.graph, "file.py::helper1")
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["result_count"], 0)


class TestImportsOf(unittest.TestCase):
    """Test imports_of query function."""

    def setUp(self):
        """Create a test graph with import relationships."""
        self.graph = CodeGraph()

        # Add file node
        file_node = Node(
            id="main.py::File",
            kind="File",
            name="main.py",
            path="main.py",
            span=(1, 100),
        )
        self.graph.add_node(file_node)

        # Add IMPORTS_FROM edges
        self.graph.add_edge(
            source=file_node.id,
            target="os",
            kind="IMPORTS_FROM",
            path="main.py",
            line=1,
        )
        self.graph.add_edge(
            source=file_node.id,
            target="sys",
            kind="IMPORTS_FROM",
            path="main.py",
            line=2,
        )

    def test_find_imports(self):
        """Test finding imports from a file."""
        result = imports_of(self.graph, "main.py::File")
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["result_count"], 2)
        import_targets = {r["import_target"] for r in result["results"]}
        self.assertEqual(import_targets, {"os", "sys"})


class TestImportersOf(unittest.TestCase):
    """Test importers_of query function."""

    def setUp(self):
        """Create a test graph with import relationships."""
        self.graph = CodeGraph()

        # Add file nodes
        file1 = Node(
            id="main.py::File",
            kind="File",
            name="main.py",
            path="main.py",
            span=(1, 100),
        )
        file2 = Node(
            id="test.py::File",
            kind="File",
            name="test.py",
            path="test.py",
            span=(1, 50),
        )
        self.graph.add_node(file1)
        self.graph.add_node(file2)

        # Add IMPORTS_FROM edges pointing to utils.py
        self.graph.add_edge(
            source=file1.id,
            target="utils.py",
            kind="IMPORTS_FROM",
            path="main.py",
            line=1,
        )
        self.graph.add_edge(
            source=file2.id,
            target="utils.py",
            kind="IMPORTS_FROM",
            path="test.py",
            line=1,
        )

    def test_find_importers(self):
        """Test finding files that import a target."""
        result = importers_of(self.graph, "utils.py")
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["result_count"], 2)


class TestTestsFor(unittest.TestCase):
    """Test tests_for query function."""

    def setUp(self):
        """Create a test graph with test nodes."""
        self.graph = CodeGraph()

        # Add implementation node
        impl = Node(
            id="module.py::authenticate",
            kind="Function",
            name="authenticate",
            path="module.py",
            span=(10, 30),
            metadata={"is_test": False},
        )
        self.graph.add_node(impl)

        # Add test nodes
        test1 = Node(
            id="test_module.py::test_authenticate",
            kind="Function",
            name="test_authenticate",
            path="test_module.py",
            span=(5, 15),
            metadata={"is_test": True},
        )
        test2 = Node(
            id="test_module.py::Testauthenticate",
            kind="Function",
            name="Testauthenticate",
            path="test_module.py",
            span=(20, 30),
            metadata={"is_test": True},
        )
        self.graph.add_node(test1)
        self.graph.add_node(test2)

    def test_find_tests(self):
        """Test finding tests for a function."""
        result = tests_for(self.graph, "module.py::authenticate")
        self.assertEqual(result["status"], "ok")
        self.assertGreaterEqual(result["result_count"], 1)
        # At least one test should be found by naming convention
        test_names = {r["name"] for r in result["results"]}
        self.assertTrue(
            "test_authenticate" in test_names or "Testauthenticate" in test_names
        )


if __name__ == "__main__":
    unittest.main()
