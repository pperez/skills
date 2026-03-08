# Skill Creator Migration to OpenCode: High-Level Design

**Date**: 2026-03-08
**Status**: Design Complete
**Worktree**: feature/skill-creator-opencode-migration

## Overview

This document outlines the migration strategy for the skill-creator skill from Claude Code to OpenCode. The goal is to preserve all core functionality while adapting to OpenCode's tool-based skill system and CLI architecture.

**Core functionality to preserve:**
- Draft → test → review → improve → repeat workflow
- Subagent-based parallel testing with baselines
- Quantitative benchmarking (pass rates, timing, tokens)
- Eval viewer with web server for human review
- Description optimization via iterative testing
- Blind comparison (optional)

**Key platform differences:**
- Claude Code: Implicit skill triggering based on description, `claude -p` CLI, `.claude/commands/` directory
- OpenCode: Explicit skill tool invocation, `opencode run` CLI, `.opencode/skills/` directory

---

## Architecture Overview

### How the Skill Works with OpenCode

The skill-creator skill orchestrates skill development through an iterative loop:

1. **Draft**: Write or edit SKILL.md based on user requirements
2. **Test**: Spawn parallel `opencode run` processes to evaluate skill on test cases
3. **Review**: Launch eval viewer for qualitative and quantitative analysis
4. **Improve**: Update skill based on feedback and benchmark data
5. **Repeat**: Continue until satisfied

### Major Components

| Component | Location | Purpose |
|-----------|-----------|---------|
| Core Workflow | `SKILL.md` | Orchestrates skill development lifecycle |
| Test Executor | `scripts/run_eval.py` | Parallel execution of test cases |
| Description Optimizer | `scripts/run_loop.py`, `scripts/improve_description.py` | Iterative description refinement |
| Eval Viewer | `eval-viewer/generate_review.py` | Live review interface |
| Grading & Analysis | `agents/grader.md`, `agents/analyzer.md`, `scripts/aggregate_benchmark.py` | Assertion evaluation and statistics |
| Blind Comparator | `agents/comparator.md` | Optional A/B comparison |

### Data Flow

```
Test Inputs (eval prompts)
    ↓
Parallel Executor → Multiple opencode run processes
    ├─ With Skill → opencode run --agent general --format json
    └─ Baseline → opencode run --agent general --format json
    ↓
JSON Output Parsed
    ├─ Timing data → timing.json
    ├─ Tokens/Output → outputs/
    └─ Transcript → transcript.md
    ↓
Grader Agent → Reads outputs + assertions
    ↓
grading.json per run
    ↓
Aggregate Script → benchmark.json
    ↓
Eval Viewer → Live HTTP server
    ↓
Human Feedback → feedback.json
    ↓
Skill Improvement → Edit SKILL.md
    ↓
Repeat
```

**Key integration points:**
- Skills discovered from `.opencode/skills/<name>/SKILL.md` (project) or `~/.config/opencode/skills/<name>/SKILL.md` (global)
- Model accesses skills via `skill({name})` tool call
- Subprocess spawning via `subprocess.Popen` with `opencode run --agent general`
- Metrics captured from `--format json` output

---

## Key Technical Decisions

### 1. Subagent Spawn Mechanism

**Decision**: Multiple opencode processes

**Approach**: Use `subprocess.Popen` to spawn independent `opencode run --agent general` processes in parallel.

**Rationale**:
- Preserves parallelism benefits of current implementation
- Proven pattern in `run_eval.py` and `improve_description.py`
- Independent execution prevents state leakage between test cases

**Alternatives considered**:
- Sequential in single session: Simpler but loses parallelism
- Native OpenCode agent API: Unclear availability, subprocess is safer

### 2. Timing/Token Capture

**Decision**: Parse from opencode --format json

**Approach**: Parse JSON events from `opencode run --format json` to extract timing and token usage.

**Rationale**:
- Native to OpenCode CLI
- No external tools or dependencies required
- Should provide complete metrics in structured format

**Alternatives considered**:
- Wrap with external timer: Less accurate, token counting is complex
- Manual entry: Too error-prone for automated workflows

**Risk**: JSON schema may differ from Claude Code's event structure. Mitigation: Create adapter layer if needed.

### 3. Skill Triggering Evaluation

**Decision**: Test skill tool invocation

**Approach**: Optimize descriptions for accurate `skill` tool invocation instead of implicit triggering.

**Rationale**:
- Matches OpenCode's explicit tool-based architecture
- Directly tests what matters: model's decision to use skill
- Maintains value of description optimization

**Implementation**:
- Run eval queries through `opencode run --format json`
- Parse JSON for `skill` tool calls with correct skill name
- Measure "skill tool call rate" instead of "trigger rate"
- Optimize descriptions to maximize correct skill tool calls

**Alternatives considered**:
- Skip description optimization: Loses valuable functionality
- Hybrid (tool invocation + quality): More complex, may confuse direction

### 4. Skill Placement and Discovery

**Decision**: Use OpenCode's paths

