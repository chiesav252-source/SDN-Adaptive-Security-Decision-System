from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.api.main import app
from app.config import ACTION_DIM, STATE_DIM
from app.rl.dqn_agent import DoubleDQNAgent
from app.rl.ppo_agent import PPOAgent
from app.sdn.simulator import SDNEnvironment


def test_sdn_environment_reset_and_step() -> None:
    env = SDNEnvironment(episode_length=30, seed=123)
    state, info = env.reset(seed=123, scenario="MIXED")
    assert state.shape == (STATE_DIM,)
    assert (state >= 0.0).all() and (state <= 1.0).all()
    assert "topology" in info

    for action in range(ACTION_DIM):
        next_state, reward, done, step_info = env.step(action)
        assert next_state.shape == (STATE_DIM,)
        assert isinstance(reward, float)
        assert isinstance(done, bool)
        assert "metrics" in step_info
        assert "analytics" in step_info


def test_attack_signatures_increase_anomaly_score() -> None:
    env = SDNEnvironment(episode_length=40, seed=77)
    env.reset(seed=77, scenario="MANUAL")
    env.set_manual_attack("NORMAL", intensity=0.0)
    for _ in range(4):
        _, _, _, normal_info = env.step(0)
    normal_score = normal_info["analytics"].anomaly_score

    env.set_manual_attack("SYN_FLOOD", intensity=0.95)
    for _ in range(5):
        _, _, _, atk_info = env.step(0)
    atk_score = atk_info["analytics"].anomaly_score
    assert atk_score > normal_score


def test_dqn_and_ppo_updates() -> None:
    env = SDNEnvironment(episode_length=40, seed=99)
    dqn = DoubleDQNAgent(batch_size=16, seed=99)
    ppo = PPOAgent(minibatch_size=8, seed=99)

    state, _ = env.reset(seed=99, scenario="MIXED")
    for _ in range(24):
        a_dqn = dqn.select_action(state, epsilon=0.2)
        ns, r, done, _ = env.step(a_dqn)
        dqn.store_transition(state, a_dqn, r, ns, done)
        state = ns
    loss_dqn = dqn.update()
    assert loss_dqn is not None and loss_dqn >= 0.0
    details_dqn = dqn.predict_with_details(state)
    assert len(details_dqn["q_values"]) == ACTION_DIM
    assert len(details_dqn["saliency"]) == STATE_DIM

    state, _ = env.reset(seed=101, scenario="MIXED")
    for _ in range(24):
        a_ppo, lp, val = ppo.select_action(state)
        ns, r, done, _ = env.step(a_ppo)
        ppo.store_transition(state, a_ppo, lp, r, val, done)
        state = ns
    loss_ppo = ppo.update(state, done)
    assert loss_ppo is not None
    details_ppo = ppo.predict_with_details(state)
    assert len(details_ppo["action_probs"]) == ACTION_DIM
    assert abs(sum(details_ppo["action_probs"]) - 1.0) < 1e-2


def test_fastapi_endpoints() -> None:
    client = TestClient(app)
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"

    state_res = client.get("/api/state")
    assert state_res.status_code == 200
    body = state_res.json()
    assert "metrics" in body and "dss" in body and "topology" in body

    atk_res = client.post(
        "/api/simulation/attack",
        json={"attack_type": "PORT_SCAN", "intensity": 0.85, "benign_burst": False, "scenario_mode": "MANUAL"},
    )
    assert atk_res.status_code == 200
    assert atk_res.json()["simulation"]["active_attack"] == "PORT_SCAN"

    cfg_res = client.post(
        "/api/simulation/config",
        json={"agent": "DQN", "decision_mode": "HUMAN_IN_THE_LOOP", "topology": "DATA_CENTER_SPINE_LEAF"},
    )
    assert cfg_res.status_code == 200
    assert cfg_res.json()["dss"]["agent"] == "DQN"
    assert cfg_res.json()["topology"]["id"] == "DATA_CENTER_SPINE_LEAF"

    for topo_id in (
        "ENTERPRISE_3TIER",
        "DATA_CENTER_SPINE_LEAF",
        "ISP_BACKBONE_WAN",
        "IOT_INDUSTRIAL_EDGE",
        "CAMPUS_NETWORK",
    ):
        t_res = client.post("/api/simulation/config", json={"topology": topo_id})
        assert t_res.status_code == 200
        assert t_res.json()["topology"]["id"] == topo_id
        assert len(t_res.json()["topology"]["nodes"]) >= 12
        assert len(t_res.json()["topology"]["links"]) >= 16

    cust_res = client.post(
        "/api/simulation/custom-topology",
        json={
            "name": "Partner State University",
            "zone_labels": ["PLDT/NREN", "Guest WiFi", "CCS Bldg", "Engg Hall", "Student Portal", "Registrar DB"],
            "link_capacity_mbps": 150.0,
        },
    )
    assert cust_res.status_code == 200
    assert cust_res.json()["topology"]["id"] == "CUSTOM_TOPOLOGY"
    assert cust_res.json()["topology"]["name"] == "Partner State University"
