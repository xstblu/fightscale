"""
Self-play: play matches between two agents on ANY TwoPlayerEnv and log them.
Env-agnostic — pass in a factory that builds the environment (mock or DIAMBRA).
"""
from __future__ import annotations
import json, time
from typing import Callable


def play_match(env, make_agents: Callable, seed=None):
    """Play one match; return a per-turn log + outcome."""
    a0, a1 = make_agents(env.n_actions, seed)
    obs = env.reset()
    o0 = o1 = obs
    turns = []
    done = False
    while not done:
        act0 = a0.act(o0)
        act1 = a1.act(o1)
        obs, r, done, info = env.step(act0, act1)
        a0.observe_opponent(act1)
        a1.observe_opponent(act0)
        turns.append((act0, act1))
        o0 = o1 = obs
    winner = env.state.winner
    return {"turns": turns, "winner": winner, "n_turns": len(turns)}


def run_batch(make_env: Callable, make_agents: Callable, n_matches: int,
              out_path: str, base_seed: int = 0):
    """Play n_matches and append JSONL logs to out_path. Returns count."""
    env = make_env()
    t0 = time.perf_counter()
    with open(out_path, "w") as f:
        for i in range(n_matches):
            rec = play_match(env, make_agents, seed=base_seed + i)
            f.write(json.dumps(rec) + "\n")
    return {"n_matches": n_matches, "seconds": time.perf_counter() - t0, "out": out_path}
