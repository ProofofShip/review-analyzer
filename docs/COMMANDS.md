# Commands Reference

Complete reference for all review-analyzer CLI commands and MCP tools.

## CLI Commands

### `review-analyzer --version`

Display the installed version:

```bash
review-analyzer --version
```

### `review-analyzer --help`

Show help information:

```bash
review-analyzer --help
```

## Core Commands

### `build`

Build or update the code analysis graph.

**Syntax:**

```bash
review-analyzer build [OPTIONS]
```

**Options:**

- `--repo PATH` - Repository path to analyze (default: current directory)
- `--full` - Perform a full rebuild instead of incremental update

**Examples:**

```bash
# Build graph for current directory
review-analyzer build

# Full rebuild
review-analyzer build --full

# Build for specific repository
review-analyzer build --repo /path/to/project
```

**What it does:**

- Scans all source files in the repository
- Parses files using Tree-sitter to extract AST nodes
- Builds a knowledge graph with nodes (files, classes, functions) and edges (calls, imports, inheritance)
- Stores the graph in `.review-analyzer/graph.db`

### `query`

Query the code graph for structural relationships.

**Syntax:**

```bash
review-analyzer query <PATTERN> <NODE_ID> [OPTIONS]
```

**Patterns:**

- `callers_of` - Find functions that call the target
- `callees_of` - Find functions called by the target
- `imports_of` - Find modules imported by the target
- `importers_of` - Find modules that import the target
- `tests_for` - Find tests related to the target

**Arguments:**

- `PATTERN` - Query pattern (required)
- `NODE_ID` - Target node identifier: function name, class name, or module name (required)

**Options:**

- `--repo PATH` - Repository path (default: current directory)

**Examples:**

```bash
# Find who calls parse_file
review-analyzer query callers_of parse_file

# Find what parse_file calls
review-analyzer query callees_of parse_file

# Find imports of a module
review-analyzer query imports_of review_analyzer.parser

# Find tests for a function
review-analyzer query tests_for parse_file
```

### `install`

Install MCP server configuration for AI coding platforms.

**Syntax:**

```bash
review-analyzer install [OPTIONS]
```

**Options:**

- `--platform PLATFORM` - Target platform: `claude`, `cursor`, or `all` (default: `all`)

**Examples:**

```bash
# Install for all platforms
review-analyzer install

# Install for Claude Desktop only
review-analyzer install --platform claude

# Install for Cursor only
review-analyzer install --platform cursor
```

**What it does:**

- Creates `.mcp.json` for Claude Desktop
- Sets up configuration for Cursor IDE
- Prepares MCP server to launch automatically when AI assistant starts

### `uninstall`

Remove MCP server configuration.

**Syntax:**

```bash
review-analyzer uninstall [OPTIONS]
```

**Options:**

- `--repo PATH` - Repository path (default: current directory)

**Examples:**

```bash
# Uninstall from current directory
review-analyzer uninstall

# Uninstall from specific repository
review-analyzer uninstall --repo /path/to/project
```

### `serve`

Start the MCP server manually.

**Syntax:**

```bash
review-analyzer serve [OPTIONS]
```

**Options:**

- `--repo PATH` - Repository root path (default: current directory)

**Examples:**

```bash
# Start server for current directory
review-analyzer serve

# Start server for specific repository
review-analyzer serve --repo /path/to/project
```

**What it does:**

- Starts an MCP server using stdio transport
- Exposes all MCP tools to the connected client
- Waits for JSON-RPC messages and responds with tool results

### `status`

Display graph statistics and health information.

**Syntax:**

```bash
review-analyzer status [OPTIONS]
```

**Options:**

- `--repo PATH` - Repository path (default: current directory)

**Examples:**

```bash
# Show status for current directory
review-analyzer status

# Show status for specific repository
review-analyzer status --repo /path/to/project
```

**What it shows:**

- Number of indexed files
- Number of nodes (functions, classes, modules)
- Number of edges (calls, imports, inheritance)
- Graph database location and size

## MCP Tools

When running as an MCP server, the following tools are exposed to AI assistants.

### Core Query Tools

#### `query_graph_tool`

Query the code graph for relationships.

**Parameters:**

- `pattern` (string, required) - Query pattern: `callers_of`, `callees_of`, `imports_of`, `importers_of`, `tests_for`
- `node_id` (string, optional) - Target node identifier (function/class/module name)
- `repo_root` (string, optional) - Repository root path (auto-detected if omitted)

**Returns:**

Dictionary with query results including matched nodes and relationships.

**Example:**

```python
query_graph_tool(
    pattern="callers_of",
    node_id="parse_file",
    repo_root="/path/to/project"
)
```

