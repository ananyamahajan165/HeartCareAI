# data/

Place the real project dataset here as:

    data/heart.csv

Expected shape: 1025 rows × 14 columns
Expected columns (in this order):

    age, sex, cp, trestbps, chol, fbs, restecg, thalach, exang,
    oldpeak, slope, ca, thal, target

`ml/dataset_loader.py` reads from this exact path and will raise a
clear error (not a confusing pandas traceback) if the file is missing
or doesn't match this shape/columns.

Do not commit any other "heart disease" dataset here under this
filename — the whole team's analysis and the final report depend on
this being the one real dataset.
