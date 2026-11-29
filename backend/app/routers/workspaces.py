"""Multi-tenant workspace, team invitation, RBAC role & brand permission endpoints."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from app.models.entities import AuditLog, WorkspaceInvitation
from app.schemas.api import (
    WorkspaceCreateIn,
    WorkspaceInviteAcceptIn,
    WorkspaceInviteIn,
    WorkspaceMemberUpdateIn,
)

router = APIRouter(prefix="/api/v1/workspaces", tags=["workspaces-team"])


@router.get("")
async def list_workspaces(request: Request):
    ctx = request.app.state.auth.require_session(request, write=False)
    return {
        "active_workspace_id": ctx.workspace_id,
        "workspaces": request.app.state.workspaces.list_user_workspaces(ctx.user_id),
    }


@router.post("", status_code=201)
async def create_workspace(request: Request, payload: WorkspaceCreateIn):
    ctx = request.app.state.auth.require_session(request, write=True, min_role="EDITOR")
    return request.app.state.workspaces.create_workspace(
        user_id=ctx.user_id,
        active_workspace_id=ctx.workspace_id,
        name=payload.name,
        kind=payload.kind,
        client_name=payload.client_name,
    )


@router.post("/{workspace_id}/switch")
async def switch_workspace(request: Request, workspace_id: str):
    ctx = request.app.state.auth.require_session(request, write=True)
    return request.app.state.workspaces.switch_workspace(
        user_id=ctx.user_id,
        session_id=ctx.session_id,
        target_workspace_id=workspace_id,
    )


@router.delete("/{workspace_id}")
async def delete_workspace(request: Request, workspace_id: str):
    ctx = request.app.state.auth.require_session(request, write=True, capability="delete_workspace")
    if ctx.workspace_id != workspace_id:
        raise HTTPException(403, "Switch into target workspace as OWNER before deleting it")
    return request.app.state.workspaces.delete_workspace(
        workspace_id=workspace_id,
        actor_user_id=ctx.user_id,
        actor_role=ctx.workspace_role,
    )


@router.get("/members")
async def list_members(request: Request):
    ctx = request.app.state.auth.require_session(request, write=False)
    if not ctx.workspace_id:
        raise HTTPException(400, "No active workspace")
    return request.app.state.workspaces.list_members_and_invitations(ctx.workspace_id)


@router.post("/invitations", status_code=201)
async def invite_member(request: Request, payload: WorkspaceInviteIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="manage_team")
    if not ctx.workspace_id:
        raise HTTPException(400, "No active workspace")
    return request.app.state.workspaces.invite_member(
        workspace_id=ctx.workspace_id,
        actor_user_id=ctx.user_id,
        actor_role=ctx.workspace_role,
        email=payload.email,
        role=payload.role,
        allowed_brand_ids=payload.allowed_brand_ids,
    )


@router.post("/invitations/accept")
async def accept_invitation(request: Request, payload: WorkspaceInviteAcceptIn):
    ctx = request.app.state.auth.require_session(request, write=True)
    return request.app.state.workspaces.accept_invitation(
        user_id=ctx.user_id,
        user_email=ctx.email,
        invite_token=payload.invite_token,
    )


@router.delete("/invitations/{invite_id}")
async def revoke_invitation(request: Request, invite_id: str):
    ctx = request.app.state.auth.require_session(request, write=True, capability="manage_team")
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id, system_worker=True) as db:
        inv = (
            db.query(WorkspaceInvitation)
            .filter(
                WorkspaceInvitation.id == invite_id,
                WorkspaceInvitation.workspace_id == ctx.workspace_id,
            )
            .first()
        )
        if not inv:
            raise HTTPException(404, "Invitation not found")
        inv.status = "revoked"
        db.add(
            AuditLog(
                user_id=ctx.user_id,
                workspace_id=ctx.workspace_id,
                action="team_invitation_revoked",
                resource_type="workspace_invitation",
                resource_id=invite_id,
            )
        )
        db.flush()
    return {"status": "revoked", "id": invite_id}


@router.patch("/members/{target_user_id}")
async def update_member_permissions(request: Request, target_user_id: str, payload: WorkspaceMemberUpdateIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="manage_team")
    if not ctx.workspace_id:
        raise HTTPException(400, "No active workspace")
    return request.app.state.workspaces.update_member_permissions(
        workspace_id=ctx.workspace_id,
        actor_user_id=ctx.user_id,
        actor_role=ctx.workspace_role,
        target_user_id=target_user_id,
        new_role=payload.role,
        brand_access_mode=payload.brand_access_mode,
        brand_permissions=[bp.model_dump() for bp in payload.brand_permissions] if payload.brand_permissions is not None else None,
    )
