"""
ML model definitions and training
"""
import pandas as pd
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, roc_auc_score, confusion_matrix
import xgboost as xgb
import joblib
import os
from typing import Dict, Tuple, Optional
import tensorflow as tf
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout
from tensorflow.keras.optimizers import Adam


class AdherencePredictor:
    """ML models for medication adherence prediction"""
    
    def __init__(self, model_dir: str = "data/models"):
        self.model_dir = model_dir
        os.makedirs(model_dir, exist_ok=True)
        self.models = {}
        self.feature_names = None
    
    def generate_synthetic_data(self, n_samples: int = 1000) -> Tuple[pd.DataFrame, np.ndarray]:
        """Generate synthetic training data (for demonstration)"""
        np.random.seed(42)
        
        data = {
            "age": np.random.randint(18, 80, n_samples),
            "num_medications": np.random.randint(1, 5, n_samples),
            "total_doses_per_day": np.random.randint(1, 8, n_samples),
            "avg_dosage_frequency": np.random.uniform(1, 3, n_samples),
            "max_dosage_frequency": np.random.uniform(1, 4, n_samples),
            "adherence_rate_30d": np.random.uniform(0, 1, n_samples),
            "missed_count_30d": np.random.randint(0, 30, n_samples),
            "taken_count_30d": np.random.randint(0, 60, n_samples),
            "evening_miss_rate": np.random.uniform(0, 1, n_samples),
            "avg_time_gap_hours": np.random.uniform(8, 24, n_samples),
            "max_time_gap_hours": np.random.uniform(12, 48, n_samples),
            "adherence_consistency": np.random.uniform(0, 1, n_samples),
            "current_streak": np.random.randint(0, 30, n_samples),
            "adherence_score": np.random.uniform(0, 100, n_samples),
            "total_doses_taken": np.random.randint(0, 200, n_samples),
            "total_doses_missed": np.random.randint(0, 50, n_samples),
            "app_interaction_frequency": np.random.uniform(0, 5, n_samples),
            "side_effects_reported": np.random.randint(0, 5, n_samples),
            "disease_encoded": np.random.randint(0, 5, n_samples),
        }
        
        df = pd.DataFrame(data)
        
        # Create target variable (non-adherence risk)
        # Higher risk if: low adherence rate, high missed count, high evening miss rate, low consistency
        risk_score = (
            (1 - df["adherence_rate_30d"]) * 0.3 +
            (df["missed_count_30d"] / 30) * 0.2 +
            df["evening_miss_rate"] * 0.2 +
            (1 - df["adherence_consistency"]) * 0.15 +
            (df["num_medications"] / 5) * 0.1 +
            (df["age"] > 65) * 0.05
        )
        
        # Binary classification: 1 = high risk, 0 = low risk
        y = (risk_score > 0.5).astype(int)
        
        return df, y
    
    def train_logistic_regression(self, X: pd.DataFrame, y: np.ndarray) -> Dict:
        """Train Logistic Regression model"""
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        
        model = LogisticRegression(random_state=42, max_iter=1000)
        model.fit(X_train, y_train)
        
        y_pred = model.predict(X_test)
        y_pred_proba = model.predict_proba(X_test)[:, 1]
        
        metrics = {
            "accuracy": accuracy_score(y_test, y_pred),
            "precision": precision_score(y_test, y_pred, zero_division=0),
            "recall": recall_score(y_test, y_pred, zero_division=0),
            "roc_auc": roc_auc_score(y_test, y_pred_proba),
            "confusion_matrix": confusion_matrix(y_test, y_pred).tolist()
        }
        
        self.models["logistic_regression"] = model
        joblib.dump(model, os.path.join(self.model_dir, "logistic_regression.pkl"))
        
        return metrics
    
    def train_random_forest(self, X: pd.DataFrame, y: np.ndarray) -> Dict:
        """Train Random Forest model"""
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        
        model = RandomForestClassifier(n_estimators=100, random_state=42, max_depth=10)
        model.fit(X_train, y_train)
        
        y_pred = model.predict(X_test)
        y_pred_proba = model.predict_proba(X_test)[:, 1]
        
        metrics = {
            "accuracy": accuracy_score(y_test, y_pred),
            "precision": precision_score(y_test, y_pred, zero_division=0),
            "recall": recall_score(y_test, y_pred, zero_division=0),
            "roc_auc": roc_auc_score(y_test, y_pred_proba),
            "confusion_matrix": confusion_matrix(y_test, y_pred).tolist()
        }
        
        self.models["random_forest"] = model
        joblib.dump(model, os.path.join(self.model_dir, "random_forest.pkl"))
        
        return metrics
    
    def train_xgboost(self, X: pd.DataFrame, y: np.ndarray) -> Dict:
        """Train XGBoost model (primary production model)"""
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        
        model = xgb.XGBClassifier(
            n_estimators=100,
            max_depth=6,
            learning_rate=0.1,
            random_state=42
        )
        model.fit(X_train, y_train)
        
        y_pred = model.predict(X_test)
        y_pred_proba = model.predict_proba(X_test)[:, 1]
        
        metrics = {
            "accuracy": accuracy_score(y_test, y_pred),
            "precision": precision_score(y_test, y_pred, zero_division=0),
            "recall": recall_score(y_test, y_pred, zero_division=0),
            "roc_auc": roc_auc_score(y_test, y_pred_proba),
            "confusion_matrix": confusion_matrix(y_test, y_pred).tolist()
        }
        
        self.models["xgboost"] = model
        joblib.dump(model, os.path.join(self.model_dir, "xgboost.pkl"))
        
        return metrics
    
    def train_lstm(self, X: pd.DataFrame, y: np.ndarray) -> Dict:
        """Train LSTM model for time-series analysis"""
        # Reshape data for LSTM (samples, timesteps, features)
        # For simplicity, we'll use a sliding window approach
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        
        # Normalize features
        from sklearn.preprocessing import StandardScaler
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)
        
        # Reshape for LSTM: (samples, timesteps=1, features)
        X_train_reshaped = X_train_scaled.reshape(X_train_scaled.shape[0], 1, X_train_scaled.shape[1])
        X_test_reshaped = X_test_scaled.reshape(X_test_scaled.shape[0], 1, X_test_scaled.shape[1])
        
        # Build LSTM model
        model = Sequential([
            LSTM(50, activation='relu', input_shape=(1, X_train_scaled.shape[1])),
            Dropout(0.2),
            Dense(25, activation='relu'),
            Dropout(0.2),
            Dense(1, activation='sigmoid')
        ])
        
        model.compile(optimizer=Adam(learning_rate=0.001), loss='binary_crossentropy', metrics=['accuracy'])
        
        # Train
        history = model.fit(
            X_train_reshaped, y_train,
            epochs=50,
            batch_size=32,
            validation_split=0.2,
            verbose=0
        )
        
        # Evaluate
        y_pred_proba = model.predict(X_test_reshaped, verbose=0)
        y_pred = (y_pred_proba > 0.5).astype(int).flatten()
        
        metrics = {
            "accuracy": accuracy_score(y_test, y_pred),
            "precision": precision_score(y_test, y_pred, zero_division=0),
            "recall": recall_score(y_test, y_pred, zero_division=0),
            "roc_auc": roc_auc_score(y_test, y_pred_proba.flatten()),
            "confusion_matrix": confusion_matrix(y_test, y_pred).tolist()
        }
        
        self.models["lstm"] = model
        self.models["lstm_scaler"] = scaler
        model.save(os.path.join(self.model_dir, "lstm.h5"))
        joblib.dump(scaler, os.path.join(self.model_dir, "lstm_scaler.pkl"))
        
        return metrics
    
    def train_all_models(self) -> Dict:
        """Train all models"""
        print("Generating synthetic training data...")
        X, y = self.generate_synthetic_data(n_samples=2000)
        self.feature_names = X.columns.tolist()
        
        print("Training Logistic Regression...")
        lr_metrics = self.train_logistic_regression(X, y)
        
        print("Training Random Forest...")
        rf_metrics = self.train_random_forest(X, y)
        
        print("Training XGBoost...")
        xgb_metrics = self.train_xgboost(X, y)
        
        print("Training LSTM...")
        lstm_metrics = self.train_lstm(X, y)
        
        return {
            "logistic_regression": lr_metrics,
            "random_forest": rf_metrics,
            "xgboost": xgb_metrics,
            "lstm": lstm_metrics
        }
    
    def load_model(self, model_name: str):
        """Load a trained model"""
        if model_name == "lstm":
            model_path = os.path.join(self.model_dir, "lstm.h5")
            if os.path.exists(model_path):
                self.models["lstm"] = tf.keras.models.load_model(model_path)
                scaler_path = os.path.join(self.model_dir, "lstm_scaler.pkl")
                if os.path.exists(scaler_path):
                    self.models["lstm_scaler"] = joblib.load(scaler_path)
        else:
            model_path = os.path.join(self.model_dir, f"{model_name}.pkl")
            if os.path.exists(model_path):
                self.models[model_name] = joblib.load(model_path)
    
    def predict(self, features: pd.DataFrame, model_name: str = "xgboost") -> Tuple[float, str]:
        """Predict adherence risk"""
        # Load model if not already loaded
        if model_name not in self.models:
            self.load_model(model_name)
        
        if model_name not in self.models:
            raise ValueError(f"Model {model_name} not found. Please train models first.")
        
        model = self.models[model_name]
        
        if model_name == "lstm":
            # LSTM requires scaling and reshaping
            scaler = self.models.get("lstm_scaler")
            if scaler:
                features_scaled = scaler.transform(features)
                features_reshaped = features_scaled.reshape(1, 1, features_scaled.shape[1])
                proba = model.predict(features_reshaped, verbose=0)[0][0]
            else:
                raise ValueError("LSTM scaler not found")
        else:
            proba = model.predict_proba(features)[0][1]
        
        # Convert probability to risk level
        if proba < 0.3:
            risk_level = "low"
        elif proba < 0.7:
            risk_level = "medium"
        else:
            risk_level = "high"
        
        return proba, risk_level

