"""
Role-based access control
"""
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.db.models import User, UserRole, PatientConnection


def require_role(allowed_roles: list[UserRole]):
    """Decorator to require specific roles"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            current_user = kwargs.get('current_user')
            if not current_user or current_user.role not in allowed_roles:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Insufficient permissions"
                )
            return func(*args, **kwargs)
        return wrapper
    return decorator


def check_patient_access(db: Session, user_id: int, current_user: User) -> bool:
    """Check if current user has access to patient data"""
    if current_user.role == UserRole.DOCTOR:
        return True  # Doctors can access all patients
    
    if current_user.role == UserRole.CARETAKER:
        connection = db.query(PatientConnection).filter(
            PatientConnection.caretaker_id == current_user.id,
            PatientConnection.patient_id == user_id
        ).first()
        return connection is not None
    
    if current_user.role == UserRole.PATIENT:
        return current_user.id == user_id
    
    return False


def get_patient_connections(db: Session, user: User) -> list[int]:
    """Get list of patient IDs connected to user"""
    if user.role == UserRole.PATIENT:
        return [user.id]
    
    if user.role == UserRole.CARETAKER:
        connections = db.query(PatientConnection).filter(
            PatientConnection.caretaker_id == user.id
        ).all()
        return [conn.patient_id for conn in connections]
    
    if user.role == UserRole.DOCTOR:
        # Doctors can see all patients
        patients = db.query(User).filter(User.role == UserRole.PATIENT).all()
        return [p.id for p in patients]
    
    return []



