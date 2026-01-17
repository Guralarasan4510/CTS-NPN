"""
Adaptive reminder engine
"""
from sqlalchemy.orm import Session
from app.db.models import User, Medication, AdherenceLog, AdherenceStatus, RiskLevel, MLPrediction
from app.services.notification import NotificationService
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import numpy as np


class AdaptiveReminderEngine:
    """Adaptive reminder system that learns optimal reminder times"""
    
    def __init__(self, db: Session):
        self.db = db
        self.notification_service = NotificationService(db)
    
    def get_optimal_reminder_time(self, user_id: int, medication_id: int) -> Optional[datetime]:
        """Get optimal reminder time based on past behavior"""
        # Get past adherence logs for this medication
        logs = self.db.query(AdherenceLog).filter(
            AdherenceLog.user_id == user_id,
            AdherenceLog.medication_id == medication_id,
            AdherenceLog.status == AdherenceStatus.TAKEN
        ).order_by(AdherenceLog.scheduled_time.desc()).limit(30).all()
        
        if not logs:
            # No history, use scheduled time
            medication = self.db.query(Medication).filter(Medication.id == medication_id).first()
            if medication and medication.scheduled_times:
                # Use first scheduled time
                time_str = medication.scheduled_times[0]
                hour, minute = map(int, time_str.split(":"))
                return datetime.now().replace(hour=hour, minute=minute, second=0, microsecond=0)
            return None
        
        # Calculate average time when user actually takes medication
        taken_times = [log.taken_at.hour * 60 + log.taken_at.minute for log in logs if log.taken_at]
        
        if taken_times:
            avg_minutes = int(np.mean(taken_times))
            optimal_hour = avg_minutes // 60
            optimal_minute = avg_minutes % 60
            
            # Remind 15 minutes before optimal time
            reminder_minutes = avg_minutes - 15
            if reminder_minutes < 0:
                reminder_minutes += 24 * 60
            
            reminder_hour = reminder_minutes // 60
            reminder_minute = reminder_minutes % 60
            
            return datetime.now().replace(hour=reminder_hour, minute=reminder_minute, second=0, microsecond=0)
        
        return None
    
    def should_send_reminder(self, user_id: int, medication_id: int, scheduled_time: datetime) -> bool:
        """Determine if reminder should be sent"""
        # Check if already taken
        today_logs = self.db.query(AdherenceLog).filter(
            AdherenceLog.user_id == user_id,
            AdherenceLog.medication_id == medication_id,
            AdherenceLog.scheduled_time >= datetime.now().replace(hour=0, minute=0, second=0),
            AdherenceLog.status == AdherenceStatus.TAKEN
        ).first()
        
        if today_logs:
            return False  # Already taken
        
        # Check risk level
        latest_prediction = self.db.query(MLPrediction).filter(
            MLPrediction.user_id == user_id
        ).order_by(MLPrediction.prediction_date.desc()).first()
        
        if latest_prediction:
            if latest_prediction.risk_level == RiskLevel.HIGH:
                return True  # Always remind high-risk patients
            elif latest_prediction.risk_level == RiskLevel.MEDIUM:
                # Remind if within 1 hour of scheduled time
                time_diff = abs((scheduled_time - datetime.now()).total_seconds() / 3600)
                return time_diff <= 1
            else:
                # Low risk - remind only at scheduled time
                time_diff = abs((scheduled_time - datetime.now()).total_seconds() / 60)
                return time_diff <= 15
        
        return True  # Default: send reminder
    
    def generate_reminders(self, user_id: int) -> List[Dict]:
        """Generate reminders for all active medications"""
        medications = self.db.query(Medication).filter(
            Medication.user_id == user_id,
            Medication.is_active == True
        ).all()
        
        reminders = []
        
        for medication in medications:
            for time_str in medication.scheduled_times:
                hour, minute = map(int, time_str.split(":"))
                scheduled_time = datetime.now().replace(hour=hour, minute=minute, second=0, microsecond=0)
                
                # If scheduled time has passed today, schedule for tomorrow
                if scheduled_time < datetime.now():
                    scheduled_time += timedelta(days=1)
                
                if self.should_send_reminder(user_id, medication.id, scheduled_time):
                    optimal_time = self.get_optimal_reminder_time(user_id, medication.id)
                    
                    reminder_time = optimal_time if optimal_time else scheduled_time
                    
                    # Send reminder
                    self.notification_service.send_medication_reminder(
                        user_id, medication.name, reminder_time
                    )
                    
                    reminders.append({
                        "medication_id": medication.id,
                        "medication_name": medication.name,
                        "scheduled_time": scheduled_time.isoformat(),
                        "reminder_time": reminder_time.isoformat() if reminder_time else None
                    })
        
        return reminders
    
    def check_missed_doses(self, user_id: int):
        """Check for missed doses and send alerts"""
        # Get medications
        medications = self.db.query(Medication).filter(
            Medication.user_id == user_id,
            Medication.is_active == True
        ).all()
        
        for medication in medications:
            # Check last 7 days
            seven_days_ago = datetime.now() - timedelta(days=7)
            
            missed_logs = self.db.query(AdherenceLog).filter(
                AdherenceLog.user_id == user_id,
                AdherenceLog.medication_id == medication.id,
                AdherenceLog.status == AdherenceStatus.MISSED,
                AdherenceLog.scheduled_time >= seven_days_ago
            ).all()
            
            missed_count = len(missed_logs)
            
            if missed_count > 0:
                self.notification_service.send_missed_dose_alert(
                    user_id, medication.name, missed_count
                )

