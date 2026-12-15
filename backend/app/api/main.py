from __future__ import annotations

import asyncio
import json
import os
from collections import deque
from contextlib import asynccontextmanager
from typing import Deque, Dict, List, Set

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.api.schemas import (
    AttackInjectionRequest,
    ConfigUpdateRequest,
    CustomTopologyRequest,
    DSSDecisionRequest,
    SimulationControlRequest,
)
from app.config import ACTION_SPECS, ATTACK_TYPES, CHECKPOINT_DIR, RESULTS_DIR
from app.rl.baselines import StaticAllowPolicy, ThresholdRulePolicy
from app.rl.dqn_agent import DoubleDQNAgent
from app.rl.dss_explainer import DSSDecisionSupport
from app.rl.ppo_agent import PPOAgent
from app.sdn.simulator import SDNEnvironment
from app.sdn.topology import TOPOLOGY_PRESETS


class SimulationService:
    """Coordinates live SDN simulation, RL inference, DSS state, and WebSocket broadcasts."""

    def __init__(self) -> None:
        self.env = SDNEnvironment(episode_length=240, seed=42)
        self.dqn = DoubleDQNAgent()
        self.ppo = PPOAgent()
        self.rule_baseline = ThresholdRulePolicy()
        self.static_baseline = StaticAllowPolicy()

        self.dqn.load(CHECKPOINT_DIR / "dqn_sdn.pt")
        self.ppo.load(CHECKPOINT_DIR / "ppo_sdn.pt")

        self.agents = {
            "PPO": self.ppo,
            "DQN": self.dqn,
            "RULE_BASELINE": self.rule_baseline,
            "STATIC": self.static_baseline,
        }

        self.active_agent_name: str = "DQN"
        self.decision_mode: str = "AUTO_RL"
        self.running: bool = True
        self.tick_interval_s: float = 1.0

        self.dss = DSSDecisionSupport()
        self.history: Deque[Dict] = deque(maxlen=60)
        self.cumulative_reward: float = 0.0
        self.clients: Set[WebSocket] = set()

        self.current_state, _ = self.env.reset(seed=42, scenario="MANUAL")
        self.latest_payload: Dict = self._build_initial_payload()

    def _build_initial_payload(self) -> Dict:
        return self.step_once()

    def reset(self, scenario: str = "MANUAL") -> Dict:
        self.current_state, _ = self.env.reset(seed=42, scenario=scenario)
        self.dss.reset()
        self.history.clear()
        self.cumulative_reward = 0.0
        self.latest_payload = self.step_once()
        return self.latest_payload

    def set_topology(self, topology_id: str) -> None:
        self.env.topology.set_topology(topology_id)
        self.env.topology.reset()

    def step_once(self) -> Dict:
        agent = self.agents[self.active_agent_name]
        prediction = agent.predict_with_details(self.current_state)

        # Preliminary snapshot before stepping uses last_analytics for DSS explanation
        pre_analytics = self.env.last_analytics
        step_num = self.env.current_step + 1

        dss_info = self.dss.evaluate_step(
            step=step_num,
            agent_name=self.active_agent_name,
            decision_mode=self.decision_mode,
            state=self.current_state,
            prediction=prediction,
            analytics=pre_analytics,
        )

        enforced_action = int(dss_info["enforced_action"])
        next_state, reward, done, info = self.env.step(enforced_action)
        self.current_state = next_state
        self.cumulative_reward = round(self.cumulative_reward + reward, 3)

        if done:
            self.current_state, _ = self.env.reset(scenario=self.env.scenario_mode)

        metrics = info["metrics"]
        snap = info["analytics"]

        history_point = {
            "step": metrics.step,
            "benign_pps": round(snap.benign_pps, 1),
            "attack_pps": round(snap.attack_pps, 1),
            "throughput_mbps": metrics.throughput_mbps,
            "anomaly_score": snap.anomaly_score,
            "src_ip_entropy": snap.src_ip_entropy,
            "dst_port_entropy": snap.dst_port_entropy,
            "mitigation_rate": round(metrics.mitigation_rate * 100.0, 1),
            "benign_survival_rate": round(metrics.benign_survival_rate * 100.0, 1),
            "latency_ms": metrics.latency_ms,
            "tcam_ratio": round(metrics.tcam_ratio * 100.0, 1),
            "reward": metrics.reward,
            "action": enforced_action,
        }
        self.history.append(history_point)

        payload = {
            "simulation": {
                "running": self.running,
                "step": metrics.step,
                "scenario_mode": self.env.scenario_mode,
                "topology_id": self.env.topology.topology_id,
                "available_topologies": TOPOLOGY_PRESETS,
                "active_attack": metrics.attack_type,
                "attack_intensity": metrics.attack_intensity,
                "benign_burst": metrics.benign_burst,
                "tick_interval_ms": int(self.tick_interval_s * 1000),
                "cumulative_reward": self.cumulative_reward,
                "checkpoints_loaded": {
                    "DQN": self.dqn.is_trained,
                    "PPO": self.ppo.is_trained,
                },
            },
            "metrics": {
                "packet_rate": round(snap.packet_rate, 1),
                "byte_rate_mbps": snap.byte_rate_mbps,
                "benign_pps": round(snap.benign_pps, 1),
                "attack_pps": round(snap.attack_pps, 1),
                "throughput_mbps": metrics.throughput_mbps,
                "mitigation_rate": round(metrics.mitigation_rate * 100.0, 1),
                "benign_survival_rate": round(metrics.benign_survival_rate * 100.0, 1),
                "false_positive_rate": round(metrics.false_positive_rate * 100.0, 1),
                "latency_ms": metrics.latency_ms,
                "tcam_ratio": round(metrics.tcam_ratio * 100.0, 1),
                "dropped_attack_pps": metrics.dropped_attack_pps,
                "dropped_benign_pps": metrics.dropped_benign_pps,
                "reward": metrics.reward,
                "reward_breakdown": metrics.reward_breakdown,
            },
            "analytics": {
                "anomaly_score": snap.anomaly_score,
                "ewma_zscore": snap.ewma_zscore,
                "syn_ack_ratio": snap.syn_ack_ratio,
                "src_ip_entropy": snap.src_ip_entropy,
                "dst_port_entropy": snap.dst_port_entropy,
                "avg_packet_size": snap.avg_packet_size,
                "active_flows": snap.active_flows,
                "avg_flow_duration": snap.avg_flow_duration,
                "suspected_vector": snap.suspected_vector,
                "top_offenders": snap.top_offenders,
            },
            "dss": dss_info,
            "topology": info["topology"],
            "history": list(self.history),
        }
        self.latest_payload = payload
        return payload

    async def broadcast(self, payload: Dict) -> None:
        if not self.clients:
            return
        msg = json.dumps(payload)
        dead: List[WebSocket] = []
        for ws in list(self.clients):
            try:
                await ws.send_text(msg)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.clients.discard(ws)


