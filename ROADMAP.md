# 6-Month AI/ML Job Preparation Roadmap

> A structured 24-week (12 hrs/week, 288 hrs total) beginner-to-job-ready curriculum covering Python engineering, math, classical ML, deep learning, NLP/LLMs, RAG, MLOps, and interview readiness.

- **Target Role:** Junior AI/ML Engineer / Applied NLP Engineer
- **Duration:** 6 months (24 weeks)
- **Total Study Hours:** 288.0 hrs
- **Progress:** 0/76 tasks (0.0%) | 0.0 hrs done, 288.0 hrs remaining
- **Current Week:** Week 1

## Progress Overview

| Month | Focus Area | Tasks Done | Hours | Progress |
| :--- | :--- | :---: | :---: | :---: |
| Month 1 | Python, Git & Data Foundations | 0/15 | 0.0/48.0h | 0.0% |
| Month 2 | Math for ML & Applied Statistics | 0/12 | 0.0/48.0h | 0.0% |
| Month 3 | Classical Machine Learning | 0/12 | 0.0/48.0h | 0.0% |
| Month 4 | Deep Learning & NLP Fundamentals | 0/12 | 0.0/48.0h | 0.0% |
| Month 5 | LLMs, RAG & Applied AI Engineering | 0/12 | 0.0/48.0h | 0.0% |
| Month 6 | MLOps, System Design & Job Readiness | 0/13 | 0.0/48.0h | 0.0% |

---

## Month 1: Python, Git & Data Foundations

**Focus:** Clean Python engineering, Git workflows, NumPy/Pandas data handling, EDA, and SQL essentials.  
**Milestone Project:** Reusable EDA & Data Cleaning CLI Tool on a real Kaggle dataset

### Week 1: Dev Setup, Git & Core Python (12.0 hrs)

*Goal:* Set up a clean Python environment and master core data structures, functions, and Git basics.

- [ ] **Set up Python, virtual environments, VS Code, and Git** (`W01-T1` · practice · 2.0h)
  - Deliverable: Create a .venv and push your first commit to GitHub.
  - Resources: Python venv docs | Git Handbook
- [ ] **Python core syntax: lists, dicts, sets, comprehensions, loops** (`W01-T2` · concept · 4.0h)
  - Deliverable: Solve 10 beginner Python exercises covering dicts and list comprehensions.
  - Resources: Official Python Tutorial | Exercism Python track
- [ ] **Functions, modules, exceptions, and file I/O (CSV/JSON)** (`W01-T3` · practice · 4.0h)
  - Deliverable: Write a script that reads a CSV, cleans missing values, and exports summary JSON.
  - Resources: Real Python: Working with Files
- [ ] **Weekly review & Git branching practice** (`W01-T4` · review · 2.0h)
  - Deliverable: Practice creating a feature branch, PR, and merge in your repo.
  - Resources: Learn Git Branching

### Week 2: OOP, Typing, Testing & Framework Basics (12.0 hrs)

*Goal:* Write modular, reusable Python code—the foundation of real AI/ML frameworks.

- [ ] **OOP: classes, dataclasses, inheritance, and abstract base classes** (`W02-T1` · concept · 4.0h)
  - Deliverable: Implement a BaseModel interface with two simple subclass wrappers.
  - Resources: Real Python: OOP in Python 3 | Python abc & dataclasses docs
- [ ] **Type hints, logging, and argparse CLI tools** (`W02-T2` · practice · 3.0h)
  - Deliverable: Add type hints and logging to last week's CSV summary script.
  - Resources: Python typing docs | argparse tutorial
- [ ] **Unit testing fundamentals with unittest / pytest** (`W02-T3` · practice · 3.0h)
  - Deliverable: Write 6+ unit tests covering happy paths and edge cases.
  - Resources: pytest getting started
- [ ] **Code review of this framework's PlannerEngine & interfaces** (`W02-T4` · review · 2.0h)
  - Deliverable: Write a 5-bullet note explaining Inversion of Control in your own words.
  - Resources: src/aiml_planner/core/engine.py

