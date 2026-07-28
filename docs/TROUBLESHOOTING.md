# Troubleshooting Guide

This guide covers common issues and their solutions when using review-analyzer.

## Installation Issues

### Command Not Found

**Problem:** After installing, the `review-analyzer` command is not found.

**Solution:**

The installation directory is not on your PATH. Try one of these approaches:

1. **Run as a Python module:**
   ```bash
   python -m review_analyzer --version
   ```

2. **Install with pipx (recommended):**
   ```bash
   pip uninstall review-analyzer
   pipx install review-analyzer
   ```

3. **Add pip's bin directory to PATH:**
   ```bash
   # Find the installation location
   pip show review-analyzer
   
   # Add the bin directory to your PATH in ~/.bashrc or ~/.zshrc
   export PATH="$HOME/.local/bin:$PATH"
   ```

### Python Version Error

**Problem:** Error message "review-analyzer requires Python 3.10 or higher."

**Solution:**

Check your Python version:

```bash
python --version
```

If you have Python 3.10+ but it's not the default, try:

```bash
python3.10 -m pip install review-analyzer
python3.10 -m review_analyzer --version
```

Or create an alias in your shell configuration:

```bash
alias review-analyzer="python3.10 -m review_analyzer"
```

### Import Errors

**Problem:** `ModuleNotFoundError` or `ImportError` when running review-analyzer.

**Solution:**

Reinstall with dependencies:

```bash
pip uninstall review-analyzer
pip install --upgrade review-analyzer
```

If you're using a virtual environment, make sure it's activated before installing.

## Configuration Issues

### MCP Configuration Not Found

**Problem:** AI assistant doesn't recognize the MCP server.

**Solution:**

1. Make sure you ran `install` in the correct directory:
   ```bash
   cd /path/to/your/project
   review-analyzer install
   ```

2. Check that `.mcp.json` was created:
   ```bash
   ls .mcp.json
   ```

3. Restart your AI assistant completely (quit and reopen).

### MCP Server Fails to Start

**Problem:** AI assistant reports that the MCP server failed to start.

**Solution:**

1. Try starting the server manually to see the error:
   ```bash
   review-analyzer serve
   ```

2. Check that the repository path is correct in `.mcp.json`.

3. Verify that review-analyzer is installed and accessible:
   ```bash
   which review-analyzer
   review-analyzer --version
   ```

4. If using a virtual environment, reinstall after activating:
   ```bash
   source venv/bin/activate
   review-analyzer install
   ```

## Graph Building Issues

### Build Command Hangs

**Problem:** `review-analyzer build` appears to hang or takes a very long time.

**Solution:**

1. Check if you have a very large codebase. Building the graph for thousands of files can take 1-2 minutes initially.

2. Check that you're not accidentally indexing large dependency directories. Add ignore patterns to your `pyproject.toml`:

   ```toml
   [tool.review-analyzer]
   ignore_patterns = [
       "**/node_modules/**",
       "**/__pycache__/**",
       "**/venv/**",
       "**/dist/**",
       "**/build/**",
   ]
   ```

3. Try with a specific directory to verify it's working:
   ```bash
   review-analyzer build --repo /path/to/small/project
   ```

### No Nodes Found

**Problem:** `review-analyzer status` shows 0 nodes after building.

**Solution:**

1. Check that your repository contains supported file types:
   ```bash
   review-analyzer build
   review-analyzer status
   ```

2. Verify the repository path:
   ```bash
   review-analyzer build --repo .
   ```

3. Check for ignore patterns that might be excluding all files.

4. Try a full rebuild:
   ```bash
   review-analyzer build --full
   ```

### Graph Appears Outdated

**Problem:** Queries return stale results after making code changes.

**Solution:**

Run an incremental update:

```bash
review-analyzer build
```

Or force a full rebuild:

```bash
review-analyzer build --full
```

## Query Issues

### Query Returns No Results

**Problem:** `review-analyzer query` returns empty results for a function you know exists.

**Solution:**

1. Check that the graph is built:
   ```bash
   review-analyzer status
   ```

2. Verify the node name is correct (case-sensitive):
   ```bash
   review-analyzer query callers_of MyFunction
   ```

3. Try searching first to find the exact name:
   ```bash
   # Use MCP tool through AI assistant
   semantic_search_nodes_tool(query="MyFunction")
   ```

4. Rebuild the graph if results seem stale:
   ```bash
   review-analyzer build --full
   ```

### Query Pattern Not Recognized

**Problem:** Error message "Unknown pattern: <pattern>."

**Solution:**

Use one of the supported patterns:
- `callers_of`
- `callees_of`
- `imports_of`
- `importers_of`
- `tests_for`

