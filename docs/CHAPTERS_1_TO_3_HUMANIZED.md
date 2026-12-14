# Chapters 1 to 3 (Humanized Academic Manuscript)

**Title:** *An Intelligent Decision Support System for Adaptive Security in Software-Defined Networks Using Real-Time Network Analytics and Reinforcement Learning*

---

## CHAPTER 1: INTRODUCTION

### 1.1 Background of the Study
Over the past decade, organizations have moved away from rigid, device-by-device network configuration toward Software-Defined Networking (SDN). By separating the control plane from the forwarding hardware, SDN lets a central controller monitor link loads, inspect flow statistics, and push forwarding rules across switches in real time. Whether in a university campus, an enterprise branch, a data center, or an industrial edge environment, this programmability makes traffic management far more flexible than traditional static routing.

That same centralization, however, creates a demanding security problem. When a network is hit by a TCP SYN flood, a UDP amplification surge, a port scan, or a slow connection-holding attack like Slowloris, switches send bursts of unmatched flow events toward the controller while their Ternary Content-Addressable Memory (TCAM) flow tables fill up. In practice, network administrators still rely heavily on fixed threshold rules or static Access Control Lists (ACLs) to react to these events. Those rules are easy to write, yet hard to live with: set a threshold too low and a sudden wave of legitimate users—such as students logging into a campus portal at once—gets flagged and dropped as an attack; set it too high and stealthy attacks slip past until critical services slow to a crawl.

There is also a human trust problem inside Security Operations Centers (SOCs). Many machine-learning intrusion detectors behave like black boxes: they announce that traffic is malicious or immediately drop a subnet without telling the analyst *why*. When a misclassified block can take down legitimate services, operators hesitate to let an automated model enforce drastic rules unsupervised.

This capstone project addresses both issues together. It brings real-time network analytics—specifically sliding-window traffic rates, Shannon entropy, and an adaptive Exponentially Weighted Moving Average (EWMA) baseline—into a Reinforcement Learning (RL) decision loop using Double Deep Q-Networks (Double DQN) and Proximal Policy Optimization (PPO). Instead of blindly acting behind the scenes, the RL engine sits inside an Intelligent Decision Support System (DSS) that shows operators which telemetry metrics drove a recommendation, proposes the corresponding OpenFlow rule, and lets a human analyst approve or override high-risk actions before they disrupt real users.

### 1.2 Statement of the Problem
Static firewall rules and conventional threshold-based Intrusion Detection Systems (IDS) struggle to protect dynamic SDN environments for four practical reasons:

1. **False alarms during legitimate traffic spikes:** Threshold systems watch raw volume metrics such as packets per second. When a legitimate flash crowd arrives, those systems often mistake healthy users for attackers and drop benign traffic.
2. **Blind spots across different attack styles:** High-volume floods behave very differently from port scans or slowloris-style TCAM exhaustion. A single fixed rule cannot easily recognize TCP `SYN/ACK` imbalance, sudden shifts in source IP or port randomness, and long-lived idle flows all at once.
3. **All-or-nothing mitigation choices:** Many security tools only know how to allow or drop traffic. They rarely take advantage of SDN's middle ground—such as soft rate-limiting, rerouting legitimate services onto a clean backup core link, or isolating only suspicious flows.
4. **Lack of explanation for human operators:** Even when an AI model picks the right defense, SOC analysts need to see why the model chose that action before trusting it to quarantine or block live traffic.

In light of these gaps, this study aims to answer three central questions:
1. How can real-time SDN telemetry—combining volumetric rates, Shannon entropy, and EWMA baseline deviations—be organized into a compact state representation for adaptive threat detection?
2. How well do Double DQN and PPO policies preserve legitimate traffic while stopping multi-vector attacks when compared with a threshold-based IDS and an unmitigated static baseline?
3. How can gradient-based feature attribution and Human-in-the-Loop controls be integrated into an interactive DSS so operators can audit and steer automated OpenFlow policies?

### 1.3 Objectives of the Study

#### General Objective
To design, develop, and evaluate an Intelligent Decision Support System for adaptive security in Software-Defined Networks using real-time network analytics and reinforcement learning that mitigates diverse cyberattacks while preserving service quality for legitimate traffic across general network environments.