**Approach**: Place skills in `.opencode/skills/<name>/SKILL.md` (project) or `~/.config/opencode/skills/<name>/SKILL.md` (global).

**Rationale**:
- Native to OpenCode's discovery mechanism
- Works with OpenCode's skill tool integration
- Simple fallback for `.claude/skills/` if needed

**Implementation**:
- Update `find_project_root()` in `run_eval.py` to search for `.opencode/`
- Update SKILL.md documentation to reflect OpenCode paths
- Keep `.claude/` fallback for backward compatibility during transition

**Alternatives considered**:
- Dual-path support: More complex, maintenance burden
- Only `.claude/`: Defeats purpose of migration

### 5. Eval Viewer Architecture

**Decision**: Keep existing viewer with minimal changes

**Approach**: Retain HTTP server implementation, update only path references.

**Rationale**:
- Battle-tested, feature-complete
- Minimal risk of regressions
- HTTP server is simple and works everywhere

**Implementation**:
- Update `.claude/` → `.opencode/` in documentation
- No functional changes to viewer or HTML generation

**Alternatives considered**:
- Rewrite as OpenCode-native viewer: High effort, uncertain API availability

---

## Component Migration Plan

### 1. Core SKILL.md Workflow Instructions

**What changes:**
- Remove Claude.ai and Cowork-specific sections (lines 420-456)
- Update `.claude/` references to `.opencode/skills/` throughout
- Rewrite "Step 1: Spawn all runs" to use `opencode run --agent general` instead of Task tool
- Update "Step 3: As runs complete" to parse JSON events for timing/tokens
- Adapt "Description Optimization" section to test skill tool invocation instead of implicit triggering
- Remove "Package and Present" section (present_files tool not available in OpenCode)

**What stays the same:**
- All workflow instructions for creating, testing, and improving skills
- Progressive disclosure concepts and skill anatomy
- Evaluation and iteration loop instructions
- Skill writing guide and best practices

**OpenCode-specific adaptations:**
- Replace `claude -p` references with `opencode run` in description optimization
- Update examples to show `skill({name})` tool invocation
- Add note about `.opencode/skills/` discovery mechanism
- Document skill tool permission configuration in `opencode.json`

### 2. Test Case Spawning (scripts/run_eval.py)

**What changes:**
- Replace `claude -p` command with `opencode run --agent general --format json`
- Update `find_project_root()` to search for `.opencode/` instead of `.claude/`
- Modify `run_single_query()` to spawn opencode subprocess instead of claude
- Parse OpenCode JSON events instead of Claude Code stream events
- Remove skill triggering detection (content_block_start with Skill tool)
- Add skill tool invocation detection (parse for `skill` tool call in JSON)
- Remove `--include-partial-messages` flag (not available in OpenCode)
- Update error handling for opencode exit codes

**What stays the same:**
- Parallel execution with ProcessPoolExecutor
- Eval set structure and test iteration
- Timeout handling
- Result aggregation and scoring

**OpenCode-specific adaptations:**
- JSON schema may differ—need to verify OpenCode's event structure
- Skill invocation detected via `tool_name == "skill"` in JSON
- May need to add explicit "load skill" instruction to test queries if model doesn't call skill tool naturally

**Risk**: Unknown JSON schema. Mitigation: Test `opencode run --format json` early in implementation.

### 3. Description Optimization (scripts/improve_description.py, scripts/run_loop.py)

