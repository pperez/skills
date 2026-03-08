import tempfile
from pathlib import Path

# Add skills/skill-creator to path for imports
import sys

sys.path.insert(0, str(Path(__file__).parent.parent / "skills" / "skill-creator"))

from scripts.quick_validate import validate_skill


def test_validate_skill_opencode():
    """Test that validate_skill rejects allowed-tools in frontmatter"""
    with tempfile.TemporaryDirectory() as tmpdir:
        skill_path = Path(tmpdir)
        skill_md = skill_path / "SKILL.md"
        skill_md.write_text("""---
name: test-skill
description: Test skill
allowed-tools: ["read", "write"]
---
# Test
""")

        valid, message = validate_skill(skill_path)
        assert not valid, "Should reject allowed-tools in OpenCode"
        assert "Unexpected key" in message or "allowed-tools" in message.lower()
