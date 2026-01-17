"""
Streamlit frontend for Medication Adherence Platform
"""
import streamlit as st
import requests
import json
from datetime import datetime, timedelta
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

# Configuration
API_BASE_URL = "http://localhost:8000"

# Page configuration
st.set_page_config(
    page_title="Medication Adherence Platform",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if "token" not in st.session_state:
    st.session_state.token = None
if "user" not in st.session_state:
    st.session_state.user = None
if "role" not in st.session_state:
    st.session_state.role = None


def get_headers():
    """Get request headers with authentication"""
    if st.session_state.token:
        return {"Authorization": f"Bearer {st.session_state.token}"}
    return {}


def login(username: str, password: str):
    """Login user"""
    try:
        response = requests.post(
            f"{API_BASE_URL}/auth/login",
            data={"username": username, "password": password},
            headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        if response.status_code == 200:
            data = response.json()
            st.session_state.token = data["access_token"]
            st.session_state.user = data["user"]
            st.session_state.role = data["user"]["role"]
            return True
        else:
            st.error("Login failed. Please check your credentials.")
            return False
    except Exception as e:
        st.error(f"Connection error: {str(e)}")
        return False


def register(email: str, username: str, password: str, full_name: str, role: str, phone: str = ""):
    """Register new user"""
    try:
        response = requests.post(
            f"{API_BASE_URL}/auth/register",
            json={
                "email": email,
                "username": username,
                "password": password,
                "full_name": full_name,
                "role": role,
                "phone_number": phone
            }
        )
        if response.status_code == 200:
            st.success("Registration successful! Please login.")
            return True
        else:
            st.error(f"Registration failed: {response.json().get('detail', 'Unknown error')}")
            return False
    except Exception as e:
        st.error(f"Connection error: {str(e)}")
        return False


def main():
    """Main application"""
    st.title("🏥 Medication Adherence Prediction Platform")
    
    # Sidebar for login/register
    with st.sidebar:
        st.header("Authentication")
        
        if st.session_state.token is None:
            tab1, tab2 = st.tabs(["Login", "Register"])
            
            with tab1:
                st.subheader("Login")
                username = st.text_input("Username", key="login_username")
                password = st.text_input("Password", type="password", key="login_password")
                
                if st.button("Login", type="primary"):
                    if login(username, password):
                        st.rerun()
            
            with tab2:
                st.subheader("Register")
                reg_email = st.text_input("Email", key="reg_email")
                reg_username = st.text_input("Username", key="reg_username")
                reg_password = st.text_input("Password", type="password", key="reg_password")
                reg_full_name = st.text_input("Full Name", key="reg_full_name")
                reg_phone = st.text_input("Phone Number", key="reg_phone")
                reg_role = st.selectbox("Role", ["patient", "caretaker", "doctor"], key="reg_role")
                
                if st.button("Register", type="primary"):
                    register(reg_email, reg_username, reg_password, reg_full_name, reg_role, reg_phone)
        else:
            st.success(f"Logged in as: {st.session_state.user['full_name']}")
            st.info(f"Role: {st.session_state.role.upper()}")
            
            if st.button("Logout"):
                st.session_state.token = None
                st.session_state.user = None
                st.session_state.role = None
                st.rerun()
    
    # Main content based on role
    if st.session_state.token is None:
        st.info("Please login or register to continue.")
        st.markdown("""
        ### Welcome to Medication Adherence Platform
        
        This platform helps:
        - **Patients**: Track medication adherence and receive reminders
        - **Caretakers**: Monitor patient adherence and receive alerts
        - **Doctors**: View high-risk patients and AI-powered insights
        
        Please login or register to get started.
        """)
    else:
        role = st.session_state.role
        
        if role == "patient":
            show_patient_dashboard()
        elif role == "caretaker":
            show_caretaker_dashboard()
        elif role == "doctor":
            show_doctor_dashboard()


def show_patient_dashboard():
    """Patient dashboard"""
    st.header("Patient Dashboard")
    
    tabs = st.tabs(["Overview", "Medications", "Adherence", "Reports", "Profile"])
    
    with tabs[0]:  # Overview
        st.subheader("Adherence Overview")
        
        # Get adherence stats
        try:
            response = requests.get(
                f"{API_BASE_URL}/adherence/stats",
                headers=get_headers()
            )
            if response.status_code == 200:
                stats = response.json()
                
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("Adherence Score", f"{stats['adherence_score']:.1f}%")
                with col2:
                    st.metric("Current Streak", f"{stats['current_streak']} days")
                with col3:
                    st.metric("30-Day Rate", f"{stats['adherence_rate_30d']:.1f}%")
                with col4:
                    st.metric("Total Taken", stats['total_doses_taken'])
                
                # Badges
                if stats.get('badges'):
                    st.subheader("🏆 Badges")
                    badges = stats['badges']
                    cols = st.columns(len(badges))
                    for i, badge in enumerate(badges):
                        with cols[i]:
                            st.info(f"Badge: {badge}")
                
                # Get ML prediction
                st.subheader("AI Risk Assessment")
                if st.button("Get Risk Prediction"):
                    user_id = st.session_state.user['id']
                    pred_response = requests.post(
                        f"{API_BASE_URL}/ml/predict/{user_id}",
                        headers=get_headers()
                    )
                    if pred_response.status_code == 200:
                        prediction = pred_response.json()
                        risk_level = prediction['risk_level']
                        prob = prediction['adherence_probability']
                        
                        if risk_level == "low":
                            st.success(f"✅ Low Risk (Probability: {prob:.2%})")
                        elif risk_level == "medium":
                            st.warning(f"⚠️ Medium Risk (Probability: {prob:.2%})")
                        else:
                            st.error(f"🔴 High Risk (Probability: {prob:.2%})")
                        
                        if prediction.get('top_risk_factors'):
                            st.subheader("Key Risk Factors")
                            for factor in prediction['top_risk_factors'][:3]:
                                st.write(f"- {factor['feature']}: {factor['description']}")
        except Exception as e:
            st.error(f"Error loading data: {str(e)}")
    
    with tabs[1]:  # Medications
        st.subheader("My Medications")
        
        try:
            response = requests.get(
                f"{API_BASE_URL}/medications/",
                headers=get_headers()
            )
            if response.status_code == 200:
                medications = response.json()
                
                if medications:
                    for med in medications:
                        with st.expander(f"💊 {med['name']} - {med['dosage']}"):
                            st.write(f"**Frequency:** {med['frequency']}")
                            st.write(f"**Times per day:** {med['times_per_day']}")
                            st.write(f"**Scheduled times:** {', '.join(med['scheduled_times'])}")
                            
                            # Quick log adherence
                            st.subheader("Log Adherence")
                            col1, col2 = st.columns(2)
                            with col1:
                                if st.button(f"✅ Taken", key=f"taken_{med['id']}"):
                                    log_adherence(med['id'], "taken")
                            with col2:
                                if st.button(f"❌ Missed", key=f"missed_{med['id']}"):
                                    log_adherence(med['id'], "missed")
                else:
                    st.info("No medications added yet.")
        except Exception as e:
            st.error(f"Error loading medications: {str(e)}")
    
    with tabs[2]:  # Adherence
        st.subheader("Adherence History")
        
        try:
            response = requests.get(
                f"{API_BASE_URL}/adherence/logs?days=30",
                headers=get_headers()
            )
            if response.status_code == 200:
                logs = response.json()
                
                if logs:
                    # Create chart
                    df = pd.DataFrame(logs)
                    df['date'] = pd.to_datetime(df['scheduled_time']).dt.date
                    df['status_num'] = df['status'].map({'taken': 1, 'missed': 0, 'pending': 0.5})
                    
                    daily_stats = df.groupby('date').agg({
                        'status_num': 'mean',
                        'status': lambda x: (x == 'taken').sum()
                    }).reset_index()
                    daily_stats.columns = ['date', 'adherence_rate', 'taken_count']
                    
                    fig = px.line(daily_stats, x='date', y='adherence_rate', 
                                 title="30-Day Adherence Trend")
                    st.plotly_chart(fig, use_container_width=True)
                    
                    # Show recent logs
                    st.subheader("Recent Logs")
                    for log in logs[:10]:
                        status_icon = "✅" if log['status'] == 'taken' else "❌"
                        st.write(f"{status_icon} {log['medication_name']} - {log['scheduled_time']}")
                else:
                    st.info("No adherence logs yet.")
        except Exception as e:
            st.error(f"Error loading logs: {str(e)}")
    
    with tabs[3]:  # Reports
        st.subheader("Medical Reports")
        
        uploaded_file = st.file_uploader("Upload Medical Report", type=['pdf', 'png', 'jpg', 'jpeg'])
        if uploaded_file:
            if st.button("Upload and Process"):
                files = {"file": (uploaded_file.name, uploaded_file, uploaded_file.type)}
                response = requests.post(
                    f"{API_BASE_URL}/reports/upload",
                    files=files,
                    headers=get_headers()
                )
                if response.status_code == 200:
                    st.success("Report processed successfully!")
                    result = response.json()
                    st.json(result.get('extracted_data', {}))
        
        # Show existing reports
        try:
            response = requests.get(
                f"{API_BASE_URL}/reports/",
                headers=get_headers()
            )
            if response.status_code == 200:
                reports = response.json()
                for report in reports:
                    with st.expander(f"Report from {report['created_at'][:10]}"):
                        st.write(f"**Disease:** {report.get('disease', 'N/A')}")
                        st.write(f"**Blood Group:** {report.get('blood_group', 'N/A')}")
                        st.write(f"**Blood Pressure:** {report.get('blood_pressure', 'N/A')}")
                        if report.get('prescribed_medicines'):
                            st.write("**Medicines:**")
                            for med in report['prescribed_medicines']:
                                st.write(f"- {med.get('name', 'Unknown')}: {med.get('dosage', 'N/A')}")
        except Exception as e:
            st.error(f"Error loading reports: {str(e)}")
    
    with tabs[4]:  # Profile
        st.subheader("Profile")
        try:
            response = requests.get(
                f"{API_BASE_URL}/patients/me",
                headers=get_headers()
            )
            if response.status_code == 200:
                profile = response.json()
                st.write(f"**Name:** {profile['full_name']}")
                st.write(f"**Patient ID:** {profile['unique_patient_id']}")
                st.write(f"**Email:** {profile.get('email', 'N/A')}")
                st.write(f"**Age:** {profile.get('age', 'N/A')}")
                st.write(f"**Blood Group:** {profile.get('blood_group', 'N/A')}")
        except Exception as e:
            st.error(f"Error loading profile: {str(e)}")


def show_caretaker_dashboard():
    """Caretaker dashboard"""
    st.header("Caretaker Dashboard")
    
    try:
        response = requests.get(
            f"{API_BASE_URL}/caretakers/patients",
            headers=get_headers()
        )
        if response.status_code == 200:
            patients = response.json()
            
            st.subheader(f"Connected Patients ({len(patients)})")
            
            for patient in patients:
                with st.expander(f"👤 {patient['full_name']} - {patient['unique_patient_id']}"):
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Age", patient.get('age', 'N/A'))
                    with col2:
                        risk = patient.get('risk_level', 'unknown')
                        if risk == 'high':
                            st.error(f"Risk: {risk.upper()}")
                        elif risk == 'medium':
                            st.warning(f"Risk: {risk.upper()}")
                        else:
                            st.success(f"Risk: {risk.upper()}")
                    with col3:
                        prob = patient.get('adherence_probability')
                        if prob:
                            st.metric("Adherence Prob", f"{prob:.2%}")
                    
                    if st.button(f"View Details", key=f"view_{patient['id']}"):
                        st.session_state.selected_patient = patient['id']
                        st.rerun()
        else:
            st.info("No connected patients yet.")
    except Exception as e:
        st.error(f"Error loading patients: {str(e)}")
    
    # Alerts
    st.subheader("Alerts")
    try:
        response = requests.get(
            f"{API_BASE_URL}/caretakers/alerts",
            headers=get_headers()
        )
        if response.status_code == 200:
            alerts = response.json()
            for alert in alerts:
                if alert['priority'] == 'urgent':
                    st.error(f"🔴 {alert['title']}: {alert['message']}")
                elif alert['priority'] == 'high':
                    st.warning(f"⚠️ {alert['title']}: {alert['message']}")
                else:
                    st.info(f"ℹ️ {alert['title']}: {alert['message']}")
    except Exception as e:
        st.error(f"Error loading alerts: {str(e)}")


def show_doctor_dashboard():
    """Doctor dashboard"""
    st.header("Doctor Dashboard")
    
    tabs = st.tabs(["High-Risk Patients", "All Patients", "Predictions"])
    
    with tabs[0]:
        st.subheader("High-Risk Patients")
        try:
            response = requests.get(
                f"{API_BASE_URL}/doctors/high-risk-patients?risk_level=high",
                headers=get_headers()
            )
            if response.status_code == 200:
                patients = response.json()
                
                for patient in patients:
                    with st.expander(f"🔴 {patient['full_name']} - Risk: {patient['risk_level'].upper()}"):
                        st.write(f"**Patient ID:** {patient['unique_patient_id']}")
                        st.write(f"**Age:** {patient.get('age', 'N/A')}")
                        st.write(f"**Adherence Probability:** {patient['adherence_probability']:.2%}")
                        
                        if patient.get('top_risk_factors'):
                            st.subheader("Top Risk Factors")
                            for factor in patient['top_risk_factors']:
                                st.write(f"- {factor.get('feature', 'Unknown')}: {factor.get('description', '')}")
                        
                        if st.button(f"View Full Details", key=f"details_{patient['patient_id']}"):
                            st.session_state.selected_patient = patient['patient_id']
            else:
                st.info("No high-risk patients found.")
        except Exception as e:
            st.error(f"Error loading patients: {str(e)}")
    
    with tabs[1]:
        st.subheader("All Patients Risk List")
        try:
            response = requests.get(
                f"{API_BASE_URL}/doctors/patient-risk-list",
                headers=get_headers()
            )
            if response.status_code == 200:
                patients = response.json()
                
                # Create DataFrame for better visualization
                df = pd.DataFrame(patients)
                st.dataframe(df, use_container_width=True)
        except Exception as e:
            st.error(f"Error loading patients: {str(e)}")
    
    with tabs[2]:
        st.subheader("AI Predictions")
        st.info("View detailed ML predictions and SHAP explanations here")


def log_adherence(medication_id: int, status: str):
    """Log medication adherence"""
    try:
        data = {
            "medication_id": medication_id,
            "scheduled_time": datetime.now().isoformat(),
            "status": status,
            "taken_at": datetime.now().isoformat() if status == "taken" else None
        }
        response = requests.post(
            f"{API_BASE_URL}/adherence/log",
            json=data,
            headers=get_headers()
        )
        if response.status_code == 200:
            st.success("Adherence logged successfully!")
            st.rerun()
        else:
            st.error("Failed to log adherence")
    except Exception as e:
        st.error(f"Error: {str(e)}")


if __name__ == "__main__":
    main()

