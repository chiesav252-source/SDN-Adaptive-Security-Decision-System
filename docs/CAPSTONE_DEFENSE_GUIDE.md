# Capstone Paper & Defense Guide

**Title:** *An Intelligent Decision Support System for Adaptive Security in Software-Defined Networks Using Real-Time Network Analytics and Reinforcement Learning*

---

## 1. Problem Statement & Core Contribution

Conventional SDN security mechanisms rely on **static ACLs** or **fixed-threshold IDS rules** (e.g., triggering a hard block whenever packet rate or anomaly score crosses a rigid cutoff). In practice, this causes two failures:
1. **High False Positives during Benign Flash Crowds**: Legitimate traffic bursts trigger aggressive drop rules, degrading service availability for genuine users.
2. **Slow or Coarse Mitigation for Stealth & Multi-Vector Attacks**: Low-volume attacks such as `SLOWLORIS_STEALTH` (which exhaust switch TCAM flow tables without spiking bandwidth) or `PORT_SCAN` evade simple volumetric thresholds.

This project solves both problems by integrating:
- **Real-Time Streaming Analytics** (sliding-window Shannon entropy + adaptive EWMA Z-score anomaly scoring),
- **Deep Reinforcement Learning** (**Double DQN** and **PPO-Clip**) trained on a multi-objective reward balancing attack suppression, benign SLA preservation, latency, and switch TCAM health, and
- **An Explainable Human-in-the-Loop Decision Support System (DSS)** that exposes per-action Q-values/probabilities, input-gradient feature saliency (*"Why this decision?"*), synthesized OpenFlow rules, and operator override controls.

---

## 2. Explaining Every Dashboard Metric (Analytics & QoS)

| Metric | How It Is Computed | Interpretation & Defense Significance |
| :--- | :--- | :--- |
| **Packet Rate (`pps`) & Byte Rate (`Mbps`)** | Summed per 1 s control interval across simulated OpenFlow flows (`feature_extractor.py`). | Identifies volumetric floods (`SYN_FLOOD`, `UDP_AMPLIFICATION`, `HTTP_FLOOD`). |
| **TCP SYN/ACK Asymmetry** | Ratio of `SYN` flags to `ACK` flags over the 5-tick sliding window, mapped smoothly into `[0, 1]`. | Approaches `1.0` during half-open `SYN_FLOOD` attacks; stays low during normal established TCP traffic. |
| **Source IP Shannon Entropy $H(\text{SrcIP})$** | $H(X) = -\sum_i p_i \log_2 p_i$ over source IP packet shares in the sliding window. | **Spikes** under distributed/spoofed floods (`SYN_FLOOD` from random IPs); **drops** when a single scanner dominates traffic. |
| **Dest Port Shannon Entropy $H(\text{DstPort})$** | Shannon entropy across destination ports in the sliding window. | **Spikes sharply** during `PORT_SCAN` (probing many random ports); **drops** during single-service floods (`HTTP_FLOOD` on port 443). |
| **Active Flows & TCAM Occupancy (%)** | Window flow count + persistent connection multiplier divided by `TCAM_FLOW_CAPACITY` (`4000`). | Tracks OpenFlow switch flow-table exhaustion; exposes stealth attacks like `SLOWLORIS_STEALTH` (`22–35 s` long-lived flows). |
| **EWMA Composite Z-Score & Anomaly Score** | Weighted Z-score across 6 metrics (`pps`, `bps`, `syn_ack`, `src_ent`, `dst_ent`, `flows`) against an online EWMA baseline, passed through a logistic sigmoid into `[0, 1]`. | Baseline updates **only when `anomaly_score < 0.38`**, preventing attackers from poisoning the learned normal baseline during an ongoing attack. |
| **Attack Mitigation (%)** | Fraction of malicious packets dropped/throttled by the active OpenFlow policy. | Measures security effectiveness (`90.21%` for PPO, `89.11%` for Double DQN in mixed benchmarks). |
| **Benign SLA Delivery (%) & FP Drop (%)** | Fraction of legitimate packets delivered vs. dropped by congestion or overly aggressive blocking. | Proves the RL agent protects legitimate users (`97.32%` delivery and only `1.73%` false positives for Double DQN). |
| **Avg Latency (`ms`)** | End-to-end forwarding delay across the active topology path under congestion and mitigation. | Highlights QoS recovery (`11.84 ms` with Double DQN vs `26.94 ms` unmitigated `STATIC` average, and `72.27 ms` under `UDP_AMPLIFICATION`). |

---

## 3. Explaining the RL Decision Engine & Explainable DSS

### 3.1 Why 12 State Features & 6 Graduated Actions?
Instead of binary `ALLOW` / `BLOCK`, the agent observes a normalized 12-D telemetry vector and selects among 6 progressively escalating OpenFlow policies (`ALLOW_MONITOR`, `RATE_LIMIT_LOW`, `RATE_LIMIT_HIGH`, `REROUTE_CLEAN_PATH`, `QUARANTINE_SUSPECT`, `BLOCK_ATTACKER_SUBNET`).
- **`REROUTE_CLEAN_PATH`** steers critical legitimate flows onto the redundant clean core path (`OF-Core-2`, `ISP-Clean-PoP`, `Campus-Core-2`), preserving SLA during congestion without dropping benign traffic.
- **`QUARANTINE_SUSPECT`** and **`BLOCK_ATTACKER_SUBNET`** carry `HIGH` / `CRITICAL` risk flags, so in **Human-in-the-Loop (HITL)** mode the DSS pauses enforcement and asks the SOC operator to **Approve** or **Override** while keeping a safe rate-limit active.

