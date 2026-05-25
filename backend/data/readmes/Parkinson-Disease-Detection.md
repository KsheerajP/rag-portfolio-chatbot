---
project_name: Parkinson-Disease-Detection
description: 'Early Detection of Parkinson’s Disease Using Machine Learning'
language: Jupyter Notebook
last_updated: 2026-05-23T16:49:09Z
repo_url: https://github.com/KsheerajP/Parkinson-Disease-Detection
---

# Early Detection of Parkinson's Disease Using Machine Learning

A comparative machine learning study for early detection of Parkinson's Disease using pre-computed vocal biomarkers. Six classifiers are evaluated across six experimental configurations with varying SMOTE-based class balancing, GridSearchCV hyperparameter tuning and SelectKBest feature selection to identify which combination of techniques yields the most clinically reliable predictions.

**Best result:** MLP with SMOTE + GridSearch achieves **91.5% accuracy, 97.7% recall, and 94.5% F1** on the held-out test set.


## Table of Contents

1. [Overview](#overview)
2. [Dataset](#dataset)
3. [Pipeline](#pipeline)
4. [Experimental Design](#experimental-design)
5. [How It Works](#how-it-works)
   - [Data Loading and Preprocessing](#data-loading-and-preprocessing)
   - [Feature Selection](#feature-selection)
   - [SMOTE Oversampling](#smote-oversampling)
   - [Model Training and GridSearch](#model-training-and-gridsearch)
   - [Evaluation](#evaluation)
   - [Visualizations](#visualizations)
6. [Results](#results)
   - [Best Configuration per Model](#best-configuration-per-model)
   - [Impact of SMOTE](#impact-of-smote)
   - [Impact of Feature Selection](#impact-of-feature-selection)
   - [Best RF Hyperparameters](#best-rf-hyperparameters)
7. [Key Findings](#key-findings)
8. [Feature Importance](#feature-importance)
9. [Project Structure](#project-structure)
10. [Installation and Usage](#installation-and-usage)
11. [Contributors](#contributors)


## Overview

Parkinson's Disease (PD) is a progressive neurological disorder. This project uses biomedical voice measurements to classify patients as having PD or being healthy. The study systematically evaluates how preprocessing techniques such as class balancing (SMOTE), feature selection (SelectKBest) and hyperparameter tuning (GridSearchCV) affect each classification performance across six model families.

The dataset is heavily imbalanced (75% PD, 25% healthy). Without correction, classifiers bias toward the majority class and miss actual healthy patients. The primary clinical objective is maximizing **recall** with missing a Parkinson's diagnosis carries far greater risk than a false positive.


## Dataset

| Property | Value |
|---|---|
| Source | UCI ML Repository — Parkinson's Dataset (ID 174) |
| Loaded via | `ucimlrepo.fetch_ucirepo(id=174)` |
| Total samples | 195 |
| Features | 22 pre-computed vocal biomarkers |
| Target | Binary — 1: Parkinson's, 0: Healthy |
| Class distribution | 147 Parkinson's (75.4%) / 48 Healthy (24.6%) |
| Train / Test split | 70% / 30% — stratified, random_state=42 |
| Train size | 136 samples |
| Test size | 59 samples |

### Vocal Features (22 total)

| Category | Features |
|---|---|
| Fundamental frequency | MDVP:Fo(Hz), MDVP:Fhi(Hz), MDVP:Flo(Hz) |
| Jitter (frequency variation) | MDVP:Jitter(%), MDVP:Jitter(Abs), MDVP:RAP, MDVP:PPQ, Jitter:DDP |
| Shimmer (amplitude variation) | MDVP:Shimmer, MDVP:Shimmer(dB), Shimmer:APQ3, Shimmer:APQ5, MDVP:APQ, Shimmer:DDA |
| Noise ratios | NHR, HNR |
| Nonlinear dynamics | RPDE, DFA, spread1, spread2, D2, PPE |

> **Note:** These are pre-extracted acoustic features from voice recordings, no raw audio files are processed in this project.

### Class Distribution

![Class Distribution](images/class_distribution.png)


## Pipeline

```
  +-----------------------------------------------+
  |           UCI Parkinson's Dataset             |
  |                                               |
  |   195 samples  x  22 vocal features           |
  |   147 Parkinson's  /  48 Healthy              |
  |   loaded via ucimlrepo.fetch_ucirepo(id=174)  |
  +-----------------------------------------------+
                         |
                         v
  +-----------------------------------------------+
  |              Preprocessing                    |
  |                                               |
  |   StandardScaler  ->  zero mean, unit var     |
  |   train_test_split(test=0.3, stratify=True)   |
  |   Train: 136 samples   Test: 59 samples       |
  +-----------------------------------------------+
                         |
          +--------------+--------------+
          |                             |
          v                             v
  +----------------+           +----------------+
  |   No SMOTE     |           |   With SMOTE   |
  |                |           |                |
  |  class ratio   |           |  oversample    |
  |  unchanged     |           |  minority      |
  |  75% / 25%     |           |  class to 50/50|
  +----------------+           +----------------+
          |                             |
          +--------------+--------------+
                         |
                         v
  +-----------------------------------------------+
  |         3 Experimental Scenarios              |
  |                                               |
  |  1. No GridSearch, No Feature Selection       |
  |     default hyperparameters, all 22 features  |
  |                                               |
  |  2. With GridSearch                           |
  |     5-fold CV, tuned hyperparameters          |
  |     all 22 features                           |
  |                                               |
  |  3. With GridSearch + Feature Selection       |
  |     SelectKBest(f_classif, k=8)               |
  |     top 8 features only                       |
  +-----------------------------------------------+
                         |
                         v
  +-----------------------------------------------+
  |              6 Classifiers                    |
  |                                               |
  |   LogisticRegression    KNN                   |
  |   SVM                   DecisionTree          |
  |   RandomForest          MLP                   |
  +-----------------------------------------------+
                         |
                         v
  +-----------------------------------------------+
  |               Evaluation                      |
  |                                               |
  |   Accuracy    Precision    Recall             |
  |   F1-score    ROC-AUC                         |
  |                                               |
  |   36 result rows total                        |
  |   (6 models x 3 scenarios x 2 SMOTE settings)|
  +-----------------------------------------------+
                         |
          +--------------+--------------+
          |                             |
          v                             v
  +--------------------+   +------------------------+
  |   Bar Charts       |   |   ROC Curves           |
  |                    |   |                        |
  |  Accuracy + Recall |   |  all 6 models per      |
  |  per model per     |   |  scenario, AUC labeled |
  |  scenario          |   |                        |
  |  No SMOTE vs SMOTE |   |  No SMOTE + GridSearch |
  |  side by side      |   |  SMOTE + GridSearch    |
  +--------------------+   +------------------------+
```


## Experimental Design

The study uses a **3 × 2 matrix** with 3 preprocessing scenarios × 2 SMOTE conditions for a total of **36 result rows** (6 classifiers × 6 scenarios).

| Scenario | GridSearch | Feature Selection | SMOTE |
|---|---|---|---|
| Baseline | ✗ | ✗ | ✗ |
| GridSearch only | ✓ | ✗ | ✗ |
| GridSearch + FeatureSelect | ✓ | ✓ | ✗ |
| SMOTE Baseline | ✗ | ✗ | ✓ |
| SMOTE + GridSearch | ✓ | ✗ | ✓ |
| SMOTE + GridSearch + FeatureSelect | ✓ | ✓ | ✓ |

**Why this structure:**
- **SMOTE** addresses the 75/25 class imbalance, without it the models learn to predict Parkinson's most of the time and still score high accuracy while missing healthy patients
- **SelectKBest** reduces the feature space from 22 to 8 using ANOVA F-scores, filtering out features with low discriminative power
- **GridSearchCV** (5-fold) finds optimal hyperparameters per model, without it the default parameters are used


## How It Works

### Data Loading and Preprocessing

The dataset is fetched directly from UCI via `ucimlrepo` with no manual download needed. Features are standardized using `StandardScaler` (zero mean, unit variance) before any model sees them. The data is split 70/30 with `stratify=y` to preserve the 75/25 class ratio in both train and test sets without stratification, a random split could skew class distribution and make evaluation misleading.


### Feature Selection

`SelectKBest` with `f_classif` computes ANOVA F-statistics between each of the 22 features and the target label, then keeps the top 8. The selector is **fit only on training data** and then applied to test data using the same feature mask, this prevents data leakage where test set information could influence which features are chosen. The 8 selected features are dominated by nonlinear dynamics: `spread1`, `PPE`, `D2`, `RPDE`, `DFA` and select jitter/shimmer measures.


### SMOTE Oversampling

The training set has ~102 Parkinson's samples and ~34 Healthy samples. SMOTE generates **synthetic** Healthy samples by interpolating between existing Healthy samples in feature space not by duplicating them but until both classes are equal at ~102 each. SMOTE is applied **only to the training set** after the split; the test set is never touched, so evaluation reflects real-world class distribution.


### Model Training and GridSearch

Six classifiers are trained in each scenario: Logistic Regression, KNN, SVM, Decision Tree, Random Forest, and MLP. When GridSearch is enabled, `GridSearchCV` runs 5-fold cross-validation over every combination in each model's parameter grid:

| Model | Parameters Searched |
|---|---|
| Logistic Regression | C: [0.01, 0.1, 1, 10, 100], solver: [lbfgs, liblinear] |
| KNN | n_neighbors: [3, 5, 7], weights: [uniform, distance] |
| SVM | C: [0.1, 1, 10], kernel: [rbf, linear] |
| Decision Tree | max_depth: [None, 5, 10], min_samples_split: [2, 5] |
| Random Forest | n_estimators: [50, 100, 150], max_depth: [None, 10, 20], min_samples_split: [2, 5] |
| MLP | hidden_layer_sizes: [(16,), (32,), (16,16)], activation: [relu, tanh], solver: [lbfgs, adam], alpha: [0.0001, 0.001] |

For RF, this is 18 hyperparameter combinations × 5 folds = 90 fits per model. The best estimator from cross-validation is then evaluated on the held-out test set.


### Evaluation

Each model is evaluated on the test set with five metrics: Accuracy, Precision, Recall, F1 and ROC-AUC. The ROC curve (`fpr`, `tpr`) is stored per model so all six curves can be overlaid on one plot per scenario. Results from all 36 configurations are collected into a single DataFrame, sorted by SMOTE condition, model and scenario for comparison.


### Visualizations

- **Bar charts** — Accuracy and Recall plotted side-by-side per model, generated separately for No SMOTE and SMOTE conditions, making it easy to see the effect of balancing at a glance
- **ROC curves** — all 6 models overlaid on one plot per scenario with AUC values labeled, showing how each model's ranking ability changes with SMOTE
- **Feature importance** — Random Forest `feature_importances_` plotted as a horizontal bar chart with a viridis palette, sorted in descending order

---

## Results

### Best Configuration per Model — With SMOTE + GridSearch

| Model | Accuracy | Recall | Precision | F1 | AUC |
|---|---|---|---|---|---|
| **MLP** | **91.5%** | **97.7%** | 91.5% | **94.5%** | 94.5% |
| SVM | 89.8% | 95.5% | 91.3% | 93.3% | **96.8%** |
| KNN | 88.1% | 88.6% | 95.1% | 91.8% | 94.2% |
| RF | 81.4% | 84.1% | 90.2% | 87.1% | 93.5% |
| LR | 81.4% | 79.5% | 94.6% | 86.4% | 85.3% |
| DT | 81.4% | 81.8% | 92.3% | 86.7% | 80.9% |

### Bar Charts — Accuracy and Recall per Model

**Without SMOTE:**

![Bar Chart No SMOTE](images/barchart_no_smote.png)

**With SMOTE:**

![Bar Chart With SMOTE](images/barchart_smote.png)

### ROC Curves

**Without SMOTE + GridSearch:**

![ROC Curves No SMOTE](images/roc_no_smote.png)

**With SMOTE + GridSearch:**

![ROC Curves With SMOTE](images/roc_smote.png)

### Impact of SMOTE — MLP Example

| Configuration | Accuracy | Recall | F1 |
|---|---|---|---|
| No SMOTE, No GridSearch | 89.8% | 95.5% | 93.3% |
| No SMOTE, GridSearch | 89.8% | 95.5% | 93.3% |
| SMOTE, No GridSearch | 91.5% | 93.2% | 94.3% |
| **SMOTE, GridSearch** | **91.5%** | **97.7%** | **94.5%** |

### Impact of Feature Selection — MLP with SMOTE

| Configuration | Accuracy | Recall | F1 |
|---|---|---|---|
| GridSearch, all 22 features | 91.5% | 97.7% | 94.5% |
| GridSearch + SelectKBest (k=8) | 77.9% | 84.1% | 85.1% |

Reducing to 8 features drops F1 by ~9 points — all 22 vocal features contribute meaningful signal.

### Best RF Hyperparameters (SMOTE + GridSearch)

```
max_depth:          None
min_samples_split:  2
n_estimators:       50
```

---

## Key Findings

**MLP + SMOTE + GridSearch is the strongest configuration**
Achieves 97.7% recall — the most critical metric for a medical screening tool where missing a diagnosis is far more harmful than a false positive.

**SVM has the best AUC (96.8%)**
Despite lower accuracy than MLP, SVM's ROC curve shows the best overall discrimination ability across all classification thresholds, making it the preferred choice if threshold tuning is needed post-deployment.

**SMOTE consistently improves recall across all models**
Without SMOTE, the 75/25 class imbalance biases models toward predicting Parkinson's (majority). SMOTE oversamples the Healthy minority class to 50/50, improving sensitivity without significantly sacrificing precision.

**Feature selection hurts performance**
SelectKBest(k=8) reduces MLP F1 from 94.5% to 85.1%. Random Forest's inherent feature weighting already handles redundancy, explicit selection removes informative features rather than noise.

**Decision Tree is the weakest model**
81.4% accuracy with AUC of 80.9%. Both GridSearch and SMOTE fail to improve it meaningfully beyond baseline. DT's high variance on small datasets limits its utility here.

**Small test set requires caution**
The test set is only 59 samples. Results above 90% accuracy should be interpreted conservatively performance on a larger external cohort may differ.

## Feature Importance

Feature importance extracted from the best RF model (SMOTE + GridSearch, `n_estimators=50`, `max_depth=None`):

![Feature Importance](images/feature_importance.png)

| Rank | Feature | Category |
|---|---|---|
| 1 | spread1 | Nonlinear measure of fundamental frequency variation |
| 2 | PPE | Pitch period entropy |
| 3 | D2 | Correlation dimension (nonlinear dynamic complexity) |
| 4 | RPDE | Recurrence period density entropy |
| 5 | DFA | Detrended fluctuation analysis (fractal scaling) |
| 6–8 | Jitter / Shimmer measures | Traditional frequency/amplitude variation |

Nonlinear dynamic features (`spread1`, `PPE`, `D2`) outrank traditional jitter and shimmer measures. This aligns with the medical literature, Parkinson's-induced voice tremor creates complex nonlinear perturbations better captured by dynamical measures than by simple variation statistics.


## Project Structure

```
Parkinson-Disease-Detection/
    |
    +-- code/
    |     +-- group-13-parkinsons-disease-detection.ipynb    main notebook — all experiments
    |     +-- group-13-parkinsons-disease-detection.pdf      exported PDF with outputs
    |
    +-- dataset/
    |     +-- parkinsons.zip                                 UCI Parkinson's dataset (local backup)
    |
    +-- images/                                              plots extracted from notebook
    |     +-- class_distribution.png
    |     +-- barchart_no_smote.png
    |     +-- barchart_smote.png
    |     +-- roc_no_smote.png
    |     +-- roc_smote.png
    |     +-- feature_importance.png
    |
    +-- literature-survey/                                   background reading and references
    +-- project-proposal/                                    initial CS6140 proposal documents
    +-- project-report/                                      final written report
    +-- presentation/                                        slide deck and presentation script
    +-- submission/                                          submitted deliverables
    |
    +-- CS6140 Project Proposal.pdf
    +-- Parkinson disease.pdf
    +-- BERT.pdf
    +-- frai-06-1084001.pdf
    +-- README.md
```


## Installation and Usage

```bash
git clone https://github.com/KsheerajP/Parkinson-Disease-Detection.git
cd Parkinson-Disease-Detection
pip install numpy pandas matplotlib seaborn scikit-learn imbalanced-learn ucimlrepo
```

Open and run the notebook:

```bash
jupyter notebook code/group-13-parkinsons-disease-detection.ipynb
```

The notebook runs all 36 experiment configurations sequentially, generates bar charts and ROC curves per scenario, extracts Random Forest feature importance and prints a full results DataFrame sorted by SMOTE condition, model, and scenario.

The dataset is fetched automatically via `ucimlrepo` — no manual download required.


### This Project is an Academic Project completed during my Master's Degree (CS6140 — Machine Learning, Northeastern University).
