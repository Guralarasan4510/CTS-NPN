"""
Quick setup verification script
"""
import sys
import os

def check_imports():
    """Check if all required packages can be imported"""
    print("Checking Python packages...")
    required_packages = [
        "fastapi",
        "uvicorn",
        "sqlalchemy",
        "pandas",
        "numpy",
        "sklearn",
        "xgboost",
        "tensorflow",
        "shap",
        "streamlit",
        "pytesseract",
        "plotly"
    ]
    
    missing = []
    for package in required_packages:
        try:
            __import__(package)
            print(f"  ✓ {package}")
        except ImportError:
            print(f"  ✗ {package} - MISSING")
            missing.append(package)
    
    return missing

def check_directories():
    """Check if required directories exist"""
    print("\nChecking directories...")
    directories = [
        "app",
        "app/api",
        "app/core",
        "app/db",
        "app/ml",
        "app/services",
        "frontend"
    ]
    
    missing = []
    for directory in directories:
        if os.path.exists(directory):
            print(f"  ✓ {directory}/")
        else:
            print(f"  ✗ {directory}/ - MISSING")
            missing.append(directory)
    
    return missing

def check_files():
    """Check if key files exist"""
    print("\nChecking key files...")
    files = [
        "app/main.py",
        "app/config.py",
        "app/db/models.py",
        "app/ml/models.py",
        "frontend/main.py",
        "requirements.txt",
        "Dockerfile"
    ]
    
    missing = []
    for file in files:
        if os.path.exists(file):
            print(f"  ✓ {file}")
        else:
            print(f"  ✗ {file} - MISSING")
            missing.append(file)
    
    return missing

def main():
    """Main verification function"""
    print("=" * 50)
    print("Medication Adherence Platform - Setup Verification")
    print("=" * 50)
    
    missing_packages = check_imports()
    missing_dirs = check_directories()
    missing_files = check_files()
    
    print("\n" + "=" * 50)
    print("Summary")
    print("=" * 50)
    
    if not missing_packages and not missing_dirs and not missing_files:
        print("✓ All checks passed! Setup looks good.")
        print("\nNext steps:")
        print("1. Create .env file with your configuration")
        print("2. Run: python -m app.db.init_db")
        print("3. Run: python -m app.ml.train")
        print("4. Start backend: uvicorn app.main:app --reload")
        print("5. Start frontend: streamlit run frontend/main.py")
        return 0
    else:
        print("⚠ Some issues found:")
        if missing_packages:
            print(f"\nMissing packages ({len(missing_packages)}):")
            print("  Run: pip install -r requirements.txt")
        if missing_dirs:
            print(f"\nMissing directories ({len(missing_dirs)}):")
            print("  Check project structure")
        if missing_files:
            print(f"\nMissing files ({len(missing_files)}):")
            print("  Check project structure")
        return 1

if __name__ == "__main__":
    sys.exit(main())

