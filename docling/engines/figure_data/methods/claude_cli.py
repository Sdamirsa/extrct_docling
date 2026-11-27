# SPDX-FileCopyrightText: The Docling Contributors
# SPDX-License-Identifier: MIT

"""Run one Claude Code session without a terminal (``claude -p``) and read
its event stream. This is the agent method's runtime; the cloud method
calls a model's API (:mod:`.endpoint`).

The session gets nothing of the machine it runs on: no built-in tools
(``--tools ""``), none of the user's or the project's settings, skills,
commands or memory files (``--restricted``, ``--disable-slash-commands``),
no MCP server but the one the caller passes (``--strict-mcp-config``), our
system prompt in place of Claude Code's, and an empty working directory.
What it can do is exactly what the caller passes: the content of one user
message (text and images) and, for an agent, the tools of one MCP server.
That is what makes a run repeatable on another machine, and what keeps a
reader from seeing anything but its figure. (``--safe-mode`` would do the
same for a single call but also switches off the MCP server an agent
needs; measured on Claude Code 2.1.326, the two put the same number of
tokens in front of the model.)

The CLI authenticates as it is set up: its own login, or
``ANTHROPIC_API_KEY``. Given another login's configuration folder
(``config_dir``), the session runs on that login alone
(:func:`session_env`, :func:`check_login`). Pointed at Ollama's
Anthropic-compatible endpoint (``ollama_url``), the same session runs on a
local model.

A session that runs into a usage limit of its login ("You've hit your
session limit · resets 3:45pm", code.claude.com/docs/en/errors.md#usage-limits)
is returned with :attr:`CliRun.limit` set: no figure can be read until the
reset, so the caller stops instead of recording one failure per figure.
"""

from __future__ import annotations

import base64
import io
import json
import os
import re
import subprocess
import tempfile
import time
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

from PIL import Image
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from docling.engines.figure_data.schema import ClaudeAccount

_TEXT_KEPT = 2000
# In ``-p`` a key, a token or a cloud provider always wins over a
# subscription login (code.claude.com/docs/en/authentication.md
# #authentication-precedence): a session sent to another login's folder
# gets none of them. ANTHROPIC_BASE_URL goes too, so that the login's token
# is not sent to another endpoint.
OTHER_CREDENTIALS = (
    "ANTHROPIC_API_KEY",
    "ANTHROPIC_AUTH_TOKEN",
    "CLAUDE_CODE_OAUTH_TOKEN",
    "CLAUDE_CODE_USE_BEDROCK",
    "CLAUDE_CODE_USE_VERTEX",
    "CLAUDE_CODE_USE_FOUNDRY",
    "CLAUDE_CODE_USE_ANTHROPIC_AWS",
    "CLAUDE_CODE_USE_ANTHROPIC_GOOGLE_CLOUD",
    "CLAUDE_CODE_USE_MANTLE",
    "ANTHROPIC_PROFILE",
    "ANTHROPIC_FEDERATION_RULE_ID",
    "ANTHROPIC_BASE_URL",
)
# A Claude Code session that starts this process (an agent running the
# step) names itself to its children: such a session on another login must
# not take itself for the parent's child or reach the parent's messaging
# socket. Every ``CLAUDE_CODE_*`` name goes too (the provider switches and
# the OAuth token above among them); the child needs none of them.
PARENT_SESSION = ("CLAUDECODE", "CLAUDE_PID", "CLAUDE_EFFORT")
PARENT_SESSION_PREFIX = "CLAUDE_CODE_"
# "You've hit your session limit · resets 3:45pm", also weekly, Opus,
# Sonnet, monthly spend and usage limits: the whole line, reset included.
_LIMIT = re.compile(r"You(?:'|\u2019)ve hit your [^\n]*?limit[^\n]*")
_AUTH_STATUS_TIMEOUT_S = 60


class ClaudeCliError(RuntimeError):
    """The CLI is missing, failed, or returned no usable result."""


class ClaudeLoginError(ClaudeCliError):
    """The configuration folder holds no Claude Code login."""


