"""
Feature engineering for medication adherence prediction
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List
from sqlalchemy.orm import Session
from app.db.models import User, Medication, AdherenceLog, AdherenceStatus, Gamification


class FeatureEngineer:
    """Engineer features for ML models"""
    
    @staticmethod
    def calculate_features(user_id: int, db: Session) -> Dict:
        """Calculate all features for a user"""
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return {}
        
        # Get user data
        medications = db.query(Medication).filter(
            Medication.user_id == user_id,
            Medication.is_active == True
        ).all()
        
        adherence_logs = db.query(AdherenceLog).filter(
            AdherenceLog.user_id == user_id
        ).order_by(AdherenceLog.scheduled_time.desc()).all()
        
        gamification = db.query(Gamification).filter(
            Gamification.user_id == user_id
        ).first()
        
        # Basic features
        features = {
            "age": user.age or 0,
            "num_medications": len(medications),
            "total_doses_per_day": sum(med.times_per_day for med in medications),
        }
        
        # Medication complexity
        if medications:
            features["avg_dosage_frequency"] = np.mean([med.times_per_day for med in medications])
            features["max_dosage_frequency"] = max([med.times_per_day for med in medications])
        else:
            features["avg_dosage_frequency"] = 0
            features["max_dosage_frequency"] = 0
        
        # Adherence history features
        if adherence_logs:
            # Last 30 days
            thirty_days_ago = datetime.now() - timedelta(days=30)
            recent_logs = [log for log in adherence_logs if log.scheduled_time >= thirty_days_ago]
            
            if recent_logs:
                total_scheduled = len(recent_logs)
                taken_count = sum(1 for log in recent_logs if log.status == AdherenceStatus.TAKEN)
                missed_count = sum(1 for log in recent_logs if log.status == AdherenceStatus.MISSED)
                
                features["adherence_rate_30d"] = taken_count / total_scheduled if total_scheduled > 0 else 0
                features["missed_count_30d"] = missed_count
                features["taken_count_30d"] = taken_count
                
                # Evening dose miss rate
                evening_logs = [log for log in recent_logs 
                              if log.scheduled_time.hour >= 18]
                if evening_logs:
                    evening_missed = sum(1 for log in evening_logs if log.status == AdherenceStatus.MISSED)
                    features["evening_miss_rate"] = evening_missed / len(evening_logs)
                else:
                    features["evening_miss_rate"] = 0
                
                # Time gaps between doses
                if len(recent_logs) > 1:
                    taken_logs = [log for log in recent_logs if log.status == AdherenceStatus.TAKEN]
                    if len(taken_logs) > 1:
                        time_gaps = []
                        for i in range(1, len(taken_logs)):
                            gap = (taken_logs[i-1].scheduled_time - taken_logs[i].scheduled_time).total_seconds() / 3600
                            time_gaps.append(gap)
                        features["avg_time_gap_hours"] = np.mean(time_gaps) if time_gaps else 0
                        features["max_time_gap_hours"] = max(time_gaps) if time_gaps else 0
                    else:
                        features["avg_time_gap_hours"] = 0
                        features["max_time_gap_hours"] = 0
                else:
                    features["avg_time_gap_hours"] = 0
                    features["max_time_gap_hours"] = 0
                
                # Consistency (variance in adherence)
                daily_adherence = {}
                for log in recent_logs:
                    date_key = log.scheduled_time.date()
                    if date_key not in daily_adherence:
                        daily_adherence[date_key] = {"scheduled": 0, "taken": 0}
                    daily_adherence[date_key]["scheduled"] += 1
                    if log.status == AdherenceStatus.TAKEN:
                        daily_adherence[date_key]["taken"] += 1
                
                if daily_adherence:
                    daily_rates = [d["taken"] / d["scheduled"] if d["scheduled"] > 0 else 0 
                                 for d in daily_adherence.values()]
                    features["adherence_consistency"] = 1 - np.std(daily_rates) if len(daily_rates) > 1 else 0
                else:
                    features["adherence_consistency"] = 0
            else:
                features["adherence_rate_30d"] = 0
                features["missed_count_30d"] = 0
                features["taken_count_30d"] = 0
                features["evening_miss_rate"] = 0
                features["avg_time_gap_hours"] = 0
                features["max_time_gap_hours"] = 0
                features["adherence_consistency"] = 0
        else:
            features["adherence_rate_30d"] = 0
            features["missed_count_30d"] = 0
            features["taken_count_30d"] = 0
            features["evening_miss_rate"] = 0
            features["avg_time_gap_hours"] = 0
            features["max_time_gap_hours"] = 0
            features["adherence_consistency"] = 0
        
        # Gamification features
        if gamification:
            features["current_streak"] = gamification.current_streak
            features["adherence_score"] = gamification.adherence_score
            features["total_doses_taken"] = gamification.total_doses_taken
            features["total_doses_missed"] = gamification.total_doses_missed
        else:
            features["current_streak"] = 0
            features["adherence_score"] = 0
            features["total_doses_taken"] = 0
            features["total_doses_missed"] = 0
        
        # App interaction (simplified - can be enhanced)
        features["app_interaction_frequency"] = len(adherence_logs) / 30 if adherence_logs else 0
        
        # Side effects
        side_effects_count = sum(1 for log in adherence_logs if log.side_effects_reported)
        features["side_effects_reported"] = side_effects_count
        
        # Disease type (encoded)
        disease_encoding = {
            "diabetes": 1,
            "hypertension": 2,
            "asthma": 3,
            "heart disease": 4,
            None: 0
        }
        features["disease_encoded"] = disease_encoding.get(user.medical_reports[0].disease.lower() if user.medical_reports and user.medical_reports[0].disease else None, 0)
        
        return features
    
    @staticmethod
    def features_to_dataframe(features: Dict) -> pd.DataFrame:
        """Convert features dict to DataFrame"""
        return pd.DataFrame([features])
    
    @staticmethod
    def get_feature_names() -> List[str]:
        """Get list of feature names"""
        return [
            "age",
            "num_medications",
            "total_doses_per_day",
            "avg_dosage_frequency",
            "max_dosage_frequency",
            "adherence_rate_30d",
            "missed_count_30d",
            "taken_count_30d",
            "evening_miss_rate",
            "avg_time_gap_hours",
            "max_time_gap_hours",
            "adherence_consistency",
            "current_streak",
            "adherence_score",
            "total_doses_taken",
            "total_doses_missed",
            "app_interaction_frequency",
            "side_effects_reported",
            "disease_encoded"
        ]

