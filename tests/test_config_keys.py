"""Tests for configuration key names and normalization utilities."""

import unittest
from pathlib import Path

from review_analyzer import config_keys as ck


class TestSectionConstants(unittest.TestCase):
    def test_sections_defined(self):
        self.assertEqual(ck.SECTION_PARSER, "parser")
        self.assertEqual(ck.SECTION_GRAPH, "graph")
        self.assertEqual(ck.SECTION_ANALYSIS, "analysis")
        self.assertEqual(ck.SECTION_EMBEDDINGS, "embeddings")
        self.assertEqual(ck.SECTION_CACHE, "cache")


class TestKeyConstants(unittest.TestCase):
    def test_all_keys_use_dot_notation(self):
        """Config key values should be dot-separated strings."""
        for name in dir(ck):
            if name.startswith("KEY_"):
                value = getattr(ck, name)
                self.assertIsInstance(value, str)
                self.assertIn(".", value, f"{name} = {value!r} should use dot notation")

    def test_parser_keys_present(self):
        self.assertEqual(ck.KEY_PARSER_MAX_FILE_SIZE, "parser.max_file_size")
        self.assertEqual(ck.KEY_PARSER_ENCODING, "parser.encoding")

    def test_graph_keys_present(self):
        self.assertEqual(ck.KEY_GRAPH_MAX_DEPTH, "graph.max_depth")
        self.assertEqual(ck.KEY_GRAPH_ENGINE, "graph.engine")

    def test_analysis_keys_present(self):
        self.assertEqual(ck.KEY_ANALYSIS_IMPACT_DEPTH, "analysis.impact_depth")
        self.assertEqual(ck.KEY_ANALYSIS_SEARCH_RESULTS, "analysis.search_results")

    def test_cache_keys_present(self):
        self.assertEqual(ck.KEY_CACHE_DIR, "cache.directory")
        self.assertEqual(ck.KEY_CACHE_MAX_SIZE, "cache.max_size")

    def test_keys_are_unique(self):
        keys = [
            getattr(ck, name)
            for name in dir(ck)
            if name.startswith("KEY_")
        ]
        self.assertEqual(len(keys), len(set(keys)), "Config keys must be unique")


class TestNormalizeConfigKey(unittest.TestCase):
    def test_kebab_case_becomes_dot(self):
        self.assertEqual(
            ck.normalize_config_key("parser-max-file-size"),
            "parser.max.file.size",
        )

    def test_camel_case_becomes_dot(self):
        self.assertEqual(
            ck.normalize_config_key("parser.maxFileSize"),
            "parser.max.file.size",
        )

    def test_env_style_underscore_becomes_dot(self):
        self.assertEqual(
            ck.normalize_config_key("PARSER_MAX_FILE_SIZE"),
            "parser.max.file.size",
        )

    def test_already_dotted_lowercase(self):
        self.assertEqual(
            ck.normalize_config_key("parser.max_file_size"),
            "parser.max.file.size",
        )

    def test_leading_trailing_dots_stripped(self):
        self.assertEqual(
            ck.normalize_config_key(".cache.dir."),
            "cache.dir",
        )

    def test_multiple_dots_collapsed(self):
        self.assertEqual(
            ck.normalize_config_key("cache..dir"),
            "cache.dir",
        )


class TestEnvKeyToConfigKey(unittest.TestCase):
    def test_strips_ra_prefix(self):
        self.assertEqual(
            ck.env_key_to_config_key("RA_PARSER_MAX_FILE_SIZE"),
            "parser.max.file.size",
        )

    def test_custom_prefix(self):
        self.assertEqual(
            ck.env_key_to_config_key("MYAPP_LOG_LEVEL", prefix="MYAPP_"),
            "log.level",
        )

    def test_no_prefix(self):
        self.assertEqual(
            ck.env_key_to_config_key("LOG_LEVEL", prefix=""),
            "log.level",
        )

    def test_prefix_only(self):
        # If input equals prefix, result should be empty string.
        self.assertEqual(
            ck.env_key_to_config_key("RA_", prefix="RA_"),
            "",
        )


class TestIsConfigFilePath(unittest.TestCase):
    def test_pyproject_toml_recognized(self):
        self.assertTrue(ck.is_config_file_path(Path("pyproject.toml")))

    def test_review_analyzer_toml_recognized(self):
        self.assertTrue(ck.is_config_file_path(Path(".review-analyzer.toml")))
        self.assertTrue(ck.is_config_file_path(Path("review-analyzer.toml")))

    def test_yaml_config_recognized(self):
        self.assertTrue(ck.is_config_file_path(Path("config.yaml")))
        self.assertTrue(ck.is_config_file_path(Path("config.yml")))

    def test_json_config_recognized(self):
        self.assertTrue(ck.is_config_file_path(Path("config.json")))

    def test_non_config_files_rejected(self):
        self.assertFalse(ck.is_config_file_path(Path("setup.py")))
        self.assertFalse(ck.is_config_file_path(Path("README.md")))
        self.assertFalse(ck.is_config_file_path(Path("random.txt")))

    def test_custom_patterns(self):
        patterns = [r"^myapp\.conf$"]
        self.assertTrue(ck.is_config_file_path(Path("myapp.conf"), patterns))
        self.assertFalse(ck.is_config_file_path(Path("other.conf"), patterns))

    def test_case_insensitive(self):
        self.assertTrue(ck.is_config_file_path(Path("PYPROJECT.TOML")))


if __name__ == "__main__":
    unittest.main()
