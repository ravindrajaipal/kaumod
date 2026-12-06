"""Regression smoke tests for the packaged KAUMOD runtime."""

import os
import tempfile
import unittest


class PackageSmokeTests(unittest.TestCase):
    def test_orchestrator_can_be_instantiated(self):
        # Instantiation exercises runtime initialization, not just module import.
        from apex_core.brain.orchestrator import Orchestrator

        with tempfile.TemporaryDirectory() as temp_dir:
            memory_path = os.path.join(temp_dir, "memory.json")
            orchestrator = Orchestrator(memory_path=memory_path)
            self.assertIsNotNone(orchestrator.vector_memory)

    def test_tool_registry_imports(self):
        from apex_core.tools import REGISTRY

        self.assertIsNotNone(REGISTRY)
        self.assertTrue(callable(REGISTRY.list_tools))


if __name__ == "__main__":
    unittest.main()
