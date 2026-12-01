"""Self-play agents. Env-agnostic: they only use n_actions and an opponent-action history."""
from __future__ import annotations
import random


class RandomAgent:
    """Uniform random — a baseline mixed strategy."""
    def __init__(self, n_actions: int, seed=None):
        self.n = n_actions
        self.rng = random.Random(seed)

    def act(self, obs) -> int:
        return self.rng.randrange(self.n)

    def observe_opponent(self, opp_action: int):  # no-op
        pass


class FrequencyAgent:
    """
    Reads the opponent: tracks how often they pick each action and best-responds
    with the counter, but mixes in randomness (epsilon) so it is not exploitable.
    This is a toy model of fighting-game 'yomi' (reading + mixing).

    best_response[a] = the action that beats a, under the STRIKE/THROW/BLOCK triangle.
    """
    def __init__(self, n_actions: int, best_response: dict[int, int], eps: float = 0.25, seed=None):
        self.n = n_actions
        self.br = best_response
        self.eps = eps
        self.rng = random.Random(seed)
        self.counts = [1] * n_actions  # Laplace-smoothed opponent action counts

    def act(self, obs) -> int:
        if self.rng.random() < self.eps:
            return self.rng.randrange(self.n)
        # opponent's most likely next action -> counter it
        likely = max(range(self.n), key=lambda a: self.counts[a])
        return self.br[likely]

    def observe_opponent(self, opp_action: int):
        self.counts[opp_action] += 1
