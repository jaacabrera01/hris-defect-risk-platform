import joblib
import streamlit as st
from pathlib import Path

MODEL_PATH = Path(__file__).resolve().parent.parent.parent / "models" / "risk_model.pkl"


@st.cache_resource
def load_model_bundle():
    """Loads the trained Balanced Random Forest bundle from models/risk_model.pkl."""
    if not MODEL_PATH.exists():
        return None
    try:
        return joblib.load(MODEL_PATH)
    except Exception as e:
        st.warning(f"Model load error: {e}")
        return None