#### Specific Objectives
1. To model and simulate diverse, multi-domain SDN environments—covering general enterprise, campus, data center, wide-area, and edge topologies—capable of generating normal traffic, benign traffic surges, and multi-vector cyberattacks.
2. To develop a real-time network analytics engine that extracts sliding-window traffic statistics, information-theoretic entropy measures, switch resource utilization, and adaptive anomaly scores without relying on packet payload inspection.
3. To design and train adaptive reinforcement learning models capable of selecting graduated traffic-control and mitigation policies, and to evaluate their performance against conventional rule-based and static baselines.
4. To build an interactive, explainable Human-in-the-Loop Decision Support System that visualizes live network conditions, presents the key telemetry factors driving each recommendation, and allows operators to approve or override critical enforcement actions.

### 1.4 Scope and Delimitations
This study focuses on flow-level anomaly analytics and adaptive OpenFlow policy selection inside a centralized SDN architecture. The simulation engine evaluates six distinct attack profiles—`SYN_FLOOD`, `UDP_AMPLIFICATION`, `HTTP_FLOOD`, `PORT_SCAN`, `BOTNET_LATERAL`, and `SLOWLORIS_STEALTH`—alongside normal baseline traffic and legitimate flash crowds. Both Double DQN and PPO agents are trained offline using PyTorch across randomized multi-attack episodes and then served through a 1 Hz WebSocket telemetry loop for live testing and Human-in-the-Loop operation.

As a delimitation, the interactive prototype runs on a custom Python SDN environment on Windows rather than physical OpenFlow hardware switches, though standalone Mininet topologies are provided for Ryu and OpenDaylight testing on Linux. In addition, the analytics engine intentionally avoids deep packet payload inspection; all decisions are made strictly from flow metadata, transport-flag ratios, switch resource counters, and statistical entropy so the approach remains lightweight and compatible with encrypted traffic.

### 1.5 Significance of the Study
For network administrators and SOC teams, this project offers a practical middle path between slow manual response and risky full automation. Operators gain a live decision-support view that explains why a mitigation policy is being recommended, lowers collateral drops during benign surges, and requires explicit confirmation before executing high-impact subnet blocks.

For researchers and students studying SDN security, the project contributes a reproducible testbed and benchmark suite showing how multi-objective reward shaping—explicitly penalizing false-positive benign drops—guides reinforcement learning agents toward measured, QoS-aware defenses rather than trigger-happy blocking.

### 1.6 Definition of Terms
To clarify how technical terms are applied operationally throughout this manuscript, the following definitions are adopted in the context of this study:

- **Software-Defined Networking (SDN):** In this study, SDN refers to the simulated programmable fabric where centralized FastAPI control logic reads 1 Hz flow and switch telemetry and applies OpenFlow-modeled forwarding, metering, rerouting, quarantine, and drop rules across multi-tier testbeds.
- **Ternary Content-Addressable Memory (TCAM):** Operationally, TCAM represents the bounded flow-table capacity (`4,000` aggregate flow entries in the simulator and per-switch capacity budgets in the topology graph) consumed by active connections and installed mitigation rules.
- **Shannon Entropy ($H$):** In the analytics module, Shannon entropy denotes the normalized spread of Source IP addresses and Destination Ports computed across a 5-tick sliding flow window to help separate distributed floods from port-scanning probes.
- **Exponentially Weighted Moving Average (EWMA):** In this prototype, EWMA refers to the rolling normal-traffic mean and variance tracker (smoothing factor `0.08`) that updates only while `anomaly_score < 0.38` so ongoing attacks cannot distort baseline Z-scores.
- **Double DQN:** Operationally, Double DQN is the value-based reinforcement learning model trained with a `30,000`-entry replay buffer and soft target updates to estimate expected returns across the six mitigation actions.
- **Proximal Policy Optimization (PPO):** In this study, PPO denotes the actor-critic reinforcement learning agent trained with Generalized Advantage Estimation and a `0.2` clipped surrogate objective to output action probabilities and state values.
- **Human-in-the-Loop (HITL):** In the Decision Support System, HITL is the selectable supervision mode in which high-impact policies (`QUARANTINE_SUSPECT` and `BLOCK_ATTACKER_SUBNET`) pause for operator approval or manual override before enforcement.

---

## CHAPTER 2: REVIEW OF RELATED LITERATURE AND STUDIES

### 2.1 Security Vulnerabilities in Software-Defined Networks
Early SDN research focused heavily on routing flexibility, yet researchers soon recognized that centralizing intelligence changes how networks fail under attack. Kreutz et al. (2015) showed that flooding an OpenFlow network with unmatched packets overwhelms both the switch-to-controller channel and the controller's processing queue. Around the same time, Benton et al. (2013) pointed out that switch TCAM tables hold far fewer entries than general-purpose RAM, making them an attractive target for flow-table exhaustion attacks. These findings explain why modern SDN security cannot stop at perimeter firewalls: switches themselves must be protected through intelligent, lightweight flow policing.

