"""Reusable, data-backed AIML demonstrations for the HeartGuard learning hub."""
from collections import Counter
from functools import lru_cache
from itertools import combinations
from pathlib import Path
import random

import numpy as np
import pandas as pd
from sklearn.cluster import AgglomerativeClustering, DBSCAN, KMeans
from sklearn.datasets import load_diabetes, load_wine
from sklearn.decomposition import PCA
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    recall_score,
    r2_score,
    silhouette_score,
)
from sklearn.model_selection import (
    StratifiedKFold,
    cross_val_score,
    train_test_split,
)
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures, StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier


BASE_DIR = Path(__file__).resolve().parent.parent
CARDIO_PATH = BASE_DIR / "data" / "raw" / "cardio_train.csv"
RANDOM_STATE = 42

CARDIO_FEATURES = [
    "age_years", "gender", "height", "weight", "bmi", "ap_hi", "ap_lo",
    "cholesterol", "gluc", "smoke", "alco", "active",
]
REGRESSION_FEATURES = list(load_diabetes().feature_names)
CLUSTERING_FEATURES = list(load_wine().feature_names)

TRANSACTIONS = [
    ["bread", "milk", "eggs"],
    ["bread", "milk", "butter"],
    ["bread", "eggs", "coffee"],
    ["milk", "eggs", "coffee"],
    ["bread", "milk", "eggs", "coffee"],
    ["bread", "butter", "coffee"],
    ["milk", "butter", "eggs"],
    ["bread", "milk", "butter", "eggs"],
    ["bread", "coffee"],
    ["milk", "coffee", "butter"],
    ["bread", "milk", "eggs"],
    ["eggs", "coffee", "butter"],
    ["bread", "milk", "coffee"],
    ["milk", "eggs", "butter"],
    ["bread", "eggs", "butter"],
    ["bread", "milk", "eggs", "butter", "coffee"],
]


def _bounded_int(value, name, minimum, maximum):
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        raise ValueError(f"{name} must be a whole number.") from None
    if str(value).strip() not in (str(parsed), f"{parsed}.0"):
        raise ValueError(f"{name} must be a whole number.")
    if not minimum <= parsed <= maximum:
        raise ValueError(f"{name} must be between {minimum} and {maximum}.")
    return parsed


def _bounded_float(value, name, minimum, maximum):
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{name} must be a number.") from None
    if not np.isfinite(parsed) or not minimum <= parsed <= maximum:
        raise ValueError(f"{name} must be between {minimum} and {maximum}.")
    return parsed


def _selected_features(value, valid_features, name, minimum=1, maximum=None):
    if not isinstance(value, list):
        raise ValueError(f"Select {name} from the available feature list.")
    if any(not isinstance(item, str) for item in value):
        raise ValueError(f"One or more selected {name} are not available.")
    selected = list(dict.fromkeys(value))
    if any(item not in valid_features for item in selected):
        raise ValueError(f"One or more selected {name} are not available.")
    upper = maximum if maximum is not None else len(valid_features)
    if not minimum <= len(selected) <= upper:
        raise ValueError(f"Select between {minimum} and {upper} {name}.")
    return selected


@lru_cache(maxsize=1)
def _cardio_data():
    if not CARDIO_PATH.is_file():
        raise FileNotFoundError(f"Cardiovascular dataset not found: {CARDIO_PATH}")
    frame = pd.read_csv(CARDIO_PATH, sep=";")
    frame["age_years"] = (frame["age"] / 365.25).round(1)
    frame["bmi"] = (frame["weight"] / (frame["height"] / 100) ** 2).round(1)
    frame = frame[
        frame["height"].between(120, 210)
        & frame["weight"].between(30, 200)
        & frame["ap_hi"].between(80, 220)
        & frame["ap_lo"].between(50, 140)
        & (frame["ap_hi"] >= frame["ap_lo"])
    ].dropna(subset=CARDIO_FEATURES + ["cardio"])
    return frame[CARDIO_FEATURES + ["cardio"]]


