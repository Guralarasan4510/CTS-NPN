"""
Notification service for alerts and reminders
"""
from sqlalchemy.orm import Session
from app.db.models import Notification, User, AdherenceLog, AdherenceStatus, RiskLevel, MLPrediction
from app.config import settings
from datetime import datetime, timedelta
from typing import List, Optional
import json


class NotificationService:
    """Handle notifications and alerts"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def create_notification(
        self,
        user_id: int,
        title: str,
        message: str,
        notification_type: str,
        priority: str = "normal"
    ) -> Notification:
        """Create a notification"""
        notification = Notification(
            user_id=user_id,
            title=title,
            message=message,
            notification_type=notification_type,
            priority=priority,
            sent_via="in_app"
        )
        self.db.add(notification)
        self.db.commit()
        self.db.refresh(notification)
        return notification
    
    def send_medication_reminder(self, user_id: int, medication_name: str, scheduled_time: datetime):
        """Send medication reminder"""
        title = "Medication Reminder"
        message = f"It's time to take your {medication_name}"
        
        return self.create_notification(
            user_id=user_id,
            title=title,
            message=message,
            notification_type="reminder",
            priority="normal"
        )
    
    def send_missed_dose_alert(self, user_id: int, medication_name: str, missed_count: int):
        """Send alert for missed dose"""
        if missed_count == 1:
            title = "Missed Dose Reminder"
            message = f"You missed your {medication_name} dose. Please take it as soon as possible."
            priority = "normal"
        elif missed_count <= 3:
            title = "Multiple Missed Doses"
            message = f"You have missed {missed_count} doses of {medication_name}. Please contact your doctor if this continues."
            priority = "high"
        else:
            title = "Critical: Multiple Missed Doses"
            message = f"Alert: You have missed {missed_count} doses. Your caretaker and doctor have been notified."
            priority = "urgent"
        
        return self.create_notification(
            user_id=user_id,
            title=title,
            message=message,
            notification_type="alert",
            priority=priority
        )
    
    def send_risk_escalation(self, user_id: int, risk_level: RiskLevel, caretaker_id: Optional[int] = None):
        """Send escalation notification based on risk level"""
        user = self.db.query(User).filter(User.id == user_id).first()
        
        if risk_level == RiskLevel.MEDIUM:
            title = "Medium Risk Alert"
            message = f"Patient {user.full_name} has medium adherence risk. Please monitor closely."
            priority = "high"
        elif risk_level == RiskLevel.HIGH:
            title = "High Risk Alert - Immediate Attention Required"
            message = f"Patient {user.full_name} has high adherence risk. Immediate intervention recommended."
            priority = "urgent"
        else:
            return None
        
        # Notify patient
        self.create_notification(
            user_id=user_id,
            title=title,
            message=message,
            notification_type="escalation",
            priority=priority
        )
        
        # Notify caretaker if connected
        if caretaker_id:
            self.create_notification(
                user_id=caretaker_id,
                title=title,
                message=message,
                notification_type="escalation",
                priority=priority
            )
        
        return True
    
    def send_sms_notification(self, phone_number: str, message: str) -> bool:
        """Send SMS notification via Twilio"""
        if not settings.twilio_account_sid or not settings.twilio_auth_token:
            print(f"SMS not configured. Would send to {phone_number}: {message}")
            return False
        
        try:
            from twilio.rest import Client
            client = Client(settings.twilio_account_sid, settings.twilio_auth_token)
            
            client.messages.create(
                body=message,
                from_=settings.twilio_phone_number,
                to=phone_number
            )
            return True
        except Exception as e:
            print(f"SMS sending failed: {e}")
            return False
    
    def get_user_notifications(self, user_id: int, unread_only: bool = False) -> List[Notification]:
        """Get notifications for a user"""
        query = self.db.query(Notification).filter(Notification.user_id == user_id)
        
        if unread_only:
            query = query.filter(Notification.is_read == False)
        
        return query.order_by(Notification.created_at.desc()).all()
    
    def mark_as_read(self, notification_id: int, user_id: int) -> bool:
        """Mark notification as read"""
        notification = self.db.query(Notification).filter(
            Notification.id == notification_id,
            Notification.user_id == user_id
        ).first()
        
        if notification:
            notification.is_read = True
            self.db.commit()
            return True
        return False

