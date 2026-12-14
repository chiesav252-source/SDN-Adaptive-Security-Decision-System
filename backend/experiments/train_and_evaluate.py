from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

# Ensure backend package root is importable when executed as a script
BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.config import (
    ACTION_SPECS,
    ATTACK_TYPES,
    CHECKPOINT_DIR,
    DOCS_FIGURES_DIR,
    RESULTS_DIR,
)
from app.rl.baselines import RandomPolicy, StaticAllowPolicy, ThresholdRulePolicy
from app.rl.dqn_agent import DoubleDQNAgent
from app.rl.ppo_agent import PPOAgent
from app.sdn.simulator import SDNEnvironment


def train_dqn(episodes: int = 220, episode_len: int = 120, seed: int = 42) -> tuple[DoubleDQNAgent, List[float]]:
    env = SDNEnvironment(episode_length=episode_len, seed=seed)
    agent = DoubleDQNAgent(lr=1e-3, gamma=0.95, tau=0.02, batch_size=64, seed=seed)
    rewards_history: List[float] = []

    for ep in range(episodes):
        state, _ = env.reset(seed=seed + ep, scenario="MIXED")
        epsilon = max(0.04, 1.0 - (ep / (episodes * 0.78)) * 0.96)
        ep_reward = 0.0

        for _ in range(episode_len):
            action = agent.select_action(state, epsilon=epsilon)
            next_state, reward, done, _ = env.step(action)
            agent.store_transition(state, action, reward, next_state, done)
            agent.update()
            state = next_state
            ep_reward += reward
            if done:
                break

        rewards_history.append(round(ep_reward, 3))
        if (ep + 1) % 50 == 0:
            avg_last = float(np.mean(rewards_history[-25:]))
            print(f"[DQN] Episode {ep + 1}/{episodes} | eps={epsilon:.2f} | avg_reward(last25)={avg_last:.2f}")

    agent.save(CHECKPOINT_DIR / "dqn_sdn.pt")
    return agent, rewards_history


def train_ppo(episodes: int = 220, episode_len: int = 120, seed: int = 142) -> tuple[PPOAgent, List[float]]:
    env = SDNEnvironment(episode_length=episode_len, seed=seed)
    agent = PPOAgent(lr=4e-4, gamma=0.95, gae_lambda=0.95, clip_eps=0.2, entropy_coef=0.015, seed=seed)
    rewards_history: List[float] = []

    for ep in range(episodes):
        state, _ = env.reset(seed=seed + ep, scenario="MIXED")
        ep_reward = 0.0

        for _ in range(episode_len):
            action, log_prob, value = agent.select_action(state, deterministic=False)
            next_state, reward, done, _ = env.step(action)
            agent.store_transition(state, action, log_prob, reward, value, done)
            state = next_state
            ep_reward += reward
            if done:
                break

        # Update every 2 episodes (240 steps)
        if (ep + 1) % 2 == 0:
            agent.update(state, done)

        rewards_history.append(round(ep_reward, 3))
        if (ep + 1) % 50 == 0:
            avg_last = float(np.mean(rewards_history[-25:]))
            print(f"[PPO] Episode {ep + 1}/{episodes} | avg_reward(last25)={avg_last:.2f}")

    agent.save(CHECKPOINT_DIR / "ppo_sdn.pt")
    return agent, rewards_history


def _select_eval_action(agent, state: np.ndarray) -> int:
    if isinstance(agent, PPOAgent):
        action, _, _ = agent.select_action(state, deterministic=True)
        return action
    if isinstance(agent, DoubleDQNAgent):
        return agent.select_action(state, epsilon=0.0)
    return agent.select_action(state)


