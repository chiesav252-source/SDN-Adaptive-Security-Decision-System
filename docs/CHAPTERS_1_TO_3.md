# Capstone Documentation: Chapters 1 to 3

**Title:** *An Intelligent Decision Support System for Adaptive Security in Software-Defined Networks Using Real-Time Network Analytics and Reinforcement Learning*

---

## CHAPTER 1: INTRODUCTION

### 1.1 Background of the Study
Modern enterprise, campus, data center, and industrial networks increasingly rely on **Software-Defined Networking (SDN)** to decouple the **control plane** (centralized network intelligence and policy logic) from the **data plane** (OpenFlow forwarding switches). By exposing programmable flow tables and centralized telemetry (`PortStats`, `FlowStats`) through a logically centralized controller, SDN enables fine-grained visibility and rapid traffic steering across heterogeneous topologies.

Despite these architectural advantages, the centralization and programmability of SDN also introduce critical security and operational challenges. Distributed Denial-of-Service (DDoS) floods (`SYN_FLOOD`, `UDP_AMPLIFICATION`, `HTTP_FLOOD`), reconnaissance (`PORT_SCAN`), internal east-west lateral movement (`BOTNET_LATERAL`), and low-rate flow-table exhaustion attacks (`SLOWLORIS_STEALTH`) can overwhelm OpenFlow switch Ternary Content-Addressable Memory (TCAM) tables, saturate core links, and degrade Quality of Service (QoS) for legitimate users.

Conventional Intrusion Detection Systems (IDS) and Access Control Lists (ACLs) rely heavily on **static signatures** and **rigid threshold rules**. While effective against simple, known volumetric surges, threshold-based mechanisms frequently misclassify legitimate traffic spikes (*benign flash crowds*) as attacks, causing high false-positive collateral damage, or respond too coarsely—either blocking entire subnets unnecessarily or failing to detect stealthy, low-rate TCAM exhaustion attacks. Furthermore, fully autonomous black-box mitigation systems often lack interpretability, making Security Operations Center (SOC) analysts reluctant to trust automated blocking decisions in production networks.

To address these gaps, this study designs and implements an **Intelligent Decision Support System (DSS) for Adaptive Security in Software-Defined Networks** that combines **real-time streaming network analytics** (information-theoretic Shannon entropy and adaptive Exponentially Weighted Moving Average [EWMA] Z-score anomaly detection) with **Deep Reinforcement Learning (Double DQN and Proximal Policy Optimization [PPO])**, wrapped in an **explainable Human-in-the-Loop (HITL) decision interface**.

### 1.2 Statement of the Problem
Traditional SDN security enforcement mechanisms face four interrelated limitations:
1. **Inability to Distinguish Benign Flash Crowds from Cyberattacks:** Static rate-based thresholds trigger aggressive drop policies during legitimate traffic surges, degrading benign packet delivery and increasing false-positive rates.
2. **Vulnerability to Multi-Vector and Stealth Attacks:** Different attack families exhibit distinct telemetry footprints (e.g., high TCP `SYN/ACK` asymmetry and source IP entropy in `SYN_FLOOD`, extreme destination port entropy in `PORT_SCAN`, and prolonged flow duration with high TCAM occupancy in `SLOWLORIS_STEALTH`). Single-metric rules fail to generalize across these diverse vectors.
3. **Coarse, Non-Adaptive Policy Enforcement:** Binary `ALLOW` / `DROP` rules ignore intermediate SDN capabilities such as progressive OpenFlow meter rate-limiting, deep-packet quarantine, or clean-path rerouting across redundant core switches.
4. **Lack of Transparency and Operator Oversight:** Black-box machine learning models do not explain *which* network features triggered a mitigation decision, hindering operator trust and compliance in SOC workflows.

Specifically, this study seeks to answer the following research questions:
- **RQ1:** How can real-time network analytics (sliding-window traffic rates, Shannon entropy, and EWMA baseline deviation) be structured into a compact state representation for adaptive SDN threat detection?
- **RQ2:** How effectively do Deep Reinforcement Learning policies (**Double DQN** and **PPO**) balance attack mitigation, benign traffic preservation, latency, and TCAM overhead compared to threshold-based IDS and static baselines?
- **RQ3:** How can input-gradient feature saliency and confidence scoring be integrated into a Human-in-the-Loop DSS dashboard to support transparent, operator-auditable OpenFlow policy enforcement?

