import os
from pathlib import Path
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from textblob import TextBlob
import fitz  # PyMuPDF for PDFs
from docx import Document  # for Word files

from auth import (
    save_user, validate_user, get_user, update_profile,
    users_by_org_counts, load_users
)

# --- Streamlit config ---
st.set_page_config(page_title="CashPilot Dashboard", layout="wide")

# -----------------------
# SESSION STATE
# -----------------------
if "username" not in st.session_state:
    st.session_state.username = None

# -----------------------
# LOGIN / REGISTER
# -----------------------
def login_page():
    st.title("🔑 Login / Register")

    tab1, tab2 = st.tabs(["Login", "Register"])

    with tab1:
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        if st.button("Login"):
            if validate_user(username, password):
                st.session_state.username = username
                st.success("✅ Login successful!")
                st.rerun()

            else:
                st.error("❌ Invalid username or password")

    with tab2:
        full_name = st.text_input("Full Name")
        email = st.text_input("Email")
        phone = st.text_input("Phone Number")
        org = st.text_input("Organization (optional)")
        new_username = st.text_input("Choose Username")
        new_password = st.text_input("Choose Password", type="password")

        if st.button("Register"):
            save_user(new_username, new_password, full_name, email, phone, org, None)
            st.success("✅ Registration successful! Please login.")


# -----------------------
# PAGES
# -----------------------

def home_page():
    st.title("🏠 Home")
    st.write("Welcome to the CashPilot Dashboard!")


def upload_page():
    st.title("📂 Upload Data")
    uploaded = st.file_uploader("Upload a file", type=["csv", "png", "jpg", "jpeg", "pdf", "docx", "txt"])
    
    if uploaded:
        file_type = uploaded.name.split(".")[-1].lower()

        # --- CSV ---
        if file_type == "csv":
            df = pd.read_csv(uploaded)
            st.dataframe(df)

        # --- Images ---
        elif file_type in ["png", "jpg", "jpeg"]:
            st.image(uploaded, caption=uploaded.name, use_column_width=True)

        # --- PDF ---
        elif file_type == "pdf":
            text = ""
            with fitz.open(stream=uploaded.read(), filetype="pdf") as doc:
                for page in doc:
                    text += page.get_text()
            st.text_area("📄 PDF Content", text, height=300)

        # --- Word Document ---
        elif file_type == "docx":
            doc = Document(uploaded)
            text = "\n".join([para.text for para in doc.paragraphs])
            st.text_area("📄 Word Document Content", text, height=300)

        # --- Text File ---
        elif file_type == "txt":
            content = uploaded.read().decode("utf-8")
            st.text_area("📄 Text File Content", content, height=300)

        else:
            st.warning("⚠️ Unsupported file type.")


def analyze_page():
    st.title("📊 Analyze Post")

    text = st.text_area("Paste text here:")
    if st.button("Analyze"):
        if text.strip():
            blob = TextBlob(text)
            st.write("**Sentiment Polarity:**", blob.sentiment.polarity)
            st.write("**Sentiment Subjectivity:**", blob.sentiment.subjectivity)

            words = [w.lower() for w in text.split()]
            freq = pd.Series(words).value_counts().head(10)
            st.bar_chart(freq)
        else:
            st.warning("⚠️ Please enter text to analyze.")


def reports_page():
    st.title("📈 Reports")

    df = users_by_org_counts()

    if df is not None and not df.empty:
        # If df is a Series, convert to DataFrame
        if isinstance(df, pd.Series):
            df = df.reset_index()
            df.columns = ["organization", "count"]

        st.bar_chart(df.set_index("organization")["count"])
    else:
        st.info("No data available for reports.")


def settings_page():
    st.title("⚙️ Settings")

    user = get_user(st.session_state.username)
    if user is not None:
        st.text_input("Full Name", value=user.get("full_name", ""), key="edit_full_name")
        st.text_input("Email", value=user.get("email", ""), key="edit_email")
        st.text_input("Phone", value=user.get("phone", ""), key="edit_phone")
        st.text_input("Organization", value=user.get("organization", ""), key="edit_org")

        if st.button("Update Profile"):
            update_profile(
                st.session_state.username,
                st.session_state.edit_full_name,
                st.session_state.edit_email,
                st.session_state.edit_phone,
                st.session_state.edit_org,
                None
            )
            st.success("✅ Profile updated!")


# -----------------------
# MAIN APP
# -----------------------
if st.session_state.username is None:
    login_page()
else:
    with st.sidebar:
        st.write(f"👤 {st.session_state.username}")
        if st.button("Logout"):
            st.session_state.username = None
            st.rerun()


        page = st.radio("Navigate", ["Home", "Upload Data", "Analyze Post", "Reports", "Settings"])

    if page == "Home":
        home_page()
    elif page == "Upload Data":
        upload_page()
    elif page == "Analyze Post":
        analyze_page()
    elif page == "Reports":
        reports_page()
    elif page == "Settings":
        settings_page()
