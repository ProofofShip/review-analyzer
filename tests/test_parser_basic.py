"""Tests for the Tree-sitter parser module."""

import tempfile
from pathlib import Path

import pytest

from review_analyzer.parser import (
    EXTENSION_TO_LANGUAGE,
    SHEBANG_INTERPRETER_TO_LANGUAGE,
    CodeParser,
    EdgeInfo,
    NodeInfo,
    get_registered_languages,
    register_custom_language,
)


class TestLanguageMapping:
    """Test language extension and shebang mappings."""

    def test_extension_to_language_contains_common_languages(self):
        """Verify common language extensions are registered."""
        assert EXTENSION_TO_LANGUAGE[".py"] == "python"
        assert EXTENSION_TO_LANGUAGE[".js"] == "javascript"
        assert EXTENSION_TO_LANGUAGE[".ts"] == "typescript"
        assert EXTENSION_TO_LANGUAGE[".go"] == "go"
        assert EXTENSION_TO_LANGUAGE[".rs"] == "rust"
        assert EXTENSION_TO_LANGUAGE[".java"] == "java"

    def test_shebang_mapping_contains_common_interpreters(self):
        """Verify common shebang interpreters are registered."""
        assert SHEBANG_INTERPRETER_TO_LANGUAGE["bash"] == "bash"
        assert SHEBANG_INTERPRETER_TO_LANGUAGE["python3"] == "python"
        assert SHEBANG_INTERPRETER_TO_LANGUAGE["node"] == "javascript"
        assert SHEBANG_INTERPRETER_TO_LANGUAGE["ruby"] == "ruby"

    def test_get_registered_languages(self):
        """Test retrieving list of registered languages."""
        languages = get_registered_languages()
        assert isinstance(languages, list)
        assert "python" in languages
        assert "javascript" in languages
        assert "typescript" in languages


class TestCustomLanguageRegistry:
    """Test custom language registration."""

    def test_register_custom_language(self):
        """Test registering a custom language."""
        register_custom_language(
            name="erlang",
            extensions=[".erl", ".hrl"],
            grammar="erlang",
        )
        assert EXTENSION_TO_LANGUAGE[".erl"] == "erlang"
        assert EXTENSION_TO_LANGUAGE[".hrl"] == "erlang"

    def test_registered_custom_language_appears_in_list(self):
        """Test that custom languages appear in language list."""
        register_custom_language(
            name="testlang",
            extensions=[".test"],
            grammar="testlang",
        )
        languages = get_registered_languages()
        assert "testlang" in languages


class TestCodeParserInit:
    """Test CodeParser initialization."""

    def test_init_without_repo_root(self):
        """Test initializing parser without a repository root."""
        parser = CodeParser()
        assert parser._repo_root is None
        assert isinstance(parser._parsers, dict)
        assert len(parser._parsers) == 0

    def test_init_with_repo_root(self):
        """Test initializing parser with a repository root."""
        with tempfile.TemporaryDirectory() as tmpdir:
            parser = CodeParser(repo_root=Path(tmpdir))
            assert parser._repo_root == Path(tmpdir).resolve()


class TestLanguageDetection:
    """Test language detection from file paths."""

    def test_detect_language_python(self):
        """Test detecting Python files."""
        parser = CodeParser()
        assert parser.detect_language(Path("foo.py")) == "python"
        assert parser.detect_language(Path("bar.pyi")) == "python"

    def test_detect_language_javascript(self):
        """Test detecting JavaScript files."""
        parser = CodeParser()
        assert parser.detect_language(Path("foo.js")) == "javascript"
        assert parser.detect_language(Path("bar.jsx")) == "javascript"
        assert parser.detect_language(Path("baz.mjs")) == "javascript"

    def test_detect_language_typescript(self):
        """Test detecting TypeScript files."""
        parser = CodeParser()
        assert parser.detect_language(Path("foo.ts")) == "typescript"
        assert parser.detect_language(Path("bar.tsx")) == "tsx"

    def test_detect_language_go(self):
        """Test detecting Go files."""
        parser = CodeParser()
        assert parser.detect_language(Path("main.go")) == "go"

    def test_detect_language_rust(self):
        """Test detecting Rust files."""
        parser = CodeParser()
        assert parser.detect_language(Path("lib.rs")) == "rust"

    def test_detect_language_java(self):
        """Test detecting Java files."""
        parser = CodeParser()
        assert parser.detect_language(Path("Main.java")) == "java"

    def test_detect_language_unknown(self):
        """Test detecting unknown file types."""
        parser = CodeParser()
        assert parser.detect_language(Path("foo.txt")) is None
        assert parser.detect_language(Path("README.md")) is None

    def test_detect_language_case_insensitive(self):
        """Test that extension matching is case-insensitive."""
        parser = CodeParser()
        assert parser.detect_language(Path("FOO.PY")) == "python"
        assert parser.detect_language(Path("Bar.Js")) == "javascript"


