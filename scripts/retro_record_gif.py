"""Record a Street Fighter II clip as a GIF for the README.

Instead of random button mashing, Ryu follows a scripted, human-like policy:
real special-move inputs (Hadouken, Shoryuken, Tatsumaki), walking in, sweeps,
jump-ins and blocking, each followed by its recovery time. The script first
simulates several seeds (no recording), then records a few candidate rounds
(Ryu KO wins first) as GIFs outside the repo, so you can compare and pick one.

Run inside the retro venv (needs `pip install imageio`), from the repo root:
    python scripts/retro_record_gif.py                    # -> ../gif_candidates/*.gif
    GIF_SEEDS=40 GIF_CANDIDATES=6 python scripts/retro_record_gif.py
    cp ../gif_candidates/<pick>.gif results/sf2_demo.gif
"""
import os
import random

import imageio.v2 as imageio
import stable_retro as retro

GAME = "StreetFighterIISpecialChampionEdition-Genesis-v0"

# (input segments [(buttons held, frames), ...], recovery frames afterwards)
# Directions assume Ryu starts on the left, facing right (back = LEFT).
MOVES = {
    "hadouken":  ([(["DOWN"], 2), (["DOWN", "RIGHT"], 2), (["RIGHT", "Z"], 2)], 26),
    "shoryuken": ([(["RIGHT"], 2), (["DOWN"], 2), (["DOWN", "RIGHT", "Z"], 2)], 34),
    "tatsumaki": ([(["DOWN"], 2), (["DOWN", "LEFT"], 2), (["LEFT", "C"], 2)], 40),
    "walk":      ([(["RIGHT"], 18)], 0),
    "sweep":     ([(["DOWN", "C"], 4)], 22),
    "jumpin":    ([(["UP", "RIGHT"], 3), ([], 14), (["C"], 3)], 22),
    "heavy":     ([(["Z"], 3)], 16),
    "block":     ([(["LEFT"], 16)], 0),
}
WEIGHTS = {"hadouken": 30, "walk": 20, "sweep": 12, "shoryuken": 10, "jumpin": 10,
           "heavy": 8, "tatsumaki": 5, "block": 5}

MAX_FRAMES = int(os.environ.get("GIF_MAX_FRAMES", "1500"))  # cap per round
TAIL = 60                                                   # frames kept after the KO
EVERY = int(os.environ.get("GIF_EVERY", "2"))               # keep every Nth frame
FPS = int(os.environ.get("GIF_FPS", "30"))
SEEDS = int(os.environ.get("GIF_SEEDS", "20"))


def make_env():
    try:
        return retro.make(GAME, render_mode=None)
    except TypeError:
        return retro.make(GAME)


def frame_inputs(rng, buttons):
    """Endless stream of per-frame button vectors from the scripted policy."""
    idx = {b: i for i, b in enumerate(buttons)}

    def vec(combo):
        v = [0] * len(buttons)
        for b in combo:
            if b in idx:
                v[idx[b]] = 1
        return v

    names, weights = list(WEIGHTS), list(WEIGHTS.values())
    while True:
        segments, recovery = MOVES[rng.choices(names, weights)[0]]
        for combo, n in segments:
            for _ in range(n):
                yield vec(combo)
        for _ in range(recovery):
            yield vec([])


def play(env, buttons, seed, record):
    """Play one round. Returns (winner, frames, enemy_health_left)."""
    rng = random.Random(seed)
    obs, info = env.reset()
    frames = [obs] if record else []
    inputs = frame_inputs(rng, buttons)
    start_mw = start_emw = None
    end_at, winner = None, None
    for t in range(MAX_FRAMES):
        obs, _, term, trunc, info = env.step(next(inputs))
        if record and t % EVERY == 0:
            frames.append(obs)
        if start_mw is None and info:
            start_mw, start_emw = info.get("matches_won", 0), info.get("enemy_matches_won", 0)
        if end_at is None and info:
            if info.get("enemy_health", 1) <= 0 or info.get("matches_won", 0) > (start_mw or 0):
                winner, end_at = "ryu", t + TAIL
            elif info.get("health", 1) <= 0 or info.get("enemy_matches_won", 0) > (start_emw or 0):
                winner, end_at = "cpu", t + TAIL
        if (end_at is not None and t >= end_at) or term or trunc:
            break
    return winner, frames, info.get("enemy_health", None), t + 1


CANDIDATES = int(os.environ.get("GIF_CANDIDATES", "4"))
OUT_DIR = os.environ.get("GIF_OUT_DIR", os.path.join("..", "gif_candidates"))  # outside the repo


def main():
    env = make_env()
    buttons = list(getattr(env.unwrapped, "buttons", []) or env.buttons)

    results = []
    for seed in range(SEEDS):
        winner, _, enemy_hp, n = play(env, buttons, seed, record=False)
        print(f"seed {seed:>2}: winner={winner}  frames={n}  enemy_health={enemy_hp}")
        results.append((seed, winner, n))

    # prefer Ryu KO wins (shortest first), then fill with the rest
    wins = sorted([r for r in results if r[1] == "ryu"], key=lambda r: r[2])
    rest = [r for r in results if r[1] != "ryu"]
    picks = (wins + rest)[:CANDIDATES]

    os.makedirs(OUT_DIR, exist_ok=True)
    print(f"\nrecording {len(picks)} candidates -> {os.path.abspath(OUT_DIR)}")
    for seed, _, _ in picks:
        winner, frames, _, n = play(env, buttons, seed, record=True)
        out = os.path.join(OUT_DIR, f"seed{seed:02d}_{winner}_{n}f.gif")
        imageio.mimsave(out, frames, fps=FPS, loop=0)
        print(f"  {os.path.basename(out)}: {len(frames)} gif frames, "
              f"{os.path.getsize(out) / 1e6:.1f} MB")
    env.close()
    print("\nPick one, then:  cp <candidate>.gif results/sf2_demo.gif")


if __name__ == "__main__":
    main()