### 1.3 Objectives of the Study

#### General Objective
To design, develop, and evaluate an **Intelligent Decision Support System for Adaptive Security in Software-Defined Networks** using real-time network analytics and reinforcement learning that mitigates multi-vector cyberattacks while preserving service availability for legitimate traffic across general network environments.

#### Specific Objectives
1. To model and simulate diverse, multi-domain SDN testbeds—covering general enterprise, campus, data center, wide-area, and edge topologies—capable of generating normal traffic, benign surges, and multi-vector cyberattacks.
2. To develop a real-time network analytics engine that extracts sliding-window flow statistics, information-theoretic entropy, switch resource utilization, and adaptive anomaly scores without inspecting packet payloads.
3. To formulate adaptive threat mitigation as a reinforcement learning problem over graduated SDN control policies and evaluate its effectiveness against conventional rule-based and static baselines.
4. To build an interactive, explainable Human-in-the-Loop Decision Support System that visualizes live network conditions, highlights the telemetry drivers behind each recommendation, and allows operators to approve or override critical security actions.

### 1.4 Scope and Delimitations
- **Scope:**
  - Models a centralized SDN control/analytics/DSS pipeline across 5 selectable network testbeds and 6 cyberattack vectors (`SYN_FLOOD`, `UDP_AMPLIFICATION`, `HTTP_FLOOD`, `PORT_SCAN`, `BOTNET_LATERAL`, `SLOWLORIS_STEALTH`) plus normal traffic and benign flash crowds.
  - Implements Double DQN and PPO in PyTorch, offline comparative benchmarking (`12` mixed-attack test episodes plus per-attack evaluations), real-time 1 Hz WebSocket telemetry streaming, and Human-in-the-Loop OpenFlow policy gating.
  - Includes standalone Mininet OpenFlow 1.3 topology definitions (`testbeds/mininet_general_testbeds.py`) compatible with Ryu and OpenDaylight controllers.
- **Delimitations:**
  - The interactive Windows prototype runs against a stochastic Python SDN data-plane simulator (`SDNEnvironment`) rather than live hardware OpenFlow switches; bridging to physical/Mininet switches requires connecting the REST/OpenFlow enforcer hooks to Ryu `ofctl_rest` or OpenDaylight RESTCONF.
  - Encrypted payload inspection (DPI) is not performed; detection relies purely on flow-level metadata, header flag asymmetries, resource counters, and information-theoretic entropy.

### 1.5 Significance of the Study
- **For Network & SOC Administrators:** Provides an actionable, explainable decision support interface that reduces alert fatigue, prevents accidental outages during legitimate flash crowds, and retains human approval authority over high-risk actions (`QUARANTINE_SUSPECT`, `BLOCK_ATTACKER_SUBNET`).
- **For SDN Security Researchers:** Demonstrates how multi-objective reward shaping and gradient-based policy attribution enable RL agents to outperform rigid threshold IDS systems across diverse topologies and stealthy attack vectors.
- **For Academic & Lab Environments:** Delivers a reproducible, modular benchmark suite (PyTorch checkpoints, evaluation scripts, plots, and Mininet topologies) suitable for experimentation across enterprise, campus, ISP, data center, and industrial IoT scenarios.

### 1.6 Definition of Terms
- **Software-Defined Networking (SDN):** A network architecture that separates the control plane from the forwarding data plane, enabling centralized programmatic control via protocols such as OpenFlow.
- **TCAM (Ternary Content-Addressable Memory):** High-speed memory in OpenFlow switches used to store flow-table match/action rules; vulnerable to flow-exhaustion attacks.
- **Shannon Entropy ($H$):** An information-theoretic measure of randomness across flow attributes (Source IP, Destination Port) used to distinguish distributed spoofed floods, single-source floods, and port scans.
- **EWMA (Exponentially Weighted Moving Average):** An adaptive statistical baseline tracker that weights recent normal observations more heavily to compute online Z-score deviations.
- **Double DQN (Deep Q-Network):** An off-policy value-based RL algorithm that decouples action selection from target evaluation to reduce Q-value overestimation.
- **PPO (Proximal Policy Optimization):** An on-policy actor-critic RL algorithm using a clipped surrogate objective and Generalized Advantage Estimation (GAE) for stable policy updates.
- **Human-in-the-Loop (HITL):** A governance mode in which high-risk automated recommendations pause for explicit human operator approval or override prior to enforcement.

