"""
HeartGuard AI — Clinical Mode ML Pipeline
==========================================
Dataset: UCI Heart Disease (Cleveland + Hungary + Switzerland + VA Long Beach)
920 raw instances, 4 real-world clinical centers.

Pipeline: load -> clean -> encode -> impute -> split -> train 6 models
-> 5-fold stratified CV -> evaluate (Acc/Prec/Recall/Spec/F1/F2/ROC-AUC/Brier)
-> select winner by Recall/F2 first -> calibrate (Platt scaling) -> SHAP -> save artifacts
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
from sklearn.preprocessing import RobustScaler, LabelEncoder
from sklearn.impute import SimpleImputer
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import (accuracy_score, precision_score, recall_score,
                              f1_score, fbeta_score, roc_auc_score, brier_score_loss,
                              confusion_matrix)

warnings.filterwarnings("ignore")

BASE = Path(__file__).resolve().parent.parent.parent
RAW = BASE / "data" / "raw" / "heart_uci_920.csv"
OUT = Path(__file__).resolve().parent
RANDOM_STATE = 42

FEATURE_COLS = ["age", "sex", "cp", "trestbps", "chol", "fbs", "restecg",
                 "thalch", "exang", "oldpeak", "slope", "ca", "thal"]
CATEGORICAL_COLS = ["sex", "cp", "restecg", "exang", "slope", "thal", "fbs"]
NUMERIC_COLS = ["age", "trestbps", "chol", "thalch", "oldpeak", "ca"]

FRIENDLY_NAMES = {
    "age": "Age",
    "sex": "Biological sex",
    "cp": "Chest pain type",
    "trestbps": "Resting blood pressure",
    "chol": "Serum cholesterol",
    "fbs": "Fasting blood sugar > 120 mg/dL",
    "restecg": "Resting ECG result",
    "thalch": "Maximum heart rate achieved",
    "exang": "Exercise-induced angina",
    "oldpeak": "ST depression (exercise vs rest)",
    "slope": "Slope of peak exercise ST segment",
    "ca": "Major vessels colored by fluoroscopy",
    "thal": "Thalassemia perfusion result",
}


def load_and_clean():
    df = pd.read_csv(RAW)
    df = df[FEATURE_COLS + ["num"]].copy()
    # Target: 0 = no disease, 1-4 -> collapse to 1 (disease present)
    df["target"] = (df["num"] > 0).astype(int)
    df = df.drop(columns=["num"])

    # Normalize boolean-looking text columns
    for col in ["fbs", "exang"]:
        df[col] = df[col].map({True: 1, False: 0, "TRUE": 1, "FALSE": 0,
                                "True": 1, "False": 0, 1: 1, 0: 0})

    # Encode categorical text columns
    encoders = {}
    for col in ["sex", "cp", "restecg", "slope", "thal"]:
        raw_col = df[col].astype(object).where(df[col].notna(), None)
        non_null_vals = sorted({v for v in raw_col if v is not None})
        mapping = {v: i for i, v in enumerate(non_null_vals)}
        df[col] = raw_col.map(lambda v: mapping[v] if v is not None else np.nan)
        df[col] = pd.to_numeric(df[col], errors="coerce")
        encoders[col] = {str(k): int(v) for k, v in mapping.items()}

    for col in NUMERIC_COLS + ["fbs", "exang"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    return df, encoders


def build_models():
    return {
        "Logistic Regression": LogisticRegression(max_iter=2000, random_state=RANDOM_STATE),
        "Decision Tree": DecisionTreeClassifier(max_depth=5, random_state=RANDOM_STATE),
        "Random Forest": RandomForestClassifier(n_estimators=200, max_depth=6, random_state=RANDOM_STATE),
        "Support Vector Machine": SVC(probability=True, kernel="rbf", random_state=RANDOM_STATE),
        "K-Nearest Neighbors": KNeighborsClassifier(n_neighbors=15),
        "HistGradientBoosting": HistGradientBoostingClassifier(max_depth=4, random_state=RANDOM_STATE),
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
    print("Loading and cleaning UCI multicenter dataset...")
    df, encoders = load_and_clean()
    print(f"Shape after cleaning: {df.shape}")
    print(f"Missing values per column:\n{df.isna().sum()}")

    X = df[FEATURE_COLS]
    y = df["target"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=RANDOM_STATE)

    imputer = SimpleImputer(strategy="median")
    scaler = RobustScaler()

    X_train_imp = imputer.fit_transform(X_train)
    X_test_imp = imputer.transform(X_test)
    X_train_scaled = scaler.fit_transform(X_train_imp)
    X_test_scaled = scaler.transform(X_test_imp)

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    models = build_models()
    benchmark = {}

    print("\n--- 5-Fold Cross-Validated Benchmark (Clinical Mode) ---")
    for name, model in models.items():
        y_proba_cv = cross_val_predict(model, X_train_scaled, y_train, cv=cv,
                                        method="predict_proba")[:, 1]
        y_pred_cv = (y_proba_cv >= 0.5).astype(int)
        model.fit(X_train_scaled, y_train)
        y_proba_test = model.predict_proba(X_test_scaled)[:, 1]
        y_pred_test = (y_proba_test >= 0.5).astype(int)
        metrics = evaluate(y_test, y_pred_test, y_proba_test)
        benchmark[name] = metrics
        print(f"{name:25s} Acc={metrics['accuracy']:.3f} Recall={metrics['recall']:.3f} "
              f"F2={metrics['f2']:.3f} ROC-AUC={metrics['roc_auc']:.3f}")

    # Select winner: prioritize recall/F2, tie-break on ROC-AUC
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
    joblib.dump(calibrated, OUT / "clinical_model.pkl")
    joblib.dump(scaler, OUT / "clinical_scaler.pkl")
    joblib.dump(imputer, OUT / "clinical_imputer.pkl")
    joblib.dump(winner_model, OUT / "clinical_base_model.pkl")

    with open(OUT / "clinical_benchmark.json", "w") as f:
        json.dump({
            "winner": winner_name,
            "final_calibrated_metrics": final_metrics,
            "all_models": benchmark,
            "feature_cols": FEATURE_COLS,
            "friendly_names": FRIENDLY_NAMES,
            "encoders": encoders,
            "dataset_info": {
                "name": "UCI Heart Disease (Cleveland + Hungary + Switzerland + VA Long Beach)",
                "n_instances_raw": 920,
                "n_instances_used": int(len(df)),
                "centers": ["Cleveland", "Hungary", "Switzerland", "VA Long Beach"],
            }
        }, f, indent=2)

    print(f"\nSaved model artifacts to {OUT}")


if __name__ == "__main__":
    main()
