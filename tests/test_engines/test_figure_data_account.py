# SPDX-FileCopyrightText: The Docling Contributors
# SPDX-License-Identifier: MIT

"""The agent method on another Claude Code login (``claude_config_dir``):
what reaches its sessions, the check before the first figure, and a usage
limit that stops a run which the next run continues. No model runs: the
sessions are stand-ins (an injected runner, or a ``claude`` executable on
PATH that drives the agent's real tool box)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import typer
from docling_core.types.doc import DoclingDocument
from pydantic import ValidationError
from typer.testing import CliRunner

from docling.engines.figure_data import cli as figdata_cli
from docling.engines.figure_data.cli import EXIT_USAGE_LIMIT, app as figdata_app
from docling.engines.figure_data.methods.agent import AgentReader
from docling.engines.figure_data.methods.claude_cli import (
    ClaudeLoginError,
    parse_stream,
    session_env,
)
from docling.engines.figure_data.methods.toolbox import FigureToolbox
from docling.engines.figure_data.prepare import STEP_DIRNAME, PreparedFigure
from docling.engines.figure_data.schema import ClaudeAccount, FigureDataOptions
from docling.engines.figure_data.step import (
    latest_run,
    needs_step,
    prepare_step,
    run_step,
)

from .test_figure_data import (
    _THREE_BARS,
    _bar_chart_pdf,
    _chart_bundle,
    _points,
    _session,
    _stream,
)

TOOLS: list[str] = [
    f"mcp__figure__{name}" for name in ("look", "record_chart", "finish")
]
LIMIT_MESSAGE = "You've hit your session limit · resets 2:40pm (Europe/Zurich)"
# A session that hits the login's session limit. The assistant message is
# the one Claude Code wrote into the transcript of a session that hit it
# (error, synthetic model, text); init and result have the shapes
# code.claude.com/docs/en/headless.md and agent-sdk/typescript.md give.
LIMIT_SESSION = _stream(
    {
        "type": "system",
        "subtype": "init",
        "tools": TOOLS,
        "mcp_servers": [{"name": "figure", "status": "connected"}],
        "model": "claude-sonnet-5-5",
    },
    {
        "type": "assistant",
        "error": "rate_limit",
        "message": {
            "model": "<synthetic>",
            "role": "assistant",
            "content": [{"type": "text", "text": LIMIT_MESSAGE}],
        },
    },
    {
        "type": "result",
        "subtype": "success",
        "is_error": True,
        "num_turns": 1,
        "total_cost_usd": 0,
        "usage": {"input_tokens": 0, "output_tokens": 0},
        "result": LIMIT_MESSAGE,
    },
)
PARENT_CREDENTIALS = {
    "ANTHROPIC_API_KEY": "sk-parent",
    "ANTHROPIC_AUTH_TOKEN": "token-parent",
    "CLAUDE_CODE_OAUTH_TOKEN": "oauth-parent",
    "CLAUDE_CODE_USE_BEDROCK": "1",
    "CLAUDE_CODE_USE_VERTEX": "1",
    "CLAUDE_CODE_USE_FOUNDRY": "1",
    "ANTHROPIC_PROFILE": "work",
}
# What a Claude Code session that runs the step puts in its children's
# environment (seen in an agent's shell, 2026-11-27).
PARENT_SESSION = {
    "CLAUDECODE": "1",
    "CLAUDE_PID": "4242",
    "CLAUDE_EFFORT": "max",
    "CLAUDE_CODE_CHILD_SESSION": "1",
    "CLAUDE_CODE_SESSION_ID": "parent-session",
    "CLAUDE_CODE_SESSION_ATTENDED": "1",
    "CLAUDE_CODE_ENTRYPOINT": "cli",
    "CLAUDE_CODE_EXECPATH": "/opt/claude",
    "CLAUDE_CODE_MESSAGING_SOCKET": "/tmp/parent.sock",
    "CLAUDE_CODE_MESSAGING_TOKEN": "parent-token",
}


def _login(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A second login's folder at ``~/.claude-gg``, home in *tmp_path*."""
    home = tmp_path / "home"
    (home / ".claude-gg").mkdir(parents=True)
    monkeypatch.setenv("HOME", str(home))
    return home / ".claude-gg"


