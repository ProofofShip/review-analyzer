"""Tests for the shared constants module."""

import os
import unittest
from pathlib import Path
from unittest import mock

from review_analyzer import constants


class TestSupportedExtensions(unittest.TestCase):
    def test_supported_extensions_is_frozen_set(self):
        self.assertIsInstance(constants.SUPPORTED_EXTENSIONS, frozenset)

    def test_common_languages_covered(self):
        expected = {".py", ".js", ".ts", ".java", ".go", ".rs", ".rb"}
        self.assertTrue(expected.issubset(constants.SUPPORTED_EXTENSIONS))

    def test_python_extensions_present(self):
        self.assertIn(".py", constants.SUPPORTED_EXTENSIONS)
        self.assertIn(".pyi", constants.SUPPORTED_EXTENSIONS)

    def test_javascript_extensions_present(self):
        for ext in (".js", ".jsx", ".mjs", ".cjs"):
            self.assertIn(ext, constants.SUPPORTED_EXTENSIONS)

    def test_typescript_extensions_present(self):
        self.assertIn(".ts", constants.SUPPORTED_EXTENSIONS)
        self.assertIn(".tsx", constants.SUPPORTED_EXTENSIONS)

    def test_config_extensions_distinct_set(self):
        self.assertIsInstance(constants.CONFIG_EXTENSIONS, frozenset)
        self.assertIn(".toml", constants.CONFIG_EXTENSIONS)
        self.assertIn(".yaml", constants.CONFIG_EXTENSIONS)

    def test_doc_extensions_distinct_set(self):
        self.assertIsInstance(constants.DOC_EXTENSIONS, frozenset)
        self.assertIn(".md", constants.DOC_EXTENSIONS)


class TestSecurityKeywords(unittest.TestCase):
    def test_security_keywords_frozen(self):
        self.assertIsInstance(constants.SECURITY_KEYWORDS, frozenset)

    def test_common_security_keywords_present(self):
        for kw in ("auth", "password", "token", "session", "secret", "credential"):
            self.assertIn(kw, constants.SECURITY_KEYWORDS)


class TestDefaultLimits(unittest.TestCase):
    def test_impact_limits_positive(self):
        self.assertGreater(constants.MAX_IMPACT_NODES, 0)
        self.assertGreater(constants.MAX_IMPACT_DEPTH, 0)
        self.assertGreater(constants.MAX_BFS_DEPTH, 0)

    def test_search_limit_positive(self):
        self.assertGreater(constants.MAX_SEARCH_RESULTS, 0)

    def test_max_file_size_positive(self):
        self.assertGreater(constants.MAX_FILE_SIZE, 0)

    def test_graph_engine_is_string(self):
        self.assertIsInstance(constants.GRAPH_ENGINE, str)


class TestImpactEdgeWeights(unittest.TestCase):
    def test_calls_weight_highest(self):
        max_weight = max(constants.IMPACT_EDGE_WEIGHTS.values())
        self.assertEqual(max_weight, constants.IMPACT_EDGE_WEIGHTS["CALLS"])

    def test_all_weights_bounded(self):
        for name, weight in constants.IMPACT_EDGE_WEIGHTS.items():
            self.assertGreater(weight, 0.0, f"Weight {name} must be > 0")
            self.assertLessEqual(weight, 1.0, f"Weight {name} must be <= 1.0")

    def test_default_edge_weight_bounded(self):
        self.assertGreater(constants.IMPACT_DEFAULT_EDGE_WEIGHT, 0.0)
        self.assertLessEqual(constants.IMPACT_DEFAULT_EDGE_WEIGHT, 1.0)

    def test_common_edge_types_have_weights(self):
        for edge_type in ("CALLS", "INHERITS", "IMPORTS_FROM", "CONTAINS"):
            self.assertIn(edge_type, constants.IMPACT_EDGE_WEIGHTS)