#### `semantic_search_nodes_tool`

Search for nodes by name or keyword.

**Parameters:**

- `query` (string, required) - Search query (function/class/module name or keyword)
- `limit` (int, optional) - Maximum results to return (default: 10)
- `repo_root` (string, optional) - Repository root path (auto-detected if omitted)

**Returns:**

Dictionary with search results including matched nodes and metadata.

**Example:**

```python
semantic_search_nodes_tool(
    query="authentication",
    limit=20,
    repo_root="/path/to/project"
)
```

### Review and Analysis Tools

#### `detect_changes_tool`

Detect code changes and analyze their impact.

**Parameters:**

- `base` (string, optional) - Git ref to diff against (default: `HEAD~1`)
- `repo_root` (string, optional) - Repository root path (auto-detected if omitted)

**Returns:**

Dictionary with detected changes and risk assessment.

**Example:**

```python
detect_changes_tool(
    base="main",
    repo_root="/path/to/project"
)
```

#### `get_review_context_tool`

Get review context for changed files.

**Parameters:**

- `changed_files` (list[str], optional) - List of changed file paths (auto-detected from git if omitted)
- `repo_root` (string, optional) - Repository root path (auto-detected if omitted)

**Returns:**

Dictionary with review context including file contents and metadata.

**Example:**

```python
get_review_context_tool(
    changed_files=["src/parser.py", "src/graph.py"],
    repo_root="/path/to/project"
)
```

#### `get_impact_radius_tool`

Get the impact radius of a code change.

**Parameters:**

- `node_id` (string, required) - Target node identifier (function/class name)
- `max_depth` (int, optional) - Maximum traversal depth (default: 3)
- `repo_root` (string, optional) - Repository root path (auto-detected if omitted)

**Returns:**

Dictionary with impact analysis including affected nodes.

**Example:**

```python
get_impact_radius_tool(
    node_id="parse_file",
    max_depth=3,
    repo_root="/path/to/project"
)
```

#### `get_affected_flows_tool`

Get execution flows affected by changes.

**Parameters:**

- `changed_nodes` (list[str], optional) - List of changed node identifiers (auto-detected from git if omitted)
- `repo_root` (string, optional) - Repository root path (auto-detected if omitted)

**Returns:**

Dictionary with affected execution flows.

**Example:**

```python
get_affected_flows_tool(
    changed_nodes=["parse_file", "CodeGraph.add_node"],
    repo_root="/path/to/project"
)
```

### Architecture Tools

#### `get_architecture_overview_tool`

Get high-level architecture overview of the codebase.

**Parameters:**

- `repo_root` (string, optional) - Repository root path (auto-detected if omitted)

**Returns:**

Dictionary with architecture overview and component summaries.

**Example:**

```python
get_architecture_overview_tool(
    repo_root="/path/to/project"
)
```

#### `list_communities_tool`

List detected code communities/clusters.

**Parameters:**

- `repo_root` (string, optional) - Repository root path (auto-detected if omitted)

**Returns:**

Dictionary with list of communities and their members.

**Example:**

```python
list_communities_tool(
    repo_root="/path/to/project"
)
```

### Refactoring Tools

#### `plan_rename_tool`

Plan a refactoring rename operation.

**Parameters:**

- `old_name` (string, required) - Current symbol name
- `new_name` (string, required) - Desired new symbol name
- `repo_root` (string, optional) - Repository root path (auto-detected if omitted)

**Returns:**

Dictionary with rename plan including affected locations.

**Example:**

```python
plan_rename_tool(
    old_name="parse_file",
    new_name="parse_source_file",
    repo_root="/path/to/project"
)
```

#### `find_dead_code_tool`

Find potentially unused code (dead code).

**Parameters:**

- `repo_root` (string, optional) - Repository root path (auto-detected if omitted)

**Returns:**

Dictionary with list of potentially dead code entities.

**Example:**

```python
find_dead_code_tool(
    repo_root="/path/to/project"
)
```

## Exit Codes

- `0` - Success
- `1` - General error or invalid usage
- `2` - Python version check failed (requires Python 3.10+)

## Environment Variables

- `REVIEW_ANALYZER_DATA_DIR` - Override graph storage location (default: `.review-analyzer/`)
- `REVIEW_ANALYZER_LOG_LEVEL` - Set logging level: `DEBUG`, `INFO`, `WARNING`, `ERROR` (default: `INFO`)

## See Also

- [Usage Guide](USAGE.md) - Detailed usage instructions
- [FAQ](FAQ.md) - Frequently asked questions
- [Troubleshooting](TROUBLESHOOTING.md) - Common issues and solutions
