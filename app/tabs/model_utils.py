import joblib
import numpy as np
import pandas as pd
import streamlit as st
from pathlib import Path
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import (
    fbeta_score, precision_recall_curve, precision_score,
    recall_score, roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
MODEL_PATH = ROOT_DIR / "models" / "risk_model.pkl"
DATA_PATH = ROOT_DIR / "dataset" / "defects_use this 1120206.xlsx"

# Bump this version string to force Streamlit to clear the cached bundle
_CACHE_VERSION = "v4"


def _build_bundle_from_dataset():
    """Trains the exact Weighted Random Forest bundle in-memory if pickle loading fails."""
    df = pd.read_excel(DATA_PATH)
    bugs = df[df["type"] == "Bug"].copy()
    bugs["is_high_risk"] = bugs["severity"].isin(["Blocker", "Critical"]).astype(int)
    desc = bugs["description_clean"] if "description_clean" in bugs.columns else bugs["description"]
    bugs["text"] = bugs["title"].fillna("") + " " + desc.fillna("").astype(str).str.slice(0, 300)
    bugs["module"] = bugs["module"].fillna("Unknown")
    bugs["priority"] = bugs["priority"].fillna("Medium")

    X = bugs[["text", "module", "priority"]]
    y = bugs["is_high_risk"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    preprocessor = ColumnTransformer(
        transformers=[
            ("text", TfidfVectorizer(max_features=50, stop_words="english", ngram_range=(1, 2)), "text"),
            ("cat", OneHotEncoder(handle_unknown="ignore"), ["module", "priority"]),
        ],
        sparse_threshold=0.0,
    )
    clf = RandomForestClassifier(n_estimators=100, class_weight="balanced", random_state=42)
    pipe = Pipeline([("pre", preprocessor), ("clf", clf)])

    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    oof_prob = np.zeros(len(X_train))
    for tr_idx, va_idx in skf.split(X_train, y_train):
        pipe.fit(X_train.iloc[tr_idx], y_train.iloc[tr_idx])
        oof_prob[va_idx] = pipe.predict_proba(X_train.iloc[va_idx])[:, 1]

    oof_auc = roc_auc_score(y_train, oof_prob)
    prec_t, rec_t, thresh_t = precision_recall_curve(y_train, oof_prob)
    best_t, best_f2 = 0.5, 0.0
    for p, r, t in zip(prec_t, rec_t, thresh_t):
        if r >= 0.70:
            f2 = (1 + 4) * p * r / (4 * p + r + 1e-9)
            if f2 > best_f2:
                best_f2, best_t = f2, t

    pipe.fit(X_train, y_train)
    test_prob = pipe.predict_proba(X_test)[:, 1]
    test_auc = roc_auc_score(y_test, test_prob)
    pred_tuned = (test_prob >= best_t).astype(int)

    n_20 = max(1, int(len(test_prob) * 0.20))
    df_eval = pd.DataFrame({"actual": y_test.values, "proba": test_prob}).sort_values("proba", ascending=False).reset_index(drop=True)
    recall_20 = float(df_eval.loc[:n_20 - 1, "actual"].sum() / df_eval["actual"].sum())

    pipe.fit(X, y)
    prec_v, rec_v, thresh_v = precision_recall_curve(y_test, test_prob)

    return {
        "pipeline": pipe,
        "model": pipe.named_steps["clf"],
        "preprocessor": pipe.named_steps["pre"],
        "features": ["text", "module", "priority"],
        "threshold": float(best_t),
        "modules": sorted(df["module"].dropna().unique().tolist()),
        "priorities": ["High", "Medium", "Low"],
        "eval": {
            "y_test": y_test.tolist(),
            "y_proba": test_prob.tolist(),
            "precision_vals": prec_v.tolist(),
            "recall_vals": rec_v.tolist(),
            "pr_thresholds": thresh_v.tolist(),
        },
        "metrics": {
            "cv_roc_auc": round(oof_auc, 3),
            "test_roc_auc": round(test_auc, 3),
            "tuned_recall": round(recall_score(y_test, pred_tuned), 3),
            "tuned_precision": round(precision_score(y_test, pred_tuned), 3),
            "tuned_f2": round(fbeta_score(y_test, pred_tuned, beta=2), 3),
            "recall_20_effort": round(recall_20, 3),
        },
    }


@st.cache_resource
def load_model_bundle(_version=_CACHE_VERSION):
    """Loads the trained Weighted Random Forest bundle, rebuilding in-memory if unpickling fails."""
    if MODEL_PATH.exists():
        try:
            return joblib.load(MODEL_PATH)
        except Exception:
            pass
    if DATA_PATH.exists():
        try:
            return _build_bundle_from_dataset()
        except Exception as e:
            st.warning(f"Model load error: {e}")
            return None
    return None