---

## CHAPTER 2: REVIEW OF RELATED LITERATURE AND STUDIES

### 2.1 Security Challenges in Software-Defined Networks
While SDN simplifies traffic engineering through centralized flow management, the controller-switch interface introduces new attack surfaces. Kreutz et al. (2015) highlighted that flow-table saturation and control-channel flooding can paralyze centralized SDN controllers when switches forward large volumes of unmatched `Packet-In` messages. Similarly, Benton et al. (2013) demonstrated that OpenFlow TCAM limits make edge and core switches susceptible to low-rate connection-holding and table-overflow attacks, underscoring the need for adaptive flow policing rather than static perimeter rules.

### 2.2 Real-Time Network Analytics and Entropy-Based Anomaly Detection
Statistical and information-theoretic traffic analytics provide lightweight, payload-agnostic indicators of network anomalies. Lakhina et al. (2005) established that entropy shifts across IP addresses and port distributions effectively expose volumetric floods and scanning behavior. In SDN contexts, Mousavi and St-Hilaire (2015) used controller-computed Shannon entropy of destination IPs for early DDoS detection, while Giotis et al. (2014) combined OpenFlow telemetry sampling with entropy thresholds to detect anomalies without inspecting packet payloads. However, fixed entropy cutoffs still struggle when baseline traffic distributions shift dynamically across time or topologies—motivating the **gated EWMA Z-score normalization** adopted in this study.

### 2.3 Reinforcement Learning for Adaptive Network Defense
Reinforcement Learning enables autonomous agents to learn sequential mitigation policies directly from interaction with dynamic network states:
- **Value-Based RL (DQN / Double DQN):** Mnih et al. (2015) introduced Deep Q-Networks, and van Hasselt et al. (2016) proposed Double DQN to eliminate maximization bias in Q-learning targets. In SDN security, RL agents have been applied to select rate-limiting or rerouting policies under congestion and flooding without relying on brittle hand-crafted thresholds.
- **Policy-Gradient RL (PPO):** Schulman et al. (2017) introduced Proximal Policy Optimization (PPO), combining clipped policy updates with Generalized Advantage Estimation (GAE) to achieve stable learning under non-stationary workloads.

Unlike prior works that optimize purely for packet drop rate, the present system embeds **benign SLA delivery**, **false-positive penalty**, **latency**, **TCAM occupancy**, and **policy oscillation** directly into the reward function, enabling fine-grained selection among monitoring, soft/strict metering, clean-path rerouting, quarantine, and subnet blocking.

### 2.4 Explainable AI and Decision Support Systems in Cybersecurity
Opaque deep neural networks often face deployment resistance in SOC operations because analysts cannot verify why a critical IP prefix was blocked (Arrieta et al., 2020). Gradient-based attribution and feature saliency methods (Simonyan et al., 2014) quantify the sensitivity of a model's chosen output with respect to each input feature. Integrating saliency explanations with Human-in-the-Loop controls transforms a black-box RL agent into an **auditable Decision Support System** where analysts inspect driving telemetry features and OpenFlow rule syntax before approving high-impact enforcement.

### 2.5 Synthesis and Research Gap
Existing literature typically treats SDN anomaly detection, RL mitigation, and operator visualization in isolation—evaluating only a single topology (often a basic tree or campus graph) or relying on binary drop actions without explainability. This study bridges those gaps by unifying:
1. **Gated EWMA + Shannon entropy analytics** that resist baseline poisoning during active attacks;
2. **Comparative Double DQN and PPO policies** trained over a **6-action graduated OpenFlow space** across **6 attack vectors and benign flash crowds**;
3. **Topology-agnostic evaluation** across **5 SDN testbeds** (Enterprise, Data Center Spine-Leaf, ISP WAN, Industrial IoT Edge, and University Campus); and
4. **An interactive HITL DSS dashboard** providing real-time gradient saliency explanations and an audit ledger.

---

## CHAPTER 3: METHODOLOGY AND SYSTEM DESIGN

