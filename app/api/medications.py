"""
Medication endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from app.db.database import get_db
from app.db.models import User, Medication, UserRole
from app.api.auth import get_current_user
from app.core.permissions import check_patient_access

router = APIRouter(prefix="/medications", tags=["medications"])


class MedicationCreate(BaseModel):
    name: str
    dosage: str
    frequency: str
    times_per_day: int
    scheduled_times: List[str]  # ["08:00", "20:00"]
    start_date: datetime
    end_date: Optional[datetime] = None
    side_effects: Optional[str] = None


class MedicationResponse(BaseModel):
    id: int
    name: str
    dosage: str
    frequency: str
    times_per_day: int
    scheduled_times: List[str]
    start_date: datetime
    end_date: Optional[datetime]
    is_active: bool
    
    class Config:
        from_attributes = True


@router.post("/", response_model=MedicationResponse)
def create_medication(
    medication_data: MedicationCreate,
    patient_id: Optional[int] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new medication"""
    user_id = patient_id if patient_id and check_patient_access(db, patient_id, current_user) else current_user.id
    
    medication = Medication(
        user_id=user_id,
        name=medication_data.name,
        dosage=medication_data.dosage,
        frequency=medication_data.frequency,
        times_per_day=medication_data.times_per_day,
        scheduled_times=medication_data.scheduled_times,
        start_date=medication_data.start_date,
        end_date=medication_data.end_date,
        side_effects=medication_data.side_effects,
        is_active=True
    )
    
    db.add(medication)
    db.commit()
    db.refresh(medication)
    
    return medication


@router.get("/")
def get_medications(
    patient_id: Optional[int] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get medications for a patient"""
    if patient_id:
        if not check_patient_access(db, patient_id, current_user):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied"
            )
        user_id = patient_id
    else:
        user_id = current_user.id
    
    medications = db.query(Medication).filter(
        Medication.user_id == user_id,
        Medication.is_active == True
    ).all()
    
    return [
        {
            "id": med.id,
            "name": med.name,
            "dosage": med.dosage,
            "frequency": med.frequency,
            "times_per_day": med.times_per_day,
            "scheduled_times": med.scheduled_times,
            "start_date": med.start_date.isoformat(),
            "end_date": med.end_date.isoformat() if med.end_date else None,
            "is_active": med.is_active,
            "side_effects": med.side_effects
        }
        for med in medications
    ]


@router.put("/{medication_id}")
def update_medication(
    medication_id: int,
    medication_data: MedicationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update a medication"""
    medication = db.query(Medication).filter(Medication.id == medication_id).first()
    
    if not medication:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Medication not found"
        )
    
    if not check_patient_access(db, medication.user_id, current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    medication.name = medication_data.name
    medication.dosage = medication_data.dosage
    medication.frequency = medication_data.frequency
    medication.times_per_day = medication_data.times_per_day
    medication.scheduled_times = medication_data.scheduled_times
    medication.start_date = medication_data.start_date
    medication.end_date = medication_data.end_date
    medication.side_effects = medication_data.side_effects
    
    db.commit()
    db.refresh(medication)
    
    return medication


@router.delete("/{medication_id}")
def delete_medication(
    medication_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Deactivate a medication"""
    medication = db.query(Medication).filter(Medication.id == medication_id).first()
    
    if not medication:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Medication not found"
        )
    
    if not check_patient_access(db, medication.user_id, current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    medication.is_active = False
    db.commit()
    
    return {"message": "Medication deactivated successfully"}

