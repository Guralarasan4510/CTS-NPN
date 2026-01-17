"""
Gamification service for streaks, badges, and scores
"""
from sqlalchemy.orm import Session
from app.db.models import Gamification, User, AdherenceLog, AdherenceStatus
from datetime import datetime, timedelta
from typing import List, Dict


class GamificationService:
    """Handle gamification features"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_or_create_gamification(self, user_id: int) -> Gamification:
        """Get or create gamification record for user"""
        gamification = self.db.query(Gamification).filter(
            Gamification.user_id == user_id
        ).first()
        
        if not gamification:
            gamification = Gamification(user_id=user_id)
            self.db.add(gamification)
            self.db.commit()
            self.db.refresh(gamification)
        
        return gamification
    
    def calculate_adherence_score(self, user_id: int) -> float:
        """Calculate adherence score (0-100)"""
        # Get last 30 days of adherence
        thirty_days_ago = datetime.now() - timedelta(days=30)
        logs = self.db.query(AdherenceLog).filter(
            AdherenceLog.user_id == user_id,
            AdherenceLog.scheduled_time >= thirty_days_ago
        ).all()
        
        if not logs:
            return 0.0
        
        total_scheduled = len(logs)
        taken_count = sum(1 for log in logs if log.status == AdherenceStatus.TAKEN)
        
        base_score = (taken_count / total_scheduled) * 100 if total_scheduled > 0 else 0
        
        # Bonus for streaks
        gamification = self.get_or_create_gamification(user_id)
        streak_bonus = min(gamification.current_streak * 0.5, 10)  # Max 10 points bonus
        
        final_score = min(base_score + streak_bonus, 100)
        return round(final_score, 2)
    
    def update_streak(self, user_id: int):
        """Update adherence streak"""
        gamification = self.get_or_create_gamification(user_id)
        
        # Get recent adherence logs
        today = datetime.now().date()
        yesterday = today - timedelta(days=1)
        
        # Check if taken today
        today_logs = self.db.query(AdherenceLog).filter(
            AdherenceLog.user_id == user_id,
            AdherenceLog.scheduled_time >= datetime.combine(today, datetime.min.time()),
            AdherenceLog.scheduled_time < datetime.combine(today + timedelta(days=1), datetime.min.time())
        ).all()
        
        taken_today = any(log.status == AdherenceStatus.TAKEN for log in today_logs)
        
        if taken_today:
            # Check if taken yesterday to continue streak
            yesterday_logs = self.db.query(AdherenceLog).filter(
                AdherenceLog.user_id == user_id,
                AdherenceLog.scheduled_time >= datetime.combine(yesterday, datetime.min.time()),
                AdherenceLog.scheduled_time < datetime.combine(today, datetime.min.time())
            ).all()
            
            taken_yesterday = any(log.status == AdherenceStatus.TAKEN for log in yesterday_logs)
            
            if taken_yesterday or gamification.current_streak == 0:
                gamification.current_streak += 1
            else:
                gamification.current_streak = 1
        else:
            # Check if streak should be reset
            if gamification.last_dose_date and gamification.last_dose_date.date() < yesterday:
                gamification.current_streak = 0
        
        # Update longest streak
        if gamification.current_streak > gamification.longest_streak:
            gamification.longest_streak = gamification.current_streak
        
        # Update last dose date
        if taken_today:
            gamification.last_dose_date = datetime.now()
        
        self.db.commit()
        self.db.refresh(gamification)
    
    def check_and_award_badges(self, user_id: int) -> List[str]:
        """Check and award badges"""
        gamification = self.get_or_create_gamification(user_id)
        new_badges = []
        
        # Calculate stats
        total_taken = gamification.total_doses_taken
        current_streak = gamification.current_streak
        adherence_score = gamification.adherence_score
        
        badges = gamification.badges if gamification.badges else []
        
        # Badge definitions
        badge_rules = [
            ("first_dose", "First Dose", lambda g: total_taken >= 1),
            ("week_warrior", "Week Warrior", lambda g: current_streak >= 7),
            ("month_master", "Month Master", lambda g: current_streak >= 30),
            ("century_club", "Century Club", lambda g: total_taken >= 100),
            ("perfect_week", "Perfect Week", lambda g: adherence_score >= 95 and current_streak >= 7),
            ("champion", "Champion", lambda g: adherence_score >= 98 and total_taken >= 50),
        ]
        
        for badge_id, badge_name, condition in badge_rules:
            if badge_id not in badges and condition(gamification):
                badges.append(badge_id)
                new_badges.append(badge_name)
        
        if new_badges:
            gamification.badges = badges
            self.db.commit()
        
        return new_badges
    
    def update_gamification_stats(self, user_id: int):
        """Update all gamification statistics"""
        gamification = self.get_or_create_gamification(user_id)
        
        # Update adherence score
        gamification.adherence_score = self.calculate_adherence_score(user_id)
        
        # Update streak
        self.update_streak(user_id)
        
        # Count total doses
        total_taken = self.db.query(AdherenceLog).filter(
            AdherenceLog.user_id == user_id,
            AdherenceLog.status == AdherenceStatus.TAKEN
        ).count()
        
        total_missed = self.db.query(AdherenceLog).filter(
            AdherenceLog.user_id == user_id,
            AdherenceLog.status == AdherenceStatus.MISSED
        ).count()
        
        gamification.total_doses_taken = total_taken
        gamification.total_doses_missed = total_missed
        
        self.db.commit()
        self.db.refresh(gamification)
        
        # Check for new badges
        new_badges = self.check_and_award_badges(user_id)
        
        return {
            "adherence_score": gamification.adherence_score,
            "current_streak": gamification.current_streak,
            "longest_streak": gamification.longest_streak,
            "total_doses_taken": gamification.total_doses_taken,
            "total_doses_missed": gamification.total_doses_missed,
            "badges": gamification.badges,
            "new_badges": new_badges
        }
    
    def get_leaderboard(self, limit: int = 10) -> List[Dict]:
        """Get leaderboard (anonymized)"""
        gamifications = self.db.query(Gamification).order_by(
            Gamification.adherence_score.desc()
        ).limit(limit).all()
        
        leaderboard = []
        for i, gam in enumerate(gamifications, 1):
            user = self.db.query(User).filter(User.id == gam.user_id).first()
            leaderboard.append({
                "rank": i,
                "patient_id": f"Patient-{gam.user_id}",  # Anonymized
                "adherence_score": gam.adherence_score,
                "current_streak": gam.current_streak,
                "badges_count": len(gam.badges) if gam.badges else 0
            })
        
        return leaderboard

