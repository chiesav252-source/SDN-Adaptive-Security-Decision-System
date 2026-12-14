from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.distributions import Categorical

from app.config import ACTION_DIM, STATE_DIM


class ActorCriticNetwork(nn.Module):
    def __init__(self, state_dim: int = STATE_DIM, action_dim: int = ACTION_DIM) -> None:
        super().__init__()
        self.actor = nn.Sequential(
            nn.Linear(state_dim, 128),
            nn.Tanh(),
            nn.Linear(128, 128),
            nn.Tanh(),
            nn.Linear(128, action_dim),
        )
        self.critic = nn.Sequential(
            nn.Linear(state_dim, 128),
            nn.Tanh(),
            nn.Linear(128, 128),
            nn.Tanh(),
            nn.Linear(128, 1),
        )

    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        return self.actor(x), self.critic(x)


class PPOAgent:
    """Proximal Policy Optimization (PPO-Clip) with Generalized Advantage Estimation (GAE)."""

    name = "PPO"

    def __init__(
        self,
        state_dim: int = STATE_DIM,
        action_dim: int = ACTION_DIM,
        lr: float = 3e-4,
        gamma: float = 0.95,
        gae_lambda: float = 0.95,
        clip_eps: float = 0.2,
        entropy_coef: float = 0.015,
        value_coef: float = 0.5,
        update_epochs: int = 4,
        minibatch_size: int = 64,
        seed: Optional[int] = 42,
    ) -> None:
        self.state_dim = state_dim
        self.action_dim = action_dim
        self.gamma = gamma
        self.gae_lambda = gae_lambda
        self.clip_eps = clip_eps
        self.entropy_coef = entropy_coef
        self.value_coef = value_coef
        self.update_epochs = update_epochs
        self.minibatch_size = minibatch_size
        self.rng = np.random.default_rng(seed)

        if seed is not None:
            torch.manual_seed(seed)

        self.device = torch.device("cpu")
        self.ac = ActorCriticNetwork(state_dim, action_dim).to(self.device)
        self.optimizer = torch.optim.Adam(self.ac.parameters(), lr=lr)
        self.is_trained = False

        # Rollout storage
        self.states: List[np.ndarray] = []
        self.actions: List[int] = []
        self.log_probs: List[float] = []
        self.rewards: List[float] = []
        self.values: List[float] = []
        self.dones: List[bool] = []

    def select_action(self, state: np.ndarray, deterministic: bool = False) -> Tuple[int, float, float]:
        with torch.no_grad():
            s_t = torch.tensor(state, dtype=torch.float32, device=self.device).unsqueeze(0)
            logits, value = self.ac(s_t)
            dist = Categorical(logits=logits)
            if deterministic:
                action = int(torch.argmax(logits, dim=-1).item())
            else:
                action = int(dist.sample().item())
            log_prob = float(dist.log_prob(torch.tensor(action, device=self.device)).item())
            return action, log_prob, float(value.item())

    def store_transition(
        self,
        state: np.ndarray,
        action: int,
        log_prob: float,
        reward: float,
        value: float,
        done: bool,
    ) -> None:
        self.states.append(state.copy())
        self.actions.append(int(action))
        self.log_probs.append(float(log_prob))
        self.rewards.append(float(reward))
        self.values.append(float(value))
        self.dones.append(bool(done))

    def clear_buffer(self) -> None:
        self.states.clear()
        self.actions.clear()
        self.log_probs.clear()
        self.rewards.clear()
        self.values.clear()
        self.dones.clear()

    def update(self, last_next_state: np.ndarray, last_done: bool) -> Optional[float]:
        if len(self.states) < 16:
            return None

        with torch.no_grad():
            ns_t = torch.tensor(last_next_state, dtype=torch.float32, device=self.device).unsqueeze(0)
            _, next_value = self.ac(ns_t)
            next_val = 0.0 if last_done else float(next_value.item())

        n = len(self.rewards)
        advantages = np.zeros(n, dtype=np.float32)
        gae = 0.0
        for t in reversed(range(n)):
            if t == n - 1:
                next_non_terminal = 0.0 if last_done else 1.0
                next_v = next_val
            else:
                next_non_terminal = 0.0 if self.dones[t] else 1.0
                next_v = self.values[t + 1]
            delta = self.rewards[t] + self.gamma * next_v * next_non_terminal - self.values[t]
            gae = delta + self.gamma * self.gae_lambda * next_non_terminal * gae
            advantages[t] = gae

        returns = advantages + np.asarray(self.values, dtype=np.float32)
        adv_std = float(np.std(advantages))
        if adv_std > 1e-6:
            advantages = (advantages - float(np.mean(advantages))) / (adv_std + 1e-8)

        s_t = torch.tensor(np.asarray(self.states, dtype=np.float32), device=self.device)
        a_t = torch.tensor(np.asarray(self.actions, dtype=np.int64), device=self.device)
        old_lp_t = torch.tensor(np.asarray(self.log_probs, dtype=np.float32), device=self.device)
        ret_t = torch.tensor(returns, dtype=torch.float32, device=self.device)
        adv_t = torch.tensor(advantages, dtype=torch.float32, device=self.device)

        total_loss_val = 0.0
        updates = 0

        for _ in range(self.update_epochs):
            indices = np.arange(n)
            self.rng.shuffle(indices)
            for start in range(0, n, self.minibatch_size):
                mb_idx = indices[start : start + self.minibatch_size]
                if len(mb_idx) < 4:
                    continue
                idx_t = torch.tensor(mb_idx, dtype=torch.long, device=self.device)

                logits, values = self.ac(s_t[idx_t])
                dist = Categorical(logits=logits)
                new_lp = dist.log_prob(a_t[idx_t])
                entropy = dist.entropy().mean()

                ratio = torch.exp(new_lp - old_lp_t[idx_t])
                surr1 = ratio * adv_t[idx_t]
                surr2 = torch.clamp(ratio, 1.0 - self.clip_eps, 1.0 + self.clip_eps) * adv_t[idx_t]

                actor_loss = -torch.min(surr1, surr2).mean()
                critic_loss = F.mse_loss(values.squeeze(-1), ret_t[idx_t])
                loss = actor_loss + self.value_coef * critic_loss - self.entropy_coef * entropy

                self.optimizer.zero_grad()
                loss.backward()
                nn.utils.clip_grad_norm_(self.ac.parameters(), 0.5)
                self.optimizer.step()

                total_loss_val += float(loss.item())
                updates += 1

        self.clear_buffer()
        self.is_trained = True
        return total_loss_val / max(1, updates)

    def predict_with_details(self, state: np.ndarray) -> Dict:
        s_t = torch.tensor(state, dtype=torch.float32, device=self.device).unsqueeze(0)
        s_t.requires_grad_(True)

        logits, value = self.ac(s_t)
        probs = F.softmax(logits, dim=-1)
        action = int(torch.argmax(probs, dim=-1).item())
        chosen_logit = logits[0, action]

        self.ac.zero_grad()
        chosen_logit.backward()
        saliency = s_t.grad.detach().abs().squeeze(0).numpy()
        saliency_sum = float(np.sum(saliency))
        if saliency_sum > 1e-8:
            saliency = saliency / saliency_sum
        else:
            saliency = np.ones_like(saliency) / len(saliency)

        probs_np = probs.squeeze(0).detach().numpy()
        return {
            "action": action,
            "q_values": [round(float(v), 4) for v in logits.squeeze(0).detach().numpy()],
            "action_probs": [round(float(p), 4) for p in probs_np],
            "state_value": round(float(value.item()), 4),
            "confidence": round(float(probs_np[action]), 4),
            "saliency": [round(float(v), 4) for v in saliency],
        }

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        torch.save({"ac": self.ac.state_dict(), "is_trained": self.is_trained}, path)

    def load(self, path: Path) -> bool:
        if not path.exists():
            return False
        ckpt = torch.load(path, map_location=self.device, weights_only=True)
        self.ac.load_state_dict(ckpt["ac"])
        self.is_trained = bool(ckpt.get("is_trained", True))
        return True
