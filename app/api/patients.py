"""
Patient endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from app.db.database import get_db
from app.db.models import User, UserRole
from app.api.auth import get_current_user
from app.core.permissions import check_patient_access

router = APIRouter(prefix="/patients", tags=["patients"])


class PatientResponse(BaseModel):
    id: int
    full_name: str
    unique_patient_id: str
    age: Optional[int]
    blood_group: Optional[str]
    verification_status: str
    
    class Config:
        from_attributes = True


@router.get("/me")
def get_my_profile(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get patient's own profile"""
    if current_user.role != UserRole.PATIENT:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only patients can access this endpoint"
        )
    
    return {
        "id": current_user.id,
        "email": current_user.email,
        "username": current_user.username,
        "full_name": current_user.full_name,
        "unique_patient_id": current_user.unique_patient_id,
        "age": current_user.age,
        "blood_group": current_user.blood_group,
        "verification_status": current_user.verification_status.value,
        "phone_number": current_user.phone_number
    }


@router.get("/{patient_id}")
def get_patient(
    patient_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get patient information (for caretakers/doctors)"""
    patient = db.query(User).filter(User.id == patient_id).first()
    
    if not patient or patient.role != UserRole.PATIENT:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Patient not found"
        )
    
    if not check_patient_access(db, patient_id, current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    return {
        "id": patient.id,
        "full_name": patient.full_name,
        "unique_patient_id": patient.unique_patient_id,
        "age": patient.age,
        "blood_group": patient.blood_group,
        "verification_status": patient.verification_status.value
    }

