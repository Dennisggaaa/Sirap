import io
import os
import tempfile
import unittest
import zipfile
from unittest.mock import MagicMock, patch

from ai_assistant.client import AssistantClient
from packages.manager import PackageManager


class AssistantClientTests(unittest.TestCase):
    def test_extracts_python_code(self):
        self.assertEqual(
            AssistantClient.extract_code("Example:\n```python\nprint(1)\n```"),
            "print(1)",
        )

    def test_rejects_plain_http_before_sending_key(self):
        client = AssistantClient("http://example.com/v1", "secret", "model")
        with self.assertRaisesRegex(ValueError, "HTTPS"):
            client.ask([{"role": "user", "content": "hello"}])


class PackageManagerTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.manager = PackageManager(os.path.join(self.temp_dir.name, "libs"))

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_rejects_parent_path(self):
        with self.assertRaises(ValueError):
            self.manager._safe_path("../outside.py")

    def test_rejects_absolute_path(self):
        with self.assertRaises(ValueError):
            self.manager._safe_path(os.path.abspath("outside.py"))

    def test_extracts_normal_wheel_member(self):
        archive_bytes = io.BytesIO()
        with zipfile.ZipFile(archive_bytes, "w") as archive:
            archive.writestr("sample_module.py", "VALUE = 42\n")
        self.manager._extract_wheel(archive_bytes.getvalue())
        with open(os.path.join(self.manager.libs_dir, "sample_module.py"), encoding="utf-8") as source:
            self.assertIn("VALUE = 42", source.read())

    def test_rejects_wheel_path_traversal(self):
        archive_bytes = io.BytesIO()
        with zipfile.ZipFile(archive_bytes, "w") as archive:
            archive.writestr("../outside.py", "MALICIOUS = True\n")
        with self.assertRaises(ValueError):
            self.manager._extract_wheel(archive_bytes.getvalue())
        self.assertFalse(os.path.exists(os.path.join(self.temp_dir.name, "outside.py")))

    def test_rejects_wrong_package_digest(self):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b"package bytes"
        with patch("packages.manager.urllib.request.urlopen", return_value=response):
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                self.manager._download(
                    "https://files.pythonhosted.org/package.whl",
                    "0" * 64,
                )


if __name__ == "__main__":
    unittest.main()
