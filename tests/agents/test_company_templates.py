"""Tests for the company-management agent templates and ``jarvis agents company``."""

from __future__ import annotations

from unittest.mock import patch

import pytest
from click.testing import CliRunner

from openjarvis.agents.manager import AgentManager
from openjarvis.cli import cli
from openjarvis.cli.agent_cmd import COMPANY_TEMPLATE_PREFIX

EXPECTED_DEPARTMENTS = {
    "chief_of_staff",
    "competitive_intel",
    "finance",
    "it_security",
    "legal",
    "marketing",
    "meeting_secretary",
    "operations",
    "people",
    "product",
    "sales",
    "support",
}


def _company_templates() -> list[dict]:
    return [
        t
        for t in AgentManager.list_templates()
        if t.get("id", "").startswith(COMPANY_TEMPLATE_PREFIX)
    ]


def _registered_tool_names() -> set[str]:
    # Scan the source rather than ToolRegistry: conftest clears registries
    # per test, and re-importing a module does not re-register its tools.
    import re
    from pathlib import Path

    import openjarvis

    pattern = re.compile(r'ToolRegistry\.register\(\s*"([a-z_]+)"\s*\)')
    root = Path(openjarvis.__file__).parent
    return {
        m.group(1)
        for f in root.rglob("*.py")
        for m in pattern.finditer(f.read_text(encoding="utf-8"))
    }


def test_every_department_has_a_template() -> None:
    ids = {t["id"].removeprefix(COMPANY_TEMPLATE_PREFIX) for t in _company_templates()}
    assert ids == EXPECTED_DEPARTMENTS


@pytest.mark.parametrize("tpl", _company_templates(), ids=lambda t: t["id"])
def test_template_is_well_formed(tpl: dict) -> None:
    for key in ("id", "name", "description", "icon", "agent_type", "tools"):
        assert tpl.get(key), key
    assert tpl["schedule_type"] in {"cron", "interval", "manual"}
    # create_from_template calls str.format(instruction=...): any other
    # brace would raise KeyError when a user instantiates the template.
    prompt = tpl["system_prompt_template"].format(instruction="Acme Ltd")
    assert "Acme Ltd" in prompt
    assert "queue_action" in prompt  # every agent is told to ask before acting


@pytest.mark.parametrize("tpl", _company_templates(), ids=lambda t: t["id"])
def test_template_tools_exist(tpl: dict) -> None:
    missing = set(tpl["tools"]) - _registered_tool_names()
    assert not missing, f"{tpl['id']} references unknown tools: {missing}"


@pytest.mark.parametrize("tpl", _company_templates(), ids=lambda t: t["id"])
def test_template_schedule_parses(tpl: dict) -> None:
    if tpl["schedule_type"] == "cron":
        from openjarvis.agents.scheduler import _next_cron_fire

        assert _next_cron_fire(tpl["schedule_value"], 0.0) > 0
    elif tpl["schedule_type"] == "interval":
        assert float(tpl["schedule_value"]) > 0


def test_chief_of_staff_runs_after_daily_department_reports() -> None:
    from croniter import croniter

    tpls = {t["id"]: t for t in _company_templates()}
    cos = croniter(tpls["company_chief_of_staff"]["schedule_value"])
    for dept in ("sales", "operations", "competitive_intel"):
        dept_cron = croniter(tpls[COMPANY_TEMPLATE_PREFIX + dept]["schedule_value"])
        # Compare times of day: hour then minute.
        dept_hm = (int(dept_cron.expanded[1][0]), int(dept_cron.expanded[0][0]))
        cos_hm = (int(cos.expanded[1][0]), int(cos.expanded[0][0]))
        assert dept_hm < cos_hm, dept


@pytest.fixture()
def manager(tmp_path):
    mgr = AgentManager(db_path=str(tmp_path / "agents.db"))
    with patch("openjarvis.cli.agent_cmd._get_manager", return_value=mgr):
        yield mgr


def test_company_command_creates_every_department(manager) -> None:
    result = CliRunner().invoke(
        cli,
        ["agents", "company", "-i", "Acme Ltd sells bikes", "--timezone", "UTC"],
    )
    assert result.exit_code == 0, result.output
    agents = manager.list_agents()
    assert len(agents) == len(EXPECTED_DEPARTMENTS)
    for a in agents:
        cfg = a["config"]
        assert cfg["instruction"] == "Acme Ltd sells bikes"
        assert "Acme Ltd sells bikes" in cfg["system_prompt"]
        assert cfg["timezone"] == "UTC"
        assert cfg["schedule_type"] in {"cron", "interval"}


def test_company_command_is_idempotent(manager) -> None:
    runner = CliRunner()
    runner.invoke(cli, ["agents", "company", "-i", "Acme", "--only", "finance"])
    result = runner.invoke(
        cli, ["agents", "company", "-i", "Acme", "--only", "finance", "--only", "sales"]
    )
    assert result.exit_code == 0, result.output
    names = sorted(a["name"] for a in manager.list_agents())
    assert names == ["Finance Controller", "Sales Pipeline Manager"]


def test_company_command_manual_and_unknown(manager) -> None:
    runner = CliRunner()
    result = runner.invoke(
        cli, ["agents", "company", "-i", "Acme", "--only", "legal", "--manual"]
    )
    assert result.exit_code == 0, result.output
    (agent,) = manager.list_agents()
    assert agent["config"]["schedule_type"] == "manual"

    bad = runner.invoke(cli, ["agents", "company", "-i", "Acme", "--only", "nope"])
    assert bad.exit_code == 1
    assert len(manager.list_agents()) == 1


def test_company_command_requires_description(manager) -> None:
    result = CliRunner().invoke(cli, ["agents", "company", "-i", "   "])
    assert result.exit_code == 1
    assert manager.list_agents() == []