def evaluate_policy(
    agent,
    agent_name: str,
    seeds: List[int],
    scenario: str = "MIXED",
    episode_len: int = 120,
) -> Dict:
    env = SDNEnvironment(episode_length=episode_len, seed=seeds[0])

    ep_rewards: List[float] = []
    attack_mitigations: List[float] = []
    benign_survivals: List[float] = []
    false_positives: List[float] = []
    latencies: List[float] = []
    tcam_ratios: List[float] = []
    action_counts = [0] * len(ACTION_SPECS)

    for s in seeds:
        state, _ = env.reset(seed=s, scenario=scenario)
        ep_r = 0.0
        for _ in range(episode_len):
            action = _select_eval_action(agent, state)
            action_counts[action] += 1
            next_state, reward, done, info = env.step(action)
            m = info["metrics"]
            ep_r += reward
            if m.attack_type != "NORMAL":
                attack_mitigations.append(m.mitigation_rate)
            else:
                false_positives.append(m.false_positive_rate)
            benign_survivals.append(m.benign_survival_rate)
            latencies.append(m.latency_ms)
            tcam_ratios.append(m.tcam_ratio)
            state = next_state
            if done:
                break
        ep_rewards.append(ep_r)

    total_actions = max(1, sum(action_counts))
    return {
        "agent": agent_name,
        "avg_episode_reward": round(float(np.mean(ep_rewards)), 2),
        "std_episode_reward": round(float(np.std(ep_rewards)), 2),
        "attack_mitigation_pct": round(float(np.mean(attack_mitigations) * 100.0) if attack_mitigations else 100.0, 2),
        "benign_survival_pct": round(float(np.mean(benign_survivals) * 100.0), 2),
        "benign_false_positive_pct": round(float(np.mean(false_positives) * 100.0) if false_positives else 0.0, 2),
        "avg_latency_ms": round(float(np.mean(latencies)), 2),
        "avg_tcam_pct": round(float(np.mean(tcam_ratios) * 100.0), 2),
        "action_distribution_pct": [round(c / total_actions * 100.0, 2) for c in action_counts],
    }


def collect_timeline(agent, seed: int = 9999, episode_len: int = 120) -> List[Dict]:
    env = SDNEnvironment(episode_length=episode_len, seed=seed)
    state, _ = env.reset(seed=seed, scenario="MIXED")
    rows: List[Dict] = []
    for _ in range(episode_len):
        action = _select_eval_action(agent, state)
        next_state, reward, done, info = env.step(action)
        m = info["metrics"]
        snap = info["analytics"]
        rows.append(
            {
                "step": m.step,
                "attack_type": m.attack_type,
                "anomaly_score": snap.anomaly_score,
                "mitigation_pct": round(m.mitigation_rate * 100.0, 2),
                "benign_survival_pct": round(m.benign_survival_rate * 100.0, 2),
                "latency_ms": m.latency_ms,
                "action": action,
                "reward": reward,
            }
        )
        state = next_state
        if done:
            break
    return rows


def _moving_average(vals: List[float], window: int = 15) -> np.ndarray:
    arr = np.asarray(vals, dtype=np.float64)
    if len(arr) < window:
        return arr
    kernel = np.ones(window) / window
    return np.convolve(arr, kernel, mode="valid")


