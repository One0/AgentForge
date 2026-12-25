"""Policy allowlists and DAG validation for workflows and approval gates."""

from collections import deque

from agentforge_api.core.errors import AppError

ALLOWED_ACTION_TYPES: frozenset[str] = frozenset(
    {
        "docs:draft_review",
        "patch:draft_review",
        "proposal:review",
        "provider:probe_plan",
    }
)

BLOCKED_ACTION_TYPES: frozenset[str] = frozenset(
    {
        "cloud:egress_override",
        "fs:delete",
        "git:merge",
        "git:push",
        "shell:exec",
    }
)


def validate_action_type(action_type: str) -> str:
    """Enforce least-privilege allowlist for workflow approval actions."""
    normalized = action_type.strip()
    if normalized in BLOCKED_ACTION_TYPES or normalized not in ALLOWED_ACTION_TYPES:
        raise AppError(
            code="action_denied_by_policy",
            message=f"Workflow action '{normalized}' is blocked or not allowlisted.",
            status_code=400,
            details={
                "blocked_action": normalized,
                "allowed_actions": sorted(ALLOWED_ACTION_TYPES),
            },
        )
    return normalized


def validate_dag(
    *,
    node_ids: list[str],
    node_types: dict[str, str],
    node_actions: dict[str, str | None],
    edges: list[tuple[str, str]],
) -> tuple[list[str], str]:
    """Validate workflow DAG integrity and return (topological_order, gate_node_id)."""
    if len(node_ids) != len(set(node_ids)):
        raise AppError(
            code="invalid_workflow_graph",
            message="Workflow graph contains duplicate node IDs.",
            status_code=400,
        )

    known_ids = set(node_ids)
    for node_id, action in node_actions.items():
        if action is not None:
            validate_action_type(action)
        elif node_types[node_id] == "approval_gate":
            raise AppError(
                code="invalid_workflow_graph",
                message=f"Approval gate node '{node_id}' must declare an action_type.",
                status_code=400,
            )

    gate_ids = [nid for nid in node_ids if node_types[nid] == "approval_gate"]
    if len(gate_ids) != 1:
        raise AppError(
            code="invalid_workflow_graph",
            message="Workflow graph must define exactly one approval_gate node.",
            status_code=400,
        )
    gate_node_id = gate_ids[0]

    adjacency: dict[str, list[str]] = {nid: [] for nid in node_ids}
    in_degree: dict[str, int] = dict.fromkeys(node_ids, 0)
    for source, target in edges:
        if source not in known_ids or target not in known_ids:
            raise AppError(
                code="invalid_workflow_graph",
                message=f"Edge '{source} -> {target}' references an unknown node.",
                status_code=400,
            )
        if source == target:
            raise AppError(
                code="workflow_graph_cycle",
                message=f"Self-loop detected on node '{source}'.",
                status_code=400,
            )
        adjacency[source].append(target)
        in_degree[target] += 1

    if adjacency[gate_node_id]:
        raise AppError(
            code="invalid_workflow_graph",
            message="approval_gate node must be a terminal node with no outgoing edges.",
            status_code=400,
        )

    queue: deque[str] = deque(nid for nid in node_ids if in_degree[nid] == 0)
    topo_order: list[str] = []
    while queue:
        current = queue.popleft()
        topo_order.append(current)
        for nxt in adjacency[current]:
            in_degree[nxt] -= 1
            if in_degree[nxt] == 0:
                queue.append(nxt)

    if len(topo_order) != len(node_ids):
        raise AppError(
            code="workflow_graph_cycle",
            message="Workflow graph must be acyclic (DAG).",
            status_code=400,
        )

    return topo_order, gate_node_id
