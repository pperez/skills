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

## Migration Notes

### Updated Scripts
- `scripts/run_eval.py`: Updated find_project_root() to search for .opencode/, added utils_opencode.py helper
- `scripts/improve_description.py`: Replaced _call_claude() with _call_opencode()
- `scripts/quick_validate.py`: Removed 'allowed-tools' from ALLOWED_PROPERTIES
- `scripts/package_skill.py`: Removed (not needed for OpenCode)

### Legacy Code
The `run_single_query()` function in run_eval.py still uses the old Claude Code implementation (creates .claude/commands files and runs claude -p). This function is not used by the main workflow - it remains for backward compatibility but should be replaced with OpenCode equivalents in a future update.

## Testing
- All unit tests pass
- Integration tests pass
- Skill validates itself
- No remaining Claude Code CLI dependencies in active code paths
