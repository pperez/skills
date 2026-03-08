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
