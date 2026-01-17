"""
Caretaker endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.db.database import get_db
from app.db.models import User, UserRole, PatientConnection, RiskLevel, MLPrediction
from app.api.auth import get_current_user
from app.core.permissions import get_patient_connections
from app.services.notification import NotificationService

router = APIRouter(prefix="/caretakers", tags=["caretakers"])


@router.get("/patients")
def get_connected_patients(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get list of connected patients"""
    if current_user.role != UserRole.CARETAKER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only caretakers can access this endpoint"
        )
    
    patient_ids = get_patient_connections(db, current_user)
    patients = db.query(User).filter(User.id.in_(patient_ids)).all()
    
    # Get risk levels for each patient
    patient_data = []
    for patient in patients:
        latest_prediction = db.query(MLPrediction).filter(
            MLPrediction.user_id == patient.id
        ).order_by(MLPrediction.prediction_date.desc()).first()
        
        patient_data.append({
            "id": patient.id,
            "full_name": patient.full_name,
            "unique_patient_id": patient.unique_patient_id,
            "age": patient.age,
            "blood_group": patient.blood_group,
            "risk_level": latest_prediction.risk_level.value if latest_prediction else "unknown",
            "adherence_probability": latest_prediction.adherence_probability if latest_prediction else None
        })
    
    return patient_data


@router.get("/alerts")
def get_alerts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get alerts for connected patients"""
    if current_user.role != UserRole.CARETAKER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only caretakers can access this endpoint"
        )
    
    notification_service = NotificationService(db)
    notifications = notification_service.get_user_notifications(
        current_user.id,
        unread_only=True
    )
    
    return [
        {
            "id": notif.id,
            "title": notif.title,
            "message": notif.message,
            "notification_type": notif.notification_type,
            "priority": notif.priority,
            "created_at": notif.created_at.isoformat()
        }
        for notif in notifications
    ]

