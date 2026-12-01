"""
Common environment interface. Self-play / parallel / pipeline / scaling code
depends ONLY on this — so the mock FightEnv and a real DIAMBRA Street Fighter III
adapter are interchangeable with zero changes downstream.

A conforming environment must provide:
    reset() -> obs
    step(a0, a1) -> (obs, reward_p0, done, info)   # simultaneous 2-player
    n_actions: int
"""
from __future__ import annotations
from typing import Protocol, runtime_checkable


@runtime_checkable
class TwoPlayerEnv(Protocol):
    n_actions: int
    def reset(self): ...
    def step(self, a0: int, a1: int): ...