def _classification_data(features):
    data = _cardio_data()
    if len(data) > 4000:
        data, _ = train_test_split(
            data,
            train_size=4000,
            stratify=data["cardio"],
            random_state=RANDOM_STATE,
        )
    return data[features], data["cardio"].astype(int)


def _classification_models():
    return {
        "Logistic Regression": make_pipeline(
            StandardScaler(), LogisticRegression(max_iter=1000, random_state=RANDOM_STATE)
        ),
        "K-Nearest Neighbours": make_pipeline(
            StandardScaler(), KNeighborsClassifier(n_neighbors=7)
        ),
        "Decision Tree": DecisionTreeClassifier(max_depth=8, random_state=RANDOM_STATE),
        "Random Forest": RandomForestClassifier(
            n_estimators=100, max_depth=10, random_state=RANDOM_STATE, n_jobs=-1
        ),
        "Naive Bayes": make_pipeline(StandardScaler(), GaussianNB()),
        "Support Vector Machine": make_pipeline(
            StandardScaler(), SVC(probability=True, random_state=RANDOM_STATE)
        ),
    }


def _importance(model, features):
    estimator = model.steps[-1][1] if hasattr(model, "steps") else model
    if hasattr(estimator, "feature_importances_"):
        values = estimator.feature_importances_
    elif hasattr(estimator, "coef_"):
        values = np.mean(np.abs(estimator.coef_), axis=0)
    else:
        return []
    return [
        {"feature": features[index], "importance": round(float(values[index]), 5)}
        for index in np.argsort(values)[::-1][:10]
    ]


def _classification_model_metrics(y_true, y_pred):
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
    }


def classification_lab(payload):
    features = _selected_features(
        payload.get("features", CARDIO_FEATURES), CARDIO_FEATURES, "features"
    )
    selected_name = payload.get("model", "Random Forest")
    if not isinstance(selected_name, str) or selected_name not in _classification_models():
        raise ValueError("Choose one of the listed classification algorithms.")

    X, y = _classification_data(features)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, stratify=y, random_state=RANDOM_STATE
    )
    cv = StratifiedKFold(n_splits=3, shuffle=True, random_state=RANDOM_STATE)
    comparisons = []
    fitted = {}
    for name, model in _classification_models().items():
        scores = cross_val_score(model, X_train, y_train, cv=cv, scoring="accuracy", n_jobs=1)
        model.fit(X_train, y_train)
        predictions = model.predict(X_test)
        metrics = _classification_model_metrics(y_test, predictions)
        metrics.update({
            "model": name,
            "train_accuracy": round(float(accuracy_score(y_train, model.predict(X_train))), 4),
            "cv_accuracy": round(float(scores.mean()), 4),
            "cv_std": round(float(scores.std()), 4),
        })
        comparisons.append(metrics)
        fitted[name] = (model, predictions)

    model, predictions = fitted[selected_name]
    probabilities = model.predict_proba(X_test)[:, 1]
    sample_count = min(50, len(y_test))
    matrix = confusion_matrix(y_test, predictions, labels=[0, 1]).tolist()
    return {
        "dataset": "Cardiovascular Disease dataset (cleaned, stratified 4,000-row teaching sample)",
        "feature_names": features,
        "sample_count": int(len(X)),
        "selected_model": selected_name,
        "metrics": _classification_model_metrics(y_test, predictions),
        "train_accuracy": round(float(accuracy_score(y_train, model.predict(X_train))), 4),
        "test_accuracy": round(float(accuracy_score(y_test, predictions)), 4),
        "cross_validation": [
            {"model": row["model"], "mean_accuracy": row["cv_accuracy"], "std": row["cv_std"]}
            for row in comparisons
        ],
        "comparisons": comparisons,
        "confusion_matrix": matrix,
        "feature_importance": _importance(model, features),
        "predictions": [
            {
                "actual": int(y_test.iloc[index]),
                "predicted": int(predictions[index]),
                "probability": round(float(probabilities[index]), 4),
            }
            for index in range(sample_count)
        ],
    }