### 3.1 Research and Development Methodology
This study follows an **iterative prototyping and experimental evaluation methodology** structured into four phases:
1. **Requirements & MDP Modeling:** Definition of SDN telemetry features, OpenFlow mitigation actions, and multi-objective reward shaping.
2. **Simulator & Analytics Engineering:** Implementation of the 3-tier/multi-domain SDN topology engine, stochastic traffic/attack generator, and sliding-window EWMA/entropy feature extractor.
3. **RL Training & DSS Integration:** Training Double DQN and PPO agents in PyTorch, building baseline comparators, and implementing gradient-saliency explainability and HITL gating inside FastAPI.
4. **Visualization, Testing & Benchmarking:** Development of the Next.js real-time dashboard, automated `pytest` verification, and multi-seed quantitative evaluation across all attack vectors.

### 3.2 System Architecture
The system is organized into five cooperating layers:

```mermaid
flowchart LR
    DP["SDN Data Plane\n(5 Topology Testbeds\n& Traffic Generator)"] -->|"FlowStats & SwitchStats (1 Hz)"| AN["Real-Time Analytics Engine\n(Sliding Window, Entropy,\nEWMA Z-Score)"]
    AN -->|"12-D Normalized State"| RL["Adaptive RL Engine\n(Double DQN / PPO)"]
    RL -->|"Action, Q-Vals/Probs,\nGradient Saliency"| DSS["Explainable DSS & HITL\n(Next.js SOC Dashboard\n& Audit Ledger)"]
    DSS -->|"Approved / Enforced Policy"| OF["OpenFlow Policy Enforcer\n(Metering, Reroute,\nQuarantine, Drop)"]
    OF -->|"State Transition & Reward"| DP
```

1. **SDN Data Plane Simulator (`backend/app/sdn/`):**
   - `topology.py` models 5 selectable testbeds (`ENTERPRISE_3TIER`, `DATA_CENTER_SPINE_LEAF`, `ISP_BACKBONE_WAN`, `IOT_INDUSTRIAL_EDGE`, and `CAMPUS_NETWORK`), each featuring primary core/spine links, redundant clean failover links, ingress edges, and protected service endpoints with explicit link bandwidths (`Mbps`), propagation delays (`ms`), and switch TCAM capacities.
   - `traffic_generator.py` synthesizes benign background flows (TCP/UDP web, DNS, database, RPC), occasional **benign flash crowds** (`1.85x` legitimate surge), and 6 attack profiles (`SYN_FLOOD`, `UDP_AMPLIFICATION`, `HTTP_FLOOD`, `PORT_SCAN`, `BOTNET_LATERAL`, `SLOWLORIS_STEALTH`).
   - `simulator.py` executes each 1-second control tick, computing attack mitigation rate, benign survival rate, false-positive drop rate, end-to-end latency, switch TCAM occupancy, and multi-objective reward.
2. **Real-Time Network Analytics Engine (`backend/app/analytics/feature_extractor.py`):**
   - Aggregates flows across a `5`-tick sliding window, computing packet rate, byte throughput, `SYN/ACK` ratio, normalized Source IP Shannon entropy, Destination Port Shannon entropy, average packet size, active TCAM flow count, and average flow duration.
   - Evaluates a weighted composite Z-score across 6 key metrics against an EWMA baseline (`alpha = 0.08`) that updates **only when `anomaly_score < 0.38`**, preventing baseline drift during attacks.
3. **Adaptive RL Decision Engine (`backend/app/rl/`):**
   - **Double DQN (`dqn_agent.py`):** 3-layer MLP (`12 -> 128 -> 128 -> 6`, `ReLU`, `LayerNorm`), replay buffer (`30,000` capacity), Smooth L1 (Huber) loss, and Polyak soft target updates (`tau = 0.015` / `0.02` in training).
   - **PPO (`ppo_agent.py`):** Dual Actor-Critic MLPs (`12 -> 128 -> 128`, `Tanh`), categorical policy distribution, GAE (`gamma = 0.95`, `lambda = 0.95`), and clipped surrogate objective (`clip_eps = 0.2`, entropy coefficient `0.015`).
   - **Baselines (`baselines.py`):** Static Forwarding (`ALLOW_MONITOR`), Threshold Rule IDS (`RULE_BASELINE`), and Random Policy.
4. **Intelligent DSS & Control API (`dss_explainer.py`, `main.py`):**
   - Computes normalized input-gradient feature saliency to identify the top 4 telemetry drivers behind every recommendation.
   - Supports `AUTO_RL` (immediate enforcement) and `HUMAN_IN_THE_LOOP` (pauses `HIGH`/`CRITICAL` actions `QUARANTINE_SUSPECT` and `BLOCK_ATTACKER_SUBNET` for analyst approval or manual override).
   - Streams telemetry at `1 Hz` over WebSocket (`/ws/telemetry`) and exposes REST endpoints (`/api/simulation/*`, `/api/dss/decision`, `/api/evaluation`).
