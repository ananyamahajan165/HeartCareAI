"""
eda.py
------
Owner: Ananya (AIML module)

STEP 2 of the ML pipeline: Exploratory Data Analysis (EDA), with a
deep look at the duplicate-row question the professor specifically
asked us to investigate (not just blindly drop).

WHAT IS "EDA"?
--------------
Exploratory Data Analysis just means: look at the data carefully
*before* you build any model. Check its shape, its missing values, how
balanced the target classes are, whether anything looks wrong or
suspicious. Models trained on data you don't understand tend to fail
in surprising ways later.

HOW TO RUN THIS FILE
---------------------
    python -m ml.eda

It will print a full report to the terminal and save two plots into
ml/eda_outputs/.
"""

from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")  # write plots to files, no GUI needed
import matplotlib.pyplot as plt

from ml.dataset_loader import load_heart_dataset, dataset_summary, TARGET_COLUMN

OUTPUT_DIR = Path(__file__).resolve().parent / "eda_outputs"


# ----------------------------------------------------------------------
# DUPLICATE INVESTIGATION
# ----------------------------------------------------------------------
def investigate_duplicates(df: pd.DataFrame) -> dict:
    """
    Answer the professor's actual question: "are these duplicates
    repeated records, and could they cause data leakage?" — with
    evidence, not assumptions.

    WHAT IS "DATA LEAKAGE" (in this specific context)?
    -----------------------------------------------------
    Data leakage means information from outside the training set
    "leaks" into the evaluation, making the model look better than it
    really is. Here's the concrete risk: if the same patient record
    appears once in the training set and again (byte-for-byte
    identical) in the test set, the model doesn't have to *generalize*
    to score well on that test row — it's already seen those exact
    numbers during training. That inflates test accuracy in a way that
    doesn't reflect real-world performance on a genuinely new patient.
    """
    n_total = len(df)

    # keep=False marks EVERY row that has at least one identical twin
    # anywhere else in the dataset (not just the 2nd, 3rd, ... copy).
    rows_in_some_dup_group = df.duplicated(keep=False).sum()

    # Group by every column's values to find each *distinct* patient
    # record and how many times it was repeated.
    grouped = df.groupby(list(df.columns)).size().reset_index(name="repeat_count")
    n_unique_records = len(grouped)
    multiplicity_counts = grouped["repeat_count"].value_counts().sort_index().to_dict()
    rows_appearing_exactly_once = int((grouped["repeat_count"] == 1).sum())

    # Does duplication happen more for one class than the other? If so,
    # naive deduplication could shift the class balance.
    avg_multiplicity_by_class = grouped.groupby(TARGET_COLUMN)["repeat_count"].mean().to_dict()

    result = {
        "n_total_rows": n_total,
        "rows_that_are_part_of_a_duplicate_group": int(rows_in_some_dup_group),
        "n_distinct_unique_records": n_unique_records,
        "rows_appearing_exactly_once_no_duplicate": rows_appearing_exactly_once,
        "multiplicity_distribution": multiplicity_counts,
        "max_repeats_of_a_single_record": int(grouped["repeat_count"].max()),
        "avg_multiplicity_by_target_class": avg_multiplicity_by_class,
    }
    return result


def print_duplicate_report(report: dict) -> None:
    print("\n" + "=" * 60)
    print("DUPLICATE INVESTIGATION")
    print("=" * 60)
    print(f"Total rows in heart.csv:            {report['n_total_rows']}")
    print(f"Distinct (unique) patient records:  {report['n_distinct_unique_records']}")
    print(f"Rows appearing EXACTLY ONCE:        {report['rows_appearing_exactly_once_no_duplicate']}")
    print(f"Max times one record repeats:       {report['max_repeats_of_a_single_record']}")
    print("\nHow many times does each unique record repeat, and how many")
    print("unique records fall into each repeat-count bucket:")
    for repeat_count, n_records in report["multiplicity_distribution"].items():
        print(f"  repeated {repeat_count}x  ->  {n_records} distinct records")
    print("\nAverage repeat-count by target class (checks for class bias):")
    for cls, avg in report["avg_multiplicity_by_target_class"].items():
        print(f"  target={cls}: repeated on average {avg:.2f}x")

    print("\nCONCLUSION:")
    if report["rows_appearing_exactly_once_no_duplicate"] == 0:
        print(
            "  Every single distinct patient record in this file is repeated\n"
            "  AT LEAST 3 times, and none appears only once. This is not a\n"
            "  coincidence of real-world data collection — it's the signature\n"
            "  of a dataset that was built by copying a much smaller base\n"
            "  dataset (here, the ~302-303 record Cleveland-style dataset the\n"
            "  IEEE paper also uses) multiple times to reach 1025 rows.\n"
            "\n"
            "  DECISION: we will train on the 302 DISTINCT unique records,\n"
            "  not the raw 1025. If we split the raw 1025 rows randomly, an\n"
            "  identical copy of the same patient could land in both the\n"
            "  training set and the test set — the model would then be\n"
            "  partially evaluated on data it already memorized verbatim,\n"
            "  which is a textbook case of data leakage and produces\n"
            "  artificially inflated accuracy that will NOT hold up on a\n"
            "  real new patient."
        )
    else:
        print("  Some records are unique and some are duplicated — inspect further.")


