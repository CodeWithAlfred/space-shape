import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import exists, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from space_shape_api.db import get_session
from space_shape_api.errors import AppError
from space_shape_api.modules.identity.deps import current_profile, staff_profile
from space_shape_api.modules.identity.models import Profile
from space_shape_api.modules.listings import service as listing_service
from space_shape_api.modules.messaging.models import ConversationParticipant, Message
from space_shape_api.modules.trust.models import Report
from space_shape_api.modules.trust.schemas import ReportCreate, ReportOut, ReportResolve

router = APIRouter(tags=["trust"])
admin_router = APIRouter(prefix="/admin", tags=["admin"])


async def _validate_target(session: AsyncSession, reporter: Profile, data: ReportCreate) -> str:
    """Check the reporter can actually see the target, and return its canonical id."""
    try:
        if data.target_type == "listing":
            listing_id = uuid.UUID(data.target_id)
            listing, manager = await listing_service.load_for_viewer(
                session, listing_id, reporter.id
            )
            if manager:
                raise AppError(422, "own_content", "You cannot report your own content.")
            return str(listing.id)
        if data.target_type == "user":
            user_id = uuid.UUID(data.target_id)
            if user_id == reporter.id:
                raise AppError(422, "own_content", "You cannot report yourself.")
            if await session.get(Profile, user_id) is None:
                raise AppError(404, "user_not_found", "User not found.")
            return str(user_id)
        message = await session.get(Message, int(data.target_id))
        in_thread = message is not None and await session.scalar(
            select(
                exists().where(
                    ConversationParticipant.conversation_id == message.conversation_id,
                    ConversationParticipant.user_id == reporter.id,
                )
            )
        )
        if not in_thread:
            raise AppError(404, "message_not_found", "Message not found.")
        assert message is not None
        if message.sender_id == reporter.id:
            raise AppError(422, "own_content", "You cannot report your own message.")
        return str(message.id)
    except ValueError:
        raise AppError(422, "invalid_target", "That target id is not valid.") from None


@router.post("/reports", response_model=ReportOut, status_code=201)
async def create_report(
    data: ReportCreate,
    profile: Profile = Depends(current_profile),
    session: AsyncSession = Depends(get_session),
) -> Report:
    target_id = await _validate_target(session, profile, data)
    report = Report(
        reporter_id=profile.id,
        target_type=data.target_type,
        target_id=target_id,
        reason=data.reason,
        details=data.details,
    )
    session.add(report)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise AppError(409, "already_reported", "You have already reported this.") from None
    await session.refresh(report)
    return report


@admin_router.get("/reports", response_model=list[ReportOut])
async def review_queue(
    status: Annotated[str, Query(pattern="^(open|resolved|dismissed)$")] = "open",
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    _: Profile = Depends(staff_profile),
    session: AsyncSession = Depends(get_session),
) -> list[Report]:
    rows = await session.scalars(
        select(Report)
        .where(Report.status == status)
        .order_by(Report.created_at, Report.id)
        .limit(limit)
    )
    return list(rows)


@admin_router.post("/reports/{report_id}/resolve", response_model=ReportOut)
async def resolve_report(
    report_id: uuid.UUID,
    data: ReportResolve,
    staff: Profile = Depends(staff_profile),
    session: AsyncSession = Depends(get_session),
) -> Report:
    report = await session.get(Report, report_id)
    if report is None:
        raise AppError(404, "report_not_found", "Report not found.")
    if report.status != "open":
        raise AppError(409, "already_resolved", "This report has already been handled.")
    report.status, report.resolution_note = data.status, data.note
    report.resolved_by, report.resolved_at = staff.id, func.now()
    await session.commit()
    await session.refresh(report)
    return report
