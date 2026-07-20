"""CLI entry point for review-analyzer.

Usage:
    review-analyzer --version
    review-analyzer --help
    review-analyzer build
    review-analyzer status
"""

from __future__ import annotations

import sys

# Python version check — must come before any other imports
if sys.version_info < (3, 10):
    print("review-analyzer requires Python 3.10 or higher.")
    print(f"  You are running Python {sys.version}")
    print()
    print("Install Python 3.10+: https://www.python.org/downloads/")
    sys.exit(1)

import argparse
from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as pkg_version


def _get_version() -> str:
    """Get the installed package version."""
    try:
        return pkg_version("review-analyzer")
    except PackageNotFoundError:
        pass
    # Fallback: read __version__ directly from the package
    try:
        from . import __version__
        return __version__
    except ImportError:
        pass
    return "dev"


def main() -> None:
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        prog="review-analyzer",
        description="Structural code review analysis using AST-based knowledge graphs",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    
    parser.add_argument(
        "--version",
        action="version",
        version=f"review-analyzer {_get_version()}",
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # build command
    build_parser = subparsers.add_parser(
        "build",
        help="Build the code analysis graph for the current repository",
    )
    build_parser.add_argument(
        "--repo",
        type=str,
        help="Repository path (default: current directory)",
    )
    
    # status command
    status_parser = subparsers.add_parser(
        "status",
        help="Display graph statistics and health information",
    )
    status_parser.add_argument(
        "--repo",
        type=str,
        help="Repository path (default: current directory)",
    )
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(0)
    
    if args.command == "build":
        print(f"review-analyzer {_get_version()}")
        print("Build command: not yet implemented")
        print(f"  Repository: {args.repo or '.'}")
        sys.exit(0)
    
    elif args.command == "status":
        print(f"review-analyzer {_get_version()}")
        print("Status command: not yet implemented")
        print(f"  Repository: {args.repo or '.'}")
        sys.exit(0)
    
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
