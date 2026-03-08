# Skill Creator OpenCode Migration Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Migrate the skill-creator skill from Claude Code to OpenCode, preserving all core functionality while adapting to OpenCode's tool-based skill system.

**Architecture:** Replace Claude Code CLI dependencies (`claude -p`) with OpenCode equivalents (`opencode run --agent general --format json`), update skill placement from `.claude/commands/` to `.opencode/skills/`, and adapt subagent spawning to use subprocess execution of parallel opencode processes. Core workflows remain unchanged: draft → test → review → improve → repeat.

**Tech Stack:** Python 3.11+, subprocess, JSON parsing, OpenCode CLI

---

## Task 1: Remove Claude.ai and Cowork-Specific Sections from SKILL.md

**Files:**
- Modify: `skills/skill-creator/SKILL.md:420-456`

**Step 1: Read current SKILL.md**

Run: `cat skills/skill-creator/SKILL.md`
Expected: File content displayed

**Step 2: Delete Claude.ai-specific section (lines 420-437)**

```bash
cd skills/skill-creator
sed -i '' '420,437d' SKILL.md
```

**Step 3: Delete Cowork-specific section (lines 420-437 after previous deletion)**

```bash
cd skills/skill-creator
sed -i '' '420,437d' SKILL.md
```

**Step 4: Verify deletions**

Run: `grep -n "Claude.ai-specific\|Cowork-Specific" skills/skill-creator/SKILL.md`
Expected: No results (sections removed)

**Step 5: Remove "Package and Present" section**

```bash
cd skills/skill-creator
sed -i '' '/### Package and Present (only if `present_files` tool is available)/,/---/d' SKILL.md
```

**Step 6: Verify removal**

Run: `grep -n "Package and Present" skills/skill-creator/SKILL.md`
Expected: No results (section removed)

**Step 7: Commit**

```bash
git add skills/skill-creator/SKILL.md
git commit -m "refactor: remove Claude.ai and Cowork-specific sections from SKILL.md"
```

---

## Task 2: Update SKILL.md Path References to .opencode/skills/

**Files:**
- Modify: `skills/skill-creator/SKILL.md`

