# System Architecture

## Overview

The Medication Adherence Prediction Platform is a full-stack AI-powered application designed to predict medication non-adherence and improve patient outcomes through intelligent reminders, gamification, and explainable AI.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                         Frontend Layer                           │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │   Patient    │  │  Caretaker   │  │    Doctor    │          │
│  │  Dashboard   │  │  Dashboard   │  │  Dashboard   │          │
│  └──────────────┘  └──────────────┘  └──────────────┘          │
│         │                  │                  │                  │
│         └──────────────────┼──────────────────┘                  │
│                            │                                     │
│                    ┌───────▼────────┐                            │
│                    │  Streamlit UI  │                            │
│                    └───────┬────────┘                            │
└────────────────────────────┼─────────────────────────────────────┘
                             │
                             │ HTTP/REST
                             │
┌────────────────────────────▼─────────────────────────────────────┐
│                      API Gateway Layer                            │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │              FastAPI Application                          │   │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐   │   │
│  │  │   Auth   │ │ Patients │ │ Reports  │ │    ML    │   │   │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘   │   │
│  └──────────────────────────────────────────────────────────┘   │
└────────────────────────────┬─────────────────────────────────────┘
                             │
        ┌────────────────────┼────────────────────┐
        │                    │                    │
┌───────▼────────┐  ┌────────▼────────┐  ┌───────▼────────┐
│  Business      │  │   ML Pipeline   │  │  Services      │
│  Logic         │  │                 │  │                │
│                │  │  ┌──────────┐  │  │  ┌──────────┐  │
│  - Permissions │  │  │ Features │  │  │  │ Notify   │  │
│  - Validation  │  │  │ Engineer │  │  │  │ Gamify   │  │
│  - OCR/NLP     │  │  │ Models   │  │  │  │ Reminder  │  │
│                │  │  │ SHAP     │  │  │  └──────────┘  │
│                │  │  └──────────┘  │  │                │
└────────────────┘  └────────────────┘  └────────────────┘
        │                    │                    │
        └────────────────────┼────────────────────┘
                             │
                    ┌────────▼────────┐
                    │   Database      │
                    │   PostgreSQL    │
                    │                 │
                    │  - Users        │
                    │  - Reports      │
                    │  - Medications  │
                    │  - Adherence    │
                    │  - Predictions  │
                    └─────────────────┘
```

## Component Details

### 1. Frontend Layer (Streamlit)

- **Patient Dashboard**: Medication tracking, adherence logging, report upload
- **Caretaker Dashboard**: Patient monitoring, alerts, risk indicators
- **Doctor Dashboard**: High-risk patient list, AI insights, predictions

### 2. API Layer (FastAPI)

**Authentication (`/auth`)**
- User registration and login
- JWT token management
- ID verification
- Patient-caretaker-doctor connections

**Patients (`/patients`)**
- Profile management
- Patient information retrieval

**Reports (`/reports`)**
- Medical report upload
- OCR/NLP processing
- Data extraction

**Medications (`/medications`)**
- Medication CRUD operations
- Schedule management

**Adherence (`/adherence`)**
- Log medication intake
- View adherence history
- Statistics and trends

**ML (`/ml`)**
- Generate predictions
- View prediction history
- SHAP explanations

**Caretakers (`/caretakers`)**
- Connected patients list
- Alerts and notifications

**Doctors (`/doctors`)**
- High-risk patient list
- Comprehensive risk assessment

### 3. ML Pipeline

**Feature Engineering**
- Age, medication count, dosage frequency
- Adherence rate (30-day)
- Evening miss rate
- Time gaps between doses
- Consistency metrics
- Gamification features

**Models**
1. **Logistic Regression**: Baseline model
2. **Random Forest**: Ensemble method
3. **XGBoost**: Primary production model
4. **LSTM**: Time-series analysis

**Explainable AI (SHAP)**
- Feature importance
- Risk factor identification
- Visual explanations

### 4. Services Layer

**Notification Service**
- In-app notifications
- SMS alerts (Twilio)
- Escalation logic

**Gamification Service**
- Adherence score calculation
- Streak tracking
- Badge system
- Leaderboard

**Reminder Engine**
- Adaptive reminder timing
- ML-based optimization
- Missed dose detection

### 5. Database Schema

**Core Tables**
- `users`: User accounts (patient, caretaker, doctor)
- `patient_connections`: Patient-caretaker-doctor relationships
- `medical_reports`: Uploaded reports and extracted data
- `medications`: Medication schedules
- `adherence_logs`: Medication intake tracking
- `ml_predictions`: ML model predictions
- `notifications`: Alert and reminder system
- `gamification`: Scores, streaks, badges

## Data Flow

### 1. Report Processing Flow
```
User Upload → OCR/NLP → Data Extraction → Database → Medication Creation
```

### 2. Prediction Flow
```
User Data → Feature Engineering → ML Models → Prediction → SHAP Explanation → Database
```

### 3. Adherence Tracking Flow
```
User Logs Intake → Adherence Log → Gamification Update → Notification Check → Alert if Needed
```

### 4. Reminder Flow
```
Scheduled Time → Adaptive Engine → Optimal Time Calculation → Notification → User Action
```

## Security

- JWT-based authentication
- Role-based access control (RBAC)
- Password hashing (bcrypt)
- Secure file uploads
- Patient data access verification

## Scalability

- Modular architecture
- RESTful API design
- Database indexing
- Model caching
- Async operations (where applicable)

## Deployment

- Docker containerization
- Docker Compose for local development
- PostgreSQL database
- Environment-based configuration
- Health check endpoints

## Future Enhancements

- Voice assistant integration
- WhatsApp notifications
- Mobile app (React Native)
- Real-time WebSocket updates
- Advanced time-series models
- Multi-language support

