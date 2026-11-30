# HeartGuard AI
### Cardiovascular Risk Assessment & Interactive AIML Learning Hub

HeartGuard AI is an academic B.Tech project. It combines an existing Flask cardiovascular risk-assessment application with interactive, data-backed demonstrations of common Artificial Intelligence and Machine Learning syllabus topics.

> **Medical disclaimer:** This educational prototype is not a medical device, has not been clinically validated, and does not diagnose, treat, or prevent disease. Its model outputs are not medical advice and must not replace a qualified healthcare professional.

## Team

| Roll No. | Name |
|---|---|
| 2410990917 | Amisha |
| 2410990919 | Ananya |
| 2410990934 | Anuradha |
| 2410990935 | Anushka |

## Problem statement

Students need a transparent way to demonstrate how supervised learning, unsupervised learning, evaluation, association rules, dimensionality reduction, and reinforcement learning work in practice. The project keeps its original cardiovascular prediction workflow while providing interactive university-syllabus labs that train models and calculate results rather than displaying hardcoded scores.

## Objectives

- Preserve the existing Home and Clinical cardiovascular assessment modes and saved model artifacts.
- Demonstrate commonly taught AIML algorithms using appropriate datasets and computed metrics.
- Explain the data, algorithm, assumptions, and limitations alongside each experiment.
- Support practical model evaluation and viva preparation.
- Clearly distinguish academic model outputs from medical diagnoses.

## Technology stack

- **Backend:** Python 3, Flask, Flask-SQLAlchemy
- **Machine learning/data:** scikit-learn, NumPy, Pandas, joblib, SHAP
- **Database:** SQLite
- **Frontend:** Jinja2, HTML, CSS, vanilla JavaScript, Chart.js
- **Existing prediction models:** serialized scikit-learn models under `ml/home/` and `ml/clinical/`

No new third-party dependencies are required for the AIML labs; they use packages already listed in `requirements.txt`.

## Project architecture

```text
Browser (Jinja pages, vanilla JS, Chart.js)
        │
        ├── Existing HTML routes ── user/account and cardiovascular assessment
        └── JSON routes (/api/aiml/*)
                    │
             utils/aiml_labs.py
                    │
         scikit-learn / NumPy / Pandas

Existing prediction flow:
Home / Clinical forms → Flask validation → utils/risk_engine.py
                      → saved model artifacts → SQLite assessments
```

The learning hub is available at `/aiml`. Its endpoints are:

| Endpoint | Demonstration |
|---|---|
| `POST /api/aiml/regression` | Simple, multiple, and polynomial regression |
| `POST /api/aiml/classification` | Six classifiers, comparison, probabilities, and evaluation |
| `POST /api/aiml/complexity` | Decision-tree train/test accuracy by depth |
| `POST /api/aiml/clustering` | K-Means, agglomerative clustering, DBSCAN, plus elbow/silhouette curve for choosing K |
| `POST /api/aiml/association` | Apriori, FP-Growth, association rules, and basket suggestions |
| `POST /api/aiml/pca` | PCA explained/cumulative variance and projection |
| `POST /api/aiml/reinforcement` | Tabular Q-learning grid world |

## Existing cardiovascular application

- **Home screening** (`/home-screening`): age, body measurements, blood pressure, lifestyle, and family-history inputs.
- **Clinical mode** (`/clinical-mode`): clinical-report features from the UCI Heart Disease workflow.
- **Prediction reports** (`/result/<id>`): existing model estimate, explanation factors, and input snapshot.
- **Digital twin** (`/digital-twin`), **trajectory** (`/trajectory`), and **what-if simulator** (`/simulator`).
- Registration, login, patient profiles, family-history layer, and SQLite assessment history.
- Existing model benchmark/methodology page at `/methodology`.
- Home screening also includes review-before-applying voice transcription; SHAP-based explanation factors are shown on saved assessment reports.
- Family history is a separately disclosed post-model adjustment; it is not an input feature learned by the classifiers. What-if scenarios do not overwrite saved assessments.

The existing calibrated model files are loaded as before; the new teaching labs do not overwrite or retrain those artifacts.

## Dataset information

| Dataset | Use | Notes |
|---|---|---|
| `data/raw/cardio_train.csv` | Existing Home model and interactive classification/evaluation labs | 70,000 source records. The lab cleans implausible measurements and uses a reproducible stratified sample of up to 4,000 rows. |
| `data/raw/heart_uci_920.csv` | Existing Clinical model | UCI multicenter heart disease dataset, 920 source rows. |
| scikit-learn Diabetes progression | Regression lab | Bundled teaching dataset (442 observations); it is not the cardiovascular dataset. |
| scikit-learn Wine | Clustering and PCA | Bundled numeric teaching dataset (178 observations, 13 features). |
| Bundled illustrative grocery baskets | Apriori, FP-Growth, and recommendation demo | 16 small example transactions; intended only to explain the algorithms. |
| Fixed grid-world | Q-learning | Small 5×5 educational environment, not a medical or real-world controller. |

## Algorithms and modules

### Regression

Simple linear regression, multiple linear regression, and degree-2 polynomial regression train on a fixed train/test split. The lab supports feature selection and reports MAE, MSE, RMSE, R², and an actual-versus-predicted chart.

### Classification and comparison

