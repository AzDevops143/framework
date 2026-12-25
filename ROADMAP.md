# 6-Month AI/ML Job Preparation Roadmap

> A structured 24-week (12 hrs/week, 288 hrs total) beginner-to-job-ready curriculum covering Python engineering, SQL, math in NumPy, classical ML, PyTorch deep learning, NLP/Transformers, structured LLMs, RAG + automated evals, FastAPI/Docker, MLOps, DSA, ML system design, and interview readiness.

- **Target Role:** Junior AI/ML Engineer / Applied AI & NLP Engineer
- **Duration:** 6 months (24 weeks)
- **Total Study Hours:** 288.0 hrs
- **Progress:** 0/76 tasks (0.0%) | 0.0 hrs done, 288.0 hrs remaining
- **Current Week:** Week 1
- **Study Streak:** 0 day(s)
- **Estimated Finish Date:** 2027-06-09

## Progress Overview

| Month | Focus Area | Tasks Done | Hours | Progress |
| :--- | :--- | :---: | :---: | :---: |
| Month 1 | Python, Git & Data Foundations | 0/15 | 0.0/48.0h | 0.0% |
| Month 2 | Math for ML & Applied Statistics | 0/12 | 0.0/48.0h | 0.0% |
| Month 3 | Classical Machine Learning | 0/12 | 0.0/48.0h | 0.0% |
| Month 4 | Deep Learning & NLP Fundamentals | 0/12 | 0.0/48.0h | 0.0% |
| Month 5 | LLMs, RAG & Applied AI Engineering | 0/12 | 0.0/48.0h | 0.0% |
| Month 6 | MLOps, System Design & Job Readiness | 0/13 | 0.0/48.0h | 0.0% |

### Hours by Category

| Category | Tasks Done | Hours | Progress |
| :--- | :---: | :---: | :---: |
| Concept | 0/18 | 0.0/68.5h | 0.0% |
| Practice | 0/31 | 0.0/122.0h | 0.0% |
| Project | 0/8 | 0.0/42.0h | 0.0% |
| Interview | 0/12 | 0.0/40.5h | 0.0% |
| Review | 0/7 | 0.0/15.0h | 0.0% |

---

## Month 1: Python, Git & Data Foundations

**Focus:** Clean Python engineering, Git/GitHub workflows, typing/testing/linting, NumPy/Pandas EDA, and analytical SQL.  
**Milestone Project:** Reusable EDA & Data Cleaning CLI Tool with tests, type hints, SQL summary, and Markdown report

### Week 1: Dev Setup, Git & Core Python (12.0 hrs)

*Goal:* Set up a reproducible Python environment and master core data structures, functions, file I/O, and Git basics.

