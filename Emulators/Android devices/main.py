
import streamlit as st
import pandas as pd
import numpy as np
import hashlib
import uuid
import json
import sqlite3
import math

from faker import Faker
from datetime import datetime, timezone

# =====================================================
# CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="Synthetic Identity & Device Lab",
    page_icon="🧪",
    layout="wide"
)

st.title("🧪 Synthetic Identity & Device Lab")
st.caption("Synthetic data generation, device metadata and fingerprint research.")

DB_PATH = "synthetic_lab.db"

DEVICE_MODELS = [
    ("Google Pixel 7", "Android", "13", "arm64-v8a", "1080x2400"),
    ("Google Pixel 8", "Android", "14", "arm64-v8a", "1080x2400"),
    ("Samsung Galaxy S22", "Android", "13", "arm64-v8a", "1080x2340"),
    ("Samsung Galaxy A54", "Android", "14", "arm64-v8a", "1080x2340"),
    ("Generic Android x86_64", "Android", "12", "x86_64", "1080x1920")
]

BROWSERS = [
    ("Chrome", "120.0", "Blink"),
    ("Firefox", "121.0", "Gecko"),
    ("WebView", "120.0", "Blink"),
    ("Safari scenario", "17.0", "WebKit")
]

KERNELS = [
    ("Linux", "5.10", "arm64"),
    ("Linux", "5.15", "arm64"),
    ("Linux", "6.1", "x86_64")
]

# =====================================================
# DATABASE
# =====================================================

