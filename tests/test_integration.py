import tempfile
import json
from pathlib import Path

# Add skills/skill-creator to path for imports
import sys

sys.path.insert(0, str(Path(__file__).parent.parent / "skills" / "skill-creator"))

from scripts.utils_opencode import run_opencode_query


def test_full_workflow_opencode():
    """Test end-to-end workflow with a simple skill (mocked for CI)"""
    # Mock the opencode call for testing without requiring full OpenCode installation
    import unittest.mock as mock

    mock_json_output = """
{"type": "content_block_start", "content_block": {"type": "tool_use", "name": "skill", "input": {"skill": "test-skill"}}}
{"type": "message_stop"}
"""

    with mock.patch("subprocess.Popen") as mock_popen:
        mock_process = mock.Mock()
        mock_process.communicate.return_value = (mock_json_output.encode(), b"")
        mock_popen.return_value = mock_process

        with tempfile.TemporaryDirectory() as tmpdir:
            # Create a simple skill
            skill_path = Path(tmpdir) / ".opencode" / "skills" / "test-skill"
            skill_path.mkdir(parents=True)

            skill_md = skill_path / "SKILL.md"
            skill_md.write_text("""---
name: test-skill
description: Test skill for OpenCode migration
---
## What I do
This is a test skill.
""")

            # Run a query
            skill_invoked, metrics = run_opencode_query(
                prompt="Use the test-skill",
                skill_path=skill_path,
                timeout=30,
            )

            # Verify skill was invoked
            assert skill_invoked, "Skill tool should have been invoked"
