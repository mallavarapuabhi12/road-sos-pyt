from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import AssistanceRequest, Feedback, Mechanic, Rating, User
from app.schemas.request import FeedbackCreateRequest, RatingCreateRequest

router = APIRouter(prefix="/api/v1", tags=["Ratings & Feedback"])


@router.post("/ratings", status_code=status.HTTP_201_CREATED)
def submit_rating(
    payload: RatingCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    req = db.get(AssistanceRequest, payload.request_id)
    if not req or req.user_id != user.id:
        raise HTTPException(status_code=404, detail="Assistance request not found.")
    if req.status != "completed":
        raise HTTPException(status_code=400, detail="You can only rate completed assistance requests.")
    if not req.assigned_mechanic_id:
        raise HTTPException(status_code=400, detail="No mechanic assigned to this request.")
    dup = db.query(Rating).filter(Rating.request_id == req.id, Rating.user_id == user.id).first()
    if dup:
        raise HTTPException(status_code=409, detail="You have already rated this request.")

    rating = Rating(
        request_id=req.id,
        user_id=user.id,
        mechanic_id=req.assigned_mechanic_id,
        score=payload.score,
        comment=payload.comment,
    )
    db.add(rating)
    db.flush()

    stats = (
        db.query(func.avg(Rating.score), func.count(Rating.id))
        .filter(Rating.mechanic_id == req.assigned_mechanic_id)
        .first()
    )
    mech = db.get(Mechanic, req.assigned_mechanic_id)
    if mech and stats:
        mech.avg_rating = round(float(stats[0] or 0), 2)
        mech.total_reviews = int(stats[1] or 0)
    db.commit()
    db.refresh(rating)
    return {
        "id": rating.id,
        "request_id": rating.request_id,
        "mechanic_id": rating.mechanic_id,
        "score": rating.score,
        "comment": rating.comment,
        "created_at": rating.created_at.isoformat() if rating.created_at else None,
    }


@router.get("/ratings")
def list_my_ratings(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.role == "mechanic":
        mech = db.query(Mechanic).filter(Mechanic.user_id == user.id).first()
        rows = db.query(Rating).filter(Rating.mechanic_id == mech.id).order_by(Rating.created_at.desc()).all() if mech else []
    else:
        rows = db.query(Rating).filter(Rating.user_id == user.id).order_by(Rating.created_at.desc()).all()
    return [
        {
            "id": r.id,
            "request_id": r.request_id,
            "mechanic_id": r.mechanic_id,
            "score": r.score,
            "comment": r.comment,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]


@router.post("/feedback", status_code=status.HTTP_201_CREATED)
def submit_feedback(
    payload: FeedbackCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    fb = Feedback(
        user_id=user.id,
        request_id=payload.request_id,
        category=payload.category,
        subject=payload.subject.strip(),
        message=payload.message.strip(),
        status="open",
    )
    db.add(fb)
    db.commit()
    db.refresh(fb)
    return {
        "id": fb.id,
        "category": fb.category,
        "subject": fb.subject,
        "message": fb.message,
        "status": fb.status,
        "admin_response": fb.admin_response,
        "created_at": fb.created_at.isoformat() if fb.created_at else None,
    }


@router.get("/feedback")
def list_my_feedback(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Feedback).filter(Feedback.user_id == user.id).order_by(Feedback.created_at.desc()).all()
    return [
        {
            "id": f.id,
            "category": f.category,
            "subject": f.subject,
            "message": f.message,
            "status": f.status,
            "admin_response": f.admin_response,
            "created_at": f.created_at.isoformat() if f.created_at else None,
        }
        for f in rows
    ]
