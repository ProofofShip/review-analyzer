"""Shared constants and configuration defaults for review-analyzer.

This module defines constants used throughout the analyzer, including:
- File extensions for supported languages
- Default paths and cache directories
- Analysis limits and thresholds
- Environment variable configuration with bounds checking
"""

from __future__ import annotations

import math
import os
from pathlib import Path

# ---------------------------------------------------------------------------
# File extensions and language detection
# ---------------------------------------------------------------------------
SUPPORTED_EXTENSIONS: frozenset[str] = frozenset({
    # Python
    ".py", ".pyi",
    # JavaScript/TypeScript
    ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs",
    # Java/JVM
    ".java", ".kt", ".kts", ".scala",
    # C/C++
    ".c", ".cc", ".cpp", ".cxx", ".h", ".hpp", ".hxx",
    # Go
    ".go",
    # Rust
    ".rs",
    # Ruby
    ".rb",
    # PHP
    ".php",
    # C#
    ".cs",
    # Shell
    ".sh", ".bash", ".zsh",
    # Config/Data
    ".json", ".yaml", ".yml", ".toml", ".xml",
})

# Configuration file extensions
CONFIG_EXTENSIONS: frozenset[str] = frozenset({
    ".toml", ".yaml", ".yml", ".json", ".properties", ".ini", ".conf",
})

# Documentation file extensions
DOC_EXTENSIONS: frozenset[str] = frozenset({
    ".md", ".rst", ".txt", ".adoc",
})

# ---------------------------------------------------------------------------
# Default paths and directories
# ---------------------------------------------------------------------------
DEFAULT_CACHE_DIR_NAME = ".review-analyzer"
DEFAULT_DB_NAME = "graph.db"
DEFAULT_EMBEDDINGS_DIR_NAME = "embeddings"
DEFAULT_CONFIG_FILE_NAME = ".review-analyzer.toml"


def get_default_cache_dir(repo_root: Path | None = None) -> Path:
    """Get the default cache directory for the analyzer.
    
    Args:
        repo_root: Repository root path. If None, uses current directory.
    
    Returns:
        Path to the cache directory (typically <repo_root>/.review-analyzer)
    """
    if repo_root is None:
        repo_root = Path.cwd()
    return repo_root / DEFAULT_CACHE_DIR_NAME


def get_default_db_path(repo_root: Path | None = None) -> Path:
    """Get the default database path.
    
    Args:
        repo_root: Repository root path. If None, uses current directory.
    
    Returns:
        Path to the graph database file
    """
    return get_default_cache_dir(repo_root) / DEFAULT_DB_NAME


# ---------------------------------------------------------------------------
# Security-sensitive keywords
# ---------------------------------------------------------------------------
SECURITY_KEYWORDS: frozenset[str] = frozenset({
    "auth", "login", "password", "token", "session", "crypt", "secret",
    "credential", "permission", "sql", "query", "execute", "connect",
    "socket", "request", "http", "sanitize", "validate", "encrypt",
    "decrypt", "hash", "sign", "verify", "admin", "privilege",
    "injection", "xss", "csrf", "access", "role",
})

# ---------------------------------------------------------------------------
# Environment variable helpers
# ---------------------------------------------------------------------------
def _bounded_int_env(
    name: str,
    default: int,
    *,
    lower: int | None = None,
    upper: int | None = None,
) -> int:
    """Read an integer from environment with optional bounds checking.
    
    Args:
        name: Environment variable name
        default: Default value if not set or invalid
        lower: Optional minimum value (exclusive)
        upper: Optional maximum value (exclusive)
    
    Returns:
        Parsed integer value within bounds, or default if invalid
    """
    raw = os.environ.get(name)
    if raw is None:
        return default
    try:
        value = int(raw)
    except (TypeError, ValueError):
        return default
    if lower is not None and value <= lower:
        return default
    if upper is not None and value >= upper:
        return default
    return value


def _bounded_float_env(
    name: str,
    default: float,
    *,
    lower: float,
    upper: float,
) -> float:
    """Read a finite float strictly inside (lower, upper).
    
    Invalid environment configuration falls back to the documented default
    instead of making graph traversal unbounded or failing during import.
    
    Args:
        name: Environment variable name
        default: Default value if not set or invalid
        lower: Minimum value (exclusive)
        upper: Maximum value (exclusive)
    
    Returns:
        Parsed float value within bounds, or default if invalid
    """
    raw = os.environ.get(name)
    if raw is None:
        return default
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return default
    if not math.isfinite(value) or not lower < value < upper:
        return default
    return value


# ---------------------------------------------------------------------------
# Configurable analysis limits (override via environment variables)
# ---------------------------------------------------------------------------
# Maximum number of nodes to return in impact analysis
MAX_IMPACT_NODES = _bounded_int_env("RA_MAX_IMPACT_NODES", 500, lower=0, upper=10000)

# Maximum depth for impact radius traversal
MAX_IMPACT_DEPTH = _bounded_int_env("RA_MAX_IMPACT_DEPTH", 2, lower=0, upper=10)

# Maximum depth for general graph traversal (BFS)
MAX_BFS_DEPTH = _bounded_int_env("RA_MAX_BFS_DEPTH", 15, lower=0, upper=50)

# Maximum search results to return
MAX_SEARCH_RESULTS = _bounded_int_env("RA_MAX_SEARCH_RESULTS", 20, lower=1, upper=1000)

# Maximum file size to parse (in bytes, default 10MB)
MAX_FILE_SIZE = _bounded_int_env("RA_MAX_FILE_SIZE", 10 * 1024 * 1024, lower=0)

# Graph traversal engine: "sql" (SQLite-based) or "networkx" (in-memory)
GRAPH_ENGINE = os.environ.get("RA_GRAPH_ENGINE", "sql")

# ---------------------------------------------------------------------------
# Impact-radius scoring weights
# ---------------------------------------------------------------------------
# Edge type weights for impact analysis.
# Higher weights = stronger coupling = higher impact propagation.
# These differ from community clustering affinity weights by design.
IMPACT_EDGE_WEIGHTS: dict[str, float] = {
    "CALLS": 1.0,
    "INHERITS": 0.9,
    "OVERRIDES": 0.9,
    "IMPLEMENTS": 0.9,
    "TESTED_BY": 0.7,
    "REFERENCES": 0.6,
    "DEPENDS_ON": 0.6,
    "IMPORTS_FROM": 0.5,
    "CONTAINS": 0.3,
}

# Default weight for edge types not in IMPACT_EDGE_WEIGHTS
IMPACT_DEFAULT_EDGE_WEIGHT = 0.5

# Depth decay factor: score *= decay^depth at each hop
IMPACT_DEPTH_DECAY = _bounded_float_env(
    "RA_IMPACT_DEPTH_DECAY", 0.6, lower=0.0, upper=1.0,
)

# Minimum score threshold: nodes below this are excluded from results
IMPACT_SCORE_FLOOR = _bounded_float_env(
    "RA_IMPACT_SCORE_FLOOR", 0.05, lower=0.0, upper=1.0,
)

# ---------------------------------------------------------------------------
# Parser defaults
# ---------------------------------------------------------------------------
DEFAULT_PARSER_ENCODING = "utf-8"
DEFAULT_PARSER_ERRORS = "replace"  # Error handling for text decoding

# Default paths to exclude from parsing
DEFAULT_EXCLUDED_PATHS: frozenset[str] = frozenset({
    ".git", ".svn", ".hg", ".bzr",
    "node_modules", "venv", ".venv", "env", ".env",
    "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache",
    "build", "dist", "target", "out", ".next",
    ".idea", ".vscode", ".vs",
})
