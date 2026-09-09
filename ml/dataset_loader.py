"""
dataset_loader.py
------------------
Owner: Ananya (AIML module)

STEP 1 of the ML pipeline: load heart.csv into a pandas DataFrame and
verify it actually looks like the dataset we expect, before any
analysis or modelling touches it.

WHY THIS FILE EXISTS ON ITS OWN
--------------------------------
Every other ML script (EDA, preprocessing, training, evaluation) needs
the raw data. Instead of every script writing its own
`pd.read_csv(...)` call, they all import `load_heart_dataset()` from
here. That way:
  - There's exactly ONE place that knows the file path and the
    expected column names.
  - If the CSV ever moves, or a column gets renamed, we fix it once.
  - Every script gets the same validation "for free" (e.g. nobody
    accidentally trains a model on a corrupted/half-loaded file).

WHAT IS A "DataFrame"?
-----------------------
pandas is a Python library for working with tabular data (rows and
columns, like a spreadsheet). A `DataFrame` is pandas' name for that
spreadsheet-like table once it's loaded into memory. Each column has a
name (e.g. "age", "chol") and every row is one patient record.
"""

from pathlib import Path
import pandas as pd

# The 13 input features + 1 target column that heart.csv MUST contain,
# in the order described in the project brief.
EXPECTED_COLUMNS = [
    "age", "sex", "cp", "trestbps", "chol", "fbs", "restecg",
    "thalach", "exang", "oldpeak", "slope", "ca", "thal", "target",
]
TARGET_COLUMN = "target"

# Resolve the dataset path relative to this file, not the current
# working directory, so it works no matter where you run the script
# from (e.g. `python ml/train_model.py` vs `python -m ml.train_model`).
_ML_DIR = Path(__file__).resolve().parent
_PROJECT_ROOT = _ML_DIR.parent
DEFAULT_DATA_PATH = _PROJECT_ROOT / "data" / "heart.csv"


class DatasetLoadError(Exception):
    """Raised when heart.csv is missing or doesn't match what we expect."""


def load_heart_dataset(path: Path | str = DEFAULT_DATA_PATH) -> pd.DataFrame:
    """
    Load heart.csv into a pandas DataFrame and sanity-check it.

    Parameters
    ----------
    path : the CSV file location. Defaults to <project_root>/data/heart.csv.

    Returns
    -------
    pd.DataFrame with exactly the 14 expected columns.

    Raises
    ------
    DatasetLoadError if the file is missing, empty, or doesn't have the
    columns we expect. We raise a clear, specific error here rather
    than letting a confusing pandas/KeyError bubble up later in a
    training script — much easier to debug and explain to your
    professor.
    """
    path = Path(path)

    if not path.exists():
        raise DatasetLoadError(
            f"Could not find the dataset at: {path}\n"
            f"Please place the real heart.csv file at:\n"
            f"    {DEFAULT_DATA_PATH}\n"
            f"(i.e. inside the 'data/' folder at the project root)."
        )

    df = pd.read_csv(path)

    if df.empty:
        raise DatasetLoadError(f"The file at {path} was read but contains no rows.")

    missing_cols = [c for c in EXPECTED_COLUMNS if c not in df.columns]
    if missing_cols:
        raise DatasetLoadError(
            "heart.csv is missing expected column(s): "
            f"{missing_cols}\n"
            f"Columns found in the file: {list(df.columns)}\n"
            f"Expected columns: {EXPECTED_COLUMNS}"
        )

    extra_cols = [c for c in df.columns if c not in EXPECTED_COLUMNS]
    if extra_cols:
        # Not necessarily an error — just flag it so nothing is silently
        # ignored or misused.
        print(f"[dataset_loader] Note: found unexpected extra column(s) {extra_cols}. "
              f"They will be kept in the DataFrame but ML scripts should "
              f"explicitly decide whether to use them.")

    # Keep a consistent column order everywhere downstream.
    ordered_cols = EXPECTED_COLUMNS + extra_cols
    df = df[ordered_cols]

    return df


def dataset_summary(df: pd.DataFrame) -> dict:
    """
    A quick, honest snapshot of the dataset — no interpretation, just
    facts. Useful as the very first thing to print/log when the
    dataset is loaded, and as a building block for the EDA script.
    """
    return {
        "n_rows": len(df),
        "n_columns": df.shape[1],
        "columns": list(df.columns),
        "missing_values_total": int(df.isna().sum().sum()),
        "duplicate_rows": int(df.duplicated().sum()),
        "unique_rows": int(len(df) - df.duplicated().sum()),
        "target_value_counts": df[TARGET_COLUMN].value_counts().to_dict()
        if TARGET_COLUMN in df.columns else None,
    }


if __name__ == "__main__":
    # Running `python ml/dataset_loader.py` directly is a quick way to
    # confirm the file is in the right place and looks correct, without
    # running the full pipeline.
    try:
        data = load_heart_dataset()
        print(f"Loaded heart.csv successfully from: {DEFAULT_DATA_PATH}")
        for key, value in dataset_summary(data).items():
            print(f"  {key}: {value}")
    except DatasetLoadError as exc:
        print(f"[dataset_loader] ERROR: {exc}")
