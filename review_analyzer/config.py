"""Configuration loading from environment and pyproject.toml.

This module provides utilities to load configuration from:
1. Environment variables (prefixed with RA_)
2. pyproject.toml [tool.review-analyzer] section
3. Standalone .review-analyzer.toml files

Environment variables take precedence over file-based configuration.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

if sys.version_info >= (3, 11):
    import tomllib
else:
    try:
        import tomli as tomllib  # type: ignore[import-not-found,no-redef]
    except ImportError:
        tomllib = None  # type: ignore[assignment]

from .config_keys import env_key_to_config_key, normalize_config_key


class Config:
    """Configuration container with layered loading.
    
    Configuration is loaded in order of precedence:
    1. Environment variables (RA_* prefix)
    2. pyproject.toml [tool.review-analyzer]
    3. .review-analyzer.toml
    4. Defaults from constants module
    """
    
    def __init__(
        self,
        config_file: Path | None = None,
        repo_root: Path | None = None,
    ):
        """Initialize configuration.
        
        Args:
            config_file: Optional explicit config file path
            repo_root: Repository root for finding pyproject.toml
        """
        self._data: dict[str, Any] = {}
        self._repo_root = repo_root or Path.cwd()
        
        # Load from files first (lower precedence)
        if config_file:
            self._load_from_file(config_file)
        else:
            # Try pyproject.toml first
            pyproject = self._repo_root / "pyproject.toml"
            if pyproject.exists():
                self._load_from_pyproject(pyproject)
            
            # Then try standalone config
            standalone = self._repo_root / ".review-analyzer.toml"
            if standalone.exists():
                self._load_from_file(standalone)
        
        # Load from environment (higher precedence)
        self._load_from_env()
    
    def _load_from_pyproject(self, path: Path) -> None:
        """Load configuration from pyproject.toml [tool.review-analyzer] section."""
        if tomllib is None:
            return
        
        try:
            with open(path, "rb") as f:
                data = tomllib.load(f)
            
            tool_config = data.get("tool", {}).get("review-analyzer", {})
            if tool_config:
                self._merge_config(tool_config)
        except (OSError, Exception):
            # Silently skip on read/parse errors
            pass
    
    def _load_from_file(self, path: Path) -> None:
        """Load configuration from a standalone TOML file."""
        if tomllib is None:
            return
        
        try:
            with open(path, "rb") as f:
                data = tomllib.load(f)
            self._merge_config(data)
        except (OSError, Exception):
            pass
    
    def _load_from_env(self) -> None:
        """Load configuration from RA_* environment variables."""
        for key, value in os.environ.items():
            if key.startswith("RA_"):
                config_key = env_key_to_config_key(key)
                # Try to parse as int, float, or keep as string
                parsed_value = self._parse_env_value(value)
                self._set_nested(config_key, parsed_value)
    
    def _parse_env_value(self, value: str) -> Any:
        """Parse environment variable value to appropriate type."""
        # Try boolean
        if value.lower() in ("true", "yes", "1", "on"):
            return True
        if value.lower() in ("false", "no", "0", "off"):
            return False
        
        # Try int
        try:
            return int(value)
        except ValueError:
            pass
        
        # Try float
        try:
            return float(value)
        except ValueError:
            pass
        
        # Keep as string
        return value
    
    def _merge_config(self, data: dict[str, Any], prefix: str = "") -> None:
        """Recursively merge nested configuration dictionaries."""
        for key, value in data.items():
            full_key = f"{prefix}.{key}" if prefix else key
            normalized_key = normalize_config_key(full_key)
            
            if isinstance(value, dict):
                self._merge_config(value, normalized_key)
            else:
                self._set_nested(normalized_key, value)
    
    def _set_nested(self, key: str, value: Any) -> None:
        """Set a nested configuration value using dot notation."""
        parts = key.split(".")
        current = self._data
        
        for part in parts[:-1]:
            if part not in current:
                current[part] = {}
            current = current[part]
        
        current[parts[-1]] = value
    
    def _get_nested(self, key: str, default: Any = None) -> Any:
        """Get a nested configuration value using dot notation."""
        parts = key.split(".")
        current = self._data
        
        for part in parts:
            if not isinstance(current, dict) or part not in current:
                return default
            current = current[part]
        
        return current
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get a configuration value by key.
        
        Args:
            key: Configuration key in dot notation (e.g., "parser.max_file_size")
            default: Default value if key not found
        
        Returns:
            Configuration value or default
        
        Examples:
            >>> config = Config()
            >>> config.get("parser.max_file_size", 10485760)
            10485760
        """
        normalized_key = normalize_config_key(key)
        return self._get_nested(normalized_key, default)
    
    def get_int(self, key: str, default: int = 0) -> int:
        """Get an integer configuration value."""
        value = self.get(key, default)
        try:
            return int(value)
        except (TypeError, ValueError):
            return default
    
    def get_float(self, key: str, default: float = 0.0) -> float:
        """Get a float configuration value."""
        value = self.get(key, default)
        try:
            return float(value)
        except (TypeError, ValueError):
            return default
    
    def get_bool(self, key: str, default: bool = False) -> bool:
        """Get a boolean configuration value."""
        value = self.get(key, default)
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            return value.lower() in ("true", "yes", "1", "on")
        return bool(value)
    
    def get_str(self, key: str, default: str = "") -> str:
        """Get a string configuration value."""
        value = self.get(key, default)
        return str(value) if value is not None else default
    
    def get_list(self, key: str, default: list[Any] | None = None) -> list[Any]:
        """Get a list configuration value."""
        value = self.get(key, default)
        if isinstance(value, list):
            return value
        return default if default is not None else []
    
    def to_dict(self) -> dict[str, Any]:
        """Export all configuration as a dictionary."""
        return self._data.copy()


def load_config(
    config_file: Path | None = None,
    repo_root: Path | None = None,
) -> Config:
    """Load configuration from files and environment.
    
    Args:
        config_file: Optional explicit config file path
        repo_root: Repository root for finding pyproject.toml
    
    Returns:
        Loaded configuration object
    
    Examples:
        >>> config = load_config()
        >>> max_depth = config.get_int("graph.max_depth", 15)
    """
    return Config(config_file=config_file, repo_root=repo_root)
