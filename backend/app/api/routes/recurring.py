from datetime import date

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.models import User
from app.db.session import get_db
from app.schemas.recurring import (
    RecurringCreate,
    RecurringProcessResponse,
    RecurringResponse,
    RecurringUpdate,
)
from app.services.recurring_service import RecurringService

router = APIRouter(prefix="/recurring", tags=["Recurring Transactions"])


@router.get("", response_model=list[RecurringResponse])
def list_recurring(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return RecurringService(db).list_recurring(current_user.id)


@router.post("", response_model=RecurringResponse, status_code=status.HTTP_201_CREATED)
def create_recurring(
    payload: RecurringCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return RecurringService(db).create_recurring(current_user.id, payload)


@router.patch("/{recurring_id}", response_model=RecurringResponse)
def update_recurring(
    recurring_id: str,
    payload: RecurringUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return RecurringService(db).update_recurring(current_user.id, recurring_id, payload)


@router.post("/{recurring_id}/pause", response_model=RecurringResponse)
def pause_recurring(
    recurring_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return RecurringService(db).set_status(current_user.id, recurring_id, "paused")


@router.post("/{recurring_id}/resume", response_model=RecurringResponse)
def resume_recurring(
    recurring_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return RecurringService(db).set_status(current_user.id, recurring_id, "active")


@router.post("/{recurring_id}/cancel", response_model=RecurringResponse)
def cancel_recurring(
    recurring_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return RecurringService(db).set_status(current_user.id, recurring_id, "cancelled")


@router.post("/process", response_model=RecurringProcessResponse)
def process_due_recurring(
    as_of_date: date | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return RecurringService(db).process_due(user=current_user, as_of_date=as_of_date)