### Week 3: NumPy, Pandas & Exploratory Data Analysis (12.0 hrs)

*Goal:* Manipulate tabular data confidently and visualize patterns.

- [ ] **NumPy arrays, vectorization, broadcasting, and matrix ops** (`W03-T1` · concept · 3.5h)
  - Deliverable: Replace slow Python loops with vectorized NumPy operations in a notebook.
  - Resources: NumPy Quickstart
- [ ] **Pandas DataFrames: filtering, groupby, merge, missing data** (`W03-T2` · practice · 4.5h)
  - Deliverable: Clean and aggregate a messy real-world CSV dataset (e.g., Titanic or Housing).
  - Resources: Kaggle Learn: Pandas
- [ ] **Data visualization with Matplotlib and Seaborn** (`W03-T3` · practice · 2.5h)
  - Deliverable: Create 5 informative plots (distribution, boxplot, correlation heatmap, etc.).
  - Resources: Kaggle Learn: Data Visualization
- [ ] **Weekly EDA recap & SQL warm-up** (`W03-T4` · review · 1.5h)
  - Deliverable: Document 3 data insights from your plots in Markdown.
  - Resources: SQLBolt lessons 1-5

### Week 4: SQL for ML & Month 1 Milestone Project (12.0 hrs)

*Goal:* Query datasets cleanly with SQL and ship your first portfolio mini-project.

- [ ] **SQL essentials: SELECT, WHERE, GROUP BY, JOIN, CTEs, window functions** (`W04-T1` · practice · 4.0h)
  - Deliverable: Solve 12 SQL queries using SQLite in Python or Mode SQL tutorial.
  - Resources: SQLBolt | Mode SQL Tutorial
- [ ] **Build Milestone 1: Reusable EDA & Data Cleaning CLI Tool** (`W04-T2` · project · 6.0h)
  - Deliverable: GitHub repo with modular code, unit tests, sample dataset report, and clear README.
  - Resources: Kaggle datasets
- [ ] **Month 1 retrospective & LinkedIn/GitHub progress post** (`W04-T3` · review · 2.0h)
  - Deliverable: Publish clean README + screenshots for Project 1.
  - Resources: Personal GitHub repo

## Month 2: Math for ML & Applied Statistics

**Focus:** Intuition-first Linear Algebra, Calculus, Probability, and Statistics—implemented directly in NumPy.  
**Milestone Project:** Linear & Logistic Regression Implemented from Scratch in NumPy

### Week 5: Linear Algebra Intuition (12.0 hrs)

*Goal:* Understand vectors, matrices, dot products, norms, and matrix transformations used in ML/DL.

- [ ] **Vectors, dot products, cosine similarity, and norms** (`W05-T1` · concept · 4.0h)
  - Deliverable: Implement cosine similarity in NumPy to compare 5 sample sentences/vectors.
  - Resources: 3Blue1Brown: Essence of Linear Algebra (Ch 1-5)
- [ ] **Matrices, multiplication, transpose, inverse, and projections** (`W05-T2` · concept · 4.0h)
  - Deliverable: Verify matrix shapes and solve a linear system using numpy.linalg.
  - Resources: 3Blue1Brown: Essence of Linear Algebra (Ch 6-9)
- [ ] **Eigenvalues, eigenvectors, and PCA intuition** (`W05-T3` · practice · 4.0h)
  - Deliverable: Reduce a 4D dataset to 2D with NumPy SVD/eigen-decomposition and plot it.
  - Resources: 3Blue1Brown Ch 14 | StatQuest: PCA

### Week 6: Calculus & Gradient Descent (12.0 hrs)

*Goal:* Build rock-solid intuition for derivatives, partial derivatives, chain rule, and optimization.