### 2.2 Entropy and Statistical Analytics for Real-Time Detection
Because inspecting every packet payload at line rate is expensive and ineffective on encrypted flows, many SDN defense designs rely on metadata and statistical distribution shifts. Lakhina et al. (2005) demonstrated that changes in traffic feature entropy cleanly expose anomalies that volume counters alone miss—for instance, a port scan spreads packets across thousands of destination ports without necessarily saturating link bandwidth. Building on this idea in SDN, Mousavi and St-Hilaire (2015) computed Shannon entropy inside the controller to detect early DDoS flooding, while Giotis et al. (2014) paired OpenFlow flow sampling with entropy checks to cut controller overhead.

Even so, static entropy thresholds have a well-known weakness: normal traffic changes throughout the day, and a sudden flash crowd can shift distributions enough to confuse a rigid rule. To keep baselines realistic without letting attackers gradually corrupt them, this study updates its EWMA statistics only when the composite anomaly score stays below a safe normal threshold (`0.38`).

### 2.3 Reinforcement Learning for Adaptive Mitigation
To move past brittle `if-else` security rules, recent studies have framed network defense as a sequential decision problem. Deep Q-Networks (Mnih et al., 2015) and Double DQN (van Hasselt et al., 2016) allow an agent to estimate the long-term payoff of different actions directly from raw state vectors while avoiding the overestimation bias of standard Q-learning. On the policy-gradient side, Schulman et al. (2017) introduced PPO, which uses clipped probability ratios and Generalized Advantage Estimation (GAE) to learn reliable policies in changing environments.

In SDN security, applying RL means the controller does not have to rely on a single threshold or a binary drop switch. Instead, the agent learns from experience when a mild rate-limit or clean-path reroute is enough to protect user latency, and when an intense attack genuinely calls for quarantine or subnet blocking.

### 2.4 Explainable AI and Decision Support in Security Operations
Even accurate deep learning models struggle to earn adoption in real security teams if analysts cannot tell what triggered an alert. As Arrieta et al. (2020) note in their survey of Explainable AI, operational domains require transparency so human experts can verify edge cases and maintain accountability. Gradient-based saliency methods (Simonyan et al., 2014) provide a straightforward way to measure how strongly each input feature influences a neural network's chosen output. When paired with an interactive DSS interface, feature saliency bridges the gap between automated RL inference and human judgment.

### 2.5 Synthesis
Across the reviewed work, three pieces are usually developed separately: lightweight entropy/EWMA telemetry, adaptive RL mitigation, and human-readable explanations. Most prototypes also test against a single fixed topology and treat mitigation as an on/off block. This project brings those threads together into one unified system: gated streaming analytics feeding Double DQN and PPO agents over six graduated OpenFlow actions, tested across five distinct network topologies, and surfaced through an explainable Human-in-the-Loop dashboard.

---

## CHAPTER 3: METHODOLOGY AND SYSTEM DESIGN

### 3.1 Research Design and Development Approach
This study uses an experimental, prototype-driven methodology organized into four stages. First, the SDN defense problem was formalized as a Markov Decision Process so telemetry, mitigation policies, and trade-offs could be measured mathematically. Second, a stateful SDN simulator and streaming analytics engine were implemented in Python to reproduce normal operations, benign flash crowds, and six cyberattack behaviors across multiple network architectures. Third, Double DQN and PPO agents were trained in PyTorch and benchmarked against rule-based and static baselines under identical random seeds. Finally, an interactive FastAPI and Next.js Decision Support System was built and verified through automated tests and live browser runs.

### 3.2 Overall System Architecture
The prototype separates responsibilities across five connected modules:

```mermaid
flowchart LR
    DP["SDN Data Plane Simulator\n(5 Testbeds + 6 Attack Vectors)"] -->|"1 Hz Telemetry"| AN["Streaming Analytics\n(Sliding Window, Entropy,\nGated EWMA Z-Score)"]
    AN -->|"12-D State Vector"| RL["RL Decision Engine\n(Double DQN / PPO)"]
    RL -->|"Action + Q/Probs +\nFeature Saliency"| DSS["Explainable DSS & UI\n(Approve / Override + Audit Log)"]
    DSS -->|"OpenFlow Policy"| OF["Policy Enforcer\n(Meter, Reroute, Quarantine, Drop)"]
    OF -->|"Updated Traffic & Reward"| DP
```

