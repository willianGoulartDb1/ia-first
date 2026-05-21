import subprocess
import sys
import unittest
from unittest.mock import patch

import mcp_probe


class MCPProbeTest(unittest.TestCase):

    @patch("urllib.request.urlopen")
    def test_probe_sse_success(self, mock_urlopen):
        class FakeResponse:
            status = 200
            headers = {"Content-Type": "text/event-stream"}

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc_val, exc_tb):
                return False

        mock_urlopen.return_value = FakeResponse()

        result = mcp_probe.probe_sse("http://localhost:8080/sse", timeout=2)

        self.assertTrue(result.ok)
        self.assertEqual("sse", result.mode)
        self.assertEqual(200, result.details["status"])

    def test_probe_stdio_with_python_sleep_command(self):
        command = f'{sys.executable} -c "import time; time.sleep(2)"'
        result = mcp_probe.probe_stdio(command=command, startup_wait=0.3)

        self.assertTrue(result.ok)
        self.assertEqual("stdio", result.mode)

    def test_probe_stdio_invalid_command(self):
        result = mcp_probe.probe_stdio(command="cmd_inexistente_123", startup_wait=0.1)

        self.assertFalse(result.ok)
        self.assertEqual("stdio", result.mode)
        self.assertIn("return_code", result.details)

    def test_probe_obsidian_sse_without_url(self):
        result = mcp_probe.probe_obsidian(
            transport="sse",
            timeout=5,
            startup_wait=0.1,
            url=None,
            command=None,
            vault_path="C:/Vault",
        )

        self.assertFalse(result.ok)
        self.assertEqual("obsidian", result.mode)
        self.assertIn("--url", result.message)

    @patch("mcp_probe.probe_stdio")
    def test_probe_obsidian_stdio_dispatch(self, mock_probe_stdio):
        mock_probe_stdio.return_value = mcp_probe.ProbeResult(
            ok=True,
            mode="stdio",
            message="ok",
            details={"command": "fake"},
        )

        result = mcp_probe.probe_obsidian(
            transport="stdio",
            timeout=5,
            startup_wait=0.2,
            url=None,
            command="python -c \"import time; time.sleep(5)\"",
            vault_path="C:/Vault",
        )

        self.assertTrue(result.ok)
        self.assertEqual("obsidian", result.mode)
        self.assertEqual("stdio", result.details["transport"])
        self.assertEqual("C:/Vault", result.details["vault_path"])
        mock_probe_stdio.assert_called_once()


if __name__ == "__main__":
    unittest.main()