def _two_chart_bundle(tmp_path: Path) -> tuple[Path, Path]:
    """A bundle with two chart pictures, prepared (``pictures_0``, ``_1``)."""
    pdf = _bar_chart_pdf(tmp_path / "chart.pdf", _THREE_BARS)
    bundle = _chart_bundle(tmp_path, pdf)
    doc = DoclingDocument.load_from_json(bundle / "document.json")
    doc.add_picture(prov=doc.pictures[0].prov[0])
    doc.save_as_json(bundle / "document.json")
    images = bundle / "images"
    (images / "picture_002.png").write_bytes((images / "picture_001.png").read_bytes())
    row = json.loads((bundle / "figures.jsonl").read_text(encoding="utf-8"))
    second = {
        **row,
        "index": 1,
        "self_ref": "#/pictures/1",
        "image_path": "images/picture_002.png",
    }
    (bundle / "figures.jsonl").write_text(
        json.dumps(row) + "\n" + json.dumps(second) + "\n", encoding="utf-8"
    )
    (bundle / "run.json").write_text("{}", encoding="utf-8")
    manifest = prepare_step(bundle, pdf, FigureDataOptions())
    assert [row.folder for row in manifest.prepared] == ["pictures_0", "pictures_1"]
    return bundle, pdf


def _record(figure_dir: Path) -> None:
    """What a reading session does through the tool box."""
    toolbox = FigureToolbox(figure_dir)
    toolbox.call(
        "record_chart",
        {
            "id": PreparedFigure.load(figure_dir).panels[0].id,
            "kind": "bar",
            "points": _points(("A", 0.3), ("B", 0.55), ("C", 0.8)),
        },
    )
    toolbox.call("finish", {"description": "bars", "has_data": True, "not_read": []})


def _figure_of(args: list[str]) -> Path:
    server = json.loads(args[args.index("--mcp-config") + 1])["mcpServers"]["figure"]
    return Path(server["args"][-1])


def _claude(sessions: list[str], calls: list[dict], *, logged_in: bool = True):
    """A runner standing in for ``claude``: ``auth status`` answers as a
    login (with an email that must stay out of every record), each ``-p``
    session plays the next of *sessions*: "read" records the figure's
    chart and finishes, "limit" hits the session limit."""

    def runner(args, **kwargs):
        calls.append({"args": args, **kwargs})
        if args[1:3] == ["auth", "status"]:
            status = {
                "loggedIn": logged_in,
                "authMethod": "claude.ai" if logged_in else "none",
                "email": "reader@example.org",
            }
            return subprocess.CompletedProcess(
                args, 0 if logged_in else 1, stdout=json.dumps(status), stderr=""
            )
        if sessions.pop(0) == "limit":
            return subprocess.CompletedProcess(args, 1, stdout=LIMIT_SESSION, stderr="")
        _record(_figure_of(args))
        return subprocess.CompletedProcess(
            args, 0, stdout=_session(tools=TOOLS, uses=2), stderr=""
        )

    return runner


