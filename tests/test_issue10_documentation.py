"""Tests for issue #10 documentation deliverables."""

from pathlib import Path

ROOT = Path(__file__).parents[1]


def test_readme_has_required_sections():
    """README must have Quick Start, Commands, and Configuration sections."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")

    required_sections = [
        "# review-analyzer",
        "## Features",
        "## Requirements",
        "## Installation",
        "## Quick Start",
        "## Commands",
        "## Configuration",
        "## MCP Tools",
        "## Project Structure",
        "## Documentation",
        "## Development",
        "## License",
    ]

    for section in required_sections:
        assert section in readme, f"README.md is missing section: {section}"


def test_readme_has_proper_installation_instructions():
    """README must have clear installation instructions."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")

    assert "pip install review-analyzer" in readme
    assert "git clone" in readme
    assert "review-analyzer install" in readme


def test_readme_has_mcp_tools_documented():
    """README must document all MCP tools."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")

    expected_tools = [
        "query_graph_tool",
        "semantic_search_nodes_tool",
        "detect_changes_tool",
        "get_review_context_tool",
        "get_impact_radius_tool",
        "get_affected_flows_tool",
        "get_architecture_overview_tool",
        "list_communities_tool",
        "plan_rename_tool",
        "find_dead_code_tool",
    ]

    for tool in expected_tools:
        assert tool in readme, f"README.md is missing MCP tool: {tool}"


def test_usage_guide_exists_and_has_content():
    """docs/USAGE.md must exist with proper structure."""
    usage_path = ROOT / "docs" / "USAGE.md"
    assert usage_path.exists(), "docs/USAGE.md does not exist"

    usage = usage_path.read_text(encoding="utf-8")

    required_sections = [
        "# Usage Guide",
        "## Installation",
        "## Getting Started",
        "## Core Workflows",
        "## Advanced Usage",
    ]

    for section in required_sections:
        assert section in usage, f"USAGE.md is missing section: {section}"


def test_commands_reference_exists_and_has_content():
    """docs/COMMANDS.md must exist with complete command documentation."""
    commands_path = ROOT / "docs" / "COMMANDS.md"
    assert commands_path.exists(), "docs/COMMANDS.md does not exist"

    commands = commands_path.read_text(encoding="utf-8")

    # Check for CLI commands
    cli_commands = ["build", "query", "install", "uninstall", "serve", "status"]
    for cmd in cli_commands:
        assert cmd in commands, f"COMMANDS.md is missing CLI command: {cmd}"

    # Check for MCP tools section
    assert "MCP Tools" in commands


def test_faq_exists_and_has_content():
    """docs/FAQ.md must exist with common questions."""
    faq_path = ROOT / "docs" / "FAQ.md"
    assert faq_path.exists(), "docs/FAQ.md does not exist"

    faq = faq_path.read_text(encoding="utf-8")

    required_sections = [
        "# Frequently Asked Questions",
        "## General",
        "## Installation and Setup",
        "## Usage",
    ]

    for section in required_sections:
        assert section in faq, f"FAQ.md is missing section: {section}"

    expected_questions = [
        "What is review-analyzer?",
        "What languages does it support?",
    ]

    for question in expected_questions:
        assert question in faq, f"FAQ.md is missing question: {question}"


def test_troubleshooting_exists_and_has_content():
    """docs/TROUBLESHOOTING.md must exist with common issues."""
    ts_path = ROOT / "docs" / "TROUBLESHOOTING.md"
    assert ts_path.exists(), "docs/TROUBLESHOOTING.md does not exist"

    troubleshooting = ts_path.read_text(encoding="utf-8")

    required_sections = [
        "# Troubleshooting Guide",
        "## Installation Issues",
        "## Configuration Issues",
        "## Graph Building Issues",
    ]

    for section in required_sections:
        assert section in troubleshooting, (
            f"TROUBLESHOOTING.md is missing section: {section}"
        )


def test_changelog_has_0_1_0_entry():
    """CHANGELOG.md must have a 0.1.0 initial entry."""
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")

    assert "## [0.1.0]" in changelog, "CHANGELOG.md is missing 0.1.0 entry"
    assert "2026-07-28" in changelog, "CHANGELOG.md is missing release date"
    assert "### Added" in changelog, "CHANGELOG.md is missing Added section"


def test_all_documentation_files_exist():
    """All required documentation files must exist."""
    required_files = [
        ROOT / "README.md",
        ROOT / "docs" / "USAGE.md",
        ROOT / "docs" / "COMMANDS.md",
        ROOT / "docs" / "FAQ.md",
        ROOT / "docs" / "TROUBLESHOOTING.md",
        ROOT / "CHANGELOG.md",
    ]

    for doc_file in required_files:
        assert doc_file.exists(), f"Required documentation file missing: {doc_file}"


def test_all_documentation_is_non_empty():
    """All documentation files must have substantial content."""
    doc_files = [
        ROOT / "README.md",
        ROOT / "docs" / "USAGE.md",
        ROOT / "docs" / "COMMANDS.md",
        ROOT / "docs" / "FAQ.md",
        ROOT / "docs" / "TROUBLESHOOTING.md",
        ROOT / "CHANGELOG.md",
    ]

    for doc_file in doc_files:
        if doc_file.exists():
            content = doc_file.read_text(encoding="utf-8")
            assert len(content) > 500, (
                f"{doc_file.name} is too short (< 500 chars); likely a stub"
            )


def test_documentation_cross_references():
    """README must link to all doc files."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")

    for keyword in ("USAGE.md", "COMMANDS.md", "FAQ.md", "TROUBLESHOOTING.md"):
        assert keyword in readme, f"README.md does not reference {keyword}"


def test_readme_has_author_and_license():
    """README must specify author and license."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")

    assert "FrankDan77" in readme, "README.md is missing author"
    assert "MIT" in readme, "README.md is missing license info"


def test_documentation_has_no_ai_generation_phrases():
    """Documentation must not contain AI-generation attribution phrases."""
    doc_files = [
        ROOT / "README.md",
        ROOT / "docs" / "USAGE.md",
        ROOT / "docs" / "COMMANDS.md",
        ROOT / "docs" / "FAQ.md",
        ROOT / "docs" / "TROUBLESHOOTING.md",
        ROOT / "CHANGELOG.md",
    ]

    forbidden_phrases = [
        "generated by ai",
        "written by claude",
        "created by chatgpt",
        "ai-generated",
        "co-authored-by: claude",
    ]

    for doc_file in doc_files:
        if doc_file.exists():
            content = doc_file.read_text(encoding="utf-8").lower()
            for phrase in forbidden_phrases:
                assert phrase not in content, (
                    f"{doc_file.name} contains forbidden phrase: {phrase}"
                )
