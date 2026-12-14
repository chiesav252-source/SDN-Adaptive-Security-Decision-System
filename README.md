# An Intelligent Decision Support System for Adaptive Security in Software-Defined Networks Using Real-Time Network Analytics and Reinforcement Learning

A full-stack capstone implementation combining a **3-tier OpenFlow SDN simulator**, a **real-time streaming network analytics engine** (Shannon entropy, EWMA Z-score anomaly detection), **PyTorch Deep Reinforcement Learning agents** (Double DQN & PPO), an **explainable Human-in-the-Loop Decision Support System (DSS)**, a **FastAPI + WebSocket backend**, and an interactive **Next.js SOC Dashboard**.

---

## Project Structure

```text
capstone/
├── docs/
│   ├── ARCHITECTURE.md          # System architecture, Mermaid diagrams, API reference
│   ├── RL_FORMULATION.md        # Formal MDP (12-D state, 6 actions, multi-objective reward)
│   └── figures/                 # Generated training & benchmark plots (PNG)
├── backend/
│   ├── requirements.txt         # Python dependencies
│   ├── app/
│   │   ├── config.py            # State/action specs, capacities, reward weights
│   │   ├── sdn/
│   │   │   ├── topology.py      # 3-tier Core/Agg/Edge SDN graph & TCAM/link telemetry
│   │   │   ├── traffic_generator.py # Benign, flash crowd, & 6 cyberattack profiles
│   │   │   └── simulator.py     # Stateful SDNEnvironment with OpenFlow mitigation dynamics
│   │   ├── analytics/
│   │   │   └── feature_extractor.py # Sliding-window entropy, EWMA Z-score, state vector
│   │   ├── rl/
│   │   │   ├── dqn_agent.py     # Double DQN + Replay Buffer + gradient saliency
│   │   │   ├── ppo_agent.py     # PPO-Clip Actor-Critic + GAE + gradient saliency
│   │   │   ├── baselines.py     # Threshold Rule IDS, Static, and Random baselines
│   │   │   └── dss_explainer.py # Explainable DSS layer, HITL approval, audit ledger
│   │   └── api/
│   │       ├── schemas.py       # Pydantic request/response schemas
│   │       └── main.py          # FastAPI REST + 1 Hz WebSocket telemetry server
│   ├── experiments/
│   │   └── train_and_evaluate.py # Trains DQN & PPO, benchmarks vs baselines, saves plots
│   └── tests/
│       └── test_sdn_and_rl.py   # Pytest unit & API integration tests
└── frontend/                    # Next.js 15 + React 19 + Tailwind CSS v4 SOC Dashboard
```

---

## Quickstart (Windows)

### 1. Install Backend Dependencies & Train RL Agents
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Run unit & API tests
pytest -v

# Train Double DQN & PPO, evaluate against baselines, and generate plots
python experiments/train_and_evaluate.py
```

### 2. Start the FastAPI Control & Telemetry Server
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
uvicorn app.api.main:app --host 127.0.0.1 --port 8000 --reload
```

### 3. Start the Next.js Decision Support Dashboard
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:3000` in your browser.

---

## Key Features
- **Real-Time Streaming Analytics**: Computes sliding-window packet/byte rates, TCP SYN/ACK asymmetry, Source IP & Destination Port Shannon entropy, switch TCAM flow occupancy, and online EWMA Z-score anomaly scores.
- **Multi-Vector Attack Simulation**: Supports `SYN_FLOOD`, `UDP_AMPLIFICATION`, `HTTP_FLOOD`, `PORT_SCAN`, `BOTNET_LATERAL`, `SLOWLORIS_STEALTH`, and legitimate **Benign Flash Crowds** to evaluate false-positive resilience.
- **Explainable DSS & Human-in-the-Loop**: Displays per-action Q-values / policy probabilities, input-gradient feature saliency ("Why this decision?"), synthesized OpenFlow rules, and interactive operator Approve / Override controls for high-risk actions (`QUARANTINE_SUSPECT`, `BLOCK_ATTACKER_SUBNET`).
