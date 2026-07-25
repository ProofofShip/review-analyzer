"""Tools for code review context, affected flows, and change detection."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from review_analyzer.graph import CodeGraph


def detect_changes(
    changed_files: list[str] | None = None,
    base: str = "HEAD~1",
    include_source: bool = False,
    max_depth: int = 2,
    repo_root: str | None = None,
    detail_level: str = "standard",
) -> dict[str, Any]:
    """Detect changes and produce risk-scored review guidance.
    
    Primary tool for code review. Maps git diffs to affected functions,
    flows, and test coverage gaps. Returns priority-ordered review
    guidance with risk scores.
    
    Args:
        base: Git ref to diff against (default: HEAD~1).
        changed_files: Explicit list of changed file paths (relative to repo
            root). Auto-detected from git diff if omitted.
        include_source: If True, include source code snippets for changed
            functions. Default: False.
        max_depth: Impact radius depth for BFS traversal. Default: 2.
        repo_root: Repository root path. Auto-detected if omitted.
        detail_level: Output detail level. "standard" returns full analysis;
            "minimal" returns only summary, risk_score, changed_file_count,
            test_gap_count, and top 3 review priorities (text only).
            Default: "standard".
    
    Returns:
        Risk-scored analysis with changed functions, affected flows,
        test gaps, and review priorities.
    """
    if repo_root is None:
        repo_root = str(Path.cwd())
    
    root = Path(repo_root)
    graph = CodeGraph()
    
    # Auto-detect changed files from git if not provided
    if changed_files is None:
        changed_files = _detect_changed_files(root, base)
    
    if not changed_files:
        return {
            "status": "ok",
            "summary": "No changed files detected.",
            "risk_score": 0.0,
            "changed_functions": [],
            "affected_flows": [],
            "test_gaps": [],
            "review_priorities": [],
        }
    
    # Analyze impact
    impacted_nodes = []
    changed_nodes = []
    for file_path in changed_files:
        abs_path = str(root / file_path)
        # Get all nodes for this file
        file_nodes = [n for n in graph.all_nodes() if n.path == abs_path]
        changed_nodes.extend(file_nodes)
        
        # Get impact radius
        for node in file_nodes:
            deps = graph.traverse_bfs(node.id, max_depth=max_depth)
            impacted_nodes.extend(deps)
    
    # Calculate risk score
    risk_score = _calculate_risk_score(changed_nodes, impacted_nodes)
    
    # Find test gaps
    test_gaps = _find_test_gaps(changed_nodes, graph)
    
    # Generate review priorities
    review_priorities = _generate_review_priorities(
        changed_nodes, impacted_nodes, test_gaps
    )
    
    if detail_level == "minimal":
        top_priorities = [
            p.get("name", "") for p in review_priorities[:3]
        ]
        return {
            "status": "ok",
            "summary": (
                f"Detected changes in {len(changed_files)} file(s). "
                f"Risk score: {risk_score:.2f}. "
                f"{len(test_gaps)} test gap(s) found."
            ),
            "risk_score": risk_score,
            "changed_file_count": len(changed_files),
            "test_gap_count": len(test_gaps),
            "review_priorities": top_priorities,
        }
    
    # Standard detail level
    changed_functions = [
        {
            "name": node.name,
            "qualified_name": node.id,
            "file_path": node.path,
            "line_start": node.span[0],
            "line_end": node.span[1],
            "kind": node.kind,
        }
        for node in changed_nodes
        if node.kind == "Function"
    ]
    
    if include_source:
        for func in changed_functions:
            fp = func.get("file_path")
            ls = func.get("line_start")
            le = func.get("line_end")
            if fp and ls and le:
                func["source"] = _read_source_lines(Path(fp), ls, le)
    
    return {
        "status": "ok",
        "summary": (
            f"Analyzed {len(changed_files)} changed file(s). "
            f"Risk score: {risk_score:.2f}. "
            f"{len(changed_functions)} function(s) changed, "
            f"{len(impacted_nodes)} node(s) impacted, "
            f"{len(test_gaps)} test gap(s) found."
        ),
        "risk_score": risk_score,
        "changed_files": changed_files,
        "changed_functions": changed_functions,
        "affected_flows": [],  # Placeholder for flow analysis
        "test_gaps": test_gaps,
        "review_priorities": review_priorities,
    }


def get_review_context(
    changed_files: list[str] | None = None,
    max_depth: int = 2,
    include_source: bool = True,
    max_lines_per_file: int = 200,
    repo_root: str | None = None,
    base: str = "HEAD~1",
    detail_level: str = "standard",
) -> dict[str, Any]:
    """Generate a focused review context from changed files.
    
    Builds a token-optimized subgraph + source snippets for code review.
    
    Args:
        changed_files: Files to review (auto-detected from git diff if omitted).
        max_depth: Impact radius depth (default: 2).
        include_source: Whether to include source code snippets (default: True).
        max_lines_per_file: Max source lines per file in output (default: 200).
        repo_root: Repository root path. Auto-detected if omitted.
        base: Git ref for change detection (default: HEAD~1).
        detail_level: Output detail level. "standard" returns full context;
            "minimal" returns summary, risk level, changed/impacted file counts,
            top 5 key entity names, test gap count, and next tool suggestions.
            Default: "standard".
    
    Returns:
        Structured review context with subgraph, source snippets, and
        review guidance.
    """
    if repo_root is None:
        repo_root = str(Path.cwd())
    
    root = Path(repo_root)
    graph = CodeGraph()
    
    if changed_files is None:
        changed_files = _detect_changed_files(root, base)
    
    if not changed_files:
        return {
            "status": "ok",
            "summary": "No changes detected. Nothing to review.",
            "context": {},
        }
    
    # Build impact analysis
    changed_nodes = []
    impacted_nodes = []
    impacted_files = set()
    
    for file_path in changed_files:
        abs_path = str(root / file_path)
        file_nodes = [n for n in graph.all_nodes() if n.path == abs_path]
        changed_nodes.extend(file_nodes)
        
        for node in file_nodes:
            deps = graph.traverse_bfs(node.id, max_depth=max_depth)
            impacted_nodes.extend(deps)
            for dep in deps:
                impacted_files.add(dep.path)
    
    if detail_level == "minimal":
        impacted_count = len(impacted_nodes)
        if impacted_count > 20:
            risk = "high"
        elif impacted_count > 5:
            risk = "medium"
        else:
            risk = "low"
        
        key_entities = [n.name for n in changed_nodes[:5]]
        test_gaps = _find_test_gaps(changed_nodes, graph)
        
        return {
            "status": "ok",
            "summary": (
                f"Review context for {len(changed_files)} changed file(s):\n"
                f"  - Risk: {risk}\n"
                f"  - {len(impacted_nodes)} impacted nodes "
                f"in {len(impacted_files)} files"
            ),
            "risk": risk,
            "changed_file_count": len(changed_files),
            "impacted_file_count": len(impacted_files),
            "key_entities": key_entities,
            "test_gaps": len(test_gaps),
            "next_tool_suggestions": [
                "detect_changes",
                "get_affected_flows",
                "get_impact_radius",
            ],
        }
    
    # Build full context
    context: dict[str, Any] = {
        "changed_files": changed_files,
        "impacted_files": sorted(impacted_files),
        "graph": {
            "changed_nodes": [_node_to_dict(n) for n in changed_nodes],
            "impacted_nodes": [_node_to_dict(n) for n in impacted_nodes],
        },
    }
    
    # Add source snippets
    if include_source:
        snippets = {}
        for file_path in changed_files:
            abs_path = root / file_path
            if abs_path.is_file():
                try:
                    lines = abs_path.read_text(errors="replace").splitlines()
                    if len(lines) <= max_lines_per_file:
                        snippets[file_path] = "\n".join(
                            f"{i+1}: {line}" for i, line in enumerate(lines)
                        )
                    else:
                        snippets[file_path] = "\n".join(
                            f"{i+1}: {line}" 
                            for i, line in enumerate(lines[:max_lines_per_file])
                        ) + f"\n... ({len(lines) - max_lines_per_file} more lines)"
                except (OSError, UnicodeDecodeError):
                    snippets[file_path] = "(could not read file)"
        context["source_snippets"] = snippets
    
    # Generate review guidance
    test_gaps = _find_test_gaps(changed_nodes, graph)
    guidance = _generate_review_guidance(
        changed_nodes, impacted_nodes, test_gaps, impacted_files
    )
    context["review_guidance"] = guidance
    
    summary = (
        f"Review context for {len(changed_files)} changed file(s):\n"
        f"  - {len(changed_nodes)} directly changed nodes\n"
        f"  - {len(impacted_nodes)} impacted nodes "
        f"in {len(impacted_files)} files\n\n"
        f"Review guidance:\n{guidance}"
    )
    
    return {
        "status": "ok",
        "summary": summary,
        "context": context,
    }


# Helper functions

def _detect_changed_files(root: Path, base: str) -> list[str]:
    """Detect changed files using git diff."""
    import subprocess
    
    try:
        result = subprocess.run(
            ["git", "diff", "--name-only", base],
            capture_output=True,
            text=True,
            cwd=str(root),
            timeout=5,
        )
        if result.returncode == 0:
            files = [
                line.strip() 
                for line in result.stdout.strip().split("\n") 
                if line.strip()
            ]
            return files
    except (subprocess.SubprocessError, FileNotFoundError):
        pass
    
    return []


def _calculate_risk_score(
    changed_nodes: list, impacted_nodes: list
) -> float:
    """Calculate a risk score based on change impact."""
    if not changed_nodes:
        return 0.0
    
    # Base score on number of impacted nodes
    base_score = min(len(impacted_nodes) / 10.0, 5.0)
    
    # Add penalty for changes to many functions
    func_count = sum(1 for n in changed_nodes if n.kind == "Function")
    func_penalty = min(func_count / 5.0, 2.0)
    
    return min(base_score + func_penalty, 10.0)


def _find_test_gaps(nodes: list, graph: CodeGraph) -> list[dict[str, Any]]:
    """Find functions without test coverage."""
    gaps = []
    
    for node in nodes:
        if node.kind == "Function":
            is_test = node.metadata.get("is_test", False)
            if not is_test:
                # Check if there are any test nodes calling this function
                callers = graph.neighbors(node.id, direction="in")
                has_test = any(c.metadata.get("is_test", False) for c in callers)
                
                if not has_test:
                    gaps.append({
                        "name": node.name,
                        "qualified_name": node.id,
                        "file_path": node.path,
                    })
    
    return gaps


def _generate_review_priorities(
    changed_nodes: list, impacted_nodes: list, test_gaps: list
) -> list[dict[str, Any]]:
    """Generate priority-ordered review items."""
    priorities = []
    
    # High-impact functions without tests
    for gap in test_gaps:
        priorities.append({
            "name": gap["name"],
            "qualified_name": gap["qualified_name"],
            "priority": "high",
            "reason": "Changed function lacks test coverage",
        })
    
    # Functions with wide blast radius
    for node in changed_nodes:
        if node.kind == "Function":
            impact_count = sum(
                1 for n in impacted_nodes 
                if n.path != node.path
            )
            if impact_count > 10:
                priorities.append({
                    "name": node.name,
                    "qualified_name": node.id,
                    "priority": "high",
                    "reason": f"Wide blast radius ({impact_count} external impacts)",
                })
    
    return priorities


def _generate_review_guidance(
    changed_nodes: list, 
    impacted_nodes: list, 
    test_gaps: list,
    impacted_files: set,
) -> str:
    """Generate review guidance text."""
    guidance_parts = []
    
    if test_gaps:
        guidance_parts.append(
            f"- {len(test_gaps)} changed function(s) lack test coverage"
        )
    
    if len(impacted_nodes) > 20:
        guidance_parts.append(
            f"- Wide blast radius: {len(impacted_nodes)} nodes impacted. "
            "Review callers and dependents carefully."
        )
    
    if len(impacted_files) > 3:
        guidance_parts.append(
            f"- Changes impact {len(impacted_files)} other files. "
            "Consider splitting into smaller PRs."
        )
    
    if not guidance_parts:
        guidance_parts.append(
            "- Changes appear well-contained with minimal blast radius."
        )
    
    return "\n".join(guidance_parts)


def _read_source_lines(path: Path, start: int, end: int) -> str:
    """Read source code lines from a file."""
    try:
        lines = path.read_text(errors="replace").splitlines()
        start_idx = max(0, start - 1)
        end_idx = min(len(lines), end)
        return "\n".join(
            f"{i + 1}: {lines[i]}" 
            for i in range(start_idx, end_idx)
        )
    except (OSError, UnicodeDecodeError):
        return "(could not read file)"


def _node_to_dict(node) -> dict[str, Any]:
    """Convert a node to a dictionary."""
    return {
        "id": node.id,
        "name": node.name,
        "qualified_name": node.id,
        "kind": node.kind,
        "file_path": node.path,
        "line_start": node.span[0],
        "line_end": node.span[1],
        "is_test": node.metadata.get("is_test", False),
    }
