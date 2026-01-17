"""
Medical report endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from typing import List
import os
import uuid
from app.db.database import get_db
from app.db.models import User, MedicalReport, UserRole
from app.api.auth import get_current_user
from app.core.ocr_processor import MedicalReportProcessor
from app.core.permissions import check_patient_access

router = APIRouter(prefix="/reports", tags=["medical_reports"])


@router.post("/upload")
def upload_medical_report(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Upload and process medical report"""
    # Determine file type
    file_ext = file.filename.split(".")[-1].lower()
    file_type = "pdf" if file_ext == "pdf" else "image"
    
    # Save file
    os.makedirs("uploads/reports", exist_ok=True)
    file_path = f"uploads/reports/{current_user.id}_{uuid.uuid4().hex[:8]}.{file_ext}"
    
    with open(file_path, "wb") as f:
        content = file.file.read()
        f.write(content)
    
    # Create report record
    report = MedicalReport(
        user_id=current_user.id,
        file_path=file_path,
        file_type=file_type,
        processing_status="processing"
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    
    # Process report
    try:
        processor = MedicalReportProcessor()
        result = processor.process_report(file_path, file_type)
        
        # Update report with extracted data
        extracted = result["extracted_data"]
        report.ocr_text = result["ocr_text"]
        report.extracted_data = extracted
        report.patient_name = extracted.get("patient_name")
        report.age = extracted.get("age")
        report.date_of_birth = extracted.get("date_of_birth")
        report.blood_group = extracted.get("blood_group")
        report.disease = extracted.get("disease")
        report.blood_pressure = extracted.get("blood_pressure")
        report.heart_rate = extracted.get("heart_rate")
        report.prescribed_medicines = extracted.get("prescribed_medicines", [])
        report.processing_status = "completed"
        
        # Update user profile if patient
        if current_user.role == UserRole.PATIENT:
            if extracted.get("age") and not current_user.age:
                current_user.age = extracted.get("age")
            if extracted.get("blood_group") and not current_user.blood_group:
                current_user.blood_group = extracted.get("blood_group")
            if extracted.get("date_of_birth") and not current_user.date_of_birth:
                current_user.date_of_birth = extracted.get("date_of_birth")
        
        db.commit()
        db.refresh(report)
        
        return {
            "message": "Report processed successfully",
            "report_id": report.id,
            "extracted_data": extracted
        }
    except Exception as e:
        report.processing_status = "failed"
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Report processing failed: {str(e)}"
        )


@router.get("/")
def get_reports(
    patient_id: Optional[int] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get medical reports"""
    if patient_id:
        # Get reports for specific patient (caretaker/doctor)
        if not check_patient_access(db, patient_id, current_user):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied"
            )
        reports = db.query(MedicalReport).filter(MedicalReport.user_id == patient_id).all()
    else:
        # Get own reports
        reports = db.query(MedicalReport).filter(MedicalReport.user_id == current_user.id).all()
    
    return [
        {
            "id": report.id,
            "file_path": report.file_path,
            "file_type": report.file_type,
            "processing_status": report.processing_status,
            "patient_name": report.patient_name,
            "age": report.age,
            "blood_group": report.blood_group,
            "disease": report.disease,
            "blood_pressure": report.blood_pressure,
            "heart_rate": report.heart_rate,
            "prescribed_medicines": report.prescribed_medicines,
            "created_at": report.created_at.isoformat()
        }
        for report in reports
    ]


@router.get("/{report_id}")
def get_report(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get specific medical report"""
    report = db.query(MedicalReport).filter(MedicalReport.id == report_id).first()
    
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found"
        )
    
    if not check_patient_access(db, report.user_id, current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    return {
        "id": report.id,
        "file_path": report.file_path,
        "file_type": report.file_type,
        "processing_status": report.processing_status,
        "extracted_data": report.extracted_data,
        "patient_name": report.patient_name,
        "age": report.age,
        "date_of_birth": report.date_of_birth.isoformat() if report.date_of_birth else None,
        "blood_group": report.blood_group,
        "disease": report.disease,
        "blood_pressure": report.blood_pressure,
        "heart_rate": report.heart_rate,
        "prescribed_medicines": report.prescribed_medicines,
        "created_at": report.created_at.isoformat()
    }



