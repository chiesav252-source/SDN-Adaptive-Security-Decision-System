# System Architecture & Design Specification

**Title:** An Intelligent Decision Support System for Adaptive Security in Software-Defined Networks Using Real-Time Network Analytics and Reinforcement Learning

---

## 1. Architectural Overview

Traditional static firewall rules and threshold-based Intrusion Detection Systems (IDS) struggle against dynamic, multi-vector cyberattacks in Software-Defined Networks (SDNs), often suffering from high false-positive rates (dropping legitimate traffic) or slow reaction times during zero-day or volumetric surges.

This system integrates **real-time streaming network analytics** with **deep reinforcement learning (DQN & PPO)** inside a **Human-in-the-Loop Intelligent Decision Support System (DSS)** that sits in the SDN Management/Application Plane and interfaces with the SDN Control Plane.

```mermaid
flowchart TB
    subgraph DP["Data Plane (Simulated OpenFlow Switches & Hosts)"]
        H1["Legitimate Hosts & Servers"]
        H2["Botnet / Attacker Nodes"]
        SW["OpenFlow Switches (Core, Agg, Edge)\nFlow Tables + TCAM + Port Counters"]
        H1 <--> SW
        H2 <--> SW
    end

    subgraph CP["SDN Control Plane"]
        COL["Telemetry Collector\n(PortStats / FlowStats)"]
        OFE["OpenFlow Policy Enforcer\n(Rate-Limit, Quarantine, Block, Reroute)"]
        SW -->|"1s Telemetry Stream"| COL
        OFE -->|"FlowMod Rules"| SW
    end

    subgraph AN["Real-Time Network Analytics Engine"]
        FE["Sliding-Window Feature Extractor\n(Rate, SYN/ACK, Duration, Load)"]
        ENT["Shannon Entropy Calculator\n(Src IP Entropy, Dst Port Entropy)"]
        AD["EWMA & Z-Score Anomaly Detector\n(Anomaly Score & Threat Vector)"]
        COL --> FE --> ENT --> AD
    end

    subgraph RL["Adaptive RL Decision Engine"]
        STATE["12-D Normalized State Vector"]
        AGENT["DQN / PPO Agent\n(Policy & Value Networks)"]
        EXP["DSS Explainability Module\n(Q-Values / Action Probs & Feature Saliency)"]
        AD --> STATE --> AGENT --> EXP
    end

    subgraph DSS["Intelligent Decision Support Interface (Next.js)"]
        UI["SOC Operator Dashboard\n(Topology, Live Charts, Audit Log)"]
        HITL["Decision Mode Gate\n(Auto-RL vs Human-in-the-Loop Approval)"]
        EXP --> HITL
        HITL -->|"Approved / Auto Policy"| OFE
        HITL <-->|"Override / Inspect"| UI
        AD -->|"Live Metrics"| UI
    end
```

---

## 2. Core Planes & Responsibilities

### 2.1 Data Plane Simulator (`backend/app/sdn/`)
- **Topology (`topology.py`)**: Models a 3-tier SDN topology (2 Core switches, 4 Aggregation switches, 4 Edge switches, 8 legitimate hosts/servers, and external/attacker ingress points) with explicit link capacities (Mbps), base propagation delays (ms), and switch TCAM flow-table limits.
- **Traffic & Attack Generator (`traffic_generator.py`)**: Generates concurrent benign flows (Web/HTTP, Video/Bulk, Database/RPC, DNS) and 6 distinct attack profiles:
  1. `SYN_FLOOD`: High packet rate, tiny packet size, elevated SYN/ACK ratio, spoofed source IPs (high Src IP entropy).
  2. `UDP_AMPLIFICATION`: High byte rate, large payload, concentrated destination ports.
  3. `HTTP_FLOOD`: Application-layer surge mimicking legitimate ports with abnormal flow arrival rates.
  4. `PORT_SCAN`: Low-to-moderate byte rate, extreme destination port entropy, short-lived flows.
  5. `BOTNET_LATERAL`: East-west probing across internal subnets with moderate entropy shifts.
  6. `SLOWLORIS_STEALTH`: Low volumetric rate, long flow durations exhausting connection/TCAM tables.

### 2.2 Real-Time Network Analytics Engine (`backend/app/analytics/feature_extractor.py`)
Every simulation tick ($\Delta t = 1.0\text{ s}$), raw flow and switch telemetry is aggregated over a sliding window ($W = 5\text{ ticks}$):
- **Volumetric Features**: Packet rate, byte rate, average packet size, active flow count.
- **Protocol & Structural Features**: SYN/ACK ratio, average flow duration.
- **Information-Theoretic Features**:
  - **Source IP Shannon Entropy**: $H(\text{SrcIP}) = -\sum_i p_i \log_2 p_i$ (spikes under spoofed DDoS, drops under single-source floods).
  - **Destination Port Shannon Entropy**: $H(\text{DstPort}) = -\sum_j q_j \log_2 q_j$ (spikes during port scans, drops during single-service floods).
