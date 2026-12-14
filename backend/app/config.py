from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List

BASE_DIR = Path(__file__).resolve().parent.parent
CHECKPOINT_DIR = BASE_DIR / "checkpoints"
RESULTS_DIR = BASE_DIR / "results"
DOCS_FIGURES_DIR = BASE_DIR.parent / "docs" / "figures"

STATE_DIM = 12
ACTION_DIM = 6

FEATURE_NAMES: List[str] = [
    "norm_packet_rate",
    "norm_byte_rate",
    "syn_ack_ratio",
    "src_ip_entropy",
    "dst_port_entropy",
    "avg_packet_size",
    "active_flow_ratio",
    "avg_flow_duration",
    "link_utilization",
    "packet_drop_rate",
    "anomaly_score",
    "prev_mitigation_level",
]

FEATURE_LABELS: Dict[str, str] = {
    "norm_packet_rate": "Packet Rate (pps)",
    "norm_byte_rate": "Byte Throughput (Mbps)",
    "syn_ack_ratio": "TCP SYN/ACK Asymmetry",
    "src_ip_entropy": "Source IP Shannon Entropy",
    "dst_port_entropy": "Dest Port Shannon Entropy",
    "avg_packet_size": "Average Packet Size",
    "active_flow_ratio": "Switch TCAM Flow Occupancy",
    "avg_flow_duration": "Average Flow Duration",
    "link_utilization": "Peak Link Utilization",
    "packet_drop_rate": "Packet Drop Ratio",
    "anomaly_score": "EWMA Composite Anomaly Score",
    "prev_mitigation_level": "Active Mitigation Posture",
}


@dataclass(frozen=True)
class ActionSpec:
    id: int
    key: str
    label: str
    description: str
    risk_level: str
    requires_hitl: bool
    openflow_rule: str


ACTION_SPECS: List[ActionSpec] = [
    ActionSpec(
        id=0,
        key="ALLOW_MONITOR",
        label="Allow & Monitor",
        description="Standard OpenFlow forwarding with passive telemetry collection.",
        risk_level="LOW",
        requires_hitl=False,
        openflow_rule="table=0, priority=100, actions=NORMAL",
    ),
    ActionSpec(
        id=1,
        key="RATE_LIMIT_LOW",
        label="Rate-Limit (Soft 60%)",
        description="Apply soft OpenFlow meter band capping suspicious ingress flows to 60%.",
        risk_level="LOW",
        requires_hitl=False,
        openflow_rule="table=0, priority=200, meter=1(60%), actions=OUTPUT:PORT",
    ),
    ActionSpec(
        id=2,
        key="RATE_LIMIT_HIGH",
        label="Rate-Limit (Strict 25%)",
        description="Throttle high-volume anomalous flows to 25% bandwidth via meter policing.",
        risk_level="MEDIUM",
        requires_hitl=False,
        openflow_rule="table=0, priority=300, meter=2(25%), actions=OUTPUT:PORT",
    ),
    ActionSpec(
        id=3,
        key="REROUTE_CLEAN_PATH",
        label="Reroute Clean Path",
        description="Steer critical benign flows onto backup core-2 clean path to bypass congestion.",
        risk_level="LOW",
        requires_hitl=False,
        openflow_rule="table=0, priority=350, ip_dscp=46, actions=GROUP:CLEAN_PATH_2",
    ),
    ActionSpec(
        id=4,
        key="QUARANTINE_SUSPECT",
        label="Quarantine Suspect Flows",
        description="Redirect anomalous flows to deep-packet scrubbing/quarantine sink.",
        risk_level="HIGH",
        requires_hitl=True,
        openflow_rule="table=0, priority=450, match=suspect_5tuple, actions=OUTPUT:SCRUBBER",
    ),
    ActionSpec(
        id=5,
        key="BLOCK_ATTACKER_SUBNET",
        label="Block Attacker Subnet",
        description="Install hard OpenFlow DROP rules against top offending source prefixes.",
        risk_level="CRITICAL",
        requires_hitl=True,
        openflow_rule="table=0, priority=500, nw_src=offending_prefix, actions=DROP",
    ),
]

ATTACK_TYPES: List[str] = [
    "NORMAL",
    "SYN_FLOOD",
    "UDP_AMPLIFICATION",
    "HTTP_FLOOD",
    "PORT_SCAN",
    "BOTNET_LATERAL",
    "SLOWLORIS_STEALTH",
]

# Normalization ceilings for state space
MAX_PPS_CAPACITY = 25000.0
MAX_BPS_CAPACITY = 180_000_000.0  # 180 Mbps aggregate monitored fabric
TCAM_FLOW_CAPACITY = 4000.0
BASE_LINK_CAPACITY_MBPS = 100.0

# Reward weights
REWARD_WEIGHTS = {
    "mitigation": 2.0,
    "benign_delivery": 1.5,
    "false_positive": 3.0,
    "latency": 0.6,
    "tcam": 0.8,
    "oscillation": 0.05,
    "inaction_penalty": 1.5,
    "clean_bonus": 0.45,
}