At the bottom sits the **SDN Data Plane Simulator** (`backend/app/sdn/`), which models five selectable network layouts—General 3-Tier Enterprise, Data Center Spine-Leaf, ISP/Multi-Region WAN, Industrial/IoT Edge, and University Campus—complete with primary core switches, redundant clean backup paths, edge switches, link capacities, and TCAM limits. Each 1-second tick, the traffic generator produces realistic benign flows alongside any active attack or flash crowd.

Those raw flows pass into the **Real-Time Analytics Engine** (`backend/app/analytics/feature_extractor.py`), which maintains a 5-tick sliding window. From that window, it calculates packet and byte rates, TCP `SYN/ACK` ratio, Source IP and Destination Port Shannon entropies, average packet size, active TCAM flow count, and average flow duration. It compares six key indicators against a gated EWMA baseline to compute an overall Z-score and sigmoid anomaly score in `[0, 1]`.

Next, the **RL Decision Engine** (`backend/app/rl/`) consumes the resulting 12-feature normalized state vector. Two PyTorch architectures were implemented:
- **Double DQN:** A 3-layer network (`12 -> 128 -> 128 -> 6`) with `LayerNorm`, a `30,000`-step replay buffer, Smooth L1 loss, and soft Polyak target updates (`tau = 0.015`).
- **PPO:** Separate 3-layer actor and critic networks (`12 -> 128 -> 128`) trained with GAE (`gamma = 0.95`, `lambda = 0.95`) and a `0.2` clip threshold.

Finally, the **Explainable DSS and FastAPI/Next.js Interface** (`dss_explainer.py`, `main.py`, `frontend/`) computes input-gradient saliency to rank the top four metrics behind each recommendation, synthesizes the matching OpenFlow command, and logs every action. In **Human-in-the-Loop** mode, high-risk actions (`QUARANTINE_SUSPECT` and `BLOCK_ATTACKER_SUBNET`) pause for operator approval or override while a safer fallback rate-limit remains active.

### 3.3 MDP Formulation (State, Actions, and Reward)
Each control interval $t$ maps network telemetry into a 12-dimensional state vector $s_t \in [0, 1]^{12}$ capturing normalized packet rate, byte throughput, TCP `SYN/ACK` asymmetry, source IP entropy, destination port entropy, average packet size, TCAM occupancy ratio, average flow duration, peak link utilization, packet drop ratio, composite EWMA anomaly score, and the previous mitigation level.

From $s_t$, the agent chooses one of six graduated OpenFlow actions:
1. `ALLOW_MONITOR` (`0`): Normal forwarding with passive monitoring.
2. `RATE_LIMIT_LOW` (`1`): Soft OpenFlow meter capping suspicious ingress at `60%`.
3. `RATE_LIMIT_HIGH` (`2`): Strict meter policing capping suspicious ingress at `25%`.
4. `REROUTE_CLEAN_PATH` (`3`): Group-table steering of critical benign flows onto the redundant clean core path.
5. `QUARANTINE_SUSPECT` (`4`): Redirects anomalous flows to a scrubbing/quarantine sink (requires HITL approval).
6. `BLOCK_ATTACKER_SUBNET` (`5`): Installs hard OpenFlow `DROP` rules on top offending source prefixes (requires HITL approval).

To teach the agent that protecting legitimate users matters just as much as stopping attacks, the reward function combines six terms:
$$r_t = 2.0 M_t + 1.5 B_t - 3.0 FP_t - 0.6 L_t - 0.8 T_t - 0.05 \mathbb{I}(a_t \neq a_{t-1}) + r_{\text{inact}} + r_{\text{clean}}$$
Here $M_t$ is attack mitigation effectiveness (when an attack is active), $B_t$ is benign packet survival, $FP_t$ is the false-positive benign drop rate, $L_t$ is normalized latency, $T_t$ penalizes TCAM usage above `72%`, and $\mathbb{I}(a_t \neq a_{t-1})$ discourages rapid rule flapping. Leaving an active attack unmitigated at action `0` adds an inaction penalty scaled by attack intensity, while staying calm at `ALLOW_MONITOR` during normal intervals earns a clean-state bonus (`+0.45`).

### 3.4 Training and Evaluation Procedure
Both Double DQN and PPO were trained for `220` episodes of `120` steps (`26,400` simulated seconds each) over randomized sequences of normal intervals, benign flash crowds, and all six attack types (`backend/experiments/train_and_evaluate.py`). After training, both agents were frozen and evaluated alongside **Threshold Rule IDS**, **Static Forwarding**, and **Random** baselines across `12` unseen mixed-attack test episodes (seeds `2000–2011`) as well as dedicated per-attack stress tests. System correctness was further verified using `pytest` unit and FastAPI integration tests (`backend/tests/test_sdn_and_rl.py`) and a clean Next.js production build.
