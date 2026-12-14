from __future__ import annotations

from collections import deque
from pathlib import Path
from typing import Deque, Dict, List, Optional, Tuple

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

from app.config import ACTION_DIM, STATE_DIM


class QNetwork(nn.Module):
    def __init__(self, state_dim: int = STATE_DIM, action_dim: int = ACTION_DIM) -> None:
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(state_dim, 128),
            nn.ReLU(),
            nn.LayerNorm(128),
            nn.Linear(128, 128),
            nn.ReLU(),
            nn.Linear(128, action_dim),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)


class ReplayBuffer:
    def __init__(self, capacity: int = 30000) -> None:
        self.buffer: Deque[Tuple[np.ndarray, int, float, np.ndarray, bool]] = deque(maxlen=capacity)

    def push(
        self,
        state: np.ndarray,
        action: int,
        reward: float,
        next_state: np.ndarray,
        done: bool,
    ) -> None:
        self.buffer.append((state.copy(), int(action), float(reward), next_state.copy(), bool(done)))

    def sample(self, batch_size: int, rng: np.random.Generator):
        idxs = rng.choice(len(self.buffer), size=batch_size, replace=False)
        batch = [self.buffer[i] for i in idxs]
        states, actions, rewards, next_states, dones = zip(*batch)
        return (
            np.asarray(states, dtype=np.float32),
            np.asarray(actions, dtype=np.int64),
            np.asarray(rewards, dtype=np.float32),
            np.asarray(next_states, dtype=np.float32),
            np.asarray(dones, dtype=np.float32),
        )

    def __len__(self) -> int:
        return len(self.buffer)


class DoubleDQNAgent:
    """Double Deep Q-Network agent with soft target updates and gradient saliency."""

    name = "DQN"

    def __init__(
        self,
        state_dim: int = STATE_DIM,
        action_dim: int = ACTION_DIM,
        lr: float = 1e-3,
        gamma: float = 0.95,
        tau: float = 0.015,
        batch_size: int = 64,
        buffer_capacity: int = 30000,
        seed: Optional[int] = 42,
    ) -> None:
        self.state_dim = state_dim
        self.action_dim = action_dim
        self.gamma = gamma
        self.tau = tau
        self.batch_size = batch_size
        self.rng = np.random.default_rng(seed)

        if seed is not None:
            torch.manual_seed(seed)

        self.device = torch.device("cpu")
        self.q_net = QNetwork(state_dim, action_dim).to(self.device)
        self.target_net = QNetwork(state_dim, action_dim).to(self.device)
        self.target_net.load_state_dict(self.q_net.state_dict())
        self.target_net.eval()

        self.optimizer = torch.optim.Adam(self.q_net.parameters(), lr=lr)
        self.replay_buffer = ReplayBuffer(capacity=buffer_capacity)
        self.is_trained = False

    def select_action(self, state: np.ndarray, epsilon: float = 0.0) -> int:
        if epsilon > 0.0 and self.rng.random() < epsilon:
            return int(self.rng.integers(0, self.action_dim))
        with torch.no_grad():
            s_t = torch.tensor(state, dtype=torch.float32, device=self.device).unsqueeze(0)
            q_vals = self.q_net(s_t)
            return int(torch.argmax(q_vals, dim=-1).item())

    def store_transition(
        self,
        state: np.ndarray,
        action: int,
        reward: float,
        next_state: np.ndarray,
        done: bool,
    ) -> None:
        self.replay_buffer.push(state, action, reward, next_state, done)

    def update(self) -> Optional[float]:
        if len(self.replay_buffer) < self.batch_size:
            return None

        states, actions, rewards, next_states, dones = self.replay_buffer.sample(self.batch_size, self.rng)
        s_t = torch.tensor(states, dtype=torch.float32, device=self.device)
        a_t = torch.tensor(actions, dtype=torch.int64, device=self.device).unsqueeze(1)
        r_t = torch.tensor(rewards, dtype=torch.float32, device=self.device).unsqueeze(1)
        ns_t = torch.tensor(next_states, dtype=torch.float32, device=self.device)
        d_t = torch.tensor(dones, dtype=torch.float32, device=self.device).unsqueeze(1)

        q_values = self.q_net(s_t).gather(1, a_t)

        with torch.no_grad():
            best_next_actions = self.q_net(ns_t).argmax(dim=1, keepdim=True)
            next_q = self.target_net(ns_t).gather(1, best_next_actions)
            targets = r_t + self.gamma * next_q * (1.0 - d_t)

        loss = F.smooth_l1_loss(q_values, targets)
        self.optimizer.zero_grad()
        loss.backward()
        nn.utils.clip_grad_norm_(self.q_net.parameters(), 5.0)
        self.optimizer.step()

        # Soft Polyak update
        with torch.no_grad():
            for param, target_param in zip(self.q_net.parameters(), self.target_net.parameters()):
                target_param.data.copy_(self.tau * param.data + (1.0 - self.tau) * target_param.data)

        self.is_trained = True
        return float(loss.item())

    def predict_with_details(self, state: np.ndarray) -> Dict:
        """Returns greedy action, Q-values, softmax confidence, and input-gradient feature saliency."""
        s_t = torch.tensor(state, dtype=torch.float32, device=self.device).unsqueeze(0)
        s_t.requires_grad_(True)

        q_vals = self.q_net(s_t)
        action = int(torch.argmax(q_vals, dim=-1).item())
        chosen_q = q_vals[0, action]

        self.q_net.zero_grad()
        chosen_q.backward()
        saliency = s_t.grad.detach().abs().squeeze(0).numpy()
        saliency_sum = float(np.sum(saliency))
        if saliency_sum > 1e-8:
            saliency = saliency / saliency_sum
        else:
            saliency = np.ones_like(saliency) / len(saliency)

        with torch.no_grad():
            q_np = q_vals.squeeze(0).detach().numpy()
            probs = F.softmax(q_vals.squeeze(0) * 2.5, dim=-1).detach().numpy()

        return {
            "action": action,
            "q_values": [round(float(v), 4) for v in q_np],
            "action_probs": [round(float(p), 4) for p in probs],
            "confidence": round(float(probs[action]), 4),
            "saliency": [round(float(v), 4) for v in saliency],
        }

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        torch.save(
            {
                "q_net": self.q_net.state_dict(),
                "target_net": self.target_net.state_dict(),
                "is_trained": self.is_trained,
            },
            path,
        )

    def load(self, path: Path) -> bool:
        if not path.exists():
            return False
        ckpt = torch.load(path, map_location=self.device, weights_only=True)
        self.q_net.load_state_dict(ckpt["q_net"])
        self.target_net.load_state_dict(ckpt["target_net"])
        self.is_trained = bool(ckpt.get("is_trained", True))
        return True
