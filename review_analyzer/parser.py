"""Tree-sitter based multi-language code parser.

Extracts structural information (classes, functions, imports) from source files
using tree-sitter grammars loaded via tree-sitter-language-pack.
"""

from __future__ import annotations

import importlib
import logging
import math
import os
import subprocess
import sys
import threading
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Language extension mapping
# ---------------------------------------------------------------------------

EXTENSION_TO_LANGUAGE: dict[str, str] = {
    ".py": "python",
    ".pyi": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".ts": "typescript",
    ".tsx": "tsx",
    ".go": "go",
    ".rs": "rust",
    ".java": "java",
    ".kt": "kotlin",
    ".kts": "kotlin",
    ".cs": "csharp",
    ".rb": "ruby",
    ".cpp": "cpp",
    ".cc": "cpp",
    ".cxx": "cpp",
    ".c": "c",
    ".h": "c",
    ".hpp": "cpp",
    ".hh": "cpp",
    ".php": "php",
    ".scala": "scala",
    ".swift": "swift",
    ".sh": "bash",
    ".bash": "bash",
    ".zsh": "bash",
}

# Shebang interpreter → language mapping for extension-less Unix scripts.
# Each key is the **basename** of the interpreter path as it appears after
# ``#!`` (or after ``#!/usr/bin/env``).
SHEBANG_INTERPRETER_TO_LANGUAGE: dict[str, str] = {
    # POSIX / bash-compatible shells
    "bash": "bash",
    "sh": "bash",
    "zsh": "bash",
    "dash": "bash",
    # Python
    "python": "python",
    "python2": "python",
    "python3": "python",
    "pypy": "python",
    "pypy3": "python",
    # JavaScript via Node
    "node": "javascript",
    "nodejs": "javascript",
    # Ruby / PHP
    "ruby": "ruby",
    "php": "php",
}

# Maximum bytes to read from the head of a file when probing for a shebang.
_SHEBANG_PROBE_BYTES = 256

# ---------------------------------------------------------------------------
# Parser loading and probing
# ---------------------------------------------------------------------------

_DEFAULT_PARSER_LOAD_TIMEOUT_SECONDS = 5.0
_PARSER_PROBE_RESULTS: dict[str, bool] = {}
_PARSER_PROBE_LOCK = threading.Lock()
_EXPECTED_PARSER_LOAD_ERRORS = (ImportError, LookupError, OSError, ValueError)


def _parser_load_timeout_seconds() -> float:
    """Return a safe positive timeout for native grammar probes."""
    raw = os.environ.get(
        "RA_PARSER_LOAD_TIMEOUT_SECONDS",
        str(_DEFAULT_PARSER_LOAD_TIMEOUT_SECONDS),
    )
    try:
        timeout = float(raw)
    except ValueError:
        timeout = _DEFAULT_PARSER_LOAD_TIMEOUT_SECONDS
    if not math.isfinite(timeout) or timeout <= 0:
        timeout = _DEFAULT_PARSER_LOAD_TIMEOUT_SECONDS
    return timeout


