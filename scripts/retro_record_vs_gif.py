"""Ryu (P1) vs M. Bison (P2), both scripted. Writes candidate GIFs to ../gif_candidates/.

Starting from the built-in Ryu vs Guile state, player 2 joins mid-fight and selects
M. Bison; then both sides follow a weighted scripted policy with special-move inputs.

Run inside the retro venv from the repo root:
    python scripts/retro_record_vs_gif.py
    GIF_SEEDS=8 GIF_CANDIDATES=8 python scripts/retro_record_vs_gif.py
    cp ../gif_candidates/<pick>.gif results/sf2_demo.gif
"""
import os
import random

import imageio.v2 as imageio
from PIL import Image
import stable_retro as retro

GAME = "StreetFighterIISpecialChampionEdition-Genesis-v0"
RIGHTS = int(os.environ.get("BISON_RIGHTS", "5"))   # cursor steps Ken -> M. Bison
SEEDS = int(os.environ.get("GIF_SEEDS", "24"))
CANDIDATES = int(os.environ.get("GIF_CANDIDATES", "5"))
EVERY, FPS, MAX_FRAMES, TAIL = 2, 30, 2400, 90
OUT_DIR = os.path.join("..", "gif_candidates")  # outside the repo

# P1 Ryu, left side facing right (back = LEFT)
RYU = {
    "hadouken":  ([(["DOWN"], 2), (["DOWN", "RIGHT"], 2), (["RIGHT", "Z"], 2)], 26),
    "shoryuken": ([(["RIGHT"], 2), (["DOWN"], 2), (["DOWN", "RIGHT", "Z"], 2)], 34),
    "tatsumaki": ([(["DOWN"], 2), (["DOWN", "LEFT"], 2), (["LEFT", "C"], 2)], 40),
    "walk":      ([(["RIGHT"], 18)], 0),
    "sweep":     ([(["DOWN", "C"], 4)], 22),
    "jumpin":    ([(["UP", "RIGHT"], 3), ([], 14), (["C"], 3)], 22),
    "heavy":     ([(["Z"], 3)], 16),
    "block":     ([(["LEFT"], 16)], 0),
}
RYU_W = {"hadouken": 28, "walk": 20, "sweep": 12, "shoryuken": 10, "jumpin": 10,
         "heavy": 8, "tatsumaki": 5, "block": 7}

# P2 M. Bison, right side facing left (back = RIGHT); charge moves hold back first
BISON = {
    "psycho":   ([(["RIGHT"], 62), (["LEFT", "Z"], 3)], 40),
    "scissor":  ([(["RIGHT"], 62), (["LEFT", "C"], 3)], 36),
    "stomp":    ([(["DOWN"], 62), (["UP", "C"], 3)], 50),
    "walk":     ([(["LEFT"], 20)], 0),
    "sweep":    ([(["DOWN", "C"], 4)], 22),
    "jumpin":   ([(["UP", "LEFT"], 3), ([], 14), (["C"], 3)], 22),
    "heavy":    ([(["Z"], 3)], 16),
    "block":    ([(["DOWN", "RIGHT"], 18)], 0),
}
BISON_W = {"psycho": 22, "scissor": 22, "walk": 20, "sweep": 10, "heavy": 8,
           "jumpin": 6, "stomp": 6, "block": 6}


def stream(rng, moves, weights):
    names, w = list(weights), list(weights.values())
    while True:
        segs, rec = moves[rng.choices(names, w)[0]]
        for combo, n in segs:
            for _ in range(n):
                yield combo
        for _ in range(rec):
            yield []


def select_bison(env, buttons):
    """From the built-in Ryu vs Guile state: P2 joins, picks M. Bison. Returns emulator state."""
    nb = len(buttons)
    prog = [(200, 2, ["START"], 3)]
    prog += [(600 + 30 * i, 2, ["RIGHT"], 3) for i in range(RIGHTS)]
    prog += [(600 + 30 * RIGHTS + 70, 2, ["X"], 3), (600 + 30 * RIGHTS + 110, 1, ["X"], 3)]
    env.reset()
    for t in range(1290):
        act = [0] * (2 * nb)
        for s, p, combo, hold in prog:
            if s <= t < s + hold:
                for b in combo:
                    act[(p - 1) * nb + buttons.index(b)] = 1
        env.step(act)
    return env.unwrapped.em.get_state()


def play(env, buttons, start, seed, record):
    nb = len(buttons)
    rng = random.Random(seed)
    env.unwrapped.em.set_state(start)
    p1, p2 = stream(rng, RYU, RYU_W), stream(rng, BISON, BISON_W)
    frames, info, end_at, winner = [], {}, None, None
    started = False
    for t in range(MAX_FRAMES):
        act = [0] * (2 * nb)
        for b in next(p1):
            act[buttons.index(b)] = 1
        for b in next(p2):
            act[nb + buttons.index(b)] = 1
        obs, _, term, trunc, info = env.step(act)
        if record and t % EVERY == 0:
            frames.append(obs)
        hp, ehp = info.get("health", 176), info.get("enemy_health", 176)
        if hp == 176 and ehp == 176:
            started = True          # round is live (loading frames report junk)
        if started and end_at is None and (hp != 176 or ehp != 176):
            if ehp <= 0 or ehp > 200:
                winner, end_at = "ryu", t + TAIL
            elif hp <= 0 or hp > 200:
                winner, end_at = "bison", t + TAIL
        if end_at is not None and t >= end_at:
            break
    return winner, frames, hp, ehp, t + 1


def main():
    env = retro.make(GAME, players=2, render_mode=None,
                     use_restricted_actions=retro.Actions.ALL)
    buttons = list(env.unwrapped.buttons)
    start = select_bison(env, buttons)
    os.makedirs(OUT_DIR, exist_ok=True)

    # check shot: who is P2?
    _, fr, *_ = play(env, buttons, start, 0, record=True)
    Image.fromarray(fr[min(60, len(fr) - 1)]).save(os.path.join(OUT_DIR, "check_p2.png"))

    results = []
    for seed in range(SEEDS):
        w, _, hp, ehp, n = play(env, buttons, start, seed, record=False)
        left = hp if w == "ryu" else ehp
        print(f"seed {seed:>2}: winner={w}  frames={n}  ryu_hp={hp} bison_hp={ehp}")
        results.append((seed, w, n, left))

    ko = [r for r in results if r[1] is not None]
    # closest fights first (winner has least health left), mix of both winners
    ko.sort(key=lambda r: (r[3] if 0 < r[3] <= 176 else 999))
    picks = (ko + [r for r in results if r[1] is None])[:CANDIDATES]
    for seed, *_ in picks:
        w, frames, hp, ehp, n = play(env, buttons, start, seed, record=True)
        out = os.path.join(OUT_DIR, f"bison_seed{seed:02d}_{w}_{n}f.gif")
        imageio.mimsave(out, frames, fps=FPS, loop=0)
        print(f"  {out}: {os.path.getsize(out) / 1e6:.1f} MB")
    env.close()
    print("check image ->", os.path.abspath(os.path.join(OUT_DIR, "check_p2.png")))


if __name__ == "__main__":
    main()
