---
project_name: T-Shirt-Size-Estimation
description: 'T-Shirt Size Estimation Using Monocular Camera Images'
language: Jupyter Notebook
last_updated: 2026-05-23T16:18:19Z
repo_url: https://github.com/KsheerajP/T-Shirt-Size-Estimation
---

# T-Shirt Size Estimator Using Monocular Camera

## Overview

A computer vision system that estimates key body measurements such as shoulder breadth, chest width, and torso height from a single photograph and maps them to standard T-shirt sizes (XS through XXL). Three approaches are implemented and rigorously compared: a fast landmark-based baseline, a geometry-corrected segmentation method and a trained deep learning model.

All three methods take a single image and the user's height in centimeters as input. No depth sensor, no specialized hardware and no tape measure required, designed for e-commerce applications where customers upload a photo to get an accurate size recommendation.

**Best result:** Deep Learning achieves **MAE of 1.166 cm and 89.17% accuracy** (predictions within ±2cm) on standard non-perspective images. Geometric method achieves **80% accuracy on perspective-distorted images** outperforming DL under challenging camera angles.


## Table of Contents

1. [The Three Methods](#the-three-methods)
2. [Method 1 — Baseline Landmark Model](#method-1--baseline-landmark-model)
3. [Method 2 — Geometric Model](#method-2--geometric-model)
4. [Method 3 — Deep Learning Model](#method-3--deep-learning-model)
5. [Results](#results)
6. [Size Chart](#size-chart)
7. [Datasets](#datasets)
8. [Project Structure](#project-structure)
9. [Installation](#installation)
10. [Usage](#usage)
11. [Strengths and Limitations](#strengths-and-limitations)
12. [Future Directions](#future-directions)
13. [Contributors](#contributors)


## The Three Methods

```
                     Input: single image + user height (cm)
                                       |
              +------------------------+------------------------+
              |                        |                        |
              v                        v                        v

  +----------------------+  +----------------------+  +----------------------+
  |       BASELINE       |  |      GEOMETRIC       |  |    DEEP LEARNING     |
  |                      |  |                      |  |                      |
  |  MediaPipe Pose      |  |  MediaPipe Pose      |  |  MediaPipe Pose      |
  |  landmarks only      |  |  + YOLOv8x-seg       |  |  landmarks           |
  |                      |  |  + clothing YOLO     |  |  -> neural network   |
  +----------------------+  +----------------------+  +----------------------+
              |                        |                        |
              v                        v                        v
  +----------------------+  +----------------------+  +----------------------+
  |  pixel distance      |  |  true shoulder from  |  |  67-dim input        |
  |  x scaling factor    |  |  mask edge walking   |  |  (66 landmark coords |
  |  (nose to ankle)     |  |  + garment length    |  |   + 1 height value)  |
  |                      |  |  from clothing seg   |  |  -> shared encoder   |
  |                      |  |                      |  |  -> per-output heads |
  +----------------------+  +----------------------+  +----------------------+
              |                        |                        |
              v                        v                        v
  +----------------------+  +----------------------+  +----------------------+
  |  shoulder_width      |  |  shoulder_width      |  |  shoulder_breadth    |
  |  torso_height        |  |  torso_height        |  |  chest               |
  |  chest = sw x 0.9   |  |                      |  |                      |
  |  (hardcoded ratio)   |  |                      |  |                      |
  +----------------------+  +----------------------+  +----------------------+
              |                        |                        |
              +------------------------+------------------------+
                                       |
                                       v
                          +------------------------+
                          |       get_size.py      |
                          |                        |
                          |  shoulder_width -> size|
                          |                        |
                          |  XS  <=  41 cm         |
                          |  S   <=  44 cm         |
                          |  M   <=  46 cm         |
                          |  L   <=  49 cm         |
                          |  XL  <=  52 cm         |
                          |  XXL <=  55 cm         |
                          +------------------------+
```


## Method 1 — Baseline Landmark Model

![Baseline Architecture](designs/Baseline.png)

The baseline method is the simplest approach with no segmentation and training. It uses MediaPipe's pre-trained pose model to extract 33 body landmarks from the image, then converts pixel distances to real-world centimeters using the user's known height as a scaling reference.

### How It Works

**Step 1 — Image Preprocessing**

If the input is a silhouette image:
- Gaussian blur → binary threshold → contour extraction (largest contour only)
- CLAHE (clipLimit=3.0, tileGridSize=8×8) applied on the L channel of LAB colorspace to enhance contrast

If the input is a regular photo: image is used as-is.

**Step 2 — Pose Detection**

MediaPipe Pose runs with `model_complexity=2`, `enable_segmentation=True`, `min_detection_confidence=0.5`. Returns 33 normalized landmarks (x, y coordinates as fractions of image dimensions).

**Step 3 — Scaling Factor**

```
pixel_height = (LEFT_ANKLE.y - NOSE.y) × image_height_px
scaling_factor = height_cm / pixel_height
```

This single factor converts all pixel measurements to centimeters based on the assumption that the full body is visible in frame.

**Step 4 — Measurement Calculation**

```
shoulder_width  = |LEFT_SHOULDER.x - RIGHT_SHOULDER.x| × width_px × scaling_factor

torso_height    = |midpoint(NOSE, shoulder_mid).y
                  - midpoint(LEFT_HIP, RIGHT_HIP).y| × height_px × scaling_factor

chest_width     = shoulder_width × 0.9   ← hardcoded ratio, not measured
```

**Limitation:** MediaPipe landmarks mark the center of the joint, not the body edge. Shoulder width measures joint-center to joint-center by consistently underestimate the true shoulder breadth by ~5.5cm on average. No correction for camera angle or perspective distortion.


## Method 2 — Geometric Model

![Geometric Architecture](designs/Geometric_Model.png)

The geometric method addresses the baseline's core flaw by using joint centers instead of body edges for shoulder measurement. It adds YOLOv8x instance segmentation to get a pixel-perfect binary mask of the person, then walks the mask boundary to find true shoulder extremity points. A second YOLO model handles clothing segmentation for accurate torso/garment length.

### How It Works

**Step 1 — Image Enhancement**

```python
ImageProcessor.enhance_image():
    CLAHE(clipLimit=3.0, tileGridSize=(8,8))  # on L channel
    FastNlMeansDenoising(h=10, searchWindow=7, blockSize=21)
    morphological close + open (kernel=5x5)
```

**Step 2 — Parallel Detection**

Two models run on the same image:

```
MediaPipe Pose                    YOLOv8x-seg
  model_complexity=2                person class_id=0
  min_confidence=0.3                conf_threshold=0.5
  33 landmarks (pixel coords)       binary mask of person silhouette
```

**Step 3 — True Shoulder Detection**

This is the key innovation over the baseline. Instead of using the landmark coordinate directly:

```python
def find_true_shoulder_point(mask, shoulder_point, direction):
    x, y = shoulder_point
    while mask[y, x] > 0:          # while still inside the person mask
        x += step if left else -step
        y -= step                   # walk diagonally outward + upward
    return (x - step, y + step)    # last point inside mask = true shoulder
```

Left shoulder walks left (x++), right shoulder walks right (x--), both walk up (-y) simultaneously. The result is the actual outermost shoulder point on the body silhouette not the joint center.

**Step 4 — Height Point Detection**

```
top point     = topmost nonzero pixel in person mask
hip_mid       = midpoint(LEFT_HIP, RIGHT_HIP) from landmarks
knees/ankles  = from landmarks, or inferred from mask if landmarks missing
total_height  = torso + max(left_leg_length, right_leg_length)
```

**Step 5 — Garment Length**

A second YOLO model (`best.onnx`, clothing classes [0, 4, 7]) segments the T-shirt:
```
binary_mask = union of all clothing class masks
torso_height = (bottom_y - top_y) of clothing mask × scaling_factor
```

**Step 6 — Real-World Conversion**

```
scaling_factor = user_height_cm / total_height_px
all measurements × scaling_factor → centimeters
```

**Step 7 — Visualizations (7 types)**

All generated and displayed when `generate_visualizations=True`:

| Visualization | Description |
|---|---|
| Pose skeleton | MediaPipe landmark connections overlaid on image |
| Segmentation overlay | YOLOv8 person mask blended with original |
| Mask + skeleton | Skeleton drawn on binary mask |
| Shoulder landmarks | Original vs true shoulder points compared |
| Shoulder width | Measurement line between true shoulder points |
| Height measurement points | Top, hip, knee, ankle points marked |
| Measurement distances | All computed distances annotated |

![Geometric Visualizations](all_images/vis/geo/all_transformations.png)

---

## Method 3 — Deep Learning Model

![DL Architecture](designs/DL_Model.png)

The deep learning method replaces all rule-based measurement logic with a neural network that learns the mapping from pose landmarks to real body dimensions directly from labeled training data. It captures non-linear relationships between landmark positions and actual measurements that neither geometric approach can model.

### How It Works

**Step 1 — Image Preprocessing**

```python
image resized to 512 × 512
if silhouette:
    morphological close + open (kernel=5×5)
else:
    MediaPipe segmentation mask applied
    non-person pixels → grey background (192, 192, 192)
```

**Step 2 — Landmark Extraction**

MediaPipe extracts 33 pose landmarks. Each landmark has (x, y) coordinates normalized to [0, 1]:
```
33 landmarks × 2 coordinates = 66 values
+ 1 user height value
= 67-dimensional input vector
```

**Step 3 — Neural Network Architecture**

```
Input: (batch, 67)
        |
+---------------------------------------+
|           Shared Encoder              |
|                                       |
|   Linear(67 -> 64)  -> ReLU          |
|   BatchNorm1d(64)   -> Dropout(0.5)  |
|   Linear(64 -> 128) -> ReLU          |
|   BatchNorm1d(128)                    |
+---------------------------------------+
        |
   +----+----+
   |         |
   v         v
+--------+ +--------+
|  Head  | |  Head  |
|        | |        |
| Linear | | Linear |
| 128->32| | 128->32|
| ReLU   | | ReLU   |
| Drop   | | Drop   |
| 32->1  | | 32->1  |
|        | |        |
|shoulder| | chest  |
|breadth | |        |
+--------+ +--------+
```

Each measurement gets its own specialized head with independent weights — allows the network to learn different feature combinations for breadth vs chest circumference.

**Step 4 — Training Configuration**

| Parameter | Value |
|---|---|
| Datasets | BodyM (AWS) + NOMO-3D-400-Scans |
| Train / Val split | 80% / 20% |
| Batch size | 8 |
| Epochs | 150 |
| Learning rate | 0.0001 |
| Weight decay | 1e-4 |
| Optimizer | Adam |
| Loss function | MSE |
| Early stopping | patience = 20 |
| Augmentation | random scaling, translation, Gaussian noise |
| Device | CUDA if available, else CPU |

**Training Curves**

![DL Training Loss](all_images/training/training_loss.png)
![DL Validation Errors](all_images/training/validation_errors.png)

**Step 5 — Evaluation Metrics**

```python
# utils.py
mae_threshold(y_true, y_pred, threshold=2.5)
    -> MAE + % predictions within ±2.5cm

rmse_threshold(y_true, y_pred, threshold=2.5)
    -> RMSE + % within ±2.5cm

r2_threshold(y_true, y_pred, threshold=2.5)
    -> R² score + % within ±2.5cm
```

**Saved weights:** `body_dim_using_dl/best_model.pth`

---

## Results

All accuracy figures use **±2cm threshold** — proportion of predictions falling within 2cm of ground truth measurement.

### Full Results Table

| Method | Test Condition | RMSE (cm) | MAE (cm) | Accuracy (%) |
|---|---|---|---|---|
| Baseline | Non-Perspective | 7.094 | 5.549 | 33.97 |
| Baseline | Perspective | 9.089 | 4.985 | 48.47 |
| Geometric | Non-Perspective | 3.758 | 2.749 | 60.90 |
| Geometric | Perspective | 4.037 | 2.433 | **80.00** |
| **Deep Learning** | **Non-Perspective** | **1.498** | **1.166** | **89.17** |
| Deep Learning | Perspective | 2.182 | 1.685 | 75.98 |

### Scatter Plots — Predicted vs Ground Truth

**Deep Learning — Non-Perspective (89.17% accuracy)**

![(scatter) DL Non-Perspective](<all_images/scatter_plots/dl/(scatter) dl_non_perspective.png>)

**Geometric — Perspective (80.00% accuracy)**

![(scatter) Geometric Perspective](<all_images/scatter_plots/geo/(scatter) geo_perspective.png>)

### Key Findings

**Deep Learning wins on standard images**
MAE of 1.166cm and 89.17% accuracy on non-perspective images. The neural network captures non-linear relationships between pose landmark configurations and actual body dimensions that something no rule-based method can do. Robust to lighting variation and pose differences via data augmentation.

**Geometric wins on perspective-distorted images**
80% accuracy vs DL's 75.98% under camera angle distortion. The mask-edge shoulder detection and scaling correction handle real-world distortion reliably. DL drops here because its training data was skewed toward non-perspective images, where augmentation (scaling, noise, translation) did not fully simulate perspective distortion.

**Baseline is insufficient for production**
33.97% accuracy on standard images with joint center measurements underestimate shoulder breadth by ~5.5cm on average. The chest = shoulder × 0.9 ratio is a rough approximation with no anatomical basis. Fails entirely on non-standard poses.

**Recommended approach**
Use Geometric method for perspective/distorted images and Deep Learning for standard front-facing photos. A hybrid combining geometric correction as preprocessing for the DL model is identified as the strongest future direction.

---

## Size Chart

Implemented in `get_size.py`. Iterates through the chart in order and returns the first size where `shoulder_width <= threshold`:

| Size | Max Shoulder Width |
|---|---|
| XS | ≤ 41 cm |
| S | ≤ 44 cm |
| M | ≤ 46 cm |
| L | ≤ 49 cm |
| XL | ≤ 52 cm |
| XXL | ≤ 55 cm |

```python
from get_size import suggest_size
size = suggest_size(shoulder_width_cm)   # returns 'XS', 'S', 'M', 'L', 'XL', or 'XXL'
```


## Datasets

| Dataset | Source | Usage |
|---|---|---|
| **BodyM** | AWS Open Data Registry | Primary training and evaluation, silhouette images paired with anthropometric ground truth measurements |
| **NOMO-3D-400-Scans** | 3D body scan dataset | Fine-tuning and additional validation — 3D scan measurements mapped to 2D landmark inputs |

Training data is stored as CSV files with image paths, extracted landmark coordinates, and ground truth measurements. Dataset split: 80% train / 20% validation, stratified by measurement range.


## Project Structure

```
T-Shirt-Size-Estimation/
    |
    +-- get_size.py                              size chart lookup — XS through XXL by shoulder width
    +-- utils.py                                 shared eval helpers — MAE, RMSE, R2, % within threshold
    +-- run.sh                                   bash runner script
    +-- use_BL.ipynb                             baseline model usage and demo notebook
    +-- use_DL.ipynb                             deep learning model usage and demo notebook
    +-- use_GEO3.ipynb                           geometric model usage and demo notebook
    +-- CS5330 Project Report Mukesh & Ksheeraj.pdf   full project report with results and analysis
    |
    +-- baseline_model/
    |       |
    |       +-- body_measurement.py              BodyMeasurement class
    |       |                                      - MediaPipe Pose (complexity=2)
    |       |                                      - nose-to-ankle scaling factor
    |       |                                      - shoulder width, torso height, chest (sw x 0.9)
    |       |                                      - CLAHE silhouette preprocessing
    |       +-- main.ipynb                        training and evaluation notebook
    |       +-- testing(no perspective).ipynb     evaluation on standard images
    |       +-- testing(perspective).ipynb        evaluation on perspective-distorted images
    |
    +-- geometric_model/
    |       |
    |       +-- body_measurement.py              BodyMeasurement orchestrator — coordinates all modules
    |       +-- image_processor.py               CLAHE (clip=3.0) + FastNlMeansDenoising enhancement
    |       +-- pose_detector.py                 MediaPipe Pose wrapper (complexity=2, conf=0.3)
    |       +-- segmentation_processor.py        YOLOv8x-seg person mask (class=0, conf=0.5)
    |       +-- measurement_calculator.py        true shoulder detection via mask edge walking,
    |       |                                      height point extraction, pixel-to-cm scaling
    |       +-- visualizer.py                    7 overlay visualizations
    |       |                                      (skeleton, seg mask, mask+skeleton, shoulder
    |       |                                       landmarks, shoulder width, height points, distances)
    |       +-- config.py                        YOLO/MediaPipe paths, vis colors, anatomy thresholds
    |       +-- main.ipynb                        main training and evaluation notebook
    |       +-- test(no perspective).ipynb        evaluation on standard images
    |       +-- test(perspective).ipynb           evaluation on perspective-distorted images
    |       +-- segmentation_training/            YOLO clothing model training (classes 0, 4, 7)
    |       +-- segmentation_testing/             clothing segmentation test outputs
    |
    +-- body_dim_using_dl/
    |       |
    |       +-- model.py                         BodyMeasurementModel
    |       |                                      - shared encoder: Linear(67->64->128) + BN + Dropout
    |       |                                      - per-output heads: shoulder-breadth, chest
    |       +-- data_processor.py                landmark extraction pipeline
    |       |                                      - resize to 512x512, background removal
    |       |                                      - 33 landmarks -> 67-dim CSV rows
    |       +-- dataset.py                        PyTorch Dataset — loads landmark CSVs + ground truth
    |       +-- model_manager.py                  train/eval loop, early stopping (patience=20)
    |       +-- config.py                         all hyperparameters, file paths, viz settings
    |       +-- visualizer.py                     scatter plots, training loss curves, validation errors
    |       +-- best_model.pth                    saved weights (trained on BodyM + NOMO-3D)
    |       +-- measurements-train.csv            training set with landmark coordinates + ground truth
    |       +-- measurements-test.csv             test set
    |       +-- measurements_with_landmarks.csv   full dataset with extracted landmarks
    |       +-- main.ipynb                        model training notebook
    |       +-- testing (perspective and non perspective).ipynb   evaluation notebook
    |
    +-- designs/
    |       +-- Baseline.png                     baseline architecture flow diagram
    |       +-- Geometric_Model.png              geometric model architecture flow diagram
    |       +-- DL_Model.png                     deep learning architecture flow diagram
    |
    +-- all_images/
            +-- camera_capture/                  perspective correction guide screenshots
            +-- scatter_plots/
            |       +-- bl/                      baseline scatter: predicted vs ground truth
            |       +-- geo/                     geometric scatter: predicted vs ground truth
            |       +-- dl/                      DL scatter: predicted vs ground truth
            +-- training/
            |       +-- training_loss.png        DL training + validation loss curves
            |       +-- validation_errors.png    per-measurement validation error over epochs
            +-- vis/
                    +-- bl/                      baseline measurement overlay on image
                    +-- geo/                     geometric 8-panel transformation visualization
                    +-- dl/                      DL landmark detection visualization
```


## Installation

```bash
git clone https://github.com/KsheerajP/T-Shirt-Size-Estimation.git
cd T-Shirt-Size-Estimation
pip install numpy==1.26.4 pandas==2.2.3 matplotlib==3.9.2 seaborn==0.13.2 \
    scikit-learn==1.5.2 opencv-python==4.10.0.84 mediapipe==0.10.18 \
    torch==2.2.2 torchvision==0.17.2 ultralytics==8.3.29 \
    transformers==4.47.0 open3d==0.17.0 pyglm==2.7.3 pyglet==2.0.19
```
Exact versions required — Mediapipe and Ultralytics have breaking API changes across versions.


## Usage

### Via Notebooks

```bash
jupyter notebook use_BL.ipynb       # Baseline
jupyter notebook use_DL.ipynb       # Deep Learning
jupyter notebook use_GEO3.ipynb     # Geometric
```

### Via Bash Script

```bash
bash run.sh
```

### Direct Python — Baseline

```python
from baseline_model.body_measurement import BodyMeasurement
from get_size import suggest_size

bm = BodyMeasurement(image_path="photo.jpg", height_cm=175, is_silhouette=False)
measurements = bm.execute()
# {'shoulder_width': 42.3, 'torso_height': 58.1, 'chest_width': 38.1}

print(suggest_size(measurements['shoulder_width']))   # -> 'M'
```

### Direct Python — Deep Learning

```python
from body_dim_using_dl.model import BodyMeasurementModel
import torch

model = BodyMeasurementModel()
model.load_state_dict(torch.load('body_dim_using_dl/best_model.pth'))
model.eval()
```

### Direct Python — Geometric

```python
from geometric_model.body_measurement import BodyMeasurement

bm = BodyMeasurement(
    image_path="photo.jpg",
    height=175,
    is_silhouette=False,
    generate_visualizations=True
)
result = bm.execute()
# result['real_measurements'] -> {'shoulder_width': 43.1, 'torso_height': 57.4, ...}
```


## Strengths and Limitations

| Method | Strengths | Limitations |
|---|---|---|
| Baseline | Fast, no GPU, no training data needed, simple setup | 33.97% accuracy — joint centers underestimate real breadth, no perspective handling, chest ratio is hardcoded |
| Geometric | Best under distorted angles (80%), no training needed, true shoulder detection | Requires visible full body, more compute than baseline, depends on YOLO model quality |
| Deep Learning | Best on standard images (89.17%), robust to lighting + pose via augmentation, scalable | Drops to 75.98% on perspective images due to training bias, needs GPU for training |

**Recommended hybrid:** Geometric perspective correction as preprocessing → DL inference for best of both.


## Future Directions

- **Depth estimation** — integrate Midas depth maps to eliminate reference object/height dependency
- **Hybrid model** — geometric correction feeding into DL for perspective-robust high accuracy
- **3D reconstruction** — multi-angle capture for full body shape estimation
- **Edge deployment** — model quantization for real-time mobile inference
- **Additional measurements** — waist, hip, inseam for full clothing size recommendations


---

### This Project is an Academic Project completed during my Master's Degree (CS5330 — Pattern Recognition and Computer Vision, Northeastern University).
