"""Persistence repository for workflows, durable runs, and approvals."""

import logging
from collections.abc import Generator
from contextlib import contextmanager
from datetime import UTC, datetime
from typing import Any, Protocol

from sqlalchemy import desc, or_, select
from sqlalchemy.exc import DBAPIError, IntegrityError, OperationalError, SQLAlchemyError
from sqlalchemy.orm import Session

from agentforge_api.core.database import get_db_session
from agentforge_api.core.errors import AppError
from agentforge_api.modules.audit.models import AuditLogRecord, build_audit_log
from agentforge_api.modules.workflows.models import (
    ApprovalRecord,
    WorkflowRecord,
    WorkflowRunRecord,
)

logger = logging.getLogger("agentforge_api.workflows.repository")


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _extract_mysql_errno(exc: DBAPIError) -> int | None:
    orig = exc.orig
    if orig is None or not orig.args:
        return None
    first_arg = orig.args[0]
    return first_arg if isinstance(first_arg, int) else None


def _classify_constraint_error(
    exc: IntegrityError | OperationalError,
    *,
    conflict_code: str,
    conflict_message: str,
) -> AppError | None:
    errno = _extract_mysql_errno(exc)
    message_lower = str(exc.orig or exc).lower()
    if errno == 3819 or "check constraint" in message_lower:
        return AppError(
            code="constraint_violation",
            message="Database constraint rejected the requested workflow state.",
            status_code=400,
        )
    if isinstance(exc, IntegrityError):
        return AppError(code=conflict_code, message=conflict_message, status_code=409)
    return None


@contextmanager
def _session_scope() -> Generator[Session]:
    gen = get_db_session()
    session = next(gen)
    try:
        yield session
    finally:
        gen.close()


class WorkflowRepository(Protocol):
    def list_workflows(self) -> list[WorkflowRecord]: ...

    def get_workflow_by_slug(self, slug: str) -> WorkflowRecord | None: ...

    def get_workflow_by_id(self, workflow_id: str) -> WorkflowRecord | None: ...

    def create_workflow(self, record: WorkflowRecord) -> WorkflowRecord: ...

    def delete_workflow(self, slug: str) -> bool: ...

    def get_run_by_idempotency_key(self, idempotency_key: str) -> WorkflowRunRecord | None: ...

    def get_run_by_id(self, run_id: str) -> WorkflowRunRecord | None: ...

    def list_runs_for_workflow(
        self,
        workflow_id: str,
        limit: int = 10,
    ) -> list[WorkflowRunRecord]: ...

    def create_paused_run(
        self,
        *,
        run: WorkflowRunRecord,
        approval: ApprovalRecord,
        audit_entry: AuditLogRecord,
    ) -> tuple[WorkflowRunRecord, ApprovalRecord]: ...

    def list_approvals(
        self,
        *,
        status: str | None = None,
        workflow_run_id: str | None = None,
        limit: int = 25,
    ) -> list[ApprovalRecord]: ...

    def decide_approval(
        self,
        *,
        approval_id: str,
        decision: str,
        decided_by: str,
        sanitized_note: str | None,
        correlation_id: str,
    ) -> tuple[ApprovalRecord, WorkflowRunRecord, str]: ...

    def cancel_run(
        self,
        *,
        run_id: str,
        correlation_id: str,
    ) -> tuple[WorkflowRunRecord, list[ApprovalRecord], str]: ...

    def list_audit_events(
        self,
        *,
        correlation_ids: list[str],
        resource_ids: list[str],
        limit: int = 20,
    ) -> list[AuditLogRecord]: ...


