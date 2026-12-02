"""Record a short Street Fighter II clip as a GIF for the README.

Plays an attack-biased match and saves the emulator frames (obs) to
results/sf2_demo.gif — no screen-capture needed, the frames come straight from
the environment.

Run inside the retro venv (needs `pip install imageio`):
    python scripts/retro_record_gif.py
"""
import os
import random

import imageio.v2 as imageio
import stable_retro as retro

GAME = "StreetFighterIISpecialChampionEdition-Genesis-v0"

# attack-biased moves so the clip is lively (lots of forward pressure + heavies)
COMBOS = [
    ["RIGHT"], ["RIGHT"], ["RIGHT", "Z"], ["RIGHT", "C"], ["Z"], ["C"],
    ["DOWN", "C"], ["Y"], ["B"], ["UP"], ["LEFT"], [],
]

MAX_FRAMES = int(os.environ.get("GIF_FRAMES", "900"))   # emulator frames to play
EVERY = int(os.environ.get("GIF_EVERY", "3"))           # keep every Nth frame
FPS = int(os.environ.get("GIF_FPS", "20"))


def main():
    env = retro.make(GAME)
    buttons = list(getattr(env.unwrapped, "buttons", []) or env.buttons)
    idx = {b: i for i, b in enumerate(buttons)}

    def vec(combo):
        v = [0] * len(buttons)
        for b in combo:
            if b in idx:
                v[idx[b]] = 1
        return v

    vecs = [vec(c) for c in COMBOS]
    rng = random.Random(7)

    obs, info = env.reset()
    frames = [obs]
    hold, action = 0, vecs[0]
    for t in range(MAX_FRAMES):
        if hold == 0:                      # pick a new move, hold it a few frames
            action = rng.choice(vecs)
            hold = rng.randint(4, 10)
        hold -= 1
        obs, _, term, trunc, info = env.step(action)
        if t % EVERY == 0:
            frames.append(obs)
        if term or trunc:
            obs, info = env.reset()
    env.close()

    os.makedirs("results", exist_ok=True)
    out = "results/sf2_demo.gif"
    imageio.mimsave(out, frames, fps=FPS, loop=0)
    size_mb = os.path.getsize(out) / 1e6
    print(f"saved {out}: {len(frames)} frames, {size_mb:.1f} MB")


if __name__ == "__main__":
    main()