- [ ] **Derivatives, partial derivatives, and gradients** (`W06-T1` · concept · 4.0h)
  - Deliverable: Plot a quadratic loss curve and tangent lines in Matplotlib.
  - Resources: 3Blue1Brown: Essence of Calculus (Ch 1-4)
- [ ] **Chain rule and intuition behind backpropagation** (`W06-T2` · concept · 4.0h)
  - Deliverable: Derive gradients for a 2-layer scalar computation graph on paper + code.
  - Resources: Andrej Karpathy: micrograd intro video
- [ ] **Implement Gradient Descent & learning rate experiments** (`W06-T3` · practice · 4.0h)
  - Deliverable: Visualize convergence for too-small, good, and too-large learning rates.
  - Resources: StatQuest: Gradient Descent

### Week 7: Probability & Statistics for ML (12.0 hrs)

*Goal:* Master distributions, conditional probability, Bayes theorem, and hypothesis testing.

- [ ] **Mean, variance, covariance, correlation, and common distributions** (`W07-T1` · concept · 4.0h)
  - Deliverable: Simulate Normal, Binomial, and Poisson distributions in NumPy.
  - Resources: StatQuest: Statistics Fundamentals
- [ ] **Conditional probability, Bayes theorem, and maximum likelihood** (`W07-T2` · concept · 4.0h)
  - Deliverable: Build a tiny Naive Bayes spam-probability calculator in pure Python.
  - Resources: 3Blue1Brown: Bayes theorem | StatQuest: MLE
- [ ] **Hypothesis testing, p-values, confidence intervals, and A/B testing** (`W07-T3` · practice · 4.0h)
  - Deliverable: Run an A/B test simulation with scipy.stats and interpret the result.
  - Resources: StatQuest: p-values & Hypothesis Testing

### Week 8: Month 2 Milestone Project: ML from Scratch (12.0 hrs)

*Goal:* Connect math directly to code by building two core algorithms without scikit-learn.

- [ ] **Implement Linear Regression from scratch (NumPy + Gradient Descent)** (`W08-T1` · project · 4.5h)
  - Deliverable: Working class with .fit(), .predict(), MSE loss plot, and unit tests.
  - Resources: NumPy docs
- [ ] **Implement Logistic Regression from scratch (sigmoid + binary cross-entropy)** (`W08-T2` · project · 4.5h)
  - Deliverable: Compare your accuracy against scikit-learn LogisticRegression.
  - Resources: StatQuest: Logistic Regression
- [ ] **Month 2 review: Math interview Q&A flashcard notes** (`W08-T3` · interview · 3.0h)
  - Deliverable: Write concise answers to 15 common ML math/stats interview questions.
  - Resources: Personal notes

## Month 3: Classical Machine Learning

**Focus:** End-to-end supervised/unsupervised modeling with scikit-learn, XGBoost, proper validation, and feature engineering.  
**Milestone Project:** End-to-End Tabular ML Pipeline (Churn or Price Prediction) with Cross-Validation & Error Analysis

### Week 9: Supervised Learning Core & scikit-learn (12.0 hrs)

*Goal:* Learn train/val/test workflows, regression, classification, and scikit-learn Pipelines.

- [ ] **ML workflow, train/val/test splits, and avoiding data leakage** (`W09-T1` · concept · 3.0h)
  - Deliverable: Document 5 common data leakage mistakes and how to prevent them.
  - Resources: scikit-learn User Guide: Common Pitfalls
- [ ] **Linear/Ridge/Lasso regression, Logistic Regression, and KNN** (`W09-T2` · practice · 4.5h)
  - Deliverable: Build a clean scikit-learn ColumnTransformer + Pipeline baseline.
  - Resources: Kaggle Learn: Intro to ML | scikit-learn docs
- [ ] **Evaluation metrics: RMSE, MAE, R2, Precision, Recall, F1, ROC-AUC** (`W09-T3` · practice · 4.5h)
  - Deliverable: Write a reusable evaluation module comparing imbalanced vs balanced metrics.
  - Resources: StatQuest: ROC and AUC | scikit-learn metrics guide

