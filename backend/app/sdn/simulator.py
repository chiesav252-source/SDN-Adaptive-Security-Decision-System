from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import numpy as np

from app.analytics.feature_extractor import AnalyticsSnapshot, RealtimeAnalyticsExtractor
from app.config import ACTION_DIM, ATTACK_TYPES, REWARD_WEIGHTS, STATE_DIM, TCAM_FLOW_CAPACITY
from app.sdn.topology import SDNTopology
from app.sdn.traffic_generator import FlowRecord, TrafficGenerator


@dataclass
class StepMetrics:
    step: int
    action: int
    attack_type: str
    attack_intensity: float
    benign_burst: bool
    mitigation_rate: float
    benign_survival_rate: float
    false_positive_rate: float
    latency_ms: float
    tcam_ratio: float
    throughput_mbps: float
    dropped_attack_pps: float
    dropped_benign_pps: float
    reward: float
    reward_breakdown: Dict[str, float]


class SDNEnvironment:
    """Gymnasium-compatible SDN Security Simulation Environment."""

    state_dim: int = STATE_DIM
    action_dim: int = ACTION_DIM

    def __init__(self, episode_length: int = 120, seed: Optional[int] = None) -> None:
        self.episode_length = episode_length
        self.rng = np.random.default_rng(seed)
        self.topology = SDNTopology()
        self.traffic_gen = TrafficGenerator(seed=seed)
        self.analytics = RealtimeAnalyticsExtractor(window_size=5)

        self.current_step = 0
        self.prev_action = 0
        self.prev_drop_rate = 0.0
        self.prev_peak_util = 0.12

        self.scenario_mode = "MIXED"
        self.manual_attack_type = "NORMAL"
        self.manual_attack_intensity = 0.0
        self.manual_benign_burst = False

        # Dynamic schedule for MIXED episodes
        self._schedule: List[Tuple[int, int, str, float, bool]] = []
        self.last_analytics: Optional[AnalyticsSnapshot] = None
        self.last_metrics: Optional[StepMetrics] = None

    def set_manual_attack(
        self,
        attack_type: str = "NORMAL",
        intensity: float = 0.75,
        benign_burst: bool = False,
    ) -> None:
        self.scenario_mode = "MANUAL"
        self.manual_attack_type = attack_type
        self.manual_attack_intensity = float(np.clip(intensity, 0.0, 1.0)) if attack_type != "NORMAL" else 0.0
        self.manual_benign_burst = benign_burst

    def _build_mixed_schedule(self, fixed_attack: Optional[str] = None) -> None:
        self._schedule = []
        t = 0
        if fixed_attack and fixed_attack != "MIXED":
            # Warmup normal -> attack wave -> recovery normal -> second intense wave
            self._schedule.append((0, 12, "NORMAL", 0.0, False))
            self._schedule.append((12, 45, fixed_attack, float(self.rng.uniform(0.55, 0.90)), False))
            self._schedule.append((45, 62, "NORMAL", 0.0, True))
            self._schedule.append((62, 100, fixed_attack, float(self.rng.uniform(0.75, 1.0)), False))
            self._schedule.append((100, self.episode_length, "NORMAL", 0.0, False))
            return

        attack_choices = [a for a in ATTACK_TYPES if a != "NORMAL"]
        while t < self.episode_length:
            # Benign phase (sometimes with legitimate flash crowd)
            benign_dur = int(self.rng.integers(8, 16))
            burst = bool(self.rng.random() < 0.30)
            self._schedule.append((t, t + benign_dur, "NORMAL", 0.0, burst))
            t += benign_dur
            if t >= self.episode_length:
                break
            # Attack phase
            atk_dur = int(self.rng.integers(14, 26))
            atk = str(self.rng.choice(attack_choices))
            intensity = float(self.rng.uniform(0.50, 0.98))
            self._schedule.append((t, t + atk_dur, atk, intensity, False))
            t += atk_dur

    def _get_current_traffic_profile(self) -> Tuple[str, float, bool]:
        if self.scenario_mode == "MANUAL":
            return self.manual_attack_type, self.manual_attack_intensity, self.manual_benign_burst

        for start, end, atk, intensity, burst in self._schedule:
            if start <= self.current_step < end:
                return atk, intensity, burst
        return "NORMAL", 0.0, False

    def reset(
        self,
        seed: Optional[int] = None,
        scenario: str = "MIXED",
    ) -> Tuple[np.ndarray, Dict]:
        if seed is not None:
            self.rng = np.random.default_rng(seed)
            self.traffic_gen.seed(seed)

        self.scenario_mode = scenario
        self.current_step = 0
        self.prev_action = 0
        self.prev_drop_rate = 0.0
        self.prev_peak_util = 0.12
        self.topology.reset()
        self.analytics.reset()

        if scenario != "MANUAL":
            self._build_mixed_schedule(fixed_attack=None if scenario == "MIXED" else scenario)

        # Prime 3 warmup benign ticks so sliding window is populated cleanly
        for _ in range(3):
            flows = self.traffic_gen.generate_tick_flows("NORMAL", 0.0, False)
            snap = self.analytics.process_tick(flows, self.prev_peak_util, self.prev_drop_rate, self.prev_action)
            self.last_analytics = snap

        return self.last_analytics.state_vector.copy(), {
            "attack_type": "NORMAL",
            "attack_intensity": 0.0,
            "topology": self.topology.to_dict(),
        }

    def _apply_policy_effects(
        self,
        action: int,
        attack_type: str,
        attack_intensity: float,
        benign_pps: float,
        attack_pps: float,
        benign_mbps: float,
        attack_mbps: float,
    ) -> Tuple[float, float, float, float]:
        """
        Compute (mitigation_rate, benign_survival_rate, latency_ms, tcam_overhead)
        for a given OpenFlow policy action under current traffic conditions.
        """
        total_mbps = benign_mbps + attack_mbps
        has_attack = attack_type != "NORMAL" and attack_pps > 0

        # Base congestion degradation if left unmitigated
        congestion_ratio = max(0.0, (total_mbps - 95.0) / 110.0)
        congestion_drop = float(np.clip(congestion_ratio * 0.42, 0.0, 0.55))

        if action == 0:  # ALLOW_MONITOR
            mit_rate = 0.0 if has_attack else 1.0
            benign_surv = 1.0 - congestion_drop
            latency = 9.0 + 68.0 * congestion_ratio + (22.0 * attack_intensity if has_attack else 0.0)
            tcam_extra = 0

        elif action == 1:  # RATE_LIMIT_LOW (soft 60%)
            if has_attack:
                eff = {
                    "SYN_FLOOD": 0.44,
                    "UDP_AMPLIFICATION": 0.48,
                    "HTTP_FLOOD": 0.46,
                    "PORT_SCAN": 0.35,
                    "BOTNET_LATERAL": 0.40,
                    "SLOWLORIS_STEALTH": 0.30,
                }.get(attack_type, 0.42)
                mit_rate = eff
                benign_surv = max(0.75, 1.0 - max(0.0, congestion_drop * 0.55) - 0.01)
                latency = 10.5 + 34.0 * congestion_ratio
            else:
                mit_rate = 1.0
                benign_surv = 0.985
                latency = 10.5 + 12.0 * congestion_ratio
            tcam_extra = 35

        elif action == 2:  # RATE_LIMIT_HIGH (strict 25%)
            if has_attack:
                eff = {
                    "SYN_FLOOD": 0.72,
                    "UDP_AMPLIFICATION": 0.76,
                    "HTTP_FLOOD": 0.70,
                    "PORT_SCAN": 0.55,
                    "BOTNET_LATERAL": 0.62,
                    "SLOWLORIS_STEALTH": 0.52,
                }.get(attack_type, 0.68)
                mit_rate = eff
                benign_surv = max(0.84, 1.0 - max(0.0, congestion_drop * 0.25) - 0.025)
                latency = 11.5 + 18.0 * congestion_ratio
            else:
                mit_rate = 1.0
                benign_surv = 0.935  # Over-throttling benign burst hurts delivery
                latency = 13.0 + 10.0 * congestion_ratio
            tcam_extra = 65

        elif action == 3:  # REROUTE_CLEAN_PATH
            # Protects critical benign SLA during moderate attacks or benign flash crowds!
            mit_rate = 0.28 if has_attack else 1.0
            benign_surv = 0.992 - max(0.0, (congestion_drop - 0.28) * 0.45)
            latency = 10.0 + 11.0 * max(0.0, congestion_ratio - 0.25)
            tcam_extra = 50

        elif action == 4:  # QUARANTINE_SUSPECT
            if has_attack:
                eff = {
                    "SYN_FLOOD": 0.84,
                    "UDP_AMPLIFICATION": 0.85,
                    "HTTP_FLOOD": 0.88,
                    "PORT_SCAN": 0.92,
                    "BOTNET_LATERAL": 0.91,
                    "SLOWLORIS_STEALTH": 0.93,
                }.get(attack_type, 0.88)
                mit_rate = eff
                benign_surv = 0.968 - max(0.0, congestion_drop * 0.12)
                latency = 12.0 + 9.0 * congestion_ratio
            else:
                mit_rate = 1.0
                benign_surv = 0.89  # False positive quarantine during benign traffic
                latency = 15.0
            tcam_extra = 95

        else:  # 5: BLOCK_ATTACKER_SUBNET
            if has_attack:
                eff = {
                    "SYN_FLOOD": 0.95,
                    "UDP_AMPLIFICATION": 0.97,
                    "HTTP_FLOOD": 0.94,
                    "PORT_SCAN": 0.96,
                    "BOTNET_LATERAL": 0.92,
                    "SLOWLORIS_STEALTH": 0.91,
                }.get(attack_type, 0.94)
                mit_rate = eff
                # Spoofed SYN floods carry slightly higher false-positive collateral on shared prefixes
                fp_collateral = 0.045 if attack_type == "SYN_FLOOD" else 0.025
                benign_surv = 1.0 - fp_collateral
                latency = 10.2 + 6.0 * congestion_ratio
            else:
                mit_rate = 1.0
                benign_surv = 0.80  # Severe false positive blocking legitimate users!
                latency = 16.5
            tcam_extra = 120

        return (
            float(np.clip(mit_rate, 0.0, 1.0)),
            float(np.clip(benign_surv, 0.0, 1.0)),
            float(max(5.0, latency)),
            float(tcam_extra),
        )

    def step(self, action: int) -> Tuple[np.ndarray, float, bool, Dict]:
        action = int(np.clip(action, 0, self.action_dim - 1))
        self.current_step += 1

        attack_type, attack_intensity, benign_burst = self._get_current_traffic_profile()
        flows: List[FlowRecord] = self.traffic_gen.generate_tick_flows(
            attack_type=attack_type,
            attack_intensity=attack_intensity,
            benign_burst=benign_burst,
        )

        benign_pps = float(sum(f.packets for f in flows if not f.is_attack))
        attack_pps = float(sum(f.packets for f in flows if f.is_attack))
        benign_mbps = float(sum(f.bytes for f in flows if not f.is_attack) * 8 / 1_000_000.0)
        attack_mbps = float(sum(f.bytes for f in flows if f.is_attack) * 8 / 1_000_000.0)

        mit_rate, benign_surv, latency_ms, tcam_extra = self._apply_policy_effects(
            action=action,
            attack_type=attack_type,
            attack_intensity=attack_intensity,
            benign_pps=benign_pps,
            attack_pps=attack_pps,
            benign_mbps=benign_mbps,
            attack_mbps=attack_mbps,
        )

        dropped_attack_pps = attack_pps * mit_rate
        dropped_benign_pps = benign_pps * (1.0 - benign_surv)
        total_pps = max(1.0, benign_pps + attack_pps)
        drop_rate = float(np.clip((dropped_attack_pps + dropped_benign_pps) / total_pps, 0.0, 1.0))

        # Effective throughput successfully delivered
        delivered_mbps = benign_mbps * benign_surv + attack_mbps * (1.0 - mit_rate)

        topo_stats = self.topology.update_telemetry(
            benign_mbps=benign_mbps,
            attack_mbps=attack_mbps,
            attack_type=attack_type,
            active_flows=len(flows) * 5 + int(tcam_extra),
            action=action,
        )

        self.prev_peak_util = topo_stats["peak_link_utilization"]
        self.prev_drop_rate = drop_rate

        snap = self.analytics.process_tick(
            flows=flows,
            peak_link_util=self.prev_peak_util,
            packet_drop_rate=drop_rate,
            prev_action=action,
            tcam_active_flows_extra=int(tcam_extra),
        )
        self.last_analytics = snap

        tcam_ratio = float(np.clip(snap.active_flows / TCAM_FLOW_CAPACITY, 0.0, 1.0))
        has_attack = attack_type != "NORMAL" and attack_pps > 0
        fp_rate = float(1.0 - benign_surv)

        # Multi-objective reward calculation
        w = REWARD_WEIGHTS
        r_mit = w["mitigation"] * mit_rate if has_attack else 0.0
        r_ben = w["benign_delivery"] * benign_surv
        r_fp = -w["false_positive"] * fp_rate
        norm_lat = float(np.clip((latency_ms - 10.0) / 80.0, 0.0, 1.0))
        r_lat = -w["latency"] * norm_lat
        r_tcam = -w["tcam"] * max(0.0, tcam_ratio - 0.72)
        r_osc = -w["oscillation"] if action != self.prev_action else 0.0

        r_inaction = 0.0
        if has_attack and action == 0:
            r_inaction = -w["inaction_penalty"] * max(0.35, attack_intensity)

        r_clean = 0.0
        if not has_attack and action in (0, 3):
            r_clean = w["clean_bonus"] if action == 0 else w["clean_bonus"] * 0.55

        reward = float(r_mit + r_ben + r_fp + r_lat + r_tcam + r_osc + r_inaction + r_clean)

        reward_breakdown = {
            "mitigation": round(r_mit, 4),
            "benign_delivery": round(r_ben, 4),
            "false_positive": round(r_fp, 4),
            "latency": round(r_lat, 4),
            "tcam": round(r_tcam, 4),
            "oscillation": round(r_osc, 4),
            "inaction": round(r_inaction, 4),
            "clean_bonus": round(r_clean, 4),
            "total": round(reward, 4),
        }

        self.prev_action = action
        done = self.scenario_mode != "MANUAL" and self.current_step >= self.episode_length

        metrics = StepMetrics(
            step=self.current_step,
            action=action,
            attack_type=attack_type,
            attack_intensity=round(attack_intensity, 3),
            benign_burst=benign_burst,
            mitigation_rate=round(mit_rate, 4),
            benign_survival_rate=round(benign_surv, 4),
            false_positive_rate=round(fp_rate, 4),
            latency_ms=round(latency_ms, 2),
            tcam_ratio=round(tcam_ratio, 4),
            throughput_mbps=round(delivered_mbps, 2),
            dropped_attack_pps=round(dropped_attack_pps, 1),
            dropped_benign_pps=round(dropped_benign_pps, 1),
            reward=round(reward, 4),
            reward_breakdown=reward_breakdown,
        )
        self.last_metrics = metrics

        info = {
            "metrics": metrics,
            "analytics": snap,
            "topology": self.topology.to_dict(),
        }
        return snap.state_vector.copy(), reward, done, info
