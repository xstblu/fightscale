"""Self-play on real Street Fighter II (stable-retro), logging to JSONL.

Plays N matches with a random discrete policy and records a per-match summary
(frames, reward, both players' health, winner, action distribution) — the same
log the mock-engine pipeline consumes. One emulator instance per process, so
matches parallelize across processes exactly like the mock self-play.

Run inside the retro venv, after `python -m retro.import <rom folder>`:
    python scripts/retro_selfplay.py
    RETRO_MATCHES=20 RETRO_MAX_STEPS=300 python scripts/retro_selfplay.py
"""
import json
import os
import random
import time

import stable_retro as retro

GAME = "StreetFighterIISpecialChampionEdition-Genesis-v0"

# Named button combos. Button indices are resolved against env.buttons at
# runtime, so we never hard-code the Genesis pad order.
ACTIONS = {
    "neutral": [],
    "left":    ["LEFT"],
    "right":   ["RIGHT"],
    "crouch":  ["DOWN"],
    "jump":    ["UP"],
    "lp":      ["Y"],
    "hp":      ["Z"],
    "lk":      ["B"],
    "hk":      ["C"],
    "fwd_hp":  ["RIGHT", "Z"],
    "fwd_hk":  ["RIGHT", "C"],
}


def build_action_vectors(buttons):
    idx = {b: i for i, b in enumerate(buttons)}
    vecs = {}
    for name, combo in ACTIONS.items():
        v = [0] * len(buttons)
        for b in combo:
            if b in idx:
                v[idx[b]] = 1
        vecs[name] = v
    return vecs


def play_match(env, action_vecs, names, max_steps, frameskip, rng):
    env.reset()
    counts = {n: 0 for n in names}
    total_reward = 0.0
    info, steps = {}, 0
    done = False
    for steps in range(1, max_steps + 1):
        name = rng.choice(names)
        counts[name] += 1
        vec = action_vecs[name]
        for _ in range(frameskip):
            _, r, term, trunc, info = env.step(vec)
            total_reward += float(r)
            if term or trunc:
                done = True
                break
        if done:
            break
        if info.get("matches_won", 0) or info.get("enemy_matches_won", 0):
            break

    p1, p2 = info.get("health", 0), info.get("enemy_health", 0)
    mw, emw = info.get("matches_won", 0), info.get("enemy_matches_won", 0)
    if mw != emw:
        winner = "p1" if mw > emw else "p2"
    elif p1 != p2:
        winner = "p1" if p1 > p2 else "p2"
    else:
        winner = "draw"
    return {
        "steps": steps,
        "frames": steps * frameskip,
        "total_reward": round(total_reward, 2),
        "p1_health": p1,
        "p2_health": p2,
        "winner": winner,
        "action_counts": counts,
    }


def main():
    n_matches = int(os.environ.get("RETRO_MATCHES", "5"))
    max_steps = int(os.environ.get("RETRO_MAX_STEPS", "300"))
    frameskip = int(os.environ.get("RETRO_FRAMESKIP", "4"))
    seed = int(os.environ.get("RETRO_SEED", "0"))
    out = os.environ.get("RETRO_OUT", "results/retro_logs.jsonl")
    if os.path.dirname(out):
        os.makedirs(os.path.dirname(out), exist_ok=True)

    env = retro.make(GAME)
    buttons = list(getattr(env.unwrapped, "buttons", []) or env.buttons)
    action_vecs = build_action_vectors(buttons)
    names = list(action_vecs.keys())
    rng = random.Random(seed)

    t0 = time.perf_counter()
    records = []
    with open(out, "w") as f:
        for i in range(n_matches):
            rec = play_match(env, action_vecs, names, max_steps, frameskip, rng)
            rec["match_id"] = i
            f.write(json.dumps(rec) + "\n")
            records.append(rec)
            print(f"match {i}: winner={rec['winner']:>4}  frames={rec['frames']:>5}  reward={rec['total_reward']}")
    env.close()

    dt = time.perf_counter() - t0
    total_frames = sum(r["frames"] for r in records)
    print(f"\n{n_matches} matches in {dt:.1f}s  "
          f"({n_matches / dt:.2f} matches/s, {total_frames / dt:.0f} frames/s)")
    print(f"logs -> {out}")


if __name__ == "__main__":
    main()