class TestShebangDetection:
    """Test shebang-based language detection for extension-less files."""

    def _write_shebang_file(self, tmp_path: Path, name: str, content: str) -> Path:
        """Helper: write an extension-less file with content and return its path."""
        p = tmp_path / name
        p.write_text(content, encoding="utf-8")
        return p

    def test_detect_shebang_bin_bash(self, tmp_path):
        """Test detecting bash via #!/bin/bash."""
        parser = CodeParser()
        p = self._write_shebang_file(
            tmp_path, "deploy", "#!/bin/bash\nfoo() { echo hi; }\n"
        )
        assert parser.detect_language(p) == "bash"

    def test_detect_shebang_bin_sh_routed_to_bash(self, tmp_path):
        """Test that /bin/sh scripts are parsed through the bash grammar."""
        parser = CodeParser()
        p = self._write_shebang_file(
            tmp_path, "install-hook", "#!/bin/sh\necho hello\n"
        )
        assert parser.detect_language(p) == "bash"

    def test_detect_shebang_env_bash(self, tmp_path):
        """Test detecting bash via #!/usr/bin/env bash."""
        parser = CodeParser()
        p = self._write_shebang_file(
            tmp_path, "runner", "#!/usr/bin/env bash\nfoo() { echo hi; }\n"
        )
        assert parser.detect_language(p) == "bash"

    def test_detect_shebang_env_python3(self, tmp_path):
        """Test detecting Python via #!/usr/bin/env python3."""
        parser = CodeParser()
        p = self._write_shebang_file(
            tmp_path, "myapp", "#!/usr/bin/env python3\ndef main():\n    pass\n"
        )
        assert parser.detect_language(p) == "python"

    def test_detect_shebang_direct_python(self, tmp_path):
        """Test detecting Python via direct shebang #!/usr/bin/python3."""
        parser = CodeParser()
        p = self._write_shebang_file(
            tmp_path, "tool", "#!/usr/bin/python3\nprint('hi')\n"
        )
        assert parser.detect_language(p) == "python"

    def test_detect_shebang_node(self, tmp_path):
        """Test detecting JavaScript via #!/usr/bin/env node."""
        parser = CodeParser()
        p = self._write_shebang_file(
            tmp_path, "cli", "#!/usr/bin/env node\nconsole.log(1);\n"
        )
        assert parser.detect_language(p) == "javascript"

    def test_detect_shebang_env_dash_s_flag(self, tmp_path):
        """Test #!/usr/bin/env -S node --flag (Linux -S) resolves to the interpreter."""
        parser = CodeParser()
        p = self._write_shebang_file(
            tmp_path,
            "esm-tool",
            "#!/usr/bin/env -S node --experimental-vm-modules\n"
            "console.log('esm');\n",
        )
        assert parser.detect_language(p) == "javascript"

    def test_detect_shebang_ruby(self, tmp_path):
        """Test detecting Ruby via #!/usr/bin/env ruby."""
        parser = CodeParser()
        p = self._write_shebang_file(
            tmp_path, "script", "#!/usr/bin/env ruby\nputs 'hello'\n"
        )
        assert parser.detect_language(p) == "ruby"

    def test_detect_shebang_no_shebang(self, tmp_path):
        """Test that files without shebang return None."""
        parser = CodeParser()
        p = self._write_shebang_file(tmp_path, "README", "This is a readme file\n")
        assert parser.detect_language(p) is None

    def test_detect_shebang_unknown_interpreter(self, tmp_path):
        """Test that unknown interpreters return None."""
        parser = CodeParser()
        p = self._write_shebang_file(
            tmp_path, "weird", "#!/usr/bin/unknown\necho hi\n"
        )
        assert parser.detect_language(p) is None

    def test_extension_takes_precedence_over_shebang(self, tmp_path):
        """Test that files with extensions don't read shebang."""
        parser = CodeParser()
        # A .py file with a bash shebang should still be detected as Python
        p = tmp_path / "script.py"
        p.write_text("#!/bin/bash\nprint('hello')\n", encoding="utf-8")
        assert parser.detect_language(p) == "python"


