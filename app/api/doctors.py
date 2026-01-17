"""
Doctor endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.db.database import get_db
from app.db.models import User, UserRole, MLPrediction, RiskLevel
from app.api.auth import get_current_user

router = APIRouter(prefix="/doctors", tags=["doctors"])


@router.get("/high-risk-patients")
def get_high_risk_patients(
    risk_level: str = "high",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get list of high-risk patients"""
    if current_user.role != UserRole.DOCTOR:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only doctors can access this endpoint"
        )
    
    # Get all patients with high risk predictions
    risk_enum = RiskLevel(risk_level)
    
    # Get latest prediction for each patient
    from sqlalchemy import func
    subquery = db.query(
        MLPrediction.user_id,
        func.max(MLPrediction.prediction_date).label('max_date')
    ).group_by(MLPrediction.user_id).subquery()
    
    latest_predictions = db.query(MLPrediction).join(
        subquery,
        (MLPrediction.user_id == subquery.c.user_id) &
        (MLPrediction.prediction_date == subquery.c.max_date)
    ).filter(MLPrediction.risk_level == risk_enum).all()
    
    patient_data = []
    for pred in latest_predictions:
        patient = db.query(User).filter(User.id == pred.user_id).first()
        if patient:
            patient_data.append({
                "patient_id": patient.id,
                "full_name": patient.full_name,
                "unique_patient_id": patient.unique_patient_id,
                "age": patient.age,
                "blood_group": patient.blood_group,
                "risk_level": pred.risk_level.value,
                "adherence_probability": pred.adherence_probability,
                "top_risk_factors": pred.top_risk_factors,
                "prediction_date": pred.prediction_date.isoformat()
            })
    
    # Sort by adherence probability (lowest = highest risk)
    patient_data.sort(key=lambda x: x["adherence_probability"])
    
    return patient_data


@router.get("/patient-risk-list")
def get_patient_risk_list(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get comprehensive patient risk list"""
    if current_user.role != UserRole.DOCTOR:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only doctors can access this endpoint"
        )
    
    # Get all patients
    patients = db.query(User).filter(User.role == UserRole.PATIENT).all()
    
    patient_list = []
    for patient in patients:
        latest_prediction = db.query(MLPrediction).filter(
            MLPrediction.user_id == patient.id
        ).order_by(MLPrediction.prediction_date.desc()).first()
        
        patient_list.append({
            "patient_id": patient.id,
            "full_name": patient.full_name,
            "unique_patient_id": patient.unique_patient_id,
            "age": patient.age,
            "risk_level": latest_prediction.risk_level.value if latest_prediction else "unknown",
            "adherence_probability": latest_prediction.adherence_probability if latest_prediction else None,
            "top_risk_factors": latest_prediction.top_risk_factors if latest_prediction else [],
            "last_prediction_date": latest_prediction.prediction_date.isoformat() if latest_prediction else None
        })
    
    # Sort by risk (high to low)
    risk_order = {"high": 3, "medium": 2, "low": 1, "unknown": 0}
    patient_list.sort(key=lambda x: risk_order.get(x["risk_level"], 0), reverse=True)
    
    return patient_list