Logistic Regression, K-Nearest Neighbours, Decision Tree, Random Forest, Gaussian Naive Bayes, and Support Vector Machine train on the cardiovascular teaching sample. The UI shows accuracy, precision, recall, F1, a confusion-matrix heatmap, cross-validation comparison, supported model-specific feature importance, and held-out predictions/probabilities.

### Evaluation and validation

The classification lab reports a held-out test result and stratified 3-fold cross-validation mean and standard deviation. A separate decision-tree-depth experiment displays training versus testing accuracy and labels each depth as underfitting, good fit, or overfitting as a practical model-complexity/bias-variance demonstration.

### Clustering

K-Means, agglomerative hierarchical clustering, and DBSCAN operate on selected standardized Wine features. The lab reports cluster sizes and silhouette score where defined, and visualizes labels in a two-component PCA projection.

### Association rules and recommendation

Apriori and an FP-tree-based FP-Growth implementation mine frequent itemsets. Rules report support, confidence, and lift. A simple recommendation demo ranks co-occurring basket items; it is not personalized and makes no causal claims.

### PCA

PCA runs on the standardized Wine dataset. Choose a retained component count and inspect individual/cumulative explained variance and the first two components.

### Reinforcement learning

The grid-world Q-learning demonstration exposes episode count, learning rate, discount factor, and exploration rate. The learned path, rewards, and success rate are calculated from the training run.

### Ethics and explainability

The learning hub discusses privacy, security, dataset bias, fairness, transparency, SHAP limitations, human oversight, healthcare AI limitations, and future trends with project-specific examples.

## Installation

Requirements: Python 3 and pip.

```bash
cd "HeartGuardAI 3"
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
```

The existing prediction artifacts are included. Optional model retraining is documented in `ml/home/train_home.py` and `ml/clinical/train_clinical.py`; retraining overwrites those artifacts, so back them up first if preservation is required.

## Execution

```bash
python app.py
```

Open `http://127.0.0.1:5000/`, then choose **AIML Labs** from the navigation. The educational hub and its API demonstrations do not require an account. Create an account to use the original saved-assessment features.

For local development, set a private `SECRET_KEY` environment variable rather than using the built-in development fallback.

## Results

Lab results are calculated when each control is run; they are not stored as fixed benchmark claims. The classification lab uses a deterministic sample/split and returns computed model comparison metrics, cross-validation results, and test predictions. Regression, clustering, association, PCA, and Q-learning results are computed by their respective algorithms.

The existing `/methodology` page continues to show benchmarks stored with the original trained cardiovascular models. Those values describe the existing training runs and should not be interpreted as clinical validation.

### Screenshots

**AIML learning hub**

![HeartGuard AI AIML hub](static/images/aiml-dashboard.png)

**Classification comparison, metrics, and confusion matrix**

![HeartGuard AI classification lab](static/images/classification-lab.png)

These are real browser captures of the interactive app; the classification image includes computed model metrics and predictions from its reproducible teaching sample.

## Testing

Install `requirements.txt`, then run:

```bash
python -m unittest discover -s tests -v
```

The tests cover lab calculations, algorithm agreement, input validation, and Flask route integration. Manual browser review is also recommended for chart rendering and responsive layout.

## Limitations

- The project is educational; its datasets, models, explanations, and probabilities are not clinically validated.
- The saved cardiovascular models were retrained with the pinned `requirements.txt` versions (scikit-learn 1.5.1), so artifacts and libraries match. If you upgrade scikit-learn, re-run `ml/home/train_home.py` and `ml/clinical/train_clinical.py`.
- A reproducible held-out split and 3-fold cross-validation are demonstrations, not independent external validation.
- The interactive classification lab is capped at 4,000 cleaned rows for response time.
- The bundled transaction sample is small and illustrative; its association rules are not general market research.
- Cluster labels depend on selected features and parameters; they are not diagnoses.
- SHAP and feature-importance values describe model behavior, not causation.
- The original app uses a local SQLite database and should not be deployed with its development secret or without production security review.
- Chart.js is loaded from the existing CDN dependency in `templates/base.html`; an offline deployment needs a locally hosted copy.

## Future scope

- Add automated responsive-browser testing and user-facing accessibility review.
- Expand the association-rule dataset and allow transparent user-supplied teaching transactions.
- Add confidence intervals, threshold selection, calibration plots, and more evaluation visualizations.
- Improve data provenance, subgroup evaluation, privacy controls, and security hardening.
- Consider external healthcare validation only under appropriate governance, consent, and expert oversight.

## References

- scikit-learn documentation: https://scikit-learn.org/stable/
- scikit-learn built-in datasets: https://scikit-learn.org/stable/datasets/
- UCI Machine Learning Repository, Heart Disease: https://archive.ics.uci.edu/dataset/45/heart+disease
- Pandas documentation: https://pandas.pydata.org/docs/
- NumPy documentation: https://numpy.org/doc/
- Han, J., Kamber, M., & Pei, J. *Data Mining: Concepts and Techniques*. Morgan Kaufmann.
- Lundberg, S. M., & Lee, S.-I. “A Unified Approach to Interpreting Model Predictions.” NeurIPS, 2017.

## Viva guide

See [`AIML_VIVA_PREPARATION.md`](AIML_VIVA_PREPARATION.md) for short questions and answers covering the project, algorithms, evaluation, ethics, and demonstration checklist.