### Week 10: Trees, Ensembles & Gradient Boosting (12.0 hrs)

*Goal:* Master the strongest tabular ML family used in industry interviews and competitions.

- [ ] **Decision Trees, overfitting, pruning, and Random Forests** (`W10-T1` · concept · 4.0h)
  - Deliverable: Compare Decision Tree vs Random Forest bias/variance behavior.
  - Resources: StatQuest: Random Forests
- [ ] **Gradient Boosting: XGBoost and LightGBM fundamentals** (`W10-T2` · practice · 5.0h)
  - Deliverable: Train and benchmark Logistic/Linear, Random Forest, and XGBoost.
  - Resources: Kaggle Learn: Intermediate ML | StatQuest: XGBoost
- [ ] **Hyperparameter tuning (Grid/RandomizedSearch) & cross-validation** (`W10-T3` · practice · 3.0h)
  - Deliverable: Use StratifiedKFold + RandomizedSearchCV and log fold scores.
  - Resources: scikit-learn Cross-Validation docs

### Week 11: Feature Engineering, Unsupervised ML & Explainability (12.0 hrs)

*Goal:* Improve model performance through features, clustering, and SHAP interpretation.

- [ ] **Feature engineering: encoding, scaling, binning, date/text features** (`W11-T1` · practice · 4.5h)
  - Deliverable: Create 5 domain features and measure CV score improvement.
  - Resources: Kaggle Learn: Feature Engineering
- [ ] **Unsupervised learning: K-Means, DBSCAN, and PCA** (`W11-T2` · practice · 4.0h)
  - Deliverable: Segment customers with K-Means and justify k with elbow/silhouette score.
  - Resources: scikit-learn Clustering guide
- [ ] **Model interpretability with Feature Importance & SHAP basics** (`W11-T3` · practice · 3.5h)
  - Deliverable: Generate global and local SHAP explanation plots for your best model.
  - Resources: Kaggle Learn: Machine Learning Explainability

### Week 12: Month 3 Milestone Project: Tabular ML Pipeline (12.0 hrs)

*Goal:* Ship a production-structured ML package—not just a messy notebook.

- [ ] **Design & build end-to-end Tabular ML repo (config, train, eval, predict)** (`W12-T1` · project · 7.0h)
  - Deliverable: Modular repo saving model artifact, metrics JSON, and confusion matrix/SHAP plots.
  - Resources: Kaggle Churn or House Prices dataset
- [ ] **Error analysis & write clear model card / README** (`W12-T2` · review · 2.5h)
  - Deliverable: Document baseline vs final scores, top errors, and next improvements.
  - Resources: Google Model Cards overview
- [ ] **Classical ML interview Q&A drill** (`W12-T3` · interview · 2.5h)
  - Deliverable: Answer 20 classical ML questions aloud (bias-variance, leakage, L1/L2, bagging vs boosting).
  - Resources: Personal flashcards

## Month 4: Deep Learning & NLP Fundamentals

**Focus:** PyTorch training loops, neural network best practices, NLP pipelines, embeddings, and Hugging Face Transformers.  
**Milestone Project:** Fine-Tuned Transformer Text Classifier or Semantic Search App

### Week 13: Neural Networks & PyTorch Foundations (12.0 hrs)

*Goal:* Write clean PyTorch training and evaluation loops from scratch.

- [ ] **PyTorch tensors, autograd, Dataset, and DataLoader** (`W13-T1` · concept · 4.0h)
  - Deliverable: Wrap a custom dataset in PyTorch Dataset + DataLoader.
  - Resources: PyTorch Learn the Basics
- [ ] **MLP architecture, activations, loss functions, Adam/SGD** (`W13-T2` · practice · 4.0h)
  - Deliverable: Build a reusable train_one_epoch() and evaluate() loop.
  - Resources: PyTorch Tutorials | 3Blue1Brown: Neural Networks
