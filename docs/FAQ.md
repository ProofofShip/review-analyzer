# Frequently Asked Questions

## General

### What is review-analyzer?

review-analyzer is a code analysis tool that builds a structural knowledge graph of your codebase. It parses source files into abstract syntax trees (ASTs), extracts relationships between code entities (functions, classes, modules), and provides query and analysis capabilities through both CLI and MCP server interfaces.

### What languages does it support?

Currently supported languages include:

- Python (`.py`)
- JavaScript (`.js`, `.jsx`)
- TypeScript (`.ts`, `.tsx`)
- Go (`.go`)
- Rust (`.rs`)
- Java (`.java`)
- C/C++ (`.c`, `.cpp`, `.h`, `.hpp`)
- C# (`.cs`)
- Ruby (`.rb`)
- PHP (`.php`)

Additional languages can be supported through Tree-sitter grammar extensions.

### How is this different from a language server (LSP)?

Language servers focus on real-time editing features like auto-completion, go-to-definition, and inline diagnostics. They typically run per-session and optimize for low-latency responses during code editing.

review-analyzer focuses on structural analysis for code review workflows. It builds a persistent knowledge graph that survives across sessions and provides insights about code relationships, impact analysis, and architectural patterns. The graph is optimized for queries like "what would break if I change this function?" rather than "show me completions for this variable."

### Do I need to rebuild the graph every time I make changes?

No. The `build` command supports incremental updates, which means it only re-parses files that have changed since the last build. This makes updates very fast (typically a few seconds even for large codebases).

## Installation and Setup

### How do I know if review-analyzer is installed correctly?

Run:

```bash
review-analyzer --version
```

If you see the version number, the installation was successful.

### What does `review-analyzer install` do?

The `install` command creates configuration files that allow AI coding assistants (like Claude Desktop or Cursor) to automatically launch the review-analyzer MCP server and use its tools. It does not modify your code or install system-wide configuration.

### Can I use review-analyzer without an AI assistant?

Yes! The CLI commands (`build`, `query`, `status`) work independently of any AI assistant. The MCP server is only needed if you want to use review-analyzer through an AI coding assistant.

### Do I need to install it in every project?

No. You install review-analyzer once as a Python package (via pip). The `install` command is run once per project to set up MCP configuration for that specific project.

## Usage

### How long does it take to build the graph?

Build time depends on the size of your codebase:

- Small projects (< 100 files): A few seconds
- Medium projects (100-1000 files): 10-30 seconds
- Large projects (> 1000 files): 30-90 seconds

Incremental updates are much faster, typically completing in 1-5 seconds.

### Where is the graph stored?

By default, the graph is stored in `.review-analyzer/graph.db` inside your repository root. You can override this location using the `REVIEW_ANALYZER_DATA_DIR` environment variable.

### Can I commit the graph to version control?

It's not recommended. The graph database is binary and can be large. It's better to add `.review-analyzer/` to your `.gitignore` and let each developer build their own local graph.

### How do I update the graph after making code changes?

Run:

```bash
review-analyzer build
```

This performs an incremental update, re-parsing only the files that changed.

### What queries can I perform?

review-analyzer supports several query patterns:

- **callers_of** - Find functions that call a specific function
- **callees_of** - Find functions called by a specific function
- **imports_of** - Find modules imported by a file
- **importers_of** - Find files that import a module
- **tests_for** - Find tests related to a function or class

See [Commands Reference](COMMANDS.md) for complete details.

## MCP Server

### What is MCP?

MCP (Model Context Protocol) is a standard for AI assistants to interact with external tools and data sources. The review-analyzer MCP server exposes code analysis capabilities to AI assistants through this protocol.

### Do I need to manually start the MCP server?

Usually, no. When you run `review-analyzer install`, it configures your AI assistant to automatically start the MCP server when needed. You can also start it manually with `review-analyzer serve` if you're testing or debugging.

### How does the MCP server communicate?

The MCP server uses stdio (standard input/output) transport. It reads JSON-RPC messages from stdin and writes responses to stdout. This is the standard MCP communication method.

### Can multiple AI assistants use the same MCP server?

Each AI assistant instance typically launches its own MCP server process. This ensures isolation and prevents conflicts between concurrent sessions.

## Troubleshooting

### The `review-analyzer` command is not found

This usually means the installation directory is not on your PATH. Try:

```bash
python -m review_analyzer --version
```

If that works, you can either:
1. Add the pip install directory to your PATH
2. Always run commands as `python -m review_analyzer <command>`
3. Reinstall using `pipx` instead of `pip`

### I get a "Python 3.10 or higher required" error

review-analyzer requires Python 3.10 or later. Check your Python version:

```bash
python --version
```

If you have an older version, install Python 3.10+ from [python.org](https://www.python.org/downloads/).

### The graph seems outdated

Run an incremental update:

```bash
review-analyzer build
```

If that doesn't help, try a full rebuild:

```bash
review-analyzer build --full
```

### I can't find documentation for a specific command

See the [Commands Reference](COMMANDS.md) for complete command documentation.

### The MCP server isn't working

Check:

1. Did you run `review-analyzer install` in your project directory?
2. Does `.mcp.json` exist in your project root?
3. Did you restart your AI assistant after running `install`?
4. Can you run `review-analyzer serve` manually without errors?

For more detailed troubleshooting, see [Troubleshooting Guide](TROUBLESHOOTING.md).

## Performance

### Will review-analyzer slow down my IDE?

No. review-analyzer runs as a separate process (the MCP server) and only performs work when explicitly invoked by your AI assistant. It does not monitor file changes in the background or hook into your IDE's editing pipeline.

### How much disk space does the graph use?

Graph size varies by codebase, but typically:

- Small projects: 1-10 MB
- Medium projects: 10-50 MB
- Large projects: 50-200 MB

The graph is stored in a SQLite database, which is very space-efficient.

### Can I use review-analyzer on very large codebases?

Yes. review-analyzer has been tested on codebases with thousands of files. The graph build may take a minute or two initially, but incremental updates remain fast.

## Privacy and Security

### Does review-analyzer send my code anywhere?

No. review-analyzer runs entirely locally. It does not send your code or graph data to any external service.

### Is my code stored in the graph?

The graph stores structural information (function names, class names, relationships) but not the full source code. You can inspect the graph database at `.review-analyzer/graph.db` using any SQLite viewer.

### Can I delete the graph safely?

Yes. Deleting `.review-analyzer/` is always safe. You can rebuild the graph at any time by running `review-analyzer build`.

## Contributing

### How can I contribute to review-analyzer?

Contributions are welcome! Please:

1. Fork the repository on GitHub
2. Create a feature branch
3. Make your changes with tests
4. Submit a pull request

See the project README for more details.

### How do I report a bug?

Open an issue on GitHub: https://github.com/FrankDan77/review-analyzer/issues

Please include:
- review-analyzer version (`review-analyzer --version`)
- Python version (`python --version`)
- Operating system
- Steps to reproduce the issue

## See Also

- [Usage Guide](USAGE.md) - Detailed usage instructions
- [Commands Reference](COMMANDS.md) - Complete command documentation
- [Troubleshooting](TROUBLESHOOTING.md) - Common issues and solutions
