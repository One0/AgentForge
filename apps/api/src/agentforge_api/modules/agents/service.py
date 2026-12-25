"""Agent Studio service coordinating policies, persistence, dry-run, and audit."""

import logging
from collections.abc import Callable, Mapping
from typing import Any

from agentforge_api.core.config import Settings
from agentforge_api.core.errors import AppError
from agentforge_api.core.logging import correlation_id_var
from agentforge_api.core.redaction import redact_mapping
from agentforge_api.modules.agents.models import AgentRecord, AgentRunRecord
from agentforge_api.modules.agents.permissions import (
    ALLOWED_PERMISSION_SCOPES,
    BLOCKED_PERMISSION_SCOPES,
    validate_permissions,
)
from agentforge_api.modules.agents.repository import AgentRepository, SqlAlchemyAgentRepository
from agentforge_api.modules.agents.schemas import (
    AgentCreateRequest,
    AgentDeleteResponse,
    AgentDryRunRequest,
    AgentDryRunResponse,
    AgentListResponse,
    AgentResponse,
    AgentRunListResponse,
    AgentRunResponse,
    AgentUpdateRequest,
)
from agentforge_api.modules.audit.models import AuditLogRecord, build_audit_log
from agentforge_api.modules.providers.schemas import GenerateRequest
from agentforge_api.modules.providers.service import ModelGatewayService, persist_audit_log

logger = logging.getLogger("agentforge_api.agents")

AuditWriter = Callable[[AuditLogRecord], bool]


