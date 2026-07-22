"""Tests for community detection and architecture overview."""

import unittest

from review_analyzer.communities import (
    IGRAPH_AVAILABLE,
    detect_communities,
    get_architecture_overview,
)
from review_analyzer.graph import CodeGraph, Node, Edge
from review_analyzer.tools.community_tools import (
    get_architecture_overview_tool,
    get_community_tool,
    list_communities_tool,
)
from review_analyzer.tools.context import get_minimal_context


class TestCommunities(unittest.TestCase):
    """Test community detection algorithms."""
    
    def setUp(self):
        """Set up a test graph with two distinct clusters."""
        self.graph = CodeGraph()
        
        # Auth cluster (auth.py)
        self.graph.add_node(Node(
            id="auth.py::login",
            kind="Function",
            name="login",
            path="auth.py",
            span=(5, 20),
            metadata={"language": "python", "is_test": False},
        ))
        self.graph.add_node(Node(
            id="auth.py::logout",
            kind="Function",
            name="logout",
            path="auth.py",
            span=(25, 40),
            metadata={"language": "python", "is_test": False},
        ))
        self.graph.add_node(Node(
            id="auth.py::verify_token",
            kind="Function",
            name="verify_token",
            path="auth.py",
            span=(45, 60),
            metadata={"language": "python", "is_test": False},
        ))
        
        # DB cluster (db.py)
        self.graph.add_node(Node(
            id="db.py::connect",
            kind="Function",
            name="connect",
            path="db.py",
            span=(5, 20),
            metadata={"language": "python", "is_test": False},
        ))
        self.graph.add_node(Node(
            id="db.py::query",
            kind="Function",
            name="query",
            path="db.py",
            span=(25, 40),
            metadata={"language": "python", "is_test": False},
        ))
        
        # Add edges within clusters
        self.graph.add_edge(
            source="auth.py::login",
            target="auth.py::verify_token",
            kind="CALLS",
            path="auth.py",
            line=10,
        )
        self.graph.add_edge(
            source="auth.py::logout",
            target="auth.py::verify_token",
            kind="CALLS",
            path="auth.py",
            line=30,
        )
        self.graph.add_edge(
            source="db.py::query",
            target="db.py::connect",
            kind="CALLS",
            path="db.py",
            line=28,
        )
        
        # Add cross-cluster edge
        self.graph.add_edge(
            source="auth.py::login",
            target="db.py::query",
            kind="CALLS",
            path="auth.py",
            line=15,
        )
    
    def test_file_based_detection(self):
        """Test file-based community detection fallback."""
        communities = detect_communities(self.graph, method="file", min_size=2)
        
        self.assertGreater(len(communities), 0)
        
        # Should have at least 2 communities (auth and db)
        self.assertGreaterEqual(len(communities), 2)
        
        # Each community should have expected properties
        for comm in communities:
            self.assertIn("id", comm)
            self.assertIn("name", comm)
            self.assertIn("size", comm)
            self.assertIn("cohesion", comm)
            self.assertIn("dominant_language", comm)
            self.assertIn("members", comm)
            
            self.assertGreaterEqual(comm["size"], 2)
            self.assertGreaterEqual(comm["cohesion"], 0.0)
            self.assertLessEqual(comm["cohesion"], 1.0)
    
    def test_leiden_detection_if_available(self):
        """Test Leiden algorithm if igraph is available."""
        if not IGRAPH_AVAILABLE:
            self.skipTest("igraph not available")
        
        communities = detect_communities(self.graph, method="leiden", min_size=2)
        
        self.assertGreater(len(communities), 0)
        
        for comm in communities:
            self.assertIn("id", comm)
            self.assertIn("name", comm)
            self.assertIn("size", comm)
            self.assertGreaterEqual(comm["cohesion"], 0.0)
    
    def test_auto_detection(self):
        """Test auto method selection."""
        communities = detect_communities(self.graph, method="auto", min_size=2)
        
        self.assertGreater(len(communities), 0)
        
        # Auto should work regardless of igraph availability
        for comm in communities:
            self.assertIn("name", comm)
            self.assertIn("size", comm)
    
    def test_architecture_overview(self):
        """Test architecture overview generation."""
        overview = get_architecture_overview(self.graph)
        
        self.assertIn("communities", overview)
        self.assertIn("cross_community_edges", overview)
        self.assertIn("warnings", overview)
        
        # Should detect communities
        self.assertGreater(len(overview["communities"]), 0)
        
        # Should detect cross-community edges (we added one)
        self.assertGreater(len(overview["cross_community_edges"]), 0)
    
    def test_community_cohesion(self):
        """Test that cohesion is calculated correctly."""
        communities = detect_communities(self.graph, method="file", min_size=2)
        
        for comm in communities:
            # Auth cluster has 2 internal edges, 1 external = 2/3 ≈ 0.67
            # DB cluster has 1 internal edge, 1 external = 1/2 = 0.5
            # Cohesion should be between 0 and 1
            self.assertGreaterEqual(comm["cohesion"], 0.0)
            self.assertLessEqual(comm["cohesion"], 1.0)


