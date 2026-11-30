# HeartGuard AI — AIML Viva Preparation

## Project overview

**Q: What is HeartGuard AI?**  
A: It is a Flask academic project with two existing cardiovascular risk-assessment modes and an interactive hub for demonstrating common AIML algorithms.

**Q: Is the cardiovascular result a diagnosis?**  
A: No. It is an educational model output, is not clinically validated, and does not replace a qualified healthcare professional.

**Q: What is the project architecture?**  
A: Jinja templates and vanilla JavaScript call Flask pages and JSON APIs. Reusable Python functions use scikit-learn, NumPy, and Pandas. The original prediction workflow loads its saved model artifacts through the risk engine.

**Q: Which datasets are used?**  
A: The existing cardiovascular dataset and UCI Heart Disease dataset are retained for the original app and classification lab. The regression lab uses scikit-learn's Diabetes progression teaching data, clustering and PCA use the Wine dataset, and association rules use 16 clearly illustrative grocery baskets.

## Regression

**Q: What is regression?**  
A: Supervised learning that predicts a continuous numeric value.

**Q: What is simple linear regression?**  
A: It models a target from one feature as `y_hat = b0 + b1*x`.

**Q: What is multiple linear regression?**  
A: It models a target using several features: `y_hat = b0 + sum(bi*xi)`.

**Q: What is polynomial regression?**  
A: It adds powers or interactions of input features and fits a linear model to those transformed features.

**Q: How are regression coefficients fitted?**  
A: Ordinary least squares chooses coefficients that minimize the sum of squared residuals.

**Q: Define MAE, MSE, and RMSE.**  
A: MAE is the mean absolute error; MSE is the mean squared error; RMSE is the square root of MSE. Lower values are generally better on the same target scale.

**Q: What does R-squared mean?**  
A: It compares residual error with the variance of the target. A value of 1 is a perfect fit; it can be negative on test data.

**Q: What are regression's advantages and limitations?**  
A: Linear regression is fast and interpretable. Outliers, nonlinear relationships, collinearity, and extrapolation can make its predictions unreliable.

**Q: Give regression applications.**  
A: Forecasting demand, estimating energy use, predicting continuous measurements, and planning resources.

## Classification

**Q: What is classification?**  
A: Supervised learning that assigns an observation to a discrete class.

**Q: How does logistic regression work?**  
A: It maps a linear score through the sigmoid function `sigma(z) = 1/(1+e^-z)` to estimate a binary-class probability.

**Q: How does K-nearest neighbours work?**  
A: It finds the nearest training examples and predicts from their labels. Feature scales and the choice of K matter.

**Q: How does a decision tree work?**  
A: It repeatedly splits data using feature tests to make groups purer. A deep tree can overfit.

**Q: What is a random forest?**  
A: An ensemble of decision trees trained with randomness in samples/features; their outputs are combined to reduce variance.

**Q: State Bayes' theorem and the Naive Bayes assumption.**  
A: `P(y|x) = P(x|y)P(y)/P(x)`. Naive Bayes approximates the feature likelihood as conditionally independent given the class.

**Q: How does an SVM classify?**  
A: It chooses a separating boundary with a large margin. Kernel functions can represent nonlinear boundaries.

**Q: Why scale features for some classifiers?**  
A: Distance- and margin-based algorithms can be dominated by large-unit features; standardization puts features on comparable scales.

**Q: Define accuracy, precision, recall, and F1.**  
A: Accuracy is correct predictions divided by all predictions. Precision is `TP/(TP+FP)`. Recall is `TP/(TP+FN)`. F1 is the harmonic mean `2*precision*recall/(precision+recall)`.

**Q: What does a confusion matrix show?**  
A: Counts of true positives, true negatives, false positives, and false negatives for the selected class convention.

**Q: Why show probability as well as a predicted class?**  
A: The class uses a decision threshold; a probability exposes the model's estimated score before that threshold. It is not automatically a calibrated real-world risk.

**Q: What data does the interactive classification lab use?**  
A: A cleaned, stratified, reproducible sample of up to 4,000 rows from the existing cardiovascular dataset. It trains logistic regression, KNN, decision tree, random forest, Gaussian Naive Bayes, and SVM.

## Evaluation and validation

**Q: What is a train-test split?**  
A: A partition that keeps test rows out of model fitting so they can provide a held-out estimate of performance.

**Q: Why use stratification?**  
A: It approximately preserves class proportions in each partition.

**Q: What is cross-validation?**  
A: Repeatedly fitting on some folds and scoring on a held-out fold; the mean and spread summarize performance across folds.

**Q: What is overfitting?**  
A: Learning training-specific patterns/noise so training performance is much better than performance on unseen data.

**Q: What is underfitting?**  
A: A model too simple to capture useful patterns, leading to poor training and test performance.

**Q: Explain the bias-variance trade-off.**  
A: Simpler models can have high bias; overly complex models can have high variance. Model selection seeks useful generalization rather than the highest training score.

**Q: Does a good test score prove a healthcare model is safe?**  
A: No. Independent validation, representative populations, calibration, privacy, fairness, and clinical oversight are also needed.

## Clustering

**Q: What is clustering?**  
A: Unsupervised grouping based on similarity without using known class labels.

