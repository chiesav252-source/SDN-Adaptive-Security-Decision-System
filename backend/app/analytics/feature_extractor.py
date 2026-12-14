from __future__ import annotations

from collections import Counter, deque
from dataclasses import dataclass
from typing import Deque, Dict, List

import numpy as np

from app.config import MAX_BPS_CAPACITY, MAX_PPS_CAPACITY, TCAM_FLOW_CAPACITY
from app.sdn.traffic_generator import FlowRecord


@dataclass
class AnalyticsSnapshot:
    packet_rate: float
    byte_rate_mbps: float
    benign_pps: float
    attack_pps: float
    syn_ack_ratio: float
    src_ip_entropy: float
    dst_port_entropy: float
    avg_packet_size: float
    active_flows: int
    avg_flow_duration: float
    anomaly_score: float
    ewma_zscore: float
    suspected_vector: str
    top_offenders: List[str]
    state_vector: np.ndarray


def _normalized_shannon_entropy(counts: Counter) -> float:
    total = sum(counts.values())
    if total <= 0 or len(counts) <= 1:
        return 0.0
    probs = np.array(list(counts.values()), dtype=np.float64) / float(total)
    entropy = -np.sum(probs * np.log2(probs + 1e-12))
    max_entropy = np.log2(len(counts))
    return float(np.clip(entropy / max(max_entropy, 1e-6), 0.0, 1.0))


def _raw_shannon_entropy(counts: Counter) -> float:
    total = sum(counts.values())
    if total <= 0:
        return 0.0
    probs = np.array(list(counts.values()), dtype=np.float64) / float(total)
    return float(-np.sum(probs * np.log2(probs + 1e-12)))