def _to_agent_response(record: AgentRecord) -> AgentResponse:
    return AgentResponse(
        id=record.id,
        slug=record.slug,
        name=record.name,
        role=record.role,
        provider_slug=record.provider_slug,
        model_name=record.model_name,
        system_prompt=record.system_prompt,
        max_tokens=record.max_tokens,
        max_steps=record.max_steps,
        timeout_seconds=record.timeout_seconds,
        permissions=list(record.permissions_json),
        version=record.version,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


def _to_run_response(record: AgentRunRecord) -> AgentRunResponse:
    return AgentRunResponse(
        id=record.id,
        agent_id=record.agent_id,
        provider_slug=record.provider_slug,
        status=record.status,
        is_demo=record.is_demo,
        prompt_tokens=record.prompt_tokens,
        completion_tokens=record.completion_tokens,
        latency_ms=record.latency_ms,
        correlation_id=record.correlation_id,
        result_summary_json=record.result_summary_json,
        created_at=record.created_at,
    )


class AgentService:
    """Orchestrates Agent Studio CRUD, least-privilege scopes, and bounded dry-runs."""

    def __init__(
        self,
        settings: Settings,
        *,
        repository: AgentRepository | None = None,
        gateway: ModelGatewayService | None = None,
        audit_writer: AuditWriter | None = None,
    ) -> None:
        self._settings = settings
        self._repository: AgentRepository = repository or SqlAlchemyAgentRepository(settings)
        self._gateway: ModelGatewayService = gateway or ModelGatewayService(settings)
        self._audit_writer: AuditWriter = audit_writer or (
            lambda record: persist_audit_log(self._settings, record)
        )

    def _resolve_provider_default_model(self, provider_slug: str) -> tuple[str, str]:
        normalized = provider_slug.strip().lower()
        providers = {p.slug: p for p in self._gateway.list_providers().providers}
        provider = providers.get(normalized)
        if provider is None:
            raise AppError(
                code="provider_not_found",
                status_code=404,
                message=f"Unknown provider '{provider_slug}'.",
            )
        return normalized, provider.default_model

    def _record_audit(
        self,
        *,
        event_type: str,
        resource_id: str,
        outcome: str,
        details: Mapping[str, Any],
    ) -> bool:
        record = build_audit_log(
            event_type=event_type,
            actor_type="user",
            actor_id="local-owner",
            resource_type="agent",
            resource_id=resource_id,
            outcome=outcome,
            correlation_id=correlation_id_var.get(),
            details=details,
        )
        logger.info(
            "Agent Studio audit event",
            extra={
                "extra_fields": {
                    "event_type": event_type,
                    "agent_slug": resource_id,
                    "outcome": outcome,
                    **(record.details_json or {}),
                }
            },
        )
        return self._audit_writer(record)

    def _require_agent(self, slug: str) -> AgentRecord:
        normalized = slug.strip().lower()
        agent = self._repository.get_by_slug(normalized)
        if agent is None:
            raise AppError(
                code="agent_not_found",
                status_code=404,
                message=f"Agent '{slug}' was not found.",
            )
        return agent

    def list_agents(self) -> AgentListResponse:
        records = self._repository.list_agents()
        return AgentListResponse(
            agents=[_to_agent_response(record) for record in records],
            allowed_permissions=sorted(ALLOWED_PERMISSION_SCOPES),
            blocked_permissions=sorted(BLOCKED_PERMISSION_SCOPES),
            correlation_id=correlation_id_var.get(),
        )

    def get_agent(self, slug: str) -> AgentResponse:
        return _to_agent_response(self._require_agent(slug))

    def create_agent(self, payload: AgentCreateRequest) -> AgentResponse:
        provider_slug, default_model = self._resolve_provider_default_model(payload.provider_slug)
        permissions = validate_permissions(payload.permissions)
        model_name = (payload.model_name or default_model).strip()
        record = AgentRecord(
            slug=payload.slug.strip().lower(),
            name=payload.name.strip(),
            role=payload.role.strip(),
            provider_slug=provider_slug,
            provider_id=None,
            model_name=model_name,
            system_prompt=payload.system_prompt.strip(),
            max_tokens=payload.max_tokens,
            max_steps=payload.max_steps,
            timeout_seconds=payload.timeout_seconds,
            permissions_json=permissions,
            version=1,
        )
        saved = self._repository.create(record)
        self._record_audit(
            event_type="agent.created",
            resource_id=saved.slug,
            outcome="ok",
            details={
                "provider_slug": saved.provider_slug,
                "model_name": saved.model_name,
                "max_tokens": saved.max_tokens,
                "max_steps": saved.max_steps,
                "timeout_seconds": saved.timeout_seconds,
                "permission_count": len(saved.permissions_json),
                "version": saved.version,
            },
        )
        return _to_agent_response(saved)

    def update_agent(self, slug: str, payload: AgentUpdateRequest) -> AgentResponse:
        existing = self._require_agent(slug)
        if payload.name is not None:
            existing.name = payload.name.strip()
        if payload.role is not None:
            existing.role = payload.role.strip()
        if payload.provider_slug is not None:
            provider_slug, default_model = self._resolve_provider_default_model(
                payload.provider_slug
            )
            existing.provider_slug = provider_slug
            if payload.model_name is None:
                existing.model_name = default_model
        if payload.model_name is not None:
            existing.model_name = payload.model_name.strip()
        if payload.system_prompt is not None:
            existing.system_prompt = payload.system_prompt.strip()
        if payload.max_tokens is not None:
            existing.max_tokens = payload.max_tokens
        if payload.max_steps is not None:
            existing.max_steps = payload.max_steps
        if payload.timeout_seconds is not None:
            existing.timeout_seconds = payload.timeout_seconds
        if payload.permissions is not None:
            existing.permissions_json = validate_permissions(payload.permissions)

        existing.version += 1
        updated = self._repository.update(existing)
        self._record_audit(
            event_type="agent.updated",
            resource_id=updated.slug,
            outcome="ok",
            details={
                "provider_slug": updated.provider_slug,
                "model_name": updated.model_name,
                "max_tokens": updated.max_tokens,
                "max_steps": updated.max_steps,
                "timeout_seconds": updated.timeout_seconds,
                "permission_count": len(updated.permissions_json),
                "version": updated.version,
            },
        )
        return _to_agent_response(updated)

    def delete_agent(self, slug: str) -> AgentDeleteResponse:
        normalized = slug.strip().lower()
        deleted = self._repository.delete(normalized)
        if not deleted:
            raise AppError(
                code="agent_not_found",
                status_code=404,
                message=f"Agent '{slug}' was not found.",
            )
        audit_persisted = self._record_audit(
            event_type="agent.deleted",
            resource_id=normalized,
            outcome="ok",
            details={"deleted": True},
        )
        return AgentDeleteResponse(
            slug=normalized,
            deleted=True,
            audit_persisted=audit_persisted,
            correlation_id=correlation_id_var.get(),
        )

    def list_runs(self, slug: str, *, limit: int = 20) -> AgentRunListResponse:
        agent = self._require_agent(slug)
        runs = self._repository.list_runs(agent.id, limit)
        return AgentRunListResponse(
            agent_slug=agent.slug,
            runs=[_to_run_response(run) for run in runs],
            correlation_id=correlation_id_var.get(),
        )

    async def dry_run(self, slug: str, payload: AgentDryRunRequest) -> AgentDryRunResponse:
        agent = self._require_agent(slug)
        requested_max = payload.max_tokens if payload.max_tokens is not None else agent.max_tokens
        effective_max_tokens = min(requested_max, agent.max_tokens)
        corr_id = correlation_id_var.get()

        gen_request = GenerateRequest(
            provider_slug=agent.provider_slug,
            model=agent.model_name,
            prompt=payload.task_prompt.strip(),
            system_prompt=agent.system_prompt,
            max_tokens=effective_max_tokens,
            temperature=payload.temperature,
            timeout_seconds=float(agent.timeout_seconds),
        )

        try:
            result = await self._gateway.generate(gen_request)
        except AppError as exc:
            status_label = (
                "denied"
                if exc.code
                in {
                    "cloud_egress_denied",
                    "outbound_secret_detected",
                    "cloud_budget_exceeded",
                    "daily_token_limit_exceeded",
                    "request_budget_exceeded",
                }
                else "failed"
            )
            raw_rules = exc.details.get("matched_rules") if exc.details else None
            summary_payload: dict[str, Any] = {"error_code": exc.code}
            audit_details: dict[str, Any] = {
                "provider_slug": agent.provider_slug,
                "error_code": exc.code,
            }
            if isinstance(raw_rules, list) and raw_rules:
                summary_payload["matched_rules"] = list(raw_rules)
                audit_details["matched_rules"] = list(raw_rules)
            failed_run = AgentRunRecord(
                agent_id=agent.id,
                provider_slug=agent.provider_slug,
                provider_id=None,
                status=status_label,
                is_demo=(agent.provider_slug == "demo"),
                prompt_tokens=None,
                completion_tokens=None,
                latency_ms=None,
                correlation_id=corr_id,
                result_summary_json=redact_mapping(summary_payload),
            )
            self._repository.create_run(failed_run)
            self._record_audit(
                event_type="agent.dry_run",
                resource_id=agent.slug,
                outcome=status_label,
                details=audit_details,
            )
            raise

        run_record = AgentRunRecord(
            agent_id=agent.id,
            provider_slug=result.provider_slug,
            provider_id=None,
            status="succeeded",
            is_demo=result.is_demo,
            prompt_tokens=result.usage.prompt_tokens,
            completion_tokens=result.usage.completion_tokens,
            latency_ms=result.latency_ms,
            correlation_id=corr_id,
            result_summary_json=redact_mapping(
                {
                    "model": result.model,
                    "finish_reason": result.finish_reason,
                    "total_tokens": result.usage.total_tokens,
                    "content_chars": len(result.content),
                }
            ),
        )
        run_persisted = self._repository.create_run(run_record)
        audit_persisted = self._record_audit(
            event_type="agent.dry_run",
            resource_id=agent.slug,
            outcome="ok",
            details={
                "provider_slug": result.provider_slug,
                "model": result.model,
                "is_demo": result.is_demo,
                "prompt_tokens": result.usage.prompt_tokens,
                "completion_tokens": result.usage.completion_tokens,
                "total_tokens": result.usage.total_tokens,
                "max_tokens": effective_max_tokens,
                "latency_ms": result.latency_ms,
                "run_persisted": run_persisted,
            },
        )
        return AgentDryRunResponse(
            agent_slug=agent.slug,
            provider_slug=result.provider_slug,
            provider_type=result.provider_type,
            model=result.model,
            status="succeeded",
            is_demo=result.is_demo,
            content=result.content,
            prompt_tokens=result.usage.prompt_tokens,
            completion_tokens=result.usage.completion_tokens,
            total_tokens=result.usage.total_tokens,
            latency_ms=result.latency_ms,
            finish_reason=result.finish_reason,
            effective_max_tokens=effective_max_tokens,
            run_persisted=run_persisted,
            audit_persisted=audit_persisted,
            correlation_id=corr_id,
        )
