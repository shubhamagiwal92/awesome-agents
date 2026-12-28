import asyncio

import pytest
from claude_agent_sdk import ResultMessage

import main


def result(**changes):
    values = dict(
        subtype="success",
        duration_ms=1,
        duration_api_ms=1,
        is_error=False,
        num_turns=1,
        session_id="test",
        result="private result",
    )
    return ResultMessage(**{**values, **changes})


def fake_query(message):
    async def query(**_):
        yield message

    return query


def test_loads_the_shared_skill_without_frontmatter():
    text = main.load_instructions(main.skill_path())
    assert text
    assert not text.startswith("---")


def test_rejects_a_skill_without_frontmatter(tmp_path):
    path = tmp_path / "SKILL.md"
    path.write_text("Just text")
    with pytest.raises(ValueError):
        main.load_instructions(path)


def test_run_is_restricted(tmp_path):
    options = main.build_options("instructions", str(tmp_path))
    assert options.tools == main.TOOLS
    assert options.permission_mode == "dontAsk"
    assert options.setting_sources == []
    assert options.strict_mcp_config is True
    assert options.max_turns and options.max_budget_usd


def test_success_prints_the_result_but_does_not_log_it(monkeypatch, capsys, caplog):
    caplog.set_level("INFO")
    monkeypatch.setattr(main, "query", fake_query(result()))
    assert asyncio.run(main.run("private task")) == 0
    assert "private result" in capsys.readouterr().out
    assert "private" not in caplog.text


def test_failure_returns_an_error_code(monkeypatch):
    failed = result(subtype="error_max_turns", is_error=True)
    monkeypatch.setattr(main, "query", fake_query(failed))
    assert asyncio.run(main.run("task")) == 1
