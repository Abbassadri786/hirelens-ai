"""Screening statistics for the signed-in organization."""

from fastapi import APIRouter
from sqlalchemy import func, select

from app.api.deps import DbSession, StaffUser
from app.models.application import Application
from app.models.screening import ScreeningResult

router = APIRouter(prefix="/operations", tags=["Operations"])


@router.get("/screening-queue")
def screening_queue(db: DbSession, user: StaffUser) -> dict[str, int]:
    total, screened = db.execute(
        select(func.count(Application.id), func.count(ScreeningResult.id))
        .outerjoin(ScreeningResult, ScreeningResult.application_id == Application.id)
        .where(Application.organization_id == user.organization_id)
    ).one()
    return {"screened": screened, "awaiting_screening": total - screened}
