"""Dependency rules. An edge (a, b) means: task b cannot start until task a is done."""
from collections import defaultdict


def downstream(task_id: int, edges: list[tuple[int, int]]) -> list[int]:
    """Every task that depends on task_id, directly or indirectly, nearest first."""
    successors = defaultdict(list)
    for before, after in edges:
        successors[before].append(after)

    found, seen, queue = [], {task_id}, [task_id]
    while queue:
        current = queue.pop(0)
        for nxt in successors[current]:
            if nxt not in seen:
                seen.add(nxt)
                found.append(nxt)
                queue.append(nxt)
    return found


def creates_cycle(edges: list[tuple[int, int]], predecessor: int, successor: int) -> bool:
    """Would adding predecessor -> successor make a loop?"""
    return predecessor == successor or predecessor in downstream(successor, edges)
