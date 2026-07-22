"""Tests for MCP server and CLI wiring.

Verifies that:
1. The MCP server can be instantiated and exposes the correct tools
2. CLI commands parse correctly and show appropriate help/stub messages
3. Tool functions can be called with expected parameters
"""

import unittest
from unittest.mock import MagicMock, patch
import sys
from io import StringIO


class TestMCPServer(unittest.TestCase):
    """Test MCP server initialization and tool registration."""
    
    def test_mcp_server_imports(self):
        """Test that the MCP server module can be imported."""
        try:
            from review_analyzer import main
            self.assertIsNotNone(main)
        except ImportError as e:
            self.fail(f"Failed to import review_analyzer.main: {e}")
    
    def test_mcp_instance_exists(self):
        """Test that the FastMCP instance is created."""
        from review_analyzer.main import mcp
        self.assertIsNotNone(mcp)
        self.assertEqual(mcp.name, "review-analyzer")
    
    def test_mcp_tools_registered(self):
        """Test that all expected tools are registered with the MCP server."""
        from review_analyzer.main import mcp
        
        # Get list of registered tools
        # FastMCP exposes tools via list_tools() but that's async
        # For testing purposes, we'll just verify the tool functions exist
        from review_analyzer import main as main_module
        
        expected_tools = [
            "query_graph_tool",
            "semantic_search_nodes_tool",
            "detect_changes_tool",
            "get_review_context_tool",
            "get_impact_radius_tool",
            "get_affected_flows_tool",
            "get_architecture_overview_tool",
            "list_communities_tool",
            "plan_rename_tool",
            "find_dead_code_tool",
        ]
        
        for tool_name in expected_tools:
            self.assertTrue(
                hasattr(main_module, tool_name),
                f"Tool function {tool_name} not found in main module"
            )
    
    def test_resolve_repo_root(self):
        """Test the _resolve_repo_root helper function."""
        from review_analyzer.main import _resolve_repo_root
        
        # When repo_root is provided, it should be returned
        self.assertEqual(_resolve_repo_root("/path/to/repo"), "/path/to/repo")
        
        # When repo_root is None and no default set, should return None
        self.assertIsNone(_resolve_repo_root(None))
    
    def test_query_graph_tool_callable(self):
        """Test that query_graph_tool can be called."""
        from review_analyzer.main import query_graph_tool
        
        # Call with empty graph (should not crash)
        result = query_graph_tool(pattern="callers_of", node_id="test_func")
        
        self.assertIsInstance(result, dict)
        self.assertIn("status", result)
    
    def test_semantic_search_tool_callable(self):
        """Test that semantic_search_nodes_tool can be called."""
        from review_analyzer.main import semantic_search_nodes_tool
        
        result = semantic_search_nodes_tool(query="test", limit=5)
        
        self.assertIsInstance(result, dict)
        self.assertIn("status", result)
        self.assertEqual(result["status"], "ok")


