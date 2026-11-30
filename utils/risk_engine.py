"""
HeartGuard AI — Risk Engine
============================
Central orchestrator: loads the two calibrated ML engines (Home & Clinical),
runs predictions, generates SHAP-based explanations, and applies the
family-history enhancer layer AFTER the ML score (never inside the feature
vector — see FamilyHistory.risk_multiplier in database/models.py).
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import joblib
import shap

BASE = Path(__file__).resolve().parent.parent
ML_HOME = BASE / "ml" / "home"
ML_CLINICAL = BASE / "ml" / "clinical"


class RiskEngine:
    def __init__(self):
        # Home engine
        self.home_model = joblib.load(ML_HOME / "home_model.pkl")
        self.home_scaler = joblib.load(ML_HOME / "home_scaler.pkl")
        self.home_base_model = joblib.load(ML_HOME / "home_base_model.pkl")
        with open(ML_HOME / "home_benchmark.json") as f:
            self.home_meta = json.load(f)

        # Clinical engine
        self.clin_model = joblib.load(ML_CLINICAL / "clinical_model.pkl")
        self.clin_scaler = joblib.load(ML_CLINICAL / "clinical_scaler.pkl")
        self.clin_imputer = joblib.load(ML_CLINICAL / "clinical_imputer.pkl")
        self.clin_base_model = joblib.load(ML_CLINICAL / "clinical_base_model.pkl")
        with open(ML_CLINICAL / "clinical_benchmark.json") as f:
            self.clin_meta = json.load(f)

        # Background data for SHAP (small synthetic reference set based on
        # feature medians +/- spread, since we don't ship raw data with the app)
        self._home_bg = self._build_background(self.home_meta["feature_cols"], mode="home")
        self._clin_bg = self._build_background(self.clin_meta["feature_cols"], mode="clinical")

    def _build_background(self, cols, mode, n=40):
        """Small synthetic background matrix spanning realistic ranges,
        used purely for SHAP's expected-value baseline."""
        rng = np.random.RandomState(42)
        ranges = {
            "age_years": (25, 75), "gender": (1, 2), "height": (150, 190),
            "weight": (50, 100), "bmi": (18, 35), "ap_hi": (100, 160),
            "ap_lo": (65, 100), "cholesterol": (1, 3), "gluc": (1, 3),
            "smoke": (0, 1), "alco": (0, 1), "active": (0, 1),
            "age": (25, 75), "sex": (0, 1), "cp": (0, 3), "trestbps": (100, 160),
            "chol": (150, 300), "fbs": (0, 1), "restecg": (0, 2), "thalch": (100, 180),
            "exang": (0, 1), "oldpeak": (0, 3), "slope": (0, 2), "ca": (0, 3), "thal": (0, 2),
        }
        data = {c: rng.uniform(*ranges.get(c, (0, 1)), n) for c in cols}
        return pd.DataFrame(data)[cols]

    # ---------------- HOME MODE ----------------
    def predict_home(self, features: dict):
        cols = self.home_meta["feature_cols"]
        row = pd.DataFrame([{c: features[c] for c in cols}])
        scaled = self.home_scaler.transform(row)
        proba = float(self.home_model.predict_proba(scaled)[0, 1])
        shap_factors = self._explain(self.home_base_model, self.home_scaler,
                                      self._home_bg, row, cols,
                                      self.home_meta["friendly_names"])
        return proba, shap_factors, self.home_meta["winner"]

    # ---------------- CLINICAL MODE ----------------
    def predict_clinical(self, features: dict):
        cols = self.clin_meta["feature_cols"]
        row = pd.DataFrame([{c: features[c] for c in cols}])
        imputed = self.clin_imputer.transform(row)
        scaled = self.clin_scaler.transform(imputed)
        proba = float(self.clin_model.predict_proba(scaled)[0, 1])
        row_imputed_df = pd.DataFrame(imputed, columns=cols)
        shap_factors = self._explain(self.clin_base_model, self.clin_scaler,
                                      self._clin_bg, row_imputed_df, cols,
                                      self.clin_meta["friendly_names"])
        return proba, shap_factors, self.clin_meta["winner"]

    def _explain(self, base_model, scaler, background_df, row_df, cols, friendly_names, top_n=4):
        try:
            bg_scaled = scaler.transform(background_df)
            row_scaled = scaler.transform(row_df)
            if hasattr(base_model, "predict_proba") and base_model.__class__.__name__ in \
                    ("RandomForestClassifier", "DecisionTreeClassifier", "HistGradientBoostingClassifier"):
                explainer = shap.TreeExplainer(base_model, bg_scaled)
                sv = explainer.shap_values(row_scaled)
                values = sv[1][0] if isinstance(sv, list) else sv[0]
                if hasattr(values, "shape") and len(values.shape) > 1:
                    values = values[:, 1]
            else:
                explainer = shap.KernelExplainer(
                    lambda x: base_model.predict_proba(x)[:, 1], bg_scaled[:15])
                values = explainer.shap_values(row_scaled, nsamples=100)[0]
            pairs = list(zip(cols, np.array(values).flatten()))
            pairs.sort(key=lambda p: abs(p[1]), reverse=True)
            factors = []
            for col, val in pairs[:top_n]:
                factors.append({
                    "feature": friendly_names.get(col, col),
                    "impact": round(float(val), 4),
                    "direction": "increases" if val > 0 else "decreases",
                })
            return factors
        except Exception as e:
            # Fallback: coefficient/feature-importance based explanation
            return self._fallback_explain(base_model, row_df, cols, friendly_names, top_n)

    def _fallback_explain(self, base_model, row_df, cols, friendly_names, top_n):
        factors = []
        if hasattr(base_model, "coef_"):
            importances = base_model.coef_[0]
        elif hasattr(base_model, "feature_importances_"):
            importances = base_model.feature_importances_
        else:
            importances = np.ones(len(cols))
        pairs = sorted(zip(cols, importances), key=lambda p: abs(p[1]), reverse=True)
        for col, val in pairs[:top_n]:
            factors.append({
                "feature": friendly_names.get(col, col),
                "impact": round(float(val), 4),
                "direction": "increases" if val > 0 else "decreases",
            })
        return factors

    @staticmethod
    def categorize(score_pct: float) -> str:
        if score_pct < 15:
            return "LOW"
        elif score_pct < 40:
            return "MODERATE"
        else:
            return "HIGH"


_engine_instance = None


def get_engine():
    global _engine_instance
    if _engine_instance is None:
        _engine_instance = RiskEngine()
    return _engine_instance