def regression_lab(payload):
    selected = _selected_features(
        payload.get("features", ["bmi", "bp"]), REGRESSION_FEATURES, "features",
        maximum=len(REGRESSION_FEATURES),
    )
    chosen_model = payload.get("model", "Compare all")
    model_names = [
        "Simple Linear Regression", "Multiple Linear Regression", "Polynomial Regression"
    ]
    if chosen_model != "Compare all" and chosen_model not in model_names:
        raise ValueError("Choose a listed regression algorithm.")

    dataset = load_diabetes()
    X = pd.DataFrame(dataset.data, columns=dataset.feature_names)[selected]
    y = dataset.target
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=RANDOM_STATE
    )

    scores = []
    chart_values = []
    chosen_prediction = None
    run_names = model_names if chosen_model == "Compare all" else [chosen_model]
    for name in run_names:
        if name == "Simple Linear Regression":
            used_features = selected[:1]
            estimator = LinearRegression()
            label = f"Simple Linear Regression ({used_features[0]})"
        elif name == "Multiple Linear Regression":
            used_features = selected
            estimator = LinearRegression()
            label = "Multiple Linear Regression"
        else:
            used_features = selected
            estimator = make_pipeline(
                PolynomialFeatures(degree=2, include_bias=False),
                StandardScaler(),
                LinearRegression(),
            )
            label = "Polynomial Regression (degree 2)"
        estimator.fit(X_train[used_features], y_train)
        predicted = estimator.predict(X_test[used_features])
        mse = mean_squared_error(y_test, predicted)
        scores.append({
            "model": label,
            "mae": round(float(mean_absolute_error(y_test, predicted)), 3),
            "mse": round(float(mse), 3),
            "rmse": round(float(np.sqrt(mse)), 3),
            "r2": round(float(r2_score(y_test, predicted)), 4),
        })
        if name == chosen_model or chosen_model == "Compare all":
            chosen_prediction = predicted
    ordering = np.argsort(y_test)
    for index in ordering[:60]:
        chart_values.append({
            "actual": round(float(y_test[index]), 2),
            "predicted": round(float(chosen_prediction[index]), 2),
        })
    return {
        "dataset": "Scikit-learn Diabetes progression teaching dataset (442 rows)",
        "features": selected,
        "models": scores,
        "actual_predicted": chart_values,
        "explanation": {
            "Simple Linear Regression": "Fits y = b0 + b1*x using one selected feature.",
            "Multiple Linear Regression": "Fits y = b0 + b1*x1 + ... + bp*xp using selected features.",
            "Polynomial Regression": "Adds degree-2 feature terms, then fits linear least squares.",
        },
    }


