# Reinforcement Learning & MDP Formulation

## 1. Markov Decision Process (MDP) Specification

We model adaptive SDN security mitigation as an infinite-horizon discounted Markov Decision Process $\mathcal{M} = (\mathcal{S}, \mathcal{A}, \mathcal{P}, \mathcal{R}, \gamma)$ with discount factor $\gamma = 0.95$.

### 1.1 State Space $\mathcal{S} \subseteq [0, 1]^{12}$

At each discrete control interval $t$ ($\Delta t = 1\text{ s}$), the analytics engine extracts a 12-dimensional normalized observation vector $s_t$:

| Index | Feature Name | Definition / Formula | Security Relevance |
| :---: | :--- | :--- | :--- |
| $0$ | `norm_packet_rate` | $\min(1, \text{pps} / C_{\text{pps}})$ | Detects volumetric packet floods |
| $1$ | `norm_byte_rate` | $\min(1, \text{bps} / C_{\text{bps}})$ | Detects bandwidth saturation / UDP amplification |
| $2$ | `syn_ack_ratio` | $\sigma(\log(1 + \text{SYN} / \max(1, \text{ACK})))$ | Isolates TCP SYN flood asymmetry |
| $3$ | `src_ip_entropy` | $H(\text{SrcIP}) / \log_2(N_{\text{src}})$ | Distinguishes spoofed distributed floods vs single-source |
| $4$ | `dst_port_entropy` | $H(\text{DstPort}) / \log_2(N_{\text{port}})$ | Identifies horizontal/vertical port scanning |
| $5$ | `avg_packet_size` | $\min(1, \overline{\text{pkt\_bytes}} / 1500)$ | Separates small-packet floods from amplification |
| $6$ | `active_flow_ratio` | $\min(1, N_{\text{flows}} / C_{\text{TCAM}})$ | Tracks switch TCAM flow-table exhaustion (e.g., Slowloris) |
| $7$ | `avg_flow_duration` | $\min(1, \overline{d_{\text{flow}}} / 30\text{s})$ | Separates short scans from long-lived stealth connections |
| $8$ | `link_utilization` | $\max_e (\text{load}_e / \text{cap}_e)$ | Measures bottleneck congestion across SDN links |
| $9$ | `packet_drop_rate` | $\text{dropped\_pkts}_t / \max(1, \text{total\_pkts}_t)$ | Observes current congestion/mitigation loss |
| $10$ | `anomaly_score` | $\sigma((Z_{\text{EWMA}} - 1.5))$ | Composite statistical deviation from learned benign baseline |
| $11$ | `prev_mitigation_level` | $a_{t-1} / 5$ | Encodes policy inertia & current enforcement posture |

---

### 1.2 Action Space $\mathcal{A} = \{0, 1, 2, 3, 4, 5\}$

The agent selects among 6 progressively escalating OpenFlow control policies:

| ID | Action Label | OpenFlow / Controller Effect | Latency & Collateral Profile |
| :---: | :--- | :--- | :--- |
| `0` | `ALLOW_MONITOR` | Normal forwarding; standard flow telemetry | Zero collateral damage; zero mitigation |
| `1` | `RATE_LIMIT_LOW` | Meter band caps suspicious flows at 60% burst rate | Very low collateral; softens mild surges |
| `2` | `RATE_LIMIT_HIGH` | Strict meter band caps suspicious flows at 25% rate | Low collateral; slows volumetric floods |
| `3` | `REROUTE_CLEAN_PATH` | Shifts benign critical flows onto alternate underloaded core path | Preserves SLA latency; reduces link congestion |
| `4` | `QUARANTINE_SUSPECT` | Redirects high-anomaly flows to scrubbing/quarantine sink | High attack drop; minor false-positive risk |
| `5` | `BLOCK_ATTACKER_SUBNET` | Installs hard `DROP` rules for top offending source prefixes | Maximum mitigation; highest false-positive penalty if used during benign bursts |

---

### 1.3 Multi-Objective Reward Function $\mathcal{R}(s_t, a_t, s_{t+1})$

The reward function explicitly balances **attack mitigation**, **service preservation (benign throughput)**, **QoS latency**, **TCAM/resource health**, and **policy stability**:

$$r_t = w_{\text{mit}} \cdot M_t + w_{\text{ben}} \cdot B_t - w_{\text{fp}} \cdot FP_t - w_{\text{lat}} \cdot L_t - w_{\text{tcam}} \cdot T_t - w_{\text{osc}} \cdot \mathbb{I}(a_t \neq a_{t-1})$$

