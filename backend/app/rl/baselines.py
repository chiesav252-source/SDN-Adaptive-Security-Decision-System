from __future__ import annotations

from typing import Dict

import numpy as np

from app.config import ACTION_DIM


class StaticAllowPolicy:
    """No-mitigation baseline: always allows and monitors traffic."""

    name = "STATIC"
    is_trained = True

    def select_action(self, state: np.ndarray) -> int:
        return 0

    def predict_with_details(self, state: np.ndarray) -> Dict:
        probs = [1.0, 0.0, 0.0, 0.0, 0.0, 0.0]
        return {
            "action": 0,
            "q_values": [1.0, 0.0, 0.0, 0.0, 0.0, 0.0],
            "action_probs": probs,
            "confidence": 1.0,
            "saliency": [round(1.0 / len(state), 4)] * len(state),
        }


class ThresholdRulePolicy:
    """Conventional static threshold IDS baseline without RL adaptation."""

    name = "RULE_BASELINE"
    is_trained = True

    def select_action(self, state: np.ndarray) -> int:
        pps = float(state[0])
        syn_ack = float(state[2])
        anomaly = float(state[10])
        link_util = float(state[8])

        if anomaly >= 0.78 and (syn_ack >= 0.60 or pps >= 0.55):
            return 5  # BLOCK_ATTACKER_SUBNET
        if anomaly >= 0.58:
            return 4  # QUARANTINE_SUSPECT
        if anomaly >= 0.38 or link_util >= 0.80:
            return 2  # RATE_LIMIT_HIGH
        return 0

    def predict_with_details(self, state: np.ndarray) -> Dict:
        action = self.select_action(state)
        probs = [0.0] * ACTION_DIM
        probs[action] = 1.0
        saliency = [0.05] * len(state)
        saliency[10] = 0.45  # anomaly_score
        saliency[2] = 0.20   # syn_ack
        saliency[0] = 0.15   # pps
        total = sum(saliency)
        saliency = [round(v / total, 4) for v in saliency]
        return {
            "action": action,
            "q_values": probs,
            "action_probs": probs,
            "confidence": 1.0,
            "saliency": saliency,
        }


class RandomPolicy:
    name = "RANDOM"
    is_trained = True

    def __init__(self, seed: int = 42) -> None:
        self.rng = np.random.default_rng(seed)

    def select_action(self, state: np.ndarray) -> int:
        return int(self.rng.integers(0, ACTION_DIM))

    def predict_with_details(self, state: np.ndarray) -> Dict:
        action = self.select_action(state)
        probs = [round(1.0 / ACTION_DIM, 4)] * ACTION_DIM
        return {
            "action": action,
            "q_values": probs,
            "action_probs": probs,
            "confidence": probs[0],
            "saliency": [round(1.0 / len(state), 4)] * len(state),
        }
