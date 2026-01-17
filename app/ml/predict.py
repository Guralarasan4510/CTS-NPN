"""
Prediction pipeline for medication adherence
"""
import pandas as pd
from sqlalchemy.orm import Session
from app.ml.models import AdherencePredictor
from app.ml.features import FeatureEngineer
from app.ml.shap_explainer import SHAPExplainer
from app.db.models import MLPrediction, RiskLevel
from typing import Dict


class PredictionPipeline:
    """End-to-end prediction pipeline"""
    
    def __init__(self):
        self.predictor = AdherencePredictor()
        self.feature_engineer = FeatureEngineer()
        self.shap_explainer = SHAPExplainer()
        
        # Load models
        for model_name in ["logistic_regression", "random_forest", "xgboost"]:
            try:
                self.predictor.load_model(model_name)
            except:
                pass
    
    def predict_user_adherence(self, user_id: int, db: Session, model_name: str = "xgboost") -> Dict:
        """Predict adherence risk for a user"""
        # Calculate features
        features_dict = self.feature_engineer.calculate_features(user_id, db)
        features_df = self.feature_engineer.features_to_dataframe(features_dict)
        
        # Ensure all required features are present
        required_features = self.feature_engineer.get_feature_names()
        for feature in required_features:
            if feature not in features_df.columns:
                features_df[feature] = 0
        
        features_df = features_df[required_features]
        
        # Make prediction
        adherence_prob, risk_level = self.predictor.predict(features_df, model_name)
        
        # Get model for SHAP
        if model_name not in self.predictor.models:
            self.predictor.load_model(model_name)
        
        model = self.predictor.models.get(model_name)
        
        # Generate SHAP explanation
        explanation = {}
        if model:
            try:
                explanation = self.shap_explainer.explain_prediction(
                    model_name, features_df, model
                )
            except Exception as e:
                print(f"SHAP explanation failed: {e}")
                explanation = {"error": str(e)}
        
        # Save prediction to database
        prediction = MLPrediction(
            user_id=user_id,
            adherence_probability=adherence_prob,
            risk_level=RiskLevel(risk_level),
            model_used=model_name,
            feature_importance=explanation.get("feature_importance", {}),
            top_risk_factors=explanation.get("top_risk_factors", [])
        )
        db.add(prediction)
        db.commit()
        db.refresh(prediction)
        
        return {
            "prediction_id": prediction.id,
            "adherence_probability": adherence_prob,
            "risk_level": risk_level,
            "model_used": model_name,
            "features": features_dict,
            "explanation": explanation,
            "top_risk_factors": explanation.get("top_risk_factors", [])
        }

