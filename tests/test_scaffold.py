"""Tests for the project scaffold and basic functionality."""

import subprocess
import sys
from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as pkg_version


def test_package_version():
    """Test that the package version is accessible."""
    try:
        from review_analyzer import __version__
        assert __version__ is not None
        assert isinstance(__version__, str)
        assert len(__version__) > 0
    except ImportError as e:
        raise AssertionError(f"Failed to import review_analyzer: {e}")


def test_cli_entry_point():
    """Test that the CLI entry point is installed and accessible."""
    result = subprocess.run(
        [sys.executable, "-m", "review_analyzer.cli", "--version"],
        capture_output=True,
        text=True,
        timeout=5,
    )
    assert result.returncode == 0, f"CLI failed with code {result.returncode}"
    assert "review-analyzer" in result.stdout, f"Version output missing: {result.stdout}"


def test_cli_help():
    """Test that the CLI help command works."""
    result = subprocess.run(
        [sys.executable, "-m", "review_analyzer.cli", "--help"],
        capture_output=True,
        text=True,
        timeout=5,
    )
    assert result.returncode == 0, f"Help command failed with code {result.returncode}"
    assert "usage:" in result.stdout.lower(), "Help text missing usage"
    assert "build" in result.stdout.lower(), "Help text missing 'build' command"
    assert "status" in result.stdout.lower(), "Help text missing 'status' command"


def test_cli_build_placeholder():
    """Test that the build command runs (placeholder implementation)."""
    result = subprocess.run(
        [sys.executable, "-m", "review_analyzer.cli", "build"],
        capture_output=True,
        text=True,
        timeout=5,
    )
    assert result.returncode == 0, f"Build command failed with code {result.returncode}"
    assert "review-analyzer" in result.stdout, f"Build output missing: {result.stdout}"


def test_cli_status_placeholder():
    """Test that the status command runs (placeholder implementation)."""
    result = subprocess.run(
        [sys.executable, "-m", "review_analyzer.cli", "status"],
        capture_output=True,
        text=True,
        timeout=5,
    )
    assert result.returncode == 0, f"Status command failed with code {result.returncode}"
    assert "review-analyzer" in result.stdout, f"Status output missing: {result.stdout}"


def test_python_version_check():
    """Test that the package enforces Python 3.10+ requirement."""
    # This test verifies the version check exists in the CLI module
    from review_analyzer import cli
    
    # Check that sys.version_info is checked
    import inspect
    source = inspect.getsource(cli)
    assert "sys.version_info" in source, "Python version check missing from CLI"
    assert "(3, 10)" in source, "Python 3.10 requirement not enforced"


def test_package_structure():
    """Test that the package structure is correct."""
    import review_analyzer
    import review_analyzer.cli
    
    # Verify modules are importable
    assert hasattr(review_analyzer, "__version__")
    assert hasattr(review_analyzer.cli, "main")
    
    # Verify main is callable
    assert callable(review_analyzer.cli.main)