class SqlAlchemyWorkflowRepository:
    """MySQL 8.4 implementation of WorkflowRepository."""

    def list_workflows(self) -> list[WorkflowRecord]:
        try:
            with _session_scope() as session:
                stmt = select(WorkflowRecord).order_by(desc(WorkflowRecord.created_at))
                return list(session.scalars(stmt).all())
        except SQLAlchemyError as exc:
            logger.exception("Failed to list workflows")
            raise AppError(
                code="database_unavailable",
                message="Workflow database is currently unavailable.",
                status_code=503,
            ) from exc

    def get_workflow_by_slug(self, slug: str) -> WorkflowRecord | None:
        try:
            with _session_scope() as session:
                stmt = select(WorkflowRecord).where(WorkflowRecord.slug == slug)
                return session.scalars(stmt).first()
        except SQLAlchemyError as exc:
            logger.exception("Failed to fetch workflow by slug")
            raise AppError(
                code="database_unavailable",
                message="Workflow database is currently unavailable.",
                status_code=503,
            ) from exc

    def get_workflow_by_id(self, workflow_id: str) -> WorkflowRecord | None:
        try:
            with _session_scope() as session:
                return session.get(WorkflowRecord, workflow_id)
        except SQLAlchemyError as exc:
            logger.exception("Failed to fetch workflow by ID")
            raise AppError(
                code="database_unavailable",
                message="Workflow database is currently unavailable.",
                status_code=503,
            ) from exc

    def create_workflow(self, record: WorkflowRecord) -> WorkflowRecord:
        try:
            with _session_scope() as session:
                session.add(record)
                session.commit()
                session.refresh(record)
                return record
        except (IntegrityError, OperationalError) as exc:
            classified = _classify_constraint_error(
                exc,
                conflict_code="workflow_slug_conflict",
                conflict_message=f"Workflow slug '{record.slug}' already exists.",
            )
            if classified is not None:
                raise classified from exc
            logger.exception("Failed to create workflow")
            raise AppError(
                code="database_unavailable",
                message="Workflow database is currently unavailable.",
                status_code=503,
            ) from exc
        except SQLAlchemyError as exc:
            logger.exception("Failed to create workflow")
            raise AppError(
                code="database_unavailable",
                message="Workflow database is currently unavailable.",
                status_code=503,
            ) from exc

    def delete_workflow(self, slug: str) -> bool:
        try:
            with _session_scope() as session:
                stmt = select(WorkflowRecord).where(WorkflowRecord.slug == slug)
                record = session.scalars(stmt).first()
                if record is None:
                    return False
                session.delete(record)
                session.commit()
                return True
        except SQLAlchemyError as exc:
            logger.exception("Failed to delete workflow")
            raise AppError(
                code="database_unavailable",
                message="Workflow database is currently unavailable.",
                status_code=503,
            ) from exc

    def get_run_by_idempotency_key(self, idempotency_key: str) -> WorkflowRunRecord | None:
        try:
            with _session_scope() as session:
                stmt = select(WorkflowRunRecord).where(
                    WorkflowRunRecord.idempotency_key == idempotency_key
                )
                return session.scalars(stmt).first()
        except SQLAlchemyError as exc:
            logger.exception("Failed to fetch workflow run by idempotency key")
            raise AppError(
                code="database_unavailable",
                message="Workflow database is currently unavailable.",
                status_code=503,
            ) from exc

    def get_run_by_id(self, run_id: str) -> WorkflowRunRecord | None:
        try:
            with _session_scope() as session:
                return session.get(WorkflowRunRecord, run_id)
        except SQLAlchemyError as exc:
            logger.exception("Failed to fetch workflow run by ID")
            raise AppError(
                code="database_unavailable",
                message="Workflow database is currently unavailable.",
                status_code=503,
            ) from exc

    def list_runs_for_workflow(
        self,
        workflow_id: str,
        limit: int = 10,
    ) -> list[WorkflowRunRecord]:
        try:
            with _session_scope() as session:
                stmt = (
                    select(WorkflowRunRecord)
                    .where(WorkflowRunRecord.workflow_id == workflow_id)
                    .order_by(desc(WorkflowRunRecord.started_at))
                    .limit(limit)
                )
                return list(session.scalars(stmt).all())
        except SQLAlchemyError as exc:
            logger.exception("Failed to list workflow runs")
            raise AppError(
                code="database_unavailable",
                message="Workflow database is currently unavailable.",
                status_code=503,
            ) from exc

    def create_paused_run(
        self,
        *,
        run: WorkflowRunRecord,
        approval: ApprovalRecord,
        audit_entry: AuditLogRecord,
    ) -> tuple[WorkflowRunRecord, ApprovalRecord]:
        try:
            with _session_scope() as session:
                session.add(run)
                session.flush()
                approval.workflow_run_id = run.id
                session.add(approval)
                audit_entry.resource_id = run.id
                session.add(audit_entry)
                session.commit()
                session.refresh(run)
                session.refresh(approval)
                return run, approval
        except (IntegrityError, OperationalError) as exc:
            classified = _classify_constraint_error(
                exc,
                conflict_code="idempotency_key_conflict",
                conflict_message=f"Idempotency key '{run.idempotency_key}' already exists.",
            )
            if classified is not None:
                raise classified from exc
            logger.exception("Failed to create paused workflow run")
            raise AppError(
                code="database_unavailable",
                message="Workflow database is currently unavailable.",
                status_code=503,
            ) from exc
        except SQLAlchemyError as exc:
            logger.exception("Failed to create paused workflow run")
            raise AppError(
                code="database_unavailable",
                message="Workflow database is currently unavailable.",
                status_code=503,
            ) from exc

    def list_approvals(
        self,
        *,
        status: str | None = None,
        workflow_run_id: str | None = None,
        limit: int = 25,
    ) -> list[ApprovalRecord]:
        try:
            with _session_scope() as session:
                stmt = select(ApprovalRecord)
                if status is not None:
                    stmt = stmt.where(ApprovalRecord.status == status)
                if workflow_run_id is not None:
                    stmt = stmt.where(ApprovalRecord.workflow_run_id == workflow_run_id)
                stmt = stmt.order_by(desc(ApprovalRecord.created_at)).limit(limit)
                return list(session.scalars(stmt).all())
        except SQLAlchemyError as exc:
            logger.exception("Failed to list approvals")
            raise AppError(
                code="database_unavailable",
                message="Workflow database is currently unavailable.",
                status_code=503,
            ) from exc

    def decide_approval(
        self,
        *,
        approval_id: str,
        decision: str,
        decided_by: str,
        sanitized_note: str | None,
        correlation_id: str,
    ) -> tuple[ApprovalRecord, WorkflowRunRecord, str]:
        try:
            with _session_scope() as session:
                approval = session.scalars(
                    select(ApprovalRecord).where(ApprovalRecord.id == approval_id).with_for_update()
                ).first()
                if approval is None:
                    raise AppError(
                        code="approval_not_found",
                        message=f"Approval '{approval_id}' was not found.",
                        status_code=404,
                    )

                run = session.scalars(
                    select(WorkflowRunRecord)
                    .where(WorkflowRunRecord.id == approval.workflow_run_id)
                    .with_for_update()
                ).first()
                if run is None:
                    raise AppError(
                        code="workflow_run_not_found",
                        message="Associated workflow run was not found.",
                        status_code=404,
                    )

                if approval.status != "pending":
                    raise AppError(
                        code="approval_already_decided",
                        message=f"Approval '{approval_id}' is already '{approval.status}'.",
                        status_code=409,
                    )

                if run.status != "paused":
                    raise AppError(
                        code="workflow_run_not_paused",
                        message=f"Workflow run '{run.id}' is '{run.status}', not 'paused'.",
                        status_code=409,
                    )

                workflow = session.get(WorkflowRecord, run.workflow_id)
                workflow_slug = workflow.slug if workflow is not None else "unknown"

                decided_at = _utc_now()
                approval.status = decision
                approval.decided_by = decided_by
                approval.decision_note = sanitized_note
                approval.decided_at = decided_at

                next_run_status = "succeeded" if decision == "approved" else "cancelled"
                gate_node_status = "completed" if decision == "approved" else "rejected"
                updated_checkpoint: dict[str, Any] = dict(run.checkpoint_json or {})
                node_statuses = dict(updated_checkpoint.get("node_statuses") or {})
                gate_id = str(updated_checkpoint.get("current_step_id") or "approval_gate")
                node_statuses[gate_id] = gate_node_status
                updated_checkpoint["node_statuses"] = node_statuses
                updated_checkpoint["decision"] = decision
                updated_checkpoint["decided_by"] = decided_by
                updated_checkpoint["summary"] = f"Approval gate {decision} by {decided_by}."

                run.status = next_run_status
                run.checkpoint_json = updated_checkpoint
                run.finished_at = decided_at

                audit_entry = build_audit_log(
                    event_type=f"workflow.approval_{decision}",
                    actor_type="human",
                    actor_id=decided_by,
                    resource_type="approval",
                    resource_id=approval.id,
                    outcome=decision,
                    correlation_id=correlation_id,
                    details={
                        "workflow_run_id": run.id,
                        "workflow_slug": workflow_slug,
                        "action_type": approval.action_type,
                        "risk_level": approval.risk_level,
                        "has_note": sanitized_note is not None,
                        "note_length": len(sanitized_note) if sanitized_note is not None else 0,
                    },
                )
                session.add(audit_entry)
                session.commit()
                session.refresh(approval)
                session.refresh(run)
                return approval, run, workflow_slug
        except AppError:
            raise
        except (IntegrityError, OperationalError) as exc:
            classified = _classify_constraint_error(
                exc,
                conflict_code="approval_conflict",
                conflict_message="Approval state transition failed due to a DB constraint.",
            )
            if classified is not None:
                raise classified from exc
            logger.exception("Failed to decide approval")
            raise AppError(
                code="database_unavailable",
                message="Workflow database is currently unavailable.",
                status_code=503,
            ) from exc
        except SQLAlchemyError as exc:
            logger.exception("Failed to decide approval")
            raise AppError(
                code="database_unavailable",
                message="Workflow database is currently unavailable.",
                status_code=503,
            ) from exc

    def cancel_run(
        self,
        *,
        run_id: str,
        correlation_id: str,
    ) -> tuple[WorkflowRunRecord, list[ApprovalRecord], str]:
        try:
            with _session_scope() as session:
                run = session.scalars(
                    select(WorkflowRunRecord)
                    .where(WorkflowRunRecord.id == run_id)
                    .with_for_update()
                ).first()
                if run is None:
                    raise AppError(
                        code="workflow_run_not_found",
                        message=f"Workflow run '{run_id}' was not found.",
                        status_code=404,
                    )
                if run.status in {"succeeded", "failed", "cancelled"}:
                    raise AppError(
                        code="workflow_run_terminal",
                        message=f"Workflow run '{run_id}' is already '{run.status}'.",
                        status_code=409,
                    )

                now = _utc_now()
                approvals = list(
                    session.scalars(
                        select(ApprovalRecord)
                        .where(ApprovalRecord.workflow_run_id == run.id)
                        .with_for_update()
                        .order_by(desc(ApprovalRecord.created_at))
                    ).all()
                )
                expired_count = 0
                for approval in approvals:
                    if approval.status == "pending":
                        approval.status = "expired"
                        approval.decided_at = now
                        expired_count += 1

                updated_checkpoint: dict[str, Any] = dict(run.checkpoint_json or {})
                node_statuses = dict(updated_checkpoint.get("node_statuses") or {})
                gate_id = str(updated_checkpoint.get("current_step_id") or "approval_gate")
                if node_statuses.get(gate_id) == "awaiting_approval":
                    node_statuses[gate_id] = "rejected"
                updated_checkpoint["node_statuses"] = node_statuses
                updated_checkpoint["summary"] = "Workflow run cancelled by owner."

                run.status = "cancelled"
                run.checkpoint_json = updated_checkpoint
                run.finished_at = now

                workflow = session.get(WorkflowRecord, run.workflow_id)
                workflow_slug = workflow.slug if workflow is not None else "unknown"

                audit_entry = build_audit_log(
                    event_type="workflow.run_cancelled",
                    actor_type="human",
                    actor_id="owner",
                    resource_type="workflow_run",
                    resource_id=run.id,
                    outcome="cancelled",
                    correlation_id=correlation_id,
                    details={
                        "workflow_slug": workflow_slug,
                        "expired_approvals": expired_count,
                    },
                )
                session.add(audit_entry)
                session.commit()
                session.refresh(run)
                for approval in approvals:
                    session.refresh(approval)
                return run, approvals, workflow_slug
        except AppError:
            raise
        except SQLAlchemyError as exc:
            logger.exception("Failed to cancel workflow run")
            raise AppError(
                code="database_unavailable",
                message="Workflow database is currently unavailable.",
                status_code=503,
            ) from exc

    def list_audit_events(
        self,
        *,
        correlation_ids: list[str],
        resource_ids: list[str],
        limit: int = 20,
    ) -> list[AuditLogRecord]:
        clauses = []
        if correlation_ids:
            clauses.append(AuditLogRecord.correlation_id.in_(correlation_ids))
        if resource_ids:
            clauses.append(AuditLogRecord.resource_id.in_(resource_ids))
        if not clauses:
            return []
        try:
            with _session_scope() as session:
                stmt = (
                    select(AuditLogRecord)
                    .where(or_(*clauses))
                    .order_by(desc(AuditLogRecord.created_at))
                    .limit(limit)
                )
                return list(session.scalars(stmt).all())
        except SQLAlchemyError as exc:
            logger.exception("Failed to query audit events for workflow run")
            raise AppError(
                code="database_unavailable",
                message="Workflow audit log is currently unavailable.",
                status_code=503,
            ) from exc
