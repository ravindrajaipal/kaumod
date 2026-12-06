"""Regression smoke tests for the packaged KAUMOD runtime."""

import unittest


class PackageSmokeTests(unittest.TestCase):
    def test_orchestrator_imports(self):
        from apex_core.brain.orchestrator import Orchestrator

        self.assertTrue(callable(Orchestrator))

    def test_tool_registry_imports(self):
        from apex_core.tools import REGISTRY

        self.assertIsNotNone(REGISTRY)


if __name__ == "__main__":
    unittest.main()
