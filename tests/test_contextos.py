import asyncio

import pytest

from contextos import ContextOS, __version__
from contextos.cli import main
from contextos.router import DataSourceProfile
from contextos.server import build_server


@pytest.fixture
def ctx(tmp_path):
    return ContextOS(memory_db_path=str(tmp_path / "m.db"))


def test_memory_survives_restart_and_stays_in_its_workspace(tmp_path):
    db = str(tmp_path / "m.db")
    saved = ContextOS(memory_db_path=db).memory().store("Never pause branded", importance=0.9)
    again = ContextOS(memory_db_path=db).memory()
    assert [m.id for m in again.all()] == [saved.id]
    assert ContextOS(memory_db_path=db, workspace="other").memory().all() == []
    assert again.forget(saved.id) is True
    assert again.forget(saved.id) is False
    assert ContextOS(memory_db_path=db).memory().all() == []


def test_memory_search_returns_only_matches_best_first(ctx):
    ctx.memory().store("stripe webhook signing secret rotation")
    best = ctx.memory().store("stripe webhook retries")
    ctx.memory().store("coffee order")
    found = ctx.memory().retrieve("stripe webhook retries")
    assert found[0].id == best.id
    assert len(found) == 2
    assert ctx.memory().retrieve("zebra") == []


@pytest.mark.parametrize(
    "request_text, context, verdict",
    [
        ("delete the production database", "full context", "ESCALATE"),
        ("send the email to all customers", "", "ESCALATE"),
        ("update the campaign budget", "", "HOLD"),
        ("update the campaign budget", "Budget is $50 a day, approved", "PROCEED"),
        ("summarize last month's results", "", "PROCEED"),
    ],
)
def test_sparring_rules(ctx, request_text, context, verdict):
    assert ctx.planning().spar(request_text, context).verdict == verdict


def test_rollback_restores_steps_from_before_the_failure(ctx):
    plan = ctx.planning().create_plan("ship")
    plan.steps.append({"id": "step_2", "depends_on": ["step_1"], "status": "pending"})
    ctx.planning().revise_plan(plan.id, "broke", failed_step="step_1")
    assert plan.steps[1]["status"] == "blocked"
    ctx.planning().rollback_plan(plan.id, "previous")
    assert plan.steps[1]["status"] == "pending"


def test_outcome_needs_a_real_evaluator(ctx):
    plan = ctx.planning().create_plan("ship")
    with pytest.raises(ValueError):
        ctx.planning().evaluate_outcome(plan.id, "out")
    result = ctx.planning().evaluate_outcome(plan.id, "out", ["a"], lambda p, o, c: 0.5)
    assert result["overall"] == 0.5


def test_live_source_is_pulled_live(ctx):
    ctx.router().register_source(
        DataSourceProfile(name="ads", mcp_server="google-ads-mcp", churn_class="live")
    )
    assert ctx.router().route("queries today")[0].strategy == "live_pull"


def test_think_boosts_a_constraint(ctx):
    report = ctx.cognition().think(
        "should I pause branded",
        [],
        memories=[{"id": "m", "content": "never pause branded", "importance": 0.3}],
    )
    assert report.gravity_shifts[0].is_constraint


def test_server_lists_and_runs_tools(ctx):
    server = build_server(ctx)
    names = {t.name for t in asyncio.run(server.list_tools())}
    assert {"memory_store", "cognition_think", "router_route", "plan_spar", "ctx_health"} <= names
    asyncio.run(server.call_tool("memory_store", {"content": "hello there"}))
    assert ctx.memory().retrieve("hello")[0].content == "hello there"


def test_cli(tmp_path, capsys):
    db = ["--db", str(tmp_path / "c.db")]
    assert main([*db, "memory", "store", "hello world"]) == 0
    capsys.readouterr()
    assert main([*db, "memory", "retrieve", "hello"]) == 0
    assert "hello world" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        main(["--version"])
    assert __version__ in capsys.readouterr().out
