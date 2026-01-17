"""
ML prediction endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Optional
from app.db.database import get_db
from app.db.models import User, UserRole
from app.api.auth import get_current_user
from app.core.permissions import check_patient_access
from app.ml.predict import PredictionPipeline

router = APIRouter(prefix="/ml", tags=["machine_learning"])


@router.post("/predict/{patient_id}")
def predict_adherence(
    patient_id: int,
    model_name: str = "xgboost",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Predict medication adherence risk for a patient"""
    if not check_patient_access(db, patient_id, current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    pipeline = PredictionPipeline()
    
    try:
        result = pipeline.predict_user_adherence(patient_id, db, model_name)
        return result
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Prediction failed: {str(e)}"
        )


@router.get("/predictions/{patient_id}")
def get_predictions(
    patient_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get prediction history for a patient"""
    if not check_patient_access(db, patient_id, current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    from app.db.models import MLPrediction
    
    predictions = db.query(MLPrediction).filter(
        MLPrediction.user_id == patient_id
    ).order_by(MLPrediction.prediction_date.desc()).limit(10).all()
    
    return [
        {
            "id": pred.id,
            "adherence_probability": pred.adherence_probability,
            "risk_level": pred.risk_level.value,
            "model_used": pred.model_used,
            "top_risk_factors": pred.top_risk_factors,
            "prediction_date": pred.prediction_date.isoformat()
        }
        for pred in predictions
    ]

