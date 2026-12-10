"""Priority scoring and quadrant rules."""
from datetime import date

DEFAULT_CONFIG = {
    "weights": {"importance": 35, "urgency": 25, "impact": 15, "deadline": 15, "blocking": 10},
    "important_threshold": 4,
    "urgent_threshold": 4,
}

IMPACT_VALUES = {"Low": 1, "Medium": 3, "High": 5}
QUADRANTS = ("do_first", "schedule", "delegate", "defer")
PRIORITIES = ("High", "Medium", "Low")


def deadline_factor(due: date | None, today: date) -> int:
    if due is None:
        return 1
    days = (due - today).days
    if days <= 1:  # includes overdue
        return 5
    if days <= 3:
        return 4
    if days <= 7:
        return 3
    if days <= 14:
        return 2
    return 1


def blocking_factor(waiting: int) -> int:
    """`waiting` = open tasks that depend on this one, directly or indirectly."""
    if waiting <= 0:
        return 0
    return {1: 2, 2: 3}.get(waiting, 5)


def score_task(importance, urgency, impact, due, today, waiting=0, config=None):
    """Return the total score (0-100) and the points each factor contributed."""
    weights = (config or DEFAULT_CONFIG)["weights"]
    shares = {
        "importance": (importance - 1) / 4,
        "urgency": (urgency - 1) / 4,
        "impact": (IMPACT_VALUES[impact] - 1) / 4,
        "deadline": (deadline_factor(due, today) - 1) / 4,
        "blocking": blocking_factor(waiting) / 5,
    }
    breakdown = {name: round(weights[name] * share, 2) for name, share in shares.items()}
    total = int(sum(breakdown.values()) + 0.5)  # round half up
    return total, breakdown


def quadrant_for(importance, urgency, config=None) -> str:
    config = config or DEFAULT_CONFIG
    important = importance >= config["important_threshold"]
    urgent = urgency >= config["urgent_threshold"]
    if important:
        return "do_first" if urgent else "schedule"
    return "delegate" if urgent else "defer"


def priority_label(score: int) -> str:
    if score >= 70:
        return "High"
    if score >= 40:
        return "Medium"
    return "Low"
