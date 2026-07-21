"""Tests for the Config loader (environment + pyproject.toml overrides)."""

import os
import tempfile
import textwrap
import unittest
from pathlib import Path
from unittest import mock

from review_analyzer.config import Config, load_config


class TestConfigDefaults(unittest.TestCase):
    def test_returns_default_when_key_not_set(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = Config(repo_root=Path(td))
            self.assertEqual(cfg.get("nonexistent.key", "default"), "default")

    def test_returns_none_by_default(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = Config(repo_root=Path(td))
            self.assertIsNone(cfg.get("nonexistent.key"))


class TestConfigFromEnv(unittest.TestCase):
    def test_env_var_int_coercion(self):
        with tempfile.TemporaryDirectory() as td, mock.patch.dict(
            os.environ, {"RA_MAX_IMPACT_NODES": "300"}, clear=False,
        ):
            cfg = Config(repo_root=Path(td))
            self.assertEqual(cfg.get_int("max.impact.nodes"), 300)

    def test_env_var_float_coercion(self):
        with tempfile.TemporaryDirectory() as td, mock.patch.dict(
            os.environ, {"RA_DEPTH_DECAY": "0.75"}, clear=False,
        ):
            cfg = Config(repo_root=Path(td))
            self.assertAlmostEqual(cfg.get_float("depth.decay"), 0.75)

    def test_env_var_bool_true(self):
        for truthy in ("true", "yes", "1", "on"):
            with tempfile.TemporaryDirectory() as td, mock.patch.dict(
                os.environ, {"RA_CACHE_ENABLED": truthy}, clear=False,
            ):
                cfg = Config(repo_root=Path(td))
                self.assertTrue(cfg.get_bool("cache.enabled"), f"failed on {truthy}")

    def test_env_var_bool_false(self):
        for falsy in ("false", "no", "0", "off"):
            with tempfile.TemporaryDirectory() as td, mock.patch.dict(
                os.environ, {"RA_CACHE_ENABLED": falsy}, clear=False,
            ):
                cfg = Config(repo_root=Path(td))
                self.assertFalse(cfg.get_bool("cache.enabled"), f"failed on {falsy}")

    def test_env_var_string_value(self):
        with tempfile.TemporaryDirectory() as td, mock.patch.dict(
            os.environ, {"RA_LOG_LEVEL": "DEBUG"}, clear=False,
        ):
            cfg = Config(repo_root=Path(td))
            self.assertEqual(cfg.get_str("log.level"), "DEBUG")


class TestConfigFromPyproject(unittest.TestCase):
    def _make_pyproject(self, tmp: Path, contents: str) -> None:
        (tmp / "pyproject.toml").write_text(
            textwrap.dedent(contents), encoding="utf-8",
        )

    def test_reads_tool_section(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            self._make_pyproject(
                tmp,
                """
                [tool.review-analyzer]
                max_impact_nodes = 250
                log_level = "DEBUG"
                """,
            )
            self._clear_env()
            cfg = Config(repo_root=tmp)
            self.assertEqual(cfg.get_int("max.impact.nodes"), 250)
            self.assertEqual(cfg.get_str("log.level"), "DEBUG")

    def test_missing_pyproject_is_ok(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = Config(repo_root=Path(td))
            self.assertIsNone(cfg.get("anything"))

    def test_missing_section_is_ok(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            (tmp / "pyproject.toml").write_text('[project]\nname = "x"\n')
            cfg = Config(repo_root=tmp)
            self.assertIsNone(cfg.get("max.impact.nodes"))

    def test_malformed_toml_does_not_raise(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            (tmp / "pyproject.toml").write_text("[unterminated")
            # Should not raise; just fall through to defaults.
            cfg = Config(repo_root=tmp)
            self.assertIsNone(cfg.get("max.impact.nodes"))

    def test_nested_dict_flattening(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            self._make_pyproject(
                tmp,
                """
                [tool.review-analyzer.parser]
                max_file_size = 5242880
                encoding = "utf-8"
                """,
            )
            self._clear_env()
            cfg = Config(repo_root=tmp)
            self.assertEqual(cfg.get_int("parser.max.file.size"), 5242880)
            self.assertEqual(cfg.get_str("parser.encoding"), "utf-8")

    def _clear_env(self):
        for key in list(os.environ):
            if key.startswith("RA_"):
                os.environ.pop(key, None)


class TestPrecedence(unittest.TestCase):
    def test_env_overrides_pyproject(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            (tmp / "pyproject.toml").write_text(
                textwrap.dedent(
                    """
                    [tool.review-analyzer]
                    max_impact_nodes = 100
                    """
                ),
                encoding="utf-8",
            )
            with mock.patch.dict(
                os.environ, {"RA_MAX_IMPACT_NODES": "999"}, clear=False,
            ):
                cfg = Config(repo_root=tmp)
                self.assertEqual(cfg.get_int("max.impact.nodes"), 999)

    def test_standalone_config_read(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            (tmp / ".review-analyzer.toml").write_text(
                textwrap.dedent(
                    """
                    max_bfs_depth = 25
                    """
                ),
                encoding="utf-8",
            )
            # Clear any interfering env vars.
            for key in list(os.environ):
                if key.startswith("RA_"):
                    os.environ.pop(key, None)
            cfg = Config(repo_root=tmp)
            self.assertEqual(cfg.get_int("max.bfs.depth"), 25)


class TestConfigTypeGetters(unittest.TestCase):
    def test_get_int_invalid_returns_default(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = Config(repo_root=Path(td))
            self.assertEqual(cfg.get_int("missing", 42), 42)

    def test_get_float_invalid_returns_default(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = Config(repo_root=Path(td))
            self.assertEqual(cfg.get_float("missing", 3.14), 3.14)

    def test_get_bool_returns_default(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = Config(repo_root=Path(td))
            self.assertTrue(cfg.get_bool("missing", True))
            self.assertFalse(cfg.get_bool("missing", False))

    def test_get_str_returns_default(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = Config(repo_root=Path(td))
            self.assertEqual(cfg.get_str("missing", "hello"), "hello")

    def test_get_list_returns_default(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = Config(repo_root=Path(td))
            self.assertEqual(cfg.get_list("missing", ["a", "b"]), ["a", "b"])
            self.assertEqual(cfg.get_list("missing"), [])

    def test_get_list_from_pyproject(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            (tmp / "pyproject.toml").write_text(
                textwrap.dedent(
                    """
                    [tool.review-analyzer]
                    excluded_paths = ["node_modules", "dist"]
                    """
                ),
                encoding="utf-8",
            )
            cfg = Config(repo_root=tmp)
            self.assertEqual(
                cfg.get_list("excluded.paths"),
                ["node_modules", "dist"],
            )


class TestLoadConfig(unittest.TestCase):
    def test_load_config_returns_config(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = load_config(repo_root=Path(td))
            self.assertIsInstance(cfg, Config)

    def test_load_config_from_explicit_file(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            config_file = tmp / "my-config.toml"
            config_file.write_text(
                textwrap.dedent(
                    """
                    max_impact_nodes = 777
                    """
                ),
                encoding="utf-8",
            )
            # Clear env
            for key in list(os.environ):
                if key.startswith("RA_"):
                    os.environ.pop(key, None)
            cfg = load_config(config_file=config_file, repo_root=tmp)
            self.assertEqual(cfg.get_int("max.impact.nodes"), 777)

    def test_to_dict_returns_dict(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            (tmp / "pyproject.toml").write_text(
                textwrap.dedent(
                    """
                    [tool.review-analyzer]
                    log_level = "INFO"
                    """
                ),
                encoding="utf-8",
            )
            for key in list(os.environ):
                if key.startswith("RA_"):
                    os.environ.pop(key, None)
            cfg = load_config(repo_root=tmp)
            data = cfg.to_dict()
            self.assertIsInstance(data, dict)
            self.assertIn("log", data)


if __name__ == "__main__":
    unittest.main()
