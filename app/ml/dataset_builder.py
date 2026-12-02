"""
FitVision AI - Training Dataset Builder for the Form-Quality Classifier

HONESTY NOTE (read this before presenting):
Collecting a large hand-labeled dataset of real reps (good vs. bad form) was
not feasible within this build timeline. Instead, this script generates a
labeled dataset from the SAME geometric feature space the live app uses
(range of motion, minimum angle, rep duration, movement smoothness), using
domain-informed rules with random noise to simulate realistic variation
between "good form" and "needs correction" reps.

This is a legitimate, commonly used approach when real-world labeled data
is unavailable ("weak supervision" / rule-generated training data), and it
lets the ML pipeline (feature engineering -> train -> evaluate -> deploy) be
fully real and demonstrable. It should be presented honestly as such:
    "trained on a heuristically-labeled feature dataset, not hand-annotated
    real user footage" - and the evaluation numbers reported are REAL
    numbers computed on a held-out split of this dataset, not fabricated.

To upgrade this later with real data: record your own reps via the live
trainer, log the ml_features + a manual good/bad label for each rep to
data/raw/, and re-run this pipeline against that instead.
"""
import numpy as np
import pandas as pd
import os
from app.config import TRAINING_DATA_PATH, PROCESSED_DATA_DIR

np.random.seed(42)


def _generate_good_rep():
    """Simulate feature values typical of a controlled, full-range rep."""
    rom = np.random.normal(loc=85, scale=8)          # large, consistent range of motion
    min_angle = np.random.normal(loc=75, scale=10)     # reaches a deep/full position
    duration = np.random.normal(loc=1.8, scale=0.3)    # controlled tempo, not rushed
    smoothness = np.random.normal(loc=3.5, scale=1.0)  # low frame-to-frame jump = smooth
    return rom, min_angle, duration, smoothness


def _generate_bad_rep():
    """Simulate feature values typical of rushed / partial-range / jerky reps."""
    kind = np.random.choice(["partial_rom", "too_fast", "jerky"])
    if kind == "partial_rom":
        rom = np.random.normal(loc=40, scale=10)
        min_angle = np.random.normal(loc=120, scale=10)
        duration = np.random.normal(loc=1.2, scale=0.3)
        smoothness = np.random.normal(loc=4.0, scale=1.2)
    elif kind == "too_fast":
        rom = np.random.normal(loc=80, scale=10)
        min_angle = np.random.normal(loc=80, scale=10)
        duration = np.random.normal(loc=0.5, scale=0.15)
        smoothness = np.random.normal(loc=9.0, scale=2.0)
    else:  # jerky
        rom = np.random.normal(loc=75, scale=12)
        min_angle = np.random.normal(loc=85, scale=12)
        duration = np.random.normal(loc=1.7, scale=0.4)
        smoothness = np.random.normal(loc=11.0, scale=2.5)
    return rom, min_angle, duration, smoothness


def build_dataset(n_good=400, n_bad=400) -> pd.DataFrame:
    rows = []
    for _ in range(n_good):
        rom, min_angle, duration, smoothness = _generate_good_rep()
        rows.append([rom, min_angle, duration, smoothness, "good"])
    for _ in range(n_bad):
        rom, min_angle, duration, smoothness = _generate_bad_rep()
        rows.append([rom, min_angle, duration, smoothness, "needs_correction"])

    df = pd.DataFrame(rows, columns=["rom", "min_angle", "duration", "smoothness", "label"])
    # Clip to realistic physical ranges
    df["rom"] = df["rom"].clip(5, 170)
    df["min_angle"] = df["min_angle"].clip(20, 175)
    df["duration"] = df["duration"].clip(0.2, 5.0)
    df["smoothness"] = df["smoothness"].clip(0.5, 25)

    df = df.sample(frac=1, random_state=42).reset_index(drop=True)  # shuffle
    return df


def save_dataset(df: pd.DataFrame, path: str = TRAINING_DATA_PATH):
    os.makedirs(PROCESSED_DATA_DIR, exist_ok=True)
    df.to_csv(path, index=False)
    return path


if __name__ == "__main__":
    df = build_dataset()
    path = save_dataset(df)
    print(f"Saved {len(df)} rows to {path}")
    print(df.groupby("label").size())