def clustering_lab(payload):
    features = _selected_features(
        payload.get("features", ["alcohol", "flavanoids"]),
        CLUSTERING_FEATURES,
        "features",
        minimum=2,
        maximum=6,
    )
    algorithm = payload.get("algorithm", "kmeans")
    if not isinstance(algorithm, str) or algorithm not in {"kmeans", "hierarchical", "dbscan"}:
        raise ValueError("Choose K-Means, Hierarchical, or DBSCAN.")
    clusters = _bounded_int(payload.get("clusters", 3), "Number of clusters", 2, 8)
    eps = _bounded_float(payload.get("eps", 0.8), "DBSCAN epsilon", 0.1, 5.0)
    min_samples = _bounded_int(payload.get("min_samples", 5), "DBSCAN minimum samples", 2, 20)

    wine = load_wine()
    raw = pd.DataFrame(wine.data, columns=wine.feature_names)[features]
    scaled = StandardScaler().fit_transform(raw)
    if algorithm == "kmeans":
        labels = KMeans(n_clusters=clusters, n_init=10, random_state=RANDOM_STATE).fit_predict(scaled)
        explanation = "K-Means assigns points to the nearest centroid and iteratively updates centroids."
    elif algorithm == "hierarchical":
        labels = AgglomerativeClustering(n_clusters=clusters).fit_predict(scaled)
        explanation = "Agglomerative clustering repeatedly merges the closest groups into a hierarchy."
    else:
        labels = DBSCAN(eps=eps, min_samples=min_samples).fit_predict(scaled)
        explanation = "DBSCAN groups dense neighborhoods; label -1 denotes noise/outlier points."

    non_noise = labels != -1
    valid_labels = np.unique(labels[non_noise])
    silhouette = None
    if len(valid_labels) > 1 and int(non_noise.sum()) > len(valid_labels):
        silhouette = round(float(silhouette_score(scaled[non_noise], labels[non_noise])), 4)
    embedding = PCA(n_components=2).fit_transform(scaled)
    sizes = Counter(int(label) for label in labels)
    elbow = []
    for k in range(2, 9):
        km = KMeans(n_clusters=k, n_init=10, random_state=RANDOM_STATE).fit(scaled)
        elbow.append({
            "k": k,
            "inertia": round(float(km.inertia_), 3),
            "silhouette": round(float(silhouette_score(scaled, km.labels_)), 4),
        })
    best_k = max(elbow, key=lambda row: row["silhouette"])["k"]
    return {
        "elbow": elbow,
        "best_k_by_silhouette": best_k,
        "dataset": "Scikit-learn Wine chemical analysis dataset (178 rows)",
        "algorithm": algorithm,
        "features": features,
        "silhouette_score": silhouette,
        "cluster_sizes": [
            {"cluster": label, "size": count}
            for label, count in sorted(sizes.items())
        ],
        "points": [
            {
                "x": round(float(embedding[index, 0]), 4),
                "y": round(float(embedding[index, 1]), 4),
                "cluster": int(labels[index]),
            }
            for index in range(len(labels))
        ],
        "explanation": explanation,
    }


def _apriori(transactions, minimum_count):
    counts = Counter(item for basket in transactions for item in basket)
    previous = {frozenset([item]): count for item, count in counts.items() if count >= minimum_count}
    found = dict(previous)
    size = 2
    while previous:
        prior_sets = list(previous)
        candidates = set()
        for first, second in combinations(prior_sets, 2):
            union = first | second
            if len(union) == size and all(
                frozenset(subset) in previous for subset in combinations(union, size - 1)
            ):
                candidates.add(union)
        current = {
            candidate: sum(candidate.issubset(basket) for basket in transactions)
            for candidate in candidates
        }
        current = {items: count for items, count in current.items() if count >= minimum_count}
        found.update(current)
        previous = current
        size += 1
    return found


class _FPNode:
    def __init__(self, item, count, parent):
        self.item = item
        self.count = count
        self.parent = parent
        self.children = {}
        self.links = []


def _fp_growth(transactions, minimum_count):
    patterns = {}

    def mine(baskets, suffix):
        frequencies = Counter(
            item for basket in baskets for item in basket
        )
        frequencies = {
            item: count for item, count in frequencies.items()
            if count >= minimum_count
        }
        if not frequencies:
            return

        root = _FPNode(None, 0, None)
        headers = {item: [] for item in frequencies}
        for basket in baskets:
            ordered = sorted(
                (item for item in basket if item in frequencies),
                key=lambda item: (-frequencies[item], item),
            )
            node = root
            for item in ordered:
                if item not in node.children:
                    child = _FPNode(item, 0, node)
                    node.children[item] = child
                    headers[item].append(child)
                node = node.children[item]
                node.count += 1

        for item in sorted(frequencies, key=lambda value: (frequencies[value], value)):
            pattern = suffix | frozenset([item])
            patterns[pattern] = frequencies[item]
            conditional_baskets = []
            for node in headers[item]:
                path = []
                parent = node.parent
                while parent is not None and parent.item is not None:
                    path.append(parent.item)
                    parent = parent.parent
                if path:
                    conditional_baskets.extend([path] * node.count)
            if conditional_baskets:
                mine(conditional_baskets, pattern)

    mine([set(basket) for basket in transactions], frozenset())
    return patterns


