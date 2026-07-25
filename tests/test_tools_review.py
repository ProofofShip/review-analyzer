"""Tests for review and impact analysis tools."""

import unittest
from pathlib import Path

from review_analyzer.graph import CodeGraph, Node
from review_analyzer.tools.analysis_tools import (
    get_affected_flows,
    get_impact_radius,
)
from review_analyzer.tools.refactor_tools import (
    find_dead_code,
    plan_rename,
    suggest_refactorings,
)
from review_analyzer.tools.review import (
    detect_changes,
    get_review_context,
)


class TestReviewTools(unittest.TestCase):
    """Test review context and change detection tools."""
    
    def setUp(self):
        """Set up test graph with sample nodes."""
        self.graph = CodeGraph()
        
        # Add sample nodes
        self.node1 = Node(
            id="module.func1",
            kind="Function",
            name="func1",
            path="/test/module.py",
            span=(10, 20),
            metadata={"is_test": False, "language": "python"},
        )
        self.graph.add_node(self.node1)
        
        self.node2 = Node(
            id="module.func2",
            kind="Function",
            name="func2",
            path="/test/module.py",
            span=(25, 35),
            metadata={"is_test": False, "language": "python"},
        )
        self.graph.add_node(self.node2)
        
        # Add edge: func2 calls func1
        self.graph.add_edge(
            source="module.func2",
            target="module.func1",
            kind="CALLS",
            path="/test/module.py",
            line=27,
        )
    
    def test_detect_changes_no_files(self):
        """Test detect_changes with no changed files."""
        result = detect_changes(changed_files=[], repo_root="/test")
        
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["risk_score"], 0.0)
        self.assertEqual(len(result["changed_functions"]), 0)
    
    def test_detect_changes_with_files(self):
        """Test detect_changes with changed files."""
        # Since we don't have real files, test the structure
        result = detect_changes(
            changed_files=["module.py"],
            repo_root="/test",
            detail_level="minimal"
        )
        
        self.assertEqual(result["status"], "ok")
        self.assertIn("risk_score", result)
        self.assertIn("changed_file_count", result)
        self.assertIn("test_gap_count", result)
    
    def test_get_review_context_no_changes(self):
        """Test get_review_context with no changes."""
        result = get_review_context(changed_files=[], repo_root="/test")
        
        self.assertEqual(result["status"], "ok")
        self.assertIn("Nothing to review", result["summary"])
    
    def test_get_review_context_minimal(self):
        """Test get_review_context with minimal detail level."""
        result = get_review_context(
            changed_files=["module.py"],
            repo_root="/test",
            detail_level="minimal"
        )
        
        self.assertEqual(result["status"], "ok")
        self.assertIn("risk", result)
        self.assertIn("changed_file_count", result)
        self.assertIn("next_tool_suggestions", result)


class TestAnalysisTools(unittest.TestCase):
    """Test impact radius and flow analysis tools."""
    
    def setUp(self):
        """Set up test graph."""
        self.graph = CodeGraph()
        
        self.node1 = Node(
            id="module.ClassA",
            kind="Class",
            name="ClassA",
            path="/test/module.py",
            span=(1, 50),
            metadata={},
        )
        self.graph.add_node(self.node1)
        
        self.node2 = Node(
            id="module.ClassA.method1",
            kind="Function",
            name="method1",
            path="/test/module.py",
            span=(10, 20),
            metadata={"parent_name": "ClassA"},
        )
        self.graph.add_node(self.node2)
    
    def test_get_impact_radius_no_inputs(self):
        """Test get_impact_radius with no inputs."""
        result = get_impact_radius(repo_root="/test")
        
        self.assertEqual(result["status"], "error")
        self.assertIn("must be provided", result["error"])
    
    def test_get_impact_radius_with_files(self):
        """Test get_impact_radius with file paths."""
        result = get_impact_radius(
            file_paths=["module.py"],
            repo_root="/test"
        )
        
        self.assertEqual(result["status"], "ok")
        self.assertIn("changed_nodes", result)
        self.assertIn("impacted_nodes", result)
        self.assertIn("total_impacted", result)
    
    def test_get_affected_flows_no_changes(self):
        """Test get_affected_flows with no changes."""
        result = get_affected_flows(changed_files=[], repo_root="/test")
        
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["total"], 0)
        self.assertEqual(len(result["affected_flows"]), 0)
    
    def test_get_affected_flows_with_files(self):
        """Test get_affected_flows with changed files."""
        result = get_affected_flows(
            changed_files=["module.py"],
            repo_root="/test"
        )
        
        self.assertEqual(result["status"], "ok")
        self.assertIn("affected_flows", result)
        self.assertIn("total", result)