class _AuthStatus(BaseModel):
    """The fields of ``claude auth status`` (JSON) that are kept."""

    model_config = ConfigDict(populate_by_name=True)

    logged_in: bool = Field(default=False, alias="loggedIn")
    auth_method: str | None = Field(default=None, alias="authMethod")


class ToolCall(BaseModel):
    name: str
    input: dict[str, Any] = Field(default_factory=dict)


class CliRun(BaseModel):
    """One finished (or stopped) session."""

    structured: dict[str, Any] | None = None
    text: str = ""
    seconds: float = 0.0
    turns: int = 0
    cost_usd: float | None = None
    input_tokens: int = 0
    output_tokens: int = 0
    tool_calls: list[ToolCall] = Field(default_factory=list)
    tools_offered: list[str] = Field(default_factory=list)
    model: str | None = None
    error: str | None = None
    # The session ran into a usage limit of its login: Claude Code's
    # message, with the reset time when it gives one.
    limit: str | None = None
    # The stream with image data taken out: what was said and done, in order.
    events: list[dict[str, Any]] = Field(default_factory=list)


Runner = Callable[..., "subprocess.CompletedProcess[str]"]


def session_env(
    base: Mapping[str, str],
    *,
    config_dir: Path | None = None,
    ollama_url: str | None = None,
) -> dict[str, str]:
    """The environment of a session: *base* (this process's), on the login
    in *config_dir* with no other credential and nothing of a Claude Code
    session that started this process, or pointed at Ollama."""
    if config_dir is not None and ollama_url is not None:
        raise ValueError("a session runs on a Claude Code login or on Ollama, not both")
    env = dict(base)
    if config_dir is not None:
        env = {
            name: value
            for name, value in env.items()
            if name not in OTHER_CREDENTIALS
            and name not in PARENT_SESSION
            and not name.startswith(PARENT_SESSION_PREFIX)
        }
        env["CLAUDE_CONFIG_DIR"] = str(config_dir)
    if ollama_url is not None:
        env.update(
            ANTHROPIC_BASE_URL=ollama_url,
            ANTHROPIC_AUTH_TOKEN="ollama",
            ANTHROPIC_API_KEY="",
        )
    return env


def check_login(
    command: str, config_dir: Path, *, runner: Runner = subprocess.run
) -> ClaudeAccount:
    """``claude auth status`` on the login in *config_dir*, in the
    environment its sessions get: the account by the folder's name and its
    auth method, or :class:`ClaudeLoginError`."""
    how_to = (
        f"log in there with `CLAUDE_CONFIG_DIR={config_dir} {command}` and "
        "/login, then run again"
    )
    try:
        done = runner(
            [command, "auth", "status", "--json"],
            capture_output=True,
            text=True,
            env=session_env(os.environ, config_dir=config_dir),
            timeout=_AUTH_STATUS_TIMEOUT_S,
            check=False,
        )
    except FileNotFoundError as exc:
        raise ClaudeCliError(
            f"{command!r} is not installed or not on PATH: the agent "
            "method runs through the Claude Code CLI"
        ) from exc
    except subprocess.TimeoutExpired as exc:
        raise ClaudeLoginError(
            f"`{command} auth status` gave no answer in "
            f"{_AUTH_STATUS_TIMEOUT_S} s for the login in {config_dir}"
        ) from exc
    try:
        status = _AuthStatus.model_validate_json(done.stdout or "")
    except ValidationError:
        status = _AuthStatus()
    if not status.logged_in:
        raise ClaudeLoginError(f"no Claude Code login in {config_dir}: {how_to}")
    return ClaudeAccount(label=config_dir.name, auth_method=status.auth_method)


def image_block(image: Image.Image, max_side: int) -> dict[str, Any]:
    """*image* as a content block, scaled down to *max_side* when larger."""
    if max(image.size) > max_side:
        ratio = max_side / max(image.size)
        image = image.resize(
            (max(1, round(image.width * ratio)), max(1, round(image.height * ratio))),
            Image.Resampling.LANCZOS,
        )
    buffer = io.BytesIO()
    image.convert("RGB").save(buffer, format="PNG")
    return {
        "type": "image",
        "source": {
            "type": "base64",
            "media_type": "image/png",
            "data": base64.b64encode(buffer.getvalue()).decode("ascii"),
        },
    }


