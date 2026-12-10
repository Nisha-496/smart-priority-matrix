from datetime import date, timedelta

import pytest

from app.ai.advisor import build_payload, parse_advice
from app.logic import dependencies, risk, scoring

TODAY = date(2026, 1, 10)


def test_blueprint_example_scores_90():
    total, parts = scoring.score_task(5, 5, "High", TODAY + timedelta(days=2), TODAY, waiting=1)
    assert total == 90
    assert parts["deadline"] == 11.25 and parts["blocking"] == 4


def test_score_limits():
    assert scoring.score_task(1, 1, "Low", None, TODAY)[0] == 0
    assert scoring.score_task(5, 5, "High", TODAY, TODAY, waiting=9)[0] == 100


@pytest.mark.parametrize("days,factor", [(-5, 5), (0, 5), (1, 5), (2, 4), (3, 4), (4, 3),
                                         (7, 3), (8, 2), (14, 2), (15, 1)])
def test_deadline_boundaries(days, factor):
    assert scoring.deadline_factor(TODAY + timedelta(days=days), TODAY) == factor


@pytest.mark.parametrize("importance,urgency,quadrant", [
    (5, 5, "do_first"), (4, 3, "schedule"), (3, 4, "delegate"), (3, 3, "defer")])
def test_quadrants(importance, urgency, quadrant):
    assert scoring.quadrant_for(importance, urgency) == quadrant


def test_priority_labels():
    assert [scoring.priority_label(s) for s in (70, 69, 40, 39)] == ["High", "Medium", "Medium", "Low"]


def test_risk_levels():
    assert [risk.level(v) for v in (4, 5, 9, 10, 14, 15)] == \
        ["Low", "Medium", "Medium", "High", "High", "Critical"]


def test_cycle_detection():
    edges = [(1, 2), (2, 3)]
    assert dependencies.creates_cycle(edges, 3, 1)
    assert dependencies.creates_cycle(edges, 1, 1)
    assert not dependencies.creates_cycle(edges, 1, 3)
    assert dependencies.downstream(1, edges) == [2, 3]


@pytest.mark.parametrize("text", [
    "not json",
    '{"summary": "x", "items": [{"task_id": 99, "suggested_priority": "High", "reason": "r"}]}',
    '{"summary": "x", "items": [{"task_id": 1, "suggested_priority": "Urgent", "reason": "r"}]}',
])
def test_bad_ai_output_is_rejected(text):
    with pytest.raises(ValueError):
        parse_advice(text, {1})


def test_payload_names_blockers_and_states_facts():
    base = {"description": "", "priority": "High", "quadrant": "do_first", "due_date": None,
            "days_left": None, "overdue": False, "effort_hours": 1}
    tasks = [
        base | {"id": 1, "title": "Design", "score": 80, "waiting_ids": [2], "blocked_by": [],
                "blocking_count": 1, "blocked": False},
        base | {"id": 2, "title": "Build", "score": 90, "waiting_ids": [], "blocked_by": [1],
                "blocking_count": 0, "blocked": True},
    ]
    payload = build_payload("", tasks, [])
    assert payload["facts"]["task_blocking_the_most"] == {"title": "Design", "tasks_waiting": 1}
    assert payload["facts"]["highest_scoring_ready_task"] == "Design"
    assert payload["tasks"][1]["must_wait_for"] == ["Design"]