service = SimulationService()


async def _simulation_loop() -> None:
    while True:
        if service.running:
            payload = service.step_once()
            await service.broadcast(payload)
        await asyncio.sleep(service.tick_interval_s)


@asynccontextmanager
async def lifespan(_: FastAPI):
    task = asyncio.create_task(_simulation_loop())
    try:
        yield
    finally:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass


app = FastAPI(
    title="Adaptive SDN Security DSS API",
    version="1.0.0",
    description="Real-Time Network Analytics & Reinforcement Learning Decision Support System for SDN",
    lifespan=lifespan,
)

_allowed_origins_env = os.getenv("ALLOWED_ORIGINS", "*").strip()
_allowed_origins = ["*"] if _allowed_origins_env == "*" else [o.strip() for o in _allowed_origins_env.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=_allowed_origins != ["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> Dict:
    return {
        "status": "ok",
        "active_agent": service.active_agent_name,
        "decision_mode": service.decision_mode,
        "active_topology": service.env.topology.topology_id,
        "available_topologies": TOPOLOGY_PRESETS,
        "checkpoints_loaded": {
            "DQN": service.dqn.is_trained,
            "PPO": service.ppo.is_trained,
        },
        "available_actions": [
            {"id": a.id, "key": a.key, "label": a.label, "risk_level": a.risk_level}
            for a in ACTION_SPECS
        ],
        "attack_types": ATTACK_TYPES,
    }


@app.get("/api/state")
def get_state() -> Dict:
    return service.latest_payload


@app.post("/api/simulation/control")
async def control_simulation(req: SimulationControlRequest) -> Dict:
    if req.command == "start":
        service.running = True
    elif req.command == "pause":
        service.running = False
    elif req.command == "reset":
        service.reset(scenario=service.env.scenario_mode)
    elif req.command == "step":
        service.step_once()

    service.latest_payload["simulation"]["running"] = service.running
    await service.broadcast(service.latest_payload)
    return service.latest_payload


@app.post("/api/simulation/attack")
async def inject_attack(req: AttackInjectionRequest) -> Dict:
    if req.scenario_mode == "MIXED":
        service.env.reset(scenario="MIXED")
    else:
        service.env.set_manual_attack(
            attack_type=req.attack_type,
            intensity=req.intensity,
            benign_burst=req.benign_burst,
        )
    payload = service.step_once()
    await service.broadcast(payload)
    return payload


@app.post("/api/simulation/config")
async def update_config(req: ConfigUpdateRequest) -> Dict:
    if req.agent is not None:
        service.active_agent_name = req.agent
    if req.decision_mode is not None:
        service.decision_mode = req.decision_mode
    if req.topology is not None:
        service.set_topology(req.topology)
    if req.tick_interval_ms is not None:
        service.tick_interval_s = req.tick_interval_ms / 1000.0

    payload = service.step_once()
    await service.broadcast(payload)
    return payload


@app.post("/api/simulation/custom-topology")
async def set_custom_topology(req: CustomTopologyRequest) -> Dict:
    service.env.topology.set_custom_topology(
        name=req.name,
        description=req.description,
        tier_labels=req.tier_labels,
        dist_labels=req.dist_labels,
        edge_labels=req.edge_labels,
        zone_labels=req.zone_labels,
        link_capacity_mbps=req.link_capacity_mbps,
    )
    service.env.topology.reset()
    payload = service.step_once()
    await service.broadcast(payload)
    return payload


@app.post("/api/dss/decision")
async def apply_dss_decision(req: DSSDecisionRequest) -> Dict:
    entry = service.dss.apply_operator_decision(
        approved=req.approved,
        action_id=req.action_id,
        note=req.note,
    )
    payload = service.step_once()
    await service.broadcast(payload)
    return {"decision": entry, "state": payload}


@app.get("/api/evaluation")
def get_evaluation() -> Dict:
    summary_path = RESULTS_DIR / "evaluation_summary.json"
    if not summary_path.exists():
        return {
            "available": False,
            "message": "Run experiments/train_and_evaluate.py to generate benchmark results.",
        }
    with summary_path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    data["available"] = True
    return data


@app.websocket("/ws/telemetry")
async def telemetry_ws(websocket: WebSocket) -> None:
    await websocket.accept()
    service.clients.add(websocket)
    try:
        await websocket.send_text(json.dumps(service.latest_payload))
        while True:
            # Keep connection alive; handle optional ping messages from client
            await websocket.receive_text()
    except WebSocketDisconnect:
        service.clients.discard(websocket)
    except Exception:
        service.clients.discard(websocket)
