"""Unit tests for the Nexus instruction sync validator."""
from __future__ import annotations

from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.validate_instruction_sync import validate_instruction_sync  # noqa: E402


class ValidateInstructionSyncTest(unittest.TestCase):
    """Verify the current repository structure matches the catalog."""

    def test_current_workspace_is_sync(self) -> None:
        """The current workspace should satisfy the expected layout."""

        result = validate_instruction_sync()
        self.assertGreater(result.checked, 0)
        self.assertEqual(result.failed, 0, msg="Repository structure is out of sync with the instruction catalog")


if __name__ == "__main__":
    unittest.main()
