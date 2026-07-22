"""CLI entry point for review-analyzer.

Usage:
    review-analyzer --version
    review-analyzer --help
    review-analyzer build [--repo PATH]
    review-analyzer query <pattern> <node-id> [--repo PATH]
    review-analyzer install [--platform PLATFORM]
    review-analyzer uninstall [--repo PATH]
    review-analyzer serve [--repo PATH]
    review-analyzer status [--repo PATH]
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
    build_parser.add_argument(
        "--full",
        action="store_true",
        help="Full rebuild (re-parse all files)",
    )
    
    # query command
    query_parser = subparsers.add_parser(
        "query",
        help="Query the code graph for relationships",
    )
    query_parser.add_argument(
        "pattern",
        type=str,
        choices=["callers_of", "callees_of", "imports_of", "importers_of", "tests_for"],
        help="Query pattern",
    )
    query_parser.add_argument(
        "node_id",
        type=str,
        help="Target node identifier (function/class/module name)",
    )
    query_parser.add_argument(
        "--repo",
        type=str,
        help="Repository path (default: current directory)",
    )
    
    # install command
    install_parser = subparsers.add_parser(
        "install",
        help="Install MCP server configuration for AI coding platforms",
    )
    install_parser.add_argument(
        "--platform",
        type=str,
        choices=["claude", "cursor", "all"],
        default="all",
        help="Target platform (default: all)",
    )
    
    # uninstall command
    uninstall_parser = subparsers.add_parser(
        "uninstall",
        help="Uninstall MCP server configuration",
    )
    uninstall_parser.add_argument(
        "--repo",
        type=str,
        help="Repository path (default: current directory)",
    )
    
    # serve command
    serve_parser = subparsers.add_parser(
        "serve",
        help="Start the MCP server (stdio transport)",
    )
    serve_parser.add_argument(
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
        print("Build command: graph indexing not yet implemented")
        print(f"  Repository: {args.repo or '.'}")
        if hasattr(args, 'full') and args.full:
            print("  Mode: full rebuild")
        else:
            print("  Mode: incremental update")
        sys.exit(0)
    
    elif args.command == "query":
        print(f"review-analyzer {_get_version()}")
        print("Query command: graph queries not yet implemented")
        print(f"  Pattern: {args.pattern}")
        print(f"  Node ID: {args.node_id}")
        print(f"  Repository: {args.repo or '.'}")
        sys.exit(0)
    
    elif args.command == "install":
        print(f"review-analyzer {_get_version()}")
        print("Install command: MCP configuration not yet implemented")
        print(f"  Platform: {args.platform}")
        print()
        print("This would write MCP server configuration to:")
        if args.platform in ("claude", "all"):
            print("  - .mcp.json (for Claude Desktop)")
        if args.platform in ("cursor", "all"):
            print("  - .cursorrules or CLAUDE.md (for Cursor)")
        sys.exit(0)
    
    elif args.command == "uninstall":
        print(f"review-analyzer {_get_version()}")
        print("Uninstall command: not yet implemented")
        print(f"  Repository: {args.repo or '.'}")
        sys.exit(0)
    
    elif args.command == "serve":
        print(f"review-analyzer {_get_version()}")
        print("Starting MCP server...")
        print(f"  Repository: {args.repo or '.'}")
        print()
        
        # Import and run the MCP server
        try:
            from review_analyzer.main import main as mcp_main
            mcp_main(repo_root=args.repo, transport="stdio")
        except KeyboardInterrupt:
            print("\nServer stopped by user")
            sys.exit(0)
        except Exception as e:
            print(f"Error starting MCP server: {e}")
            sys.exit(1)
    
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
