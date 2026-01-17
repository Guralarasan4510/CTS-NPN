"""
Training script for ML models
"""
from app.ml.models import AdherencePredictor
import json


def train_models():
    """Train all ML models"""
    print("=" * 50)
    print("Training Medication Adherence Prediction Models")
    print("=" * 50)
    
    predictor = AdherencePredictor()
    metrics = predictor.train_all_models()
    
    print("\n" + "=" * 50)
    print("Training Results")
    print("=" * 50)
    
    for model_name, model_metrics in metrics.items():
        print(f"\n{model_name.upper()}:")
        print(f"  Accuracy: {model_metrics['accuracy']:.4f}")
        print(f"  Precision: {model_metrics['precision']:.4f}")
        print(f"  Recall: {model_metrics['recall']:.4f}")
        print(f"  ROC-AUC: {model_metrics['roc_auc']:.4f}")
    
    # Save metrics
    with open("data/models/training_metrics.json", "w") as f:
        json.dump(metrics, f, indent=2)
    
    print("\n" + "=" * 50)
    print("Models saved to data/models/")
    print("=" * 50)


if __name__ == "__main__":
    train_models()

