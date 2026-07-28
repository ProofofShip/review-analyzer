# Usage Guide

This guide provides detailed instructions for using review-analyzer to analyze your codebase structure and support code review workflows.

## Installation

### Basic Installation

Install review-analyzer using pip:

```bash
pip install review-analyzer
```

### From Source

Clone and install from the repository:

```bash
git clone https://github.com/FrankDan77/review-analyzer.git
cd review-analyzer
pip install -e .
```

### Verify Installation

Check that the installation was successful:

```bash
review-analyzer --version
```

## Getting Started

### Step 1: Configure MCP Integration

Install MCP server configuration for your AI coding platform:

```bash
cd /path/to/your/project
review-analyzer install
```

This command:
- Creates `.mcp.json` for Claude Desktop integration
- Sets up configuration files for Cursor and other supported platforms
- Prepares the MCP server to run when your AI assistant starts

**Supported Platforms:**
- Claude Desktop
- Cursor IDE
- Other MCP-compatible AI coding assistants

To install for a specific platform only:

```bash
review-analyzer install --platform claude
review-analyzer install --platform cursor
```

### Step 2: Start Using MCP Tools

Once configured, your AI assistant can use the review-analyzer MCP tools automatically. The tools provide:

- **Graph queries** - Find callers, callees, imports, and tests
- **Search** - Locate functions and classes by name
- **Change analysis** - Detect changes and analyze impact
- **Architecture insights** - Understand code structure and communities
- **Refactoring support** - Plan renames and find dead code

### Step 3: Build the Graph (Optional CLI)

You can also build the graph manually using the CLI:

```bash
review-analyzer build
```

This parses your codebase and creates the structural graph that powers all queries.

### Step 4: Check Status

View graph statistics:

```bash
review-analyzer status
```

## Core Workflows

### Querying Code Relationships

Use the `query` command to explore relationships in your codebase:

**Find who calls a function:**

```bash
review-analyzer query callers_of my_function
```

**Find what a function calls:**

```bash
review-analyzer query callees_of my_function
```

**Find imports:**

```bash
review-analyzer query imports_of my_module
```

**Find what imports a module:**

```bash
review-analyzer query importers_of my_module
```

**Find tests for a function:**

```bash
review-analyzer query tests_for my_function
```

### Using MCP Tools

When working with an AI assistant that has MCP integration:

**Query the graph:**

```
Use query_graph_tool to find callers of parse_file
```

**Search for code:**

```
Use semantic_search_nodes_tool to find authentication-related functions
```

**Analyze changes:**

```
Use detect_changes_tool to analyze the impact of my recent changes
```

**Get architecture overview:**

```
Use get_architecture_overview_tool to show me the high-level structure
```

### Graph Building

**Full rebuild:**

```bash
review-analyzer build --full
```

Parses all files in the repository, regardless of what was previously indexed.

**Incremental update:**

```bash
review-analyzer build
```

Only re-parses files that have changed since the last build.

**Specify a repository:**

```bash
review-analyzer build --repo /path/to/project
```

## Advanced Usage

### Running the MCP Server Manually

Start the MCP server in standalone mode:

```bash
review-analyzer serve
```

The server communicates via stdio and waits for JSON-RPC messages from an MCP client.

**Specify repository root:**

```bash
review-analyzer serve --repo /path/to/project
```

### Configuration

Configuration can be specified via:

1. **Environment variables** (highest priority)
2. **pyproject.toml** in the repository root
3. **Default values**

#### Environment Variables

- `REVIEW_ANALYZER_DATA_DIR` - Override graph storage location (default: `.review-analyzer/`)
- `REVIEW_ANALYZER_LOG_LEVEL` - Set logging level: `DEBUG`, `INFO`, `WARNING`, `ERROR`

#### Configuration File

Add a `[tool.review-analyzer]` section to your `pyproject.toml`:

```toml
[tool.review-analyzer]
# Directory for storing the graph database
cache_dir = ".review-analyzer"

# Default traversal depth for impact analysis
default_max_depth = 3

# File patterns to ignore during indexing
ignore_patterns = [
    "**/node_modules/**",
    "**/__pycache__/**",
    "**/dist/**",
    "**/build/**",
    "**/.git/**",
]
```

### Supported File Types

review-analyzer uses Tree-sitter for parsing and supports:

- **Python** (`.py`)
- **JavaScript** (`.js`, `.jsx`)
- **TypeScript** (`.ts`, `.tsx`)
- **Go** (`.go`)
- **Rust** (`.rs`)
- **Java** (`.java`)
- **C/C++** (`.c`, `.cpp`, `.h`, `.hpp`)
- **C#** (`.cs`)
- **Ruby** (`.rb`)
- **PHP** (`.php`)

Additional languages can be supported through Tree-sitter grammar extensions.

## Uninstalling

To remove MCP configuration:

```bash
review-analyzer uninstall
```

To completely remove review-analyzer:

```bash
pip uninstall review-analyzer
```

## Next Steps

- Review the [Commands Reference](COMMANDS.md) for detailed command documentation
- Check the [FAQ](FAQ.md) for common questions
- See [Troubleshooting](TROUBLESHOOTING.md) if you encounter issues
