"""
fightcore.engine — a minimal but extensible fighting-game engine.

Design goals:
  * Clean, Gym-like API (reset / step) so agents, self-play, and (later) a
    renderer can all sit on top without touching the rules.
  * Real fighting-game "yomi" (rock-paper-scissors) core, so there is no
    dominant action and self-play must learn mixed strategies.
  * Easy to extend for a future game-dev course: add moves, characters,
    spacing, combos, or a renderer without changing the agent/self-play code.

Yomi core (the mind-game triangle):
    STRIKE  beats THROW   (you hit them before the grab)
    THROW   beats BLOCK   (you grab the turtling defender)
    BLOCK   beats STRIKE  (you defend and punish)
Mirror picks trade (small/no damage). This is the classic SF "strike/throw/block"
rock-paper-scissors.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import IntEnum
from typing import Optional
import random


class Action(IntEnum):
    STRIKE = 0
    BLOCK = 1
    THROW = 2


ACTIONS = list(Action)
N_ACTIONS = len(ACTIONS)


@dataclass(frozen=True)
class Character:
    """A fighter. Extend this for a real game (add speed, range, specials)."""
    name: str = "Ryu"
    max_hp: int = 100
    strike_dmg: int = 14   # damage a clean STRIKE deals
    throw_dmg: int = 18    # damage a clean THROW deals
    chip_dmg: int = 2      # tiny damage on a blocked strike ("chip")


# What beats what: winner_action -> loser_action
_BEATS = {
    Action.STRIKE: Action.THROW,
    Action.THROW:  Action.BLOCK,
    Action.BLOCK:  Action.STRIKE,
}


@dataclass
class State:
    hp: list[int]                 # [p0_hp, p1_hp]
    turn: int = 0
    done: bool = False
    winner: Optional[int] = None  # 0, 1, or None (draw / ongoing)

    def observe(self, player: int) -> tuple:
        """Observation for `player`: (my_hp, opp_hp, turn)."""
        opp = 1 - player
        return (self.hp[player], self.hp[opp], self.turn)


class FightEnv:
    """
    Two-player simultaneous-move fighting game.

    step(a0, a1) advances one exchange. Reward is +1 / -1 / 0 at game end
    (win / loss / draw) for player 0, zero otherwise.
    """
    def __init__(self, chars: tuple[Character, Character] = (Character(), Character()),
                 max_turns: int = 60, seed: Optional[int] = None):
        self.chars = chars
        self.max_turns = max_turns
        self.rng = random.Random(seed)
        self.state: State | None = None
        self.n_actions = N_ACTIONS

    def reset(self) -> State:
        self.state = State(hp=[self.chars[0].max_hp, self.chars[1].max_hp])
        return self.state

    def _resolve(self, a0: Action, a1: Action) -> tuple[int, int]:
        """Return (dmg_to_p0, dmg_to_p1) for one exchange."""
        d0 = d1 = 0
        if a0 == a1:
            return 0, 0  # mirror: trade / nothing
        # does p0 beat p1?
        if _BEATS[a0] == a1:
            d1 = self.chars[0].throw_dmg if a0 == Action.THROW else self.chars[0].strike_dmg
        elif _BEATS[a1] == a0:
            d0 = self.chars[1].throw_dmg if a1 == Action.THROW else self.chars[1].strike_dmg
        # chip damage: a blocked strike still does a little
        if a0 == Action.STRIKE and a1 == Action.BLOCK:
            d1 = self.chars[0].chip_dmg
        if a1 == Action.STRIKE and a0 == Action.BLOCK:
            d0 = self.chars[1].chip_dmg
        return d0, d1

    def step(self, a0: Action, a1: Action):
        s = self.state
        assert s is not None and not s.done, "call reset() first"
        d0, d1 = self._resolve(Action(a0), Action(a1))
        s.hp[0] = max(0, s.hp[0] - d0)
        s.hp[1] = max(0, s.hp[1] - d1)
        s.turn += 1
        if s.hp[0] <= 0 or s.hp[1] <= 0 or s.turn >= self.max_turns:
            s.done = True
            if s.hp[0] == s.hp[1]:
                s.winner = None
            else:
                s.winner = 0 if s.hp[0] > s.hp[1] else 1
        reward = 0.0
        if s.done:
            reward = 0.0 if s.winner is None else (1.0 if s.winner == 0 else -1.0)
        return s, reward, s.done, {"dmg": (d0, d1)}
