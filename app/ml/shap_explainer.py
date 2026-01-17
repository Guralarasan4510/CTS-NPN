"""
SHAP-based Explainable AI for adherence predictions
"""
import shap
import pandas as pd
import numpy as np
import joblib
import os
from typing import Dict, List
from app.ml.models import AdherencePredictor


class SHAPExplainer:
    """Generate SHAP explanations for predictions"""
    
    def __init__(self, model_dir: str = "data/models"):
        self.model_dir = model_dir
        self.explainers = {}
        self.feature_names = None
    
    def create_explainer(self, model_name: str, model, X_train: pd.DataFrame):
        """Create SHAP explainer for a model"""
        if model_name == "xgboost" or model_name == "random_forest":
            explainer = shap.TreeExplainer(model)
        elif model_name == "logistic_regression":
            explainer = shap.LinearExplainer(model, X_train)
        else:
            # For LSTM and other models, use KernelExplainer
            explainer = shap.KernelExplainer(model.predict_proba, X_train.sample(100))
        
        self.explainers[model_name] = explainer
        return explainer
    
    def explain_prediction(self, model_name: str, features: pd.DataFrame, model) -> Dict:
        """Generate SHAP explanation for a single prediction"""
        # Load or create explainer
        if model_name not in self.explainers:
            # For demonstration, we'll use a sample of training data
            # In production, you'd load actual training data
            predictor = AdherencePredictor()
            X_train, _ = predictor.generate_synthetic_data(n_samples=100)
            explainer = self.create_explainer(model_name, model, X_train)
        else:
            explainer = self.explainers[model_name]
        
        # Calculate SHAP values
        if model_name == "lstm":
            # For LSTM, we need to handle differently
            shap_values = explainer.shap_values(features, nsamples=100)
        else:
            shap_values = explainer.shap_values(features)
        
        # Get feature importance
        if isinstance(shap_values, list):
            shap_values = shap_values[1]  # For binary classification, use positive class
        
        # Create feature importance dictionary
        feature_importance = {}
        for i, feature_name in enumerate(features.columns):
            feature_importance[feature_name] = float(shap_values[0][i])
        
        # Sort by absolute importance
        sorted_importance = sorted(
            feature_importance.items(),
            key=lambda x: abs(x[1]),
            reverse=True
        )
        
        # Get top risk factors
        top_risk_factors = []
        for feature, value in sorted_importance[:5]:
            if value > 0:  # Positive SHAP value increases risk
                top_risk_factors.append({
                    "feature": feature,
                    "impact": float(value),
                    "description": self._get_feature_description(feature)
                })
        
        return {
            "feature_importance": feature_importance,
            "top_risk_factors": top_risk_factors,
            "shap_values": shap_values.tolist() if hasattr(shap_values, 'tolist') else shap_values
        }
    
    def _get_feature_description(self, feature: str) -> str:
        """Get human-readable description of a feature"""
        descriptions = {
            "adherence_rate_30d": "30-day adherence rate - lower values indicate higher risk",
            "evening_miss_rate": "Evening dose miss rate - higher values indicate higher risk",
            "missed_count_30d": "Number of missed doses in last 30 days",
            "adherence_consistency": "Consistency in taking medications - lower values indicate higher risk",
            "num_medications": "Number of medications - more medications can increase complexity",
            "avg_time_gap_hours": "Average time gap between doses - irregular gaps indicate risk",
            "current_streak": "Current adherence streak - lower streaks indicate risk",
            "age": "Patient age - older patients may have higher risk",
            "side_effects_reported": "Number of side effects reported - may affect adherence",
            "app_interaction_frequency": "Frequency of app usage - lower interaction may indicate disengagement"
        }
        return descriptions.get(feature, f"Feature: {feature}")
    
    def get_explanation_summary(self, explanation: Dict) -> str:
        """Generate human-readable explanation summary"""
        top_factors = explanation.get("top_risk_factors", [])
        
        if not top_factors:
            return "No significant risk factors identified."
        
        summary = "Key risk factors:\n"
        for i, factor in enumerate(top_factors[:3], 1):
            summary += f"{i}. {factor['feature']}: {factor['description']}\n"
        
        return summary



