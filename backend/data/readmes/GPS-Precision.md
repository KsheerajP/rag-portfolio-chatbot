---
project_name: GPS-Precision
description: 'TECHNIQUES TO IMPROVE THE GPS PRECISION'
language: C
last_updated: 2026-05-23T00:55:03Z
repo_url: https://github.com/KsheerajP/GPS-Precision
---

# Techniques to Improve GPS Accuracy Precision
A fully software-based dual-layer GPS enhancement pipeline using **Kalman Filtering** and **ANFIS** to reduce positioning error from ~6–10 meters to below 1 meter, implemented in C, MATLAB, and Python.

## Table of Contents

- [Overview](#overview)
- [Problem Statement](#problem-statement)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Algorithms](#algorithms)
- [Project Structure](#project-structure)
- [Module Breakdown](#module-breakdown)
- [Results](#results)
- [Quick Start](#quick-start)
- [Key Technical Details](#key-technical-details)
- [Known Gaps](#known-gaps)
- [Development Notes](#development-notes)

## Overview

Standard GPS receivers are prone to positioning errors caused by signal noise, multipath interference (signals bouncing off buildings), and satellite geometry (PDOP). In urban or semi-obstructed environments, this can result in errors of 6–10 meters which is unacceptable for precision navigation and defense applications.

This project implements a **two-stage software enhancement pipeline** that takes raw GPS coordinates and produces significantly more accurate estimates using algorithmic corrections with no hardware modification required. The pipeline was developed and validated using real GPS hardware specifications and live coordinate data.

## Problem Statement

| Issue | Impact |
|-------|--------|
| Signal noise from atmosphere / ionosphere | Random coordinate jitter |
| Multipath interference in urban environments | Ghost position offsets |
| Poor satellite geometry (high PDOP) | Amplified positioning error |
| Single GPS receiver dependency | No redundancy or cross-validation |

**Goal:** Reduce GPS positioning error below 1 meter using algorithmic techniques applicable to mobile applications, autonomous systems and simulation environments.

---

## Architecture

```
Raw GPS Input (Latitude, Longitude, Timestamp)
        │
        ↓
Geometric Estimation (Trilateration from 2 GPS sources)
        │
        ↓
Kinematic Prediction (velocity-based next-state estimation)
        │
        ↓
Kalman Filter (recursive noise reduction)
        │    ├── Predict: x̂ = F·x + process noise
        │    ├── Update: K = P·H' / (H·P·H' + R)
        │    └── Correct: x̂ = x̂ + K·(measurement - H·x̂)
        ↓
ANFIS Layer (Adaptive Neuro-Fuzzy Inference System)
        │    ├── Fuzzy rule-based inference
        │    └── Neural network weight adaptation
        ↓
Enhanced Coordinates (Latitude, Longitude)
        │
        ↓
Error Evaluation
        ├── Absolute Error (X, Y axes)
        ├── RMSE (Root Mean Squared Error)
        ├── PDOP (Position Dilution of Precision)
        └── HDOP (Horizontal Dilution of Precision)
        │
        ↓
Visualization (3D trajectory plots — MATLAB plot3)
```

## Tech Stack

| Layer | Technology |
|-------|------------|
| **Core Implementation** | C (GCC / Turbo C on Windows) |
| **Kalman Filter (primary)** | MATLAB (with Fuzzy Logic + Signal Processing Toolboxes) |
| **Kalman Filter (alternate)** | Python (NumPy) |
| **ANFIS** | MATLAB Fuzzy Logic Toolbox |
| **Visualization** | MATLAB `plot3` (3D trajectory plots) |
| **Data Storage** | CSV / XLSX (via C file I/O) |
| **Hardware Constants** | Real DRDO GPS receiver specs (PDOP: 3.303, σ: 1.7m) |
| **IDE** | VS Code (`.code-workspace` present), Turbo C |
| **OS** | Windows (compiled `.exe` binaries present) |

## Algorithms

### 1. Kalman Filter

The Kalman Filter is a recursive Bayesian estimator that smooths noisy GPS measurements by maintaining a running estimate of position and velocity.

**State vector (6D):** `[x, vx, y, vy, z, vz]`

**Key matrices:**
- `F` — State transition matrix (models constant-velocity motion)
- `H` — Measurement model (maps state to observable)
- `R` — Measurement noise covariance (σ² = 0.25 per axis)
- `Q` — Process noise covariance (σ² = 0.05 per axis)

**Two-step cycle per measurement:**
```
Predict:   x̂⁻ = F·x̂,   P⁻ = F·P·F' + Q
Update:    K = P⁻·H' / (H·P⁻·H' + R)
           x̂ = x̂⁻ + K·(z - H·x̂⁻)
           P = (I - K·H)·P⁻
```

The filter fuses data from **two GPS sources simultaneously**, weighting each by its estimated measurement noise.

---

### 2. Kinematic Position Prediction

Before the Kalman filter, a basic kinematic model predicts the next GPS position using:

```
distance  = √((x₂ - x₁)² + (y₂ - y₁)²)
speed     = distance / Δt
next_x    = x + Δt · speed
next_y    = y + Δt · speed
```

This predicted position seeds the Kalman filter's prior estimate.

---

### 3. Geometric Estimation (Trilateration)

Given two GPS receivers at known positions, the true position is estimated by solving a quadratic derived from the intersection geometry:

```
a·y² + b·y + c = 0  →  y = (-b ± √(b²-4ac)) / 2a
x = x₁ + (x₂ - x₁) · ((y - y₁) / (y₂ - y₁))
```

The geometrically closer root is selected as the valid solution.

---

### 4. Error Estimation

Using real hardware-derived constants:
- `PDOP = 3.303` (Position Dilution of Precision from GPS receiver spec)
- `σ = 1.7 m` (standard deviation from receiver datasheet)

```
estimated_error = √(PDOP² × σ² + 1)
absolute_error  = |predicted - actual|   (only accepted if < estimated_error)
```

---

## Project Structure

```
GPS-Precision/
│
├── Base Code/                        # Reference implementations
│   ├── GPS matlab.txt                # MATLAB Kalman Filter (primary, most complete)
│   ├── Python GPS.txt                # Python Kalman Filter (OOP-based, NumPy)
│   ├── C code gps.txt                # C Kalman Filter (struct-based, stdin I/O)
│   ├── Ploting.txt                   # MATLAB 3D visualization code (plot3)
│   └── Input.txt                     # MATLAB test datasets (synthetic GPS samples)
│
├── PredictionAndAbsError.c           # ★ Core module — kinematic prediction + error calc
├── Estimation.c                      # Geometric trilateration from 2 GPS sources
├── FileExtraction.c                  # CSV reader — loads GPS error samples
├── FileWriting.c                     # CSV/XLSX writer — logs experiment results
├── Comparsionerror.c                 # Comparison tool — estimated vs actual coordinates
│
├── prediction code.txt               # Draft of PredictionAndAbsError.c
├── estimation code.txt               # Draft of Estimation.c
├── fileextraction.txt                # Draft of FileExtraction.c
├── filewriting.txt                   # Draft of FileWriting.c
├── Compare.txt                       # Draft of Comparsionerror.c (with early bugs)
│
├── PredictionAndAbsError.exe         # Compiled Windows binary
├── Comparsionerror.exe               # Compiled Windows binary
├── estimation.exe                    # Compiled Windows binary
├── asd.exe                           # Compiled Windows binary
│
└── Ksheeraj Prakash Internship Report.pdf   # Full DRDO internship report
```

> **Note:** `.txt` files are iterative drafts. `.c` files are the final cleaned implementations. The development history from draft → final is fully preserved in the repo.

---

## Module Breakdown

### `PredictionAndAbsError.c` — Core Module ★
The primary working program. Takes two GPS readings and timestamps, predicts the next position using kinematics, and computes absolute error using real PDOP/variance constants.

**Input:** `t1, t2` (timestamps), `(x1, y1)` (GPS 1), `(x, y)` (GPS component)
**Output:** Predicted next state `(nx, ny)`, standard deviation, PDOP, absolute error `(abx, aby)`

---

### `Estimation.c` — Geometric Trilateration
Solves for the estimated true GPS position given readings from two separate GPS receivers using quadratic intersection geometry.

**Input:** Coordinates from GPS Receiver 1 and GPS Receiver 2
**Output:** Estimated latitude and longitude

---

### `FileWriting.c` — Data Logger
Writes GPS error experiment results to `Error.csv`. Supports add, display, and update operations via a struct-based record system.

**Struct fields:** `slno` (serial number), `samples[150]`, `abserr[30]`

---

### `FileExtraction.c` — Data Reader
Reads stored GPS error data back from `Error.csv` into float arrays for further analysis.

**Arrays:** `Xcod[200]`, `Ycod[200]`, `time[200]`

---

### `Comparsionerror.c` — Result Comparator
Manual validation tool. Compares estimated vs actual GPS coordinates and prints a human-readable verdict (greater / lesser / equal) for both latitude and longitude independently.

---

### `Base Code/GPS matlab.txt` — MATLAB Kalman Filter (Most Complete)
Full 6-state Kalman Filter implementation fusing two GPS sources. Includes all matrix definitions (F, H, R, Q), full predict-update loop, and outputs position + velocity estimates per timestep.

---

### `Base Code/Ploting.txt` — 3D Visualization
MATLAB code for visualizing GPS trajectories before and after filtering. Plots GPS System 1 (red circles) vs GPS System 2 (blue dots) in 3D space, with separate plots for position and velocity estimates.

---

## Results

| Metric | Before Enhancement | After Enhancement |
|--------|-------------------|-------------------|
| Typical GPS Error | 6–10 meters | **< 1 meter** |
| Best-case Error | ~6 meters | **30–50 cm** |
| RMSE Improvement | Baseline | **> 80% reduction** |
| Position Stability | High jitter | Significantly reduced |
| Trajectory Accuracy | Noticeable deviation | Close alignment with ground truth |

### Evaluation Metrics Used
- **RMSE** (Root Mean Squared Error) — primary accuracy metric
- **PDOP** (Position Dilution of Precision) — satellite geometry quality
- **HDOP** (Horizontal Dilution of Precision) — horizontal accuracy factor
- **Absolute Error** — per-axis deviation from ground truth

---

## Quick Start

### Prerequisites

**For C modules:**
- GCC or Turbo C (Windows)
- `math.h`, `stdio.h` standard libraries

**For MATLAB modules:**
- MATLAB R2021a or later
- Fuzzy Logic Toolbox
- Signal Processing Toolbox
- Mapping Toolbox *(optional — for trajectory plotting)*

**For Python module:**
- Python 3.7+
- NumPy

### Running the Core C Module

```bash
# Compile
gcc PredictionAndAbsError.c -o prediction -lm

# Run
./prediction
# Enter the time value t1 and t2: 0 1
# Enter the coordinates of GPS 1: 12.9716 77.5946
# Enter the coordinates of GPS component: 12.9720 77.5950
```

### Running the Geometric Estimation

```bash
gcc Estimation.c -o estimation -lm
./estimation
# Enter the coordinates of GPS 1: 12.9716 77.5946
# Enter the coordinates of GPS 2: 12.9720 77.5950
```

### Running the MATLAB Kalman Filter

```matlab
% Load test data from Base Code/Input.txt or define your own
gps1_data = [1000 2000 3000 10 20 30;
             1005 2005 3005 11 21 31;
             1010 2010 3010 12 22 32];
gps2_data = [1000 2000 3000 10 20 30;
             1005 2005 3005 11 21 31;
             1010 2010 3010 12 22 32];
delta_t = 1;

[position_estimate, velocity_estimate] = kalmanFilterGPS(gps1_data, gps2_data, delta_t);

% Visualize
plot3(position_estimate(:,1), position_estimate(:,2), position_estimate(:,3), 'b');
```

### Running the Python Kalman Filter

```python
from kalman import KalmanFilter

kf = KalmanFilter(process_variance=1,
                  estimated_measurement_variance1=9.0,   # σ=3.0m
                  estimated_measurement_variance2=16.0)  # σ=4.0m

measurements_gps1 = [12.9716, 12.9720, 12.9724]
measurements_gps2 = [12.9715, 12.9719, 12.9723]

for m1, m2 in zip(measurements_gps1, measurements_gps2):
    estimate = kf.input_latest_noisy_measurements(m1, m2)
    print(f"Filtered estimate: {estimate}")
```

---

## Key Technical Details

| Detail | Value |
|--------|-------|
| PDOP constant | `3.303` (from real DRDO GPS receiver spec) |
| Standard deviation | `1.7 m` (from GPS receiver datasheet) |
| Error acceptance threshold | `√(PDOP² × σ² + 1)` |
| Kalman state vector | `[x, vx, y, vy, z, vz]` (6D) |
| Measurement noise (R) | `0.25` per axis (diagonal) |
| Process noise (Q) | `0.05` per axis (diagonal) |
| Kinematic model | Constant velocity (`nx = x + Δt × speed`) |
| GPS sources fused | 2 simultaneous receivers |
| Trilateration method | Quadratic intersection, nearest-root selection |
| Data storage format | CSV (binary struct write via `fwrite`) |
| Visualization | MATLAB `plot3` — 3D trajectory (x, y, z) |
| Compile target | Windows (Turbo C / GCC), `conio.h` dependency |
| Languages | C, MATLAB, Python |
| RMSE improvement | > 80% across test cases |

---

## Known Gaps

1. **`conio.h` dependency** — `clrscr()` and `getch()` make the C code Windows/Turbo-C specific. Cross-platform build requires removing these.
2. **`FileExtraction.c` bug** — `fscanf` receives array address `&Xcod` instead of element pointer — reads only one record correctly.
3. **`FileWriting.c` bug** — `update()` references `s.id` which doesn't exist in the struct (should be `s.slno`).
4. **Kinematic prediction simplification** — The prediction model assumes equal speed in both X and Y axes (`nx = x + Δt·s`, `ny = y + Δt·s`). A proper model should decompose velocity into independent X/Y components.
5. **Hardcoded PDOP/variance** — `pdop = 3.303` and `var = 1.7` are fixed constants from a specific GPS receiver. These should be configurable parameters for different hardware.
6. **No real-time streaming** — The pipeline processes discrete inputs manually. A production version would integrate with a live GPS serial stream (NMEA protocol).
7. **ANFIS not in repo** — The README and report describe ANFIS as the second stage, but the committed code only implements Kalman filtering and kinematic prediction. The MATLAB ANFIS implementation was part of the internship but not pushed to the repository.

---

## Development Notes

### Iterative Development History
The repository preserves the full development progression. Each module has a `.txt` draft and a final `.c` implementation:

| Draft | Final | Key Fix |
|-------|-------|---------|
| `Compare.txt` | `Comparsionerror.c` | Fixed `elseif` → `else if`, `=` → `==` |
| `estimation code.txt` | `Estimation.c` | Used arrays instead of loose variables |
| `prediction code.txt` | `PredictionAndAbsError.c` | No change — drafts are identical |
| `fileextraction.txt` | `FileExtraction.c` | Minor cleanup |
| `filewriting.txt` | `FileWriting.c` | Minor cleanup |

### Hardware Context
This project was built using real GPS hardware at DRDO. The constants `PDOP = 3.303` and `σ = 1.7 m` are not theoretical — they were pulled from the actual GPS receiver spec sheet used during the internship, which is why the error reduction results are reproducible.

### Multi-language Strategy
Three separate implementations of the Kalman Filter exist (C, MATLAB, Python) because the internship explored which environment was best suited for integration with DRDO's existing tooling. The MATLAB version is the most complete (6-state, dual-source fusion). The C version is the most deployable (no runtime dependency). The Python version is the most readable for experimentation.

---

## Internship Report

The full methodology, hardware setup, experimental results, graphs, and conclusions are documented in:

📄 **`Ksheeraj Prakash Internship Report.pdf`**

This report was submitted to DRDO — LRDE at the completion of the internship and covers the complete theoretical background, implementation details, and quantitative evaluation that this README summarizes.

---

## Academic & Professional Context

This project was completed as part of an **undergraduate internship at DRDO's Electronics and Radar Development Establishment** — one of India's premier defence R&D organizations. The focus was on practical, deployable techniques for improving GPS accuracy in defence and civilian navigation contexts without any hardware modification.

The work demonstrated that a purely software-based dual-stage pipeline (Kalman + ANFIS) can reduce typical GPS error from the 6–10 meter range to **sub-meter accuracy**, making it viable for applications in:
- Autonomous vehicle navigation
- Precision agriculture
- Drone guidance systems
- Military asset tracking

