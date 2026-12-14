from __future__ import annotations

from collections import deque
from datetime import datetime, timezone
from typing import Deque, Dict, List, Optional

import numpy as np

from app.analytics.feature_extractor import AnalyticsSnapshot
from app.config import ACTION_SPECS, FEATURE_LABELS, FEATURE_NAMES


class DSSDecisionSupport:
    """
    Intelligent Decision Support System (DSS) layer.
    Translates RL outputs into explainable SOC recommendations, manages
    Human-in-the-Loop (HITL) approvals/overrides, and logs an audit trail.
    """

    def __init__(self) -> None:
        self.audit_log: Deque[Dict] = deque(maxlen=80)
        self.pending_recommendation: Optional[Dict] = None
        self.last_approved_action: int = 0
        self.override_action: Optional[int] = None
        self.override_ticks_remaining: int = 0

    def reset(self) -> None:
        self.audit_log.clear()
        self.pending_recommendation = None
        self.last_approved_action = 0
        self.override_action = None
        self.override_ticks_remaining = 0

    def apply_operator_decision(
        self,
        approved: bool,
        action_id: Optional[int] = None,
        note: str = "",
    ) -> Dict:
        if action_id is None:
            if self.pending_recommendation is not None:
                action_id = int(self.pending_recommendation["recommended_action"])
            else:
                action_id = self.last_approved_action

        action_id = int(np.clip(action_id, 0, len(ACTION_SPECS) - 1))
        spec = ACTION_SPECS[action_id]

        self.last_approved_action = action_id
        self.override_action = action_id
        self.override_ticks_remaining = 5  # Enforce operator decision for next 5 ticks
        self.pending_recommendation = None

        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event_type": "OPERATOR_APPROVAL" if approved else "OPERATOR_OVERRIDE",
            "action_id": action_id,
            "action_key": spec.key,
            "action_label": spec.label,
            "openflow_rule": spec.openflow_rule,
            "note": note or ("Operator approved RL recommendation" if approved else f"Operator overrode policy to {spec.label}"),
        }
        self.audit_log.appendleft(entry)
        return entry

    def evaluate_step(
        self,
        step: int,
        agent_name: str,
        decision_mode: str,
        state: np.ndarray,
        prediction: Dict,
        analytics: AnalyticsSnapshot,
    ) -> Dict:
        rec_action = int(prediction["action"])
        rec_spec = ACTION_SPECS[rec_action]
        saliency = prediction["saliency"]
        probs = prediction["action_probs"]
        q_values = prediction["q_values"]

        # Rank top 4 contributing features
        ranked_idx = sorted(range(len(FEATURE_NAMES)), key=lambda i: saliency[i], reverse=True)[:4]
        top_drivers = [
            {
                "feature": FEATURE_NAMES[i],
                "label": FEATURE_LABELS[FEATURE_NAMES[i]],
                "value": round(float(state[i]), 3),
                "importance": round(float(saliency[i]), 3),
            }
            for i in ranked_idx
        ]

        # Decide enforced action based on AUTO_RL vs HUMAN_IN_THE_LOOP
        enforced_action = rec_action
        status = "AUTO_ENFORCED"

        if decision_mode == "HUMAN_IN_THE_LOOP":
            if self.override_ticks_remaining > 0 and self.override_action is not None:
                enforced_action = self.override_action
                self.override_ticks_remaining -= 1
                status = "OPERATOR_ACTIVE"
            elif rec_spec.requires_hitl and rec_action != self.last_approved_action:
                # Hold high-risk quarantine/block until operator approves; keep safe fallback active
                enforced_action = self.last_approved_action if self.last_approved_action in (1, 2, 3) else 2
                status = "PENDING_APPROVAL"
                self.pending_recommendation = {
                    "step": step,
                    "agent": agent_name,
                    "recommended_action": rec_action,
                    "action_key": rec_spec.key,
                    "action_label": rec_spec.label,
                    "risk_level": rec_spec.risk_level,
                    "confidence": prediction["confidence"],
                    "suspected_vector": analytics.suspected_vector,
                    "anomaly_score": analytics.anomaly_score,
                    "openflow_rule": rec_spec.openflow_rule,
                    "top_offenders": analytics.top_offenders,
                }
            else:
                self.last_approved_action = rec_action
                self.pending_recommendation = None
        else:
            self.last_approved_action = rec_action
            self.pending_recommendation = None

        enforced_spec = ACTION_SPECS[enforced_action]

        # Build concise natural-language rationale for the analyst
        driver_str = ", ".join(f"{d['label']} ({d['value']:.2f})" for d in top_drivers[:2])
        if analytics.anomaly_score >= 0.45:
            rationale = (
                f"{agent_name} recommends {rec_spec.label} (confidence {prediction['confidence']*100:.1f}%) "
                f"due to elevated {analytics.suspected_vector.replace('_', ' ')} signature. "
                f"Primary drivers: {driver_str}."
            )
        else:
            rationale = (
                f"{agent_name} selects {rec_spec.label} (confidence {prediction['confidence']*100:.1f}%). "
                f"Telemetry remains within EWMA baseline (anomaly {analytics.anomaly_score:.2f})."
            )

        action_breakdown = [
            {
                "id": spec.id,
                "key": spec.key,
                "label": spec.label,
                "risk_level": spec.risk_level,
                "probability": probs[spec.id],
                "q_value": q_values[spec.id],
                "is_recommended": spec.id == rec_action,
                "is_enforced": spec.id == enforced_action,
            }
            for spec in ACTION_SPECS
        ]

        # Log significant transitions into audit log
        if (
            not self.audit_log
            or self.audit_log[0].get("action_id") != enforced_action
            or (analytics.anomaly_score > 0.65 and step % 10 == 0)
        ):
            self.audit_log.appendleft(
                {
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "event_type": status,
                    "step": step,
                    "agent": agent_name,
                    "action_id": enforced_action,
                    "action_key": enforced_spec.key,
                    "action_label": enforced_spec.label,
                    "recommended_label": rec_spec.label,
                    "suspected_vector": analytics.suspected_vector,
                    "anomaly_score": analytics.anomaly_score,
                    "openflow_rule": enforced_spec.openflow_rule,
                    "note": rationale,
                }
            )

        return {
            "agent": agent_name,
            "decision_mode": decision_mode,
            "status": status,
            "recommended_action": rec_action,
            "recommended_label": rec_spec.label,
            "enforced_action": enforced_action,
            "enforced_label": enforced_spec.label,
            "risk_level": rec_spec.risk_level,
            "confidence": prediction["confidence"],
            "openflow_rule": enforced_spec.openflow_rule,
            "rationale": rationale,
            "top_drivers": top_drivers,
            "action_breakdown": action_breakdown,
            "pending_recommendation": self.pending_recommendation,
            "audit_log": list(self.audit_log)[:25],
        }