def _run_parser_load_probe(grammar: str, timeout_seconds: float) -> bool:
    """Probe one native grammar in a disposable interpreter process."""
    code = (
        "from tree_sitter_language_pack import get_parser\n"
        "import sys\n"
        "get_parser(sys.argv[1])\n"
    )
    try:
        completed = subprocess.run(
            [sys.executable, "-I", "-c", code, grammar],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=timeout_seconds,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        logger.debug("tree-sitter parser probe failed for %s: %s", grammar, exc)
        return False
    return completed.returncode == 0


def _parser_load_probe_succeeds(
    grammar: str,
    timeout_seconds: float | None = None,
) -> bool:
    """Return a process-cached result for one bounded grammar probe.

    The lock deliberately covers the subprocess call: parallel parser users
    must not start duplicate probes for the same grammar while the first one
    is still running.
    """
    with _PARSER_PROBE_LOCK:
        cached = _PARSER_PROBE_RESULTS.get(grammar)
        if cached is not None:
            return cached
        timeout = (
            _parser_load_timeout_seconds()
            if timeout_seconds is None
            else timeout_seconds
        )
        result = _run_parser_load_probe(grammar, timeout)
        _PARSER_PROBE_RESULTS[grammar] = result
        if not result:
            logger.warning(
                "Skipping unavailable tree-sitter parser for %s",
                grammar,
            )
        return result


def _mark_parser_unavailable(grammar: str) -> None:
    """Prevent repeated parent-process loads after an expected failure."""
    with _PARSER_PROBE_LOCK:
        _PARSER_PROBE_RESULTS[grammar] = False


def _clear_parser_probe_cache() -> None:
    """Clear process-level probe state (used by focused tests)."""
    with _PARSER_PROBE_LOCK:
        _PARSER_PROBE_RESULTS.clear()


def _load_tree_sitter_parser(grammar: str):
    """Load a probed grammar, suppressing only known availability errors."""
    if not _parser_load_probe_succeeds(grammar):
        return None
    try:
        language_pack = importlib.import_module("tree_sitter_language_pack")
        return language_pack.get_parser(grammar)  # type: ignore[attr-defined]
    except _EXPECTED_PARSER_LOAD_ERRORS as exc:
        _mark_parser_unavailable(grammar)
        logger.debug("tree-sitter parser unavailable for %s: %s", grammar, exc)
        return None


# ---------------------------------------------------------------------------
# Data models for extracted entities
# ---------------------------------------------------------------------------


@dataclass
class NodeInfo:
    """Represents a structural node extracted from source code.
    
    Attributes:
        kind: Node type (File, Class, Function, Type, Test, Import)
        name: Node identifier
        file_path: Path to the source file
        line_start: Starting line number (1-indexed)
        line_end: Ending line number (1-indexed)
        language: Programming language
        parent_name: Optional enclosing class/module
        params: Optional function parameters
        return_type: Optional return type annotation
        modifiers: Optional visibility/scope modifiers
        is_test: Whether this is a test function/class
        extra: Additional metadata
    """
    kind: str
    name: str
    file_path: str
    line_start: int
    line_end: int
    language: str = ""
    parent_name: Optional[str] = None
    params: Optional[str] = None
    return_type: Optional[str] = None
    modifiers: Optional[str] = None
    is_test: bool = False
    extra: dict = field(default_factory=dict)


@dataclass
class EdgeInfo:
    """Represents a relationship between structural nodes.
    
    Attributes:
        edge_type: Relationship type (CALLS, IMPORTS_FROM, INHERITS, etc.)
        source: Source node qualified name
        target: Target node qualified name or path
        file_path: Path to the source file
        line: Line number where the relationship occurs
        extra: Additional metadata
    """
    edge_type: str  # CALLS, IMPORTS_FROM, INHERITS, IMPLEMENTS, CONTAINS, etc.
    source: str  # qualified name
    target: str  # qualified name or path
    file_path: str
    line: int = 0
    extra: dict = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Custom language registry (placeholder for future extension)
# ---------------------------------------------------------------------------

_CUSTOM_LANGUAGES: dict[str, Any] = {}


def register_custom_language(
    name: str,
    extensions: list[str],
    grammar: str,
    **kwargs,
) -> None:
    """Register a custom language for parsing.
    
    Allows users to extend the parser with additional tree-sitter grammars
    not bundled by default.
    
    Args:
        name: Language identifier (e.g., "erlang")
        extensions: File extensions (e.g., [".erl", ".hrl"])
        grammar: tree-sitter-language-pack grammar name
        **kwargs: Additional language-specific metadata
    
    Note:
        This is a placeholder for future custom language support.
        Full implementation will support node type mappings for functions,
        classes, imports, and calls.
    """
    _CUSTOM_LANGUAGES[name] = {
        "name": name,
        "extensions": extensions,
        "grammar": grammar,
        **kwargs,
    }
    for ext in extensions:
        EXTENSION_TO_LANGUAGE[ext.lower()] = name


def get_registered_languages() -> list[str]:
    """Return list of all registered language identifiers."""
    return sorted(set(EXTENSION_TO_LANGUAGE.values()))


# ---------------------------------------------------------------------------
# CodeParser class
# ---------------------------------------------------------------------------


class CodeParser:
    """Parses source files using Tree-sitter and extracts structural information."""

    def __init__(self, repo_root: Optional[Path] = None) -> None:
        """Initialize the parser.
        
        Args:
            repo_root: Optional repository root for resolving relative paths
                      and loading custom language configurations.
        """
        self._repo_root = Path(repo_root).resolve() if repo_root is not None else None
        self._parsers: dict[str, object] = {}
        self._extension_map: dict[str, str] = dict(EXTENSION_TO_LANGUAGE)

    def _get_parser(self, language: str):
        """Load and cache a tree-sitter parser for the given language.
        
        Args:
            language: Language identifier (e.g., "python", "javascript")
        
        Returns:
            Tree-sitter parser instance or None if unavailable
        """
        if language not in self._parsers:
            parser = _load_tree_sitter_parser(language)
            if parser is None:
                return None
            self._parsers[language] = parser
        return self._parsers[language]

    def detect_language(self, path: Path) -> Optional[str]:
        """Map a file path to its language name.

        Extension-based lookup is tried first. For extension-less files
        (typical for Unix scripts like ``bin/myapp`` or ``.git/hooks/pre-commit``)
        we fall back to reading the first line for a shebang. Files that
        already have a known extension are never re-read — shebang probing
        only runs when the extension lookup returns ``None`` **and** the path
        has no suffix at all.
        
        Args:
            path: File path to analyze
        
        Returns:
            Language identifier or None if language cannot be detected
        """
        suffix = path.suffix.lower()
        lang = self._extension_map.get(suffix)
        if lang is not None:
            return lang
        # Only probe shebang for files without any extension
        if suffix == "":
            return self._detect_language_from_shebang(path)
        return None

    @staticmethod
    def _detect_language_from_shebang(path: Path) -> Optional[str]:
        """Inspect the first line of ``path`` for a shebang interpreter.

        Returns the mapped language name or ``None`` if the file has no
        shebang, is unreadable, or names an interpreter we don't map.

        Accepted shapes::

            #!/bin/bash
            #!/usr/bin/env python3
            #!/usr/bin/env -S node --experimental-vm-modules
            #!/usr/bin/bash -e

        Only the basename of the interpreter is consulted. Trailing flags
        after the interpreter are ignored. Windows-style ``\\r\\n`` line
        endings are handled. Binary files read as garbage bytes simply
        fail the ``#!`` prefix check and return ``None``.
        """
        try:
            with path.open("rb") as fh:
                head = fh.read(_SHEBANG_PROBE_BYTES)
        except (OSError, PermissionError):
            return None
        if not head.startswith(b"#!"):
            return None

        # Take just the first line, stripped of leading "#!" and any
        # surrounding whitespace. Split on NUL to defend against accidental
        # binary content following a ``#!`` prefix.
        first_line = head.split(b"\n", 1)[0].split(b"\0", 1)[0]
        try:
            line = first_line[2:].decode("utf-8", errors="strict").strip()
        except UnicodeDecodeError:
            return None
        if not line:
            return None

        tokens = line.split()
        if not tokens:
            return None

        first = tokens[0]
        # `/usr/bin/env` indirection: the interpreter is the next token.
        # `/usr/bin/env -S node --flag` is also valid — skip any leading
        # ``-`` options after env.
        if first.endswith("/env") or first == "env":
            interpreter_token: Optional[str] = None
            for tok in tokens[1:]:
                if tok.startswith("-"):
                    # ``-S`` takes no argument in most envs; skip and continue.
                    continue
                interpreter_token = tok
                break
            if interpreter_token is None:
                return None
            interpreter = interpreter_token.rsplit("/", 1)[-1]
        else:
            # Direct form: ``#!/bin/bash`` or ``#!/usr/local/bin/python3``.
            interpreter = first.rsplit("/", 1)[-1]

        return SHEBANG_INTERPRETER_TO_LANGUAGE.get(interpreter)

    def parse_file(self, path: Path) -> tuple[list[NodeInfo], list[EdgeInfo]]:
        """Parse a single file and return extracted nodes and edges.
        
        Args:
            path: Path to the source file
        
        Returns:
            Tuple of (nodes, edges) extracted from the file
        """
        try:
            source = path.read_bytes()
        except (OSError, PermissionError):
            return [], []
        return self.parse_bytes(path, source)

    def parse_bytes(
        self,
        path: Path,
        source: bytes,
    ) -> tuple[list[NodeInfo], list[EdgeInfo]]:
        """Parse pre-read bytes and return extracted nodes and edges.

        This avoids re-reading the file from disk, eliminating TOCTOU gaps
        when the caller has already read the bytes (e.g. for hashing).
        
        Args:
            path: File path (for language detection and metadata)
            source: Raw file content as bytes
        
        Returns:
            Tuple of (nodes, edges) extracted from the source
        """
        language = self.detect_language(path)
        if not language:
            return [], []

        parser = self._get_parser(language)
        if parser is None:
            return [], []

        # Parse the source into an AST
        # Full extraction logic will be implemented in future issues
        # For now, return a File node as a placeholder
        file_node = NodeInfo(
            kind="File",
            name=path.name,
            file_path=str(path),
            line_start=1,
            line_end=len(source.decode("utf-8", errors="replace").splitlines()),
            language=language,
        )
        return [file_node], []

    def parse_source(
        self,
        source: str | bytes,
        language: str,
        file_path: str = "<string>",
    ) -> tuple[list[NodeInfo], list[EdgeInfo]]:
        """Parse source code from a string or bytes.
        
        Args:
            source: Source code as string or bytes
            language: Language identifier (e.g., "python", "javascript")
            file_path: Virtual file path for metadata (default: "<string>")
        
        Returns:
            Tuple of (nodes, edges) extracted from the source
        """
        if isinstance(source, str):
            source_bytes = source.encode("utf-8")
        else:
            source_bytes = source

        parser = self._get_parser(language)
        if parser is None:
            return [], []

        # Parse the source into an AST
        # Full extraction logic will be implemented in future issues
        # For now, return a File node as a placeholder
        file_node = NodeInfo(
            kind="File",
            name=Path(file_path).name,
            file_path=file_path,
            line_start=1,
            line_end=len(source_bytes.decode("utf-8", errors="replace").splitlines()),
            language=language,
        )
        return [file_node], []


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

__all__ = [
    "CodeParser",
    "NodeInfo",
    "EdgeInfo",
    "EXTENSION_TO_LANGUAGE",
    "SHEBANG_INTERPRETER_TO_LANGUAGE",
    "register_custom_language",
    "get_registered_languages",
]
