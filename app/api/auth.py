"""
Authentication endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import timedelta
import uuid
import os
from app.db.database import get_db
from app.db.models import User, UserRole, VerificationStatus, PatientConnection
from app.core.security import verify_password, get_password_hash, create_access_token, decode_access_token
from app.config import settings

router = APIRouter(prefix="/auth", tags=["authentication"])
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")


# Pydantic models
class UserCreate(BaseModel):
    email: EmailStr
    username: str
    password: str
    full_name: str
    phone_number: Optional[str] = None
    role: UserRole


class UserLogin(BaseModel):
    username: str
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str
    user: dict


class UserResponse(BaseModel):
    id: int
    email: str
    username: str
    full_name: str
    role: UserRole
    unique_patient_id: Optional[str] = None
    verification_status: VerificationStatus
    
    class Config:
        from_attributes = True


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    """Get current authenticated user"""
    payload = decode_access_token(token)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials"
        )
    
    username = payload.get("sub")
    user = db.query(User).filter(User.username == username).first()
    
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive"
        )
    
    return user


@router.post("/register", response_model=UserResponse)
def register(user_data: UserCreate, db: Session = Depends(get_db)):
    """Register a new user"""
    # Check if user exists
    if db.query(User).filter(User.email == user_data.email).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    if db.query(User).filter(User.username == user_data.username).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already taken"
        )
    
    # Generate unique patient ID for patients
    unique_patient_id = None
    if user_data.role == UserRole.PATIENT:
        unique_patient_id = f"PAT-{uuid.uuid4().hex[:8].upper()}"
    
    # Create user
    user = User(
        email=user_data.email,
        username=user_data.username,
        hashed_password=get_password_hash(user_data.password),
        full_name=user_data.full_name,
        phone_number=user_data.phone_number,
        role=user_data.role,
        unique_patient_id=unique_patient_id,
        verification_status=VerificationStatus.PENDING
    )
    
    db.add(user)
    db.commit()
    db.refresh(user)
    
    return user


@router.post("/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """Login and get access token"""
    user = db.query(User).filter(User.username == form_data.username).first()
    
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password"
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive"
        )
    
    # Create access token
    access_token = create_access_token(
        data={"sub": user.username, "role": user.role.value}
    )
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role.value,
            "unique_patient_id": user.unique_patient_id
        }
    }


@router.post("/verify-id")
def verify_id(
    id_document: UploadFile = File(...),
    id_type: str = "aadhaar",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Upload and verify government ID"""
    # Save uploaded file
    os.makedirs("uploads/ids", exist_ok=True)
    file_path = f"uploads/ids/{current_user.id}_{id_type}_{uuid.uuid4().hex[:8]}.{id_document.filename.split('.')[-1]}"
    
    with open(file_path, "wb") as f:
        content = id_document.file.read()
        f.write(content)
    
    # Update user record
    current_user.id_document_path = file_path
    current_user.id_document_type = id_type
    # In production, you would verify the ID here
    current_user.verification_status = VerificationStatus.VERIFIED
    
    db.commit()
    db.refresh(current_user)
    
    return {
        "message": "ID uploaded successfully",
        "verification_status": current_user.verification_status.value,
        "unique_patient_id": current_user.unique_patient_id
    }


@router.post("/connect-patient")
def connect_patient(
    patient_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Connect caretaker/doctor to patient using unique patient ID"""
    if current_user.role == UserRole.PATIENT:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Patients cannot connect to other patients"
        )
    
    # Find patient
    patient = db.query(User).filter(
        User.unique_patient_id == patient_id,
        User.role == UserRole.PATIENT
    ).first()
    
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Patient not found"
        )
    
    # Create connection
    connection_code = f"CONN-{uuid.uuid4().hex[:8].upper()}"
    
    if current_user.role == UserRole.CARETAKER:
        connection = PatientConnection(
            patient_id=patient.id,
            caretaker_id=current_user.id,
            connection_code=connection_code
        )
    elif current_user.role == UserRole.DOCTOR:
        connection = PatientConnection(
            patient_id=patient.id,
            doctor_id=current_user.id,
            connection_code=connection_code
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid user role"
        )
    
    db.add(connection)
    db.commit()
    
    return {
        "message": "Connected to patient successfully",
        "patient_id": patient.unique_patient_id,
        "patient_name": patient.full_name,
        "connection_code": connection_code
    }


@router.get("/me", response_model=UserResponse)
def get_current_user_info(current_user: User = Depends(get_current_user)):
    """Get current user information"""
    return current_user