**Q: How does K-Means work?**  
A: Assign points to the nearest centroid, recompute centroids, and repeat to reduce within-cluster squared distance.

**Q: What is hierarchical clustering?**  
A: It builds a tree of groups by repeatedly merging or splitting clusters. Agglomerative clustering starts with individual observations and merges them.

**Q: How does DBSCAN differ?**  
A: It groups density-connected points and marks sparse points as noise. It does not require the number of clusters in advance.

**Q: Define silhouette score.**  
A: For each sample it compares mean within-cluster distance `a` with the nearest other-cluster distance `b`: `(b-a)/max(a,b)`. It ranges from -1 to 1 and is not meaningful when fewer than two usable clusters exist.

**Q: What dataset and preprocessing are used in the clustering lab?**  
A: Selected numeric features from the 178-row Wine dataset are standardized. The plot is a two-dimensional PCA projection; the cluster algorithm uses the selected standardized features.

**Q: Give clustering applications and a caution.**  
A: Segmentation and exploratory grouping are common uses. A cluster is not automatically a meaningful category or diagnosis.

## Association rules and recommendation

**Q: What is a frequent itemset?**  
A: A set of items whose transaction support meets a chosen minimum.

**Q: Define support, confidence, and lift.**  
A: Support is `count(A∪B)/N`; confidence is `support(A∪B)/support(A)`; lift is `confidence/support(B)`.

**Q: What does lift greater than one mean?**  
A: A and B co-occur more often than expected if their occurrences were independent in this dataset. It does not prove causation.

**Q: How does Apriori work?**  
A: It expands itemsets level by level and prunes a candidate if one of its subsets is infrequent.

**Q: How does FP-Growth work?**  
A: It compresses transactions into a frequent-pattern tree and recursively mines conditional pattern bases, avoiding explicit candidate generation.

**Q: How does the recommendation demo work?**  
A: It ranks items appearing in association-rule consequents for the selected basket item. It is a small, unpersonalized market-basket example.

## Dimensionality reduction

**Q: What is PCA?**  
A: Principal Component Analysis maps correlated numeric inputs to orthogonal directions ordered by variance.

**Q: What is an eigenvalue's role in PCA?**  
A: It measures variance along its principal component. The explained-variance ratio is `lambda_k / sum(lambda_j)`.

**Q: Why standardize before PCA?**  
A: Features with larger units or numeric scales could otherwise dominate the covariance structure.

**Q: How does PCA reduce dimensions?**  
A: Keep the first K components and project observations onto those directions, retaining their cumulative explained variance.

**Q: What is a limitation of PCA?**  
A: Components may be difficult to interpret; directions with lower variance can still contain useful information.

## Reinforcement learning

**Q: What is reinforcement learning?**  
A: An agent learns actions by interacting with an environment and receiving rewards.

**Q: Define state, action, reward, policy, and Q-table.**  
A: State describes the current situation; action is a choice; reward is feedback; policy maps states to actions; a Q-table stores estimated long-term values for state-action pairs.

**Q: State the Q-learning update.**  
A: `Q(s,a) <- Q(s,a) + alpha * [r + gamma*max_a' Q(s',a') - Q(s,a)]`.

**Q: What do alpha, gamma, and epsilon control?**  
A: Alpha is the learning rate, gamma discounts future reward, and epsilon controls random exploration in an epsilon-greedy policy.

**Q: What does the grid-world demonstration teach?**  
A: Tabular Q-learning, reward accumulation, exploration/exploitation, and a learned path in a small fixed environment.

**Q: Name applications and limitations.**  
A: Toy games, robotics research, and control are examples. Large state spaces and reward design are difficult; this demo is not a real-world controller.

## Ethics, privacy, and project limitations

**Q: What is algorithmic bias?**  
A: Systematic model error that disproportionately affects groups, often due to data coverage, labels, measurement, or design choices.

**Q: What are fairness and transparency?**  
A: Fairness considers how benefits/errors are distributed; transparency documents data, model behavior, limitations, and intended use.

**Q: Does SHAP prove why a medical outcome happened?**  
A: No. It attributes model output to input features under an explanation method; it does not prove causal or clinical reasoning.

**Q: How should sensitive data be handled?**  
A: Minimize collection, restrict access, secure storage and transfer, state retention practices, and obtain appropriate consent.

**Q: What healthcare limitations should be discussed?**  
A: Dataset shift, missing or noisy inputs, miscalibration, underrepresented groups, limited external validation, and the need for clinician oversight.

**Q: Name future directions.**  
A: External prospective validation, robust fairness evaluation, uncertainty communication, privacy-preserving techniques, and secure interoperability.

## Demonstration checklist

1. Open **AIML Labs** and explain the separation between educational modules and the original prediction system.
2. Run regression and compare the holdout MAE, RMSE, R-squared, and actual-vs-predicted plot.
3. Run classification and explain its train/test split, cross-validation, confusion matrix, probabilities, and all six algorithms.
4. Change clustering algorithms and explain why DBSCAN may return noise or no silhouette score.
5. Change association thresholds and compare Apriori and FP-Growth itemsets.
6. Change PCA component count and interpret cumulative explained variance.
7. Change Q-learning parameters and interpret the path and reward curve.
8. State clearly that public educational datasets and model explanations do not establish clinical validity.