def text_block(text: str) -> dict[str, Any]:
    return {"type": "text", "text": text}


def run_claude(
    *,
    command: str,
    model: str,
    system_prompt: str,
    content: list[dict[str, Any]],
    timeout_s: float,
    json_schema: dict[str, Any] | None = None,
    mcp_servers: dict[str, Any] | None = None,
    allowed_tools: Sequence[str] = (),
    effort: str | None = None,
    max_cost_usd: float | None = None,
    ollama_url: str | None = None,
    config_dir: Path | None = None,
    runner: Runner = subprocess.run,
) -> CliRun:
    """One session: *content* as the only user message, *system_prompt* as
    the whole system prompt, on the login in *config_dir* when given. A
    session that runs past *timeout_s* is stopped and returned with what
    its stream held until then."""
    args = [
        command,
        "-p",
        "--model",
        model,
        "--tools",
        "",
        "--system-prompt",
        system_prompt,
        "--input-format",
        "stream-json",
        "--output-format",
        "stream-json",
        "--verbose",
        "--no-session-persistence",
        "--strict-mcp-config",
        "--restricted",
        "--disable-slash-commands",
        "--permission-prompts",
        "none",
    ]
    if json_schema is not None:
        args += ["--json-schema", json.dumps(json_schema)]
    if mcp_servers:
        args += ["--mcp-config", json.dumps({"mcpServers": mcp_servers})]
    if allowed_tools:
        args += ["--allowedTools", ",".join(allowed_tools)]
    if effort is not None:
        args += ["--effort", effort]
    if max_cost_usd is not None:
        args += ["--max-budget-usd", f"{max_cost_usd:g}"]
    env = session_env(os.environ, config_dir=config_dir, ollama_url=ollama_url)
    message = {"type": "user", "message": {"role": "user", "content": content}}
    started = time.perf_counter()
    error: str | None = None
    with tempfile.TemporaryDirectory(prefix="figure_reader_") as cwd:
        try:
            done = runner(
                args,
                input=json.dumps(message) + "\n",
                capture_output=True,
                text=True,
                cwd=cwd,
                env=env,
                timeout=timeout_s,
                check=False,
            )
            stdout, stderr, code = done.stdout or "", done.stderr or "", done.returncode
        except FileNotFoundError as exc:
            raise ClaudeCliError(
                f"{command!r} is not installed or not on PATH: the agent "
                "method runs through the Claude Code CLI"
            ) from exc
        except subprocess.TimeoutExpired as exc:
            stdout, stderr, code = _text(exc.stdout), _text(exc.stderr), 0
            error = f"stopped after {timeout_s:g} s"
    run = parse_stream(stdout)
    run.seconds = round(time.perf_counter() - started, 2)
    if run.limit is None and code != 0 and (said := _LIMIT.search(stderr)):
        run.limit = said.group(0).strip()
    if error is not None:
        run.error = error
    elif code != 0 and run.error is None:
        run.error = f"claude exited with {code}: {(stderr or stdout).strip()[-400:]}"
    return run


