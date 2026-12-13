import subprocess
import tempfile
import unittest
from pathlib import Path
from scripts.ecosystem import components, valid_url, component_command


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.git("init", "-q")

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.root), *args])

    def configure(self, path="app", url="https://github.com/example/app.git"):
        self.git("config", "--file", ".gitmodules", "submodule.app.path", path)
        self.git("config", "--file", ".gitmodules", "submodule.app.url", url)

    def pin(self):
        self.git("update-index", "--add", "--cacheinfo",
                 "160000,1111111111111111111111111111111111111111,app")

    def test_empty_template(self):
        self.assertEqual(components(self.root), [])

    def test_valid_component(self):
        self.configure()
        self.pin()
        self.assertEqual(components(self.root), ["app"])

    def test_unmatched_config(self):
        self.configure()
        with self.assertRaisesRegex(ValueError, "missing pins"):
            components(self.root)

    def test_unmatched_gitlink(self):
        self.pin()
        with self.assertRaisesRegex(ValueError, "missing config"):
            components(self.root)

    def test_unsafe_path(self):
        self.configure("../outside")
        with self.assertRaisesRegex(ValueError, "Unsafe"):
            components(self.root)

    def test_remote_credentials_rejected(self):
        self.configure(url="https://user:secret@example.com/repo.git")
        with self.assertRaisesRegex(ValueError, "unsupported remote"):
            components(self.root)

    def test_native_commands(self):
        self.assertEqual(component_command(self.root, "app", "lint"),
                         ["flutter", "analyze", "--fatal-infos"])
        self.assertEqual(component_command(self.root, "website", "build"),
                         ["pnpm", "run", "build"])
        with self.assertRaisesRegex(ValueError, "No command"):
            component_command(self.root, "odoo", "test")

    def test_supported_remotes(self):
        self.assertTrue(valid_url("git@github.com:example/app.git"))
        self.assertTrue(valid_url("../app.git"))
        self.assertTrue(valid_url("ssh://git@github.com/example/app.git"))
        self.assertFalse(valid_url("file:///tmp/app"))
        self.assertFalse(valid_url("https://example.com/app?token=secret"))


if __name__ == "__main__":
    unittest.main()
