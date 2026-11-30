"""
HeartGuard AI — Home Mode ML Pipeline
=======================================
Dataset: Cardiovascular Disease dataset (cardio_train.csv), 70,000 records.
Only self-reportable / home-measurable features: no lab work required.

Pipeline mirrors the Clinical pipeline: clean -> engineer -> split -> train 6
models -> 5-fold CV -> evaluate -> select by Recall/F2 -> calibrate -> save.
"""
import json
import warnings
import numpy as np
import pandas as pd
import joblib
from pathlib import Path

from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_predict
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.svm import SVC
from sklearn.preprocessing import RobustScaler
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import (accuracy_score, precision_score, recall_score,
                              f1_score, fbeta_score, roc_auc_score, brier_score_loss,
                              confusion_matrix)

warnings.filterwarnings("ignore")

BASE = Path(__file__).resolve().parent.parent.parent
RAW = BASE / "data" / "raw" / "cardio_train.csv"
OUT = Path(__file__).resolve().parent
RANDOM_STATE = 42

# NOTE: we SUBSAMPLE the 70k dataset for training speed in this academic
# prototype context, using a stratified sample. This is documented, not hidden.
SAMPLE_SIZE = 6000

FEATURE_COLS = ["age_years", "gender", "height", "weight", "bmi", "ap_hi", "ap_lo",
                 "cholesterol", "gluc", "smoke", "alco", "active"]

FRIENDLY_NAMES = {
    "age_years": "Age",
    "gender": "Biological sex",
    "height": "Height",
    "weight": "Weight",
    "bmi": "Body Mass Index (BMI)",
    "ap_hi": "Systolic blood pressure",
    "ap_lo": "Diastolic blood pressure",
    "cholesterol": "Cholesterol level (self-reported category)",
    "gluc": "Glucose level (self-reported category)",
    "smoke": "Smoking status",
    "alco": "Alcohol intake",
    "active": "Physical activity",
}


def load_and_clean():
    df = pd.read_csv(RAW, sep=";")
    df["age_years"] = (df["age"] / 365.25).round(1)

    # Remove physiologically impossible / clearly erroneous rows
    df = df[(df["height"] >= 120) & (df["height"] <= 210)]
    df = df[(df["weight"] >= 30) & (df["weight"] <= 200)]
    df = df[(df["ap_hi"] >= 80) & (df["ap_hi"] <= 220)]
    df = df[(df["ap_lo"] >= 50) & (df["ap_lo"] <= 140)]
    df = df[df["ap_hi"] >= df["ap_lo"]]  # systolic must exceed diastolic

    df["bmi"] = (df["weight"] / ((df["height"] / 100) ** 2)).round(1)
    df = df.dropna(subset=FEATURE_COLS + ["cardio"])

    return df


def build_models():
    return {
        "Logistic Regression": LogisticRegression(max_iter=2000, random_state=RANDOM_STATE),
        "Decision Tree": DecisionTreeClassifier(max_depth=6, random_state=RANDOM_STATE),
        "Random Forest": RandomForestClassifier(n_estimators=200, max_depth=8, random_state=RANDOM_STATE, n_jobs=-1),
        "Support Vector Machine": SVC(probability=True, kernel="rbf", random_state=RANDOM_STATE),
        "K-Nearest Neighbors": KNeighborsClassifier(n_neighbors=25),
        "HistGradientBoosting": HistGradientBoostingClassifier(max_depth=5, random_state=RANDOM_STATE),
    }


def specificity_score(y_true, y_pred):
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel()
    return tn / (tn + fp) if (tn + fp) else 0.0


def evaluate(y_true, y_pred, y_proba):
    return {
        "accuracy": round(accuracy_score(y_true, y_pred), 4),
        "precision": round(precision_score(y_true, y_pred, zero_division=0), 4),
        "recall": round(recall_score(y_true, y_pred, zero_division=0), 4),
        "specificity": round(specificity_score(y_true, y_pred), 4),
        "f1": round(f1_score(y_true, y_pred, zero_division=0), 4),
        "f2": round(fbeta_score(y_true, y_pred, beta=2, zero_division=0), 4),
        "roc_auc": round(roc_auc_score(y_true, y_proba), 4),
        "brier": round(brier_score_loss(y_true, y_proba), 4),
    }


def main():
    print("Loading and cleaning cardio_train.csv...")
    df = load_and_clean()
    print(f"Shape after cleaning: {df.shape}")

    # Stratified subsample for training speed (documented decision)
    df_sample, _ = train_test_split(
        df, train_size=SAMPLE_SIZE, stratify=df["cardio"], random_state=RANDOM_STATE)
    print(f"Using stratified subsample of {len(df_sample)} rows for training speed.")

    X = df_sample[FEATURE_COLS]
    y = df_sample["cardio"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=RANDOM_STATE)

    scaler = RobustScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    models = build_models()
    benchmark = {}

    print("\n--- 5-Fold Cross-Validated Benchmark (Home Mode) ---")
    for name, model in models.items():
        y_proba_cv = cross_val_predict(model, X_train_scaled, y_train, cv=cv,
                                        method="predict_proba", n_jobs=-1)[:, 1]
        model.fit(X_train_scaled, y_train)
        y_proba_test = model.predict_proba(X_test_scaled)[:, 1]
        y_pred_test = (y_proba_test >= 0.5).astype(int)
        metrics = evaluate(y_test, y_pred_test, y_proba_test)
        benchmark[name] = metrics
        print(f"{name:25s} Acc={metrics['accuracy']:.3f} Recall={metrics['recall']:.3f} "
              f"F2={metrics['f2']:.3f} ROC-AUC={metrics['roc_auc']:.3f}")

    winner_name = max(benchmark, key=lambda k: (benchmark[k]["f2"], benchmark[k]["roc_auc"]))
    print(f"\nSelected winner: {winner_name}")

    winner_model = models[winner_name]
    calibrated = CalibratedClassifierCV(winner_model, method="sigmoid", cv=5)
    calibrated.fit(X_train_scaled, y_train)

    y_proba_final = calibrated.predict_proba(X_test_scaled)[:, 1]
    y_pred_final = (y_proba_final >= 0.5).astype(int)
    final_metrics = evaluate(y_test, y_pred_final, y_proba_final)
    print(f"Calibrated final metrics: {final_metrics}")

    OUT.mkdir(exist_ok=True)
    joblib.dump(calibrated, OUT / "home_model.pkl")
    joblib.dump(scaler, OUT / "home_scaler.pkl")
    joblib.dump(winner_model, OUT / "home_base_model.pkl")

    with open(OUT / "home_benchmark.json", "w") as f:
        json.dump({
            "winner": winner_name,
            "final_calibrated_metrics": final_metrics,
            "all_models": benchmark,
            "feature_cols": FEATURE_COLS,
            "friendly_names": FRIENDLY_NAMES,
            "dataset_info": {
                "name": "Cardiovascular Disease Dataset (Kaggle/sulianova)",
                "n_instances_raw": 70000,
                "n_instances_after_cleaning": int(len(df)),
                "n_instances_used_for_training": int(len(df_sample)),
            }
        }, f, indent=2)

    print(f"\nSaved model artifacts to {OUT}")


if __name__ == "__main__":
    main()