- [ ] **Regularization: dropout, weight decay, batch/layer norm, early stopping** (`W13-T3` · practice · 4.0h)
  - Deliverable: Log train vs val loss curves and reduce overfitting clearly.
  - Resources: PyTorch docs

### Week 14: CNNs, Transfer Learning & Classical NLP (12.0 hrs)

*Goal:* Get practical exposure to vision transfer learning and strong NLP baselines.

- [ ] **CNN intuition & transfer learning with a pretrained vision model** (`W14-T1` · practice · 3.5h)
  - Deliverable: Fine-tune a small pretrained ResNet/MobileNet on a tiny image dataset.
  - Resources: PyTorch Transfer Learning Tutorial
- [ ] **NLP basics: text cleaning, tokenization, bag-of-words, TF-IDF** (`W14-T2` · practice · 4.5h)
  - Deliverable: Build a fast TF-IDF + Logistic Regression text classification baseline.
  - Resources: scikit-learn Text Feature Extraction
- [ ] **Word & sentence embeddings intuition and similarity search** (`W14-T3` · concept · 4.0h)
  - Deliverable: Compute sentence embeddings and retrieve top-3 similar documents.
  - Resources: Sentence-Transformers docs

### Week 15: Attention, Transformers & Hugging Face (12.0 hrs)

*Goal:* Understand how Transformers work and use Hugging Face effectively.

- [ ] **Self-attention, multi-head attention, positional encoding, encoder vs decoder** (`W15-T1` · concept · 4.5h)
  - Deliverable: Draw the Transformer block and explain Q, K, V in plain English.
  - Resources: The Illustrated Transformer (Jay Alammar) | 3Blue1Brown: Attention
- [ ] **Hugging Face ecosystem: pipelines, tokenizers, datasets, Trainer** (`W15-T2` · practice · 4.5h)
  - Deliverable: Run zero-shot, sentiment, and embedding inference using Hugging Face.
  - Resources: Hugging Face NLP Course (Ch 1-3)
- [ ] **Transfer learning vs fine-tuning vs LoRA conceptual overview** (`W15-T3` · concept · 3.0h)
  - Deliverable: Compare when to use TF-IDF, pretrained embeddings, fine-tuning, or prompting.
  - Resources: Hugging Face PEFT docs

### Week 16: Month 4 Milestone Project: NLP / Transformer App (12.0 hrs)

*Goal:* Ship a strong NLP portfolio project comparing a classical baseline against a Transformer.

- [ ] **Fine-tune a small pretrained Transformer (e.g., DistilBERT) on a text task** (`W16-T1` · project · 6.5h)
  - Deliverable: Compare TF-IDF baseline vs DistilBERT (F1, confusion matrix, latency).
  - Resources: Hugging Face Course | Google Colab free GPU
- [ ] **Package inference script, error analysis, and clean README** (`W16-T2` · review · 3.0h)
  - Deliverable: GitHub repo with single-command inference and error examples.
  - Resources: Personal GitHub repo
- [ ] **Deep Learning & NLP interview drill** (`W16-T3` · interview · 2.5h)
  - Deliverable: Answer 15 questions on backprop, overfitting, embeddings, and attention.
  - Resources: Personal flashcards

## Month 5: LLMs, RAG & Applied AI Engineering

**Focus:** Prompt engineering, structured outputs, RAG pipelines, LLM evaluation, FastAPI serving, and Docker.  
**Milestone Project:** Production-Style RAG Assistant with FastAPI, Automated Evals, and Docker

### Week 17: Modern LLM Application Engineering (12.0 hrs)

*Goal:* Build reliable, testable LLM workflows with structured outputs and tool calling.

- [ ] **Prompt design patterns, system instructions, few-shot, chain-of-thought** (`W17-T1` · concept · 3.5h)
  - Deliverable: Build a prompt template module comparing 3 prompt versions on 10 test inputs.
  - Resources: Prompt Engineering Guide