- [ ] **Set up Python 3.12+, virtual environments (venv/uv), VS Code, and Git** (`W01-T1` · practice · 2.0h)
  - Deliverable: Done when: a working .venv (or uv venv) runs `python --version` cleanly, VS Code selects that interpreter, `.gitignore` excludes `.venv/` and `__pycache__/`, and your initial repo commit is pushed to GitHub.
  - Resources: [Python venv Documentation](https://docs.python.org/3/library/venv.html) | [GitHub Get Started Guide](https://docs.github.com/en/get-started) | [Video: Corey Schafer — Python, Git & venv](https://www.youtube.com/@coreyms)
- [ ] **Python core syntax: lists, dicts, sets, tuples, comprehensions, and control flow** (`W01-T2` · concept · 4.0h)
  - Deliverable: Done when: 10 beginner exercises covering dicts, sets, slicing, and list/dict comprehensions all pass locally (e.g., word-frequency counter, deduplication preserving order, nested dict lookup).
  - Resources: [Official Python Tutorial](https://docs.python.org/3/tutorial/) | [Exercism Python Track](https://exercism.org/tracks/python) | [Video: Corey Schafer — Core Python Tutorials](https://www.youtube.com/@coreyms)
- [ ] **Functions, modules, exceptions, and file I/O (CSV/JSON with pathlib)** (`W01-T3` · practice · 4.0h)
  - Deliverable: Done when: a CLI script using `pathlib`, `csv`, and `json` reads a messy CSV, imputes or flags missing values, handles `FileNotFoundError` cleanly, and writes a valid summary JSON report.
  - Resources: [Real Python: Working with Files](https://realpython.com/working-with-files-in-python/) | [Python csv Module Docs](https://docs.python.org/3/library/csv.html) | [Python json Module Docs](https://docs.python.org/3/library/json.html) | [Video: freeCodeCamp — Python Full Course](https://www.youtube.com/@freecodecamp)
- [ ] **Weekly review & Git branching, pull request, and merge workflow** (`W01-T4` · review · 2.0h)
  - Deliverable: Done when: you complete the first 4 branching levels on Learn Git Branching, open a feature branch + PR on GitHub for your CSV script, squash-merge it, and write a 5-bullet Week 1 takeaway note.
  - Resources: [Learn Git Branching](https://learngitbranching.js.org/) | [GitHub Pull Requests Docs](https://docs.github.com/en/pull-requests) | [Video: TechWorld with Nana — Git & GitHub](https://www.youtube.com/@TechWorldwithNana)

### Week 2: OOP, Typing, Testing & Clean Architecture (12.0 hrs)

*Goal:* Write modular, typed, linted, and unit-tested Python code—the foundation of production AI/ML systems.

- [ ] **OOP: classes, dataclasses, inheritance, composition, and abstract base classes** (`W02-T1` · concept · 4.0h)
  - Deliverable: Done when: you implement an `ABC` base estimator interface with `.fit()`/`.predict()` signatures, a frozen `@dataclass` config, and two working concrete subclasses wired via composition.
  - Resources: [Real Python: OOP in Python 3](https://realpython.com/python3-object-oriented-programming/) | [Python dataclasses Docs](https://docs.python.org/3/library/dataclasses.html) | [Python abc Module Docs](https://docs.python.org/3/library/abc.html) | [Video: Corey Schafer — Python OOP Series](https://www.youtube.com/@coreyms)
- [ ] **Type hints, structured logging, argparse CLIs, and Ruff linting** (`W02-T2` · practice · 3.0h)
  - Deliverable: Done when: last week's CSV summary script has full type annotations, `logging` instead of `print`, an `argparse` interface with `--help`, and passes `ruff check` with zero warnings.
  - Resources: [Python typing Docs](https://docs.python.org/3/library/typing.html) | [Python argparse Tutorial](https://docs.python.org/3/howto/argparse.html) | [Ruff Documentation](https://docs.astral.sh/ruff/) | [Video: Corey Schafer — Logging & argparse](https://www.youtube.com/@coreyms)
- [ ] **Unit testing fundamentals with unittest and pytest fixtures** (`W02-T3` · practice · 3.0h)
  - Deliverable: Done when: 8+ tests cover happy paths, empty CSVs, missing columns, and invalid JSON using `tmp_path` or `TemporaryDirectory`, and all tests pass in one command.
  - Resources: [pytest Getting Started](https://docs.pytest.org/en/stable/getting-started.html) | [Python unittest Docs](https://docs.python.org/3/library/unittest.html) | [Video: Corey Schafer — Python Unit Testing](https://www.youtube.com/@coreyms)
- [ ] **Architecture review: interfaces, dependency injection, and Inversion of Control** (`W02-T4` · review · 2.0h)
  - Deliverable: Done when: after reading `src/aiml_planner/core/engine.py` and `core/interfaces.py`, you write a 1-page Markdown note explaining Inversion of Control and diagramming how a custom plugin swaps in without editing `PlannerEngine`.
  - Resources: [Real Python: SOLID Principles](https://realpython.com/solid-principles-python/) | [Python typing Protocols Docs](https://docs.python.org/3/library/typing.html#typing.Protocol) | [Video: Corey Schafer — Clean Python Architecture](https://www.youtube.com/@coreyms)

### Week 3: NumPy, Pandas & Exploratory Data Analysis (12.0 hrs)

*Goal:* Manipulate tabular and numerical data efficiently with vectorized ops and communicate insights visually.

- [ ] **NumPy arrays, shapes, indexing, broadcasting, vectorization, and random seeds** (`W03-T1` · concept · 3.5h)
  - Deliverable: Done when: a notebook replaces 3 nested Python loops (distance matrix, normalization, conditional masking) with vectorized NumPy, verifies matching outputs with `np.allclose`, and prints speedup timings.
  - Resources: [NumPy Quickstart](https://numpy.org/doc/stable/user/quickstart.html) | [NumPy Absolute Beginners](https://numpy.org/doc/stable/user/absolute_beginners.html) | [Video: CampusX — NumPy & Vectorization](https://www.youtube.com/@campusx-official)
- [ ] **Pandas DataFrames: filtering, groupby, merge, pivot, dates, and missing data** (`W03-T2` · practice · 4.5h)
  - Deliverable: Done when: a reproducible script cleans a real messy Kaggle CSV (handling nulls, dtypes, duplicates, outliers), performs 5 `groupby`/merge aggregations, and exports a clean Parquet or CSV artifact.
  - Resources: [Kaggle Learn: Pandas](https://www.kaggle.com/learn/pandas) | [Pandas User Guide](https://pandas.pydata.org/docs/user_guide/index.html) | [Video: Corey Schafer — Pandas Tutorial Series](https://www.youtube.com/@coreyms)
- [ ] **Data visualization and storytelling with Matplotlib and Seaborn** (`W03-T3` · practice · 2.5h)
  - Deliverable: Done when: 5 labeled, colorblind-friendly plots (histogram, boxplot, categorical bar chart, scatter with hue, correlation heatmap) are saved at 150 DPI under `reports/figures/`.
  - Resources: [Kaggle Learn: Data Visualization](https://www.kaggle.com/learn/data-visualization) | [Seaborn Tutorials](https://seaborn.pydata.org/tutorial.html) | [Video: freeCodeCamp — Data Visualization](https://www.youtube.com/@freecodecamp)
- [ ] **Weekly EDA recap & SQL warm-up (SELECT, WHERE, ORDER BY)** (`W03-T4` · review · 1.5h)
  - Deliverable: Done when: you write 3 actionable, quantified data findings plus 2 data-quality risks in Markdown and finish SQLBolt Lessons 1–6.
  - Resources: [SQLBolt Interactive SQL](https://sqlbolt.com/) | [Matplotlib Tutorials](https://matplotlib.org/stable/tutorials/index.html) | [Video: freeCodeCamp — SQL Basics for Beginners](https://www.youtube.com/@freecodecamp)

### Week 4: SQL for ML & Month 1 Milestone Project (12.0 hrs)

*Goal:* Query analytical datasets fluently with SQL and ship your first portfolio-grade Python CLI tool.

- [ ] **SQL for analytics & ML features: JOINs, GROUP BY, CTEs, CASE, and window functions** (`W04-T1` · practice · 4.0h)
  - Deliverable: Done when: 12 verified queries run against a local SQLite database via Python `sqlite3` (including at least 2 CTEs, 2 `LEFT JOIN`s, and 4 window functions: `ROW_NUMBER`, `RANK`, `LAG`, and `LEAD`).
  - Resources: [SQLBolt Interactive SQL](https://sqlbolt.com/) | [Mode SQL Tutorial](https://mode.com/sql-tutorial/) | [Python sqlite3 Docs](https://docs.python.org/3/library/sqlite3.html) | [Video: freeCodeCamp — SQL Full Course](https://www.youtube.com/@freecodecamp)
- [ ] **Build Milestone 1: Reusable EDA & Data Cleaning CLI Tool** (`W04-T2` · project · 6.0h)
  - Deliverable: Done when: a standalone GitHub repo provides `python -m eda_cli --input data.csv --out report/`, outputs JSON stats + Markdown summary + PNG plots, has `src/` layout, type hints, `ruff` clean, and 6+ passing `pytest` tests.
  - Resources: [Kaggle Public Datasets](https://www.kaggle.com/datasets) | [Make a README Guide](https://www.makeareadme.com/) | [Video: CampusX — End-to-End Python Projects](https://www.youtube.com/@campusx-official)
- [ ] **Month 1 retrospective, README polish & public build-in-public post** (`W04-T3` · review · 2.0h)
  - Deliverable: Done when: Milestone 1 README includes problem statement, architecture tree, sample CLI output, embedded plot screenshots, and exact quickstart commands verified in a fresh clone; you post a concise summary note.
  - Resources: [GitHub About READMEs](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes) | [Video: Corey Schafer — GitHub Portfolio Workflow](https://www.youtube.com/@coreyms)

## Month 2: Math for ML & Applied Statistics

**Focus:** Intuition-first Linear Algebra, Calculus, Probability, and Statistics—always verified directly in NumPy and SciPy.  
**Milestone Project:** Linear & Logistic Regression Implemented from Scratch in NumPy (tested vs scikit-learn)

### Week 5: Linear Algebra Intuition (12.0 hrs)

*Goal:* Understand vectors, dot products, matrix ops, norms, and SVD/PCA transformations used everywhere in ML and embeddings.

- [ ] **Vectors, dot products, L1/L2 norms, and cosine similarity** (`W05-T1` · concept · 4.0h)
  - Deliverable: Done when: a NumPy script implements L1/L2 norms and cosine similarity from scratch, asserts parity with `np.linalg.norm`, and ranks similarity across 5 mock document vectors in a matrix.
  - Resources: [3Blue1Brown: Linear Algebra](https://www.3blue1brown.com/topics/linear-algebra) | [NumPy Linear Algebra Reference](https://numpy.org/doc/stable/reference/routines.linalg.html) | [Video: 3Blue1Brown — Essence of Linear Algebra](https://www.youtube.com/@3blue1brown)
- [ ] **Matrices, multiplication, transpose, rank, inverse, and orthogonal projections** (`W05-T2` · concept · 4.0h)
  - Deliverable: Done when: a notebook verifies matrix shape rules (including batched `@` ops), solves `Ax = b` with `np.linalg.solve`, and demonstrates why singular matrices fail inversion via condition number.
  - Resources: [3Blue1Brown: Linear Algebra](https://www.3blue1brown.com/topics/linear-algebra) | [NumPy Linear Algebra Reference](https://numpy.org/doc/stable/reference/routines.linalg.html) | [Video: 3Blue1Brown — Matrix Transformations](https://www.youtube.com/@3blue1brown)
- [ ] **Eigenvalues, eigenvectors, SVD, and PCA geometric intuition** (`W05-T3` · practice · 4.0h)
  - Deliverable: Done when: you center a 4D dataset (e.g., Iris), project it to 2D using `np.linalg.svd`, print explained variance ratio, verify reconstruction error, and plot the 2D scatter colored by class.
  - Resources: [3Blue1Brown: Linear Algebra](https://www.3blue1brown.com/topics/linear-algebra) | [StatQuest Video Index](https://statquest.org/video-index/) | [Video: StatQuest — PCA Explained Clearly](https://www.youtube.com/@statquest)

### Week 6: Calculus & Gradient Descent (12.0 hrs)

*Goal:* Build rock-solid intuition for derivatives, partial derivatives, the chain rule, backpropagation, and optimization.

- [ ] **Derivatives, partial derivatives, gradients, and convexity intuition** (`W06-T1` · concept · 4.0h)
  - Deliverable: Done when: a script computes both analytical and finite-difference gradients for a 2-variable loss surface, asserts max error `< 1e-6`, and plots tangent lines + contour gradient arrows.
  - Resources: [3Blue1Brown: Calculus](https://www.3blue1brown.com/topics/calculus) | [Dive into Deep Learning: Calculus](https://d2l.ai/) | [Video: 3Blue1Brown — Essence of Calculus](https://www.youtube.com/@3blue1brown)
- [ ] **Chain rule and reverse-mode autodiff (backpropagation intuition)** (`W06-T2` · concept · 4.0h)
  - Deliverable: Done when: you derive gradients for a 2-neuron scalar graph on paper AND implement a tiny `Value` class with `.backward()` that reproduces exact numerical gradients.
  - Resources: [Andrej Karpathy: micrograd](https://github.com/karpathy/micrograd) | [3Blue1Brown: Neural Networks](https://www.3blue1brown.com/topics/neural-networks) | [Video: Andrej Karpathy — micrograd / Backprop](https://www.youtube.com/@AndrejKarpathy)
- [ ] **Gradient Descent variants, step size sensitivity, and convergence diagnostics** (`W06-T3` · practice · 4.0h)
  - Deliverable: Done when: a single 3-panel plot compares too-small, well-tuned, and diverging learning rates on quadratic/Rosenbrock loss with exact iteration counts and final loss logged.
  - Resources: [StatQuest Video Index](https://statquest.org/video-index/) | [Google ML Crash Course](https://developers.google.com/machine-learning/crash-course) | [Video: StatQuest — Gradient Descent](https://www.youtube.com/@statquest)

### Week 7: Probability & Statistics for ML (12.0 hrs)

*Goal:* Master key distributions, conditional probability, Bayes theorem, MLE, and A/B hypothesis testing.

- [ ] **Expectation, variance, covariance, correlation, and core distributions** (`W07-T1` · concept · 4.0h)
  - Deliverable: Done when: you simulate Normal, Binomial, Poisson, and Exponential samples (`n=10,000`), overlay theoretical PDFs/PMFs, and verify the Central Limit Theorem with sample-mean histograms.
  - Resources: [StatQuest Video Index](https://statquest.org/video-index/) | [SciPy Stats Tutorial](https://docs.scipy.org/doc/scipy/tutorial/stats.html) | [Video: StatQuest — Statistics Fundamentals](https://www.youtube.com/@statquest)
- [ ] **Conditional probability, Bayes theorem, cross-entropy, and maximum likelihood (MLE)** (`W07-T2` · concept · 4.0h)
  - Deliverable: Done when: a pure-Python Naive Bayes spam probability calculator outputs posterior probabilities with Laplace smoothing and handles unseen tokens cleanly in 4 unit tests.
  - Resources: [3Blue1Brown: Probability](https://www.3blue1brown.com/topics/probability) | [StatQuest Video Index](https://statquest.org/video-index/) | [Video: 3Blue1Brown — Bayes Theorem](https://www.youtube.com/@3blue1brown)
- [ ] **Hypothesis testing, p-values, confidence intervals, power, and A/B testing** (`W07-T3` · practice · 4.0h)
  - Deliverable: Done when: an A/B test notebook computes required sample size, runs a two-proportion z-test / Welch t-test in `scipy.stats`, plots 95% CIs, and writes a clear ship/no-ship memo.
  - Resources: [SciPy Stats Tutorial](https://docs.scipy.org/doc/scipy/tutorial/stats.html) | [StatQuest Video Index](https://statquest.org/video-index/) | [Video: StatQuest — Hypothesis Testing & p-values](https://www.youtube.com/@statquest)

### Week 8: Month 2 Milestone Project: ML from Scratch (12.0 hrs)

*Goal:* Connect math directly to clean software by implementing two foundational algorithms without scikit-learn.

- [ ] **Implement Linear Regression from scratch (vectorized GD + L2 Ridge option)** (`W08-T1` · project · 4.5h)
  - Deliverable: Done when: `LinearRegressionScratch` exposes `.fit()`, `.predict()`, MSE/loss history, optional Ridge penalty, 5 unit tests, and matches `sklearn.linear_model.LinearRegression` within `1e-2` R2.
  - Resources: [NumPy Reference Documentation](https://numpy.org/doc/stable/reference/index.html) | [scikit-learn Linear Models](https://scikit-learn.org/stable/modules/linear_model.html) | [Video: CampusX — Linear Regression from Scratch](https://www.youtube.com/@campusx-official)
- [ ] **Implement Logistic Regression from scratch (numerically stable sigmoid + BCE)** (`W08-T2` · project · 4.5h)
  - Deliverable: Done when: `LogisticRegressionScratch` uses clipped log-loss to avoid NaNs, prints training loss curve, plots decision boundary on a 2D dataset, and lands within 1% accuracy/ROC-AUC of scikit-learn.
  - Resources: [StatQuest Video Index](https://statquest.org/video-index/) | [scikit-learn LogisticRegression Docs](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html) | [Video: StatQuest — Logistic Regression](https://www.youtube.com/@statquest)
- [ ] **Month 2 review: ML math & stats interview Q&A sheet** (`W08-T3` · interview · 3.0h)
  - Deliverable: Done when: a Markdown Q&A sheet answers 15 common questions (dot vs cosine similarity, eigenvalues/PCA, vanishing gradients, Bayes, p-value fallacy, L1 vs L2 geometry, MLE vs MAP) in 3–5 crisp lines each.
  - Resources: [Google ML Crash Course](https://developers.google.com/machine-learning/crash-course) | [AI Engineer Roadmap](https://roadmap.sh/ai-engineer) | [Video: StatQuest — ML Math & Stats Review](https://www.youtube.com/@statquest)

## Month 3: Classical Machine Learning

**Focus:** Leak-free scikit-learn Pipelines, imbalanced metrics, XGBoost/LightGBM, feature engineering, clustering, and SHAP explainability.  
**Milestone Project:** Production-Structured Tabular ML Package (Churn or Price Prediction) with CV, SHAP, and Model Card

### Week 9: Supervised Learning Core & scikit-learn (12.0 hrs)

*Goal:* Build leak-free train/val/test workflows, linear baselines, and decision-relevant evaluation metrics.

- [ ] **ML workflow, train/val/test splits, time-based splits, and preventing data leakage** (`W09-T1` · concept · 3.0h)
  - Deliverable: Done when: a short reproducible demo intentionally triggers target/scaler leakage, measures the fake score jump, fixes it with a `Pipeline`, and documents 5 leakage traps to check on every project.
  - Resources: [scikit-learn Common Pitfalls](https://scikit-learn.org/stable/common_pitfalls.html) | [Google ML Crash Course](https://developers.google.com/machine-learning/crash-course) | [Video: DataTalksClub — ML Zoomcamp](https://www.youtube.com/@DataTalksClub)
- [ ] **Linear/Ridge/Lasso regression, Logistic Regression, and KNN Pipelines** (`W09-T2` · practice · 4.5h)
  - Deliverable: Done when: a clean `ColumnTransformer` + `Pipeline` handles numeric imputation/scaling and categorical one-hot encoding, establishes a `DummyClassifier`/`DummyRegressor` baseline, and evaluates 3 linear/KNN models.
  - Resources: [Kaggle Learn: Intro to ML](https://www.kaggle.com/learn/intro-to-machine-learning) | [scikit-learn Pipelines & Composite Estimators](https://scikit-learn.org/stable/modules/compose.html) | [Video: CampusX — Machine Learning Playlist](https://www.youtube.com/@campusx-official)
- [ ] **Evaluation metrics: RMSE, MAE, R2, Precision, Recall, F1, ROC-AUC, and PR-AUC** (`W09-T3` · practice · 4.5h)
  - Deliverable: Done when: a reusable `metrics.py` module plots ROC + Precision-Recall curves, compares threshold tuning (`0.2` vs `0.5` vs `0.8`) on a 90/10 imbalanced dataset, and explains why accuracy misleads.
  - Resources: [scikit-learn Model Evaluation](https://scikit-learn.org/stable/modules/model_evaluation.html) | [StatQuest Video Index](https://statquest.org/video-index/) | [Video: StatQuest — ROC, AUC & Evaluation](https://www.youtube.com/@statquest)

### Week 10: Trees, Ensembles & Gradient Boosting (12.0 hrs)

*Goal:* Master the highest-ROI tabular ML algorithms used across real industry production systems and interviews.

- [ ] **Decision Trees, Gini/entropy, overfitting, pruning, and Random Forests** (`W10-T1` · concept · 4.0h)
  - Deliverable: Done when: a validation-curve plot compares `max_depth` for Decision Tree vs Random Forest, reporting train/val gap and explaining bagging variance reduction in Markdown.
  - Resources: [scikit-learn Ensembles Guide](https://scikit-learn.org/stable/modules/ensemble.html) | [StatQuest Video Index](https://statquest.org/video-index/) | [Video: StatQuest — Decision Trees & Random Forests](https://www.youtube.com/@statquest)
- [ ] **Gradient Boosting: XGBoost and LightGBM fundamentals + early stopping** (`W10-T2` · practice · 5.0h)
  - Deliverable: Done when: a single benchmark table compares Baseline, Linear/Logistic, Random Forest, XGBoost, and LightGBM on identical CV folds (primary metric, std dev, training time, inference latency).
  - Resources: [Kaggle Learn: Intermediate ML](https://www.kaggle.com/learn/intermediate-machine-learning) | [XGBoost Documentation](https://xgboost.readthedocs.io/en/stable/) | [LightGBM Documentation](https://lightgbm.readthedocs.io/en/stable/) | [Video: StatQuest — XGBoost Explained](https://www.youtube.com/@statquest)
- [ ] **Cross-validation strategies & hyperparameter tuning (RandomizedSearchCV / Optuna)** (`W10-T3` · practice · 3.0h)
  - Deliverable: Done when: `StratifiedKFold(n_splits=5)` + `RandomizedSearchCV` (or Optuna) runs without leakage, logs all trial scores, and improves held-out CV mean over default params.
  - Resources: [scikit-learn Cross-Validation](https://scikit-learn.org/stable/modules/cross_validation.html) | [scikit-learn Hyperparameter Tuning](https://scikit-learn.org/stable/modules/grid_search.html) | [Video: Krish Naik — Cross-Validation & Tuning](https://www.youtube.com/@krishnaik06)

### Week 11: Feature Engineering, Unsupervised ML & Explainability (12.0 hrs)

*Goal:* Lift real model accuracy via domain features, uncover structure with clustering, and explain predictions with SHAP.

- [ ] **Feature engineering: target/frequency encoding, ratios, binning, date & text features** (`W11-T1` · practice · 4.5h)
  - Deliverable: Done when: you create 5+ domain-driven features inside an ablation table showing before/after 5-fold CV score delta for each feature group (keeping only winners).
  - Resources: [Kaggle Learn: Feature Engineering](https://www.kaggle.com/learn/feature-engineering) | [scikit-learn User Guide](https://scikit-learn.org/stable/user_guide.html) | [Video: CampusX — Feature Engineering](https://www.youtube.com/@campusx-official)
- [ ] **Unsupervised learning: K-Means, DBSCAN, hierarchical clustering, and PCA** (`W11-T2` · practice · 4.0h)
  - Deliverable: Done when: you segment a customer dataset using K-Means (justifying `k` with both elbow inertia and silhouette score) and compare cluster profiles in a clean summary table.
  - Resources: [scikit-learn Clustering Guide](https://scikit-learn.org/stable/modules/clustering.html) | [StatQuest Video Index](https://statquest.org/video-index/) | [Video: StatQuest — K-Means & Clustering](https://www.youtube.com/@statquest)
- [ ] **Model interpretability with permutation importance & SHAP (global + local)** (`W11-T3` · practice · 3.5h)
  - Deliverable: Done when: you generate a SHAP beeswarm global plot and 2 local waterfall plots (1 true positive, 1 false positive/negative) and write plain-English takeaways for a non-technical stakeholder.
  - Resources: [Kaggle Learn: ML Explainability](https://www.kaggle.com/learn/machine-learning-explainability) | [SHAP Documentation](https://shap.readthedocs.io/en/latest/) | [Video: Krish Naik — Explainable AI & SHAP](https://www.youtube.com/@krishnaik06)

### Week 12: Month 3 Milestone Project: Tabular ML Pipeline (12.0 hrs)

*Goal:* Ship a reproducible, production-structured ML Python package—not just a single throwaway notebook.

- [ ] **Build end-to-end Tabular ML package (config, train, evaluate, predict scripts)** (`W12-T1` · project · 7.0h)
  - Deliverable: Done when: running `train.py` saves a versioned model artifact (`.joblib`), `metrics.json`, ROC/PR/confusion matrix PNGs, and SHAP plot; `predict.py` scores a fresh sample CSV end-to-end with 5+ tests.
  - Resources: [Kaggle House Prices Dataset](https://www.kaggle.com/competitions/house-prices-advanced-regression-techniques) | [DataTalksClub ML Zoomcamp](https://github.com/DataTalksClub/machine-learning-zoomcamp) | [Video: DataTalksClub — Tabular ML Projects](https://www.youtube.com/@DataTalksClub)
- [ ] **Error analysis, calibration check & publication-grade Model Card / README** (`W12-T2` · review · 2.5h)
  - Deliverable: Done when: README/Model Card reports baseline vs final CV & test scores, slice-based error analysis (top 3 failure segments), limitations, ethical risks, and reproducible commands. Bonus habit: keep SQL & Python sharp with 2 quick queries/problems every week from Month 3 onward.
  - Resources: [Google Model Cards](https://modelcards.withgoogle.com/about) | [Hugging Face Model Cards Guide](https://huggingface.co/docs/hub/en/model-cards) | [Video: Krish Naik — ML Project Documentation](https://www.youtube.com/@krishnaik06)
- [ ] **Classical ML interview Q&A drill (spoken + timed)** (`W12-T3` · interview · 2.5h)
  - Deliverable: Done when: you record crisp 60-second spoken answers to 20 core questions (bias-variance, leakage, L1 vs L2, bagging vs boosting, class imbalance, PR-AUC vs ROC-AUC, SHAP limitations).
  - Resources: [Google ML Crash Course](https://developers.google.com/machine-learning/crash-course) | [scikit-learn User Guide](https://scikit-learn.org/stable/user_guide.html) | [Video: StatQuest — Classical ML Interview Review](https://www.youtube.com/@statquest)

## Month 4: Deep Learning & NLP Fundamentals

**Focus:** Clean PyTorch training loops, regularization, transfer learning, embeddings, attention, and fine-tuned Hugging Face Transformers.  
**Milestone Project:** Fine-Tuned DistilBERT Text Classifier benchmarked against a TF-IDF baseline (F1, confusion matrix, latency)

### Week 13: Neural Networks & PyTorch Foundations (12.0 hrs)

*Goal:* Write reproducible, modular PyTorch training and evaluation loops from scratch without black-box magic.

- [ ] **PyTorch tensors, GPU/CPU device handling, autograd, Dataset, and DataLoader** (`W13-T1` · concept · 4.0h)
  - Deliverable: Done when: a custom `Dataset` + `DataLoader` batches tabular or image data with deterministic seeding, prints tensor shapes through one forward pass, and verifies gradients flow with `.backward()`.
  - Resources: [PyTorch Learn the Basics](https://docs.pytorch.org/tutorials/beginner/basics/intro.html) | [PyTorch Official Tutorials](https://docs.pytorch.org/tutorials/) | [Video: freeCodeCamp — PyTorch for Deep Learning](https://www.youtube.com/@freecodecamp)
- [ ] **MLP architecture, activations, loss functions, AdamW/SGD, and training loop** (`W13-T2` · practice · 4.0h)
  - Deliverable: Done when: you implement reusable `train_one_epoch()` and `evaluate()` functions (`model.train()`/`model.eval()`, `torch.inference_mode()`), save best checkpoint, and beat a linear baseline on FashionMNIST or tabular data.
  - Resources: [3Blue1Brown: Neural Networks](https://www.3blue1brown.com/topics/neural-networks) | [PyTorch Learn the Basics](https://docs.pytorch.org/tutorials/beginner/basics/intro.html) | [Video: 3Blue1Brown — Neural Networks](https://www.youtube.com/@3blue1brown)
- [ ] **Regularization & stability: dropout, weight decay, Layer/BatchNorm, LR scheduling, early stopping** (`W13-T3` · practice · 4.0h)
  - Deliverable: Done when: an experiment plot compares baseline overfit vs regularized model (dropout + weight decay + cosine LR + early stopping) and demonstrably narrows the train-val loss gap.
  - Resources: [Dive into Deep Learning](https://d2l.ai/) | [PyTorch Official Tutorials](https://docs.pytorch.org/tutorials/) | [Video: Andrej Karpathy — Zero to Hero](https://www.youtube.com/@AndrejKarpathy)

### Week 14: CNNs, Transfer Learning & Classical NLP (12.0 hrs)

*Goal:* Gain hands-on vision transfer-learning fluency and build strong, fast classical NLP baselines.

- [ ] **CNN intuition & transfer learning with a pretrained vision backbone** (`W14-T1` · practice · 3.5h)
  - Deliverable: Done when: you fine-tune a small pretrained ResNet18/MobileNetV3 (frozen backbone vs unfrozen last block) on a small image dataset and report accuracy + epoch timing.
  - Resources: [PyTorch Transfer Learning Tutorial](https://docs.pytorch.org/tutorials/beginner/transfer_learning_tutorial.html) | [Video: freeCodeCamp — Computer Vision & PyTorch](https://www.youtube.com/@freecodecamp)
- [ ] **NLP basics: normalization, subword tokenization, n-grams, and TF-IDF baselines** (`W14-T2` · practice · 4.5h)
  - Deliverable: Done when: a leak-free `TfidfVectorizer` + `LogisticRegression` pipeline establishes a strong macro-F1 baseline on a public text classification dataset (e.g., AG News or IMDB) and saves top weighted words per class.
  - Resources: [scikit-learn Text Feature Extraction](https://scikit-learn.org/stable/modules/feature_extraction.html) | [Video: CampusX — NLP Playlist](https://www.youtube.com/@campusx-official)
- [ ] **Dense word & sentence embeddings and semantic similarity search** (`W14-T3` · concept · 4.0h)
  - Deliverable: Done when: a script encodes 100+ short passages with `sentence-transformers`, runs cosine similarity search for 5 natural-language queries, and compares top-3 hits against keyword TF-IDF search.
  - Resources: [Sentence-Transformers Docs](https://www.sbert.net/) | [Video: AssemblyAI — Embeddings & Semantic Search](https://www.youtube.com/@AssemblyAI)

### Week 15: Attention, Transformers & Hugging Face (12.0 hrs)

*Goal:* Understand how modern Transformers work under the hood and use the Hugging Face ecosystem fluently.

- [ ] **Scaled dot-product attention, multi-head attention, positional encoding, encoder vs decoder** (`W15-T1` · concept · 4.5h)
  - Deliverable: Done when: you implement single-head scaled dot-product attention in 20 lines of PyTorch, verify output shapes + softmax row sums equal 1.0, and draw an encoder vs decoder comparison diagram.
  - Resources: [The Illustrated Transformer](https://jalammar.github.io/illustrated-transformer/) | [3Blue1Brown: Neural Networks](https://www.3blue1brown.com/topics/neural-networks) | [Video: 3Blue1Brown — Attention & Transformers](https://www.youtube.com/@3blue1brown)
- [ ] **Hugging Face ecosystem: pipelines, AutoTokenizer, Datasets, and Trainer API** (`W15-T2` · practice · 4.5h)
  - Deliverable: Done when: a Colab/local script loads a Hugging Face dataset, tokenizes with dynamic padding (`DataCollatorWithPadding`), and compares zero-shot classification vs embedding similarity on 50 examples.
  - Resources: [Hugging Face LLM Course](https://huggingface.co/learn/llm-course) | [Hugging Face Transformers Training Docs](https://huggingface.co/docs/transformers/en/training) | [Video: Krish Naik — Hugging Face & Transformers](https://www.youtube.com/@krishnaik06)
- [ ] **Decision framework: prompting vs RAG vs full fine-tuning vs LoRA/PEFT** (`W15-T3` · concept · 3.0h)
  - Deliverable: Done when: a crisp Markdown decision matrix compares cost, data required, latency, update frequency, and hallucination profile across TF-IDF, zero-shot LLM, RAG, LoRA, and full fine-tuning.
  - Resources: [Hugging Face PEFT / LoRA Docs](https://huggingface.co/docs/peft/en/index) | [Hugging Face LLM Course](https://huggingface.co/learn/llm-course) | [Video: AssemblyAI — Fine-Tuning & LoRA](https://www.youtube.com/@AssemblyAI)

### Week 16: Month 4 Milestone Project: NLP / Transformer App (12.0 hrs)

*Goal:* Ship a benchmarked NLP portfolio repo proving you know when Transformers beat classical baselines—and at what cost.

- [ ] **Fine-tune DistilBERT (or small encoder) on a real text classification task** (`W16-T1` · project · 6.5h)
  - Deliverable: Done when: a reproducible Colab/script fine-tunes DistilBERT on a split dataset and prints a side-by-side table comparing TF-IDF vs DistilBERT (macro-F1, per-class precision/recall, p50/p95 CPU latency, model size).
  - Resources: [Hugging Face LLM Course](https://huggingface.co/learn/llm-course) | [Google Colab Free GPU](https://colab.research.google.com/) | [Video: Andrej Karpathy — Transformers from Scratch](https://www.youtube.com/@AndrejKarpathy)
- [ ] **Package single-command inference CLI, error gallery, and portfolio README** (`W16-T2` · review · 3.0h)
  - Deliverable: Done when: GitHub repo supports `python predict.py --text "..."`, shows confusion matrix + 10 annotated misclassifications, pins dependencies, and has passing smoke tests. Bonus habit: record a 2-minute screen-share walkthrough explaining TF-IDF vs DistilBERT tradeoffs aloud.
  - Resources: [Hugging Face Model Cards Guide](https://huggingface.co/docs/hub/en/model-cards) | [Make a README Guide](https://www.makeareadme.com/) | [Video: DataTalksClub — Packaging ML Models](https://www.youtube.com/@DataTalksClub)
- [ ] **Deep Learning & NLP interview drill** (`W16-T3` · interview · 2.5h)
  - Deliverable: Done when: you write and rehearse answers to 15 core questions (backprop, LayerNorm vs BatchNorm, vanishing/exploding gradients, BPE tokenization, cosine vs dot attention, LoRA mechanics, class-imbalanced fine-tuning).
  - Resources: [The Illustrated Transformer](https://jalammar.github.io/illustrated-transformer/) | [Dive into Deep Learning](https://d2l.ai/) | [Video: AssemblyAI — Deep Learning & NLP Review](https://www.youtube.com/@AssemblyAI)

## Month 5: LLMs, RAG & Applied AI Engineering

**Focus:** Prompt versioning, Pydantic structured outputs, safe tool calling, hybrid RAG, automated evals, guardrails, FastAPI, and Docker Compose.  
**Milestone Project:** Dockerized Production-Style RAG Service (FastAPI + hybrid retrieval + citations + automated eval table + CI tests)

### Week 17: Modern LLM Application Engineering (12.0 hrs)

*Goal:* Build reliable, testable, schema-validated LLM pipelines with structured outputs and safe tool calling.

- [ ] **Prompt engineering as software: system prompts, few-shot, CoT, and prompt versioning** (`W17-T1` · concept · 3.5h)
  - Deliverable: Done when: a versioned prompt module tests 3 prompt strategies on 12 fixed input cases (including edge/ambiguous cases) and logs pass-rate and token usage to a Markdown comparison table.
  - Resources: [Prompt Engineering Guide](https://www.promptingguide.ai/) | [Anthropic Engineering Blog](https://www.anthropic.com/engineering) | [Video: Andrej Karpathy — Intro to LLMs](https://www.youtube.com/@AndrejKarpathy) | [DeepLearning.AI Free Short Courses](https://www.deeplearning.ai/courses/)
- [ ] **Structured JSON outputs with Pydantic schema validation, retries, and fallbacks (free-tier API or local Ollama)** (`W17-T2` · practice · 4.5h)
  - Deliverable: Done when: an extractor turns 10 messy unstructured texts into strict Pydantic models (using a free-tier API or local Ollama) with automatic retry on validation error, deterministic fallback on failure, and unit tests mocking invalid JSON.
  - Resources: [Pydantic Documentation](https://docs.pydantic.dev/latest/) | [OpenAI Structured Outputs Guide](https://platform.openai.com/docs/guides/structured-outputs) | [Ollama Local LLMs](https://ollama.com/) | [Video: Pixegami — Structured LLM Engineering](https://www.youtube.com/@pixegami)
- [ ] **Function/tool calling and bounded agent loops (max steps, timeouts, allowlists)** (`W17-T3` · practice · 4.0h)
  - Deliverable: Done when: a safe 2-tool assistant (calculator + local document search, runnable on Gemini free tier or local Ollama) validates tool arguments via Pydantic, enforces a max-iteration cap and tool allowlist, and logs every tool trace.
  - Resources: [Building Effective Agents](https://www.anthropic.com/engineering/building-effective-agents) | [Gemini Function Calling Docs](https://ai.google.dev/gemini-api/docs/function-calling) | [Ollama Local LLMs](https://ollama.com/) | [Video: CampusX — Agentic AI & Tool Calling](https://www.youtube.com/@campusx-official)

### Week 18: RAG (Retrieval-Augmented Generation) (12.0 hrs)

*Goal:* Architect accurate, cited, hybrid-retrieval document Q&A pipelines instead of brittle LLM wrappers.

- [ ] **Document ingestion, structure-aware chunking, overlap tuning, and rich metadata** (`W18-T1` · practice · 4.0h)
  - Deliverable: Done when: an ingestion pipeline parses PDF/Markdown docs into chunks carrying `doc_id`, `source`, `section`, and `page` metadata, and compares 2 chunk sizes (`300` vs `600` tokens) on retrieval sanity checks.
  - Resources: [LlamaIndex RAG Concepts](https://docs.llamaindex.ai/en/stable/) | [Hugging Face Open-Source AI Cookbook](https://huggingface.co/learn/cookbook/index) | [Video: Pixegami — RAG From Scratch](https://www.youtube.com/@pixegami)
- [ ] **Vector stores (FAISS/Chroma) & hybrid retrieval (BM25 + dense + RRF fusion)** (`W18-T2` · practice · 4.5h)
  - Deliverable: Done when: a local index supports dense search, BM25 keyword search, and Reciprocal Rank Fusion (RRF), plus a comparison table showing Hit@5 improvement of hybrid vs dense-only on 10 queries.
  - Resources: [FAISS Wiki](https://github.com/facebookresearch/faiss/wiki) | [Chroma Documentation](https://docs.trychroma.com/) | [Video: Krish Naik — Vector DBs & Hybrid RAG](https://www.youtube.com/@krishnaik06)
- [ ] **Grounded generation, inline source citations, reranking, and abstention fallback** (`W18-T3` · practice · 3.5h)
  - Deliverable: Done when: responses cite exact `[doc:chunk]` IDs verified to exist in retrieved context, and 5 out-of-scope questions cleanly trigger the "I don't know based on the provided documents" fallback.
  - Resources: [Hugging Face Open-Source AI Cookbook](https://huggingface.co/learn/cookbook/index) | [Sentence-Transformers Cross-Encoders](https://www.sbert.net/) | [Video: AssemblyAI — Grounded RAG & Reranking](https://www.youtube.com/@AssemblyAI)

### Week 19: LLM Evaluation, Guardrails & FastAPI (12.0 hrs)

*Goal:* Measure RAG quality objectively, harden against LLM security risks, and expose services via FastAPI.

- [ ] **Golden eval dataset & automated RAG metrics (Recall@k, MRR, faithfulness, answer relevance)** (`W19-T1` · practice · 4.5h)
  - Deliverable: Done when: a versioned 25-item golden Q&A JSON dataset (including 5 unanswerable questions) runs through an automated eval script outputting Recall@5, MRR, abstention accuracy, and faithfulness scores.
  - Resources: [Ragas Documentation](https://docs.ragas.io/en/stable/) | [OpenAI Evals Guide](https://platform.openai.com/docs/guides/evals) | [Video: DataTalksClub — LLM Zoomcamp & Evals](https://www.youtube.com/@DataTalksClub)
- [ ] **Guardrails & observability: OWASP LLM Top 10, prompt injection tests, PII masking, cost logs** (`W19-T2` · concept · 3.0h)
  - Deliverable: Done when: middleware enforces max input length, flags basic email/phone PII patterns, blocks 3 prompt-injection test strings, and logs per-request latency (ms), tokens, and estimated USD cost as structured JSON.
  - Resources: [OWASP Top 10 for LLM Apps](https://owasp.org/www-project-top-10-for-large-language-model-applications/) | [Video: AssemblyAI — LLM Safety & Guardrails](https://www.youtube.com/@AssemblyAI)
- [ ] **Serve ML/NLP/RAG pipelines via FastAPI + Pydantic + OpenAPI docs** (`W19-T3` · practice · 4.5h)
  - Deliverable: Done when: FastAPI exposes `/health`, `/ready`, and `/ask` (or `/predict`) with strict request/response schemas, timeout handling, clean 4xx/5xx errors, and 5 passing `TestClient` tests.
  - Resources: [FastAPI Official Tutorial](https://fastapi.tiangolo.com/tutorial/) | [Pydantic Documentation](https://docs.pydantic.dev/latest/) | [Video: Pixegami — FastAPI Deployment Tutorials](https://www.youtube.com/@pixegami)

### Week 20: Month 5 Capstone: Dockerized RAG / AI API (12.0 hrs)

*Goal:* Deliver your flagship applied AI engineering repo—built to survive a senior engineer's code review.

- [ ] **Containerize FastAPI RAG service with multi-stage Dockerfile & Docker Compose** (`W20-T1` · project · 4.5h)
  - Deliverable: Done when: `docker compose up --build` starts cleanly with a non-root user, healthcheck, `.env.example` (zero hardcoded secrets), and serves a verified `curl /ask` response end-to-end. Bonus: deploy a live public demo on Hugging Face Spaces or Render free tier so recruiters can test it in one click.
  - Resources: [Docker Get Started Guide](https://docs.docker.com/get-started/) | [Docker Compose Docs](https://docs.docker.com/compose/) | [Video: TechWorld with Nana — Docker Full Course](https://www.youtube.com/@TechWorldwithNana) | [Hugging Face Spaces Free Hosting](https://huggingface.co/spaces)
- [ ] **Ship capstone polish: eval table, unit/integration tests, Mermaid diagram & demo** (`W20-T2` · project · 5.0h)
  - Deliverable: Done when: GitHub repo displays a Mermaid architecture diagram, automated eval metrics table (baseline dense vs hybrid + rerank), passing pytest suite, cost/latency benchmarks, and a 60-second demo GIF or screenshots. Bonus: include a 2-minute Loom/screen walkthrough link explaining retrieval, evals, and cost tradeoffs.
  - Resources: [Mermaid Documentation](https://mermaid.js.org/intro/) | [Make a README Guide](https://www.makeareadme.com/) | [Video: Krish Naik — End-to-End GenAI Portfolio](https://www.youtube.com/@krishnaik06)
- [ ] **LLM, RAG & Agentic AI interview drill** (`W20-T3` · interview · 2.5h)
  - Deliverable: Done when: you record crisp 2-minute system explanations covering chunking tradeoffs, hybrid search + RRF, hallucination mitigation, RAG eval metrics, tool-calling safety, and cost/latency optimization.
  - Resources: [Prompt Engineering Guide](https://www.promptingguide.ai/) | [Building Effective Agents](https://www.anthropic.com/engineering/building-effective-agents) | [Video: DataTalksClub — RAG & LLM Interview Prep](https://www.youtube.com/@DataTalksClub)

## Month 6: MLOps, System Design & Job Readiness

**Focus:** MLflow tracking, GitHub Actions CI/CD, drift monitoring, Python/SQL DSA, ML system design, portfolio branding, and active interviewing.  
**Milestone Project:** Job-Ready AI/ML Portfolio (3–4 Polished Repos) + ATS Resume + Active Application & Mock Interview Pipeline

### Week 21: MLOps Essentials & CI/CD (12.0 hrs)

*Goal:* Prove to hiring managers you can ship, version, test, and monitor ML systems reliably—not just train models once.

- [ ] **Experiment tracking & model registry with MLflow** (`W21-T1` · practice · 4.0h)
  - Deliverable: Done when: 5+ runs from your Month 3 or Month 4 project log params, CV/test metrics, confusion matrix artifact, and register the winning model version inside local MLflow UI with a screenshot in README.
  - Resources: [MLflow Documentation](https://mlflow.org/docs/latest/index.html) | [Video: Krish Naik — MLflow & Experiment Tracking](https://www.youtube.com/@krishnaik06)
- [ ] **CI/CD automation with GitHub Actions (ruff lint + pytest + Docker build check)** (`W21-T2` · practice · 4.0h)
  - Deliverable: Done when: `.github/workflows/ci.yml` runs automatically on push/PR (executing `ruff check`, `pytest`, and optionally Docker build) and shows a green passing CI badge on your flagship repo README.
  - Resources: [GitHub Actions Quickstart](https://docs.github.com/en/actions/get-started/quickstart) | [Ruff Documentation](https://docs.astral.sh/ruff/) | [Video: TechWorld with Nana — GitHub Actions CI/CD](https://www.youtube.com/@TechWorldwithNana)
- [ ] **Production monitoring: data drift, concept drift, latency SLAs, and retraining triggers** (`W21-T3` · concept · 4.0h)
  - Deliverable: Done when: you generate a sample Evidently drift HTML report comparing reference vs shifted data AND add a concrete monitoring/alerting + rollback runbook section to your flagship README.
  - Resources: [Evidently AI Documentation](https://docs.evidentlyai.com/) | [Designing ML Systems Resources](https://github.com/chiphuyen/dmls-book) | [Video: DataTalksClub — MLOps Zoomcamp](https://www.youtube.com/@DataTalksClub)

### Week 22: DSA Refresher & ML System Design (12.0 hrs)

*Goal:* Clear coding screens, SQL live tests, and open-ended ML system design rounds with structured thinking.

- [ ] **Python DSA core patterns: arrays, hash maps, strings, two pointers, sliding window, Big-O** (`W22-T1` · interview · 5.0h)
  - Deliverable: Done when: you solve 12 Easy/Medium problems cleanly without peeking, state time/space complexity aloud, and log pattern notes for every problem you stumbled on.
  - Resources: [NeetCode Practice Roadmap](https://neetcode.io/practice) | [Grind 75 Study Plan](https://www.techinterviewhandbook.org/grind75/) | [LeetCode Problemset](https://leetcode.com/problemset/) | [Video: NeetCode — DSA Patterns in Python](https://www.youtube.com/@NeetCode)
- [ ] **ML & GenAI System Design (requirements, data, features, modeling, evals, serving, monitoring)** (`W22-T2` · interview · 4.0h)
  - Deliverable: Done when: you write 2 crisp one-page design docs (1: Real-time Fraud/Spam Classifier, 2: Enterprise RAG Support Assistant) including bottlenecks, latency budgets, offline vs online metrics, and fallbacks.
  - Resources: [ML Systems Design Guide](https://github.com/chiphuyen/machine-learning-systems-design) | [Designing ML Systems Notes](https://github.com/chiphuyen/dmls-book) | [Video: Krish Naik — ML System Design](https://www.youtube.com/@krishnaik06)
- [ ] **Timed Python & SQL live-coding mock assessment** (`W22-T3` · interview · 3.0h)
  - Deliverable: Done when: you complete a 60-minute closed-book timed mock (2 Python problems + 2 SQL window/join queries), review optimal solutions, and rewrite any brute-force attempt cleanly.
  - Resources: [StrataScratch SQL & Python](https://www.stratascratch.com/) | [HackerRank SQL Domain](https://www.hackerrank.com/domains/sql) | [Video: NeetCode — Coding Interview Walkthroughs](https://www.youtube.com/@NeetCode)

### Week 23: Portfolio Polish, Resume & GitHub Branding (12.0 hrs)

*Goal:* Package 6 months of engineering work into recruiter-ready, quantified proof of impact.

- [ ] **Draft an ATS-friendly 1-page AI/ML resume with quantified impact bullets** (`W23-T1` · interview · 4.0h)
  - Deliverable: Done when: a clean 1-page PDF resume uses Action + Tech + Metric bullets (e.g., Recall@5, F1 delta, latency), passes text-copy ATS check, and aligns keywords against 5 saved target JDs.
  - Resources: [Tech Interview Handbook: Resume Guide](https://www.techinterviewhandbook.org/resume/) | [Overleaf CV Templates](https://www.overleaf.com/latex/templates/tagged/cv) | [Video: NeetCode — Tech Resume & Career Tips](https://www.youtube.com/@NeetCode)
- [ ] **Polish GitHub profile README and pin your top 3–4 flagship repositories** (`W23-T2` · project · 4.0h)
  - Deliverable: Done when: your GitHub profile README links directly to your live/demo repos, and every pinned repo has problem statement, architecture diagram, benchmark metrics, CI badge, license, and 3-command quickstart.
  - Resources: [GitHub Profile README Docs](https://docs.github.com/en/account-and-profile) | [Make a README Guide](https://www.makeareadme.com/) | [Video: freeCodeCamp — GitHub Portfolio Tips](https://www.youtube.com/@freecodecamp)
- [ ] **Optimize LinkedIn profile & prepare 5 STAR behavioral engineering stories** (`W23-T3` · interview · 4.0h)
  - Deliverable: Done when: LinkedIn headline/About/Featured showcase your 2 strongest repos, and 5 written STAR stories cover debugging a tough bug, technical tradeoff, learning fast, collaboration/conflict, and a mistake + fix.
  - Resources: [Tech Interview Handbook: Behavioral Guide](https://www.techinterviewhandbook.org/behavioral-interview/) | [LinkedIn Jobs](https://www.linkedin.com/jobs/) | [Video: NeetCode — Behavioral Interview Prep](https://www.youtube.com/@NeetCode)

### Week 24: Mock Interviews, Networking & Job Applications (12.0 hrs)

*Goal:* Launch a disciplined, feedback-driven job search while systematically closing remaining interview gaps.

- [ ] **Targeted applications: apply to 15–20 well-matched AI/ML, Applied AI, or NLP roles** (`W24-T1` · interview · 4.0h)
  - Deliverable: Done when: a tracking sheet logs company, role, JD link, resume version, date applied, referral contact, and follow-up date for all 15–20 high-fit submissions.
  - Resources: [LinkedIn Jobs](https://www.linkedin.com/jobs/) | [Wellfound Startup Jobs](https://wellfound.com/) | [Video: Krish Naik — AI/ML Job Search Strategy](https://www.youtube.com/@krishnaik06)
- [ ] **Cold outreach & referral requests (10 concise, project-first messages)** (`W24-T2` · interview · 2.5h)
  - Deliverable: Done when: 10 tailored messages to engineers/hiring managers stay under 100 words, reference something specific about their team/product, and include a direct link to your flagship RAG/ML demo.
  - Resources: [LinkedIn Jobs](https://www.linkedin.com/jobs/) | [Tech Interview Handbook](https://www.techinterviewhandbook.org/) | [Video: NeetCode — Networking & Referrals](https://www.youtube.com/@NeetCode)
- [ ] **Complete 2 full mock interviews (1 ML/project deep-dive + 1 coding/SQL screen)** (`W24-T3` · interview · 3.5h)
  - Deliverable: Done when: both mocks are completed (peer or recorded self-review), scored against a rubric (correctness, clarity, tradeoffs, edge cases), and distilled into a prioritized 2-week revision list.
  - Resources: [Pramp Mock Interviews](https://www.pramp.com/) | [interviewing.io](https://interviewing.io/) | [Video: NeetCode — Mock Coding Interviews](https://www.youtube.com/@NeetCode)
- [ ] **Final roadmap retrospective & post-6-month specialization plan** (`W24-T4` · review · 2.0h)
  - Deliverable: Done when: you export final progress (`python planner.py export --out ROADMAP.md`), archive metrics across all 6 months, and pick 1 post-month-6 track (MLOps/infra, fine-tuning/post-training, or evals/agents).
  - Resources: [AI Engineer Roadmap](https://roadmap.sh/ai-engineer) | [Hugging Face LLM Course](https://huggingface.co/learn/llm-course) | [Video: Andrej Karpathy — Continuing AI Mastery](https://www.youtube.com/@AndrejKarpathy)

---

*Generated automatically by `aiml-planner`. Curated video tutors & official docs live in `configs/tutors.json`. Run `python planner.py export --out ROADMAP.md` after updating progress.*