def generate_plots(
    dqn_rewards: List[float],
    ppo_rewards: List[float],
    overall_results: List[Dict],
    per_attack_matrix: Dict[str, Dict[str, float]],
    timelines: Dict[str, List[Dict]],
) -> None:
    DOCS_FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    plt.style.use("seaborn-v0_8-darkgrid")

    # 1. Training Curves
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(dqn_rewards, alpha=0.25, color="#3b82f6", label="Double DQN (raw)")
    ax.plot(ppo_rewards, alpha=0.25, color="#10b981", label="PPO (raw)")
    ma_dqn = _moving_average(dqn_rewards, 15)
    ma_ppo = _moving_average(ppo_rewards, 15)
    ax.plot(range(14, 14 + len(ma_dqn)), ma_dqn, color="#1d4ed8", linewidth=2.4, label="Double DQN (15-ep MA)")
    ax.plot(range(14, 14 + len(ma_ppo)), ma_ppo, color="#047857", linewidth=2.4, label="PPO (15-ep MA)")
    ax.set_title("RL Training Convergence on Adaptive SDN Security Environment", fontsize=13, fontweight="bold")
    ax.set_xlabel("Training Episode")
    ax.set_ylabel("Cumulative Episode Reward")
    ax.legend()
    fig.tight_layout()
    fig.savefig(DOCS_FIGURES_DIR / "training_curves.png", dpi=180)
    plt.close(fig)

    # 2. Baseline Comparison Bar Chart
    agents = [r["agent"] for r in overall_results]
    mit = [r["attack_mitigation_pct"] for r in overall_results]
    ben = [r["benign_survival_pct"] for r in overall_results]
    fp = [r["benign_false_positive_pct"] for r in overall_results]

    x = np.arange(len(agents))
    w = 0.25
    fig, ax = plt.subplots(figsize=(10, 5.2))
    ax.bar(x - w, mit, width=w, color="#10b981", label="Attack Mitigation (%)")
    ax.bar(x, ben, width=w, color="#3b82f6", label="Benign Delivery (%)")
    ax.bar(x + w, fp, width=w, color="#ef4444", label="Benign False Positive (%)")
    ax.set_xticks(x)
    ax.set_xticklabels(agents, fontweight="bold")
    ax.set_ylim(0, 112)
    ax.set_title("Adaptive RL Agents vs. Static & Threshold Baselines (Mixed Attack Benchmark)", fontsize=12.5, fontweight="bold")
    ax.set_ylabel("Percentage (%)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(DOCS_FIGURES_DIR / "baseline_comparison.png", dpi=180)
    plt.close(fig)

    # 3. Attack Mitigation Timeline
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10.5, 6.5), sharex=True)
    steps = [r["step"] for r in timelines["PPO"]]
    ax1.plot(steps, [r["benign_survival_pct"] for r in timelines["PPO"]], label="PPO Benign Delivery %", color="#10b981", lw=2)
    ax1.plot(steps, [r["benign_survival_pct"] for r in timelines["RULE_BASELINE"]], label="Threshold IDS Benign Delivery %", color="#f59e0b", lw=1.8, ls="--")
    ax1.plot(steps, [r["benign_survival_pct"] for r in timelines["STATIC"]], label="Static (No Mitigation) %", color="#ef4444", lw=1.5, ls=":")
    ax1.set_ylabel("Benign Delivery (%)")
    ax1.set_title("Real-Time Service Preservation & Latency Under Multi-Vector Attacks", fontsize=12.5, fontweight="bold")
    ax1.legend(loc="lower left")

    ax2.plot(steps, [r["latency_ms"] for r in timelines["PPO"]], label="PPO Latency (ms)", color="#10b981", lw=2)
    ax2.plot(steps, [r["latency_ms"] for r in timelines["RULE_BASELINE"]], label="Threshold IDS Latency (ms)", color="#f59e0b", lw=1.8, ls="--")
    ax2.plot(steps, [r["latency_ms"] for r in timelines["STATIC"]], label="Static Latency (ms)", color="#ef4444", lw=1.5, ls=":")
    ax2.set_ylabel("Latency (ms)")
    ax2.set_xlabel("Simulation Time (seconds)")
    ax2.legend(loc="upper right")
    fig.tight_layout()
    fig.savefig(DOCS_FIGURES_DIR / "attack_mitigation_timeline.png", dpi=180)
    plt.close(fig)

    # 4. Action Distribution Heatmap across Agents
    fig, ax = plt.subplots(figsize=(10, 4.8))
    action_labels = [a.key for a in ACTION_SPECS]
    matrix = np.array([r["action_distribution_pct"] for r in overall_results])
    im = ax.imshow(matrix, cmap="YlGnBu", aspect="auto")
    ax.set_xticks(np.arange(len(action_labels)))
    ax.set_xticklabels(action_labels, rotation=22, ha="right", fontsize=9)
    ax.set_yticks(np.arange(len(agents)))
    ax.set_yticklabels(agents, fontweight="bold")
    for i in range(len(agents)):
        for j in range(len(action_labels)):
            ax.text(j, i, f"{matrix[i, j]:.1f}%", ha="center", va="center", color="black" if matrix[i, j] < 45 else "white", fontsize=8.5)
    ax.set_title("OpenFlow Policy Action Distribution (% of Control Steps)", fontsize=12.5, fontweight="bold")
    fig.colorbar(im, ax=ax, label="% Steps")
    fig.tight_layout()
    fig.savefig(DOCS_FIGURES_DIR / "action_distribution.png", dpi=180)
    plt.close(fig)