- [ ] **Structured JSON outputs, schema validation (Pydantic), and error handling** (`W17-T2` · practice · 4.5h)
  - Deliverable: Extract validated JSON entities from raw text with retries/fallbacks.
  - Resources: Pydantic docs | Model provider API quickstart
- [ ] **Function/tool calling and simple agent loop fundamentals** (`W17-T3` · practice · 4.0h)
  - Deliverable: Build a safe 2-tool assistant (e.g., calculator + local doc lookup).
  - Resources: Provider tool-calling docs

### Week 18: RAG (Retrieval-Augmented Generation) (12.0 hrs)

*Goal:* Design accurate, grounded document Q&A pipelines instead of blind LLM wrappers.

- [ ] **Document ingestion, chunking strategies, and metadata tagging** (`W18-T1` · practice · 4.0h)
  - Deliverable: Implement a chunker with overlap and source-page metadata.
  - Resources: LangChain/LlamaIndex conceptual docs
- [ ] **Vector databases (FAISS/Chroma) & hybrid retrieval (BM25 + dense)** (`W18-T2` · practice · 4.5h)
  - Deliverable: Build a local vector index and inspect top-k retrieved chunks.
  - Resources: FAISS wiki | Chroma docs
- [ ] **Grounded generation, citations, and 'I don't know' fallback** (`W18-T3` · practice · 3.5h)
  - Deliverable: Return answers with source citations and reject out-of-scope questions.
  - Resources: RAG architecture articles

### Week 19: LLM Evaluation, Guardrails & FastAPI (12.0 hrs)

*Goal:* Measure quality objectively and expose AI pipelines as clean web APIs.

- [ ] **Build a golden eval dataset & RAG/LLM metrics (faithfulness, relevance, recall@k)** (`W19-T1` · practice · 4.5h)
  - Deliverable: Create 20 Q&A eval pairs and an automated evaluation script.
  - Resources: Ragas docs | OpenAI Evals guide
- [ ] **Guardrails: prompt injection basics, PII scrubbing, latency & cost logging** (`W19-T2` · concept · 3.0h)
  - Deliverable: Add token/latency logging and input length checks to your app.
  - Resources: OWASP Top 10 for LLM Apps
- [ ] **Serve your ML/NLP/RAG model using FastAPI + Pydantic** (`W19-T3` · practice · 4.5h)
  - Deliverable: REST API with /health and /predict (or /ask) endpoints and auto Swagger docs.
  - Resources: FastAPI official tutorial

### Week 20: Month 5 Capstone: Dockerized RAG / AI API (12.0 hrs)

*Goal:* Deliver your flagship applied AI portfolio project ready to show recruiters.

- [ ] **Containerize your FastAPI RAG service with Docker & .env config** (`W20-T1` · project · 4.5h)
  - Deliverable: Working Dockerfile + docker-compose.yml (no hardcoded secrets!).
  - Resources: Docker Get Started guide
- [ ] **Integrate evaluation report, tests, and architecture diagram** (`W20-T2` · project · 5.0h)
  - Deliverable: GitHub repo with passing tests, eval table, Mermaid diagram, and demo GIF/screenshots.
  - Resources: Mermaid docs
- [ ] **LLM & RAG interview practice** (`W20-T3` · interview · 2.5h)
  - Deliverable: Prepare crisp explanations of chunking tradeoffs, hallucination mitigation, and evals.
  - Resources: Personal notes

## Month 6: MLOps, System Design & Job Readiness

**Focus:** CI/CD, experiment tracking, ML system design, DSA refresher, portfolio polish, resume, mock interviews, and applications.  
**Milestone Project:** Job-Ready AI/ML Portfolio (3-4 Strong Repos) + Active Interview Pipeline

### Week 21: MLOps Essentials & CI/CD (12.0 hrs)

*Goal:* Show employers you can ship and maintain ML systems reliably.

