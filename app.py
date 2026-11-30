"""
HeartGuard AI — Adaptive Cardiovascular Risk Assessment & Prevention
Academic B.Tech capstone prototype. NOT a diagnostic medical device.
"""
import os
import json
from functools import wraps
from datetime import datetime

from flask import (
    Flask, render_template, request, redirect, url_for, session, jsonify, flash,
    send_from_directory,
)

from database.models import db, User, PatientProfile, FamilyHistory, Assessment, Simulation
from utils.validation import validate_numeric, validate_email
from utils.risk_engine import get_engine
from utils.aiml_labs import (
    association_lab,
    classification_lab,
    clustering_lab,
    complexity_lab,
    pca_lab,
    regression_lab,
    reinforcement_learning_lab,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "heartguard-dev-secret-change-in-prod")
app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{os.path.join(BASE_DIR, 'heartguard.db')}"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)


# ---------------------------------------------------------------- helpers
def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login", next=request.path))
        return f(*args, **kwargs)
    return wrapper


def current_user():
    uid = session.get("user_id")
    return db.session.get(User, uid) if uid else None


@app.context_processor
def inject_user():
    return {"current_user": current_user()}


# ---------------------------------------------------------------- overview / auth
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/methodology")
def methodology():
    engine = get_engine()
    return render_template("methodology.html",
                            home_meta=engine.home_meta,
                            clin_meta=engine.clin_meta)


@app.route("/aiml")
def aiml_hub():
    return render_template("aiml_lab.html")


@app.route("/aiml-viva-guide")
def viva_guide():
    return send_from_directory(BASE_DIR, "AIML_VIVA_PREPARATION.md", as_attachment=True)


def _aiml_response(lab, payload=None):
    if payload is None:
        payload = request.get_json()
    if not isinstance(payload, dict):
        return jsonify({"error": "Send the lab settings as a JSON object."}), 400
    try:
        return jsonify(lab(payload))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400


@app.route("/api/aiml/regression", methods=["POST"])
def api_aiml_regression():
    return _aiml_response(regression_lab)


@app.route("/api/aiml/classification", methods=["POST"])
def api_aiml_classification():
    return _aiml_response(classification_lab)


@app.route("/api/aiml/clustering", methods=["POST"])
def api_aiml_clustering():
    return _aiml_response(clustering_lab)


@app.route("/api/aiml/association", methods=["POST"])
def api_aiml_association():
    return _aiml_response(association_lab)


@app.route("/api/aiml/pca", methods=["POST"])
def api_aiml_pca():
    return _aiml_response(pca_lab)


@app.route("/api/aiml/reinforcement", methods=["POST"])
def api_aiml_reinforcement():
    return _aiml_response(reinforcement_learning_lab)