- **Resource Telemetry**: Switch TCAM table occupancy and aggregate link utilization.
- **Online Anomaly Scoring**: Exponentially Weighted Moving Average (EWMA) baseline tracking with Z-score deviation mapped via sigmoid to an anomaly score $A_t \in [0, 1]$.

### 2.3 Reinforcement Learning Decision Engine (`backend/app/rl/`)
- **Double DQN (`dqn_agent.py`)**: 3-layer MLP (`12 -> 128 -> 128 -> 6`) with target network synchronization, prioritized/uniform experience replay, and Huber loss. Exposes raw per-action $Q(s, a)$ values and advantage margins.
- **PPO Actor-Critic (`ppo_agent.py`)**: Shared or dual MLP (`12 -> 128 -> 128`) outputting categorical action probabilities $\pi_\theta(a|s)$ and state value $V_\phi(s)$, trained with clipped surrogate objective and Generalized Advantage Estimation (GAE).
- **DSS Explainability (`dss_explainer.py`)**: Computes input-gradient saliency $\left|\frac{\partial Q(s, a^*)}{\partial s_i}\right|$ (or $\left|\frac{\partial \log \pi(a^*|s)}{\partial s_i}\right|$) to tell SOC analysts *which telemetry features drove the recommendation*, alongside confidence scores, expected impact, and human override logging.

### 2.4 FastAPI Control Server & Next.js Dashboard (`backend/app/api/`, `frontend/`)
- **Backend REST + WebSocket**: Streams 1 Hz telemetry snapshots over `/ws/telemetry` and exposes control endpoints (`/api/simulation/*`, `/api/dss/*`, `/api/evaluation`).
- **Decision Modes**:
  - `AUTO_RL`: RL-selected mitigation is immediately translated into OpenFlow-equivalent flow rules.
  - `HUMAN_IN_THE_LOOP`: High-impact actions (`QUARANTINE`, `BLOCK`) pause as **Pending Recommendations** with a countdown/prompt for operator approval or override, while safe monitoring/light rate-limiting can proceed automatically.
  - `RULE_BASELINE` / `NO_MITIGATION`: Allows live side-by-side comparison inside the UI.

---

## 3. Dataflow Sequence (Control Loop)

```mermaid
sequenceDiagram
    participant DP as SDN Data Plane Sim
    participant AN as Analytics Engine
    participant RL as RL Agent (DQN/PPO)
    participant DSS as DSS Explainer & UI
    participant ENF as Policy Enforcer

    loop Every 1s Control Interval
        DP->>AN: Emit FlowStats & SwitchStats
        AN->>AN: Compute Shannon Entropy, EWMA Z-Score, Anomaly Score
        AN->>RL: 12-D Normalized State Vector s_t
        RL->>DSS: Action, Q-Values / Probs, Feature Saliency
        alt Mode == AUTO_RL
            DSS->>ENF: Dispatch Recommended Policy a_t
        else Mode == HUMAN_IN_THE_LOOP
            DSS-->>DSS: Queue Recommendation for Operator Approval/Override
            DSS->>ENF: Dispatch Operator-Approved Policy
        end
        ENF->>DP: Apply OpenFlow Rule (Rate-Limit / Quarantine / Block / Reroute)
        DP->>RL: Next State s_{t+1} & Multi-Objective Reward r_t
    end
```

---

## 4. API Reference Summary

| Endpoint | Method | Purpose |
| :--- | :--- | :--- |
| `/api/health` | `GET` | Health status, active agent, loaded checkpoints |
| `/api/state` | `GET` | Current simulation snapshot, topology, pending DSS recommendations |
| `/api/simulation/control` | `POST` | Start, pause, reset, or single-step the SDN simulation |
| `/api/simulation/attack` | `POST` | Inject or clear an attack vector (`SYN_FLOOD`, `PORT_SCAN`, etc.) |
| `/api/simulation/config` | `POST` | Switch active agent (`DQN`, `PPO`, `RULE_BASELINE`, `STATIC`) & mode (`AUTO_RL`, `HUMAN_IN_THE_LOOP`) |
| `/api/dss/decision` | `POST` | Approve or override a pending DSS recommendation |
| `/api/evaluation` | `GET` | Fetch benchmark comparison JSON across agents and attack scenarios |
| `/ws/telemetry` | `WS` | Real-time 1 Hz stream of telemetry, topology loads, alerts, and DSS explanations |
