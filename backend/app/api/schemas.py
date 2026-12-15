from __future__ import annotations

from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class SimulationControlRequest(BaseModel):
    command: Literal["start", "pause", "reset", "step"]


class AttackInjectionRequest(BaseModel):
    attack_type: Literal[
        "NORMAL",
        "SYN_FLOOD",
        "UDP_AMPLIFICATION",
        "HTTP_FLOOD",
        "PORT_SCAN",
        "BOTNET_LATERAL",
        "SLOWLORIS_STEALTH",
    ] = "NORMAL"
    intensity: float = Field(default=0.8, ge=0.0, le=1.0)
    benign_burst: bool = False
    scenario_mode: Literal["MANUAL", "MIXED"] = "MANUAL"


class ConfigUpdateRequest(BaseModel):
    agent: Optional[Literal["DQN", "PPO", "RULE_BASELINE", "STATIC"]] = None
    decision_mode: Optional[Literal["AUTO_RL", "HUMAN_IN_THE_LOOP"]] = None
    topology: Optional[
        Literal[
            "ENTERPRISE_3TIER",
            "DATA_CENTER_SPINE_LEAF",
            "ISP_BACKBONE_WAN",
            "IOT_INDUSTRIAL_EDGE",
            "CAMPUS_NETWORK",
        ]
    ] = None
    tick_interval_ms: Optional[int] = Field(default=None, ge=250, le=5000)


class DSSDecisionRequest(BaseModel):
    approved: bool = True
    action_id: Optional[int] = Field(default=None, ge=0, le=5)
    note: str = ""


class CustomTopologyRequest(BaseModel):
    name: str = Field(default="Custom University Campus", min_length=2, max_length=60)
    description: str = ""
    tier_labels: Optional[List[str]] = Field(default=None, min_length=4, max_length=4)
    dist_labels: Optional[List[str]] = Field(default=None, min_length=3, max_length=3)
    edge_labels: Optional[List[str]] = Field(default=None, min_length=3, max_length=3)
    zone_labels: Optional[List[str]] = Field(default=None, min_length=6, max_length=6)
    link_capacity_mbps: float = Field(default=100.0, ge=20.0, le=1000.0)
