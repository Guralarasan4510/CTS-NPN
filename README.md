# 🏥 Medication Adherence Prediction Platform

A production-ready AI-powered platform that predicts medication non-adherence, guides patients, and alerts caretakers and doctors using Explainable AI.

## 🎯 Features

- **Multi-Role System**: Patient, Caretaker, Doctor with role-based access
- **ID Verification**: Government ID upload and verification
- **Medical Report Processing**: OCR + NLP for automatic data extraction
- **ML Predictions**: Multiple models (Logistic Regression, Random Forest, XGBoost, LSTM)
- **Explainable AI**: SHAP-based feature importance explanations
- **Smart Notifications**: Adaptive reminders with escalation logic
- **Gamification**: Streaks, badges, and adherence scores
- **Real-time Dashboards**: For all user roles

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- PostgreSQL (or SQLite for development)
- Tesseract OCR installed

### Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Download spaCy model
python -m spacy download en_core_web_sm

# Set up environment variables
cp .env.example .env
# Edit .env with your configuration

# Initialize database
python -m app.db.init_db

# Run migrations
alembic upgrade head

# Start backend server
uvicorn app.main:app --reload --port 8000

# Start frontend (in another terminal)
streamlit run frontend/main.py
```

## 📁 Project Structure

```
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI application
│   ├── config.py               # Configuration
│   ├── db/
│   │   ├── __init__.py
│   │   ├── database.py         # Database connection
│   │   ├── models.py           # SQLAlchemy models
│   │   └── init_db.py          # Database initialization
│   ├── api/
│   │   ├── __init__.py
│   │   ├── auth.py             # Authentication endpoints
│   │   ├── patients.py         # Patient endpoints
│   │   ├── caretakers.py       # Caretaker endpoints
│   │   ├── doctors.py          # Doctor endpoints
│   │   ├── reports.py          # Medical report endpoints
│   │   ├── medications.py      # Medication endpoints
│   │   ├── adherence.py        # Adherence tracking
│   │   └── ml.py               # ML prediction endpoints
│   ├── core/
│   │   ├── __init__.py
│   │   ├── security.py         # JWT & password hashing
│   │   ├── permissions.py      # Role-based access control
│   │   └── ocr_processor.py    # OCR & NLP processing
│   ├── ml/
│   │   ├── __init__.py
│   │   ├── models.py           # ML model definitions
│   │   ├── train.py            # Training pipeline
│   │   ├── predict.py          # Prediction pipeline
│   │   ├── shap_explainer.py   # SHAP explanations
│   │   └── features.py         # Feature engineering
│   ├── services/
│   │   ├── __init__.py
│   │   ├── notification.py     # Notification service
│   │   ├── gamification.py     # Gamification logic
│   │   └── reminder.py         # Adaptive reminder engine
│   └── utils/
│       ├── __init__.py
│       └── validators.py       # Input validators
├── frontend/
│   ├── main.py                 # Streamlit main app
│   ├── pages/
│   │   ├── patient_dashboard.py
│   │   ├── caretaker_dashboard.py
│   │   └── doctor_dashboard.py
│   └── components/
│       ├── charts.py
│       └── forms.py
├── data/
│   ├── models/                 # Trained ML models
│   └── training/               # Training data
├── tests/
├── alembic/                    # Database migrations
├── docker-compose.yml
├── Dockerfile
└── requirements.txt
```

## 🔐 Environment Variables

Create a `.env` file in the root directory (see `.env.example` for template):

```env
# Database
DATABASE_URL=postgresql://user:password@localhost/medication_db
# or for SQLite: sqlite:///./medication.db

# JWT
SECRET_KEY=your-secret-key-here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Twilio (for SMS)
TWILIO_ACCOUNT_SID=your-account-sid
TWILIO_AUTH_TOKEN=your-auth-token
TWILIO_PHONE_NUMBER=your-phone-number

# Firebase (for push notifications)
FIREBASE_CREDENTIALS_PATH=path/to/firebase-credentials.json

# OCR
TESSERACT_CMD=/usr/bin/tesseract  # Path to tesseract executable
```

## 🧪 Testing

```bash
pytest tests/
```

## 📊 ML Models

The platform uses multiple models:
- **Logistic Regression**: Baseline model
- **Random Forest**: Ensemble method
- **XGBoost**: Primary production model
- **LSTM**: Time-series analysis for advanced predictions

## 🔍 Explainable AI

SHAP values are used to explain:
- Why a patient is high-risk
- Which features contribute most to non-adherence
- Feature importance visualizations

## 📱 API Documentation

Once the server is running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 🐳 Docker Deployment

```bash
docker-compose up -d
```

## 📄 License

MIT License

## 👥 Contributors

Built with ❤️ for better healthcare outcomes