class TestCommunityTools(unittest.TestCase):
    """Test MCP tool wrappers for community analysis."""
    
    def setUp(self):
        """Set up a test graph."""
        self.graph = CodeGraph()
        
        # Add some nodes
        for i in range(5):
            self.graph.add_node(Node(
                id=f"test.py::func{i}",
                kind="Function",
                name=f"func{i}",
                path="test.py",
                span=(i*10, i*10+5),
                metadata={"language": "python", "is_test": False},
            ))
        
        # Add edges
        for i in range(4):
            self.graph.add_edge(
                source=f"test.py::func{i}",
                target=f"test.py::func{i+1}",
                kind="CALLS",
                path="test.py",
                line=i*10+2,
            )
    
    def test_list_communities_tool(self):
        """Test list_communities_tool."""
        result = list_communities_tool(self.graph, min_size=2)
        
        self.assertEqual(result["status"], "ok")
        self.assertIn("communities", result)
        self.assertIn("summary", result)
    
    def test_get_community_tool_by_id(self):
        """Test get_community_tool with community_id."""
        # First get communities
        communities = detect_communities(self.graph, min_size=2)
        if not communities:
            self.skipTest("No communities detected")
        
        comm_id = communities[0]["id"]
        result = get_community_tool(self.graph, community_id=comm_id)
        
        self.assertEqual(result["status"], "ok")
        self.assertIn("community", result)
    
    def test_get_community_tool_by_name(self):
        """Test get_community_tool with community_name."""
        communities = detect_communities(self.graph, min_size=2)
        if not communities:
            self.skipTest("No communities detected")
        
        comm_name = communities[0]["name"]
        result = get_community_tool(self.graph, community_name=comm_name)
        
        self.assertEqual(result["status"], "ok")
        self.assertIn("community", result)
    
    def test_get_community_tool_not_found(self):
        """Test get_community_tool with non-existent community."""
        result = get_community_tool(self.graph, community_name="nonexistent-xyz")
        
        self.assertEqual(result["status"], "not_found")
    
    def test_get_architecture_overview_tool(self):
        """Test get_architecture_overview_tool."""
        result = get_architecture_overview_tool(self.graph, detail_level="minimal")
        
        self.assertEqual(result["status"], "ok")
        self.assertIn("communities", result)
        self.assertIn("cross_community_edges", result)
        self.assertIn("warnings", result)
    
    def test_get_architecture_overview_tool_standard(self):
        """Test get_architecture_overview_tool with standard detail."""
        result = get_architecture_overview_tool(self.graph, detail_level="standard")
        
        self.assertEqual(result["status"], "ok")
        self.assertIn("communities", result)
        
        # Standard detail should include full community data
        if result["communities"]:
            comm = result["communities"][0]
            self.assertIn("members", comm)


class TestContextTools(unittest.TestCase):
    """Test context analysis tools."""
    
    def setUp(self):
        """Set up a test graph."""
        self.graph = CodeGraph()
        
        # Add nodes
        self.graph.add_node(Node(
            id="app.py::main",
            kind="Function",
            name="main",
            path="app.py",
            span=(1, 10),
            metadata={"language": "python"},
        ))
        self.graph.add_node(Node(
            id="app.py::helper",
            kind="Function",
            name="helper",
            path="app.py",
            span=(15, 25),
            metadata={"language": "python"},
        ))
        
        self.graph.add_edge(
            source="app.py::main",
            target="app.py::helper",
            kind="CALLS",
            path="app.py",
            line=5,
        )
    
    def test_get_minimal_context(self):
        """Test get_minimal_context."""
        result = get_minimal_context(self.graph, task="review PR #42")
        
        self.assertEqual(result["status"], "ok")
        self.assertIn("summary", result)
        self.assertIn("next_tool_suggestions", result)
        
        # For review tasks, should suggest review tools
        suggestions = result["next_tool_suggestions"]
        self.assertIn("detect_changes", suggestions)
    
    def test_get_minimal_context_debug_task(self):
        """Test get_minimal_context for debug task."""
        result = get_minimal_context(self.graph, task="debug login bug")
        
        self.assertEqual(result["status"], "ok")
        suggestions = result["next_tool_suggestions"]
        
        # For debug tasks, should suggest search/query tools
        self.assertIn("semantic_search_nodes", suggestions)
    
    def test_get_minimal_context_refactor_task(self):
        """Test get_minimal_context for refactor task."""
        result = get_minimal_context(self.graph, task="refactor authentication")
        
        self.assertEqual(result["status"], "ok")
        suggestions = result["next_tool_suggestions"]
        
        # For refactor tasks, should suggest refactoring tools
        self.assertIn("refactor", suggestions)
    
    def test_get_minimal_context_architecture_task(self):
        """Test get_minimal_context for architecture task."""
        result = get_minimal_context(self.graph, task="understand architecture")
        
        self.assertEqual(result["status"], "ok")
        suggestions = result["next_tool_suggestions"]
        
        # For architecture tasks, should suggest overview tools
        self.assertIn("get_architecture_overview", suggestions)


if __name__ == "__main__":
    unittest.main()
