"""
FitVision AI - Runtime Form-Quality Classifier

Loads the trained Random Forest model and predicts a 'good' / 'needs_correction'
label from the per-rep ml_features dict produced by the rep counter
(rom, min_angle, duration, smoothness).
"""
import os
import joblib
import pandas as pd
from app.config import FORM_MODEL_PATH

FEATURE_ORDER = ["rom", "min_angle", "duration", "smoothness"]

_model = None


def _load_model():
    global _model
    if _model is None:
        if not os.path.exists(FORM_MODEL_PATH):
            return None
        _model = joblib.load(FORM_MODEL_PATH)
    return _model


def predict_form_quality(ml_features: dict) -> str | None:
    """
    Returns 'good', 'needs_correction', or None if the model isn't available
    or features are incomplete (fails safe - live app still works without ML).
    """
    model = _load_model()
    if model is None or ml_features is None:
        return None
    try:
        x = pd.DataFrame([[ml_features.get(f, 0.0) for f in FEATURE_ORDER]], columns=FEATURE_ORDER)
        return model.predict(x)[0]
    except Exception:
        return None


def is_model_available() -> bool:
    return os.path.exists(FORM_MODEL_PATH)
