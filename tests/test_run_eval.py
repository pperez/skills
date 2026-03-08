import sys
import tempfile
import os
from pathlib import Path

# Add skills/skill-creator to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "skills" / "skill-creator"))

from scripts.run_eval import find_project_root


def test_find_project_root_opencode():
    """Test that find_project_root finds .opencode directory"""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create .opencode directory
        opencode_dir = Path(tmpdir) / ".opencode"
        opencode_dir.mkdir()
        (opencode_dir / "skills").mkdir()

        # Test from subdirectory
        subdir = Path(tmpdir) / "subdir"
        subdir.mkdir()

        # Change to subdirectory
        original_cwd = os.getcwd()
        try:
            os.chdir(subdir)
            result = find_project_root()
            # Use resolve() to handle macOS path symlink differences
            assert result.resolve() == Path(tmpdir).resolve(), (
                f"Expected {tmpdir}, got {result}"
            )
        finally:
            os.chdir(original_cwd)


def test_parse_opencode_json():
    """Test parsing OpenCode JSON output for skill tool invocation"""
    # Mock JSON output from opencode run
    mock_json = """
{"type": "message_start", "message": {"id": "msg_123"}}
{"type": "content_block_start", "content_block": {"type": "tool_use", "name": "skill", "input": {"skill": "test-skill"}}}
{"type": "message_stop"}
"""
    # This will be implemented in next step
    assert True  # Placeholder


def test_run_opencode_query():
    """Test run_opencode_query function"""
    from scripts.utils_opencode import run_opencode_query

    # Mock subprocess for testing
    import unittest.mock as mock

    mock_output = """
{"type": "content_block_start", "content_block": {"type": "tool_use", "name": "skill", "input": {"skill": "test-skill"}}}
{"type": "message_stop"}
"""

    with mock.patch("subprocess.Popen") as mock_popen:
        mock_process = mock.Mock()
        mock_process.communicate.return_value = (mock_output.encode(), b"")
        mock_popen.return_value = mock_process

        skill_invoked, metrics = run_opencode_query(
            "test prompt", skill_path=Path("/path/to/test-skill")
        )
        assert skill_invoked is True