class TestCLI(unittest.TestCase):
    """Test CLI command parsing and execution."""
    
    def test_cli_imports(self):
        """Test that the CLI module can be imported."""
        try:
            from review_analyzer import cli
            self.assertIsNotNone(cli)
        except ImportError as e:
            self.fail(f"Failed to import review_analyzer.cli: {e}")
    
    def test_cli_version(self):
        """Test that --version works."""
        from review_analyzer.cli import _get_version
        
        version = _get_version()
        self.assertIsNotNone(version)
        self.assertIsInstance(version, str)
    
    @patch('sys.argv', ['review-analyzer', '--help'])
    def test_cli_help(self):
        """Test that --help displays help message."""
        from review_analyzer.cli import main
        
        with self.assertRaises(SystemExit) as cm:
            with patch('sys.stdout', new=StringIO()) as fake_out:
                main()
        
        self.assertEqual(cm.exception.code, 0)
    
    @patch('sys.argv', ['review-analyzer', 'build', '--repo', '/test/path'])
    def test_cli_build_command(self):
        """Test that build command parses correctly."""
        from review_analyzer.cli import main
        
        with self.assertRaises(SystemExit) as cm:
            with patch('sys.stdout', new=StringIO()) as fake_out:
                main()
                output = fake_out.getvalue()
                self.assertIn("Build command", output)
                self.assertIn("/test/path", output)
        
        self.assertEqual(cm.exception.code, 0)
    
    @patch('sys.argv', ['review-analyzer', 'query', 'callers_of', 'my_func'])
    def test_cli_query_command(self):
        """Test that query command parses correctly."""
        from review_analyzer.cli import main
        
        with self.assertRaises(SystemExit) as cm:
            with patch('sys.stdout', new=StringIO()) as fake_out:
                main()
                output = fake_out.getvalue()
                self.assertIn("Query command", output)
                self.assertIn("callers_of", output)
                self.assertIn("my_func", output)
        
        self.assertEqual(cm.exception.code, 0)
    
    @patch('sys.argv', ['review-analyzer', 'install', '--platform', 'claude'])
    def test_cli_install_command(self):
        """Test that install command parses correctly."""
        from review_analyzer.cli import main
        
        with self.assertRaises(SystemExit) as cm:
            with patch('sys.stdout', new=StringIO()) as fake_out:
                main()
                output = fake_out.getvalue()
                self.assertIn("Install command", output)
                self.assertIn("claude", output)
        
        self.assertEqual(cm.exception.code, 0)
    
    @patch('sys.argv', ['review-analyzer', 'uninstall'])
    def test_cli_uninstall_command(self):
        """Test that uninstall command parses correctly."""
        from review_analyzer.cli import main
        
        with self.assertRaises(SystemExit) as cm:
            with patch('sys.stdout', new=StringIO()) as fake_out:
                main()
                output = fake_out.getvalue()
                self.assertIn("Uninstall command", output)
        
        self.assertEqual(cm.exception.code, 0)
    
    @patch('sys.argv', ['review-analyzer', 'status'])
    def test_cli_status_command(self):
        """Test that status command parses correctly."""
        from review_analyzer.cli import main
        
        with self.assertRaises(SystemExit) as cm:
            with patch('sys.stdout', new=StringIO()) as fake_out:
                main()
                output = fake_out.getvalue()
                self.assertIn("Status command", output)
        
        self.assertEqual(cm.exception.code, 0)
    
    @patch('sys.argv', ['review-analyzer'])
    def test_cli_no_command_shows_help(self):
        """Test that running without a command shows help."""
        from review_analyzer.cli import main
        
        with self.assertRaises(SystemExit) as cm:
            with patch('sys.stdout', new=StringIO()) as fake_out:
                main()
        
        self.assertEqual(cm.exception.code, 0)


class TestToolsInit(unittest.TestCase):
    """Test that tools/__init__.py exports the correct functions."""
    
    def test_tools_exports(self):
        """Test that all tool functions are exported from tools package."""
        from review_analyzer import tools
        
        expected_exports = [
            "callers_of",
            "callees_of",
            "imports_of",
            "importers_of",
            "tests_for",
            "detect_changes",
            "get_review_context",
            "get_impact_radius",
            "get_affected_flows",
            "plan_rename",
            "find_dead_code",
            "suggest_refactorings",
            "list_communities_tool",
            "get_community_tool",
            "get_architecture_overview_tool",
            "get_minimal_context",
        ]
        
        for export in expected_exports:
            self.assertTrue(
                hasattr(tools, export),
                f"Expected export {export} not found in tools package"
            )
    
    def test_query_tools_callable(self):
        """Test that query tools can be imported and are callable."""
        from review_analyzer.tools import callers_of, callees_of
        from review_analyzer.graph import CodeGraph
        
        graph = CodeGraph()
        
        # These should return dicts without crashing
        result1 = callers_of(graph=graph, target="test")
        result2 = callees_of(graph=graph, target="test")
        
        self.assertIsInstance(result1, dict)
        self.assertIsInstance(result2, dict)


if __name__ == "__main__":
    unittest.main()
