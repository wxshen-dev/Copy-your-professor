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


@pytest.mark.parametrize("provider", ["codex_cli", "claude_cli"])
def test_discussion_cli_structured_fixture(provider, monkeypatch):
    monkeypatch.setattr(settings, "cloud_llm_enabled", True)
    monkeypatch.setattr(llm.shutil, "which", lambda name: name)
    monkeypatch.setenv("CANVAS_TOKEN", "test-only")
    monkeypatch.setenv("OPENAI_API_KEY", "test-only")

    def fixture(command, **kwargs):
        payload = {"answer_en": "Which sample?", "answer_zh": "哪个样本？", "explanation_en": "Clarify.",
                   "explanation_zh": "请澄清。", "evidence_status": "general_knowledge_only"}
        assert not {"CANVAS_TOKEN", "OPENAI_API_KEY", "DATABASE_URL"} & kwargs["env"].keys()
        assert "selected_turn" in kwargs["input"] and "permitted class discussion" in kwargs["input"]
        if provider == "claude_cli":
            assert "--no-session-persistence" in command and "--json-schema" in command
            return SimpleNamespace(returncode=0, stdout=json.dumps({"structured_output": payload}))
        schema = json.loads(Path(command[command.index("--output-schema")+1]).read_text(encoding="utf-8"))
        assert not schema["additionalProperties"]
        Path(command[command.index("--output-last-message")+1]).write_text(json.dumps(payload), encoding="utf-8")
        return SimpleNamespace(returncode=0, stdout="")
    monkeypatch.setattr(subprocess, "run", fixture)
    assert llm.answer_discussion("Discuss selection", "", provider).answer_zh == "哪个样本？"
