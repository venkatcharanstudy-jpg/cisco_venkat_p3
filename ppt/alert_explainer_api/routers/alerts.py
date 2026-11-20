from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from database import get_db
from models import Alert, utc_now
from schemas import AlertCreate, AlertOut, ExplainResponse
from services.explainer import generate_explanation

router = APIRouter(prefix="/alerts", tags=["alerts"])


def _get_alert_or_404(alert_id: int, db: Session) -> Alert:
    """Return the alert with the given ID, or raise 404 if it does not exist."""
    alert = db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found")
    return alert


@router.post("/", response_model=AlertOut, status_code=status.HTTP_201_CREATED)
def create_alert(payload: AlertCreate, db: Session = Depends(get_db)):
    """Create an alert and return it."""
    alert = Alert(**payload.model_dump())
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return alert


@router.get("/", response_model=list[AlertOut])
def list_alerts(db: Session = Depends(get_db)):
    """Return all alerts."""
    return db.scalars(select(Alert)).all()


@router.get("/{alert_id}", response_model=AlertOut)
def get_alert(alert_id: int, db: Session = Depends(get_db)):
    """Return one alert by ID.

    Raises:
        HTTPException: 404 if the alert does not exist.
    """
    return _get_alert_or_404(alert_id, db)


@router.post("/{alert_id}/explain", response_model=ExplainResponse)
def explain_alert(alert_id: int, db: Session = Depends(get_db)):
    """Return a plain-language explanation of an alert.

    Raises:
        HTTPException: 404 if the alert does not exist.
    """
    alert = _get_alert_or_404(alert_id, db)
    return ExplainResponse(
        alert_id=alert.id,
        explanation=generate_explanation(alert),
        generated_at=utc_now(),
    )