def test_a_session_on_another_login_gets_its_folder_and_no_credential_of_this_shell(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    login = _login(tmp_path, monkeypatch)
    base = {
        "PATH": "/usr/bin",
        "HOME": "/nonexistent/me",
        **PARENT_CREDENTIALS,
        **PARENT_SESSION,
    }

    assert session_env(base) == base
    on_login = session_env(base, config_dir=login)
    assert on_login == {
        "PATH": "/usr/bin",
        "HOME": "/nonexistent/me",
        "CLAUDE_CONFIG_DIR": str(login),
    }
    on_ollama = session_env(base, ollama_url="http://127.0.0.1:11434")
    assert on_ollama["ANTHROPIC_BASE_URL"] == "http://127.0.0.1:11434"

    options = FigureDataOptions(method="agent", claude_config_dir="~/.claude-gg")
    assert options.claude_config_dir == str(login)
    assert options.model == "claude-sonnet-5-5"
    for name, value in {**PARENT_CREDENTIALS, **PARENT_SESSION}.items():
        monkeypatch.setenv(name, value)
    calls: list[dict] = []
    reader = AgentReader(options, runner=_claude(["read"], calls))
    figure_dir = _two_chart_bundle(tmp_path)[0] / STEP_DIRNAME / "pictures_0"
    reader.read(PreparedFigure.load(figure_dir), figure_dir)

    check, session = calls
    assert check["args"][1:] == ["auth", "status", "--json"]
    assert session["args"][session["args"].index("--model") + 1] == "claude-sonnet-5-5"
    for call in (check, session):
        assert call["env"]["CLAUDE_CONFIG_DIR"] == str(login)
        assert not {*PARENT_CREDENTIALS, *PARENT_SESSION} & set(call["env"])
    assert reader.account == ClaudeAccount(label=".claude-gg", auth_method="claude.ai")

    with pytest.raises(ValidationError, match="ANTHROPIC_BASE_URL"):
        FigureDataOptions(
            method="agent", backend="ollama", claude_config_dir=str(login)
        )
    with pytest.raises(ValidationError, match="no such folder"):
        FigureDataOptions(method="agent", claude_config_dir="~/.claude-none")


def test_a_folder_without_a_login_stops_the_reader_before_any_figure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    login = _login(tmp_path, monkeypatch)
    calls: list[dict] = []

    with pytest.raises(ClaudeLoginError) as stopped:
        AgentReader(
            FigureDataOptions(method="agent", claude_config_dir=str(login)),
            runner=_claude(["read"], calls, logged_in=False),
        )

    assert str(login) in str(stopped.value) and "/login" in str(stopped.value)
    assert [call["args"][1] for call in calls] == ["auth"]


def test_a_usage_limit_stops_the_run_and_the_next_run_continues_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The second figure's session hits the limit: the run stops before it,
    records nothing for it and embeds nothing; the next run reads only
    that figure, continues the same record, and embeds both."""
    login = _login(tmp_path, monkeypatch)
    bundle, pdf = _two_chart_bundle(tmp_path)
    options = FigureDataOptions(method="agent", claude_config_dir=str(login))
    step_dir = bundle / STEP_DIRNAME
    calls: list[dict] = []

    first = run_step(
        bundle,
        pdf,
        options,
        reader=AgentReader(options, runner=_claude(["read", "limit"], calls)),
    )

    assert first.stopped == f"usage limit: {LIMIT_MESSAGE}"
    assert [(f.folder, f.status) for f in first.figures] == [("pictures_0", "read")]
    assert not any(
        (step_dir / "pictures_1" / name).exists()
        for name in ("figure-to-data.json", "result.json", "trace.json")
    )
    assert first.embedded is None
    assert "figure_to_data" not in json.loads((bundle / "run.json").read_text())
    assert needs_step(bundle, options)
    record = (step_dir / "runs" / f"{first.run_id}.json").read_text(encoding="utf-8")
    assert "reader@example.org" not in record and str(login) not in record
    assert json.loads(record)["accounts"] == [
        {"label": ".claude-gg", "auth_method": "claude.ai"}
    ]

    again: list[dict] = []
    second = run_step(
        bundle,
        pdf,
        options,
        reader=AgentReader(options, runner=_claude(["read"], again)),
    )

    sessions = [call["args"] for call in again if "-p" in call["args"]]
    assert [_figure_of(args).name for args in sessions] == ["pictures_1"]
    assert second.run_id == first.run_id and len(second.resumed) == 1
    assert second.stopped is None and second.embedded == 2
    assert [(f.folder, f.status) for f in second.figures] == [
        ("pictures_0", "read"),
        ("pictures_1", "read"),
    ]
    block = json.loads((bundle / "run.json").read_text())["figure_to_data"]
    assert (
        block["figures"] == {"read": 2}
        and block["accounts"][0]["label"] == ".claude-gg"
    )
    assert not needs_step(bundle, options)
    assert latest_run(step_dir) == second


def test_limit_shapes_in_the_stream_and_a_retry_that_recovers() -> None:
    """The three ways a stream says the login has no usage left, and a
    throttle that a later reply ends (not a limit)."""
    init = {"type": "system", "subtype": "init", "tools": TOOLS}
    retry = {
        "type": "system",
        "subtype": "api_retry",
        "attempt": 3,
        "error": "rate_limit",
    }
    rejected = {
        "type": "rate_limit_event",
        "rate_limit_info": {"status": "rejected", "resetsAt": 1795000000},
    }
    reply = {
        "type": "assistant",
        "message": {"content": [{"type": "text", "text": "ok"}]},
    }

    assert parse_stream(LIMIT_SESSION).limit == LIMIT_MESSAGE
    assert "resets" in (parse_stream(_stream(init, rejected)).limit or "")
    assert "rate limited" in (parse_stream(_stream(init, retry, retry)).limit or "")
    assert parse_stream(_stream(init, retry, reply)).limit is None
    assert parse_stream(_session(tools=TOOLS)).limit is None


# A ``claude`` on PATH for the command line: logs each call, answers
# ``auth status`` as a login, and plays the sessions of plan.json in turn.
_STAND_IN = """
import json, os, sys
from pathlib import Path

here = Path(__file__).parent
args = sys.argv[1:]
call = {"args": args[:3], "config_dir": os.environ.get("CLAUDE_CONFIG_DIR"),
        "key_in_env": "ANTHROPIC_API_KEY" in os.environ,
        "parent": [n for n in os.environ if n.startswith("CLAUDE_CODE_")
                   or n in ("CLAUDECODE", "CLAUDE_PID", "CLAUDE_EFFORT")]}
if args[:2] == ["auth", "status"]:
    with (here / "calls.jsonl").open("a") as log:
        log.write(json.dumps(call) + "\\n")
    print(json.dumps({"loggedIn": True, "authMethod": "claude.ai",
                      "email": "reader@example.org"}))
    sys.exit(0)
sys.stdin.read()
server = json.loads(args[args.index("--mcp-config") + 1])["mcpServers"]["figure"]
figure_dir = Path(server["args"][-1])
with (here / "calls.jsonl").open("a") as log:
    log.write(json.dumps({**call, "figure": figure_dir.name}) + "\\n")
plan = json.loads((here / "plan.json").read_text())
(here / "plan.json").write_text(json.dumps(plan[1:]))
if plan[0] == "limit":
    print((here / "limit.jsonl").read_text())
    sys.exit(1)
from docling.engines.figure_data.methods.toolbox import FigureToolbox
from docling.engines.figure_data.prepare import PreparedFigure
toolbox = FigureToolbox(figure_dir)
toolbox.call("record_chart", {"id": PreparedFigure.load(figure_dir).panels[0].id,
    "kind": "bar", "points": [{"category": c, "x": None, "series": None, "value": v}
                              for c, v in (("A", 0.3), ("B", 0.55), ("C", 0.8))]})
toolbox.call("finish", {"description": "bars", "has_data": True, "not_read": []})
print((here / "done.jsonl").read_text())
"""


def test_the_command_exits_75_at_a_usage_limit_and_its_rerun_continues(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """``amir-figdata step --claude-config-dir``: the shell's API key does
    not reach a session, the limit ends the command with exit code 75 and
    the reset time, and the same command run again reads only the figure
    that was left."""
    login = _login(tmp_path, monkeypatch)
    bundle, _ = _two_chart_bundle(tmp_path)
    tools = tmp_path / "bin"
    tools.mkdir()
    (tools / "stand_in.py").write_text(_STAND_IN, encoding="utf-8")
    (tools / "limit.jsonl").write_text(LIMIT_SESSION, encoding="utf-8")
    (tools / "done.jsonl").write_text(_session(tools=TOOLS, uses=2), encoding="utf-8")
    executable = tools / "claude"
    executable.write_text(
        f'#!/bin/sh\nexec "{sys.executable}" "{tools / "stand_in.py"}" "$@"\n',
        encoding="utf-8",
    )
    executable.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tools}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-parent")
    for name, value in PARENT_SESSION.items():
        monkeypatch.setenv(name, value)
    command = [
        "step", str(bundle), "--pdf-dir", str(tmp_path),
        "--method", "agent", "--claude-config-dir", "~/.claude-gg",
    ]  # fmt: skip
    runner = CliRunner()

    refused = runner.invoke(figdata_app, [*command, "--backend", "ollama"])
    (tools / "plan.json").write_text('["read", "limit"]', encoding="utf-8")
    stopped = runner.invoke(figdata_app, command)
    (tools / "plan.json").write_text('["read"]', encoding="utf-8")
    continued = runner.invoke(figdata_app, command)

    assert refused.exit_code == 2 and "ollama" in refused.output
    assert stopped.exit_code == EXIT_USAGE_LIMIT, stopped.output
    assert LIMIT_MESSAGE in " ".join(stopped.output.split())
    assert continued.exit_code == 0, continued.output
    assert "continues run" in continued.output
    calls = [
        json.loads(line)
        for line in (tools / "calls.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    assert [call.get("figure") for call in calls if "-p" in call["args"]] == [
        "pictures_0",
        "pictures_1",
        "pictures_1",
    ]
    assert {call["config_dir"] for call in calls} == {str(login)}
    assert not any(call["key_in_env"] or call["parent"] for call in calls)
    block = json.loads((bundle / "run.json").read_text())["figure_to_data"]
    assert block["figures"] == {"read": 2} and block["stopped"] is None
    assert block["accounts"] == [{"label": ".claude-gg", "auth_method": "claude.ai"}]


def test_read_asks_each_method_for_its_own_effort_unless_told(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """``amir-figdata read`` without ``--effort`` asks the cloud model for
    medium (the default since r6) and the agent for high, as ``step`` does."""
    (tmp_path / "prepare.json").write_text("{}", encoding="utf-8")
    seen: list[FigureDataOptions] = []

    def built(options: FigureDataOptions):
        seen.append(options)
        raise typer.Exit(0)

    monkeypatch.setattr(figdata_cli, "build_reader", built)
    for extra in (["--method", "cloud"], ["--method", "agent"], ["--effort", "high"]):
        result = CliRunner().invoke(figdata_app, ["read", str(tmp_path), *extra])
        assert result.exit_code == 0, result.output

    assert [(o.cloud_reasoning_effort, o.claude_effort) for o in seen] == [
        ("medium", "high"),
        ("medium", "high"),
        ("high", "high"),
    ]
