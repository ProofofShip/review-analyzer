"""Configuration key names and normalization utilities.

This module provides standardized configuration key names used across
the analyzer and utilities for normalizing configuration keys from
various sources (environment variables, config files, etc.).
"""

from __future__ import annotations

import re
from pathlib import Path

# Standard configuration sections
SECTION_PARSER = "parser"
SECTION_GRAPH = "graph"
SECTION_ANALYSIS = "analysis"
SECTION_EMBEDDINGS = "embeddings"
SECTION_CACHE = "cache"

# Parser configuration keys
KEY_PARSER_EXCLUDED_PATHS = "parser.excluded_paths"
KEY_PARSER_FILE_EXTENSIONS = "parser.file_extensions"
KEY_PARSER_MAX_FILE_SIZE = "parser.max_file_size"
KEY_PARSER_ENCODING = "parser.encoding"

# Graph configuration keys
KEY_GRAPH_MAX_DEPTH = "graph.max_depth"
KEY_GRAPH_MAX_NODES = "graph.max_nodes"
KEY_GRAPH_ENGINE = "graph.engine"

# Analysis configuration keys
KEY_ANALYSIS_IMPACT_DEPTH = "analysis.impact_depth"
KEY_ANALYSIS_IMPACT_NODES = "analysis.impact_nodes"
KEY_ANALYSIS_SEARCH_RESULTS = "analysis.search_results"

# Embeddings configuration keys
KEY_EMBEDDINGS_MODEL = "embeddings.model"
KEY_EMBEDDINGS_BATCH_SIZE = "embeddings.batch_size"
KEY_EMBEDDINGS_DIMENSION = "embeddings.dimension"

# Cache configuration keys
KEY_CACHE_DIR = "cache.directory"
KEY_CACHE_MAX_SIZE = "cache.max_size"
KEY_CACHE_TTL = "cache.ttl"


def normalize_config_key(key: str) -> str:
    """Normalize a configuration key to canonical form.

    Converts various key formats (environment variables, kebab-case, camelCase)
    to a consistent lowercase dot-separated format.

    Rules applied in order:
    1. Strip surrounding whitespace.
    2. Insert ``_`` before an uppercase letter that immediately follows a
       lowercase letter or digit (handles camelCase: ``maxFileSize`` →
       ``max_File_Size``).  ALL-CAPS words are left intact at this stage.
    3. Lowercase the whole string.
    4. Replace hyphens with underscores (handles kebab-case).
    5. Replace underscores with dots (turns both ``_`` word-separators and
       section separators into dots).
    6. Collapse consecutive dots introduced by step 5.
    7. Strip leading/trailing dots.

    Examples:
        >>> normalize_config_key("PARSER_MAX_FILE_SIZE")
        'parser.max.file.size'
        >>> normalize_config_key("parser-max-file-size")
        'parser.max.file.size'
        >>> normalize_config_key("parser.maxFileSize")
        'parser.max.file.size'
        >>> normalize_config_key("parser.max_file_size")
        'parser.max.file.size'

    Args:
        key: Configuration key in any supported format.

    Returns:
        Normalized key in dot-separated lowercase format.
    """
    key = key.strip()
    if not key:
        return ""

    # camelCase → insert underscore only where lowercase/digit meets uppercase
    key = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", key)

    # Lowercase everything
    key = key.lower()

    # Hyphens → underscores
    key = key.replace("-", "_")

    # Underscores (now the only word-boundary separator) → dots
    key = key.replace("_", ".")

    # Collapse consecutive dots (e.g. from leading/trailing underscores)
    key = re.sub(r"\.+", ".", key)

    return key.strip(".")


def env_key_to_config_key(env_key: str, prefix: str = "RA_") -> str:
    """Convert an environment variable name to a configuration key.
    
    Args:
        env_key: Environment variable name (e.g., "RA_PARSER_MAX_FILE_SIZE")
        prefix: Expected prefix to strip (default: "RA_" for review-analyzer)
    
    Returns:
        Normalized configuration key
    
    Examples:
        >>> env_key_to_config_key("RA_PARSER_MAX_FILE_SIZE")
        'parser.max_file_size'
        >>> env_key_to_config_key("GRAPH_MAX_DEPTH", prefix="")
        'graph.max_depth'
    """
    if env_key.startswith(prefix):
        env_key = env_key[len(prefix):]
    return normalize_config_key(env_key)


def is_config_file_path(path: Path, patterns: list[str] | None = None) -> bool:
    """Check if a path matches known configuration file patterns.
    
    Args:
        path: Path to check
        patterns: Optional list of regex patterns to match against filename.
                  Defaults to common config file patterns.
    
    Returns:
        True if the path matches a configuration file pattern
    
    Examples:
        >>> is_config_file_path(Path("pyproject.toml"))
        True
        >>> is_config_file_path(Path(".review-analyzer.toml"))
        True
        >>> is_config_file_path(Path("config.yaml"))
        True
    """
    if patterns is None:
        patterns = [
            r"^pyproject\.toml$",
            r"^\.review-analyzer\.(?:toml|yaml|yml|json)$",
            r"^review-analyzer\.(?:toml|yaml|yml|json)$",
            r"^config\.(?:toml|yaml|yml|json)$",
        ]
    
    filename = path.name
    return any(re.match(pattern, filename, re.IGNORECASE) for pattern in patterns)