def main() -> None:
    print("=== Training Double DQN & PPO for Adaptive SDN Security ===")
    dqn_agent, dqn_rewards = train_dqn(episodes=220, episode_len=120, seed=42)
    ppo_agent, ppo_rewards = train_ppo(episodes=220, episode_len=120, seed=142)

    eval_agents = [
        ("PPO", ppo_agent),
        ("DQN", dqn_agent),
        ("RULE_BASELINE", ThresholdRulePolicy()),
        ("STATIC", StaticAllowPolicy()),
        ("RANDOM", RandomPolicy(seed=7)),
    ]

    test_seeds = list(range(2000, 2012))
    overall_results = [
        evaluate_policy(agent, name, seeds=test_seeds, scenario="MIXED", episode_len=120)
        for name, agent in eval_agents
    ]

    # Per-attack reward & mitigation breakdown
    per_attack: Dict[str, Dict[str, Dict[str, float]]] = {}
    for atk in ATTACK_TYPES:
        per_attack[atk] = {}
        for name, agent in eval_agents[:4]:
            res = evaluate_policy(agent, name, seeds=[3001, 3002, 3003], scenario=atk, episode_len=100)
            per_attack[atk][name] = {
                "avg_reward": res["avg_episode_reward"],
                "mitigation_pct": res["attack_mitigation_pct"],
                "benign_survival_pct": res["benign_survival_pct"],
                "false_positive_pct": res["benign_false_positive_pct"],
                "latency_ms": res["avg_latency_ms"],
            }

    timelines = {
        "PPO": collect_timeline(ppo_agent, seed=9999, episode_len=120),
        "DQN": collect_timeline(dqn_agent, seed=9999, episode_len=120),
        "RULE_BASELINE": collect_timeline(ThresholdRulePolicy(), seed=9999, episode_len=120),
        "STATIC": collect_timeline(StaticAllowPolicy(), seed=9999, episode_len=120),
    }

    generate_plots(dqn_rewards, ppo_rewards, overall_results, per_attack, timelines)

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    summary = {
        "training": {
            "episodes": 220,
            "episode_length": 120,
            "dqn_rewards": dqn_rewards,
            "ppo_rewards": ppo_rewards,
        },
        "overall_comparison": overall_results,
        "per_attack_breakdown": per_attack,
        "action_labels": [a.label for a in ACTION_SPECS],
    }
    with (RESULTS_DIR / "evaluation_summary.json").open("w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("\n=== Evaluation Summary (12-Episode Mixed Multi-Attack Benchmark) ===")
    for row in overall_results:
        print(
            f"{row['agent']:14s} | Reward={row['avg_episode_reward']:7.2f} "
            f"| Mit={row['attack_mitigation_pct']:6.2f}% "
            f"| Benign={row['benign_survival_pct']:6.2f}% "
            f"| FP={row['benign_false_positive_pct']:5.2f}% "
            f"| Lat={row['avg_latency_ms']:5.2f}ms"
        )


if __name__ == "__main__":
    main()