def _association_rules(itemsets, transaction_count, minimum_confidence):
    supports = {items: count / transaction_count for items, count in itemsets.items()}
    rules = []
    for items, support in supports.items():
        if len(items) < 2:
            continue
        for size in range(1, len(items)):
            for left_tuple in combinations(sorted(items), size):
                left = frozenset(left_tuple)
                right = items - left
                confidence = support / supports[left]
                if confidence >= minimum_confidence:
                    rules.append({
                        "antecedent": sorted(left),
                        "consequent": sorted(right),
                        "support": round(support, 3),
                        "confidence": round(confidence, 3),
                        "lift": round(confidence / supports[right], 3),
                    })
    return sorted(rules, key=lambda rule: (-rule["lift"], -rule["confidence"]))


def association_lab(payload):
    support = _bounded_float(payload.get("min_support", 0.2), "Minimum support", 0.05, 0.8)
    confidence = _bounded_float(
        payload.get("min_confidence", 0.5), "Minimum confidence", 0.1, 1.0
    )
    item = payload.get("recommend_for", "bread")
    products = {product for basket in TRANSACTIONS for product in basket}
    if not isinstance(item, str) or item not in products:
        raise ValueError("Choose an item present in the transaction dataset.")
    minimum_count = int(np.ceil(support * len(TRANSACTIONS)))
    apriori = _apriori(TRANSACTIONS, minimum_count)
    fp_growth = _fp_growth(TRANSACTIONS, minimum_count)
    rules = _association_rules(apriori, len(TRANSACTIONS), confidence)
    recommendations = []
    for rule in rules:
        if item in rule["antecedent"]:
            recommendations.extend(
                {"item": product, "confidence": rule["confidence"], "lift": rule["lift"]}
                for product in rule["consequent"] if product != item
            )
    recommendations = list({
        recommendation["item"]: recommendation for recommendation in recommendations
    }.values())
    recommendations.sort(key=lambda result: (-result["lift"], -result["confidence"]))
    return {
        "dataset": "16 clearly illustrative grocery-basket transactions (bundled with the project)",
        "transaction_count": len(TRANSACTIONS),
        "minimum_support": support,
        "minimum_confidence": confidence,
        "frequent_itemsets": [
            {"items": sorted(items), "support": round(count / len(TRANSACTIONS), 3)}
            for items, count in sorted(
                apriori.items(), key=lambda entry: (len(entry[0]), sorted(entry[0]))
            )
        ],
        "rules": rules[:30],
        "algorithm_comparison": {
            "Apriori frequent itemsets": len(apriori),
            "FP-Growth frequent itemsets": len(fp_growth),
            "itemset_counts_match": apriori == fp_growth,
        },
        "recommend_for": item,
        "recommendations": recommendations[:8],
    }


def pca_lab(payload):
    count = _bounded_int(
        payload.get("components", 2), "Number of components", 1, len(CLUSTERING_FEATURES)
    )
    wine = load_wine()
    standardized = StandardScaler().fit_transform(wine.data)
    pca = PCA(n_components=len(CLUSTERING_FEATURES)).fit(standardized)
    transformed = pca.transform(standardized)
    explained = pca.explained_variance_ratio_.tolist()
    cumulative = np.cumsum(explained).tolist()
    return {
        "dataset": "Scikit-learn Wine chemical analysis dataset (178 rows, 13 features)",
        "features": CLUSTERING_FEATURES,
        "selected_components": count,
        "explained_variance": [round(float(value), 5) for value in explained],
        "cumulative_variance": [round(float(value), 5) for value in cumulative],
        "selected_cumulative_variance": round(float(cumulative[count - 1]), 5),
        "points": [
            {
                "x": round(float(transformed[index, 0]), 4),
                "y": round(float(transformed[index, 1]), 4),
                "class": int(wine.target[index]),
            }
            for index in range(len(wine.target))
        ],
    }


