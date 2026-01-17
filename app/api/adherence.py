"""
Adherence tracking endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, timedelta
from app.db.database import get_db
from app.db.models import User, Medication, AdherenceLog, AdherenceStatus, UserRole
from app.api.auth import get_current_user
from app.core.permissions import check_patient_access
from app.services.gamification import GamificationService

router = APIRouter(prefix="/adherence", tags=["adherence"])


class AdherenceLogCreate(BaseModel):
    medication_id: int
    scheduled_time: datetime
    status: AdherenceStatus
    taken_at: Optional[datetime] = None
    missed_reason: Optional[str] = None
    side_effects_reported: bool = False


@router.post("/log")
def log_adherence(
    log_data: AdherenceLogCreate,
    patient_id: Optional[int] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Log medication adherence"""
    user_id = patient_id if patient_id and check_patient_access(db, patient_id, current_user) else current_user.id
    
    # Verify medication belongs to user
    medication = db.query(Medication).filter(
        Medication.id == log_data.medication_id,
        Medication.user_id == user_id
    ).first()
    
    if not medication:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Medication not found"
        )
    
    # Create adherence log
    adherence_log = AdherenceLog(
        user_id=user_id,
        medication_id=log_data.medication_id,
        scheduled_time=log_data.scheduled_time,
        status=log_data.status,
        taken_at=log_data.taken_at or (datetime.now() if log_data.status == AdherenceStatus.TAKEN else None),
        missed_reason=log_data.missed_reason,
        side_effects_reported=log_data.side_effects_reported
    )
    
    db.add(adherence_log)
    db.commit()
    db.refresh(adherence_log)
    
    # Update gamification
    gamification_service = GamificationService(db)
    gamification_service.update_gamification_stats(user_id)
    
    return {
        "message": "Adherence logged successfully",
        "log_id": adherence_log.id
    }


@router.get("/logs")
def get_adherence_logs(
    patient_id: Optional[int] = None,
    medication_id: Optional[int] = None,
    days: int = 30,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get adherence logs"""
    if patient_id:
        if not check_patient_access(db, patient_id, current_user):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied"
            )
        user_id = patient_id
    else:
        user_id = current_user.id
    
    # Calculate date range
    start_date = datetime.now() - timedelta(days=days)
    
    query = db.query(AdherenceLog).filter(
        AdherenceLog.user_id == user_id,
        AdherenceLog.scheduled_time >= start_date
    )
    
    if medication_id:
        query = query.filter(AdherenceLog.medication_id == medication_id)
    
    logs = query.order_by(AdherenceLog.scheduled_time.desc()).all()
    
    return [
        {
            "id": log.id,
            "medication_id": log.medication_id,
            "medication_name": log.medication.name,
            "scheduled_time": log.scheduled_time.isoformat(),
            "status": log.status.value,
            "taken_at": log.taken_at.isoformat() if log.taken_at else None,
            "missed_reason": log.missed_reason,
            "side_effects_reported": log.side_effects_reported,
            "created_at": log.created_at.isoformat()
        }
        for log in logs
    ]


@router.get("/stats")
def get_adherence_stats(
    patient_id: Optional[int] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get adherence statistics"""
    if patient_id:
        if not check_patient_access(db, patient_id, current_user):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied"
            )
        user_id = patient_id
    else:
        user_id = current_user.id
    
    # Get gamification stats
    gamification_service = GamificationService(db)
    stats = gamification_service.update_gamification_stats(user_id)
    
    # Get recent adherence rate
    from datetime import timedelta
    thirty_days_ago = datetime.now() - timedelta(days=30)
    logs = db.query(AdherenceLog).filter(
        AdherenceLog.user_id == user_id,
        AdherenceLog.scheduled_time >= thirty_days_ago
    ).all()
    
    total_scheduled = len(logs)
    taken_count = sum(1 for log in logs if log.status == AdherenceStatus.TAKEN)
    missed_count = sum(1 for log in logs if log.status == AdherenceStatus.MISSED)
    
    adherence_rate = (taken_count / total_scheduled * 100) if total_scheduled > 0 else 0
    
    return {
        "adherence_score": stats["adherence_score"],
        "adherence_rate_30d": round(adherence_rate, 2),
        "current_streak": stats["current_streak"],
        "longest_streak": stats["longest_streak"],
        "total_doses_taken": stats["total_doses_taken"],
        "total_doses_missed": stats["total_doses_missed"],
        "taken_count_30d": taken_count,
        "missed_count_30d": missed_count,
        "badges": stats["badges"],
        "new_badges": stats.get("new_badges", [])
    }

