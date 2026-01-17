"""
Main FastAPI application
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.api import auth, patients, reports, medications, adherence, ml, caretakers, doctors

app = FastAPI(
    title="Medication Adherence Prediction Platform",
    description="AI-powered platform for predicting and improving medication adherence",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router)
app.include_router(patients.router)
app.include_router(reports.router)
app.include_router(medications.router)
app.include_router(adherence.router)
app.include_router(ml.router)
app.include_router(caretakers.router)
app.include_router(doctors.router)


@app.get("/")
def root():
    """Root endpoint"""
    return {
        "message": "Medication Adherence Prediction Platform API",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health")
def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