### 3.2 How "Why This Decision?" Works (Gradient Saliency)
For transparency in security operations, `dqn_agent.py` and `ppo_agent.py` compute normalized input-gradient saliency:
- **Double DQN**: $\left|\frac{\partial Q_\theta(s_t, a^*)}{\partial s_t}\right|$
- **PPO**: $\left|\frac{\partial \text{logit}_\theta(a^* \mid s_t)}{\partial s_t}\right|$

The DSS ranks the top 4 telemetry features driving the chosen action (e.g., *TCP SYN/ACK Asymmetry*, *Switch TCAM Flow Occupancy*, *EWMA Composite Anomaly Score*) alongside Q-values/probabilities and the exact OpenFlow rule (`table=0, priority=..., actions=...`).

---

## 4. Verified Experimental Results (Observed from `evaluation_summary.json`)

Evaluated across **12 deterministic mixed-attack test episodes** (`120` steps each, after `220` training episodes for Double DQN and PPO):

| Policy / Agent | Avg Episode Reward | Attack Mitigation | Benign Delivery | Benign False Positive | Avg Latency |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Double DQN** | **305.66 ± 5.08** | 89.11% | **97.32%** | **1.73%** | **11.84 ms** |
| **PPO** | 288.22 ± 9.03 | **90.21%** | 95.09% | 7.80% | 12.16 ms |
| **Threshold IDS (`RULE_BASELINE`)** | 280.10 ± 14.70 | 84.11% | 95.75% | 5.45% | 13.10 ms |
| **Random Policy** | 211.10 ± 21.44 | 54.08% | 94.70% | 6.75% | 15.54 ms |
| **Static (`NO_MITIGATION`)** | 75.57 ± 50.81 | 0.00% | 95.31% | 0.00% | 26.94 ms |

### Key Takeaways to Cite in Your Defense
1. **Double DQN beats Threshold IDS on both reward and precision**: `+25.56` higher average reward (`305.66` vs `280.10`), `+5.00%` higher attack mitigation (`89.11%` vs `84.11%`), and **3.15x lower benign false positives** (`1.73%` vs `5.45%`).
2. **During `NORMAL` traffic (with benign flash crowds)**: `DQN` achieved `100.0%` benign delivery with `0.0%` false positives (`195.0` reward), whereas `RULE_BASELINE` suffered `1.87%` false positives (`177.8` reward) due to static threshold triggers.
3. **Under severe volumetric `UDP_AMPLIFICATION`**: `STATIC` (unmitigated) collapsed to `-98.30` reward, `69.61%` benign delivery, and `72.27 ms` latency; `DQN` restored `97.00%` benign delivery at `16.11 ms` (`275.45` reward), while `PPO` achieved `95.12%` attack mitigation.
4. **Under `SLOWLORIS_STEALTH`**: `DQN` achieved the highest reward (`262.45`), `90.35%` mitigation, and only `0.76%` false positives (`RULE_BASELINE`: `246.87` reward, `5.49%` false positives).

Visual figures generated in `docs/figures/`:
- [training_curves.png](file:///c:/Users/user/Downloads/capstone/docs/figures/training_curves.png)
- [baseline_comparison.png](file:///c:/Users/user/Downloads/capstone/docs/figures/baseline_comparison.png)
- [attack_mitigation_timeline.png](file:///c:/Users/user/Downloads/capstone/docs/figures/attack_mitigation_timeline.png)
- [action_distribution.png](file:///c:/Users/user/Downloads/capstone/docs/figures/action_distribution.png)

---

## 5. Anticipated Defense Panel Questions & Answers

- **Q: Why did Double DQN outperform PPO in your benchmark?**
  - **A:** Off-policy replay memory in Double DQN reused rare transition states (such as benign flash crowds vs. stealth attacks) efficiently across 220 episodes, yielding tighter Q-value separation (`1.73%` false positives vs. PPO's `7.80%`), whereas PPO achieved slightly higher raw attack suppression (`90.21%`) via more aggressive blocking (`71.25%` `BLOCK_ATTACKER_SUBNET` usage vs. DQN's `47.57%`).
- **Q: How does your system prevent attackers from slowly shifting the EWMA anomaly baseline?**
  - **A:** In `feature_extractor.py`, EWMA mean and variance updates are gated by `anomaly_score < 0.38`, so anomalous attack windows never contaminate normal baseline statistics.
- **Q: Is the solution tied only to a campus network?**
  - **A:** No. The state representation is topology-agnostic (normalized flow/entropy/resource telemetry), and the testbed supports 5 SDN topologies (`ENTERPRISE_3TIER`, `DATA_CENTER_SPINE_LEAF`, `ISP_BACKBONE_WAN`, `IOT_INDUSTRIAL_EDGE`, and `CAMPUS_NETWORK`) in both the live simulator and the Mininet/OpenFlow 1.3 script (`testbeds/mininet_general_testbeds.py`).