- [ ] **Experiment tracking with MLflow (runs, params, metrics, model registry)** (`W21-T1` · practice · 4.0h)
  - Deliverable: Log 5 runs from your Month 3 or Month 4 project into local MLflow UI.
  - Resources: MLflow Quickstart
- [ ] **CI/CD automation with GitHub Actions (linting + unit tests)** (`W21-T2` · practice · 4.0h)
  - Deliverable: Add a working .github/workflows/ci.yml running ruff/pytest on every push.
  - Resources: GitHub Actions Quickstart
- [ ] **Production monitoring concepts: data drift, concept drift, retraining** (`W21-T3` · concept · 4.0h)
  - Deliverable: Write a monitoring checklist for your flagship project's README.
  - Resources: Evidently AI blog: ML monitoring

### Week 22: DSA Refresher & ML System Design (12.0 hrs)

*Goal:* Pass technical coding screens and system design discussions confidently.

- [ ] **Python DSA basics: arrays, hash maps, strings, two pointers, Big-O** (`W22-T1` · interview · 5.0h)
  - Deliverable: Solve 12 easy/medium coding problems cleanly without peeking.
  - Resources: NeetCode 150 (Easy subset) | LeetCode
- [ ] **ML System Design framework (requirements, data, features, model, eval, serving)** (`W22-T2` · interview · 4.0h)
  - Deliverable: Write 2 one-page designs: Spam Classifier and Recommendation/RAG System.
  - Resources: Chip Huyen: Designing ML Systems notes
- [ ] **SQL & Python live-coding timed mock** (`W22-T3` · interview · 3.0h)
  - Deliverable: Complete one 60-min timed Python + SQL practice test.
  - Resources: StrataScratch / HackerRank

### Week 23: Portfolio Polish, Resume & GitHub Branding (12.0 hrs)

*Goal:* Turn your hard work into recruiter-friendly proof of skill.

- [ ] **Write an ATS-friendly 1-page AI/ML resume with quantified project impact** (`W23-T1` · interview · 4.0h)
  - Deliverable: Final PDF resume reviewed against 5 target job descriptions.
  - Resources: Target JD keyword checklist
- [ ] **Polish GitHub profile README + pin your top 3-4 repos** (`W23-T2` · project · 4.0h)
  - Deliverable: Every pinned repo has: problem statement, architecture, metrics, quickstart, and demo.
  - Resources: GitHub profile repo
- [ ] **Optimize LinkedIn profile & prepare 5 STAR behavioral stories** (`W23-T3` · interview · 4.0h)
  - Deliverable: Draft 5 STAR stories (debugging, trade-off, learning fast, teamwork, failure).
  - Resources: Personal notes

### Week 24: Mock Interviews, Networking & Job Applications (12.0 hrs)

*Goal:* Launch a disciplined job search while closing remaining weak spots.

- [ ] **Targeted applications: apply to 15-20 well-matched AI/ML, NLP, or Data/ML roles** (`W24-T1` · interview · 4.0h)
  - Deliverable: Track every application, JD, tailored resume version, and status in a sheet.
  - Resources: LinkedIn Jobs, Wellfound, company career pages
- [ ] **Cold outreach & referrals (10 thoughtful messages to engineers/hiring managers)** (`W24-T2` · interview · 2.5h)
  - Deliverable: Send personalized messages linking directly to your flagship project demo.
  - Resources: LinkedIn
- [ ] **Complete 2 full mock interviews (1 ML/project deep-dive + 1 coding/SQL)** (`W24-T3` · interview · 3.5h)
  - Deliverable: Record weak areas and create a 2-week targeted revision list.
  - Resources: Peer mock / Pramp / self-recording
- [ ] **Final roadmap retrospective & ongoing post-6-month plan** (`W24-T4` · review · 2.0h)
  - Deliverable: Run `python planner.py export --out ROADMAP.md` and celebrate finishing 6 months!
  - Resources: aiml-planner CLI

---

*Generated automatically by `aiml-planner`. Run `python planner.py export --out ROADMAP.md` after updating progress.*
