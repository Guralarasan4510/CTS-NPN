"""
Database models for Medication Adherence Platform
"""
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text, JSON, Enum as SQLEnum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
import enum
from app.db.database import Base


class UserRole(str, enum.Enum):
    PATIENT = "patient"
    CARETAKER = "caretaker"
    DOCTOR = "doctor"


class VerificationStatus(str, enum.Enum):
    PENDING = "pending"
    VERIFIED = "verified"
    REJECTED = "rejected"


class RiskLevel(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class AdherenceStatus(str, enum.Enum):
    TAKEN = "taken"
    MISSED = "missed"
    PENDING = "pending"


# User Model
class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    username = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String, nullable=False)
    phone_number = Column(String)
    role = Column(SQLEnum(UserRole), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Patient-specific fields
    unique_patient_id = Column(String, unique=True, index=True, nullable=True)
    date_of_birth = Column(DateTime, nullable=True)
    blood_group = Column(String, nullable=True)
    age = Column(Integer, nullable=True)
    
    # Verification
    verification_status = Column(SQLEnum(VerificationStatus), default=VerificationStatus.PENDING)
    id_document_path = Column(String, nullable=True)
    id_document_type = Column(String, nullable=True)  # aadhaar, voter_id, pan
    
    # Relationships
    patient_connections = relationship("PatientConnection", foreign_keys="PatientConnection.patient_id", back_populates="patient")
    caretaker_connections = relationship("PatientConnection", foreign_keys="PatientConnection.caretaker_id", back_populates="caretaker")
    medical_reports = relationship("MedicalReport", back_populates="user")
    medications = relationship("Medication", back_populates="user")
    adherence_logs = relationship("AdherenceLog", back_populates="user")
    notifications = relationship("Notification", back_populates="user")
    gamification = relationship("Gamification", back_populates="user", uselist=False)


# Patient-Caretaker-Doctor Connection
class PatientConnection(Base):
    __tablename__ = "patient_connections"
    
    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    caretaker_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    doctor_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    connection_code = Column(String, unique=True, index=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    patient = relationship("User", foreign_keys=[patient_id], back_populates="patient_connections")
    caretaker = relationship("User", foreign_keys=[caretaker_id], back_populates="caretaker_connections")


# Medical Report Model
class MedicalReport(Base):
    __tablename__ = "medical_reports"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    file_path = Column(String, nullable=False)
    file_type = Column(String, nullable=False)  # pdf, image
    
    # Extracted data
    extracted_data = Column(JSON, nullable=True)  # Store structured extracted data
    patient_name = Column(String, nullable=True)
    age = Column(Integer, nullable=True)
    date_of_birth = Column(DateTime, nullable=True)
    blood_group = Column(String, nullable=True)
    disease = Column(String, nullable=True)
    blood_pressure = Column(String, nullable=True)
    heart_rate = Column(Integer, nullable=True)
    prescribed_medicines = Column(JSON, nullable=True)  # List of medicines with dosage
    
    # Processing status
    processing_status = Column(String, default="pending")  # pending, processing, completed, failed
    ocr_text = Column(Text, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    user = relationship("User", back_populates="medical_reports")


# Medication Model
class Medication(Base):
    __tablename__ = "medications"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String, nullable=False)
    dosage = Column(String, nullable=False)  # e.g., "500mg"
    frequency = Column(String, nullable=False)  # e.g., "twice daily", "once daily"
    times_per_day = Column(Integer, nullable=False)  # 1, 2, 3, etc.
    scheduled_times = Column(JSON, nullable=False)  # ["08:00", "20:00"]
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True)
    side_effects = Column(Text, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    user = relationship("User", back_populates="medications")
    adherence_logs = relationship("AdherenceLog", back_populates="medication")


# Adherence Log
class AdherenceLog(Base):
    __tablename__ = "adherence_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    medication_id = Column(Integer, ForeignKey("medications.id"), nullable=False)
    scheduled_time = Column(DateTime, nullable=False)
    status = Column(SQLEnum(AdherenceStatus), nullable=False)
    taken_at = Column(DateTime, nullable=True)
    missed_reason = Column(Text, nullable=True)
    side_effects_reported = Column(Boolean, default=False)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    user = relationship("User", back_populates="adherence_logs")
    medication = relationship("Medication", back_populates="adherence_logs")


# ML Prediction Model
class MLPrediction(Base):
    __tablename__ = "ml_predictions"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    adherence_probability = Column(Float, nullable=False)  # 0-1
    risk_level = Column(SQLEnum(RiskLevel), nullable=False)
    model_used = Column(String, nullable=False)  # logistic_regression, random_forest, xgboost, lstm
    feature_importance = Column(JSON, nullable=True)  # SHAP values
    prediction_date = Column(DateTime(timezone=True), server_default=func.now())
    
    # Key risk factors
    top_risk_factors = Column(JSON, nullable=True)


# Notification Model
class Notification(Base):
    __tablename__ = "notifications"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String, nullable=False)
    message = Column(Text, nullable=False)
    notification_type = Column(String, nullable=False)  # reminder, alert, escalation
    priority = Column(String, default="normal")  # low, normal, high, urgent
    is_read = Column(Boolean, default=False)
    sent_via = Column(String, nullable=True)  # in_app, sms, email
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    user = relationship("User", back_populates="notifications")


# Gamification Model
class Gamification(Base):
    __tablename__ = "gamification"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    adherence_score = Column(Float, default=0.0)  # 0-100
    current_streak = Column(Integer, default=0)
    longest_streak = Column(Integer, default=0)
    total_doses_taken = Column(Integer, default=0)
    total_doses_missed = Column(Integer, default=0)
    badges = Column(JSON, default=list)  # List of badge names
    last_dose_date = Column(DateTime, nullable=True)
    
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    user = relationship("User", back_populates="gamification")