5. **SOC Dashboard (`frontend/`):**
   - Built with Next.js 15, React 19, TypeScript, and Tailwind CSS v4, providing live KPIs, 3 streaming SVG telemetry charts, an interactive multi-testbed topology graph, the DSS explainability/HITL panel, attack scenario injector, audit ledger, and offline RL benchmark visualizations.

### 3.3 Markov Decision Process (MDP) Formulation

#### State Space ($\mathcal{S} \subseteq [0, 1]^{12}$)
At each step $t$, the agent receives a 12-dimensional normalized state vector:
$$s_t = \big[\text{pps},\; \text{bps},\; \text{syn\_ack},\; H_{\text{src}},\; H_{\text{dst}},\; \overline{\text{pkt\_sz}},\; \text{flows},\; \overline{\text{dur}},\; \text{link\_util},\; \text{drop\_rate},\; A_t,\; a_{t-1}/5\big]$$

#### Action Space ($\mathcal{A} = \{0, 1, 2, 3, 4, 5\}$)
| ID | Action Key | OpenFlow Policy Effect | HITL Gate |
| :---: | :--- | :--- | :---: |
| `0` | `ALLOW_MONITOR` | Standard forwarding + passive telemetry | Auto |
| `1` | `RATE_LIMIT_LOW` | OpenFlow meter band capping suspect ingress at 60% | Auto |
| `2` | `RATE_LIMIT_HIGH` | Strict meter policing capping suspect ingress at 25% | Auto |
| `3` | `REROUTE_CLEAN_PATH` | Group-table steering of critical benign traffic to clean backup path | Auto |
| `4` | `QUARANTINE_SUSPECT` | Redirect high-anomaly 5-tuples to scrubbing/quarantine sink | **Approval** |
| `5` | `BLOCK_ATTACKER_SUBNET` | Hard OpenFlow `DROP` rules for top offending source prefixes | **Approval** |

#### Multi-Objective Reward Function ($\mathcal{R}$)
$$r_t = w_{\text{mit}} M_t + w_{\text{ben}} B_t - w_{\text{fp}} FP_t - w_{\text{lat}} L_t - w_{\text{tcam}} T_t - w_{\text{osc}} \mathbb{I}(a_t \neq a_{t-1}) + r_{\text{inact}} + r_{\text{clean}}$$
with weights $w_{\text{mit}} = 2.0$, $w_{\text{ben}} = 1.5$, $w_{\text{fp}} = 3.0$ (heavily penalizing false-positive drops of benign traffic), $w_{\text{lat}} = 0.6$, $w_{\text{tcam}} = 0.8$, $w_{\text{osc}} = 0.05$, inaction penalty $1.5 \times \text{intensity}$ when attacks go unmitigated at action `0`, and clean-state bonus $+0.45$ during normal operation.

### 3.4 Experimental Setup and Evaluation Metrics
- **Training Configuration:** Both Double DQN and PPO were trained for **220 episodes** of **120 steps** each (`26,400` control steps) across randomized mixed-attack and benign flash-crowd schedules (`backend/experiments/train_and_evaluate.py`).
- **Evaluation Protocol:** Trained policies were evaluated deterministically across **12 unseen mixed-attack test episodes** (seeds `2000–2011`) and **per-attack stress tests** across all 7 traffic profiles (`NORMAL` + 6 attack types).
- **Performance Metrics:**
  1. **Average Episode Reward** ($\pm$ std. dev.)
  2. **Attack Mitigation Rate (%)** — percentage of malicious packets suppressed
  3. **Benign SLA Delivery (%)** — percentage of legitimate packets delivered
  4. **Benign False-Positive Rate (%)** — percentage of legitimate traffic dropped during non-attack intervals
  5. **Average End-to-End Latency (`ms`)** & **Switch TCAM Occupancy (%)**
- **Verification & Software Tools:** Implemented in Python 3.12 (PyTorch, FastAPI, NumPy, Matplotlib, Pytest) and TypeScript/Next.js 15, with containerized deployment support (`Dockerfile`, `docker-compose.yml`, `render.yaml`) and Mininet OpenFlow 1.3 testbed scripts (`testbeds/mininet_general_testbeds.py`).
