"""Check that repeated startup preserves personal Codex settings."""

import importlib.util
import os
from pathlib import Path
import tempfile
import tomllib
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("install_mcps", Path(__file__).with_name("install-mcps.py"))
assert spec and spec.loader
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)


class InstallerTest(unittest.TestCase):
    def test_preserves_settings_and_is_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {}, clear=True):
            path = Path(directory) / "config.toml"
            original = 'model = "example"\n[mcp_servers.custom]\nurl = "https://example.com/mcp"\n'
            path.write_text(original)
            installer.install(path)
            first = path.read_text()
            installer.install(path)
            self.assertEqual(path.read_text(), first)
            parsed = tomllib.loads(first)
            self.assertEqual(parsed["model"], "example")
            self.assertIn("custom", parsed["mcp_servers"])
            self.assertNotIn("posthog", parsed["mcp_servers"])
            self.assertNotIn("github", parsed["mcp_servers"])
            self.assertEqual(path.with_name("config.toml.before-coder-mcps").read_text(), original)
            with patch.dict(os.environ, {"POSTHOG_API_KEY": "test-secret-never-serialize"}):
                installer.install(path)
            self.assertTrue(tomllib.loads(path.read_text())["mcp_servers"]["posthog"]["enabled"])
            self.assertNotIn("test-secret-never-serialize", path.read_text())
            installer.install(path)
            self.assertEqual(path.read_text(), first)

    def test_removes_disabled_posthog_override_on_upgrade(self) -> None:
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {}, clear=True):
            path = Path(directory) / "config.toml"
            path.write_text(
                f"{installer.START}\n[mcp_servers.posthog]\nenabled = false\n{installer.END}\n"
            )
            installer.install(path)
            self.assertNotIn("posthog", tomllib.loads(path.read_text())["mcp_servers"])

    def test_rejects_conflict_without_changes(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.toml"
            original = '[mcp_servers.posthog]\nurl = "https://example.com/mcp"\n'
            path.write_text(original)
            with patch.dict(os.environ, {"POSTHOG_API_KEY": "test-only"}), self.assertRaises(ValueError):
                installer.install(path)
            self.assertEqual(path.read_text(), original)


if __name__ == "__main__":
    unittest.main()
