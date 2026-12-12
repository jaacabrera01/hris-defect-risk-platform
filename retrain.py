"""Retrains and re-saves models/risk_model.pkl using the current sklearn version."""
import pandas as pd
import numpy as np
import joblib
from pathlib import Path

from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    roc_auc_score, precision_recall_curve, fbeta_score,
    recall_score, precision_score, average_precision_score
)

DATA_PATH = Path("dataset/defects_use this 1120206.xlsx")
df = pd.read_excel(DATA_PATH)

bugs = df[df["type"] == "Bug"].copy()
bugs["is_high_risk"] = bugs["severity"].isin(["Blocker", "Critical"]).astype(int)
bugs["text"] = bugs["title"].fillna("") + " " + bugs.get("description_clean", bugs["description"]).fillna("").astype(str).str.slice(0, 300)
bugs["module"] = bugs["module"].fillna("Unknown")
bugs["priority"] = bugs["priority"].fillna("Medium")

X = bugs[["text", "module", "priority"]]
y = bugs["is_high_risk"]

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

preprocessor = ColumnTransformer(
    transformers=[
        ("text", TfidfVectorizer(max_features=50, stop_words="english", ngram_range=(1, 2)), "text"),
        ("cat", OneHotEncoder(handle_unknown="ignore"), ["module", "priority"]),
    ],
    sparse_threshold=0.0,
)

clf = RandomForestClassifier(n_estimators=100, class_weight="balanced", random_state=42)
pipe = Pipeline([("pre", preprocessor), ("clf", clf)])

# OOF threshold calibration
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

# Final fit on full training set
pipe.fit(X_train, y_train)
test_prob = pipe.predict_proba(X_test)[:, 1]
test_auc = roc_auc_score(y_test, test_prob)
pred_tuned = (test_prob >= best_t).astype(int)

n_20 = max(1, int(len(test_prob) * 0.20))
df_eval = pd.DataFrame({"actual": y_test.values, "proba": test_prob}).sort_values("proba", ascending=False).reset_index(drop=True)
recall_20 = df_eval.loc[:n_20-1, "actual"].sum() / df_eval["actual"].sum()

# Retrain on full dataset before saving
pipe.fit(X, y)

prec_v, rec_v, thresh_v = precision_recall_curve(y_test, test_prob)

MODEL_OUTPUT_PATH = Path("models/risk_model.pkl")
MODEL_OUTPUT_PATH.parent.mkdir(exist_ok=True)

joblib.dump({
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
}, MODEL_OUTPUT_PATH)

import sklearn
print(f"sklearn version : {sklearn.__version__}")
print(f"OOF ROC-AUC     : {oof_auc:.4f}")
print(f"Test ROC-AUC    : {test_auc:.4f}")
print(f"Threshold t*    : {best_t:.3f}")
print(f"Tuned Recall    : {recall_score(y_test, pred_tuned):.3f}")
print(f"Recall@20%      : {recall_20:.3f}")
print(f"Saved to        : {MODEL_OUTPUT_PATH.resolve()}")
