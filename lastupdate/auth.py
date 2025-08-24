import os
import re
from pathlib import Path
import pandas as pd
from typing import Optional, Dict, Any

# --- Paths ---
DATA_DIR = Path("data")
PROFILES_DIR = DATA_DIR / "profiles"
USERS_CSV = DATA_DIR / "users.csv"
ASSETS_DIR = Path("assets")
DEFAULT_AVATAR = ASSETS_DIR / "default.png"

REQUIRED_COLUMNS = [
    "username", "password", "full_name", "email", "phone",
    "organization", "profile_pic"
]

def _ensure_dirs():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    PROFILES_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

def _sanitize_username(name: str) -> str:
    # keep letters, numbers, underscore, dash; replace spaces with underscore
    s = (name or "").strip().lower().replace(" ", "_")
    return re.sub(r"[^a-z0-9_\-]", "", s)

def load_users() -> pd.DataFrame:
    """Load users CSV, creating it with required columns if missing.
       If an old CSV exists (username,password only), upgrade columns."""
    _ensure_dirs()
    if USERS_CSV.exists():
        df = pd.read_csv(USERS_CSV)
        # Upgrade older files to the new schema
        for col in REQUIRED_COLUMNS:
            if col not in df.columns:
                df[col] = ""
        # Ensure column order
        df = df[REQUIRED_COLUMNS]
        df.to_csv(USERS_CSV, index=False)
        return df
    else:
        df = pd.DataFrame(columns=REQUIRED_COLUMNS)
        df.to_csv(USERS_CSV, index=False)
        return df

def _save_profile_image(username: str, file) -> str:
    """Save uploaded image file under data/profiles/<username>.<ext> and return the relative path."""
    if file is None:
        return str(DEFAULT_AVATAR) if DEFAULT_AVATAR.exists() else ""
    uname = _sanitize_username(username)
    # Try to infer extension from uploaded file name
    ext = Path(getattr(file, "name", "png")).suffix or ".png"
    dest = PROFILES_DIR / f"{uname}{ext}"
    # Streamlit's UploadedFile has .getbuffer()
    data = file.getbuffer() if hasattr(file, "getbuffer") else file.read()
    with open(dest, "wb") as f:
        f.write(data)
    return str(dest)

def save_user(
    username: str,
    password: str,
    full_name: str = "",
    email: str = "",
    phone: str = "",
    organization: str = "",
    profile_image_file=None,
) -> bool:
    """Create a new user with profile fields."""
    df = load_users()
    username = (username or "").strip()
    password = (password or "").strip()
    if not username or not password:
        return False
    if username in df["username"].values:
        return False

    profile_pic_path = _save_profile_image(username, profile_image_file)

    new_row = {
        "username": username,
        "password": password,  # (kept simple per your request)
        "full_name": full_name.strip(),
        "email": email.strip(),
        "phone": phone.strip(),
        "organization": organization.strip(),
        "profile_pic": profile_pic_path,
    }
    df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
    df.to_csv(USERS_CSV, index=False)
    return True

def validate_user(username: str, password: str) -> bool:
    df = load_users()
    username = (username or "").strip()
    password = (password or "").strip()
    if username in df["username"].values:
        stored_pw = str(df.loc[df["username"] == username, "password"].values[0]).strip()
        return stored_pw == password
    return False

def get_user(username: str) -> Optional[Dict[str, Any]]:
    df = load_users()
    if username in df["username"].values:
        return df.loc[df["username"] == username].iloc[0].to_dict()
    return None

def update_profile(
    username: str,
    full_name: str,
    email: str,
    phone: str,
    organization: str,
    new_profile_image_file=None,
) -> bool:
    """Update profile fields and optionally profile image."""
    df = load_users()
    if username not in df["username"].values:
        return False
    idx = df.index[df["username"] == username][0]

    df.at[idx, "full_name"] = (full_name or "").strip()
    df.at[idx, "email"] = (email or "").strip()
    df.at[idx, "phone"] = (phone or "").strip()
    df.at[idx, "organization"] = (organization or "").strip()

    if new_profile_image_file is not None:
        df.at[idx, "profile_pic"] = _save_profile_image(username, new_profile_image_file)

    df.to_csv(USERS_CSV, index=False)
    return True

def users_by_org_counts() -> pd.Series:
    """Return counts of users grouped by organization (treat empty as 'Unknown')."""
    df = load_users()
    if df.empty:
        return pd.Series(dtype=int)
    org = df["organization"].fillna("").replace("", "Unknown")
    return org.value_counts().sort_index()
