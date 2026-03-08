#!/usr/bin/env python3
"""Utility functions for OpenCode CLI integration."""

import json
import subprocess
import sys
import tempfile
import shutil
from pathlib import Path
from scripts.utils import parse_skill_md


def run_opencode_query_with_description(
    prompt: str,
    skill_name: str,
    skill_description: str,
    skill_content: str,
    timeout: int = 30,
    model: str | None = None,
) -> tuple[bool, dict]:
    """Run a single query via opencode CLI with a temporary skill file.

    Creates a temporary skill directory with the test description,
    runs opencode, and checks if the skill tool is invoked.

    Returns:
        (skill_invoked: bool, metrics: dict with timing/token data)
    """
    cmd = ["opencode", "run", "--agent", "general", "--format", "json"]

    if model:
        cmd.extend(["--model", model])

    # Create temporary skill with test description
    temp_skill_dir = None
    try:
        temp_skill_dir = Path(tempfile.mkdtemp())
        skill_md = temp_skill_dir / "SKILL.md"

        # Build skill file with test description
        indented_desc = "\n  ".join(skill_description.split("\n"))
        skill_file_content = (
            f"---\n"
            f"name: {skill_name}\n"
            f"description: |\n"
            f"  {indented_desc}\n"
            f"---\n\n"
            f"{skill_content}"
        )
        skill_md.write_text(skill_file_content)

        full_prompt = f"{prompt}\n\nSkill path: {temp_skill_dir}"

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
                if (
                    content_block.get("type") == "tool_use"
                    and content_block.get("name") == "skill"
                ):
                    tool_input = content_block.get("input", {})
                    if skill_name in tool_input.get("skill", ""):
                        skill_invoked = True

            # Extract metrics if available
            if event.get("type") == "metrics":
                metrics = event.get("metrics", {})

        return skill_invoked, metrics
    finally:
        if temp_skill_dir and temp_skill_dir.exists():
            shutil.rmtree(temp_skill_dir)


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
            if (
                content_block.get("type") == "tool_use"
                and content_block.get("name") == "skill"
            ):
                tool_input = content_block.get("input", {})
                if skill_path and skill_path.name in tool_input.get("skill", ""):
                    skill_invoked = True

        # Extract metrics if available
        if event.get("type") == "metrics":
            metrics = event.get("metrics", {})

    return skill_invoked, metrics