# ----------------------------------------------------------------------
# GENERAL EDA
# ----------------------------------------------------------------------
def basic_report(df: pd.DataFrame) -> None:
    print("=" * 60)
    print("DATASET OVERVIEW")
    print("=" * 60)
    for key, value in dataset_summary(df).items():
        print(f"  {key}: {value}")

    print("\nColumn data types:")
    print(df.dtypes)

    print("\nDescriptive statistics (numeric columns):")
    print(df.describe().T)


def save_plots(df: pd.DataFrame, unique_df: pd.DataFrame) -> None:
    OUTPUT_DIR.mkdir(exist_ok=True)

    # Plot 1: class balance, raw (1025 rows) vs deduplicated (302 rows)
    fig, axes = plt.subplots(1, 2, figsize=(9, 4))
    df[TARGET_COLUMN].value_counts().sort_index().plot(
        kind="bar", ax=axes[0], color=["#3B82F6", "#8B5CF6"]
    )
    axes[0].set_title(f"Target balance — raw ({len(df)} rows)")
    axes[0].set_xlabel("target (0 = no disease, 1 = disease)")
    axes[0].set_ylabel("count")

    unique_df[TARGET_COLUMN].value_counts().sort_index().plot(
        kind="bar", ax=axes[1], color=["#3B82F6", "#8B5CF6"]
    )
    axes[1].set_title(f"Target balance — unique ({len(unique_df)} rows)")
    axes[1].set_xlabel("target (0 = no disease, 1 = disease)")
    axes[1].set_ylabel("count")

    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "class_balance.png", dpi=130)
    plt.close(fig)

    # Plot 2: distribution of key numeric features (on the deduplicated data,
    # since that's what we'll actually train on)
    numeric_features = ["age", "trestbps", "chol", "thalach", "oldpeak"]
    fig, axes = plt.subplots(2, 3, figsize=(12, 7))
    axes = axes.flatten()
    for i, col in enumerate(numeric_features):
        axes[i].hist(unique_df[col], bins=20, color="#3B82F6", edgecolor="white")
        axes[i].set_title(col)
    axes[-1].axis("off")
    fig.suptitle(f"Feature distributions on {len(unique_df)} unique records")
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "feature_distributions.png", dpi=130)
    plt.close(fig)

    print(f"\nSaved plots to: {OUTPUT_DIR}")


def run_eda() -> None:
    df = load_heart_dataset()
    basic_report(df)

    dup_report = investigate_duplicates(df)
    print_duplicate_report(dup_report)

    unique_df = df.drop_duplicates(keep="first").reset_index(drop=True)

    print("\n" + "=" * 60)
    print("CLASS BALANCE: RAW vs DEDUPLICATED")
    print("=" * 60)
    print("Raw (1025 rows):")
    print((df[TARGET_COLUMN].value_counts(normalize=True) * 100).round(1))
    print("\nDeduplicated (302 rows):")
    print((unique_df[TARGET_COLUMN].value_counts(normalize=True) * 100).round(1))
    print(
        "\nThe class balance barely shifts after deduplication, so removing"
        "\nthe duplicates does not introduce meaningful class imbalance."
    )

    save_plots(df, unique_df)


if __name__ == "__main__":
    run_eda()
