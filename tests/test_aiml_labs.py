import unittest

from utils.aiml_labs import (
    _apriori,
    _fp_growth,
    association_lab,
    classification_lab,
    clustering_lab,
    complexity_lab,
    pca_lab,
    regression_lab,
    reinforcement_learning_lab,
)


class RegressionLabTests(unittest.TestCase):
    def test_compare_models_returns_computed_holdout_metrics(self):
        result = regression_lab({"features": ["bmi", "bp"], "model": "Compare all"})
        self.assertEqual(len(result["models"]), 3)
        self.assertEqual(len(result["actual_predicted"]), 60)
        for model in result["models"]:
            self.assertTrue({"mae", "mse", "rmse", "r2"}.issubset(model))
            self.assertGreaterEqual(model["mse"], 0)

    def test_feature_input_is_validated(self):
        with self.assertRaises(ValueError):
            regression_lab({"features": ["not-a-diabetes-feature"]})


class ClassificationLabTests(unittest.TestCase):
    def test_all_six_classifiers_return_evaluation_and_probabilities(self):
        result = classification_lab({"features": ["age_years", "gender"]})
        self.assertEqual(len(result["comparisons"]), 6)
        self.assertEqual(len(result["cross_validation"]), 6)
        self.assertEqual(len(result["confusion_matrix"]), 2)
        self.assertEqual(len(result["predictions"]), 50)
        self.assertTrue(all(0 <= row["probability"] <= 1 for row in result["predictions"]))
        self.assertIn("Naive Bayes", {row["model"] for row in result["comparisons"]})

    def test_invalid_algorithm_is_rejected(self):
        with self.assertRaises(ValueError):
            classification_lab({"model": "not a classifier"})


class ClusteringLabTests(unittest.TestCase):
    def test_all_clustering_algorithms_assign_every_wine_sample(self):
        for algorithm in ("kmeans", "hierarchical", "dbscan"):
            result = clustering_lab({
                "algorithm": algorithm,
                "features": ["alcohol", "flavanoids"],
                "clusters": 3,
                "eps": 0.8,
                "min_samples": 5,
            })
            self.assertEqual(len(result["points"]), 178)
            self.assertEqual(sum(row["size"] for row in result["cluster_sizes"]), 178)
            self.assertTrue(
                result["silhouette_score"] is None
                or -1 <= result["silhouette_score"] <= 1
            )

    def test_feature_count_and_algorithm_are_validated(self):
        with self.assertRaises(ValueError):
            clustering_lab({"features": ["alcohol"]})
        with self.assertRaises(ValueError):
            clustering_lab({"algorithm": "not-an-algorithm"})


class AssociationLabTests(unittest.TestCase):
    def test_apriori_and_fp_growth_mine_the_same_itemsets(self):
        result = association_lab({
            "min_support": 0.2,
            "min_confidence": 0.4,
            "recommend_for": "bread",
        })
        self.assertTrue(result["algorithm_comparison"]["itemset_counts_match"])
        self.assertGreater(len(result["frequent_itemsets"]), 0)
        self.assertTrue(all({"support", "confidence", "lift"} <= rule.keys() for rule in result["rules"]))
        self.assertEqual(
            _apriori([set(basket) for basket in (["a", "b"], ["a", "b"], ["a"])], 1),
            _fp_growth([set(basket) for basket in (["a", "b"], ["a", "b"], ["a"])], 1),
        )

    def test_recommendation_item_is_validated(self):
        with self.assertRaises(ValueError):
            association_lab({"recommend_for": ["invalid"]})


class PcaAndReinforcementTests(unittest.TestCase):
    def test_pca_reports_variance_for_selected_components(self):
        result = pca_lab({"components": 4})
        self.assertEqual(len(result["points"]), 178)
        self.assertEqual(len(result["explained_variance"]), 13)
        self.assertGreaterEqual(result["selected_cumulative_variance"], 0)
        self.assertLessEqual(result["selected_cumulative_variance"], 1)

    def test_q_learning_returns_a_path_and_episode_rewards(self):
        result = reinforcement_learning_lab({
            "episodes": 100,
            "learning_rate": 0.2,
            "discount_factor": 0.95,
            "exploration_rate": 0.2,
        })
        self.assertEqual(tuple(result["path"][0]), (0, 0))
        self.assertEqual(tuple(result["path"][-1]), (4, 4))
        self.assertEqual(len(result["episode_rewards"]), 100)
        self.assertEqual(len(result["q_table"]), 25)

    def test_complexity_experiment_compares_train_and_test(self):
        result = complexity_lab()
        self.assertEqual(len(result["points"]), 8)
        self.assertTrue(all("train_accuracy" in row and "test_accuracy" in row for row in result["points"]))

    def test_complexity_points_are_diagnosed(self):
        result = complexity_lab()
        allowed = {"Underfitting (high bias)", "Good fit", "Overfitting (high variance)"}
        self.assertTrue(all(row["diagnosis"] in allowed for row in result["points"]))
        self.assertIn(result["best_depth"], [row["depth"] for row in result["points"]])

    def test_clustering_returns_elbow_curve(self):
        result = clustering_lab({"features": ["alcohol", "flavanoids"], "algorithm": "kmeans", "clusters": 3})
        self.assertEqual([row["k"] for row in result["elbow"]], list(range(2, 9)))
        inertias = [row["inertia"] for row in result["elbow"]]
        self.assertEqual(inertias, sorted(inertias, reverse=True))


if __name__ == "__main__":
    unittest.main()