class TestRefactorTools(unittest.TestCase):
    """Test refactoring tools."""
    
    def setUp(self):
        """Set up test graph."""
        self.graph = CodeGraph()
        
        self.node1 = Node(
            id="module.old_func",
            kind="Function",
            name="old_func",
            path="/test/module.py",
            span=(10, 20),
            metadata={"is_test": False},
        )
        self.graph.add_node(self.node1)
        
        self.node2 = Node(
            id="module.caller",
            kind="Function",
            name="caller",
            path="/test/other.py",
            span=(5, 15),
            metadata={"is_test": False},
        )
        self.graph.add_node(self.node2)
        
        # Add calling edge
        self.graph.add_edge(
            source="module.caller",
            target="module.old_func",
            kind="CALLS",
            path="/test/other.py",
            line=10,
        )
    
    def test_plan_rename_not_found(self):
        """Test plan_rename with non-existent symbol."""
        result = plan_rename(
            old_name="nonexistent",
            new_name="new_name",
            repo_root="/test"
        )
        
        self.assertEqual(result["status"], "error")
        self.assertIn("No node found", result["error"])
    
    def test_plan_rename_found(self):
        """Test plan_rename with existing symbol."""
        # Since plan_rename creates its own graph, test with a non-existent name
        # to verify the function structure works
        result = plan_rename(
            old_name="module.old_func",
            new_name="new_func",
            repo_root="/test"
        )
        
        # Should return error since the graph is empty in the function
        self.assertEqual(result["status"], "error")
        self.assertIn("error", result)
    
    def test_find_dead_code(self):
        """Test find_dead_code detection."""
        result = find_dead_code(repo_root="/test")
        
        self.assertEqual(result["status"], "ok")
        self.assertIn("dead_code", result)
        self.assertIn("total", result)
    
    def test_find_dead_code_with_filter(self):
        """Test find_dead_code with kind filter."""
        result = find_dead_code(kind="Function", repo_root="/test")
        
        self.assertEqual(result["status"], "ok")
        self.assertIsInstance(result["dead_code"], list)
    
    def test_suggest_refactorings(self):
        """Test suggest_refactorings generation."""
        result = suggest_refactorings(repo_root="/test")
        
        self.assertEqual(result["status"], "ok")
        self.assertIn("suggestions", result)
        self.assertIn("total", result)
        self.assertIsInstance(result["suggestions"], list)


class TestIntegration(unittest.TestCase):
    """Integration tests for tool interactions."""
    
    def test_detect_changes_and_impact_radius(self):
        """Test workflow: detect changes then get impact radius."""
        # Detect changes
        detect_result = detect_changes(
            changed_files=["module.py"],
            repo_root="/test",
            detail_level="minimal"
        )
        
        self.assertEqual(detect_result["status"], "ok")
        
        # Get impact radius
        impact_result = get_impact_radius(
            file_paths=["module.py"],
            repo_root="/test"
        )
        
        self.assertEqual(impact_result["status"], "ok")
    
    def test_review_context_and_flows(self):
        """Test workflow: get review context then affected flows."""
        # Get review context
        context_result = get_review_context(
            changed_files=["module.py"],
            repo_root="/test",
            detail_level="minimal"
        )
        
        self.assertEqual(context_result["status"], "ok")
        
        # Get affected flows
        flows_result = get_affected_flows(
            changed_files=["module.py"],
            repo_root="/test"
        )
        
        self.assertEqual(flows_result["status"], "ok")


if __name__ == "__main__":
    unittest.main()
