"""HTTP API routes for persistent workflows and Human Approval Gates."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status

from agentforge_api.modules.workflows.repository import SqlAlchemyWorkflowRepository
from agentforge_api.modules.workflows.schemas import (
    ApprovalDecisionRequest,
    ApprovalDecisionResponse,
    ApprovalListResponse,
    ApprovalStatus,
    WorkflowCreateRequest,
    WorkflowDeleteResponse,
    WorkflowListResponse,
    WorkflowResponse,
    WorkflowRunCreateRequest,
    WorkflowRunDetailResponse,
    WorkflowRunListResponse,
)
from agentforge_api.modules.workflows.service import WorkflowService

workflows_router = APIRouter(tags=["workflows"])


def get_workflow_service() -> WorkflowService:
    return WorkflowService(SqlAlchemyWorkflowRepository())


WorkflowServiceDep = Annotated[WorkflowService, Depends(get_workflow_service)]


@workflows_router.get("/workflows", response_model=WorkflowListResponse)
def list_workflows(service: WorkflowServiceDep) -> WorkflowListResponse:
    return service.list_workflows()


@workflows_router.post(
    "/workflows",
    response_model=WorkflowResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_workflow(
    payload: WorkflowCreateRequest,
    service: WorkflowServiceDep,
) -> WorkflowResponse:
    return service.create_workflow(payload)


@workflows_router.get("/workflows/{slug}", response_model=WorkflowResponse)
def get_workflow(slug: str, service: WorkflowServiceDep) -> WorkflowResponse:
    return service.get_workflow(slug)


@workflows_router.delete("/workflows/{slug}", response_model=WorkflowDeleteResponse)
def delete_workflow(slug: str, service: WorkflowServiceDep) -> WorkflowDeleteResponse:
    return service.delete_workflow(slug)


@workflows_router.get("/workflows/{slug}/runs", response_model=WorkflowRunListResponse)
def list_workflow_runs(
    slug: str,
    service: WorkflowServiceDep,
    limit: Annotated[int, Query(ge=1, le=50)] = 10,
) -> WorkflowRunListResponse:
    return service.list_runs(slug, limit=limit)


@workflows_router.post(
    "/workflows/{slug}/runs",
    response_model=WorkflowRunDetailResponse,
    status_code=status.HTTP_201_CREATED,
)
def start_workflow_run(
    slug: str,
    payload: WorkflowRunCreateRequest,
    response: Response,
    service: WorkflowServiceDep,
) -> WorkflowRunDetailResponse:
    detail = service.start_run(slug, payload)
    if detail.run.idempotent_replay:
        response.status_code = status.HTTP_200_OK
    return detail


@workflows_router.get("/workflow-runs/{run_id}", response_model=WorkflowRunDetailResponse)
def get_workflow_run(run_id: str, service: WorkflowServiceDep) -> WorkflowRunDetailResponse:
    return service.get_run_detail(run_id)


@workflows_router.post("/workflow-runs/{run_id}/cancel", response_model=WorkflowRunDetailResponse)
def cancel_workflow_run(run_id: str, service: WorkflowServiceDep) -> WorkflowRunDetailResponse:
    return service.cancel_run(run_id)


@workflows_router.get("/approvals", response_model=ApprovalListResponse)
def list_approvals(
    service: WorkflowServiceDep,
    approval_status: Annotated[ApprovalStatus | None, Query(alias="status")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
) -> ApprovalListResponse:
    return service.list_approvals(status=approval_status, limit=limit)


@workflows_router.post("/approvals/{approval_id}/decide", response_model=ApprovalDecisionResponse)
def decide_approval(
    approval_id: str,
    payload: ApprovalDecisionRequest,
    service: WorkflowServiceDep,
) -> ApprovalDecisionResponse:
    return service.decide_approval(approval_id, payload)
