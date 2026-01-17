# Quick Start Guide

## Prerequisites

- Python 3.10 or higher
- PostgreSQL (optional, SQLite works for development)
- Tesseract OCR installed
  - Windows: Download from [GitHub](https://github.com/UB-Mannheim/tesseract/wiki)
  - Linux: `sudo apt-get install tesseract-ocr`
  - macOS: `brew install tesseract`

## Installation Steps

### 1. Clone and Navigate
```bash
cd "CTS NPN"
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Download spaCy Model
```bash
python -m spacy download en_core_web_sm
```

### 4. Configure Environment
Create a `.env` file in the root directory:
```env
DATABASE_URL=sqlite:///./medication.db
SECRET_KEY=your-secret-key-here
DEBUG=True
```

### 5. Initialize Database
```bash
python -m app.db.init_db
```

### 6. Train ML Models
```bash
python -m app.ml.train
```

This will train all models and save them to `data/models/`.

### 7. Start Backend Server
```bash
uvicorn app.main:app --reload --port 8000
```

The API will be available at: http://localhost:8000
API Documentation: http://localhost:8000/docs

### 8. Start Frontend (New Terminal)
```bash
streamlit run frontend/main.py
```

The frontend will be available at: http://localhost:8501

## Using Docker (Alternative)

### 1. Build and Start
```bash
docker-compose up -d
```

### 2. Initialize Database
```bash
docker-compose exec backend python -m app.db.init_db
```

### 3. Train Models
```bash
docker-compose exec backend python -m app.ml.train
```

## First Steps

1. **Register a Patient Account**
   - Go to the Streamlit frontend
   - Click "Register" tab
   - Fill in details and select "patient" role
   - Login with your credentials

2. **Upload Medical Report**
   - Navigate to "Reports" tab
   - Upload a PDF or image of medical report
   - System will extract medication information

3. **Add Medications**
   - Go to "Medications" tab
   - Add medications manually or from extracted report data

4. **Log Adherence**
   - Use "Medications" tab to mark medicines as Taken/Missed
   - View adherence statistics in "Overview" tab

5. **Connect Caretaker/Doctor**
   - Register a caretaker or doctor account
   - Use "Connect Patient" feature with patient's unique ID

## API Testing

Use the Swagger UI at http://localhost:8000/docs to test API endpoints directly.

### Example: Register User
```bash
curl -X POST "http://localhost:8000/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "patient@example.com",
    "username": "patient1",
    "password": "password123",
    "full_name": "John Doe",
    "role": "patient"
  }'
```

### Example: Login
```bash
curl -X POST "http://localhost:8000/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=patient1&password=password123"
```

## Troubleshooting

### Tesseract Not Found
- Windows: Add Tesseract to PATH or set `TESSERACT_CMD` in `.env`
- Linux/Mac: Ensure Tesseract is installed and in PATH

### Database Errors
- Check database URL in `.env`
- For SQLite, ensure write permissions
- For PostgreSQL, ensure database exists and credentials are correct

### Model Training Fails
- Ensure all dependencies are installed
- Check disk space (models can be large)
- Models will be saved to `data/models/`

### Port Already in Use
- Change port in uvicorn command: `--port 8001`
- Or stop the process using the port

## Production Deployment

1. Set strong `SECRET_KEY` in `.env`
2. Use PostgreSQL instead of SQLite
3. Configure proper CORS origins
4. Set up SSL/TLS
5. Use environment variables for sensitive data
6. Enable logging and monitoring
7. Set up backup for database

## Support

For issues or questions, check:
- README.md for detailed documentation
- ARCHITECTURE.md for system design
- API docs at /docs endpoint