Where:
- $M_t \in [0, 1]$: Attack mitigation effectiveness (fraction of malicious packets blocked/dropped when an attack is active; $1.0$ if no attack and action is non-disruptive).
- $B_t \in [0, 1]$: Benign traffic delivery ratio (legitimate packets successfully forwarded).
- $FP_t \in [0, 1]$: False-positive penalty (fraction of benign packets dropped due to overly aggressive blocking/quarantine).
- $L_t \in [0, 1]$: Normalized end-to-end network latency penalty.
- $T_t \in [0, 1]$: Switch TCAM overflow penalty ($\max(0, \text{TCAM\_ratio} - 0.8)$).
- $\mathbb{I}(a_t \neq a_{t-1})$: Small action-oscillation penalty ($0.05$) to prevent flapping OpenFlow rules.

Default calibrated weights:
- $w_{\text{mit}} = 2.0$ (if attack active, else $0.0$)
- $w_{\text{ben}} = 1.5$
- $w_{\text{fp}} = 3.0$ (heavily penalizes blocking legitimate users during normal traffic or benign bursts)
- $w_{\text{lat}} = 0.6$
- $w_{\text{tcam}} = 0.8$
- $w_{\text{osc}} = 0.05$

Additionally, an **inaction penalty** ($-1.5 \cdot \text{attack\_intensity}$) is applied if an active attack is left at `ALLOW_MONITOR` while malicious traffic exceeds threshold, and a **clean-state bonus** ($+0.5$) is awarded when operating normally with `ALLOW_MONITOR` during benign intervals.

---

## 2. RL Algorithms Implemented

### 2.1 Double Deep Q-Network (Double DQN)
- **Architecture**: `Linear(12, 128) -> ReLU -> LayerNorm -> Linear(128, 128) -> ReLU -> Linear(128, 6)`
- **Target Update**: Polyak soft update ($\tau = 0.01$) or periodic hard sync every 100 steps.
- **Double Q-Target**:
  $$y_t = r_t + \gamma Q_{\theta^-}\left(s_{t+1}, \arg\max_{a'} Q_\theta(s_{t+1}, a')\right)$$
- **DSS Integration**: Directly provides per-action expected return $Q(s_t, a)$ and input-gradient feature attributions $\left|\frac{\partial Q(s_t, a^*)}{\partial s_t}\right|$.

### 2.2 Proximal Policy Optimization (PPO)
- **Architecture**:
  - Actor $\pi_\theta(a|s)$: `Linear(12, 128) -> Tanh -> Linear(128, 128) -> Tanh -> Linear(128, 6) -> Softmax`
  - Critic $V_\phi(s)$: `Linear(12, 128) -> Tanh -> Linear(128, 128) -> Tanh -> Linear(128, 1)`
- **Clipped Surrogate Loss**:
  $$L^{\text{CLIP}}(\theta) = \hat{\mathbb{E}}_t \left[ \min\left(r_t(\theta)\hat{A}_t,\; \text{clip}(r_t(\theta), 1-\epsilon, 1+\epsilon)\hat{A}_t\right) \right] + c_1 H(\pi_\theta(\cdot|s_t))$$
- **GAE ($\lambda = 0.95$)**: Reduces variance while adapting smoothly to multi-stage attacks.

---

## 3. Baseline Policies for Evaluation

1. **`NO_MITIGATION` (Static Forwarding)**: Always chooses `ALLOW_MONITOR` ($a_t = 0$). Establishes worst-case attack impact.
2. **`RULE_BASELINE` (Static Threshold IDS)**: Mimics a conventional threshold IDS:
   - If `anomaly_score > 0.78` and `syn_ack_ratio > 0.65` $\rightarrow$ `BLOCK_ATTACKER_SUBNET`
   - Else if `anomaly_score > 0.58` $\rightarrow$ `QUARANTINE_SUSPECT`
   - Else if `anomaly_score > 0.35` $\rightarrow$ `RATE_LIMIT_HIGH`
   - Else $\rightarrow$ `ALLOW_MONITOR`
   - *Limitation*: Prone to false positives during benign flash crowds and lacks traffic-engineering awareness (`REROUTE_CLEAN_PATH`).
3. **Random Policy**: Uniform random action selection sanity check.