def reinforcement_learning_lab(payload):
    episodes = _bounded_int(payload.get("episodes", 500), "Episodes", 50, 3000)
    learning_rate = _bounded_float(payload.get("learning_rate", 0.2), "Learning rate", 0.01, 1.0)
    discount = _bounded_float(payload.get("discount_factor", 0.95), "Discount factor", 0.0, 1.0)
    epsilon = _bounded_float(payload.get("exploration_rate", 0.2), "Exploration rate", 0.0, 1.0)

    width = 5
    start = (0, 0)
    goal = (4, 4)
    walls = {(1, 1), (1, 3), (3, 1)}
    actions = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    action_names = ["up", "down", "left", "right"]
    q_table = np.zeros((width * width, len(actions)))
    rng = random.Random(RANDOM_STATE)
    rewards = []

    def state_index(position):
        return position[0] * width + position[1]

    for _ in range(episodes):
        position = start
        total_reward = 0
        for _ in range(50):
            state = state_index(position)
            if rng.random() < epsilon:
                action = rng.randrange(len(actions))
            else:
                action = int(np.argmax(q_table[state]))
            move = actions[action]
            next_position = (position[0] + move[0], position[1] + move[1])
            if (
                not 0 <= next_position[0] < width
                or not 0 <= next_position[1] < width
                or next_position in walls
            ):
                next_position = position
            reached_goal = next_position == goal
            reward = 20 if reached_goal else -1
            next_state = state_index(next_position)
            best_next = 0 if reached_goal else float(np.max(q_table[next_state]))
            q_table[state, action] += learning_rate * (
                reward + discount * best_next - q_table[state, action]
            )
            total_reward += reward
            position = next_position
            if reached_goal:
                break
        rewards.append(total_reward)

    path = [start]
    position = start
    visited = {start}
    for _ in range(width * width):
        if position == goal:
            break
        state = state_index(position)
        for action in np.argsort(q_table[state])[::-1]:
            move = actions[int(action)]
            candidate = (position[0] + move[0], position[1] + move[1])
            if (
                0 <= candidate[0] < width
                and 0 <= candidate[1] < width
                and candidate not in walls
                and candidate not in visited
            ):
                position = candidate
                path.append(position)
                visited.add(position)
                break
        else:
            break
    return {
        "grid_size": width,
        "start": start,
        "goal": goal,
        "walls": sorted(walls),
        "path": path,
        "rewards": rewards[::max(1, episodes // 100)],
        "episode_rewards": rewards,
        "q_table": [
            {
                "row": row,
                "column": column,
                "best_action": action_names[int(np.argmax(q_table[state_index((row, column))]))],
                "value": round(float(np.max(q_table[state_index((row, column))])), 3),
            }
            for row in range(width) for column in range(width)
        ],
        "success_rate_last_100": round(
            sum(reward > 0 for reward in rewards[-100:]) / min(100, episodes), 3
        ),
        "parameters": {
            "episodes": episodes,
            "learning_rate": learning_rate,
            "discount_factor": discount,
            "exploration_rate": epsilon,
        },
    }


def complexity_lab(payload=None):
    X, y = _classification_data(CARDIO_FEATURES)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, stratify=y, random_state=RANDOM_STATE
    )
    depths = [1, 2, 3, 5, 8, 12, 20, None]
    points = []
    for depth in depths:
        model = DecisionTreeClassifier(max_depth=depth, random_state=RANDOM_STATE)
        model.fit(X_train, y_train)
        points.append({
            "depth": "unlimited" if depth is None else depth,
            "train_accuracy": round(float(model.score(X_train, y_train)), 4),
            "test_accuracy": round(float(model.score(X_test, y_test)), 4),
        })
    best = max(points, key=lambda row: row["test_accuracy"])
    for row in points:
        gap = row["train_accuracy"] - row["test_accuracy"]
        if gap > 0.08:
            row["diagnosis"] = "Overfitting (high variance)"
        elif row["test_accuracy"] < best["test_accuracy"] - 0.02:
            row["diagnosis"] = "Underfitting (high bias)"
        else:
            row["diagnosis"] = "Good fit"
    return {
        "dataset": "Cardiovascular Disease dataset (same stratified teaching sample)",
        "points": points,
        "best_depth": best["depth"],
    }
