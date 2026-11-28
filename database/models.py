"""HeartGuard AI — Database Models"""
from datetime import datetime
import hashlib

from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    profile = db.relationship("PatientProfile", backref="user", uselist=False,
                               cascade="all, delete-orphan")
    family_history = db.relationship("FamilyHistory", backref="user", uselist=False,
                                      cascade="all, delete-orphan")
    assessments = db.relationship("Assessment", backref="user",
                                   cascade="all, delete-orphan",
                                   order_by="Assessment.timestamp")

    def set_password(self, password):
        method = "scrypt" if hasattr(hashlib, "scrypt") else "pbkdf2:sha256:600000"
        self.password_hash = generate_password_hash(password, method=method)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class PatientProfile(db.Model):
    __tablename__ = "patient_profiles"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    age = db.Column(db.Float)
    sex = db.Column(db.String(10))
    height_cm = db.Column(db.Float)
    weight_kg = db.Column(db.Float)
    smoking_status = db.Column(db.String(20))
    physical_activity = db.Column(db.String(30))
    sleep_hours = db.Column(db.Float)
    stress_level = db.Column(db.String(20))
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    @property
    def bmi(self):
        if self.height_cm and self.weight_kg:
            h_m = self.height_cm / 100
            return round(self.weight_kg / (h_m ** 2), 1)
        return None


class FamilyHistory(db.Model):
    __tablename__ = "family_history"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    parent_premature_cvd = db.Column(db.Boolean, default=False)
    sibling_cvd = db.Column(db.Boolean, default=False)
    stroke_history = db.Column(db.Boolean, default=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def risk_multiplier(self):
        """ACC/AHA-style guideline enhancer: additive, bounded, transparent.
        This NEVER touches the ML feature vector — it's applied to the
        calibrated score afterward, and is clearly labeled to the user."""
        bump = 0.0
        if self.parent_premature_cvd:
            bump += 0.04
        if self.sibling_cvd:
            bump += 0.02
        if self.stroke_history:
            bump += 0.02
        return min(bump, 0.08)  # capped at +8 percentage points


class Assessment(db.Model):
    __tablename__ = "assessments"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    mode = db.Column(db.String(20))  # 'home' or 'clinical'
    model_name = db.Column(db.String(60))
    input_snapshot = db.Column(db.JSON)
    raw_probability = db.Column(db.Float)
    calibrated_score = db.Column(db.Float)  # 0-100 scale, after family-history enhancer
    risk_category = db.Column(db.String(20))  # LOW / MODERATE / HIGH
    shap_top_factors = db.Column(db.JSON)


class Simulation(db.Model):
    __tablename__ = "simulations"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    base_assessment_id = db.Column(db.Integer, db.ForeignKey("assessments.id"))
    modified_inputs = db.Column(db.JSON)
    simulated_score = db.Column(db.Float)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