def init_database():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS profiles (
                profile_id TEXT PRIMARY KEY,
                payload TEXT NOT NULL
            )
        """)

def save_profiles(df):
    with sqlite3.connect(DB_PATH) as conn:
        for record in df.to_dict(orient="records"):
            conn.execute(
                "INSERT OR REPLACE INTO profiles VALUES (?, ?)",
                (
                    record["profile_id"],
                    json.dumps(record, ensure_ascii=False, default=str)
                )
            )

def load_profiles():
    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute(
            "SELECT payload FROM profiles"
        ).fetchall()

    if not rows:
        return pd.DataFrame()

    return pd.DataFrame([
        json.loads(row[0]) for row in rows
    ])

init_database()

# =====================================================
# HASH ENGINE
# =====================================================

def sha256(value):
    return hashlib.sha256(
        str(value).encode("utf-8")
    ).hexdigest()

# =====================================================
# PROFILE GENERATOR
# =====================================================

def generate_profiles(quantity, locale, seed=None):

    fake = Faker(locale)

    if seed is not None:
        Faker.seed(seed)
        np.random.seed(seed)

    profiles = []

    for _ in range(quantity):

        profile_id = str(uuid.uuid4())

        username = (
            fake.user_name()
            + "_"
            + str(np.random.randint(100, 9999))
        ).lower()

        first_name = fake.first_name()
        last_name = fake.last_name()

        city = fake.city()
        address = fake.street_address()

        device = DEVICE_MODELS[
            np.random.randint(len(DEVICE_MODELS))
        ]

        browser = BROWSERS[
            np.random.randint(len(BROWSERS))
        ]

        kernel = KERNELS[
            np.random.randint(len(KERNELS))
        ]

        email = f"{username}@example.test"

        fingerprint_subject = (
            profile_id + username + device[0]
        )

        profiles.append({

            "profile_id": profile_id,

            "username": username,

            "first_name": first_name,

            "last_name": last_name,

            "city": city,

            "address": address,

            "email": email,

            "device_model": device[0],

            "os_family": device[1],

            "os_version": device[2],

            "architecture": device[3],

            "screen_resolution": device[4],

            "browser_family": browser[0],

            "browser_version_scenario": browser[1],

            "rendering_engine": browser[2],

            "kernel_family": kernel[0],

            "kernel_version": kernel[1],

            "kernel_architecture": kernel[2],

            "sha256": sha256(fingerprint_subject),

            "created_at": datetime.now(
                timezone.utc
            ).isoformat(),

            "classification": "SYNTHETIC"

        })

    return pd.DataFrame(profiles)

# =====================================================
# ENTROPY ENGINE
# =====================================================

def calculate_entropy(series):

    probabilities = (
        series.fillna("<NULL>")
        .astype(str)
        .value_counts(normalize=True)
        .values
    )

    if len(probabilities) == 0:
        return 0.0

    return float(
        -np.sum(probabilities * np.log2(probabilities))
    )

def analyze_profiles(df):

    results = []

    for column in df.columns:

        entropy = calculate_entropy(df[column])

        results.append({

            "Attribute": column,

            "Unique values": df[column].nunique(),

            "Entropy (bits)": round(entropy, 4),

            "Normalized entropy": round(
                entropy / math.log2(len(df))
                if len(df) > 1 else 0,
                4
            )

        })

    return pd.DataFrame(results).sort_values(
        "Entropy (bits)",
        ascending=False
    )

# =====================================================
# INTERFACE
# =====================================================

if "profiles" not in st.session_state:

    st.session_state.profiles = load_profiles()

profiles = st.session_state.profiles

# SIDEBAR

st.sidebar.title("Control Panel")

quantity = st.sidebar.number_input(
    "Number of profiles",
    min_value=1,
    max_value=50,
    value=10
)

locale = st.sidebar.selectbox(
    "Locale",
    ["pt_BR", "en_US", "en_GB", "es_ES"]
)

seed = st.sidebar.text_input(
    "Random seed (optional)",
    ""
)

st.sidebar.caption(
    "All generated identities are synthetic test data."
)

# TABS

tab1, tab2, tab3, tab4 = st.tabs([

    "Profile Generator",

    "Profile Database",

    "Fingerprint Analysis",

    "Export Data"

])

# =====================================================
# TAB 1 - GENERATOR
# =====================================================

with tab1:

    st.header("Generate synthetic profiles")

    st.write(
        "Create independent synthetic records "
        "with declarative device and browser metadata."
    )

    if st.button(
        "Generate profiles",
        type="primary"
    ):

        try:

            random_seed = (
                int(seed) if seed.strip() else None
            )

            new_profiles = generate_profiles(
                int(quantity),
                locale,
                random_seed
            )

            profiles = pd.concat(
                [profiles, new_profiles],
                ignore_index=True
            )

            profiles = profiles.drop_duplicates(
                subset=["profile_id"]
            )

            save_profiles(new_profiles)

            st.session_state.profiles = profiles

            st.success(
                f"{len(new_profiles)} profiles generated."
            )

            st.dataframe(
                new_profiles,
                use_container_width=True,
                hide_index=True
            )

        except ValueError:

            st.error("Random seed must be an integer.")

# =====================================================
# TAB 2 - DATABASE
# =====================================================

with tab2:

    st.header("Profile database")

    if profiles.empty:

        st.info("No profiles available.")

    else:

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Total profiles",
            len(profiles)
        )

        col2.metric(
            "Unique usernames",
            profiles["username"].nunique()
        )

        col3.metric(
            "Unique devices",
            profiles["device_model"].nunique()
        )

        search = st.text_input(
            "Search profiles"
        )

        filtered = profiles

        if search:

            mask = profiles.astype(str).apply(
                lambda col: col.str.contains(
                    search,
                    case=False,
                    na=False
                )
            ).any(axis=1)

            filtered = profiles[mask]

        st.dataframe(
            filtered,
            use_container_width=True,
            hide_index=True
        )

        if st.button("Delete all profiles"):

            with sqlite3.connect(DB_PATH) as conn:
                conn.execute("DELETE FROM profiles")

            st.session_state.profiles = pd.DataFrame()

            st.rerun()

# =====================================================
# TAB 3 - ANALYSIS
# =====================================================

with tab3:

    st.header("Fingerprint & Entropy Analysis")

    if profiles.empty:

        st.info("Generate profiles first.")

    else:

        analysis = analyze_profiles(profiles)

        st.subheader("Attribute entropy")

        st.dataframe(
            analysis,
            use_container_width=True,
            hide_index=True
        )

        st.subheader("Entropy distribution")

        st.bar_chart(
            analysis.set_index("Attribute")[
                "Entropy (bits)"
            ]
        )

        st.subheader("Device distribution")

        st.bar_chart(
            profiles["device_model"].value_counts()
        )

        st.subheader("Browser scenario distribution")

        st.bar_chart(
            profiles["browser_family"].value_counts()
        )

        st.subheader("Operating system distribution")

        st.bar_chart(
            profiles["os_family"].value_counts()
        )

# =====================================================
# TAB 4 - EXPORT
# =====================================================

with tab4:

    st.header("Export database")

    if profiles.empty:

        st.info("No data available.")

    else:

        csv_data = profiles.to_csv(
            index=False
        ).encode("utf-8-sig")

        json_data = profiles.to_json(
            orient="records",
            force_ascii=False,
            indent=2
        ).encode("utf-8")

        col1, col2 = st.columns(2)

        col1.download_button(

            "Download CSV",

            csv_data,

            "synthetic_profiles.csv",

            "text/csv"

        )

        col2.download_button(

            "Download JSON",

            json_data,

            "synthetic_profiles.json",

            "application/json"

        )

st.sidebar.divider()

st.sidebar.caption(
    "Synthetic Identity & Device Lab | v1.0"
)
