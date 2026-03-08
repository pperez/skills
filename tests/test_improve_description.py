import tempfile
from pathlib import Path

# Add skills/skill-creator to path for imports
import sys

sys.path.insert(0, str(Path(__file__).parent.parent / "skills" / "skill-creator"))

from scripts.improve_description import improve_description


def test_improve_description_opencode():
    """Test that improve_description uses opencode run instead of claude -p"""
    # Mock the subprocess call
    import unittest.mock as mock

    with mock.patch("subprocess.run") as mock_run:
        mock_result = mock.Mock()
        mock_result.stdout = "<new_description>Test description</new_description>"
        mock_result.stderr = ""
        mock_result.returncode = 0
        mock_run.return_value = mock_result

        skill_path = Path(tempfile.mkdtemp()) / "test-skill"
        skill_path.mkdir()
        (skill_path / "SKILL.md").write_text(
            "---\nname: test\ndescription: old\n---\n# Test"
        )

        result = improve_description(
            skill_name="test",
            skill_content="# Test skill",
            current_description="old",
            eval_results={"summary": {"passed": 1, "total": 2}, "results": []},
            history=[],
            model="test-model",
        )

        # Verify subprocess.run was called with opencode, not claude
        assert len(mock_run.call_args_list) > 0
        call_args = mock_run.call_args_list[0]
        cmd = call_args[0][0]
        assert cmd[0] == "opencode", f"Expected 'opencode', got '{cmd[0]}'"
        assert "run" in cmd, f"Expected 'run' in command"