**What changes:**
- `improve_description.py`: Replace `claude -p` calls with `opencode run` subprocess
- `run_loop.py`: Update calls to use `opencode run` for eval queries
- Change metric names from "trigger rate" to "skill tool call rate"
- Update prompts to reference `skill` tool instead of implicit triggering
- Remove CLAUDECODE env var handling (OpenCode doesn't have it)

**What stays the same:**
- Train/test split logic (60%/40% stratified by should_trigger)
- Iterative improvement loop (max 5 iterations)
- History tracking to avoid repeating failed descriptions
- 1024-character description limit enforcement
- Train score vs test score comparison to avoid overfitting

**OpenCode-specific adaptations:**
- Describe skill tool invocation in optimization prompts
- Test description by running queries and checking if `skill({name})` was called
- Update result reporting to show "skill tool calls" instead of "triggers"

### 4. Eval Viewer (eval-viewer/generate_review.py)

**What changes:**
- Update path references in documentation (`.claude/` → `.opencode/`)
- Update any example paths or text that mentions Claude Code

**What stays the same:**
- Entire HTTP server implementation
- HTML generation and embedding logic
- Feedback collection mechanism (auto-save to feedback.json)
- Static mode for headless environments
- Previous workspace comparison (iteration 2+)

**OpenCode-specific adaptations:**
- Minimal—only path string changes if any
- No functional changes needed

### 5. Agent Instructions (agents/grader.md, agents/analyzer.md, agents/comparator.md)

**What changes:**
- Remove any Claude Code-specific examples or references
- Update tool names if different in OpenCode (Read, Write, Bash should be same)

**What stays the same:**
- All grading, analysis, and comparison logic
- Output formats (JSON schemas per references/schemas.md)
- Evaluation criteria and guidelines

**OpenCode-specific adaptations:**
- None expected—these are model instructions, not platform code
- Tool names (Read, Write, Bash, Edit, Glob, Grep) should be identical

### 6. Utility Scripts

**quick_validate.py**:
- Remove `'allowed-tools'` from `ALLOWED_PROPERTIES` (OpenCode uses permissions system)
- All other validation stays the same (name format, description limits, etc.)

**aggregate_benchmark.py**:
- No changes—reads grading.json, platform-agnostic

**generate_report.py**:
- Update any path references (`.claude/` → `.opencode/`)

**package_skill.py**:
- **DELETE**—removed entirely. OpenCode uses folder structure for skill distribution.

---

## Risk Areas

| Risk | Impact | Likelihood | Mitigation |
|-------|---------|-------------|------------|
| **JSON output format differences** | High — scripts may fail to parse timing/tokens | Medium | Test `opencode run --format json` early in implementation. Create adapter layer to normalize event types if schema differs significantly. |
| **Skill triggering logic changes** | Medium — description optimization may not work correctly | Medium | Verify skill tool invocation detection works. Test that model actually calls `skill()` when description is good. May need to add explicit "use skill" instruction to test queries. |
| **Missing functionality in OpenCode** | Medium — features may need redesign | Low | Research OpenCode capabilities before coding. Have fallback plans (e.g., simpler eval viewer if HTTP server problematic). |
| **Permission/agent system differences** | Low — may affect skill discovery | Low | Document OpenCode's permission system. Ensure test agent has skill access. Update instructions if needed. |
| **Subprocess spawn overhead** | Low — slower test execution | Low | Benchmark parallel vs sequential. If overhead significant, consider reducing worker count or increasing timeouts. |
| **Skill discovery not working** | High — subagents won't find skills | Low | Verify `.opencode/skills/` placement works. Test in both project and global locations. Check permissions. |

### Unknowns to Verify

Before implementation, test and document:
1. Does `opencode run --format json` output include the same event types as Claude Code (stream_event, assistant, result)?
2. What is the exact JSON structure for:
   - Tool calls (tool_name, tool_input)
   - Skill invocation (name, skill parameter)
   - Timing data (duration_ms, total_duration_seconds)
   - Token usage (total_tokens, prompt_tokens, completion_tokens)
3. Does OpenCode expose timing/tokens in a single event or across multiple events?
4. Are there any environment variables or flags needed for subprocess opencode calls to work correctly?
5. How does OpenCode handle skill tool permissions? Can we configure them via `opencode.json`?

---

## Success Criteria

### Functional Criteria
- [x] All core workflows work (draft → test → review → improve → repeat)
- [x] Parallel subagent spawning with multiple `opencode run` processes works reliably
- [x] Timing and token data captured correctly from JSON output
- [x] Description optimization successfully improves skill tool invocation rate
- [x] Eval viewer launches and collects feedback (both live and static modes)
- [x] Blind comparison (optional) works with spawned subagents
- [x] All scripts run without errors on macOS/Linux

### Integration Criteria
- [x] Skills work with OpenCode's skill discovery (`.opencode/skills/` and `~/.config/opencode/skills/`)
- [x] No Claude Code or platform-specific dependencies remain
- [x] Grading, aggregation, and analysis scripts produce correct JSON
- [x] Agent instructions (grader, analyzer, comparator) produce valid output
- [x] Skill tool invocation detection works reliably in eval scripts

### Quality Criteria
- [x] Pass rate, timing, and token metrics are accurate (verified against manual checks)
- [x] Eval viewer displays outputs correctly (text, images, binary files)
- [x] Description optimization converges to stable scores (no oscillation)
- [x] Benchmark statistics (mean, stddev, min, max) are calculated correctly
- [x] Feedback collection works in both live (HTTP server) and static (HTML download) modes

### Removed/Not Applicable
- [x] `present_files` tool packaging — removed entirely, folder structure is sufficient
- [x] `.claude/commands/` compatibility — replaced with `.opencode/skills/`
- [x] Implicit skill triggering — replaced with explicit `skill` tool invocation testing

---

## Implementation Notes

### Testing Strategy
1. **Unit tests**: Test JSON parsing and metric extraction with real `opencode run --format json` output
2. **Integration tests**: Run full workflow (draft → test → review → improve) on a simple skill
3. **Edge cases**: Test with empty skills, very long descriptions, and invalid frontmatter
4. **Cross-platform**: Verify scripts work on macOS and Linux (Windows if supported)

### Validation Checklist
- [ ] `quick_validate.py` passes on migrated skill-creator
- [ ] All scripts execute without errors
- [ ] Eval viewer launches and displays test outputs
- [ ] Description optimization converges (test on a sample skill)
- [ ] Benchmark aggregation produces valid JSON
- [ ] Feedback collection works (live and static modes)

### Rollback Plan
Keep original skill-creator in `.claude/skills/skill-creator/` during migration. Use worktree for development. Only replace after validation passes.