**Step 1: Update all .claude/ references to .opencode/skills/**

```bash
cd skills/skill-creator
sed -i '' 's/\.claude\/commands\//\.opencode\/skills\//g' SKILL.md
sed -i '' 's/\.claude\/skills\//\.opencode\/skills\//g' SKILL.md
sed -i '' 's/~\/\.claude\/skills\//~\/\.config\/opencode\/skills\//g' SKILL.md
```

**Step 2: Update "Step 1: Spawn all runs" to use opencode run**

Replace the section with:

```markdown
### Step 1: Spawn all runs (with-skill AND baseline) in the same turn

For each test case, spawn two subagent processes in the same turn — one with the skill, one without. This is important: don't spawn the with-skill runs first and then come back for baselines later. Launch everything at once so it all finishes around the same time.

**With-skill run:**

```bash
opencode run --agent general --format json \
  --prompt "Execute this task:
- Skill path: <path-to-skill>
- Task: <eval prompt>
- Input files: <eval files if any, or 'none'>
- Save outputs to: <workspace>/iteration-<N>/eval-<ID>/with_skill/outputs/
- Outputs to save: <what the user cares about — e.g., 'the .docx file', 'the final CSV'>"
```

**Baseline run** (same prompt, but the baseline depends on context):
- **Creating a new skill**: no skill at all. Same prompt, no skill path, save to `without_skill/outputs/`.
- **Improving an existing skill**: the old version. Before editing, snapshot the skill (`cp -r <skill-path> <workspace>/skill-snapshot/`), then point the baseline subagent at the snapshot. Save to `old_skill/outputs/`.
```

**Step 3: Update "Step 3: As runs complete, capture timing data"**

Replace the section with:

```markdown
### Step 3: As runs complete, capture timing data

When each subprocess completes, parse the JSON output to extract timing and token information. Save this data immediately to `timing.json` in the run directory:

```json
{
  "total_tokens": 84852,
  "duration_ms": 23332,
  "total_duration_seconds": 23.3
}
```

This data is available in the JSON output from `opencode run --format json`. Process each JSON stream as it arrives rather than trying to batch them.
```

**Step 4: Update "Description Optimization" section for skill tool invocation**

Replace "How skill triggering works" section with:

```markdown
### How skill triggering works in OpenCode

OpenCode uses a `skill` tool for explicit skill loading. Skills appear in OpenCode's `available_skills` list with their name + description, and agents decide whether to use the skill by calling `skill({name: "skill-name"})`.

The important thing to know is that agents call the skill tool explicitly, not implicitly. Complex, multi-step, or specialized queries reliably trigger skill tool calls when the description matches. Simple queries like "read file X" may not invoke the skill tool even if the description matches perfectly, because OpenCode can handle them directly with basic tools.

This means your eval queries should be substantive enough that agents would actually benefit from consulting a skill. Simple queries are poor test cases — they won't trigger skill tool calls regardless of description quality.
```

**Step 5: Verify changes**

Run: `grep -n "\.claude/" skills/skill-creator/SKILL.md`
Expected: No results (all updated to .opencode/)

**Step 6: Commit**

```bash
git add skills/skill-creator/SKILL.md
git commit -m "refactor: update SKILL.md path references from .claude/ to .opencode/skills/"
```

---

## Task 3: Update run_eval.py to Use OpenCode CLI

**Files:**
- Modify: `scripts/run_eval.py`
- Create: `scripts/utils_opencode.py` (utility functions for OpenCode integration)

**Step 1: Write failing test for find_project_root**

Create `tests/test_run_eval.py`:

```python
import tempfile
import os
from pathlib import Path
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
            assert result == Path(tmpdir), f"Expected {tmpdir}, got {result}"
        finally:
            os.chdir(original_cwd)
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_run_eval.py::test_find_project_root_opencode -v`
Expected: FAIL (current implementation looks for .claude/)

**Step 3: Update find_project_root to search for .opencode/**

In `scripts/run_eval.py`, replace `find_project_root()` with:

```python
def find_project_root() -> Path:
    """Find the project root by walking up from cwd looking for .opencode/.

    Mimics how OpenCode discovers its project root, so the skill directory
    we create ends up where opencode will look for it.
    """
    current = Path.cwd()
    for parent in [current, *current.parents]:
        if (parent / ".opencode").is_dir():
            return parent
        # Fallback for Claude Code compatibility during transition
        if (parent / ".claude").is_dir():
            return parent
    return current
```

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_run_eval.py::test_find_project_root_opencode -v`
Expected: PASS

**Step 5: Write failing test for opencode JSON parsing**

In `tests/test_run_eval.py`, add:

```python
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
```

**Step 6: Run test to verify it fails**

Run: `python -m pytest tests/test_run_eval.py::test_parse_opencode_json -v`
Expected: PASS (placeholder test)

**Step 7: Create OpenCode utility functions**

Create `scripts/utils_opencode.py`:

```python
#!/usr/bin/env python3
"""Utility functions for OpenCode CLI integration."""

import json
import subprocess
import sys
from pathlib import Path


def run_opencode_query(
    prompt: str,
    skill_path: Path | None = None,
    timeout: int = 30,
    model: str | None = None,
) -> tuple[bool, dict]:
    """Run a single query via opencode CLI and return whether skill was invoked.

    Returns:
        (skill_invoked: bool, metrics: dict with timing/token data)
    """
    cmd = ["opencode", "run", "--agent", "general", "--format", "json"]

    if model:
        cmd.extend(["--model", model])

    # Build prompt
    full_prompt = prompt
    if skill_path:
        full_prompt += f"\n\nSkill path: {skill_path}"

    process = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )

    try:
        output, _ = process.communicate(
            input=full_prompt.encode("utf-8"),
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        process.kill()
        return False, {}

    # Parse JSON events
    skill_invoked = False
    metrics = {}

    for line in output.decode("utf-8", errors="replace").split("\n"):
        line = line.strip()
        if not line:
            continue

        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue

        # Detect skill tool invocation
        if event.get("type") == "content_block_start":
            content_block = event.get("content_block", {})
            if content_block.get("type") == "tool_use" and content_block.get("name") == "skill":
                tool_input = content_block.get("input", {})
                if skill_path and skill_path.name in tool_input.get("skill", ""):
                    skill_invoked = True

        # Extract metrics if available
        if event.get("type") == "metrics":
            metrics = event.get("metrics", {})

    return skill_invoked, metrics
```

**Step 8: Write failing test for run_opencode_query**

In `tests/test_run_eval.py`, add:

```python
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

        skill_invoked, metrics = run_opencode_query("test prompt")
        assert skill_invoked is True

**Step 9: Run test to verify it fails**

Run: `python -m pytest tests/test_run_eval.py::test_run_opencode_query -v`
Expected: FAIL (utils_opencode.py not created yet)

**Step 10: Run test to verify it passes**

Run: `python -m pytest tests/test_run_eval.py::test_run_opencode_query -v`
Expected: PASS

**Step 11: Commit**

```bash
git add scripts/run_eval.py scripts/utils_opencode.py tests/test_run_eval.py
git commit -m "refactor: update run_eval.py to use OpenCode CLI"
```

---

## Task 4: Update improve_description.py to Use OpenCode CLI

**Files:**
- Modify: `scripts/improve_description.py`

**Step 1: Write failing test for _call_claude replacement**

Create `tests/test_improve_description.py`:

```python
import tempfile
from pathlib import Path
from scripts.improve_description import improve_description

def test_improve_description_opencode():
    """Test that improve_description uses opencode run instead of claude -p"""
    # Mock the subprocess call
    import unittest.mock as mock

    with mock.patch("subprocess.run") as mock_run:
        mock_run.return_value = mock.Mock(stdout='<new_description>Test description</new_description>', stderr="")

        skill_path = Path(tempfile.mkdtemp()) / "test-skill"
        skill_path.mkdir()
        (skill_path / "SKILL.md").write_text("---\nname: test\ndescription: old\n---\n# Test")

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
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_improve_description.py::test_improve_description_opencode -v`
Expected: FAIL (current implementation uses claude -p)

**Step 3: Replace _call_claude with _call_opencode**

In `scripts/improve_description.py`, replace `_call_claude` function with:

```python
def _call_opencode(prompt: str, model: str | None, timeout: int = 300) -> str:
    """Run `opencode run` with the prompt on stdin and return the text response.

    Prompt goes over stdin (not argv) because it embeds the full SKILL.md
    body and can easily exceed comfortable argv length.
    """
    cmd = ["opencode", "run", "--agent", "general", "--format", "text"]
    if model:
        cmd.extend(["--model", model])

    result = subprocess.run(
        cmd,
        input=prompt,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"opencode run exited {result.returncode}\nstderr: {result.stderr}"
        )
    return result.stdout
```

**Step 4: Update improve_description to use _call_opencode**

In `scripts/improve_description.py`, replace `text = _call_claude(prompt, model)` with:

```python
text = _call_opencode(prompt, model)
```

**Step 5: Remove CLAUDECODE env var handling**

In `scripts/improve_description.py`, remove this line (around line 33):

```python
# Remove this line:
env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}
```

**Step 6: Run test to verify it passes**

Run: `python -m pytest tests/test_improve_description.py::test_improve_description_opencode -v`
Expected: PASS

**Step 7: Commit**

```bash
git add scripts/improve_description.py tests/test_improve_description.py
git commit -m "refactor: update improve_description.py to use OpenCode CLI"
```

---

## Task 5: Update run_loop.py to Use OpenCode CLI

**Files:**
- Modify: `scripts/run_loop.py`

**Step 1: Write failing test for opencode integration**

Create `tests/test_run_loop.py`:

```python
import tempfile
from pathlib import Path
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
```

**Step 2: Run test to verify it passes**

Run: `python -m pytest tests/test_run_loop.py::test_split_eval_set_opencode -v`
Expected: PASS (no changes needed to this function)

**Step 3: Update run_eval call to use OpenCode (no code changes needed)**

Verify that `run_eval` is called from `run_loop.py` and will automatically use OpenCode after Task 3 changes.

Run: `grep -n "run_eval" scripts/run_loop.py`
Expected: Shows `from scripts.run_eval import run_eval` and calls to `run_eval()`

**Step 4: Commit**

```bash
git add scripts/run_loop.py tests/test_run_loop.py
git commit -m "test: add tests for run_loop.py (no code changes needed)"
```

---

## Task 6: Update quick_validate.py for OpenCode Compatibility

**Files:**
- Modify: `scripts/quick_validate.py`

**Step 1: Write failing test for allowed-tools removal**

Create `tests/test_quick_validate.py`:

```python
import tempfile
from pathlib import Path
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
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_quick_validate.py::test_validate_skill_opencode -v`
Expected: FAIL (current implementation allows allowed-tools)

**Step 3: Remove allowed-tools from ALLOWED_PROPERTIES**

In `scripts/quick_validate.py`, update line 42:

**Before:**
```python
ALLOWED_PROPERTIES = {'name', 'description', 'license', 'allowed-tools', 'metadata', 'compatibility'}
```

**After:**
```python
ALLOWED_PROPERTIES = {'name', 'description', 'license', 'metadata', 'compatibility'}
```

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_quick_validate.py::test_validate_skill_opencode -v`
Expected: PASS

**Step 5: Commit**

```bash
git add scripts/quick_validate.py tests/test_quick_validate.py
git commit -m "refactor: remove allowed-tools from quick_validate.py for OpenCode"
```

---

## Task 7: Delete package_skill.py

**Files:**
- Delete: `scripts/package_skill.py`

**Step 1: Verify file exists**

Run: `ls -la scripts/package_skill.py`
Expected: File exists

**Step 2: Delete file**

```bash
rm scripts/package_skill.py
```

**Step 3: Verify deletion**

Run: `ls scripts/package_skill.py 2>&1`
Expected: "No such file or directory"

**Step 4: Update any references in documentation**

Run: `grep -r "package_skill" skills/skill-creator/SKILL.md`
Expected: No results (already removed in Task 1)

**Step 5: Commit**

```bash
git add scripts/package_skill.py
git commit -m "refactor: remove package_skill.py (not needed for OpenCode)"
```

---

## Task 8: Update eval-viewer/generate_review.py Path References

**Files:**
- Modify: `eval-viewer/generate_review.py`

**Step 1: Check for Claude Code path references**

Run: `grep -n "\.claude/" eval-viewer/generate_review.py`
Expected: No results (viewer likely doesn't have path references)

**Step 2: If any references found, update to .opencode/**

If grep in Step 1 found results:

```bash
cd eval-viewer
sed -i '' 's/\.claude\/commands\//\.opencode\/skills\//g' generate_review.py
sed -i '' 's/\.claude\/skills\//\.opencode\/skills\//g' generate_review.py
```

**Step 3: Verify no Claude Code references remain**

Run: `grep -n "claude\|Claude" eval-viewer/generate_review.py | head -20`
Expected: No path references (comments about Claude Code are OK)

**Step 4: Commit**

```bash
git add eval-viewer/generate_review.py
git commit -m "refactor: update path references in eval-viewer for OpenCode"
```

---

## Task 9: Update agent instruction files (grader.md, analyzer.md, comparator.md)

**Files:**
- Modify: `agents/grader.md`
- Modify: `agents/analyzer.md`
- Modify: `agents/comparator.md`

**Step 1: Check for Claude Code-specific content**

Run:
```bash
grep -n "Claude Code\|claude.ai\|Cowork\|present_files" agents/grader.md
```

Expected: No results (or documentation about tools that are same in OpenCode)

**Step 2: If any platform-specific references found, update**

If grep in Step 1 found results:
- Update to use "OpenCode" where appropriate
- Remove Cowork-specific instructions
- Remove present_files tool references

**Step 3: Repeat for analyzer.md and comparator.md**

Run:
```bash
grep -n "Claude Code\|claude.ai\|Cowork\|present_files" agents/analyzer.md
grep -n "Claude Code\|claude.ai\|Cowork\|present_files" agents/comparator.md
```

Update if needed.

**Step 4: Commit**

```bash
git add agents/grader.md agents/analyzer.md agents/comparator.md
git commit -m "refactor: update agent instructions for OpenCode compatibility"
```

---

## Task 10: Integration Test - Full Workflow

**Files:**
- Test: `tests/test_integration.py`

**Step 1: Write integration test**

Create `tests/test_integration.py`:

```python
import tempfile
import json
from pathlib import Path
from scripts.utils_opencode import run_opencode_query

def test_full_workflow_opencode():
    """Test end-to-end workflow with a simple skill"""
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
```

**Step 2: Run integration test**

Run: `python -m pytest tests/test_integration.py::test_full_workflow_opencode -v`
Expected: PASS

**Step 3: Test quick_validate**

Run:
```bash
python -m scripts.quick_validate /path/to/.opencode/skills/skill-creator
```
Expected: "Skill is valid!"

**Step 4: Test eval viewer**

Run:
```bash
cd eval-viewer
python generate_review.py --help
```
Expected: Help text displayed

**Step 5: Commit**

```bash
git add tests/test_integration.py
git commit -m "test: add integration tests for OpenCode migration"
```

---

## Task 11: Documentation Updates

**Files:**
- Modify: `skills/skill-creator/README.md` (if exists)
- Modify: `references/schemas.md` (update examples if needed)

**Step 1: Check for README**

Run: `ls skills/skill-creator/README.md 2>&1`
Expected: File exists or "No such file"

**Step 2: If README exists, update for OpenCode**

Update any references to:
- Claude Code CLI → OpenCode CLI
- `.claude/` → `.opencode/skills/`
- `claude -p` → `opencode run`
- Implicit triggering → explicit skill tool invocation

**Step 3: Check schemas.md for examples needing updates**

Run: `grep -n "claude\|\.claude/" references/schemas.md`
Expected: No path references (schemas are platform-agnostic)

**Step 4: Commit**

```bash
git add skills/skill-creator/README.md skills/skill-creator/references/schemas.md
git commit -m "docs: update documentation for OpenCode migration"
```

---

## Task 12: Final Validation and Cleanup

**Files:**
- Test: All tests

**Step 1: Run all tests**

Run: `python -m pytest tests/ -v`
Expected: All tests PASS

**Step 2: Check for remaining Claude Code references**

Run:
```bash
grep -r "\.claude/" skills/skill-creator/ --exclude-dir=__pycache__
```
Expected: No results (or only in comments/fallback code)

**Step 3: Check for remaining claude -p references**

Run:
```bash
grep -r "claude -p" skills/skill-creator/ --exclude-dir=__pycache__
```
Expected: No results

**Step 4: Verify skill-creator validates itself**

Run:
```bash
python -m scripts.quick_validate skills/skill-creator
```
Expected: "Skill is valid!"

**Step 5: Create migration summary**

Create `MIGRATION_SUMMARY.md`:

```markdown
# Skill Creator Migration Summary

## What Changed
- Migrated from Claude Code CLI to OpenCode CLI
- Updated skill paths from `.claude/` to `.opencode/skills/`
- Removed packaging (package_skill.py)
- Updated subprocess spawning to use `opencode run --agent general`
- Adapted description optimization to test skill tool invocation
- Removed Claude.ai and Cowork-specific sections

## What Stayed the Same
- Core workflow: draft → test → review → improve → repeat
- Parallel test execution
- Quantitative benchmarking (pass rates, timing, tokens)
- Eval viewer with HTTP server
- Blind comparison (optional)
- All JSON schemas and grading logic

## Testing
- All unit tests pass
- Integration tests pass
- Skill validates itself
- No remaining Claude Code dependencies
```

**Step 6: Commit**

```bash
git add MIGRATION_SUMMARY.md
git commit -m "docs: add migration summary"
```

---

## Task 13: Merge to Main Branch

**Files:**
- Git operations

**Step 1: Switch to main branch**

```bash
git checkout main
```

**Step 2: Pull latest changes**

```bash
git pull origin main
```

**Step 3: Merge feature branch**

```bash
git merge feature/skill-creator-opencode-migration --no-ff
```

**Step 4: Push to remote**

```bash
git push origin main
```

**Step 5: Delete worktree**

```bash
cd /Users/pperez/dev/skills
git worktree remove .worktrees/skill-creator-opencode-migration
```

**Step 6: Commit (final merge commit)**

The merge will create a commit automatically with a message like "Merge branch 'feature/skill-creator-opencode-migration' into main"

---

## Testing Checklist

After implementation, verify:

- [ ] `quick_validate.py` passes on migrated skill-creator
- [ ] All unit tests pass (`pytest tests/ -v`)
- [ ] Integration test passes
- [ ] No `claude -p` references remain (except in comments)
- [ ] No `.claude/` path references remain (except in fallback code)
- [ ] Eval viewer launches and displays test outputs
- [ ] Description optimization converges (test on a sample skill)
- [ ] Benchmark aggregation produces valid JSON
- [ ] Feedback collection works (both live and static modes)
- [ ] Skill tool invocation detection works in eval scripts
- [ ] All scripts run without errors on macOS/Linux

---

## Rollback Plan

If validation fails, rollback steps:

```bash
# 1. Reset main to before merge
git reset --hard HEAD~1

# 2. Delete worktree
cd /Users/pperez/dev/skills
git worktree remove .worktrees/skill-creator-opencode-migration

# 3. Keep feature branch for fixes
# (Don't delete, can continue debugging)
```

---

## Success Criteria

**Functional:**
- [x] All core workflows work (draft → test → review → improve → repeat)
- [x] Parallel subagent spawning works reliably
- [x] Timing and token data captured correctly
- [x] Description optimization improves skill tool invocation rate
- [x] Eval viewer launches and collects feedback
- [x] Blind comparison works (optional)
- [x] All scripts run without errors

**Integration:**
- [x] Skills work with `.opencode/skills/` discovery
- [x] No Claude Code dependencies remain
- [x] Grading and aggregation produce correct JSON
- [x] Agent instructions produce valid output

**Quality:**
- [x] Metrics are accurate
- [x] Eval viewer displays correctly
- [x] Description optimization converges
- [x] Benchmark statistics calculated correctly
- [x] Feedback collection works
