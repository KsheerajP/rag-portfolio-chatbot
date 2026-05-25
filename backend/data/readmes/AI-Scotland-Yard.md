---
project_name: AI-Scotland-Yard
description: 'AI driven Scotland Yard Game Simulation'
language: Python
last_updated: 2026-05-23T17:56:22Z
repo_url: https://github.com/KsheerajP/AI-Scotland-Yard
---

# AI-Driven Scotland Yard Game Simulation

A full-stack AI simulation platform for the Scotland Yard board game, built with a layered architecture combining a high-performance C-based graph engine, reinforcement learning agents and a real-time multiplayer web interface.

- **AI Agents**: Asymmetric dual-agent design — Q-Learning for Mr. X, Monte Carlo Tree Search (MCTS) for Detectives
- **Graph Engine**: Written in C with Python bindings via pybind11 — BFS and Dijkstra across 199 London stations
- **Backend**: FastAPI with WebSocket support, Redis-backed session persistence
- **Frontend**: Pixi.js interactive game board with real-time state sync
- **Benchmarked**: 406 simulated games — 77.34% detective win rate


## Table of Contents

1. [Architecture](#architecture)
2. [AI Agents](#ai-agents)
   - [Mr. X — Q-Learning](#mr-x--q-learning-agent)
   - [Detectives — MCTS](#detectives--monte-carlo-tree-search-mcts)
3. [Graph Engine](#graph-engine)
4. [Game Rules](#game-rules)
5. [API Routes](#api-routes)
6. [WebSocket](#websocket)
7. [Event System](#event-system)
8. [Service Layer](#service-layer)
9. [Domain Models](#domain-models)
10. [Results](#results)
11. [Tech Stack](#tech-stack)
12. [Project Structure](#project-structure)
13. [Installation](#installation)
14. [Copyrights](#copyrights)

## Architecture

The backend follows a layered architecture with strict separation between API, services, domain and infrastructure:

```
  +--------------------------------------------------+
  |                  Frontend                        |
  |   Pixi.js game board  —  REST + WebSocket        |
  +--------------------------------------------------+
                         |
                         v
  +--------------------------------------------------+
  |              FastAPI (src/main.py)               |
  |         CORS middleware, router mounting         |
  |           serves /ui static frontend             |
  +--------------------------------------------------+
                         |
          +--------------+--------------+
          |              |              |
          v              v              v
  +-----------+   +-----------+   +------------+
  |  api/     |   |  api/     |   |    api/    |
  |  game.py  |   |  moves.py |   |websocket.py|
  +-----------+   +-----------+   +------------+
          |              |              |
          +--------------+--------------+
                         |
                         v
  +--------------------------------------------------+
  |              Services Layer                      |
  |   GameService  MoveService  AIService            |
  +--------------------------------------------------+
                         |
          +--------------+--------------+
          |              |              |
          v              v              v
  +-----------+   +-----------+   +-----------+
  |  core/    |   |  domain/  |   | infrastr. |
  |  ai/game/ |   |  models   |   |  Redis    |
  |  graph/   |   |  events   |   |  EventBus |
  +-----------+   +-----------+   +-----------+
                         |
                         v
  +--------------------------------------------------+
  |           C Graph Engine (pybind11)              |
  |   BFS + Dijkstra over 199 station graph          |
  +--------------------------------------------------+
```


## AI Agents

### Mr. X — Q-Learning Agent

Mr. X is controlled by a pre-trained tabular Q-learning agent designed for long-horizon evasion in a partially observable environment. The Q-table is stored in `q_tables/mr_x_q_table.npy` (100K+ state-action mappings) and loaded at startup.

**State Representation (9 features + history):**

| Feature | Description |
|---|---|
| `current_station` | Mr. X's current location (1–199) |
| `taxi_tickets` | Remaining taxi tickets |
| `bus_tickets` | Remaining bus tickets |
| `underground_tickets` | Remaining underground tickets |
| `secret_tickets` | Remaining secret tickets |
| `double_tickets` | Remaining double move tickets |
| `min_distance_to_detective` | BFS distance to nearest detective |
| `detectives_within_2_steps` | Count of detectives within 2 hops |
| `is_visible_turn` | Whether Mr. X must reveal location this round |
| `visible_location_history` | Last 5 revealed locations (padded with 0s) |

**Reward Shaping (7 components):**

| Event | Reward |
|---|---|
| Game win (evade all rounds) | +1,000 |
| Game loss (captured) | −1,000 |
| Survival bonus (per turn) | +10 |
| Distance increase from detectives | +5 × Δdist |
| Secret ticket used | +15 |
| Double move used | +25 |
| Surfaced near detective (≤1 step) | −50 |
| Revisit of last visible location | −50 |


### Detectives — Monte Carlo Tree Search (MCTS)

Each detective uses MCTS-based planning, running forward simulations to select the move with the highest average payoff across rollouts.

**Configuration:**
- Simulations per move: 100 rollouts
- Simulation depth: 4 turns
- Move selection: Best average score across all rollouts

**State Representation (12 features):**

| Feature | Description |
|---|---|
| `current_location` | Detective's current station |
| `taxi / bus / underground tickets` | Remaining tickets |
| `mr_x_visible_location` | Last known revealed location of Mr. X |
| `distance_to_mr_x` | BFS distance to Mr. X's actual location |
| `last_known_mr_x_location` | Most recent visible sighting |
| `turns_since_mr_x_visible` | Turns elapsed since last reveal |
| `other_detective_locations` | Sorted positions of teammates (padded to 4) |

**Scoring Function:**

| Event | Score |
|---|---|
| Capture Mr. X | +1,000 |
| Mr. X escapes | −1,000 |
| Proximity to Mr. X | −10 × distance |
| Round pressure | −5 × (24 − current_round) |
| Detective clustering penalty | −50 |
| Mr. X unreachable | −100 |

## Graph Engine

The pathfinding backend is written in C and compiled as a Python extension module via pybind11 (`graph_engine.pyd`).

- **Graph**: Adjacency list over 199 London stations, loaded from `graph_engine/data/connections.txt`
- **Algorithms**: BFS for reachability and distance computation, Dijkstra for weighted shortest path
- **Transport Layers**: Taxi, Bus, Underground, Ferry — 4 separate edge sets
- **Performance**: Sub-millisecond proximity queries powering real-time AI state computation
- **AI Integration**: `bfs_distance()` is called directly inside both Mr. X and Detective feature extractors on every turn

The C source files are organized as:
- `graph.c` — station nodes and adjacency list structure
- `bfs.c` — reachability expansion and hop distance
- `dijkstra.c` — weighted shortest path
- `graph_utils.c` — loads `connections.txt` and manages memory
- `player.c` — ticket-aware move listing per player
- `graph_bindings.cpp` — pybind11 bindings exposing the C functions to Python


## Game Rules

### Roles

- **Mr. X**: A fugitive hiding in London, trying to evade capture across 22–24 rounds
- **Detectives** (2–5): Work cooperatively to land on Mr. X's exact station

### Starting Tickets

| Role | Taxi | Bus | Underground | Secret | Double |
|---|---|---|---|---|---|
| Mr. X | 10 | 8 | 4 | 5 | 2 |
| Each Detective | 10 | 8 | 4 | 0 | 0 |

### Movement

| Ticket | Transport | Available To |
|---|---|---|
| T | Taxi | All |
| B | Bus | All |
| U | Underground | All |
| F | Ferry | Mr. X only |
| S | Secret (hides transport type) | Mr. X only |
| D | Double Move (move twice in one turn) | Mr. X only |

### Visibility

Mr. X's location is **hidden** except on reveal turns: **3, 8, 13, 18**. Turn 24 is also a reveal turn only if Mr. X has used both double move tickets. All detective positions are always visible to everyone.

### Victory Conditions

| Winner | Condition |
|---|---|
| Detectives | Any detective lands on Mr. X's station |
| Mr. X | Survives all rounds without capture, OR all detectives are stranded with no valid moves |

**Round limit** depends on double-ticket usage:
- 0 doubles used → ends at round 22
- 1 double used → ends at round 23
- 2 doubles used → ends at round 24


## API Routes

### Game Management (`/games`)

| Route | Method | Purpose |
|---|---|---|
| `/games/` | POST | Create a new game, returns `game_id` |
| `/games/` | GET | List all active game IDs |
| `/games/{game_id}` | GET | Get full game state |
| `/games/{game_id}` | DELETE | Delete a game |
| `/games/{game_id}/join` | POST | Join a game with a `player_id` |
| `/games/{game_id}/start` | POST | Start a game — assigns Mr. X and random start positions |

### Moves (`/moves`)

| Route | Method | Purpose |
|---|---|---|
| `/moves/{game_id}/move` | POST | Execute a regular move `{player_id, ticket, destination}` |
| `/moves/{game_id}/double-move` | POST | Execute Mr. X's double move `{ticket1, dest1, ticket2, dest2}` |
| `/moves/{game_id}/{player_id}/valid-moves` | GET | Get all valid `(ticket, destination)` pairs for a player |

### AI (`/ai`)

| Route | Method | Purpose |
|---|---|---|
| `/ai/{game_id}/{player_id}/move` | POST | Trigger AI to compute and execute a move for the given player |

### WebSocket

| Endpoint | Protocol |
|---|---|
| `/ws/{game_id}/{player_id}` | WebSocket |


## WebSocket

Each player connects to `/ws/{game_id}/{player_id}` at game start. The `ConnectionManager` maintains a registry of active WebSocket connections grouped by `game_id`. When domain events fire, the event bus triggers handlers that call `connection_manager.broadcast_to_game(game_id, message)` pushing text updates to every connected player in that game.

The WebSocket connection is kept alive by the server receiving messages in a loop. On `WebSocketDisconnect`, the player is removed from the connection registry.


## Event System

An in-process event bus (`infrastructure/events/event_bus.py`) decouples game logic from WebSocket broadcasting. Domain events are published after state mutations; registered async handlers broadcast messages to all players in the game.

| Event | Broadcast Message |
|---|---|
| `GameStarted` | `"Game started! Mr. X is {mr_x_id}"` |
| `PlayerJoined` | `"{player_id} joined the game"` |
| `MoveMade` (visible) | `"{player_id} moved to {location} using {ticket}"` |
| `MoveMade` (hidden) | `"{player_id} (Mr. X) made a hidden move using {ticket}"` |
| `MrXRevealed` | `"Mr. X revealed at station {location}!"` |
| `MrXCaptured` | `"Mr. X captured by {detective_id} at station {location}!"` |
| `AllDetectivesStranded` | `"All detectives are stranded! Mr. X escapes!"` |
| `GameEnded` | `"Game Over! {winner} wins! Reason: {reason}"` |


## Service Layer

Three services orchestrate all game logic between the API and domain/infrastructure layers:

- **GameService** — Creates, joins, starts and retrieves games. Assigns the first player as Mr. X, distributes starting positions randomly from 18 possible stations and manages player timeouts (115 seconds before AI takeover). Uses optimistic locking via a `version` field on `GameState` to prevent race conditions under concurrent requests.

- **MoveService** — Validates and executes regular and double moves. Checks ticket availability, destination reachability via the graph engine, turn order, and game status. After each move, evaluates win conditions via `GameRules` and publishes domain events.

- **AIService** — Selects and executes AI moves on behalf of a player. Dispatches to `MrXStrategy` (Q-Learning) or `DetectiveStrategy` (MCTS) based on player role, then delegates to `MoveService` for the actual state mutation.


## Domain Models

All models are Pydantic `BaseModel` instances, framework-agnostic business objects.

| Model | Key Fields |
|---|---|
| `Player` | `id`, `role` (mr_x / detective), `location` (1–199), `tickets` dict, `disconnected` flag |
| `Move` | `player_id`, `ticket_type`, `from_location`, `to_location`, `round_number`, `is_visible`, `timestamp` |
| `DoubleMove` | `player_id`, two `(ticket, destination)` pairs, `round_number` |
| `GameState` | `game_id`, `status`, `players`, `current_round`, `move_history`, `winner`, `mr_x_visible_history`, `version` |
| `GameConfig` | Starting tickets, max rounds (22), visible rounds [3,8,13,18], 18 possible start positions, 115s timeout |

**`GameState.compute_max_rounds()`** returns 22 + min(double_moves_used, 2), extending the game when Mr. X burns double moves.

**`GameState.is_visible_round()`** returns True for rounds 3, 8, 13, 18, and round 24 only if both double moves were used.


## Results

Benchmarked across 406 simulated games with AI-controlled players on both sides.

### Win Rates

| Outcome | Count | Percentage |
|---|---|---|
| Detectives Win | 341 | 77.34% |
| Mr. X Wins | 83 | 20.44% |
| Incomplete | 9 | 2.22% |

### Ticket Usage (15,637 total moves)

| Ticket | Uses | % |
|---|---|---|
| Taxi | 11,232 | 71.8% |
| Bus | 3,641 | 23.3% |
| Underground | 763 | 4.9% |
| Secret | 31 | 0.2% |

### Game Metrics

- Average rounds per game: 8.33
- AI takeovers (player timeout): 80+ across 406 games


## Tech Stack

| Layer | Technology |
|---|---|
| AI / RL | Q-Learning, MCTS, NumPy |
| Backend | FastAPI, Uvicorn, WebSocket, Pydantic |
| Persistence | Redis (primary), file-based fallback |
| Graph Engine | C, pybind11, CMake |
| Frontend | Pixi.js, HTML/CSS/JS |
| Deployment | Docker, Docker Compose |


## Project Structure

```
AI-Scotland-Yard/
│
├── src/
│   ├── main.py                              FastAPI app, CORS, router mounting, lifespan
│   ├── config.py                            Settings (Redis URL, timeouts, log level)
│   ├── dependencies.py                      FastAPI dependency injectors
│   │
│   ├── api/
│   │   ├── game.py                          Game management endpoints (create/join/start/get)
│   │   ├── moves.py                         Move execution endpoints (move/double-move/valid-moves)
│   │   ├── ai.py                            AI move trigger endpoint
│   │   └── websocket.py                     WebSocket endpoint /ws/{game_id}/{player_id}
│   │
│   ├── core/
│   │   ├── ai/
│   │   │   ├── mrx_strategy.py              Q-Learning agent — loads Q-table, computes state features
│   │   │   ├── detective_strategy.py        MCTS agent — 100 rollouts, 4-turn depth
│   │   │   ├── base.py                      BaseStrategy interface
│   │   │   └── utils.py                     Shared AI utilities
│   │   ├── game/
│   │   │   ├── engine.py                    Core game engine
│   │   │   ├── rules.py                     Move validation, win condition checks
│   │   │   └── turn_manager.py              Turn ordering and round progression
│   │   └── graph/
│   │       └── pathfinding.py               Python wrapper over C graph engine
│   │
│   ├── domain/
│   │   ├── models.py                        Player, GameState, Move, GameConfig (Pydantic)
│   │   ├── events.py                        MoveMade, GameEnded, GameStarted, MrXCaptured, etc.
│   │   └── exceptions.py                    Domain exceptions (NotPlayerTurn, InvalidDestination, etc.)
│   │
│   ├── infrastructure/
│   │   ├── events/event_bus.py              Async in-process event bus (subscribe/publish)
│   │   ├── repositories/
│   │   │   ├── game_repository.py           Abstract repository interface
│   │   │   ├── redis_repository.py          Redis-backed game state persistence
│   │   │   └── file_repository.py           File-based fallback persistence
│   │   └── websocket/connection_manager.py  WebSocket registry — connect/disconnect/broadcast
│   │
│   └── services/
│       ├── game_service.py                  Create/join/start games, timeout management
│       ├── move_service.py                  Validate and execute moves, check win conditions
│       └── ai_service.py                   Dispatch to Q-Learning or MCTS by player role
│
├── graph_engine/
│   ├── src/
│   │   ├── graph.c                          Station nodes and adjacency list
│   │   ├── bfs.c                            Reachability expansion and hop distance
│   │   ├── dijkstra.c                       Weighted shortest path
│   │   ├── graph_utils.c                    Load connections.txt, memory management
│   │   ├── player.c                         Ticket-aware move listing
│   │   └── graph_bindings.cpp               pybind11 module definition
│   ├── include/                             Header files
│   ├── data/connections.txt                 199-station London transport graph
│   └── CMakeLists.txt
│
├── graph_engine.pyd                         Pre-compiled Windows Python extension
├── frontend/
│   ├── game.html                            Main game board page
│   ├── game.js                              Pixi.js board rendering and game logic
│   ├── game.css                             Game styles
│   ├── index.html                           Landing / lobby page
│   └── style.css
│
├── q_tables/
│   └── mr_x_q_table.npy                     Pre-trained Q-table (7.7 MB, 100K+ entries)
│
├── run.py                                   Entry point
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env.example
└── USEME.md                                 Detailed setup guide
```


## Installation

### Requirements

- Python 3.10+
- CMake (for building C graph engine)
- GCC / MSVC (C/C++ compiler)
- Redis

### Local Setup

```bash
git clone https://github.com/KsheerajP/AI-Scotland-Yard.git
cd AI-Scotland-Yard
python -m venv venv
source venv/bin/activate        # macOS/Linux
venv\Scripts\activate           # Windows
pip install -r requirements.txt
```

Build the graph engine:

```bash
cd graph_engine
mkdir build && cd build
cmake ..
cmake --build . --config Release
cd ../..
```

On Debian/Ubuntu: `sudo apt-get install pybind11-dev`

Start the backend:

```bash
uvicorn src.main:app --reload
```

Backend at `localhost:8000` — API docs at `localhost:8000/docs`, game UI at `localhost:8000/ui`.

### Docker (Recommended)

```bash
docker-compose up --build
```

Starts backend (port 8000), Redis (port 6380), and serves the frontend at `localhost:8000/ui`.

### Environment Variables

Copy `.env.example` to `.env`:

```
REDIS_URL=redis://localhost:6379/0
Q_TABLE_DIR=q_tables/
PLAYER_TIMEOUT_SECONDS=115
AI_TAKEOVER_CHECK_INTERVAL=120
```

## Copyrights

This project is a fan-made digital adaptation inspired by the Scotland Yard board game published by Milton Bradley (1985 edition).

- All original concepts, characters, and gameplay mechanics are the intellectual property of Milton Bradley.
- This implementation is created solely for educational and non-commercial purposes.
- No assets (images, branding, or audio) from the original game are used or redistributed.

If requested by the rights holder, this project will be promptly taken down or modified.