Example:

```bash
review-analyzer query callers_of my_function
```

## MCP Tool Issues

### Tools Not Available in AI Assistant

**Problem:** AI assistant doesn't show review-analyzer tools.

**Solution:**

1. Verify installation:
   ```bash
   cat .mcp.json
   ```

2. Restart your AI assistant completely.

3. Check that the MCP server is configured correctly in the AI assistant's settings.

4. Try manually starting the server to verify it works:
   ```bash
   review-analyzer serve
   ```

### Tool Returns Errors

**Problem:** MCP tools return error messages when called from AI assistant.

**Solution:**

1. Check that the graph is built:
   ```bash
   review-analyzer status
   ```

2. Build the graph if needed:
   ```bash
   review-analyzer build
   ```

3. Check the tool parameters match the expected types (see [Commands Reference](COMMANDS.md)).

4. Try the equivalent CLI command to see if it's a graph issue:
   ```bash
   review-analyzer query callers_of my_function
   ```

## Performance Issues

### Build Takes Too Long

**Problem:** Initial build takes more than a few minutes.

**Solution:**

1. Check how many files are being indexed:
   ```bash
   find . -type f -name "*.py" -o -name "*.js" | wc -l
   ```

2. Add ignore patterns for large dependency directories:
   ```toml
   [tool.review-analyzer]
   ignore_patterns = [
       "**/node_modules/**",
       "**/venv/**",
       "**/.git/**",
   ]
   ```

3. Consider if you need to index the entire repository or just specific subdirectories:
   ```bash
   review-analyzer build --repo ./src
   ```

### High Memory Usage

**Problem:** review-analyzer uses too much memory.

**Solution:**

1. This is typically only an issue with very large codebases (10,000+ files).

2. Add more aggressive ignore patterns.

3. Process subdirectories separately if needed.

## File Permission Issues

### Cannot Write to Directory

**Problem:** "Permission denied" when trying to create `.review-analyzer/`.

**Solution:**

1. Check directory permissions:
   ```bash
   ls -la
   ```

2. Make sure you have write access to the project directory.

3. If working in a read-only location, use a different directory:
   ```bash
   export REVIEW_ANALYZER_DATA_DIR=/path/to/writable/location
   review-analyzer build
   ```

### Cannot Read Source Files

**Problem:** Build fails with "Permission denied" for source files.

**Solution:**

1. Check file permissions:
   ```bash
   ls -la /path/to/file
   ```

2. Make sure the files are readable by your user.

## Platform-Specific Issues

### macOS: Code Signing Issues

**Problem:** macOS blocks review-analyzer as an unidentified developer.

**Solution:**

This should not happen with pip-installed Python packages, but if it does:

1. Check if you're using the system Python (not recommended).

2. Install Python 3.10+ from python.org or use homebrew:
   ```bash
   brew install python@3.10
   ```

3. Reinstall review-analyzer with the new Python.

### Windows: Path Issues

**Problem:** Path separators cause issues on Windows.

**Solution:**

1. Use forward slashes in paths:
   ```bash
   review-analyzer build --repo C:/Users/Name/project
   ```

2. Or use raw strings in Python code:
   ```python
   r"C:\Users\Name\project"
   ```

### Linux: AppArmor or SELinux Restrictions

**Problem:** Security policies block file access.

**Solution:**

1. Check if security policies are preventing file access:
   ```bash
   sudo ausearch -m avc -ts recent
   ```

2. Adjust policies if needed, or run review-analyzer with appropriate permissions.

## Getting Help

If you've tried these solutions and still have issues:

1. Check the [FAQ](FAQ.md) for more common questions.

2. Review the [Usage Guide](USAGE.md) for detailed usage information.

3. Open an issue on GitHub with:
   - review-analyzer version: `review-analyzer --version`
   - Python version: `python --version`
   - Operating system
   - Complete error message
   - Steps to reproduce

   GitHub Issues: https://github.com/FrankDan77/review-analyzer/issues

## Diagnostic Commands

These commands help diagnose issues:

```bash
# Check version
review-analyzer --version

# Check Python version
python --version

# Verify installation
python -m review_analyzer --version

# Check graph status
review-analyzer status

# Test MCP server
review-analyzer serve

# Check configuration
cat .mcp.json

# Check environment
env | grep REVIEW_ANALYZER
```

## Clean Slate

If all else fails, start fresh:

```bash
# Remove graph data
rm -rf .review-analyzer/

# Uninstall and reinstall
pip uninstall review-analyzer
pip install --upgrade review-analyzer

# Reconfigure
review-analyzer install

# Rebuild graph
review-analyzer build --full
```
