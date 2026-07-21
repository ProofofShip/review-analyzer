# review-analyzer

**Structural code review analysis using AST-based knowledge graphs**

`review-analyzer` is a Python tool that builds a knowledge graph of your codebase by parsing source files into abstract syntax trees (ASTs), extracting structural relationships between code entities, and providing analysis capabilities for code review workflows.

## Features

- **Multi-language AST parsing** via Tree-sitter
- **Knowledge graph representation** of code structure
- **Incremental analysis** for efficient updates
- **CLI interface** for building and querying graphs

## Requirements

- Python 3.10 or higher

## Installation

```bash
pip install review-analyzer
```

Or install from source:

```bash
git clone https://github.com/FrankDan77/review-analyzer.git
cd review-analyzer
pip install -e .
```

## Quick Start

```bash
# Build the analysis graph for your project
review-analyzer build

# Check graph statistics
review-analyzer status
```

## Usage

### Build Command

Parse your repository and build the code analysis graph:

```bash
review-analyzer build [--repo PATH]
```

**Options:**
- `--repo PATH`: Repository path to analyze (default: current directory)

### Status Command

Display graph statistics and health information:

```bash
review-analyzer status [--repo PATH]
```

**Options:**
- `--repo PATH`: Repository path (default: current directory)

## Development

Install development dependencies:

```bash
pip install -e ".[dev]"
```

Run tests:

```bash
pytest
```

## Project Structure

```
review-analyzer/
├── review_analyzer/          # Main package
│   ├── __init__.py          # Package initialization
│   ├── cli.py               # CLI entry point
│   ├── config.py            # Configuration management
│   ├── config_keys.py       # Configuration key definitions
│   ├── constants.py         # Constants and defaults
│   ├── parser.py            # Tree-sitter AST parser
│   └── graph.py             # In-memory knowledge graph
├── tests/                   # Test suite
├── pyproject.toml           # Project metadata and dependencies
├── LICENSE                  # MIT License
└── README.md                # This file
```

## License

MIT License - see [LICENSE](LICENSE) for details.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## Author

FrankDan77
