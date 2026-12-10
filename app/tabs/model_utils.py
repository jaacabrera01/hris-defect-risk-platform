import joblib
import streamlit as st
from pathlib import Path

MODEL_PATH = Path(__file__).resolve().parent.parent.parent / "models" / "risk_model.pkl"

# Bump this version string to force Streamlit to clear the cached bundle
_CACHE_VERSION = "v2"

@st.cache_resource
def load_model_bundle(_version=_CACHE_VERSION):
    """Loads the trained Balanced Random Forest bundle from models/risk_model.pkl."""
    if not MODEL_PATH.exists():
        return None
    try:
        return joblib.load(MODEL_PATH)
    except Exception as e:
        st.warning(f"Model load error: {e}")
        return None
