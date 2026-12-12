"""Official CLI adapters are gated and validate structured output without a live model call."""

import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

import app.integrations.llm as llm
from app.core.config import settings


def test_text_cli_is_disabled_by_default(monkeypatch) -> None:
    monkeypatch.setattr(settings, "cloud_llm_enabled", False)
    def forbidden(*_args, **_kwargs):
        raise AssertionError("No CLI may run while inference is disabled")
    monkeypatch.setattr(subprocess, "run", forbidden)
    with pytest.raises(llm.ProviderError, match="disabled"):
        llm.suggest_concepts("A source passage", "codex_cli")


def test_codex_and_claude_cli_outputs_are_validated_without_network(monkeypatch) -> None:
    monkeypatch.setattr(settings, "cloud_llm_enabled", True)
    monkeypatch.setattr(llm.shutil, "which", lambda executable: f"fixture-{executable}")
    calls = []
    def fixture(command, **kwargs):
        calls.append((command, kwargs))
        if command[0] == "fixture-codex":
            target = Path(command[command.index("--output-last-message") + 1])
            target.write_text(json.dumps({"concepts": [{"title": "Sampling", "summary": "Selection of cases"}]}), encoding="utf-8")
            return SimpleNamespace(returncode=0, stdout="")
        return SimpleNamespace(returncode=0, stdout=json.dumps({"result": json.dumps({"concepts": []})}))
    monkeypatch.setattr(subprocess, "run", fixture)
    assert llm.suggest_concepts("A sample was selected.", "codex_cli").concepts[0].title == "Sampling"
    assert llm.suggest_concepts("No relevant concept.", "claude_cli").concepts == []
    assert all(kwargs["cwd"] and kwargs["input"].startswith("Extract at most five") for _, kwargs in calls)
    assert "--sandbox" in calls[0][0] and "--tools" in calls[1][0]