class TestParseFile:
    """Test parse_file functionality."""

    def test_parse_file_returns_nodes_and_edges(self, tmp_path):
        """Test that parse_file returns tuple of nodes and edges."""
        parser = CodeParser()
        p = tmp_path / "test.py"
        p.write_text("def hello():\n    pass\n", encoding="utf-8")
        nodes, edges = parser.parse_file(p)
        assert isinstance(nodes, list)
        assert isinstance(edges, list)

    def test_parse_file_unknown_extension_returns_empty(self, tmp_path):
        """Test that unknown file types return empty results."""
        parser = CodeParser()
        p = tmp_path / "test.txt"
        p.write_text("Hello world\n", encoding="utf-8")
        nodes, edges = parser.parse_file(p)
        assert nodes == []
        assert edges == []

    def test_parse_file_creates_file_node(self, tmp_path):
        """Test that parse_file creates a File node with correct metadata."""
        parser = CodeParser()
        p = tmp_path / "test.py"
        p.write_text("def hello():\n    pass\n", encoding="utf-8")
        nodes, edges = parser.parse_file(p)
        assert len(nodes) >= 1
        file_node = nodes[0]
        assert file_node.kind == "File"
        assert file_node.name == "test.py"
        assert file_node.language == "python"
        assert file_node.line_start == 1

    def test_parse_file_nonexistent_returns_empty(self):
        """Test that nonexistent files return empty results."""
        parser = CodeParser()
        nodes, edges = parser.parse_file(Path("/nonexistent/file.py"))
        assert nodes == []
        assert edges == []


class TestParseSource:
    """Test parse_source functionality."""

    def test_parse_source_string(self):
        """Test parsing source code from a string."""
        parser = CodeParser()
        source = "def hello():\n    pass\n"
        nodes, edges = parser.parse_source(source, "python")
        assert isinstance(nodes, list)
        assert isinstance(edges, list)

    def test_parse_source_bytes(self):
        """Test parsing source code from bytes."""
        parser = CodeParser()
        source = b"def hello():\n    pass\n"
        nodes, edges = parser.parse_source(source, "python")
        assert isinstance(nodes, list)
        assert isinstance(edges, list)

    def test_parse_source_creates_file_node(self):
        """Test that parse_source creates a File node with correct metadata."""
        parser = CodeParser()
        source = "def hello():\n    pass\n"
        nodes, edges = parser.parse_source(source, "python", "test.py")
        assert len(nodes) >= 1
        file_node = nodes[0]
        assert file_node.kind == "File"
        assert file_node.name == "test.py"
        assert file_node.language == "python"

    def test_parse_source_with_different_languages(self):
        """Test parsing different languages."""
        parser = CodeParser()

        # Python
        nodes, _ = parser.parse_source("def foo(): pass", "python")
        assert len(nodes) >= 1
        assert nodes[0].language == "python"

        # JavaScript
        nodes, _ = parser.parse_source("function foo() {}", "javascript")
        assert len(nodes) >= 1
        assert nodes[0].language == "javascript"


class TestDataModels:
    """Test NodeInfo and EdgeInfo data models."""

    def test_node_info_creation(self):
        """Test creating NodeInfo instances."""
        node = NodeInfo(
            kind="Function",
            name="hello",
            file_path="test.py",
            line_start=1,
            line_end=5,
            language="python",
        )
        assert node.kind == "Function"
        assert node.name == "hello"
        assert node.file_path == "test.py"
        assert node.language == "python"
        assert node.parent_name is None
        assert node.is_test is False

    def test_node_info_with_optional_fields(self):
        """Test NodeInfo with optional fields."""
        node = NodeInfo(
            kind="Function",
            name="test_hello",
            file_path="test.py",
            line_start=1,
            line_end=5,
            language="python",
            parent_name="TestClass",
            params="(self)",
            return_type="None",
            is_test=True,
        )
        assert node.parent_name == "TestClass"
        assert node.params == "(self)"
        assert node.return_type == "None"
        assert node.is_test is True

    def test_edge_info_creation(self):
        """Test creating EdgeInfo instances."""
        edge = EdgeInfo(
            edge_type="CALLS",
            source="module.foo",
            target="module.bar",
            file_path="test.py",
            line=10,
        )
        assert edge.edge_type == "CALLS"
        assert edge.source == "module.foo"
        assert edge.target == "module.bar"
        assert edge.file_path == "test.py"
        assert edge.line == 10

    def test_node_info_extra_metadata(self):
        """Test NodeInfo extra metadata field."""
        node = NodeInfo(
            kind="Class",
            name="MyClass",
            file_path="test.py",
            line_start=1,
            line_end=10,
            language="python",
            extra={"abstract": True, "decorator": "@dataclass"},
        )
        assert node.extra["abstract"] is True
        assert node.extra["decorator"] == "@dataclass"

    def test_edge_info_extra_metadata(self):
        """Test EdgeInfo extra metadata field."""
        edge = EdgeInfo(
            edge_type="INHERITS",
            source="Child",
            target="Parent",
            file_path="test.py",
            line=5,
            extra={"visibility": "public"},
        )
        assert edge.extra["visibility"] == "public"
