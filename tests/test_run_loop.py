import tempfile
from pathlib import Path

# Add skills/skill-creator to path for imports
import sys

sys.path.insert(0, str(Path(__file__).parent.parent / "skills" / "skill-creator"))

from scripts.run_loop import split_eval_set


def test_split_eval_set_opencode():
    """Test that split_eval_set works (no changes needed for OpenCode)"""
    from pathlib import Path

    eval_set = [
        {"query": "test1", "should_trigger": True},
        {"query": "test2", "should_trigger": False},
    ]

    train, test = split_eval_set(eval_set, holdout=0.4)
    assert len(train) + len(test) == len(eval_set)