def parse_stream(stdout: str) -> CliRun:
    """The session a ``--output-format stream-json`` stream describes.

    A usage limit (:attr:`CliRun.limit`) is a session without a successful
    result that says so: Claude Code's "You've hit your … limit" in an
    assistant message or the result, a ``rate_limit_event`` that rejects,
    or retries (``system/api_retry``) whose last error is ``rate_limit``.
    """
    run = CliRun()
    succeeded = False
    said: str | None = None
    rejected: str | None = None
    last_error: str | None = None
    for line in stdout.splitlines():
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        kind = event.get("type")
        if kind == "system" and event.get("subtype") == "init":
            run.tools_offered = list(event.get("tools") or [])
            run.model = event.get("model")
            run.events.append(
                {
                    "type": "init",
                    "model": run.model,
                    "tools": run.tools_offered,
                    "mcp_servers": event.get("mcp_servers"),
                }
            )
        elif kind == "system" and event.get("subtype") == "api_retry":
            last_error = event.get("error")
            run.events.append(
                {
                    "type": "api_retry",
                    "attempt": event.get("attempt"),
                    "error": last_error,
                    "error_status": event.get("error_status"),
                }
            )
        elif kind == "rate_limit_event":
            info = event.get("rate_limit_info") or {}
            if info.get("status") == "rejected":
                resets = info.get("resetsAt")
                rejected = "usage limit reached"
                if isinstance(resets, int | float):
                    when = time.localtime(resets)
                    rejected += f" · resets {time.strftime('%Y-%m-%d %H:%M %Z', when)}"
                run.events.append({"type": "rate_limit_event", "status": "rejected"})
        elif kind in ("assistant", "user"):
            blocks = event.get("message", {}).get("content")
            if isinstance(blocks, str):
                blocks = [{"type": "text", "text": blocks}]
            kept = [_kept(block) for block in blocks or []]
            run.events.append({"type": kind, "content": kept})
            if kind == "assistant":
                # A reply after retries: the retries are over.
                last_error = event.get("error")
            for block in blocks or []:
                if kind == "assistant" and block.get("type") == "tool_use":
                    run.tool_calls.append(
                        ToolCall(
                            name=block.get("name", ""), input=block.get("input") or {}
                        )
                    )
                if kind == "assistant" and block.get("type") == "text":
                    found = _LIMIT.search(str(block.get("text", "")))
                    said = found.group(0).strip() if found else said
        elif kind == "result":
            usage = event.get("usage") or {}
            run.structured = event.get("structured_output")
            run.text = str(event.get("result") or "")
            run.turns = int(event.get("num_turns") or 0)
            run.cost_usd = event.get("total_cost_usd")
            run.input_tokens = sum(
                int(usage.get(key) or 0)
                for key in (
                    "input_tokens",
                    "cache_creation_input_tokens",
                    "cache_read_input_tokens",
                )
            )
            run.output_tokens = int(usage.get("output_tokens") or 0)
            found = _LIMIT.match(run.text.strip())
            said = found.group(0).strip() if found else said
            if event.get("is_error"):
                run.error = (
                    f"{event.get('subtype') or 'error'}: "
                    f"{str(event.get('result') or event.get('api_error_status'))[:400]}"
                )
            else:
                succeeded = found is None
            run.events.append(
                {
                    "type": "result",
                    "subtype": event.get("subtype"),
                    "stop_reason": event.get("stop_reason"),
                    "turns": run.turns,
                    "cost_usd": run.cost_usd,
                    "usage": usage,
                    "permission_denials": event.get("permission_denials"),
                }
            )
    if not succeeded:
        run.limit = said or rejected
        if run.limit is None and last_error == "rate_limit":
            run.limit = (
                "rate limited (HTTP 429) until the session ended; no reset time given"
            )
    return run


def _kept(block: dict[str, Any]) -> dict[str, Any]:
    """A content block for the trace: image data replaced by its size, long
    text cut."""
    kind = block.get("type")
    if kind == "image":
        data = (block.get("source") or {}).get("data") or block.get("data") or ""
        return {"type": "image", "base64_chars": len(data)}
    if kind == "text":
        return {"type": "text", "text": str(block.get("text", ""))[:_TEXT_KEPT]}
    if kind == "thinking":
        return {"type": "thinking", "chars": len(str(block.get("thinking", "")))}
    if kind == "tool_use":
        return {
            "type": "tool_use",
            "name": block.get("name"),
            "input": block.get("input"),
        }
    if kind == "tool_result":
        inner = block.get("content")
        if isinstance(inner, list):
            inner = [_kept(item) for item in inner if isinstance(item, dict)]
        elif isinstance(inner, str):
            inner = inner[:_TEXT_KEPT]
        return {
            "type": "tool_result",
            "is_error": bool(block.get("is_error")),
            "content": inner,
        }
    return {"type": str(kind)}


def _text(raw: object) -> str:
    if isinstance(raw, bytes):
        return raw.decode("utf-8", errors="replace")
    return raw if isinstance(raw, str) else ""