@app.route("/api/aiml/complexity", methods=["POST"])
def api_aiml_complexity():
    return _aiml_response(complexity_lab, {})


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not validate_email(email) or len(password) < 6:
            flash("Please provide a valid name, email, and a password of at least 6 characters.", "error")
            return render_template("register.html")

        if User.query.filter_by(email=email).first():
            flash("An account with that email already exists.", "error")
            return render_template("register.html")

        user = User(name=name, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        db.session.add(PatientProfile(user_id=user.id))
        db.session.add(FamilyHistory(user_id=user.id))
        db.session.commit()

        session["user_id"] = user.id
        return redirect(url_for("digital_twin"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            session["user_id"] = user.id
            return redirect(request.args.get("next") or url_for("digital_twin"))
        flash("Invalid email or password.", "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


# ---------------------------------------------------------------- HOME MODE
@app.route("/home-screening", methods=["GET", "POST"])
@login_required
def home_screening():
    if request.method == "POST":
        data = request.form
        errors = []

        age, e = validate_numeric("age", data.get("age"))
        if e: errors.append(e)
        height, e = validate_numeric("height", data.get("height"))
        if e: errors.append(e)
        weight, e = validate_numeric("weight", data.get("weight"))
        if e: errors.append(e)

        has_bp = data.get("has_bp") == "yes"
        if has_bp:
            ap_hi, e = validate_numeric("ap_hi", data.get("ap_hi"))
            if e: errors.append(e)
            ap_lo, e = validate_numeric("ap_lo", data.get("ap_lo"))
            if e: errors.append(e)
        else:
            # Age-adjusted population baseline — never fabricated as a "measurement",
            # clearly logged as an estimate in the input snapshot.
            ap_hi = 110 + (age or 40) * 0.5
            ap_lo = 70 + (age or 40) * 0.2

        if errors:
            for msg in errors:
                flash(msg, "error")
            return render_template("home_screening.html")

        gender_map = {"male": 2, "female": 1}
        chol_map = {"normal": 1, "above_normal": 2, "well_above_normal": 3}
        gluc_map = {"normal": 1, "above_normal": 2, "well_above_normal": 3}

        features = {
            "age_years": age,
            "gender": gender_map.get(data.get("sex"), 1),
            "height": height,
            "weight": weight,
            "bmi": round(weight / ((height / 100) ** 2), 1),
            "ap_hi": ap_hi,
            "ap_lo": ap_lo,
            "cholesterol": chol_map.get(data.get("cholesterol", "normal"), 1),
            "gluc": gluc_map.get(data.get("glucose", "normal"), 1),
            "smoke": 1 if data.get("smoking") == "smoker" else 0,
            "alco": 1 if data.get("alcohol") == "yes" else 0,
            "active": 1 if data.get("activity") == "active" else 0,
        }

        engine = get_engine()
        proba, shap_factors, model_name = engine.predict_home(features)

        user = current_user()

        # Update family history layer FIRST (independent of the ML feature vector)
        # so this submission's score reflects any newly-entered family history.
        fh = user.family_history or FamilyHistory(user_id=user.id)
        fh.parent_premature_cvd = data.get("parent_premature_cvd") == "on"
        fh.sibling_cvd = data.get("sibling_cvd") == "on"
        fh.stroke_history = data.get("stroke_history") == "on"
        db.session.add(fh)

        bump = fh.risk_multiplier()
        calibrated_score = round(min((proba + bump) * 100, 99.9), 1)
        category = engine.categorize(calibrated_score)

        snapshot = dict(features)
        snapshot["bp_estimated"] = not has_bp
        snapshot["family_history_bump_pct"] = round(bump * 100, 1)

        assessment = Assessment(
            user_id=user.id, mode="home", model_name=model_name,
            input_snapshot=snapshot, raw_probability=round(proba, 4),
            calibrated_score=calibrated_score, risk_category=category,
            shap_top_factors=shap_factors,
        )
        db.session.add(assessment)

        # Update rolling profile
        profile = user.profile or PatientProfile(user_id=user.id)
        profile.age = age
        profile.sex = data.get("sex")
        profile.height_cm = height
        profile.weight_kg = weight
        profile.smoking_status = data.get("smoking")
        profile.physical_activity = data.get("activity")
        profile.sleep_hours, _ = validate_numeric("sleep", data.get("sleep_hours"), allow_none=True)
        profile.stress_level = data.get("stress")
        db.session.add(profile)

        db.session.commit()
        return redirect(url_for("result", assessment_id=assessment.id))

    return render_template("home_screening.html")


# ---------------------------------------------------------------- CLINICAL MODE
@app.route("/clinical-mode", methods=["GET", "POST"])
@login_required
def clinical_mode():
    if request.method == "POST":
        data = request.form
        errors = []
        age, e = validate_numeric("age", data.get("age"))
        if e: errors.append(e)
        trestbps, e = validate_numeric("trestbps", data.get("trestbps"))
        if e: errors.append(e)
        chol, e = validate_numeric("chol", data.get("chol"))
        if e: errors.append(e)
        thalch, e = validate_numeric("thalch", data.get("thalch"))
        if e: errors.append(e)
        oldpeak, e = validate_numeric("oldpeak", data.get("oldpeak"))
        if e: errors.append(e)

        if errors:
            for msg in errors:
                flash(msg, "error")
            return render_template("clinical_mode.html")

        features = {
            "age": age,
            "sex": 1 if data.get("sex") == "male" else 0,
            "cp": int(data.get("cp", 0)),
            "trestbps": trestbps,
            "chol": chol,
            "fbs": 1 if data.get("fbs") == "high" else 0,
            "restecg": int(data.get("restecg", 0)),
            "thalch": thalch,
            "exang": 1 if data.get("exang") == "yes" else 0,
            "oldpeak": oldpeak,
            "slope": int(data.get("slope", 1)),
            "ca": int(data.get("ca", 0)),
            "thal": int(data.get("thal", 0)),
        }

        engine = get_engine()
        proba, shap_factors, model_name = engine.predict_clinical(features)

        user = current_user()
        fh = user.family_history
        bump = fh.risk_multiplier() if fh else 0.0
        calibrated_score = round(min((proba + bump) * 100, 99.9), 1)
        category = engine.categorize(calibrated_score)

        snapshot = dict(features)
        snapshot["family_history_bump_pct"] = round(bump * 100, 1)

        assessment = Assessment(
            user_id=user.id, mode="clinical", model_name=model_name,
            input_snapshot=snapshot, raw_probability=round(proba, 4),
            calibrated_score=calibrated_score, risk_category=category,
            shap_top_factors=shap_factors,
        )
        db.session.add(assessment)
        db.session.commit()
        return redirect(url_for("result", assessment_id=assessment.id))

    return render_template("clinical_mode.html")


@app.route("/result/<int:assessment_id>")
@login_required
def result(assessment_id):
    assessment = db.get_or_404(Assessment, assessment_id)
    if assessment.user_id != session["user_id"]:
        return redirect(url_for("digital_twin"))
    return render_template("result.html", a=assessment)


# ---------------------------------------------------------------- DIGITAL TWIN
@app.route("/digital-twin")
@login_required
def digital_twin():
    user = current_user()
    assessments = list(reversed(user.assessments))  # newest first
    latest = assessments[0] if assessments else None
    previous = assessments[1] if len(assessments) > 1 else None
    velocity = None
    if latest and previous:
        velocity = round(latest.calibrated_score - previous.calibrated_score, 1)
    return render_template("digital_twin.html", user=user, latest=latest,
                            previous=previous, velocity=velocity,
                            assessments=assessments[:10])


# ---------------------------------------------------------------- TRAJECTORY
@app.route("/trajectory")
@login_required
def trajectory():
    user = current_user()
    assessments = user.assessments  # oldest first
    chart_data = {
        "labels": [a.timestamp.strftime("%b %d, %Y") for a in assessments],
        "scores": [a.calibrated_score for a in assessments],
        "systolic": [
            a.input_snapshot.get("ap_hi") or a.input_snapshot.get("trestbps") or None
            for a in assessments
        ],
    }
    # Audit log: diff consecutive assessments
    audit = []
    for i in range(1, len(assessments)):
        prev, curr = assessments[i - 1], assessments[i]
        diffs = {}
        for key in set(prev.input_snapshot) & set(curr.input_snapshot):
            if prev.input_snapshot[key] != curr.input_snapshot[key]:
                diffs[key] = (prev.input_snapshot[key], curr.input_snapshot[key])
        audit.append({
            "from_date": prev.timestamp, "to_date": curr.timestamp,
            "delta": round(curr.calibrated_score - prev.calibrated_score, 1),
            "diffs": diffs,
        })
    return render_template("trajectory.html", assessments=assessments,
                            chart_data=chart_data, audit=list(reversed(audit)))


# ---------------------------------------------------------------- WHAT-IF SIMULATOR
@app.route("/simulator")
@login_required
def simulator():
    user = current_user()
    latest = user.assessments[-1] if user.assessments else None
    return render_template("simulator.html", latest=latest)


@app.route("/api/simulate", methods=["POST"])
@login_required
def api_simulate():
    user = current_user()
    latest = user.assessments[-1] if user.assessments else None
    if not latest:
        return jsonify({"error": "No baseline assessment found. Complete a screening first."}), 400

    payload = request.get_json()
    engine = get_engine()
    modified = dict(latest.input_snapshot)

    # Overlay simulated fields (whitelisted keys only, never persists to profile)
    for key in ("weight", "ap_hi", "sleep_hours", "smoke", "active", "bmi"):
        if key in payload:
            modified[key] = payload[key]
    if "weight" in payload and "height" in modified:
        modified["bmi"] = round(payload["weight"] / ((modified["height"] / 100) ** 2), 1)
    if latest.mode == "clinical" and "ap_hi" in payload:
        modified["trestbps"] = payload["ap_hi"]  # clinical model uses resting BP

    if latest.mode == "home":
        cols = engine.home_meta["feature_cols"]
        feat = {c: modified.get(c, 0) for c in cols}
        proba, _, _ = engine.predict_home(feat)
    else:
        cols = engine.clin_meta["feature_cols"]
        feat = {c: modified.get(c, 0) for c in cols}
        proba, _, _ = engine.predict_clinical(feat)

    fh = user.family_history
    bump = fh.risk_multiplier() if fh else 0.0
    simulated_score = round(min((proba + bump) * 100, 99.9), 1)
    delta = round(simulated_score - latest.calibrated_score, 1)

    sim = Simulation(user_id=user.id, base_assessment_id=latest.id,
                      modified_inputs=modified, simulated_score=simulated_score)
    db.session.add(sim)
    db.session.commit()

    return jsonify({
        "baseline_score": latest.calibrated_score,
        "simulated_score": simulated_score,
        "delta": delta,
        "category": engine.categorize(simulated_score),
    })


# ---------------------------------------------------------------- FAMILY HISTORY
@app.route("/family-history", methods=["POST"])
@login_required
def update_family_history():
    user = current_user()
    fh = user.family_history or FamilyHistory(user_id=user.id)
    fh.parent_premature_cvd = request.form.get("parent_premature_cvd") == "on"
    fh.sibling_cvd = request.form.get("sibling_cvd") == "on"
    fh.stroke_history = request.form.get("stroke_history") == "on"
    db.session.add(fh)
    db.session.commit()
    return redirect(request.referrer or url_for("digital_twin"))


# ---------------------------------------------------------------- VOICE (parsing endpoint)
@app.route("/api/parse-voice", methods=["POST"])
@login_required
def parse_voice():
    """Lightweight rule-based extraction from a speech transcript.
    Never auto-submits — always returns fields for user confirmation."""
    import re
    text = request.get_json().get("transcript", "").lower()
    extracted = {}

    m = re.search(r"(\d{1,3})\s*(?:years old|year old|y/o|yo)", text)
    if m: extracted["age"] = int(m.group(1))

    m = re.search(r"(\d{2,3})\s*(?:cm|centimeters|centimetres)", text)
    if m: extracted["height"] = int(m.group(1))

    m = re.search(r"(\d{2,3})\s*(?:kg|kilograms|kilos)", text)
    if m: extracted["weight"] = int(m.group(1))

    m = re.search(r"(\d{2,3})\s*(?:over|/)\s*(\d{2,3})", text)
    if m:
        extracted["ap_hi"] = int(m.group(1))
        extracted["ap_lo"] = int(m.group(2))
        extracted["has_bp"] = "yes"

    if "don't smoke" in text or "do not smoke" in text or "non-smoker" in text:
        extracted["smoking"] = "non_smoker"
    elif "smoke" in text:
        extracted["smoking"] = "smoker"

    if "female" in text or "woman" in text:
        extracted["sex"] = "female"
    elif "male" in text or "man" in text:
        extracted["sex"] = "male"

    if "active" in text or "exercise" in text:
        extracted["activity"] = "active"

    return jsonify({"extracted": extracted, "raw_transcript": text})


# ---------------------------------------------------------------- DB init
@app.cli.command("init-db")
def init_db():
    db.create_all()
    print("Database initialized.")


with app.app_context():
    db.create_all()


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
