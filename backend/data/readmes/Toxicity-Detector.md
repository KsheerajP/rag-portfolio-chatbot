---
project_name: Toxicity-Detector
description: ''
language: Python
last_updated: 2026-05-23T01:51:38Z
repo_url: https://github.com/KsheerajP/Toxicity-Detector
---

# Toxicity Detection with Classical and Transformer-Based Models

A comparative NLP study training and evaluating four models including MLP, BERT, BERTweet and HateBERT on multi-label toxic comment classification with cross-domain generalization testing from Wikipedia to Reddit.


## Table of Contents

- [Overview](#overview)
- [Research Questions](#research-questions)
- [Pipeline](#pipeline)
- [Datasets](#datasets)
- [Models](#models)
- [How Each Model Works — Code Level](#how-each-model-works--code-level)
- [Training Setup](#training-setup)
- [Evaluation Strategy](#evaluation-strategy)
- [Results](#results)
- [Key Findings](#key-findings)
- [Figures](#figures)
- [Project Structure](#project-structure)
- [Installation](#installation)
- [Usage](#usage)
- [Key Technical Details](#key-technical-details)
- [Known Issues](#known-issues)

## Overview

Automated toxicity detection in online text is a multi-label classification problem, where a comment can simultaneously be `toxic`, `obscene`, `threatening`, and `insulting`. This project builds and compares four approaches of increasing sophistication:

1. A **classical TF-IDF + MLP baseline** that requires no pretrained weights
2. **BERT** — general-purpose transformer pretraining
3. **BERTweet** — BERT pretrained specifically on 850M English tweets
4. **HateBERT** — BERT further pretrained on toxic Reddit content

Beyond in-domain accuracy, the project evaluates **cross-domain generalization**: models trained on Wikipedia talk page comments are tested on Reddit data from the `allenai/real-toxicity-prompts` dataset, which is a completely different platform, writing style, and vocabulary. This tests whether models learn generalizable toxicity signals or overfit to domain-specific language patterns.


## Research Questions

1. Does fine-tuning a domain-specific transformer (HateBERT) outperform a general-purpose one (BERT) on both in-domain and cross-domain toxic comment classification?
2. Does social media pretraining (BERTweet) improve recall of informal/slang-based toxicity?
3. How badly does a vocabulary-bound classical model (TF-IDF MLP) degrade when tested on out-of-domain text?
4. Which toxic categories are hardest to detect, and does pretraining domain matter for rare categories like `threat` and `identity_hate`?


## Pipeline

```
                    +---------------------------------------+
                    |           RAW TEXT INPUT              |
                    |                                       |
                    |   Wikipedia talk page comment         |
                    |            --- or ---                 |
                    |   Reddit prompt (Real Toxicity        |
                    |   Prompts dataset)                    |
                    +------------------+--------------------+
                                       |
                    +------------------+--------------------+
                    |                  |                    |
                    v                  |                    v
        +-----------+----------+       |       +-----------+----------+
        |      MLP PATH        |       |       |  TRANSFORMER PATH    |
        |                      |       |       |                      |
        |  TfidfVectorizer     |       |       |  BERT / HateBERT     |
        |  · max_features=20K  |       |       |  · WordPiece tokens  |
        |  · ngram=(1,2)       |       |       |  · max_length=64     |
        |  · stop_words=en     |       |       |                      |
        |         |            |       |       |  BERTweet            |
        |         v            |       |       |  · BPE tokenizer     |
        |  Sparse (N x 20K)    |       |       |  · max_length=128    |
        |         |            |       |       |         |            |
        |         v            |       |       |         v            |
        |  TruncatedSVD(512)   |       |       |  { input_ids,        |
        |         |            |       |       |    attention_mask }  |
        |         v            |       |       |         |            |
        |  Dense (N x 512)     |       |       |  PyTorch tensors     |
        +----------+-----------+       |       +----------+-----------+
                   |                   |                  |
                   +-------------------+------------------+
                                       |
                                       v
                    +------------------+--------------------+
                    |           MODEL FORWARD PASS          |
                    +------------------+--------------------+
                    |                  |                    |
                    v                  |                    v
        +-----------+----------+       |       +-----------+----------+
        |          MLP         |       |       |  BERT / BERTweet /   |
        |                      |       |       |  HateBERT            |
        |  Input (512-dim)     |       |       |                      |
        |         |            |       |       |  Transformer encoder |
        |         v            |       |       |  · 12 layers         |
        |  Linear(512->1024)   |       |       |  · 768-dim hidden    |
        |  ReLU + Dropout(0.2) |       |       |         |            |
        |         |            |       |       |         v            |
        |         v            |       |       |  [CLS] token (768d)  |
        |  Linear(1024->512)   |       |       |         |            |
        |  ReLU + Dropout(0.2) |       |       |         v            |
        |         |            |       |       |  Classification head |
        |         v            |       |       |         |            |
        |  Linear(512->6)      |       |       |         v            |
        |  6 raw logits        |       |       |  6 raw logits        |
        +----------+-----------+       |       +----------+-----------+
                   |                   |                  |
                   +-------------------+------------------+
                                       |
                                       v
                    +------------------+--------------------+
                    |          LOSS  &  INFERENCE           |
                    |                                       |
                    |  Training:  BCEWithLogitsLoss         |
                    |             (sigmoid applied inside)  |
                    |                                       |
                    |  Inference: sigmoid(logits) > 0.5     |
                    |             --> binary prediction     |
                    +------------------+--------------------+
                                       |
                                       v
                    +------------------+--------------------+
                    |            6 BINARY LABELS            |
                    |                                       |
                    |  toxic          severe_toxic          |
                    |  obscene        threat                |
                    |  insult         identity_hate         |
                    |                                       |
                    |  (multi-label: multiple can be true)  |
                    +----------+-------------+--------------+
                               |             |
               +---------------+             +---------------+
               |                                             |
               v                                             v
  +------------------------+               +------------------------+
  |    IN-DOMAIN EVAL      |               |   CROSS-DOMAIN EVAL    |
  |                        |               |                        |
  |  Wikipedia val set     |               |  Reddit comments       |
  |  15,958 samples        |               |  allenai/real-toxicity |
  |                        |               |  -prompts (HuggingFace)|
  |  Metrics:              |               |  10,000 samples        |
  |  · Multi-label F1      |               |                        |
  |  · Binary accuracy     |               |  Metrics:              |
  |  · Precision / Recall  |               |  · Binary accuracy     |
  |  · ROC-AUC             |               |  · Precision / Recall  |
  |  · Exact match acc     |               |  · ROC-AUC             |
  +------------------------+               |  · Domain gap delta    |
                                           +------------------------+
```


## Datasets

### Jigsaw Toxic Comment Classification (Training)

| Property | Value |
|----------|-------|
| Source | Wikipedia Talk Pages (Jigsaw/Kaggle) |
| Total Samples | 159,571 |
| Labels | `toxic`, `severe_toxic`, `obscene`, `threat`, `insult`, `identity_hate` |
| Label Type | Multi-label binary (a comment can have multiple labels) |
| Train / Val Split | 80% / 20% (`random_state=42`) |
| Class Imbalance Fix | 90% of non-toxic samples dropped in BERTweet training run to balance classes |
| Final Training Size | ~120,000 samples (after imbalance correction) |
| File | `training/train.csv` |

**Label distribution note:** The dataset is heavily imbalanced, where the majority of comments are non-toxic. The `prepare_bertweet_dropped()` function in `train_wikipedia.py` addresses this by dropping 90% of non-toxic rows before training, keeping all toxic examples.

### Real Toxicity Prompts (Cross-Domain Evaluation)

| Property | Value |
|----------|-------|
| Source | Reddit comments — HuggingFace `allenai/real-toxicity-prompts` |
| Evaluation Samples | 10,000 (`random_state=42`) |
| Toxicity Score Source | Perspective API scores embedded in the dataset |
| Binary Label Threshold | Toxicity score ≥ 0.5 → toxic |
| Toxic Samples | 2,163 (21.6%) |
| Non-Toxic Samples | 7,837 (78.4%) |

The cross-domain evaluation is intentionally challenging, where models never see Reddit text during training. Reddit has different vocabulary, slang, formatting and community-specific language patterns compared to Wikipedia talk pages.


## Models

### MLP — Classical Baseline
A vocabulary-dependent pipeline with no pretrained knowledge:
- **Step 1 — TF-IDF:** Converts raw text to a sparse 20K-feature matrix using unigrams and bigrams, with English stop word removal
- **Step 2 — SVD:** `TruncatedSVD` compresses the sparse 20K matrix to 512 dense float32 dimensions making it memory-efficient and removes correlated TF-IDF features
- **Step 3 — MLP:** 3-layer neural network (`512 → 1024 → 512 → 6`) with ReLU and Dropout(0.2)
- **Limitation:** Features are vocabulary-bound, if a word wasn't in the Wikipedia training corpus, it gets zero weight. This is why cross-domain performance collapses.

### BERT
`google-bert/bert-base-cased` — 12-layer transformer, 110M parameters, pretrained on English Wikipedia + BooksCorpus using masked language modeling. Max token length set to **64** (shorter than BERTweet/HateBERT), adequate for Wikipedia comments but may truncate longer Reddit posts.

### BERTweet
`vinai/bertweet-base` — same BERT architecture but pretrained on **850 million English tweets**. Uses BPE (Byte-Pair Encoding) tokenization instead of WordPiece and max token length **128**. The intuition: toxic language online is heavily informal, uses abbreviations, slang, and unusual capitalization, tweet pretraining should encode these patterns better than Wikipedia pretraining.

### HateBERT
`GroNLP/hateBERT` — BERT further pretrained on the **RAL-E corpus**, a large dataset of Reddit comments from communities known for abusive language. This gives it the closest vocabulary alignment to real toxic content. Uses FP16 mixed precision training with 500 warmup steps and weight decay. Has a dedicated CLI entry point (`train_hatebert.py`) with `argparse` support.


## How Each Model Works — Code Level

### `mlp.py` — TF-IDF + MLP

**`TfidfSVDTransformer`**
```python
tfidf = TfidfVectorizer(max_features=20000, ngram_range=(1,2), stop_words='english')
svd   = TruncatedSVD(n_components=512, random_state=42)
```
`fit_transform()` runs TF-IDF then SVD and returns a `float32` numpy array. `transform()` applies only the fitted transformers — critical to avoid data leakage on the validation set.

**`MLP` (nn.Module)**
```
Input (512) → Linear → ReLU → Dropout(0.2)
           → Linear → ReLU → Dropout(0.2)
           → Linear → 6 logits
```
The output layer has no activation — raw logits are fed directly to `BCEWithLogitsLoss`, which applies sigmoid internally for numerical stability.

**Training loop** tracks 6 metrics per epoch: train loss, dev loss, dev accuracy (element-wise), macro F1, micro F1, and **exact match accuracy** (all 6 labels correct simultaneously). Exact match is the strictest metric and always lower than element-wise accuracy.


### `bert.py` — BERT Fine-Tuning

Originally developed in Google Colab (file header: *"Automatically generated by Colab"*). Recommended to run in Colab with GPU for reproducibility.

**Key implementation details:**
- `encode_texts()` uses `AutoTokenizer` with `padding="max_length"`, `truncation=True`, `max_length=64`
- `BertDataset` wraps encodings + labels into a PyTorch Dataset returning `{input_ids, attention_mask, labels}`
- **Gradient accumulation:** effective batch size = 64, GPU batch = 16, accumulation steps = 4. This simulates a larger batch without requiring more GPU memory.
- **FP16 mixed precision:** `torch.amp.autocast` + `GradScaler` — reduces memory usage and speeds up matrix ops on compatible GPUs
- Evaluation computes the full suite: accuracy, precision, recall, F1 (micro + macro), ROC-AUC, confusion matrix, and per-class F1 for all 6 labels


### `bertweet.py` — BERTweet Fine-Tuning

- Custom `BertTweetClassifier` class wrapping `vinai/bertweet-base` with a classification head
- `TOKENIZER_NAME` exported as a module-level constant so evaluation scripts can import it directly
- Max length = **128** tokens (longer than BERT's 64 — BPE tokenization of tweets produces more tokens)
- Lower learning rate (`lr=1e-5`) than BERT (`2e-5`) — BERTweet's tweet-specific pretraining is more sensitive to fine-tuning
- Model saved as `bertweet_model.pth` via `torch.save(model.state_dict(), ...)`


### `hatebert.py` + `train_hatebert.py` — HateBERT Fine-Tuning

The only model with a dedicated CLI entry point:
```bash
python train_hatebert.py --train_csv training/train.csv --output_dir outputs/hatebert
```
**Training specifics:**
- AdamW with `lr=2e-5`, `weight_decay=0.01` — L2 regularization via weight decay, absent in BERT/BERTweet runs
- **500 warmup steps** — linear LR warmup from 0 to `2e-5` before the main schedule
- FP16 mixed precision
- Batch: 32 train / 64 eval
- Training time: ~45 minutes on GPU


### Evaluation Scripts

**`binary_toxicity_evaluation.py`**
Loads saved `.pth` model files (checks for existence before loading), runs binary classification metrics on the Wikipedia validation set. Converts multi-label predictions to binary using `preds.sum(axis=1) > 0` (toxic if any label is positive). Outputs: accuracy, precision, recall, F1, ROC-AUC, confusion matrix.

**`cross_validation_bertweet.py` / `cross_validation_mlp.py`**
Loads `allenai/real-toxicity-prompts` from HuggingFace, extracts text and toxicity scores from nested `prompt`/`continuation` dicts, thresholds at 0.5 for binary labels, samples 10K examples, runs model inference in batches of 64, computes the same metric suite as binary evaluation. Wandb is explicitly disabled (`os.environ['WANDB_DISABLED'] = 'true'`).

**`eval_mlp_on_train_sample.py`**
Sanity check — runs MLP on a sample of the training data to verify the model hasn't catastrophically overfit (should score higher on training data than validation).


## Training Setup

| Component | Configuration |
|-----------|---------------|
| Framework | PyTorch + HuggingFace Transformers |
| Training Environment | Google Colab GPU (BERT, BERTweet, HateBERT), local Python (MLP) |
| Hardware | CUDA GPU with FP16 mixed precision (transformer models) |
| Tokenization | WordPiece (BERT/HateBERT), BPE (BERTweet) |
| Loss Function | `BCEWithLogitsLoss` — all models, all labels |
| Inference Threshold | `sigmoid(logits) > 0.5` |
| Model Selection Metric | Macro F1 on validation set |
| Reproducibility | `random_state=42` throughout, `torch.manual_seed(42)` for MLP |

### Model-Specific Configurations

| Setting | MLP | BERT | BERTweet | HateBERT |
|---------|-----|------|----------|----------|
| Optimizer | Adam (lr=1e-3) | AdamW (lr=2e-5) | AdamW (lr=1e-5) | AdamW (lr=2e-5, wd=0.01) |
| Epochs | 4 | 3 | 3 | 3 |
| Batch Size | 32 | 64 (accum ×4) | 32 | 32 train / 64 eval |
| Max Seq Length | — | 64 tokens | 128 tokens | 128 tokens |
| Mixed Precision | No | FP16 | No | FP16 |
| Warmup Steps | — | — | — | 500 |
| Weight Decay | — | — | — | 0.01 |
| Training Time | — | — | — | ~45 min |


## Evaluation Strategy

Two evaluation tracks are run for each model:

### Track 1 — In-Domain (Wikipedia)
- **Dataset:** 20% holdout of Jigsaw training data (15,958 samples)
- **Task 1 — Multi-label:** predict all 6 labels, compute per-class F1 and macro F1
- **Task 2 — Binary:** collapse to "toxic or not" (any label positive), compute accuracy, precision, recall, F1, ROC-AUC, confusion matrix

### Track 2 — Cross-Domain (Reddit)
- **Dataset:** 10,000 sampled Reddit comments from `allenai/real-toxicity-prompts`
- **Binary task only** (Reddit data has a single continuous toxicity score, not 6 labels)
- Models run **zero-shot** on Reddit — no fine-tuning on Reddit data

### Metric: Exact Match Accuracy
Beyond standard element-wise accuracy, **exact match** requires all 6 label predictions to be correct simultaneously. This is far stricter — HateBERT scores 98.95% element-wise but only 92.52% exact match. The gap reveals how often models get 5/6 labels right but miss one.


## Results

### Binary Classification — Wikipedia Validation Set

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC |
|-------|----------|-----------|--------|----|---------|
| **HateBERT** | **98.95%** | **94.60%** | **95.07%** | **94.84%** | **99.68%** |
| BERTweet | 98.17% | 91.78% | 90.08% | 90.92% | 99.43% |
| BERT | 97.95% | 85.79% | 77.66% | 81.52% | 97.98% |
| MLP | 91.15% | 57.88% | 47.75% | 52.33% | 84.19% |

*Validation set: 15,958 samples*

### Cross-Domain Evaluation — Reddit (Real Toxicity Prompts)

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC |
|-------|----------|-----------|--------|----|---------|
| **HateBERT** | **89.66%** | **90.76%** | 58.11% | **70.86%** | **94.08%** |
| BERTweet | 88.93% | 90.00% | 54.92% | 68.22% | 93.45% |
| BERT | 88.71% | 89.05% | 54.51% | 67.62% | 93.02% |
| MLP | 74.22% | 27.57% | 11.79% | 16.52% | 49.79% |

*Evaluation set: 10,000 Reddit samples*

### Domain Gap Analysis (Wikipedia → Reddit)

| Model | Accuracy Drop | F1 Drop | Relative F1 Drop |
|-------|--------------|---------|-----------------|
| HateBERT | −9.29% | −23.98% | 25.3% |
| BERTweet | −9.24% | −22.70% | 24.9% |
| BERT | −9.24% | −13.90% | 17.0% |
| **MLP** | **−16.93%** | **−35.81%** | **68.4%** |

### Multi-Label Per-Class F1 (Wikipedia Validation)

| Label | HateBERT | BERTweet | BERT | MLP |
|-------|----------|----------|------|-----|
| Toxic | 0.8202 | **0.8409** | 0.8152 | 0.7138 |
| Severe Toxic | 0.5185 | 0.3484 | **0.5232** | 0.2250 |
| Obscene | 0.8338 | **0.8342** | 0.8059 | 0.7570 |
| Threat | **0.5682** | 0.5419 | 0.5432 | 0.3902 |
| Insult | **0.7806** | 0.7732 | 0.7622 | 0.6739 |
| Identity Hate | **0.6113** | 0.5663 | 0.5844 | 0.3081 |
| **Macro F1** | **0.6888** | 0.6489 | 0.6724 | 0.5113 |


## Key Findings

**Domain-specific pretraining wins on rare toxic categories**
HateBERT's pretraining on toxic Reddit content gives it the highest F1 on `threat` (+7.8% over MLP) and `identity_hate` (+30.3% over MLP), categories with far fewer training examples where general pretraining struggles to build meaningful representations.

**BERTweet leads on the main `toxic` label**
Despite losing to HateBERT overall, BERTweet achieves the highest F1 on the main toxic label (0.8409), suggesting social media pretraining better captures informal and slang-based expressions of general toxicity.

**Transformer models generalize cross-domain — MLP does not**
All BERT-based models maintain above 67% F1 on Reddit. MLP's ROC-AUC collapses to 0.4979, essentially random because TF-IDF features are completely vocabulary-bound to the Wikipedia training corpus. Reddit words that never appeared in training get zero weight regardless of how toxic they are.

**Recall is the biggest bottleneck in cross-domain transfer**
HateBERT's recall drops from 95.07% on Wikipedia to 58.11% on Reddit, a 36.96% absolute drop while precision stays high at 90.76%. Models are over-conservative on Reddit's unfamiliar vocabulary and writing styles, missing roughly 4 in 10 toxic Reddit comments.

**Exact match reveals hidden difficulty**
HateBERT achieves 92.52% exact match vs. 98.95% element-wise accuracy. The 6.4% gap represents samples where the model gets 5 of 6 labels right but misses one — a common failure mode in multi-label classification with correlated labels.

**`severe_toxic` is the hardest label across all models**
Every model scores lowest on `severe_toxic` (HateBERT: 0.5185, MLP: 0.2250). This label has the fewest positive training examples and its boundary with `toxic` is ambiguous — what separates "toxic" from "severely toxic" is subjective.


## Figures

All figures are pre-generated and stored in `Figures/`. Regenerate using the plotting scripts but they run from hardcoded training log values and do not require trained models.

| Figure | Description |
|--------|-------------|
| `Validation Loss All Models over Epochs.png` | Loss curves for HateBERT, BERTweet, BERT, MLP across 3 epochs |
| `Training and Dev Loss Over Epochs MLP.png` | MLP train vs dev loss — shows convergence across 4 epochs |
| `Dev Acc and Exact Match Over Epochs MLP.png` | MLP element-wise accuracy vs strict exact match per epoch |
| `Dev Accuracy vs Exact Match Accuracy by Model.png` | Side-by-side bar chart comparing element-wise vs exact match for all 4 models |
| `Per-Class F1 Scores of HateBERT (Multi-Label).png` | F1 per label for HateBERT |
| `Per-Class F1 Scores of Classical BERTweet (Multi-Label).png` | F1 per label for BERTweet |
| `Per-Class F1 Scores of BERT (Multi-Label).png` | F1 per label for BERT |
| `Per-Class F1 Scores of Classical MLP (Multi-Label).png` | F1 per label for MLP |
| `Confusion Matrix HateBERT (Binary Classification).png` | TP/FP/FN/TN — HateBERT on Reddit |
| `Confusion Matrix BERTweet (Binary Classification).png` | TP/FP/FN/TN — BERTweet on Reddit |
| `Confusion Matrix MLP (Binary Classification).png` | TP/FP/FN/TN — MLP on Reddit |


## Project Structure

```
Toxicity-Detector/
│
├── README.md
├── requirements.txt
│
├── training/
│   ├── train.csv                              Jigsaw dataset (159,571 Wikipedia comments)
│   ├── train_wikipedia.py                     Orchestration — MLP and BERTweet training entry points
│   ├── mlp.py                                 TfidfSVDTransformer + MLP model + training loop
│   ├── bert.py                                BERT fine-tuning with full evaluation suite (Colab)
│   ├── bertweet.py                            BertTweetClassifier + training loop
│   ├── hatebert.py                            HateBERT model class and training logic
│   │
│   └── evaluation/
│       ├── binary_toxicity_evaluation.py      Binary metrics for all models on Wikipedia val set
│       ├── cross_validation_bertweet.py       Cross-domain eval — BERTweet on Reddit
│       ├── cross_validation_mlp.py            Cross-domain eval — MLP on Reddit
│       └── eval_mlp_on_train_sample.py        Overfitting sanity check for MLP
│
├── train_hatebert.py                          HateBERT CLI entry point (argparse)
│
├── plotting/
│   ├── plotting.py                            Validation loss curves + per-class F1 bar charts
│   ├── plotting_matrix.py                     Confusion matrix visualizations (all 4 models)
│   ├── plotting_accuracy_bar.py               Dev accuracy vs exact match comparison bar chart
│   ├── Training data - mlp.txt                Raw epoch logs from MLP training run
│   ├── Training data - BERTweet.txt           Raw epoch logs from BERTweet training run
│   ├── Training data - hatebert.txt           Raw epoch logs from HateBERT training run
│   └── Training data - BERT.txt               Raw epoch logs from BERT training run
│
└── Figures/                                   11 pre-generated PNG visualizations
```


## Installation

```bash
git clone https://github.com/KsheerajP/Toxicity-Detector.git
cd Toxicity-Detector
pip install -r requirements.txt
```

**Dependencies:**
```
torch==2.0.1
transformers==4.30.2
scikit-learn==1.3.0
pandas==2.0.3
numpy==1.24.3
matplotlib==3.7.2
scipy==1.11.1
datasets        # for loading real-toxicity-prompts (HuggingFace)
```

The `datasets` library (`pip install datasets`) is required for cross-domain evaluation scripts but not listed in `requirements.txt` — install it separately if running Reddit evaluation.


## Usage

### Train MLP
```bash
cd training
# Edit train_wikipedia.py — uncomment prepare_MLP() in __main__
python train_wikipedia.py
```

### Train BERTweet (with class imbalance correction)
```bash
cd training
# prepare_bertweet_dropped() is active by default in __main__
python train_wikipedia.py
```

### Train BERT
```bash
# Recommended: run in Google Colab with GPU runtime
python training/bert.py
```

### Train HateBERT
```bash
python train_hatebert.py \
  --train_csv training/train.csv \
  --output_dir outputs/hatebert
```

### Run Binary Evaluation (All Models — Wikipedia)
```bash
cd training
python evaluation/binary_toxicity_evaluation.py
# Requires: bertweet_model.pth in current directory
```

### Run Cross-Domain Evaluation (Reddit)
```bash
cd training
python evaluation/cross_validation_bertweet.py
python evaluation/cross_validation_mlp.py
# Downloads real-toxicity-prompts from HuggingFace on first run
```

### Regenerate Figures
```bash
python plotting/plotting.py              # F1 bar charts + validation loss curves
python plotting/plotting_matrix.py       # Confusion matrices
python plotting/plotting_accuracy_bar.py # Dev accuracy vs exact match
# No trained models needed — uses hardcoded values from training logs
```


## Key Technical Details

| Detail | Value |
|--------|-------|
| Task type | Multi-label binary classification (6 labels) |
| Loss function | `BCEWithLogitsLoss` — numerically stable sigmoid + BCE in one op |
| Inference threshold | `sigmoid(logits) > 0.5` for all models |
| TF-IDF features | 20,000 max, unigrams + bigrams, English stop words removed |
| SVD compression | 512 dense components from 20K sparse TF-IDF features |
| MLP architecture | 512 → 1024 → 512 → 6, ReLU, Dropout(0.2) |
| BERT max tokens | 64 (shorter — Wikipedia comments are concise) |
| BERTweet max tokens | 128 (longer — BPE produces more tokens for informal text) |
| HateBERT max tokens | 128 |
| BERT gradient accumulation | 4 steps × 16 batch = 64 effective batch size |
| FP16 training | BERT and HateBERT only (`torch.amp.autocast` + `GradScaler`) |
| Class imbalance fix | Drop 90% of non-toxic samples in BERTweet training |
| Binary label conversion | `any(label > 0)` across 6 labels → binary toxic/not-toxic |
| Cross-domain threshold | Perspective API toxicity score ≥ 0.5 → toxic label |
| Reddit sample size | 10,000 (sampled with `random_state=42`) |
| Exact match metric | `np.all(preds == labels, axis=1).mean()` — all 6 must be correct |
| Wandb | Disabled in all evaluation scripts (`WANDB_DISABLED=true`) |
| Seeds | `random_state=42`, `torch.manual_seed(42)`, `random.seed(42)` |


## Known Issues

1. **BERT confusion matrix is a copy-paste of HateBERT** — `plotting_matrix.py` uses identical values (TP=1257, TN=7709, FP=128, FN=906) for both BERT and HateBERT. The correct BERT values should be extracted from a fresh run of `binary_toxicity_evaluation.py`.

2. **`train_wikipedia.py` entry point** — `prepare_MLP()` is commented out in `__main__` and `prepare_bertweet_dropped()` is active. Uncomment/swap depending on which model you want to train.

3. **`bert.py` Colab dependency** — developed and optimized for Google Colab. Running locally without a CUDA GPU falls back to CPU and is significantly slower (~10× or more). Colab with GPU runtime is strongly recommended.

4. **`datasets` missing from requirements.txt** — the `allenai/real-toxicity-prompts` loader requires the HuggingFace `datasets` library, which is not in `requirements.txt`. Run `pip install datasets` before cross-domain evaluation.

5. **`severe_toxic` is underperforming across all models** — the label has the fewest positive examples and is subjectively defined. No special handling (e.g., label-specific threshold tuning, focal loss) was applied.

6. **No inference script** — there is no standalone script to run a single text through a trained model and get predictions. Evaluation scripts require loading the full dataset.


### This Project is an Academic Project completed during my Master's Degree.
