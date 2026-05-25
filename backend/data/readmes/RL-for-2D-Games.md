---
project_name: RL-for-2D-Games
description: 'FOOTSIES: Reinforcement Learning for 2D Fighting Games'
language: Python
last_updated: 2026-05-23T17:02:31Z
repo_url: https://github.com/KsheerajP/RL-for-2D-Games
---

# FOOTSIES: Reinforcement Learning for 2D Fighting Games

A Deep Q-Network (DQN) agent trained to play **FOOTSIES**, a real, running 2D fighting game through raw screen capture and keyboard injection. Unlike standard RL projects that use OpenAI Gym with clean observation APIs, this agent has no game API, no reward function and no structured state. It reads the game purely through screenshots and infers game state by sampling pixel brightness at hardcoded coordinates.

The agent was built and trained over 1,000 episodes and evolved from a 9-action v1 to a refined 4-action v4 with frame stacking, CUDA support and a dual-reward structure prepared for self-play.

**Honest result:** Cumulative reward declined steadily over 1,000 training episodes. The agent showed emerging positional strategies but did not converge, limited by hardware (~3 actions/second on CPU), a sparse reward signal and insufficient training episodes.


## Table of Contents

1. [How It Actually Works](#how-it-actually-works)
2. [Pipeline](#pipeline)
3. [Game State and Reward](#game-state-and-reward)
4. [CNN Architecture](#cnn-architecture)
5. [Version Evolution: v1 → v4](#version-evolution-v1--v4)
6. [Training Setup](#training-setup)
7. [Results](#results)
8. [Planned Features (Not Implemented)](#planned-features-not-implemented)
9. [Project Structure](#project-structure)
10. [Requirements and Installation](#requirements-and-installation)
11. [Usage](#usage)
12. [Individual Contributions](#individual-contributions)


## How It Actually Works

This is not a simulation. The agent plays `FOOTSIES.exe` running on a Windows machine in real time.

The agent uses `win32gui` to locate the FOOTSIES window in the OS and bring it to the foreground. It then captures the game screen using `PIL ImageGrab.grab()`, converts it to grayscale, resizes to 128×128 and normalizes pixel values from [0, 255] to [0.0, 1.0]. In v4, this is repeated 4 times at 1/60s intervals to build a frame stack that gives the CNN temporal context, later it can infer movement direction and attack animations from how pixel patterns shift across frames.

The CNN outputs a Q-value for each action. The agent selects an action via epsilon-greedy (random early in training, argmax of Q-values later), injects it as a real keypress into the game window using `pydirectinput` and captures the next frame to observe the result.


## Pipeline

```
  +--------------------------------------------------+
  |        FOOTSIES.exe  (real game, Windows)        |
  |                                                  |
  |   win32gui.FindWindow("FOOTSIES")                |
  |   win32gui.SetForegroundWindow()                 |
  +--------------------------------------------------+
                         |
                         v
  +--------------------------------------------------+
  |               Screen Capture                    |
  |                                                  |
  |   PIL ImageGrab.grab(bbox)                       |
  |   -> grayscale                                   |
  |   -> resize  600x338  ->  128x128                |
  |   -> normalize  [0, 255]  ->  [0.0, 1.0]         |
  |   -> torch tensor                                |
  +--------------------------------------------------+
                         |
                         |  (v4 only) repeat x4 at 1/60s
                         v
  +--------------------------------------------------+
  |                  Frame Stack                     |
  |                                                  |
  |   frame_1  frame_2  frame_3  frame_4             |
  |   128x128  128x128  128x128  128x128             |
  |              torch.stack()                       |
  |         output shape: (4, 128, 128)              |
  +--------------------------------------------------+
                         |
                         v
  +--------------------------------------------------+
  |                CNN  (DQN)                        |
  |                                                  |
  |   Input:  (4, 128, 128)                          |
  |   Conv2d(4->32,  k=8, s=4)  ->  ReLU            |
  |   Conv2d(32->64, k=4, s=2)  ->  ReLU            |
  |   Conv2d(64->64, k=3, s=1)  ->  ReLU            |
  |   Flatten  ->  9,216 features                    |
  |   Linear(9216 -> 512)       ->  ReLU            |
  |   Linear(512  -> 4)                             |
  |   Q-value per action                             |
  +--------------------------------------------------+
                         |
                         | epsilon-greedy
                         v
  +--------------------------------------------------+
  |              Action Execution                    |
  |                                                  |
  |   0: LEFT_PRESS       keyDown('a')               |
  |   1: RIGHT_PRESS      keyDown('d')               |
  |   2: ATTACK_HOLD      keyDown('j')               |
  |   3: ATTACK_FINISHER  keyUp('j')                 |
  +--------------------------------------------------+
                         |
          +--------------+--------------+
          |                             |
          v                             v
  +---------------------+   +----------------------+
  |   Reward (pixels)   |   |  Experience Replay   |
  |                     |   |                      |
  |  sample brightness  |   |  store (s,a,r,s')    |
  |  at fixed coords:   |   |  deque maxlen=10,000 |
  |                     |   |                      |
  |  shields (12,18)    |   |  sample batch=64     |
  |          (22,18)    |   |  Bellman target:     |
  |          (32,18)    |   |  y=r + gamma*max Q'  |
  |                     |   |                      |
  |  round   (37,104)   |   |  loss = MSE(y, Q)    |
  |  outcome (29,104)   |   |  optimizer: Adam     |
  |          (21,104)   |   |  update every step   |
  +---------------------+   +----------------------+
                         |
                         | loop back to Screen Capture
```


## Game State and Reward

There is no `env.observation()` call. The agent constructs everything from pixels.

**State:** 4 consecutive grayscale 128×128 screenshots stacked into a `(4, 128, 128)` tensor. The 4-frame stack gives the CNN temporal information, where it can infer direction of movement and attack animations from how pixel patterns shift across frames. Without stacking, a single frame gives no motion context.

**Reward:** sampled from fixed pixel coordinates after each action:

| Event | Reward |
|---|---|
| Round win | +1,000 |
| Round loss | −1,000 |
| Shield gained (opponent hit) | +100 |
| Shield lost (player hit) | −100 |
| Time penalty | −1 per second |

The shield and win coordinates were manually calibrated against the game UI. If the game window moves or the resolution changes, the entire reward system breaks.

## CNN Architecture

This is the **DeepMind DQN architecture** from the original Atari paper, adapted for 128×128 input. It was chosen because the input is a raw game screenshot, the same domain the architecture was designed for.

```
  v1 input: (1, 128, 128)        v4 input: (4, 128, 128)
  single grayscale frame          4 stacked frames
          |                               |
          +------------+   +--------------+
                       |   |
                       v   v
          +---------------------------+
          |    Convolutional Layers   |
          |                           |
          |  Conv2d(in, 32, k=8, s=4) |
          |  -> ReLU                  |
          |  -> output: (32, 31, 31)  |
          |                           |
          |  Conv2d(32, 64, k=4, s=2) |
          |  -> ReLU                  |
          |  -> output: (64, 14, 14)  |
          |                           |
          |  Conv2d(64, 64, k=3, s=1) |
          |  -> ReLU                  |
          |  -> output: (64, 12, 12)  |
          +---------------------------+
                       |
                    Flatten
                       |
                 9,216 features
                       |
          +---------------------------+
          |    Fully Connected        |
          |                           |
          |  Linear(9216 -> 512)      |
          |  -> ReLU                  |
          |                           |
          |  Linear(512 -> actions)   |
          |  v1: 9 outputs            |
          |  v4: 4 outputs            |
          +---------------------------+
                       |
                 Q-value per action
```


## Version Evolution: v1 → v4

| Component | v1 (Footsies.py) | v4 (footsiesv4.py) |
|---|---|---|
| Action space | 9 — press/release/tap for left, right, attack | 4 — LEFT_PRESS, RIGHT_PRESS, ATTACK_HOLD, ATTACK_FINISHER |
| Frame input | Single frame `(1, 128, 128)` | 4 stacked frames `(4, 128, 128)` |
| Temporal info | None — single snapshot | Yes — motion inferred from frame deltas |
| Replay buffer | `list` + `pop(0)` — O(n) | `deque(maxlen=10,000)` — O(1) |
| Buffer capacity | 5,000 | 10,000 |
| Batch size | 32 | 64 |
| Epsilon decay | 0.995 (fast) | 0.9995 (slow — more exploration) |
| Target update | Every 10 episodes | Every 5 episodes |
| CUDA | No | Yes — `torch.device("cuda" if available else "cpu")` |
| Dual reward | No | Yes — P1 and P2 tracked separately (self-play prep) |
| Demo mode | No | Yes — loads weights, runs inference loop |
| Live plots | No | Yes — live matplotlib during training |
| Round duration | 2 minutes | 1 minute |
| Save schedule | Every 50 episodes | Episode 100, then every 500 |

### Why 9 actions became 4

v1 exposed each keystroke as a separate action: press left, release left, tap left, press right, release right, tap right, press attack, release attack, tap attack. This creates a huge sparse action space where most actions (releases, taps) rarely lead directly to reward. The agent spent too many steps in meaningless key-release states.

v4 collapses this to **four semantically meaningful moves**: move left, move right, hold attack (charged), and finisher attack. The agent now reasons about strategy rather than keystroke sequencing.


## Training Setup

| Hyperparameter | Value |
|---|---|
| Learning rate | 0.001 |
| Discount factor (γ) | 0.99 |
| Epsilon start | 1.0 |
| Epsilon decay | 0.9995 |
| Epsilon minimum | 0.01 |
| Memory capacity | 10,000 |
| Batch size | 64 |
| Target network update | Every 5 episodes |
| Total episodes trained | 1,000 |
| Loss function | MSE (target Q vs predicted Q) |
| Optimizer | Adam |
| Hardware | Windows CPU (~3 actions/second) |
| Frame resolution | 600×338 → cropped → 128×128 |


## Results

### Cumulative Reward Over 1,000 Episodes

The agent's cumulative reward **declined steadily from 0 to approximately −500,000** over 1,000 training episodes. The reward did not converge.

What was observed during training:
- The agent developed positional tendencies, spacing itself from the opponent
- Some timing patterns emerged around charged attacks
- Defensive holding behavior appeared in later episodes
- Despite these behavioral shifts, cumulative loss kept increasing

**The agent did not learn a winning strategy within 1,000 episodes.**

### Why It Struggled

| Limitation | Impact |
|---|---|
| ~3 actions/second on CPU | Agent reacts slowly; game runs at 60 FPS — most frames are missed |
| Sparse reward | Win/loss only at round end; shield changes are infrequent |
| 1,000 episodes | Atari DQN typically requires millions of frames to converge |
| Fixed pixel coordinates for reward | Brittle, any UI shift breaks reward entirely |
| No hitbox detection | Agent cannot distinguish near-miss from hit |

### Saved Model Weights

Pre-trained weights from the 1,000-episode training run are included in the repo:

```
F_model_weights/
    model_weights_episode_100.pt
    model_weights_episode_500.pt
    model_weights_episode_1000.pt
```

Load with `demo()` in `footsiesv4.py` to watch the agent play without training.


## Planned Features (Not Implemented)

The codebase has commented-out infrastructure for features that were designed but not completed:

- **Template matching** — The `data/` folder contains PNG templates for hit and guard break events. The plan was to use `cv2.matchTemplate()` for richer reward signals beyond pixel coordinate sampling. Code exists but is commented out.
- **9-action v4** — The full action space (hold moves, dashes, side attacks) was designed but collapsed to 4 for stability.
- **Self-play** — `reward_p2` is computed every step and `agent_2` infrastructure exists, but the second agent is commented out. The dual-reward design was intentional preparation for self-play training.


## Project Structure

```
RL-for-2D-Games/
    |
    +-- Footsies.py                         v1: 9-action DQN, single frame, list replay buffer
    +-- footsiesv4.py                       v4: 4-action DQN, frame stacking, CUDA, deque buffer
    |
    +-- F_model_weights/
    |       +-- model_weights_episode_100.pt
    |       +-- model_weights_episode_500.pt
    |       +-- model_weights_episode_1000.pt
    |
    +-- data/                               template PNGs for planned template matching reward
    |       +-- P1_hit.png
    |       +-- p2_hit.png
    |       +-- p1_guard_break_A/AA/AAA.png
    |       +-- p2_guard_break_A/AA/AAA.png
    |
    +-- F_SS/                               screenshot samples captured during training
    |       +-- P1_hit.png
    |
    +-- FAI_PROJECT_PROPOSAL.pdf
    +-- FOOTSIES__REINFORCEMENT_LEARNING_FOR_2D_FIGHTING_GAMES_REPORT.pdf
    +-- README.md
```


## Requirements and Installation

**Windows only.** The project depends on `win32gui`, `pydirectinput`, and `pygetwindow`, none of which work on macOS or Linux.

```bash
git clone https://github.com/KsheerajP/RL-for-2D-Games.git
cd RL-for-2D-Games
pip install torch numpy matplotlib Pillow pywin32 pydirectinput pygetwindow
```

FOOTSIES must be installed, running and visible on screen before launching the agent.

---

## Usage

**Train from scratch (v4):**
```bash
python footsiesv4.py
```

**Run demo with saved weights:**

Call `demo()` inside `footsiesv4.py` — it loads `model_weights_episode_1000.pt` and runs the agent in inference mode without training.

**Load a specific checkpoint:**

Use `model.load_state_dict(torch.load("F_model_weights/model_weights_episode_500.pt"))` to resume from any saved episode.

Ensure FOOTSIES is running and the game window is visible before starting. The agent finds and focuses the window automatically via `win32gui`.

### This Project is an Academic Project completed during my Master's Degree (CS5100 — Foundations of AI, Northeastern University).
