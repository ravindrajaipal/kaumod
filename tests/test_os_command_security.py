"""Regression tests for the restricted OS command tool."""
import unittest

from apex_core.tools.system_tools import OSCommandTool


class OSCommandSecurityTests(unittest.TestCase):
    def setUp(self):
        self.tool = OSCommandTool()

    def test_read_only_diagnostic_command_runs_without_shell(self):
        result = self.tool.execute(command="python --version")
        self.assertTrue(result["success"], result)

    def test_shell_chaining_is_rejected(self):
        result = self.tool.execute(command="whoami; echo injected")
        self.assertFalse(result["success"])
        self.assertIn("allowlist", result["error"])

    def test_arbitrary_program_is_rejected(self):
        result = self.tool.execute(command="python -c print(1)")
        self.assertFalse(result["success"])

    def test_invalid_command_and_oversized_input_are_rejected(self):
        self.assertFalse(self.tool.execute(command="")["success"])
        self.assertFalse(self.tool.execute(command="x" * 513)["success"])


if __name__ == "__main__":
    unittest.main()
