# Changelog

All notable changes to review-analyzer will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-07-28

### Added

- **Initial release** of review-analyzer
- **Core graph model** with nodes (files, classes, functions) and edges (calls, imports, inheritance)
- **Tree-sitter parser** for multi-language AST parsing
  - Python, JavaScript, TypeScript, Go, Rust, Java, C/C++, C#, Ruby, PHP
- **CLI commands**
  - `build` - Build or update the code analysis graph
  - `query` - Query graph relationships (callers, callees, imports, tests)
  - `status` - Display graph statistics
  - `install` - Configure MCP server for AI assistants
  - `uninstall` - Remove MCP configuration
  - `serve` - Start MCP server manually
- **MCP server** with stdio transport for AI assistant integration
- **MCP tools** for code analysis
  - `query_graph_tool` - Query structural relationships
  - `semantic_search_nodes_tool` - Search nodes by name
  - `detect_changes_tool` - Detect and analyze code changes
  - `get_review_context_tool` - Get review context for changes
  - `get_impact_radius_tool` - Analyze change impact radius
  - `get_affected_flows_tool` - Find affected execution flows
  - `get_architecture_overview_tool` - High-level architecture overview
  - `list_communities_tool` - List code communities/clusters
  - `plan_rename_tool` - Plan symbol rename refactoring
  - `find_dead_code_tool` - Find potentially unused code
- **Configuration system**
  - Environment variable support (`REVIEW_ANALYZER_DATA_DIR`, `REVIEW_ANALYZER_LOG_LEVEL`)
  - `pyproject.toml` configuration
  - Configurable ignore patterns
- **Documentation**
  - Comprehensive README with Quick Start
  - Usage Guide with detailed workflows
  - Complete Commands Reference
  - FAQ covering common questions
  - Troubleshooting Guide for common issues
- **Platform support**
  - Claude Desktop integration via `.mcp.json`
  - Cursor IDE integration
  - Generic MCP client support
- **Testing infrastructure**
  - Unit tests for core functionality
  - Test coverage for parser, graph, and query modules

### Technical Details

- Minimum Python version: 3.10
- Tree-sitter for AST parsing
- FastMCP for MCP server implementation
- SQLite for graph persistence
- Incremental change detection for fast updates

[0.1.0]: https://github.com/FrankDan77/review-analyzer/releases/tag/v0.1.0