class TestBoundedFloatEnv(unittest.TestCase):
    ENV = "REVIEW_ANALYZER_TEST_FLOAT"

    def test_default_when_unset(self):
        os.environ.pop(self.ENV, None)
        value = constants._bounded_float_env(
            self.ENV, 0.5, lower=0.0, upper=1.0,
        )
        self.assertEqual(value, 0.5)

    def test_valid_value_returned(self):
        with mock.patch.dict(os.environ, {self.ENV: "0.75"}):
            value = constants._bounded_float_env(
                self.ENV, 0.5, lower=0.0, upper=1.0,
            )
            self.assertEqual(value, 0.75)

    def test_out_of_range_falls_back(self):
        with mock.patch.dict(os.environ, {self.ENV: "5.0"}):
            value = constants._bounded_float_env(
                self.ENV, 0.5, lower=0.0, upper=1.0,
            )
            self.assertEqual(value, 0.5)

    def test_at_lower_bound_falls_back(self):
        with mock.patch.dict(os.environ, {self.ENV: "0.0"}):
            value = constants._bounded_float_env(
                self.ENV, 0.5, lower=0.0, upper=1.0,
            )
            self.assertEqual(value, 0.5)

    def test_at_upper_bound_falls_back(self):
        with mock.patch.dict(os.environ, {self.ENV: "1.0"}):
            value = constants._bounded_float_env(
                self.ENV, 0.5, lower=0.0, upper=1.0,
            )
            self.assertEqual(value, 0.5)

    def test_non_numeric_falls_back(self):
        with mock.patch.dict(os.environ, {self.ENV: "not-a-number"}):
            value = constants._bounded_float_env(
                self.ENV, 0.5, lower=0.0, upper=1.0,
            )
            self.assertEqual(value, 0.5)

    def test_nan_falls_back(self):
        with mock.patch.dict(os.environ, {self.ENV: "nan"}):
            value = constants._bounded_float_env(
                self.ENV, 0.5, lower=0.0, upper=1.0,
            )
            self.assertEqual(value, 0.5)

    def test_infinity_falls_back(self):
        with mock.patch.dict(os.environ, {self.ENV: "inf"}):
            value = constants._bounded_float_env(
                self.ENV, 0.5, lower=0.0, upper=1.0,
            )
            self.assertEqual(value, 0.5)


class TestBoundedIntEnv(unittest.TestCase):
    ENV = "REVIEW_ANALYZER_TEST_INT"

    def test_default_when_unset(self):
        os.environ.pop(self.ENV, None)
        value = constants._bounded_int_env(
            self.ENV, 10, lower=1, upper=100,
        )
        self.assertEqual(value, 10)

    def test_valid_value_returned(self):
        with mock.patch.dict(os.environ, {self.ENV: "42"}):
            value = constants._bounded_int_env(
                self.ENV, 10, lower=1, upper=100,
            )
            self.assertEqual(value, 42)

    def test_out_of_range_falls_back(self):
        with mock.patch.dict(os.environ, {self.ENV: "999"}):
            value = constants._bounded_int_env(
                self.ENV, 10, lower=1, upper=100,
            )
            self.assertEqual(value, 10)

    def test_non_numeric_falls_back(self):
        with mock.patch.dict(os.environ, {self.ENV: "not-int"}):
            value = constants._bounded_int_env(
                self.ENV, 10, lower=1, upper=100,
            )
            self.assertEqual(value, 10)

    def test_no_bounds_returns_value(self):
        with mock.patch.dict(os.environ, {self.ENV: "1000000"}):
            value = constants._bounded_int_env(self.ENV, 10)
            self.assertEqual(value, 1000000)


class TestDefaultPaths(unittest.TestCase):
    def test_cache_dir_name_present(self):
        self.assertTrue(constants.DEFAULT_CACHE_DIR_NAME)
        self.assertIsInstance(constants.DEFAULT_CACHE_DIR_NAME, str)

    def test_db_name_present(self):
        self.assertTrue(constants.DEFAULT_DB_NAME.endswith(".db"))

    def test_get_default_cache_dir_uses_cwd(self):
        cache_dir = constants.get_default_cache_dir()
        self.assertIn(constants.DEFAULT_CACHE_DIR_NAME, str(cache_dir))

    def test_get_default_cache_dir_uses_explicit_root(self):
        root = Path("/tmp/some-repo")
        cache_dir = constants.get_default_cache_dir(root)
        self.assertEqual(cache_dir, root / constants.DEFAULT_CACHE_DIR_NAME)

    def test_get_default_db_path(self):
        root = Path("/tmp/some-repo")
        db_path = constants.get_default_db_path(root)
        self.assertEqual(
            db_path,
            root / constants.DEFAULT_CACHE_DIR_NAME / constants.DEFAULT_DB_NAME,
        )


class TestDefaultExcludedPaths(unittest.TestCase):
    def test_excluded_paths_frozen(self):
        self.assertIsInstance(constants.DEFAULT_EXCLUDED_PATHS, frozenset)

    def test_common_excluded_paths_present(self):
        for path in (".git", "node_modules", "__pycache__", ".venv"):
            self.assertIn(path, constants.DEFAULT_EXCLUDED_PATHS)

    def test_parser_encoding_default(self):
        self.assertEqual(constants.DEFAULT_PARSER_ENCODING, "utf-8")


if __name__ == "__main__":
    unittest.main()
