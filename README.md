# review-analyzer

**Structural code review analysis using AST-based knowledge graphs**

`review-analyzer` is a Python tool that builds a knowledge graph of your codebase by parsing source files into abstract syntax trees (ASTs), extracting structural relationships between code entities, and providing analysis capabilities for code review workflows.

## Features

- **Multi-language AST parsing** via Tree-sitter
- **Knowledge graph representation** of code structure with nodes (files, classes, functions) and edges (calls, imports, inheritance)
- **Incremental change detection** for efficient updates
- **MCP server interface** for AI coding assistants
- **CLI interface** for building and querying graphs
- **Query and search capabilities** for exploring code relationships
- **Review and impact analysis tools** for understanding code changes
- **Refactoring support** with rename planning and dead code detection

## Requirements

- Python 3.10 or higher

## Installation

### Using pip

```bash
pip install review-analyzer
```

### From source

```bash
git clone https://github.com/FrankDan77/review-analyzer.git
cd review-analyzer
pip install -e .
```

## Quick Start

### 1. Install MCP Configuration

Set up the MCP server for your AI coding platform:

```bash
review-analyzer install
```

This configures the MCP server for Claude Desktop, Cursor, and other supported platforms.

### 2. Start the MCP Server

The MCP server runs automatically when configured, or you can start it manually:

```bash
review-analyzer serve
```

The server communicates via stdio and exposes tools for querying your codebase structure.

### 3. Build the Graph (via MCP)

In your AI assistant, use the MCP tools to build and query the code graph:

```
query_graph_tool(pattern="callers_of", node_id="parse_file")
```

### 4. Check Status

Display graph statistics:

```bash
review-analyzer status
```

## Commands

### `build`

Build or update the code analysis graph:

```bash
review-analyzer build [--repo PATH] [--full]
```

**Options:**
- `--repo PATH`: Repository path to analyze (default: current directory)
- `--full`: Perform a full rebuild instead of incremental update

### `query`

Query the code graph for relationships:

```bash
review-analyzer query <pattern> <node-id> [--repo PATH]
```

**Patterns:**
- `callers_of`: Find functions that call the target
- `callees_of`: Find functions called by the target
- `imports_of`: Find modules imported by the target
- `importers_of`: Find modules that import the target
- `tests_for`: Find tests related to the target

**Example:**

```bash
review-analyzer query callers_of parse_file
```

### `install`

Install MCP server configuration for AI coding platforms:

```bash
review-analyzer install [--platform PLATFORM]
```

**Platforms:**
- `claude`: Claude Desktop
- `cursor`: Cursor IDE
- `all`: All supported platforms (default)

### `uninstall`

Remove MCP server configuration:

```bash
review-analyzer uninstall [--repo PATH]
```

### `serve`

Start the MCP server manually:

```bash
review-analyzer serve [--repo PATH]
```

The server uses stdio transport and is designed to be launched by MCP-compatible AI assistants.

### `status`

Display graph statistics and health information:

```bash
review-analyzer status [--repo PATH]
```

## Configuration

### Environment Variables

- `REVIEW_ANALYZER_DATA_DIR`: Override default graph storage location (default: `.review-analyzer/`)
- `REVIEW_ANALYZER_LOG_LEVEL`: Set logging level (`DEBUG`, `INFO`, `WARNING`, `ERROR`)

### Configuration Files

Configuration is loaded from:
1. `pyproject.toml` in the repository root
2. Environment variables (override file settings)

Example `pyproject.toml` configuration:

```toml
[tool.review-analyzer]
cache_dir = ".review-analyzer"
default_max_depth = 3
ignore_patterns = ["**/node_modules/**", "**/__pycache__/**", "**/dist/**"]
```

## MCP Tools

When running as an MCP server, the following tools are available:

### Core Query Tools

- **`query_graph_tool`** - Query relationships (callers, callees, imports, tests)
- **`semantic_search_nodes_tool`** - Search nodes by name or keyword

### Review and Analysis Tools

- **`detect_changes_tool`** - Detect code changes and analyze impact
- **`get_review_context_tool`** - Get review context for changed files
- **`get_impact_radius_tool`** - Analyze the impact radius of a change
- **`get_affected_flows_tool`** - Find execution flows affected by changes

### Architecture Tools

- **`get_architecture_overview_tool`** - Get high-level architecture overview
- **`list_communities_tool`** - List detected code communities/clusters

### Refactoring Tools

- **`plan_rename_tool`** - Plan a symbol rename operation
- **`find_dead_code_tool`** - Find potentially unused code

## Project Structure

```
review-analyzer/
├── review_analyzer/          # Main package
│   ├── __init__.py          # Package initialization
│   ├── cli.py               # CLI entry point
│   ├── main.py              # MCP server entry point
│   ├── config.py            # Configuration management
│   ├── config_keys.py       # Configuration key definitions
│   ├── constants.py         # Constants and defaults
│   ├── parser.py            # Tree-sitter AST parser
│   ├── graph.py             # In-memory knowledge graph
│   ├── search.py            # Search functionality
│   ├── communities.py       # Community detection
│   └── tools/               # MCP tool implementations
│       ├── __init__.py
│       ├── query.py         # Graph query helpers
│       ├── review.py        # Review analysis
│       ├── analysis_tools.py # Impact analysis
│       ├── community_tools.py # Community/architecture
│       └── refactor_tools.py  # Refactoring support
├── tests/                   # Test suite
├── docs/                    # Documentation
├── pyproject.toml           # Project metadata and dependencies
├── LICENSE                  # MIT License
├── CHANGELOG.md             # Version history
└── README.md                # This file
```

## Documentation

- **[Usage Guide](docs/USAGE.md)** - Detailed usage instructions
- **[Commands Reference](docs/COMMANDS.md)** - Complete command documentation
- **[FAQ](docs/FAQ.md)** - Frequently asked questions
- **[Troubleshooting](docs/TROUBLESHOOTING.md)** - Common issues and solutions

## Development

### Install Development Dependencies

```bash
pip install -e ".[dev]"
```

### Run Tests

```bash
pytest
```

### Run Type Checks

```bash
mypy review_analyzer
```

### Run Linter

```bash
ruff check review_analyzer
```

## License

MIT License - see [LICENSE](LICENSE) for details.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## Author

FrankDan77

## Support

For issues, questions, or feature requests, please open an issue on GitHub:
https://github.com/FrankDan77/review-analyzer/issues