class RealtimeAnalyticsExtractor:
    """Sliding-window streaming network analytics & EWMA anomaly scorer."""

    def __init__(self, window_size: int = 5) -> None:
        self.window_size = window_size
        self.flow_window: Deque[List[FlowRecord]] = deque(maxlen=window_size)
        # Baseline EWMA stats calibrated for normal traffic
        self.ewma_alpha = 0.08
        self.baseline_means = {
            "pps": 2300.0,
            "bps": 16_000_000.0,
            "syn_ack": 0.12,
            "src_ent": 4.9,
            "dst_ent": 2.0,
            "flows": 180.0,
        }
        self.baseline_stds = {
            "pps": 700.0,
            "bps": 6_000_000.0,
            "syn_ack": 0.08,
            "src_ent": 0.55,
            "dst_ent": 0.45,
            "flows": 55.0,
        }
        self._means = dict(self.baseline_means)
        self._vars = {k: v ** 2 for k, v in self.baseline_stds.items()}

    def reset(self) -> None:
        self.flow_window.clear()
        self._means = dict(self.baseline_means)
        self._vars = {k: v ** 2 for k, v in self.baseline_stds.items()}

    def process_tick(
        self,
        flows: List[FlowRecord],
        peak_link_util: float,
        packet_drop_rate: float,
        prev_action: int,
        tcam_active_flows_extra: int = 0,
    ) -> AnalyticsSnapshot:
        self.flow_window.append(flows)

        # Latest tick traffic metrics
        total_pkts = sum(f.packets for f in flows)
        total_bytes = sum(f.bytes for f in flows)
        benign_pkts = sum(f.packets for f in flows if not f.is_attack)
        attack_pkts = sum(f.packets for f in flows if f.is_attack)

        # Sliding-window structural & entropy metrics
        window_flows = [f for tick in self.flow_window for f in tick]
        src_counts: Counter = Counter()
        dst_port_counts: Counter = Counter()
        total_syn = 0
        total_ack = 0
        total_dur = 0.0
        offender_pkts: Counter = Counter()

        for f in window_flows:
            src_counts[f.src_ip] += f.packets
            dst_port_counts[f.dst_port] += 1
            total_syn += f.syn_count
            total_ack += f.ack_count
            total_dur += f.duration_s
            if f.is_attack:
                offender_pkts[f.src_ip] += f.packets

        n_window_flows = max(1, len(window_flows))
        avg_flow_duration = total_dur / n_window_flows
        avg_pkt_size = total_bytes / max(1, total_pkts)

        raw_syn_ack = total_syn / max(1, total_ack)
        syn_ack_norm = float(1.0 / (1.0 + np.exp(-(np.log1p(raw_syn_ack) - 0.85))))
        if raw_syn_ack < 0.25:
            syn_ack_norm = float(np.clip(raw_syn_ack * 0.7, 0.0, 0.35))

        raw_src_ent = _raw_shannon_entropy(src_counts)
        raw_dst_ent = _raw_shannon_entropy(dst_port_counts)
        src_ent_norm = float(np.clip(raw_src_ent / 8.0, 0.0, 1.0))
        dst_ent_norm = float(np.clip(raw_dst_ent / 7.5, 0.0, 1.0))

        # Active flow count scales with window flow entries + slowloris/persistent connection multiplier
        persistent_bonus = sum(12 for f in flows if f.duration_s > 15.0)
        active_flows = len(window_flows) + persistent_bonus + tcam_active_flows_extra

        bps = float(total_bytes * 8)
        pps = float(total_pkts)

        current_obs = {
            "pps": pps,
            "bps": bps,
            "syn_ack": float(np.clip(raw_syn_ack, 0.0, 5.0)),
            "src_ent": raw_src_ent,
            "dst_ent": raw_dst_ent,
            "flows": float(active_flows),
        }

        # Z-score against EWMA baseline
        z_scores = {}
        for k, val in current_obs.items():
            std = max(np.sqrt(self._vars[k]), self.baseline_stds[k] * 0.5)
            z_scores[k] = abs(val - self._means[k]) / std

        composite_z = (
            0.22 * min(6.0, z_scores["pps"])
            + 0.18 * min(6.0, z_scores["bps"])
            + 0.22 * min(6.0, z_scores["syn_ack"])
            + 0.14 * min(6.0, z_scores["src_ent"])
            + 0.14 * min(6.0, z_scores["dst_ent"])
            + 0.10 * min(6.0, z_scores["flows"])
        )
        anomaly_score = float(1.0 / (1.0 + np.exp(-(composite_z - 1.55) * 1.45)))

        # Adapt EWMA baseline only when traffic looks benign to avoid poisoning baseline during attacks
        if anomaly_score < 0.38:
            for k, val in current_obs.items():
                diff = val - self._means[k]
                self._means[k] += self.ewma_alpha * diff
                self._vars[k] = (1 - self.ewma_alpha) * self._vars[k] + self.ewma_alpha * (diff ** 2)

        # Heuristic attack-vector hint for SOC explainability (not leaked to RL policy!)
        suspected = "NORMAL"
        if anomaly_score >= 0.42:
            if syn_ack_norm > 0.62 and src_ent_norm > 0.72:
                suspected = "SYN_FLOOD"
            elif dst_ent_norm > 0.58 and avg_pkt_size < 180:
                suspected = "PORT_SCAN"
            elif avg_flow_duration > 11.0 and active_flows > 480:
                suspected = "SLOWLORIS_STEALTH"
            elif bps > 65_000_000 and avg_pkt_size > 850:
                suspected = "UDP_AMPLIFICATION"
            elif pps > 5200 and syn_ack_norm < 0.55:
                suspected = "HTTP_FLOOD"
            else:
                suspected = "BOTNET_LATERAL"

        state = np.array(
            [
                np.clip(pps / MAX_PPS_CAPACITY, 0.0, 1.0),
                np.clip(bps / MAX_BPS_CAPACITY, 0.0, 1.0),
                np.clip(syn_ack_norm, 0.0, 1.0),
                src_ent_norm,
                dst_ent_norm,
                np.clip(avg_pkt_size / 1500.0, 0.0, 1.0),
                np.clip(active_flows / TCAM_FLOW_CAPACITY, 0.0, 1.0),
                np.clip(avg_flow_duration / 30.0, 0.0, 1.0),
                np.clip(peak_link_util, 0.0, 1.0),
                np.clip(packet_drop_rate, 0.0, 1.0),
                anomaly_score,
                float(prev_action) / 5.0,
            ],
            dtype=np.float32,
        )

        top_offenders = [ip for ip, _ in offender_pkts.most_common(4)]
        if not top_offenders and anomaly_score > 0.5:
            top_offenders = [ip for ip, _ in src_counts.most_common(3)]

        return AnalyticsSnapshot(
            packet_rate=pps,
            byte_rate_mbps=round(bps / 1_000_000.0, 2),
            benign_pps=float(benign_pkts),
            attack_pps=float(attack_pkts),
            syn_ack_ratio=round(float(raw_syn_ack), 3),
            src_ip_entropy=round(raw_src_ent, 3),
            dst_port_entropy=round(raw_dst_ent, 3),
            avg_packet_size=round(float(avg_pkt_size), 1),
            active_flows=int(active_flows),
            avg_flow_duration=round(float(avg_flow_duration), 2),
            anomaly_score=round(anomaly_score, 4),
            ewma_zscore=round(float(composite_z), 3),
            suspected_vector=suspected,
            top_offenders=top_offenders,
            state_vector=state,
        )
